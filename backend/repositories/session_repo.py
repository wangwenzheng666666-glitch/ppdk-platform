"""Data access for sign-in sessions.

A token is issued on a successful sign-in and looked up on every protected
request, so the client never asserts who it is. Sessions live in the database
so a page reload (or a backend restart) does not silently sign everyone out.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

from .db import connect


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    with connect() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at) VALUES (?,?,?)",
            (token, user_id, _now()),
        )
    return token


def user_id_for(token: str) -> str | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT user_id FROM sessions WHERE token = ?", (token,)
        ).fetchone()
    return row["user_id"] if row else None


def revoke(token: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def revoke_all_for(user_id: str) -> None:
    with connect() as conn:
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
