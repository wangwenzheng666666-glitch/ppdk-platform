"""Cognitive activity: recognise a shape from a spoken instruction.

The answers are drawn as shapes rather than named, because a child who cannot
read "triangle" can still recognise one.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


@register
class ShapesLesson(Lesson):
    lesson_id = "shapes"
    chapter_id = "ch-3"
    chapter_title = "Shapes"
    chapter_order = 3
    lesson_order = 10
    title = "Find the shape"
    skill = "cognitive"

    # item_id, prompt, correct shape
    _ITEMS = (
        ("s-1", "Find the circle", "circle"),
        ("s-2", "Find the square", "square"),
        ("s-3", "Find the triangle", "triangle"),
        ("s-4", "Find the circle", "circle"),
        ("s-5", "Find the square", "square"),
        ("s-6", "Find the triangle", "triangle"),
        ("s-7", "Find the circle", "circle"),
        ("s-8", "Find the square", "square"),
    )

    _ALL = ("circle", "square", "triangle")
    _GLYPH = {
        "circle": "\u25CF",
        "square": "\u25A0",
        "triangle": "\u25B2",
    }

    def __init__(self) -> None:
        self._answers = {iid: shape for iid, _, shape in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, prompt, _ = self._ITEMS[index]
        return Item(
            item_id=iid,
            prompt=prompt,
            audio=f"{self.lesson_id}/{iid}.mp3",
            choices=tuple(
                Choice(value=s, label=s.capitalize(), glyph=self._GLYPH[s])
                for s in self._ALL
            ),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = self._answers[item.item_id]
        correct = answer.strip().lower() == expected
        return GradeResult(
            correct=correct,
            hint=None if correct else "Look at the number of sides.",
            points=10 if correct else 0,
        )
