"""SQLite connection helper and schema bootstrap.

The database is deliberately plain SQLite: the prototype must run on a
teacher's laptop with no extra service, and the data volume of one centre is
tiny.  Swapping in Postgres later only touches this module.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from typing import Iterator

_DEFAULT_DB = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "ppdk.db"
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    name    TEXT NOT NULL,
    role    TEXT NOT NULL CHECK (role IN ('child','teacher')),
    avatar  TEXT
);

CREATE TABLE IF NOT EXISTS progress (
    child_id     TEXT NOT NULL,
    lesson_id    TEXT NOT NULL,
    item_id      TEXT NOT NULL,
    attempts     INTEGER NOT NULL DEFAULT 0,
    solved       INTEGER NOT NULL DEFAULT 0,
    final_answer TEXT,
    updated_at   TEXT NOT NULL,
    PRIMARY KEY (child_id, lesson_id, item_id)
);

CREATE TABLE IF NOT EXISTS rewards (
    child_id   TEXT PRIMARY KEY,
    points     INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);
"""


def db_path() -> str:
    """Resolved at call time so tests can redirect the database."""
    return os.environ.get("PPDK_DB", _DEFAULT_DB)


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    path = db_path()
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def seed_demo_users() -> None:
    """Two children and one teacher so the prototype is usable immediately."""
    rows = [
        ("child-1", "Aiman", "child", "avatar-cat"),
        ("child-2", "Mei Ling", "child", "avatar-rabbit"),
        ("teacher-1", "Cikgu Nurul", "teacher", None),
    ]
    with connect() as conn:
        conn.executemany(
            "INSERT OR IGNORE INTO users (user_id, name, role, avatar) VALUES (?,?,?,?)",
            rows,
        )
