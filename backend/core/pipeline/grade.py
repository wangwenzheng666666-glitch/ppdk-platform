"""Pure grading logic: no database, no web framework.

    lesson + item + answer  ->  GradeResult

Keeping this side-effect free means the activity rules can be unit tested
without starting a server or touching SQLite.
"""

from __future__ import annotations

from ..contracts import GradeResult, Item, Lesson


class UnknownItem(LookupError):
    """Raised when the requested item does not belong to the lesson."""


def find_item(lesson: Lesson, item_id: str) -> Item:
    for index in range(lesson.item_count):
        item = lesson.item(index)
        if item.item_id == item_id:
            return item
    raise UnknownItem(f"{lesson.lesson_id} has no item {item_id!r}")


def grade(lesson: Lesson, item_id: str, answer: str) -> tuple[Item, GradeResult]:
    item = find_item(lesson, item_id)
    return item, lesson.grade(item, answer)
