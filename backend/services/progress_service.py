"""Progress service: applies the assignment rule that a retry replaces the
earlier answer and that success is only recorded after a correct answer."""

from __future__ import annotations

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


def summary(child_id: str) -> dict[str, dict[str, int]]:
    """Per-lesson solved/total counters for the dashboard."""
    out: dict[str, dict[str, int]] = {}
    for entry in for_child(child_id):
        bucket = out.setdefault(entry.lesson_id, {"solved": 0, "attempted": 0})
        bucket["attempted"] += 1
        if entry.solved:
            bucket["solved"] += 1
    return out
