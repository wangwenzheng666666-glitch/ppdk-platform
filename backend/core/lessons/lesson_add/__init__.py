"""Numeracy, second step: how many altogether?

Counting asks the child to recite a quantity; this asks them to combine two
groups, which is the next thing after counting. The two groups are separated by
an em space so they read as "these, then those" rather than one long row.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register

GAP = "\u2003"  # em space: keeps the two groups visually apart


@register
class AddLesson(Lesson):
    lesson_id = "add"
    chapter_id = "ch-1"
    chapter_title = "Numbers"
    chapter_order = 1
    lesson_order = 20
    title = "How many altogether?"
    skill = "numeracy"

    # item_id, prompt, left count, right count, glyph, the wrong option
    _ITEMS = (
        ("a-1", "How many altogether?", 2, 1, "\U0001F34E", 4),
        ("a-2", "How many altogether?", 1, 2, "\u2B50", 2),
        ("a-3", "How many altogether?", 2, 2, "\U0001F388", 3),
        ("a-4", "How many altogether?", 3, 1, "\U0001F986", 3),
        ("a-5", "How many altogether?", 1, 1, "\U0001F370", 3),
        ("a-6", "How many altogether?", 3, 2, "\U0001F41F", 4),
        ("a-7", "How many altogether?", 2, 3, "\U0001F338", 4),
        ("a-8", "How many altogether?", 3, 3, "\U0001F697", 5),
    )

    def __init__(self) -> None:
        self._answers = {iid: left + right for iid, _, left, right, _, _ in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, prompt, left, right, glyph, wrong = self._ITEMS[index]
        total = left + right
        pair = sorted((total, wrong)) if index % 2 == 0 else sorted((wrong, total))
        return Item(
            item_id=iid,
            prompt=prompt,
            audio=f"{self.lesson_id}/{iid}.mp3",
            visual=f"{glyph * left}{GAP}{glyph * right}",
            choices=tuple(Choice(value=str(v), label=str(v)) for v in pair),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = self._answers[item.item_id]
        correct = answer.strip() == str(expected)
        return GradeResult(
            correct=correct,
            hint=None if correct else "Count the first group, then keep counting.",
            points=10 if correct else 0,
        )
