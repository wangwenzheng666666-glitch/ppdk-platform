"""Data access for users (children and teachers)."""

from __future__ import annotations

from ..models.entities import User
from .db import connect


def get(user_id: str) -> User | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT user_id, name, role, avatar FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    if row is None:
        return None
    return User(
        user_id=row["user_id"],
        name=row["name"],
        role=row["role"],
        avatar=row["avatar"],
    )


def password_hash(user_id: str) -> str | None:
    """The stored `salt$hash` for a user, or None when they have no password."""
    with connect() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return row["password_hash"] if row else None


def list_children() -> list[User]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT user_id, name, role, avatar FROM users "
            "WHERE role = 'child' ORDER BY name"
        ).fetchall()
    return [
        User(r["user_id"], r["name"], r["role"], r["avatar"]) for r in rows
    ]
