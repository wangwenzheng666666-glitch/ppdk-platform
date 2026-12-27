"""The question bank, tests, rewards, reports and the data reset.

Assignment 1 asks for "assign and track tasks" and "manage rewards". A teacher
never writes questions: they choose from the bank, put the chosen ones into a
test, and send that test to one or more children. These tests pin that model
down, including the parts that must not leak (a child opening someone else's
test).
"""

from __future__ import annotations

from backend.core import registry

CHILD_1 = "child-1"
CHILD_2 = "child-2"


def _bank():
    lesson = registry.get("bank")
    assert lesson is not None
    return lesson


def _bank_question(index: int = 0) -> dict:
    return _bank().item(index)  # type: ignore[attr-defined]


def _correct_for(item: dict) -> str:
    """The right answer for a question, worked out locally."""
    question = _bank().by_id(item["item_id"])  # type: ignore[attr-defined]
    assert question is not None
    for choice in question.choices:
        if _bank().grade(question, choice.value).correct:  # type: ignore[attr-defined]
            return choice.value
    raise AssertionError(f"no correct choice for {item['item_id']}")


def _answer(client, headers, lesson_id: str, item_id: str, value: str):
    return client.post(
        "/api/attempts",
        headers=headers,
        json={"lesson_id": lesson_id, "item_id": item_id, "answer": value},
    )


def _make_test(client, teacher, question_ids=None, child_ids=None, title="Test 1"):
    return client.post(
        "/api/dashboard/tests",
        headers=teacher,
        json={
            "title": title,
            "question_ids": question_ids if question_ids is not None else ["b-1", "b-2"],
            "child_ids": child_ids if child_ids is not None else [CHILD_1],
        },
    )


# ------------------------------------------------------------------ the bank
def test_the_bank_has_at_least_24_questions(client, teacher):
    bank = client.get("/api/dashboard/bank", headers=teacher).json()
    assert len(bank) >= 24
    categories = {q["category"] for q in bank}
    assert {"counting", "comparing", "sorting", "shapes"} <= categories
    for question in bank:
        # counting offers two numbers; the rest offer three pictures
        assert len(question["choices"]) >= 2
        values = [c["value"] for c in question["choices"]]
        assert question["answer"] in values


def test_the_bank_asks_more_than_one_kind_of_question(client, teacher):
    """Reported from use: the questions only swapped the noun.

    Eighteen "how many X?" items differing by one emoji is not a bank, it is one
    question repeated. The pool must vary what it asks.
    """
    bank = client.get("/api/dashboard/bank", headers=teacher).json()
    stems = {q["prompt"] for q in bank}
    assert len(stems) >= len(bank) * 0.6, (
        f"only {len(stems)} distinct question stems across {len(bank)} questions"
    )
    # and the count-type questions must not dominate
    counting = sum(1 for q in bank if q["prompt"].startswith("How many"))
    assert counting <= len(bank) // 2


def test_every_bank_question_is_answerable_without_reading(client, teacher):
    """The same rule as the curriculum: these children cannot read.

    Reported from use: 'How many cups?' with no cups on screen. Every question
    must show either something to look at or pictures on the buttons.
    """
    bank = client.get("/api/dashboard/bank", headers=teacher).json()
    unreadable = [
        q["prompt"]
        for q in bank
        if not q.get("visual") and not all(c.get("glyph") for c in q["choices"])
    ]
    assert unreadable == [], f"these questions need a picture: {unreadable}"


def test_a_counting_answer_agrees_with_the_picture(client, teacher):
    """Reported from use: five cups were on screen, five was marked wrong.

    The answer had been taken from the first choice rather than from what is
    drawn, which was wrong for seven of the eight counting questions.
    """
    bank = client.get("/api/dashboard/bank", headers=teacher).json()
    for question in bank:
        if question["category"] != "counting":
            continue
        shown = len(question["visual"] or "")
        assert str(shown) == question["answer"], (
            f"{question['prompt']} shows {shown} but expects "
            f"{question['answer']}"
        )
        offered = [c["value"] for c in question["choices"]]
        assert question["answer"] in offered


def test_a_child_cannot_browse_the_bank(client, child):
    assert client.get("/api/dashboard/bank", headers=child).status_code == 403


def test_the_bank_is_not_one_of_the_chapters(client, child):
    """The bank is a pool, not something a child can open and browse."""
    chapters = client.get("/api/lessons/chapters", headers=child).json()
    assert all("bank" not in c["chapter_id"] for c in chapters)
    lesson_ids = [
        l["lesson_id"] for c in chapters for l in c["lessons"]
    ]
    assert "bank" not in lesson_ids


# -------------------------------------------------------------------- tests
def test_a_teacher_sends_a_test_to_one_child(client, teacher, child):
    r = _make_test(client, teacher)
    assert r.status_code == 201
    body = r.json()
    assert body["question_count"] == 2
    assert [x["child_id"] for x in body["recipients"]] == [CHILD_1]
    assert body["recipients"][0]["active"] is True

    # the child sees it as its own chapter, after the curriculum
    chapters = client.get("/api/lessons/chapters", headers=child).json()
    own = chapters[-1]
    assert own["title"] == "From your teacher"
    assert own["lessons"][0]["lesson_id"] == f"test-{body['test_id']}"


def test_a_test_can_go_to_several_children_at_once(client, teacher):
    body = _make_test(client, teacher, child_ids=[CHILD_1, CHILD_2]).json()
    assert {r["child_id"] for r in body["recipients"]} == {CHILD_1, CHILD_2}

    mei = client.post("/api/login/child", json={"user_id": CHILD_2}).json()
    headers = {"Authorization": f"Bearer {mei['token']}"}
    chapters = client.get("/api/lessons/chapters", headers=headers).json()
    assert chapters[-1]["title"] == "From your teacher"


def test_a_child_with_no_test_sees_only_the_curriculum(client, child):
    chapters = client.get("/api/lessons/chapters", headers=child).json()
    assert all(c["chapter_id"] != "ch-teacher" for c in chapters)


def test_a_child_can_answer_a_sent_question(client, teacher, child):
    body = _make_test(client, teacher).json()
    lesson_id = f"test-{body['test_id']}"

    item = client.get(f"/api/lessons/{lesson_id}/items/0", headers=child).json()
    assert item["item_id"] == "b-1"

    r = _answer(client, child, lesson_id, item["item_id"], _correct_for(item))
    assert r.status_code == 200
    assert r.json()["correct"] is True
    assert r.json()["points_awarded"] == 10

    # progress is tracked against the test, and shows on the child's list
    chapters = client.get("/api/lessons/chapters", headers=child).json()
    own = chapters[-1]
    assert own["lessons"][0]["item_count"] == 2


def test_a_test_can_be_recalled_from_one_child(client, teacher, child):
    body = _make_test(client, teacher, child_ids=[CHILD_1, CHILD_2]).json()
    test_id = body["test_id"]

    r = client.post(
        f"/api/dashboard/tests/{test_id}/recall",
        headers=teacher,
        json={"child_id": CHILD_1},
    )
    assert r.status_code == 200
    assert any(not x["active"] for x in r.json()["recipients"])

    # the child can no longer see it, or open it
    chapters = client.get("/api/lessons/chapters", headers=child).json()
    assert all(c["chapter_id"] != "ch-teacher" for c in chapters)
    assert (
        client.get(f"/api/lessons/test-{test_id}/items/0", headers=child).status_code
        == 404
    )

    # the other child still has it
    mei = client.post("/api/login/child", json={"user_id": CHILD_2}).json()
    other = {"Authorization": f"Bearer {mei['token']}"}
    assert client.get(f"/api/lessons/test-{test_id}/items/0", headers=other).status_code == 200


def test_a_child_cannot_open_someone_elses_test(client, teacher, child):
    body = _make_test(client, teacher, child_ids=[CHILD_2]).json()
    # child-1 was not a recipient
    assert (
        client.get(f"/api/lessons/test-{body['test_id']}/items/0", headers=child).status_code
        == 404
    )


def test_a_teacher_can_delete_a_test(client, teacher, child):
    body = _make_test(client, teacher).json()
    r = client.delete(f"/api/dashboard/tests/{body['test_id']}", headers=teacher)
    assert r.status_code == 204
    chapters = client.get("/api/lessons/chapters", headers=child).json()
    assert all(c["chapter_id"] != "ch-teacher" for c in chapters)


def test_a_test_needs_at_least_one_real_question(client, teacher):
    r = _make_test(client, teacher, question_ids=["not-a-question"])
    assert r.status_code == 422


def test_a_child_cannot_send_a_test(client, child):
    r = client.post(
        "/api/dashboard/tests",
        headers=child,
        json={"title": "mine", "question_ids": ["b-1"], "child_ids": [CHILD_1]},
    )
    assert r.status_code == 403


def test_the_teacher_sees_who_holds_each_test(client, teacher):
    _make_test(client, teacher, child_ids=[CHILD_1, CHILD_2], title="Week 3")
    tests = client.get("/api/dashboard/tests", headers=teacher).json()
    week3 = next(t for t in tests if t["title"] == "Week 3")
    assert len(week3["recipients"]) == 2
    assert all(r["active"] for r in week3["recipients"])


# -------------------------------------------------------------------- rewards
def test_teacher_can_award_a_bonus_and_it_is_counted(client, teacher, child):
    r = client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 15, "reason": "Great effort"},
    )
    assert r.status_code == 201
    assert r.json()["points_awarded"] == 15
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


def test_points_cannot_be_taken_away(client, teacher):
    """A child with special needs should not lose points to an adult's click."""
    r = client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": -5, "reason": "behaviour"},
    )
    assert r.status_code == 422


def test_a_child_cannot_award_rewards(client, child):
    r = client.post(
        "/api/dashboard/rewards", headers=child,
        json={"child_id": CHILD_1, "points": 100, "reason": "self"},
    )
    assert r.status_code == 403


# -------------------------------------------------------------------- reports
def test_child_report_contains_progress_tests_and_rewards(client, teacher):
    _make_test(client, teacher)
    client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 7, "reason": "Nice work"},
    )
    report = client.get(
        f"/api/dashboard/children/{CHILD_1}/report", headers=teacher
    ).json()
    assert report["name"]
    assert len(report["tests"]) == 1
    assert report["tests"][0]["total"] == 2
    assert report["reward_history"][0]["points"] == 7


def test_dashboard_reports_completion_against_the_activity_size(client, child, teacher):
    lesson = client.get("/api/lessons", headers=child).json()[0]
    rows = client.get("/api/dashboard/children", headers=teacher).json()
    row = next(r for r in rows if r["child_id"] == CHILD_1)
    assert row["per_chapter"]
    assert row["total_items"] >= lesson["item_count"]


def test_a_child_cannot_read_reports(client, child):
    assert client.get("/api/dashboard/reports", headers=child).status_code == 403
    assert (
        client.get(f"/api/dashboard/children/{CHILD_1}/report", headers=child).status_code
        == 403
    )


def test_report_for_unknown_child_is_404(client, teacher):
    assert (
        client.get("/api/dashboard/children/child-999/report", headers=teacher).status_code
        == 404
    )


# ---------------------------------------------------------------------- reset
def test_teacher_can_clear_one_child(client, teacher, child):
    _make_test(client, teacher)
    client.post(
        "/api/dashboard/rewards", headers=teacher,
        json={"child_id": CHILD_1, "points": 20, "reason": "Good"},
    )
    body = client.post(
        "/api/dashboard/reset", headers=teacher,
        json={"child_id": CHILD_1, "confirm": True},
    ).json()
    assert body["scope"] == CHILD_1
    assert body["tests_deleted"] == 1

    chapters = client.get("/api/lessons/chapters", headers=child).json()
    assert all(c["chapter_id"] != "ch-teacher" for c in chapters)


def test_reset_keeps_the_accounts(client, teacher):
    client.post(
        "/api/dashboard/reset", headers=teacher,
        json={"child_id": None, "confirm": True},
    )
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

def test_a_child_cannot_open_a_bank_question_directly(client, child):
    """Found by sweeping the API: the bank was hidden from the lists but the
    item endpoint still answered, and answering it paid points."""
    assert client.get("/api/lessons/bank/items/0", headers=child).status_code == 404


def test_a_child_cannot_earn_points_from_the_bank(client, child):
    before = client.get("/api/dashboard/me", headers=child).json()["points"]
    r = client.post(
        "/api/attempts", headers=child,
        json={"lesson_id": "bank", "item_id": "b-1", "answer": "5"},
    )
    assert r.status_code == 404
    after = client.get("/api/dashboard/me", headers=child).json()["points"]
    assert after == before, "a question nobody sent must not pay points"
def test_a_test_cannot_be_sent_to_a_child_who_does_not_exist(client, teacher):
    """Found by probing: a ghost recipient was accepted and stored."""
    r = _make_test(client, teacher, child_ids=["child-999"])
    assert r.status_code == 404
    assert client.get("/api/dashboard/tests", headers=teacher).json() == []


def test_the_same_question_does_not_pay_twice_across_tests(client, teacher, child):
    """A teacher reusing a question must not hand out the reward twice."""
    created_a = _make_test(client, teacher, question_ids=["b-2"], title="A").json()
    lesson_a = f"test-{created_a['test_id']}"
    item = client.get(f"/api/lessons/{lesson_a}/items/0", headers=child).json()
    right = _correct_for(item)

    r1 = _answer(client, child, lesson_a, item["item_id"], right)
    assert r1.json()["points_awarded"] == 10

    created_b = _make_test(client, teacher, question_ids=["b-2"], title="B").json()
    lesson_b = f"test-{created_b['test_id']}"
    r2 = client.post(
        "/api/attempts", headers=child,
        json={"lesson_id": lesson_b, "item_id": item["item_id"], "answer": right},
    )
    assert r2.status_code == 200
    assert r2.json()["correct"] is True, "the answer is still right"
    assert r2.json()["points_awarded"] == 0, "but it must not pay twice"
def test_a_test_answer_shows_its_question_not_its_id(client, teacher, child):
    """Found by probing: the record read 'b-2' where the teacher expects the
    question, because a sent test is not in the registry."""
    created = _make_test(client, teacher, question_ids=["b-2"], title="Record check").json()
    lesson = "test-" + created["test_id"]
    item = client.get(f"/api/lessons/{lesson}/items/0", headers=child).json()
    right = _correct_for(item)
    client.post(
        "/api/attempts", headers=child,
        json={"lesson_id": lesson, "item_id": item["item_id"], "answer": right},
    )

    report = client.get(
        "/api/dashboard/children/child-1/report", headers=teacher
    ).json()
    entry = next(
        e for e in report["recent_items"] if e["lesson_id"] == lesson
    )
    assert entry["prompt"] != item["item_id"], "the record still shows the raw id"
    assert "chairs" in entry["prompt"].lower()