"""Literacy activity: hear the word, pick the letter it starts with.

The word is also shown as a picture, so the item is answerable without
reading: the child hears "Ball", sees a ball, and picks B.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


@register
class LiteracyLesson(Lesson):
    lesson_id = "literacy"
    chapter_id = "ch-2"
    chapter_title = "Words and sounds"
    chapter_order = 2
    lesson_order = 10
    title = "First letter"
    skill = "literacy"

    # item_id, spoken word, correct letter, distractor letter, picture
    _ITEMS = (
        ("l-1", "Ball", "B", "D", "\u26BD"),
        ("l-2", "Cat", "C", "T", "\U0001F431"),
        ("l-3", "Sun", "S", "N", "\u2600\uFE0F"),
        ("l-4", "Moon", "M", "W", "\U0001F319"),
        ("l-5", "Fish", "F", "S", "\U0001F41F"),
        ("l-6", "Dog", "D", "G", "\U0001F436"),
        ("l-7", "Tree", "T", "R", "\U0001F333"),
        ("l-8", "House", "H", "N", "\U0001F3E0"),
    )

    def __init__(self) -> None:
        self._answers = {iid: letter for iid, _, letter, _, _ in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, word, correct, other, glyph = self._ITEMS[index]
        # letters are ordered so the correct one is not always first
        pair = sorted((correct, other)) if index % 2 == 0 else sorted((other, correct))
        return Item(
            item_id=iid,
            prompt=f"Which letter does \u201c{word}\u201d start with?",
            audio=f"{self.lesson_id}/{iid}.mp3",
            visual=glyph,
            # the letter shape *is* the answer, so it is drawn large rather than
            # repeated as both a glyph and a label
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
