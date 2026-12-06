"""Tests: a teacher's selection of bank questions, sent to children.

Assignment 1 calls this "assign and track tasks". The model here is deliberately
narrow: a teacher never writes questions, only chooses from the bank, puts the
chosen ones into a test, and sends that test to one or more children. A test can
be recalled.

A child sees a sent test as one more activity, whose id is ``test-<test_id>``.
That id is resolved from the database rather than the registry, and resolved
only for a child who actually holds the test, so the assignment cannot be
guessed around.
"""

from __future__ import annotations

from ..core import registry
from ..core.contracts import GradeResult, Item, Lesson
from ..repositories import test_repo, user_repo


class UnknownTest(LookupError):
    pass


class NotAssigned(LookupError):
    """The child tried to open a test that is not theirs."""


class UnknownChild(LookupError):
    """A recipient that is not a child account."""


def bank() -> Lesson:
    lesson = registry.get("bank")
    if lesson is None:  # pragma: no cover - the bank always registers
        raise UnknownTest("question bank is not registered")
    return lesson


def catalogue() -> list[dict]:
    """Every question in the bank, for the teacher's picker."""
    return bank().catalogue()  # type: ignore[attr-defined]


def question_ids() -> list[str]:
    return bank().question_ids()  # type: ignore[attr-defined]


def create(title: str, question_ids: list[str], child_ids: list[str],
           created_by: str) -> dict:
    """Create a test, then send it in the same step."""
    available = question_ids_bank()
    known = set(available)
    chosen = [q for q in question_ids if q in known]
    if not chosen:
        raise ValueError("a test needs at least one question from the bank")
    if len(chosen) != len(set(chosen)):
        raise ValueError("the same question cannot appear twice in one test")

    # every recipient must be a real child account, otherwise the dashboard
    # ends up listing "held by child-999" for somebody who does not exist
    for child_id in child_ids:
        child = user_repo.get(child_id)
        if child is None or child.role != "child":
            raise UnknownChild(child_id)

    # keep the bank's own order, so a test reads in a predictable sequence
    chosen_set = set(chosen)
    ordered = [q for q in available if q in chosen_set]

    test = test_repo.create(title.strip() or "Test", ordered, created_by)
    test_repo.assign(test.test_id, child_ids)
    return test_view(test.test_id)


def question_ids_bank() -> list[str]:
    return bank().question_ids()  # type: ignore[attr-defined]


def test_view(test_id: str) -> dict:
    record = test_repo.get(test_id)
    if record is None:
        raise UnknownTest(test_id)
    rows = test_repo.assignments_for(test_id)
    return {
        "test_id": record.test_id,
        "title": record.title,
        "created_at": record.created_at,
        "created_by": record.created_by,
        "question_count": len(record.question_ids),
        "question_ids": list(record.question_ids),
        "recipients": [
            {
                "child_id": a.child_id,
                "assigned_at": a.assigned_at,
                "revoked_at": a.revoked_at,
                "active": a.revoked_at is None,
            }
            for a in rows
        ],
    }


def all_tests() -> list[dict]:
    return [test_view(t.test_id) for t in test_repo.list_tests()]


def recall(test_id: str, child_id: str) -> bool:
    return test_repo.recall(test_id, child_id)


def delete(test_id: str) -> bool:
    return test_repo.delete(test_id)


def assigned_tests(child_id: str) -> list[dict]:
    """Tests the child currently holds, with how far through each they are."""
    from . import progress_service  # local import keeps the module graph flat

    out = []
    for record in test_repo.active_tests_for_child(child_id):
        lesson_id = f"test-{record.test_id}"
        solved = 0
        for entry in progress_service.for_child(child_id):
            if entry.lesson_id == lesson_id and entry.solved:
                solved += 1
        total = len(record.question_ids)
        out.append(
            {
                "test_id": record.test_id,
                "lesson_id": lesson_id,
                "title": record.title,
                "created_at": record.created_at,
                "solved": min(solved, total),
                "total": total,
                "percent": round(solved / total * 100) if total else 0,
                "complete": total > 0 and solved >= total,
            }
        )
    return out


class AssignedTestLesson(Lesson):
    """A sent test presented as an activity.

    Not registered: it is built on demand from the database, one per test.
    """

    skill = "test"

    def __init__(self, record, question_ids: list[str]) -> None:
        self.lesson_id = f"test-{record.test_id}"
        self.title = record.title
        self._ids = list(question_ids)

    @property
    def item_count(self) -> int:
        return len(self._ids)

    def item(self, index: int) -> Item:
        question = bank().by_id(self._ids[index])  # type: ignore[attr-defined]
        if question is None:
            raise UnknownTest(self._ids[index])
        return question

    def grade(self, item: Item, answer: str) -> GradeResult:
        return bank().grade(item, answer)


def lesson_for(lesson_id: str, child_id: str | None) -> Lesson | None:
    """Resolve ``test-<id>`` for a child who holds the test."""
    if not lesson_id.startswith("test-"):
        return None
    test_id = lesson_id[len("test-"):]
    record = test_repo.get(test_id)
    if record is None:
        return None
    if child_id is not None and not test_repo.is_assigned(test_id, child_id):
        raise NotAssigned(test_id)
    return AssignedTestLesson(record, list(record.question_ids))
