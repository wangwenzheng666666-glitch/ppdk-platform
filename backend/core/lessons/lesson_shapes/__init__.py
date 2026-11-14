"""Cognitive activity: recognise a shape from a spoken instruction."""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


@register
class ShapesLesson(Lesson):
    lesson_id = "shapes"
    title = "Find the shape"
    skill = "cognitive"

    # item_id, prompt, correct shape
    _ITEMS = (
        ("s-1", "Find the circle", "circle"),
        ("s-2", "Find the square", "square"),
        ("s-3", "Find the triangle", "triangle"),
        ("s-4", "Find the circle", "circle"),
    )

    _ALL = ("circle", "square", "triangle")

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
                Choice(value=s, label=s.capitalize(), image=f"shapes/{s}.svg")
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
