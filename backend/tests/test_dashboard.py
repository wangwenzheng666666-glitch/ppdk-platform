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
    assert body["total"] == 4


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
    assert report["per_lesson"]["shapes"]["solved"] == 4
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
