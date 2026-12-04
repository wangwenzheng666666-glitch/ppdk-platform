"""Data access for questions written by a teacher.

These are deliberately stored apart from the built-in activities: the activity
bank lives in code and is versioned with it, while a teacher's own questions are
content that changes during the school year and belongs to the class.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone

from ..models.entities import TeacherQuestion
from .db import connect


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create(prompt: str, answer: str, distractor_a: str, distractor_b: str,
           created_by: str, visual: str | None = None) -> TeacherQuestion:
    record = TeacherQuestion(
        question_id=secrets.token_urlsafe(8),
        prompt=prompt,
        visual=visual,
        answer=answer,
        distractor_a=distractor_a,
        distractor_b=distractor_b,
        created_by=created_by,
        created_at=_now(),
    )
    with connect() as conn:
        conn.execute(
            "INSERT INTO teacher_questions "
            "(question_id, prompt, visual, answer, distractor_a, distractor_b, "
            " created_by, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (
                record.question_id,
                record.prompt,
                record.visual,
                record.answer,
                record.distractor_a,
                record.distractor_b,
                record.created_by,
                record.created_at,
            ),
        )
    return record


def list_all() -> list[TeacherQuestion]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM teacher_questions ORDER BY created_at"
        ).fetchall()
    return [_row(r) for r in rows]


def get(question_id: str) -> TeacherQuestion | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM teacher_questions WHERE question_id=?", (question_id,)
        ).fetchone()
    return _row(row) if row else None


def delete(question_id: str) -> bool:
    with connect() as conn:
        cur = conn.execute(
            "DELETE FROM teacher_questions WHERE question_id=?", (question_id,)
        )
        return cur.rowcount > 0


def count() -> int:
    with connect() as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM teacher_questions").fetchone()
    return int(row["n"])


def _row(row) -> TeacherQuestion:
    return TeacherQuestion(
        question_id=row["question_id"],
        prompt=row["prompt"],
        visual=row["visual"],
        answer=row["answer"],
        distractor_a=row["distractor_a"],
        distractor_b=row["distractor_b"],
        created_by=row["created_by"],
        created_at=row["created_at"],
    )
