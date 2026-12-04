"""Data access for teacher reward adjustments.

Automatic points come from solving items and are stored in ``rewards``. This
table records the manual part — the "teacher management of rewards" that
Assignment 1 attributes to the Reward System — so a report can say who gave
what, and why.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

from ..models.entities import RewardEvent
from .db import connect


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(child_id: str, points: int, reason: str, awarded_by: str) -> RewardEvent:
    event = RewardEvent(
        event_id=secrets.token_urlsafe(8),
        child_id=child_id,
        points=points,
        reason=reason,
        awarded_by=awarded_by,
        awarded_at=_now(),
    )
    with connect() as conn:
        conn.execute(
            "INSERT INTO reward_events "
            "(event_id, child_id, points, reason, awarded_by, awarded_at) "
            "VALUES (?,?,?,?,?,?)",
            (
                event.event_id,
                event.child_id,
                event.points,
                event.reason,
                event.awarded_by,
                event.awarded_at,
            ),
        )
    return event


def for_child(child_id: str, limit: int = 20) -> list[RewardEvent]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM reward_events WHERE child_id=? "
            "ORDER BY awarded_at DESC LIMIT ?",
            (child_id, limit),
        ).fetchall()
    return [_row(r) for r in rows]


def recent(limit: int = 20) -> list[RewardEvent]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM reward_events ORDER BY awarded_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [_row(r) for r in rows]


def clear(child_id: str | None = None) -> int:
    """Delete rows; every child when `child_id` is None."""
    with connect() as conn:
        if child_id is None:
            cur = conn.execute("DELETE FROM reward_events")
        else:
            cur = conn.execute("DELETE FROM reward_events WHERE child_id=?", (child_id,))
        return cur.rowcount

def _row(row) -> RewardEvent:
    return RewardEvent(
        event_id=row["event_id"],
        child_id=row["child_id"],
        points=row["points"],
        reason=row["reason"],
        awarded_by=row["awarded_by"],
        awarded_at=row["awarded_at"],
    )
