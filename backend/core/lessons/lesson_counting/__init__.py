"""Numeracy activity: count the objects and pick the right number."""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


def _num_choices(*values: int) -> tuple[Choice, ...]:
    return tuple(Choice(value=str(v), label=str(v)) for v in values)


@register
class CountingLesson(Lesson):
    lesson_id = "counting"
    title = "Count the apples"
    skill = "numeracy"

    _ITEMS = (
        ("c-1", "How many apples?", 2, (2, 3)),
        ("c-2", "How many stars?", 3, (1, 3)),
        ("c-3", "How many ducks?", 1, (1, 2)),
        ("c-4", "How many balloons?", 4, (3, 4)),
        ("c-5", "How many cakes?", 2, (2, 4)),
    )

    def __init__(self) -> None:
        self._answers = {iid: ans for iid, _, ans, _ in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, prompt, _, numerals = self._ITEMS[index]
        return Item(
            item_id=iid,
            prompt=prompt,
            audio=f"{self.lesson_id}/{iid}.mp3",
            choices=_num_choices(*numerals),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = self._answers[item.item_id]
        correct = answer.strip() == str(expected)
        return GradeResult(
            correct=correct,
            hint=None if correct else "Count them again, one at a time.",
            points=10 if correct else 0,
        )
