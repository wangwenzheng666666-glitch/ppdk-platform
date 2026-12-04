"""Assignments, reward management and reports.

These are the three features Assignment 1 lists in Table 5 and Table 2 that the
first prototype did not implement:

  * "Assign and track tasks"        (Dashboard UI; Dashboard Service; Activity Engine)
  * "Manage and earn rewards"       (Dashboard UI; Reward System; Progress Tracker)
  * "View reports"                  (Dashboard UI; Dashboard Service)

and the database row "task assignments" from Table 2.
"""

from __future__ import annotations

import pytest

from backend.core import registry as lesson_registry

CHILD_1 = "child-1"


def _correct_answer(lesson_id: str, item_payload: dict) -> str:
    """Work out the right answer locally.

    Trying every choice through the API would burn the retry budget (one retry
    per item) and produce a 409 instead of exercising what the test is about.
    """
    lesson = lesson_registry.get(lesson_id)
    assert lesson is not None
    wanted = item_payload["item_id"]
    for index in range(lesson.item_count):
        item = lesson.item(index)
        if item.item_id != wanted:
            continue
        for choice in item.choices:
            if lesson.grade(item, choice.value).correct:
                return choice.value
    raise AssertionError(f"no correct choice found for {lesson_id}/{wanted}")


def _answer(client, headers, lesson_id: str, item_id: str) -> dict:
    """Submit the correct answer for one item, using a single attempt."""
    payload = client.get(
        f"/api/lessons/{lesson_id}/items/0", headers=headers
    ).json()  # for the shape of the item
    item = next(
        (
            client.get(f"/api/lessons/{lesson_id}/items/{i}", headers=headers).json()
            for i in range(payload["item_count"])
            if client.get(f"/api/lessons/{lesson_id}/items/{i}", headers=headers).json()[
                "item_id"
            ]
            == item_id
        ),
        None,
    )
    assert item is not None
    answer = _correct_answer(lesson_id, item)
    r = client.post(
        "/api/attempts",
        headers=headers,
        json={"lesson_id": lesson_id, "item_id": item_id, "answer": answer},
    )
    assert r.status_code == 200, r.text
    return r.json()


def _lesson_size(client, headers, lesson_id: str = "shapes") -> int:
    """Question count straight from the API, so adding items cannot break tests."""
    lesson = next(
        l for l in client.get("/api/lessons", headers=headers).json()
        if l["lesson_id"] == lesson_id
    )
    return lesson["item_count"]


def _shapes(client, headers):
    """Answer every item of the shapes activity correctly, one attempt each."""
    lesson = next(
        l for l in client.get("/api/lessons", headers=headers).json()
        if l["lesson_id"] == "shapes"
    )
    for index in range(lesson["item_count"]):
        item = client.get(
            f"/api/lessons/shapes/items/{index}", headers=headers
        ).json()
        answer = _correct_answer("shapes", item)
        r = client.post(
            "/api/attempts",
            headers=headers,
            json={
                "lesson_id": "shapes",
                "item_id": item["item_id"],
                "answer": answer,
            },
        )
        assert r.status_code == 200, r.text
        assert r.json()["correct"] is True
    return lesson


# ---------------------------------------------------------------- assignment
def test_teacher_can_assign_an_activity(client, teacher, child):
    r = client.post(
        "/api/dashboard/assignments",
        headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "shapes", "note": "Before Friday"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["child_id"] == CHILD_1
    assert body["lesson_id"] == "shapes"
    assert body["assigned_by"] == "admin"
    assert body["status"] == "not_started"
    assert body["total"] == _lesson_size(client, teacher)


def test_child_sees_the_assigned_task(client, teacher, child):
    client.post(
        "/api/dashboard/assignments",
        headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "shapes"},
    )
    mine = client.get("/api/assignments/mine", headers=child).json()
    assert len(mine) == 1
    assert mine[0]["lesson_title"] == "Find the shape"


def test_assignment_status_tracks_progress(client, teacher, child):
    client.post(
        "/api/dashboard/assignments",
        headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "shapes"},
    )

    # one correct answer -> in progress
    item = client.get("/api/lessons/shapes/items/0", headers=child).json()
    _answer(client, child, "shapes", item["item_id"])
    task = client.get("/api/assignments/mine", headers=child).json()[0]
    assert task["status"] == "in_progress"
    assert task["solved"] == 1

    # all four correct -> completed
    _shapes(client, child)
    task = client.get("/api/assignments/mine", headers=child).json()[0]
    assert task["status"] == "completed"
    assert task["percent"] == 100


def test_assigning_twice_updates_the_same_task(client, teacher):
    first = client.post(
        "/api/dashboard/assignments", headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "shapes", "note": "first"},
    ).json()
    second = client.post(
        "/api/dashboard/assignments", headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "shapes", "note": "second"},
    ).json()
    assert first["assignment_id"] == second["assignment_id"]
    assert second["note"] == "second"


def test_teacher_can_withdraw_an_assignment(client, teacher):
    client.post(
        "/api/dashboard/assignments", headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "shapes"},
    )
    r = client.delete(f"/api/dashboard/assignments/{CHILD_1}/shapes", headers=teacher)
    assert r.status_code == 204
    assert client.get("/api/dashboard/assignments", headers=teacher).json() == []


def test_assigning_an_unknown_lesson_is_rejected(client, teacher):
    r = client.post(
        "/api/dashboard/assignments", headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "nope"},
    )
    assert r.status_code == 404


def test_assigning_to_an_unknown_child_is_rejected(client, teacher):
    r = client.post(
        "/api/dashboard/assignments", headers=teacher,
        json={"child_id": "child-999", "lesson_id": "shapes"},
    )
    assert r.status_code == 404


def test_a_child_cannot_assign_tasks(client, child):
    r = client.post(
        "/api/dashboard/assignments", headers=child,
        json={"child_id": CHILD_1, "lesson_id": "shapes"},
    )
    assert r.status_code == 403


# -------------------------------------------------------------------- rewards
def test_teacher_can_award_a_bonus_and_it_is_counted(client, teacher, child):
    r = client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 15, "reason": "Great effort"},
    )
    assert r.status_code == 201
    assert r.json()["points_awarded"] == 15
    assert r.json()["reward_total"] == 15

    # the child's own view agrees
    assert client.get("/api/dashboard/me", headers=child).json()["points"] == 15


def test_reward_history_is_kept_with_the_reason(client, teacher):
    client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 5, "reason": "Tried hard"},
    )
    report = client.get(
        f"/api/dashboard/children/{CHILD_1}/report", headers=teacher
    ).json()
    assert report["reward_history"][0]["reason"] == "Tried hard"
    assert report["reward_history"][0]["awarded_by"] == "admin"


def test_a_manual_reward_must_explain_itself(client, teacher):
    r = client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 5, "reason": ""},
    )
    assert r.status_code == 422


def test_a_zero_point_reward_is_rejected(client, teacher):
    r = client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 0, "reason": "nothing"},
    )
    assert r.status_code == 422


def test_a_child_cannot_award_rewards(client, child):
    r = client.post(
        "/api/dashboard/rewards", headers=child,
        json={"child_id": CHILD_1, "points": 100, "reason": "self"},
    )
    assert r.status_code == 403


# -------------------------------------------------------------------- reports
def test_child_report_contains_progress_assignments_and_rewards(client, teacher, child):
    client.post(
        "/api/dashboard/assignments", headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "shapes"},
    )
    client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 7, "reason": "Nice work"},
    )
    _shapes(client, child)

    report = client.get(
        f"/api/dashboard/children/{CHILD_1}/report", headers=teacher
    ).json()
    assert report["name"]
    assert report["per_lesson"]["shapes"]["solved"] == _lesson_size(client, teacher)
    assert report["percent"] > 0
    assert report["assignments"][0]["status"] == "completed"
    assert report["reward_history"][0]["points"] == 7
    assert report["recent_items"], "the report should show recent answers"


def test_summary_report_totals(client, teacher, child):
    client.post(
        "/api/dashboard/assignments", headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "shapes"},
    )
    client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 9, "reason": "Good"},
    )
    _shapes(client, child)

    data = client.get("/api/dashboard/reports", headers=teacher).json()
    assert data["totals"]["children"] == 6
    assert data["totals"]["assignments"] == 1
    assert data["totals"]["completed_assignments"] == 1
    assert data["totals"]["points_awarded"] >= 49  # 4 items x 10 + bonus 9
    assert data["recent_rewards"][0]["reason"] == "Good"


def test_a_child_cannot_read_reports(client, child):
    assert client.get("/api/dashboard/reports", headers=child).status_code == 403
    assert (
        client.get(f"/api/dashboard/children/{CHILD_1}/report", headers=child).status_code
        == 403
    )


def test_report_for_unknown_child_is_404(client, teacher):
    r = client.get("/api/dashboard/children/child-999/report", headers=teacher)
    assert r.status_code == 404


# --------------------------------------------------------------------- reset
def test_teacher_can_clear_one_child(client, teacher, child):
    """A teacher fixing a mistake should not need a database client."""
    client.post(
        "/api/dashboard/assignments", headers=teacher,
        json={"child_id": CHILD_1, "lesson_id": "shapes"},
    )
    client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 20, "reason": "Good"},
    )
    _shapes(client, child)

    before = client.get("/api/dashboard/children", headers=teacher).json()
    adi = next(r for r in before if r["child_id"] == CHILD_1)
    assert adi["points"] > 0 and adi["solved_items"] > 0

    r = client.post(
        "/api/dashboard/reset", headers=teacher,
        json={"child_id": CHILD_1, "confirm": True},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["scope"] == CHILD_1
    assert body["answers_deleted"] > 0
    assert body["assignments_deleted"] == 1

    after = client.get("/api/dashboard/children", headers=teacher).json()
    adi = next(r for r in after if r["child_id"] == CHILD_1)
    assert adi["points"] == 0
    assert adi["solved_items"] == 0
    assert adi["percent"] == 0
    assert adi["assigned_count"] == 0
    assert adi["per_lesson"]["shapes"]["solved"] == 0


def test_clearing_one_child_leaves_the_others_alone(client, teacher, child):
    other = client.get("/api/lessons", headers=child).json()
    assert other  # the activity list is reachable

    # Mei Ling gets some progress of her own
    from backend.tests.test_dashboard import _answer  # noqa: PLC0415

    mei = client.post("/api/login/child", json={"user_id": "child-2"}).json()
    mei_headers = {"Authorization": f"Bearer {mei['token']}"}
    item = client.get("/api/lessons/shapes/items/0", headers=mei_headers).json()
    _answer(client, mei_headers, "shapes", item["item_id"])

    client.post(
        "/api/dashboard/reset", headers=teacher,
        json={"child_id": CHILD_1, "confirm": True},
    )
    rows = client.get("/api/dashboard/children", headers=teacher).json()
    mei_row = next(r for r in rows if r["child_id"] == "child-2")
    assert mei_row["solved_items"] == 1


def test_reset_all_clears_every_child(client, teacher, child):
    _shapes(client, child)
    r = client.post(
        "/api/dashboard/reset", headers=teacher,
        json={"child_id": None, "confirm": True},
    )
    assert r.status_code == 200
    assert r.json()["scope"] == "all"
    rows = client.get("/api/dashboard/children", headers=teacher).json()
    assert all(row["solved_items"] == 0 for row in rows)
    assert all(row["points"] == 0 for row in rows)


def test_reset_keeps_the_accounts(client, teacher):
    client.post(
        "/api/dashboard/reset", headers=teacher,
        json={"child_id": None, "confirm": True},
    )
    # everyone can still sign in, and the teacher still can
    assert client.post("/api/login/child", json={"user_id": CHILD_1}).status_code == 200
    assert client.get("/api/dashboard/children", headers=teacher).status_code == 200


def test_reset_requires_confirmation(client, teacher):
    r = client.post("/api/dashboard/reset", headers=teacher, json={"child_id": None})
    assert r.status_code == 400


def test_a_child_cannot_clear_data(client, child):
    r = client.post(
        "/api/dashboard/reset", headers=child,
        json={"child_id": CHILD_1, "confirm": True},
    )
    assert r.status_code == 403


def test_reset_for_unknown_child_is_404(client, teacher):
    r = client.post(
        "/api/dashboard/reset", headers=teacher,
        json={"child_id": "child-999", "confirm": True},
    )
    assert r.status_code == 404


# ------------------------------------------------------------ the item bank
def test_the_bank_offers_several_activities_with_enough_items(client, child):
    lessons = client.get("/api/lessons", headers=child).json()
    assert len(lessons) >= 4
    for lesson in lessons:
        assert lesson["item_count"] >= 8, lesson["lesson_id"]


def test_there_is_a_listening_picture_activity(client, child):
    lessons = {l["lesson_id"]: l for l in client.get("/api/lessons", headers=child).json()}
    assert "picture" in lessons
    assert lessons["picture"]["skill"] == "listening"

    item = client.get("/api/lessons/picture/items/0", headers=child).json()
    # the question asks about a picture, and the picture is shown
    assert "picture" in item["prompt"].lower()
    assert item["visual"]
    # the answers are pictures too, so no reading is required
    assert len(item["choices"]) == 3
    assert all(choice["glyph"] for choice in item["choices"])


def test_picture_choices_are_shuffled_between_items(client, child):
    seen = set()
    for index in range(3):
        item = client.get(f"/api/lessons/picture/items/{index}", headers=child).json()
        seen.add(tuple(c["value"] for c in item["choices"]))
    assert len(seen) > 1, "the correct answer should not always sit in the same place"

def test_points_cannot_be_taken_away(client, teacher):
    """A child with special needs should not lose points to an adult's click."""
    r = client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": -5, "reason": "behaviour"},
    )
    assert r.status_code == 422

    before = client.get("/api/dashboard/children", headers=teacher).json()
    adi = next(x for x in before if x["child_id"] == CHILD_1)
    assert adi["points"] == 0
# ------------------------------------------------------- teacher's questions
def test_a_teacher_can_write_a_question(client, teacher):
    r = client.post(
        "/api/dashboard/questions", headers=teacher,
        json={
            "prompt": "What colour is the sky?",
            "answer": "Blue",
            "distractor_a": "Red",
            "distractor_b": "Green",
            "visual": "CZ",
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert body["prompt"] == "What colour is the sky?"
    assert set(body["choices"]) == {"Blue", "Red", "Green"}


def test_own_questions_get_their_own_chapter(client, teacher, child):
    """The review point: a teacher's questions must not mix with the bank."""
    before = client.get("/api/lessons/chapters", headers=child).json()
    assert all(c["item_count"] > 0 for c in before), "no empty chapter at the start"

    client.post(
        "/api/dashboard/questions", headers=teacher,
        json={
            "prompt": "Which animal says woof?",
            "answer": "Dog",
            "distractor_a": "Cat",
            "distractor_b": "Cow",
        },
    )

    after = client.get("/api/lessons/chapters", headers=child).json()
    teacher_chapter = next(
        c for c in after if c["chapter_id"] == "ch-0"
    )
    assert teacher_chapter["title"] == "From your teacher"
    assert teacher_chapter["item_count"] == 1
    # and the built-in chapters are untouched
    builtin = [c for c in after if c["chapter_id"] != "ch-0"]
    assert [c["item_count"] for c in builtin] == [c["item_count"] for c in before]


def test_a_child_can_answer_a_teacher_question(client, teacher, child):
    created = client.post(
        "/api/dashboard/questions", headers=teacher,
        json={
            "prompt": "How many legs does a dog have?",
            "answer": "4",
            "distractor_a": "2",
            "distractor_b": "6",
        },
    ).json()

    item = client.get("/api/lessons/teacher/items/0", headers=child).json()
    assert item["prompt"] == "How many legs does a dog have?"

    r = client.post(
        "/api/attempts", headers=child,
        json={
            "lesson_id": "teacher",
            "item_id": item["item_id"],
            "answer": "4",
        },
    )
    assert r.status_code == 200
    assert r.json()["correct"] is True
    assert r.json()["points_awarded"] == 10
    assert created["question_id"] == item["item_id"]


def test_a_question_needs_three_different_answers(client, teacher):
    r = client.post(
        "/api/dashboard/questions", headers=teacher,
        json={
            "prompt": "Same answers",
            "answer": "Red",
            "distractor_a": "red",
            "distractor_b": "Blue",
        },
    )
    assert r.status_code == 422


def test_a_teacher_can_delete_a_question(client, teacher, child):
    created = client.post(
        "/api/dashboard/questions", headers=teacher,
        json={
            "prompt": "Temporary",
            "answer": "A",
            "distractor_a": "B",
            "distractor_b": "C",
        },
    ).json()

    r = client.delete(
        f"/api/dashboard/questions/{created['question_id']}", headers=teacher
    )
    assert r.status_code == 204

    chapters = client.get("/api/lessons/chapters", headers=child).json()
    assert all(c["chapter_id"] != "ch-0" for c in chapters), (
        "an empty chapter should not be advertised to the child"
    )


def test_the_builtin_chapters_keep_their_numbers(client, teacher, child):
    """Writing a question must not renumber 'Chapter 1 - Numbers'."""
    before = client.get("/api/lessons/chapters", headers=child).json()
    numbers_before = {c["chapter_id"]: c["number"] for c in before}

    client.post(
        "/api/dashboard/questions", headers=teacher,
        json={
            "prompt": "Does the numbering hold?",
            "answer": "Yes",
            "distractor_a": "No",
            "distractor_b": "Maybe",
        },
    )

    after = client.get("/api/lessons/chapters", headers=child).json()
    for chapter in after:
        if chapter["chapter_id"] in numbers_before:
            assert chapter["number"] == numbers_before[chapter["chapter_id"]], (
                f"{chapter['title']} was renumbered by a teacher's question"
            )

    own = next(c for c in after if c["chapter_id"] == "ch-0")
    assert own["number"] == len(after), "the teacher's chapter comes last"


def test_a_child_cannot_write_questions(client, child):
    r = client.post(
        "/api/dashboard/questions", headers=child,
        json={
            "prompt": "Mine",
            "answer": "A",
            "distractor_a": "B",
            "distractor_b": "C",
        },
    )
    assert r.status_code == 403