"""Listening and looking: answer a question about a picture.

Every item used to ask "What can you see in the picture?" and differ only by the object.
The pictures stay, the questions vary: name the thing, say where it lives, say
what we do with it, or find the one that matches.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


def _pictures(*options: tuple[str, str, str]) -> tuple[Choice, ...]:
    return tuple(
        Choice(value=value, label=label, glyph=glyph)
        for value, label, glyph in options
    )


@register
class PictureLesson(Lesson):
    lesson_id = "picture"
    chapter_id = "ch-2"
    chapter_title = "Words and sounds"
    chapter_order = 2
    lesson_order = 20
    title = "Look and answer"
    skill = "listening"

    # question_id, prompt, picture shown, answer, choices
    _ITEMS = (
        (
            "p-1", "What can you see in the picture?",
            "\U0001F34E", "Apple",
            _pictures(
                ("Apple", "Apple", "\U0001F34E"),
                ("Ball", "Ball", "\u26BD"),
                ("Car", "Car", "\U0001F697"),
            ),
        ),
        (
            "p-2", "What can you see in the picture?",
            "\U0001F436", "Dog",
            _pictures(
                ("Dog", "Dog", "\U0001F436"),
                ("Cat", "Cat", "\U0001F431"),
                ("Cow", "Cow", "\U0001F42E"),
            ),
        ),
        (
            "p-3", "Where does this animal live?",
            "\U0001F41F", "Water",
            _pictures(
                ("Water", "Water", "\U0001F30A"),
                ("Tree", "Tree", "\U0001F333"),
                ("House", "House", "\U0001F3E0"),
            ),
        ),
        (
            "p-4", "Where does this animal live?",
            "\U0001F426", "Tree",
            _pictures(
                ("Tree", "Tree", "\U0001F333"),
                ("Water", "Water", "\U0001F30A"),
                ("Car", "Car", "\U0001F697"),
            ),
        ),
        (
            "p-5", "What do we do with this one?",
            "\U0001F34E", "Eat it",
            _pictures(
                ("Eat it", "Eat it", "\U0001F374"),
                ("Wear it", "Wear it", "\U0001F455"),
                ("Read it", "Read it", "\U0001F4D6"),
            ),
        ),
        (
            "p-6", "What do we do with this one?",
            "\U0001F455", "Wear it",
            _pictures(
                ("Wear it", "Wear it", "\U0001F455"),
                ("Eat it", "Eat it", "\U0001F374"),
                ("Drive it", "Drive it", "\U0001F697"),
            ),
        ),
        (
            "p-7", "What can you see in the picture?",
            "\U0001F68C", "Bus",
            _pictures(
                ("Bus", "Bus", "\U0001F68C"),
                ("Car", "Car", "\U0001F697"),
                ("Boat", "Boat", "\u26F5"),
            ),
        ),
        (
            "p-8", "Which picture is the same as the one above?",
            "\U0001F431", "Cat",
            _pictures(
                ("Cat", "Cat", "\U0001F431"),
                ("Dog", "Dog", "\U0001F436"),
                ("Cow", "Cow", "\U0001F42E"),
            ),
        ),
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
            hint=None if correct else "Look again, then choose.",
            points=10 if correct else 0,
        )
