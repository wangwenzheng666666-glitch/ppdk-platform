"""Shapes: recognise them by name, by side count and by property.

The activity used to ask "Which shape is a circle? Tap it below." eight times with a different target.
Now half of it asks about a property instead — how many sides, which one is
round, which has no corners — which is what the shape names are for.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register

CIRCLE = "\u25CF"
SQUARE = "\u25A0"
TRIANGLE = "\u25B2"

_GLYPH = {"circle": CIRCLE, "square": SQUARE, "triangle": TRIANGLE}


def _shapes(*values: str) -> tuple[Choice, ...]:
    return tuple(
        Choice(value=s, label=s.capitalize(), glyph=_GLYPH[s]) for s in values
    )


def _numbers(*values: int) -> tuple[Choice, ...]:
    return tuple(Choice(value=str(v), label=str(v)) for v in values)


@register
class ShapesLesson(Lesson):
    lesson_id = "shapes"
    chapter_id = "ch-3"
    chapter_title = "Shapes"
    chapter_order = 3
    lesson_order = 10
    title = "Shapes"
    skill = "cognitive"

    # question_id, prompt, picture shown, answer, choices
    _ITEMS = (
        ("s-1", "Which shape is a circle? Tap it below.", None, "circle", _shapes("circle", "square", "triangle")),
        ("s-2", "Which shape is a square? Tap it below.", None, "square", _shapes("square", "circle", "triangle")),
        ("s-3", "How many sides does this shape have?", TRIANGLE, "3", _numbers(3, 4)),
        ("s-4", "Which shape is a triangle? Tap it below.", None, "triangle", _shapes("triangle", "circle", "square")),
        ("s-5", "How many sides does this shape have?", SQUARE, "4", _numbers(3, 4)),
        ("s-6", "Which shape is round like a ball?", None, "circle", _shapes("circle", "square", "triangle")),
        ("s-7", "Which shape has no corners at all?", None, "circle", _shapes("circle", "square", "triangle")),
        ("s-8", "Which shape looks like a roof?", None, "triangle", _shapes("triangle", "circle", "square")),
    )

    def __init__(self) -> None:
        self._answers = {qid: answer for qid, _, _, answer, _ in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        qid, prompt, visual, _answer, choices = self._ITEMS[index]
        rotated = list(choices)
        shift = index % len(rotated)
        rotated = rotated[shift:] + rotated[:shift]
        return Item(
            item_id=qid,
            prompt=prompt,
            visual=visual,
            choices=tuple(rotated),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = self._answers[item.item_id]
        correct = answer.strip().lower() == expected.lower()
        return GradeResult(
            correct=correct,
            hint=None if correct else "Look at the number of sides.",
            points=10 if correct else 0,
        )
