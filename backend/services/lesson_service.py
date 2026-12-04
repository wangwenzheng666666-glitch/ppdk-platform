"""One place that turns a ``lesson_id`` into a Lesson.

Most activities come from the registry. A test comes from the database, and
only for a child who was actually sent it, so the check happens here once rather
than in every caller.
"""

from __future__ import annotations

from ..core import registry
from ..core.contracts import Lesson
from . import test_service


class LessonNotVisible(LookupError):
    """The lesson exists but was not sent to this user."""


def resolve(lesson_id: str, user_id: str | None = None) -> Lesson | None:
    registered = registry.get(lesson_id)
    if registered is not None:
        return registered
    try:
        return test_service.lesson_for(lesson_id, user_id)
    except test_service.NotAssigned as exc:
        raise LessonNotVisible(lesson_id) from exc
