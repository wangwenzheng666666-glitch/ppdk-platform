"""Shapes: match one, or spot the one that does not belong.

"Matching" and "spotting the odd one out" are the same material used two ways,
and asking only the first made eight near-identical questions. The odd-one-out
items show a set in the picture and ask which member of it is different, so the
child compares before choosing.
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


def _set(*values: str) -> str:
    return " ".join(_GLYPH[v] for v in values)


@register
class ShapeMatchLesson(Lesson):
    lesson_id = "shape-match"
    chapter_id = "ch-3"
    chapter_title = "Shapes"
    chapter_order = 3
    lesson_order = 20
    title = "Match and sort shapes"
    skill = "cognitive"

    # question_id, prompt, picture shown, answer, choices
    _ITEMS = (
        ("m-1", "Which shape is the same as the one above?", CIRCLE, "circle",
         _shapes("circle", "square", "triangle")),
        ("m-2", "Which shape is the same as the one above?", SQUARE, "square",
         _shapes("square", "circle", "triangle")),
        ("m-3", "Which shape is different from the others?", _set("circle", "circle", "square"), "square",
         _shapes("square", "circle", "triangle")),
        ("m-4", "Which shape is the same as the one above?", TRIANGLE, "triangle",
         _shapes("triangle", "circle", "square")),
        ("m-5", "Which shape is different from the others?", _set("square", "square", "triangle"), "triangle",
         _shapes("triangle", "square", "circle")),
        ("m-6", "Which shape is the same as the one above?", CIRCLE, "circle",
         _shapes("circle", "triangle", "square")),
        ("m-7", "Which shape is different from the others?", _set("triangle", "triangle", "circle"), "circle",
         _shapes("circle", "triangle", "square")),
        ("m-8", "Which shape is different from the others?", _set("circle", "square", "square"), "circle",
         _shapes("circle", "square", "triangle")),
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
            hint=None if correct else "Look at every shape before you choose.",
            points=10 if correct else 0,
        )
