"""Literacy activity: pick the first letter of a spoken word."""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


@register
class LiteracyLesson(Lesson):
    lesson_id = "literacy"
    title = "First letter"
    skill = "literacy"

    # item_id, spoken word, correct letter, distractor letter
    _ITEMS = (
        ("l-1", "Ball", "B", "D"),
        ("l-2", "Cat", "C", "T"),
        ("l-3", "Sun", "S", "N"),
        ("l-4", "Moon", "M", "W"),
    )

    def __init__(self) -> None:
        self._answers = {iid: letter for iid, _, letter, _ in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, word, correct, other = self._ITEMS[index]
        # letters are ordered so the correct one is not always first
        pair = sorted((correct, other)) if index % 2 == 0 else sorted((other, correct))
        return Item(
            item_id=iid,
            prompt=f"Which letter does \u201c{word}\u201d start with?",
            audio=f"{self.lesson_id}/{iid}.mp3",
            choices=tuple(Choice(value=c, label=c) for c in pair),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = self._answers[item.item_id]
        correct = answer.strip().upper() == expected
        return GradeResult(
            correct=correct,
            hint=None if correct else f"Listen again. It starts with {expected}.",
            points=10 if correct else 0,
        )
