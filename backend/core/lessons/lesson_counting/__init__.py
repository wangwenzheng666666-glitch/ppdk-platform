"""Numeracy activity: count the objects and pick the right number.

The objects themselves are part of the item — a child who cannot read
"how many apples?" has nothing to count otherwise.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


def _num_choices(*values: int) -> tuple[Choice, ...]:
    """Numbers stay as numerals: they are the one symbol set we teach directly."""
    return tuple(Choice(value=str(v), label=str(v)) for v in values)


@register
class CountingLesson(Lesson):
    lesson_id = "counting"
    chapter_id = "ch-1"
    chapter_title = "Numbers"
    chapter_order = 1
    lesson_order = 10
    title = "Count the apples"
    skill = "numeracy"

    # item_id, spoken/printed question, correct count, choice pair, object
    _ITEMS = (
        ("c-1", "How many apples?", 2, (2, 3), "\U0001F34E"),
        ("c-2", "How many stars?", 3, (1, 3), "\u2B50"),
        ("c-3", "How many ducks?", 1, (1, 2), "\U0001F986"),
        ("c-4", "How many balloons?", 4, (3, 4), "\U0001F388"),
        ("c-5", "How many cakes?", 2, (2, 4), "\U0001F370"),
        ("c-6", "How many flowers?", 5, (4, 5), "\U0001F338"),
        ("c-7", "How many cars?", 3, (3, 5), "\U0001F697"),
        ("c-8", "How many fish?", 6, (5, 6), "\U0001F41F"),
        ("c-9", "How many pencils?", 4, (2, 4), "\u270F\uFE0F"),
        ("c-10", "How many butterflies?", 5, (3, 5), "\U0001F98B"),
    )

    def __init__(self) -> None:
        self._answers = {iid: ans for iid, _, ans, _, _ in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, prompt, count, numerals, glyph = self._ITEMS[index]
        return Item(
            item_id=iid,
            prompt=prompt,
            audio=f"{self.lesson_id}/{iid}.mp3",
            # the stimulus: exactly the objects that must be counted
            visual=glyph * count,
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
