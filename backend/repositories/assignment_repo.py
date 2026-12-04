"""Data access for task assignments.

Assignment 1 lists "assignments" among the things the database persists and
"coordinate task assignment and tracking" among the Dashboard Service's
responsibilities, so assignments are a first-class record rather than something
derived from progress.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

from ..models.entities import Assignment
from .db import connect


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def assign(child_id: str, lesson_id: str, assigned_by: str,
           note: str | None = None) -> Assignment:
    """Assign an activity to a child; assigning twice updates the same record."""
    stamp = _now()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO assignments
                (assignment_id, child_id, lesson_id, assigned_by, assigned_at, note)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(child_id, lesson_id) DO UPDATE SET
                assigned_by = excluded.assigned_by,
                assigned_at = excluded.assigned_at,
                note        = excluded.note
            """,
            (
                secrets.token_urlsafe(8),
                child_id,
                lesson_id,
                assigned_by,
                stamp,
                note,
            ),
        )
    found = get(child_id, lesson_id)
    assert found is not None
    return found


def get(child_id: str, lesson_id: str) -> Assignment | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM assignments WHERE child_id=? AND lesson_id=?",
            (child_id, lesson_id),
        ).fetchone()
    return _row(row) if row else None


def for_child(child_id: str) -> list[Assignment]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM assignments WHERE child_id=? ORDER BY assigned_at",
            (child_id,),
        ).fetchall()
    return [_row(r) for r in rows]


def all_assignments() -> list[Assignment]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM assignments ORDER BY assigned_at"
        ).fetchall()
    return [_row(r) for r in rows]


def remove(child_id: str, lesson_id: str) -> bool:
    with connect() as conn:
        cur = conn.execute(
            "DELETE FROM assignments WHERE child_id=? AND lesson_id=?",
            (child_id, lesson_id),
        )
        return cur.rowcount > 0


def clear(child_id: str | None = None) -> int:
    """Delete rows; every child when `child_id` is None."""
    with connect() as conn:
        if child_id is None:
            cur = conn.execute("DELETE FROM assignments")
        else:
            cur = conn.execute("DELETE FROM assignments WHERE child_id=?", (child_id,))
        return cur.rowcount

def _row(row) -> Assignment:
    return Assignment(
        assignment_id=row["assignment_id"],
        child_id=row["child_id"],
        lesson_id=row["lesson_id"],
        assigned_by=row["assigned_by"],
        assigned_at=row["assigned_at"],
        note=row["note"],
    )
