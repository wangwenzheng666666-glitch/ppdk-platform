"""Progress service.

Applies the Assignment 1 rules (a retry replaces the earlier answer, success is
only recorded after a correct answer) and turns raw per-item rows into the
completion numbers a teacher actually needs.
"""

from __future__ import annotations

from ..core import registry
from ..models.entities import ProgressEntry
from ..repositories import progress_repo


def record(child_id: str, lesson_id: str, item_id: str, answer: str,
           correct: bool) -> ProgressEntry:
    return progress_repo.upsert_attempt(
        child_id=child_id,
        lesson_id=lesson_id,
        item_id=item_id,
        answer=answer,
        solved=correct,
    )


def for_child(child_id: str) -> list[ProgressEntry]:
    return progress_repo.list_for_child(child_id)


def solved_elsewhere(child_id: str, item_id: str, lesson_id: str) -> bool:
    """Has this child already solved this question under a different lesson?

    The same bank question can appear in more than one test. Completion stays
    per test — a test is finished when its own questions are done — but points
    are paid once per question, otherwise a teacher who reuses a question by
    accident hands out the reward twice.
    """
    return any(
        entry.solved and entry.item_id == item_id and entry.lesson_id != lesson_id
        for entry in for_child(child_id)
    )


def summary(child_id: str) -> dict[str, dict[str, int]]:
    """Per-lesson completion against the activity's real size.

    ``total`` matters: the teacher needs "2 of 4 questions", not "2 of the 2
    questions the child happened to open again".
    """
    counts: dict[str, dict[str, int]] = {}
    for entry in for_child(child_id):
        bucket = counts.setdefault(entry.lesson_id, {"solved": 0, "attempted": 0})
        bucket["attempted"] += 1
        if entry.solved:
            bucket["solved"] += 1

    out: dict[str, dict[str, int]] = {}
    for lesson in registry.all_lessons():
        total = lesson.item_count
        # an activity with no questions has no progress to report, and a hidden
        # one (the question bank) is not something a teacher tracks per child
        if total == 0 or getattr(lesson, "hidden", False):
            continue
        got = counts.get(lesson.lesson_id, {"solved": 0, "attempted": 0})
        solved = min(got["solved"], total)
        out[lesson.lesson_id] = {
            "solved": solved,
            "total": total,
            "attempted": got["attempted"],
            "percent": round(solved / total * 100),
        }
    return out


def overall(child_id: str) -> dict[str, int]:
    """Whole-child completion across every activity."""
    per_lesson = summary(child_id)
    solved = sum(v["solved"] for v in per_lesson.values())
    total = sum(v["total"] for v in per_lesson.values())
    return {
        "solved": solved,
        "total": total,
        "percent": round(solved / total * 100) if total else 0,
    }
