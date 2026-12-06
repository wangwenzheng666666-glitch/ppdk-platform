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
    # c-1 asks "How many apples?" and the answer is 2
    client.post(
        "/api/attempts",
        headers=child,
        json={"lesson_id": "counting", "item_id": "c-1", "answer": "3"},
    )
    client.post(
        "/api/attempts",
        headers=child,
        json={"lesson_id": "counting", "item_id": "c-1", "answer": "2"},
    )
    prog = client.get("/api/dashboard/children/child-1/progress", headers=teacher).json()
    entry = next(i for i in prog["items"] if i["item_id"] == "c-1")
    assert entry["final_answer"] == "2"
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


def test_dashboard_reports_completion_against_the_activity_size(client, child, teacher):
    """A teacher must see "1 of 5", not "1 of the 1 questions the child opened"."""
    lesson = client.get("/api/lessons", headers=child).json()[0]
    item = client.get(
        f"/api/lessons/{lesson['lesson_id']}/items/0", headers=child
    ).json()

    # answer the first question correctly
    correct = next(
        c["value"]
        for c in item["choices"]
        if client.post(
            "/api/attempts",
            headers=child,
            json={
                "lesson_id": lesson["lesson_id"],
                "item_id": item["item_id"],
                "answer": c["value"],
            },
        ).json()["correct"]
    )
    assert correct  # the loop above stopped on the right answer

    rows = client.get("/api/dashboard/children", headers=teacher).json()
    row = next(r for r in rows if r["child_id"] == "child-1")

    assert row["total_items"] == sum(
        l["item_count"] for l in client.get("/api/lessons", headers=child).json()
    )
    assert row["solved_items"] >= 1
    assert 0 <= row["percent"] <= 100

    lesson_row = row["per_lesson"][lesson["lesson_id"]]
    assert lesson_row["total"] == lesson["item_count"]
    assert lesson_row["solved"] >= 1
    assert lesson_row["percent"] == round(
        lesson_row["solved"] / lesson_row["total"] * 100
    )


def test_dashboard_lists_every_lesson_even_with_no_progress(client, teacher):
    rows = client.get("/api/dashboard/children", headers=teacher).json()
    fresh = next(r for r in rows if r["child_id"] == "child-2")
    lessons = client.get("/api/lessons", headers=teacher).json()
    assert set(fresh["per_lesson"]) == {l["lesson_id"] for l in lessons}
    for entry in fresh["per_lesson"].values():
        assert entry["solved"] == 0
        assert entry["total"] > 0
        assert entry["percent"] == 0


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

# ------------------------------------------------------------------ chapters
def test_chapters_group_the_activities(client, child):
    """The practice screen is organised by chapter, not one flat list."""
    chapters = client.get("/api/lessons/chapters", headers=child).json()
    assert len(chapters) >= 2, "a single chapter is not a grouping"

    lessons = client.get("/api/lessons", headers=child).json()
    seen: list[str] = []
    for index, chapter in enumerate(chapters, start=1):
        assert chapter["number"] == index, "chapters are numbered in display order"
        assert chapter["title"]
        assert chapter["lessons"], f"chapter {chapter['title']} has no activities"
        assert chapter["item_count"] == sum(l["item_count"] for l in chapter["lessons"])
        for lesson in chapter["lessons"]:
            seen.append(lesson["lesson_id"])

    # every activity appears exactly once across the chapters
    assert sorted(seen) == sorted(l["lesson_id"] for l in lessons)


def test_chapters_are_ordered_explicitly(client, child):
    chapters = client.get("/api/lessons/chapters", headers=child).json()
    orders = [c["order"] for c in chapters]
    assert orders == sorted(orders), "chapter_order must drive the display order"
    assert chapters[0]["title"] == "Numbers"
    assert chapters[-1]["title"] == "Shapes"


def test_a_lesson_reports_its_chapter(client, child):
    lessons = client.get("/api/lessons", headers=child).json()
    literacy = next(l for l in lessons if l["lesson_id"] == "literacy")
    picture = next(l for l in lessons if l["lesson_id"] == "picture")
    # language activities share a chapter; that is what makes the grouping real
    assert literacy["chapter_id"] == picture["chapter_id"]
    assert literacy["chapter_title"] == picture["chapter_title"]

    item = client.get("/api/lessons/literacy/items/0", headers=child).json()
    assert item["chapter_title"] == literacy["chapter_title"]
def test_no_activity_is_one_question_repeated(client, child):
    """Reported twice from use: the items only swapped the object.

    Eight copies of "How many altogether?" is a drill with one instruction. An
    activity may repeat a stem, but not for most of its items, and it must ask at
    least two different things.
    """
    lessons = client.get("/api/lessons", headers=child).json()
    for lesson in lessons:
        stems = [
            client.get(
                f"/api/lessons/{lesson['lesson_id']}/items/{i}", headers=child
            ).json()["prompt"]
            for i in range(lesson["item_count"])
        ]
        distinct = len(set(stems))
        most_common = max(stems.count(s) for s in set(stems))
        share = most_common / len(stems)
        assert distinct >= 2, f"{lesson['lesson_id']} asks only one question"
        assert share <= 0.6, (
            f"{lesson['lesson_id']}: {most_common} of {len(stems)} items ask the "
            f"same thing ({share:.0%})"
        )