"""Data access for per-item progress."""

from __future__ import annotations

from datetime import datetime, timezone

from ..models.entities import ProgressEntry
from .db import connect


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get(child_id: str, lesson_id: str, item_id: str) -> ProgressEntry | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT child_id, lesson_id, item_id, attempts, solved, "
            "final_answer, updated_at FROM progress "
            "WHERE child_id=? AND lesson_id=? AND item_id=?",
            (child_id, lesson_id, item_id),
        ).fetchone()
    return _row(row) if row else None


def upsert_attempt(
    child_id: str, lesson_id: str, item_id: str, answer: str, solved: bool
) -> ProgressEntry:
    """Record one submission.

    Assignment 1's rule: the latest final submitted result replaces the
    earlier answer, and success is only recorded once the answer is correct.
    """
    stamp = _now()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO progress
                (child_id, lesson_id, item_id, attempts, solved, final_answer, updated_at)
            VALUES (?, ?, ?, 1, ?, ?, ?)
            ON CONFLICT(child_id, lesson_id, item_id) DO UPDATE SET
                attempts     = attempts + 1,
                solved       = excluded.solved,
                final_answer = excluded.final_answer,
                updated_at   = excluded.updated_at
            """,
            (child_id, lesson_id, item_id, 1 if solved else 0, answer, stamp),
        )
    entry = get(child_id, lesson_id, item_id)
    assert entry is not None
    return entry


def list_for_child(child_id: str) -> list[ProgressEntry]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT child_id, lesson_id, item_id, attempts, solved, "
            "final_answer, updated_at FROM progress WHERE child_id=? "
            "ORDER BY lesson_id, item_id",
            (child_id,),
        ).fetchall()
    return [_row(r) for r in rows]


def _row(row) -> ProgressEntry:
    return ProgressEntry(
        child_id=row["child_id"],
        lesson_id=row["lesson_id"],
        item_id=row["item_id"],
        attempts=row["attempts"],
        solved=bool(row["solved"]),
        final_answer=row["final_answer"],
        updated_at=row["updated_at"],
    )
