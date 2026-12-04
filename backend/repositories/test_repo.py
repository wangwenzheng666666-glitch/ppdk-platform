"""Data access for tests: a selection of bank questions sent to children."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

from ..models.entities import Test, TestAssignment
from .db import connect


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create(title: str, question_ids: list[str], created_by: str) -> Test:
    test = Test(
        test_id=secrets.token_urlsafe(6),
        title=title,
        created_by=created_by,
        created_at=_now(),
        question_ids=list(question_ids),
    )
    with connect() as conn:
        conn.execute(
            "INSERT INTO tests (test_id, title, created_by, created_at) "
            "VALUES (?,?,?,?)",
            (test.test_id, test.title, test.created_by, test.created_at),
        )
        conn.executemany(
            "INSERT INTO test_questions (test_id, question_id, position) "
            "VALUES (?,?,?)",
            [(test.test_id, qid, i) for i, qid in enumerate(question_ids)],
        )
    return test


def get(test_id: str) -> Test | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM tests WHERE test_id=?", (test_id,)).fetchone()
        if row is None:
            return None
        questions = [
            r["question_id"]
            for r in conn.execute(
                "SELECT question_id FROM test_questions WHERE test_id=? "
                "ORDER BY position",
                (test_id,),
            ).fetchall()
        ]
    return Test(
        test_id=row["test_id"],
        title=row["title"],
        created_by=row["created_by"],
        created_at=row["created_at"],
        question_ids=questions,
    )


def list_tests() -> list[Test]:
    with connect() as conn:
        rows = conn.execute("SELECT test_id FROM tests ORDER BY created_at").fetchall()
    return [t for t in (get(r["test_id"]) for r in rows) if t is not None]


def delete(test_id: str) -> bool:
    with connect() as conn:
        conn.execute("DELETE FROM test_questions WHERE test_id=?", (test_id,))
        conn.execute("DELETE FROM test_assignments WHERE test_id=?", (test_id,))
        cur = conn.execute("DELETE FROM tests WHERE test_id=?", (test_id,))
        return cur.rowcount > 0


def assign(test_id: str, child_ids: list[str]) -> int:
    """Send the test to children; re-sending to a child un-revokes it."""
    stamp = _now()
    with connect() as conn:
        for child_id in child_ids:
            conn.execute(
                "INSERT INTO test_assignments (test_id, child_id, assigned_at, revoked_at) "
                "VALUES (?,?,?,NULL) "
                "ON CONFLICT(test_id, child_id) DO UPDATE SET "
                "  assigned_at = excluded.assigned_at, revoked_at = NULL",
                (test_id, child_id, stamp),
            )
    return len(child_ids)


def recall(test_id: str, child_id: str) -> bool:
    """Take the test away from one child, keeping the record."""
    with connect() as conn:
        cur = conn.execute(
            "UPDATE test_assignments SET revoked_at=? "
            "WHERE test_id=? AND child_id=? AND revoked_at IS NULL",
            (_now(), test_id, child_id),
        )
        return cur.rowcount > 0


def assignments_for(test_id: str) -> list[TestAssignment]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM test_assignments WHERE test_id=? ORDER BY assigned_at",
            (test_id,),
        ).fetchall()
    return [_assignment(r) for r in rows]


def active_tests_for_child(child_id: str) -> list[Test]:
    """Tests a child can currently see, oldest first."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT t.test_id FROM tests t JOIN test_assignments a "
            "  ON a.test_id = t.test_id "
            "WHERE a.child_id=? AND a.revoked_at IS NULL "
            "ORDER BY t.created_at",
            (child_id,),
        ).fetchall()
    return [t for t in (get(r["test_id"]) for r in rows) if t is not None]


def is_assigned(test_id: str, child_id: str) -> bool:
    with connect() as conn:
        row = conn.execute(
            "SELECT 1 FROM test_assignments "
            "WHERE test_id=? AND child_id=? AND revoked_at IS NULL",
            (test_id, child_id),
        ).fetchone()
    return row is not None


def _assignment(row) -> TestAssignment:
    return TestAssignment(
        test_id=row["test_id"],
        child_id=row["child_id"],
        assigned_at=row["assigned_at"],
        revoked_at=row["revoked_at"],
    )
