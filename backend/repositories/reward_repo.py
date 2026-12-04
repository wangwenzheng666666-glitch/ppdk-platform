"""Data access for reward points."""

from __future__ import annotations

from datetime import datetime, timezone

from ..models.entities import RewardEntry
from .db import connect


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get(child_id: str) -> RewardEntry:
    with connect() as conn:
        row = conn.execute(
            "SELECT child_id, points, updated_at FROM rewards WHERE child_id=?",
            (child_id,),
        ).fetchone()
    if row is None:
        return RewardEntry(child_id=child_id, points=0, updated_at="")
    return RewardEntry(row["child_id"], row["points"], row["updated_at"])


def add_points(child_id: str, points: int) -> RewardEntry:
    """Add points and return the new total.

    Only called by the reward service when an item becomes solved, so a fixed
    number of points cannot be awarded twice for the same item.
    """
    stamp = _now()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO rewards (child_id, points, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(child_id) DO UPDATE SET
                points     = points + excluded.points,
                updated_at = excluded.updated_at
            """,
            (child_id, points, stamp),
        )
    return get(child_id)


def all_rewards() -> list[RewardEntry]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT child_id, points, updated_at FROM rewards ORDER BY points DESC"
        ).fetchall()
    return [RewardEntry(r["child_id"], r["points"], r["updated_at"]) for r in rows]


def clear(child_id: str | None = None) -> int:
    """Delete point totals; every child when ``child_id`` is None."""
    with connect() as conn:
        if child_id is None:
            cur = conn.execute("DELETE FROM rewards")
        else:
            cur = conn.execute("DELETE FROM rewards WHERE child_id=?", (child_id,))
        return cur.rowcount
