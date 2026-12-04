"""SQLite connection helper and schema bootstrap.

The database is deliberately plain SQLite: the prototype must run on a
teacher's laptop with no extra service, and the data volume of one centre is
tiny.  Swapping in Postgres later only touches this module.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
from contextlib import contextmanager
from typing import Iterator

_DEFAULT_DB = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "ppdk.db"
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id       TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('child','teacher')),
    avatar        TEXT,
    password_hash TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
    token      TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL,
    created_at TEXT NOT NULL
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

-- manual adjustments made by a teacher; automatic points come from progress
CREATE TABLE IF NOT EXISTS reward_events (
    event_id   TEXT PRIMARY KEY,
    child_id   TEXT NOT NULL,
    points     INTEGER NOT NULL,
    reason     TEXT NOT NULL,
    awarded_by TEXT NOT NULL,
    awarded_at TEXT NOT NULL
);

-- Questions a teacher has put into a test and sent. The bank itself lives in
-- code (core/lessons/lesson_bank); only the selection and the recipients are
-- stored here.
CREATE TABLE IF NOT EXISTS tests (
    test_id    TEXT PRIMARY KEY,
    title      TEXT NOT NULL,
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS test_questions (
    test_id     TEXT NOT NULL,
    question_id TEXT NOT NULL,
    position    INTEGER NOT NULL,
    PRIMARY KEY (test_id, question_id)
);

-- one row per child the test was sent to. Revoking stamps revoked_at rather
-- than deleting, so "who had it and when" stays answerable.
CREATE TABLE IF NOT EXISTS test_assignments (
    test_id     TEXT NOT NULL,
    child_id    TEXT NOT NULL,
    assigned_at TEXT NOT NULL,
    revoked_at  TEXT,
    PRIMARY KEY (test_id, child_id)
);
"""

# Demo credential. Documented in the README; a real deployment would provision
# teacher accounts out of band instead of seeding one.
DEMO_TEACHER_USERNAME = "admin"
DEMO_TEACHER_PASSWORD = "admin123"
# the account name used by an earlier seed; removed on upgrade so the demo has
# exactly one staff login to remember
LEGACY_TEACHER_USERNAME = "teacher-1"

_PBKDF2_ROUNDS = 120_000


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


def hash_password(password: str) -> str:
    """`salt$hash`, both hex. PBKDF2-HMAC-SHA256 from the standard library."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ROUNDS)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored or "$" not in stored:
        return False
    salt_hex, digest_hex = stored.split("$", 1)
    try:
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _PBKDF2_ROUNDS)
    return secrets.compare_digest(candidate.hex(), digest_hex)


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
        # databases created before password login existed need the column added
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
        if "password_hash" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")


def seed_demo_users() -> None:
    """A small class plus one teacher, so the prototype is usable immediately.

    Six children is enough for a dashboard that is not trivially empty, and
    every avatar is distinct so a non-reading child can recognise their own.
    """
    teacher_hash = hash_password(DEMO_TEACHER_PASSWORD)
    # the avatar column holds the file stem in frontend/public/avatars/
    children = [
        ("child-1", "Adi", "child-1"),
        ("child-2", "Mei Ling", "child-2"),
        ("child-3", "Farah", "child-3"),
        ("child-4", "Daniel", "child-4"),
        ("child-5", "Kavitha", "child-5"),
        ("child-6", "Zhi Hao", "child-6"),
    ]
    rows = [(uid, name, "child", avatar, None) for uid, name, avatar in children]
    rows.append((DEMO_TEACHER_USERNAME, "Cikgu Nurul", "teacher", "teacher",
                 teacher_hash))

    with connect() as conn:
        conn.executemany(
            "INSERT OR IGNORE INTO users (user_id, name, role, avatar, password_hash) "
            "VALUES (?,?,?,?,?)",
            rows,
        )
        # make sure an old seeded teacher row can still sign in
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE user_id = ? AND password_hash IS NULL",
            (teacher_hash, DEMO_TEACHER_USERNAME),
        )
        # drop the previous demo staff login so there is only one to remember
        conn.execute(
            "DELETE FROM users WHERE user_id = ?", (LEGACY_TEACHER_USERNAME,)
        )
        # the first child was renamed in review
        conn.execute(
            "UPDATE users SET name = 'Adi' WHERE user_id = 'child-1'"
        )
        # avatars used to be emoji keys; point existing rows at the photographs
        for uid, _name, avatar in children:
            conn.execute(
                "UPDATE users SET avatar = ? WHERE user_id = ?",
                (avatar, uid),
            )
        conn.execute(
            "UPDATE users SET avatar = 'teacher' WHERE user_id = ?",
            (DEMO_TEACHER_USERNAME,),
        )
