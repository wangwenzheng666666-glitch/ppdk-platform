"""End-to-end tests for the PPDK prototype API.

These double as evidence for two quality attributes:
  * modularity  - every discovered lesson is exercised through one contract
  * correctness - retry budget, progress rule and reward rule
"""

from __future__ import annotations


# ---------------------------------------------------------------- health
def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["lessons"] >= 3


# ---------------------------------------------------------------- catalogue
def test_list_lessons(client, child):
    r = client.get("/api/lessons", headers=child)
    assert r.status_code == 200
    lessons = r.json()
    ids = {l["lesson_id"] for l in lessons}
    assert {"counting", "literacy", "shapes"} <= ids
    for l in lessons:
        assert l["item_count"] > 0
        assert l["title"] and l["skill"]


def test_requires_authentication(client):
    assert client.get("/api/lessons").status_code == 401
    assert client.get("/api/lessons", headers={"X-User-Id": "nobody"}).status_code == 401


# ---------------------------------------------------------------- items
def test_get_item(client, child):
    r = client.get("/api/lessons/counting/items/0", headers=child)
    assert r.status_code == 200
    item = r.json()
    assert item["item_id"] == "c-1"
    assert len(item["choices"]) >= 2


def test_get_item_out_of_range(client, child):
    r = client.get("/api/lessons/counting/items/999", headers=child)
    assert r.status_code == 404


# ---------------------------------------------------------------- attempts
def test_correct_answer_awards_points(client, child):
    r = client.post(
        "/api/attempts",
        headers=child,
        json={"lesson_id": "counting", "item_id": "c-1", "answer": "2"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["correct"] is True
    assert body["points_awarded"] == 10
    assert body["reward_total"] == 10
    assert body["solved"] is True


def test_wrong_then_retry_succeeds(client, child):
    first = client.post(
        "/api/attempts",
        headers=child,
        json={"lesson_id": "counting", "item_id": "c-1", "answer": "3"},
    ).json()
    assert first["correct"] is False
    assert first["hint"]
    assert first["retries_left"] == 1

    second = client.post(
        "/api/attempts",
        headers=child,
        json={"lesson_id": "counting", "item_id": "c-1", "answer": "2"},
    ).json()
    assert second["correct"] is True
    assert second["points_awarded"] == 10


def test_retry_budget_is_enforced(client, child):
    payload = {"lesson_id": "counting", "item_id": "c-2", "answer": "1"}
    for _ in range(2):  # attempt 1 + one retry
        r = client.post("/api/attempts", headers=child, json=payload)
        assert r.status_code == 200
    third = client.post("/api/attempts", headers=child, json=payload)
    assert third.status_code == 409


def test_points_are_not_awarded_twice(client, child):
    payload = {"lesson_id": "counting", "item_id": "c-3", "answer": "1"}
    first = client.post("/api/attempts", headers=child, json=payload).json()
    assert first["points_awarded"] == 10
    again = client.post("/api/attempts", headers=child, json=payload).json()
    assert again["correct"] is True
    assert again["points_awarded"] == 0, "a solved item must never pay again"


def test_latest_answer_replaces_earlier(client, child, teacher):
    client.post(
        "/api/attempts",
        headers=child,
        json={"lesson_id": "counting", "item_id": "c-4", "answer": "3"},
    )
    client.post(
        "/api/attempts",
        headers=child,
        json={"lesson_id": "counting", "item_id": "c-4", "answer": "4"},
    )
    prog = client.get("/api/dashboard/children/child-1/progress", headers=teacher).json()
    entry = next(i for i in prog["items"] if i["item_id"] == "c-4")
    assert entry["final_answer"] == "4"
    assert entry["attempts"] == 2
    assert entry["solved"] is True


# ---------------------------------------------------------------- RBAC
def test_child_cannot_reach_teacher_dashboard(client, child):
    r = client.get("/api/dashboard/children", headers=child)
    assert r.status_code == 403


def test_teacher_can_reach_dashboard(client, teacher):
    r = client.get("/api/dashboard/children", headers=teacher)
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) >= 2
    assert all("points" in row for row in rows)


def test_teacher_cannot_submit_answers(client, teacher):
    r = client.post(
        "/api/attempts",
        headers=teacher,
        json={"lesson_id": "counting", "item_id": "c-1", "answer": "2"},
    )
    assert r.status_code == 403


# ---------------------------------------------------------------- contract
def test_every_lesson_obeys_the_contract(client, child):
    """The same loop drives every activity: this is the modularity proof."""
    lessons = client.get("/api/lessons", headers=child).json()
    for lesson in lessons:
        item = client.get(
            f"/api/lessons/{lesson['lesson_id']}/items/0", headers=child
        ).json()
        assert item["prompt"]
        assert item["choices"], f"{lesson['lesson_id']} exposes no choices"
        for choice in item["choices"]:
            assert choice["value"]


def test_every_item_is_answerable_without_reading(client, child):
    """Accessibility as a contract, not a hope.

    Our learners cannot read, so a question made only of words is not
    answerable. Every item must show either a stimulus to look at or glyphs on
    the buttons. If someone adds a text-only activity, this fails.
    """
    lessons = client.get("/api/lessons", headers=child).json()
    assert lessons
    for lesson in lessons:
        for index in range(lesson["item_count"]):
            item = client.get(
                f"/api/lessons/{lesson['lesson_id']}/items/{index}", headers=child
            ).json()
            has_visual = bool(item.get("visual"))
            has_glyph = any(choice.get("glyph") for choice in item["choices"])
            assert has_visual or has_glyph, (
                f"{lesson['lesson_id']}/{item['item_id']} offers neither a visual "
                f"nor glyphs, so a non-reading child cannot answer it"
            )
