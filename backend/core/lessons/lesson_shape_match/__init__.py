"""Cognitive activity, second step: find the same shape.

The first shapes activity asks the child to follow a spoken name ("find the
circle"). This one shows a shape and asks for its match, so the child has to
hold the shape in mind instead of matching a word to a drawing.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


@register
class ShapeMatchLesson(Lesson):
    lesson_id = "shape-match"
    chapter_id = "ch-3"
    chapter_title = "Shapes"
    chapter_order = 3
    lesson_order = 20
    title = "Find the same shape"
    skill = "cognitive"

    _ALL = ("circle", "square", "triangle")
    _GLYPH = {
        "circle": "\u25CF",
        "square": "\u25A0",
        "triangle": "\u25B2",
    }

    # item_id, the shape shown
    _ITEMS = (
        ("m-1", "circle"),
        ("m-2", "square"),
        ("m-3", "triangle"),
        ("m-4", "circle"),
        ("m-5", "square"),
        ("m-6", "triangle"),
        ("m-7", "square"),
        ("m-8", "circle"),
    )

    def __init__(self) -> None:
        self._answers = {iid: shape for iid, shape in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, shown = self._ITEMS[index]
        # rotate the option order so the answer is not always first
        shift = index % len(self._ALL)
        order = self._ALL[shift:] + self._ALL[:shift]
        return Item(
            item_id=iid,
            prompt="Find the same shape",
            audio=f"{self.lesson_id}/{iid}.mp3",
            visual=self._GLYPH[shown],
            choices=tuple(
                Choice(value=s, label=s.capitalize(), glyph=self._GLYPH[s])
                for s in order
            ),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = self._answers[item.item_id]
        correct = answer.strip().lower() == expected
        return GradeResult(
            correct=correct,
            hint=None if correct else "Look carefully at the shape at the top.",
            points=10 if correct else 0,
        )
