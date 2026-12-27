"""Literacy activity: hear or see a word, and work with its first letter.

Two directions alternate, because they are different skills: hearing a word and
naming its first letter, and hearing a letter and finding the picture that starts
with it. The second is the harder one, which is why it comes after the first.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


def _letters(*values: str) -> tuple[Choice, ...]:
    # the letter shape *is* the answer, so it is drawn large, not repeated
    return tuple(Choice(value=v, label=v) for v in values)


def _pictures(*options: tuple[str, str, str]) -> tuple[Choice, ...]:
    return tuple(
        Choice(value=value, label=label, glyph=glyph)
        for value, label, glyph in options
    )


@register
class LiteracyLesson(Lesson):
    lesson_id = "literacy"
    chapter_id = "ch-2"
    chapter_title = "Words and sounds"
    chapter_order = 2
    lesson_order = 10
    title = "Letters and sounds"
    skill = "literacy"

    # question_id, prompt, visual, answer, choices
    _ITEMS = (
        (
            "l-1", "Which letter does the word “Ball” start with?",
            "\u26BD", "B", _letters("B", "D"),
        ),
        (
            "l-2", "Which letter does the word “Cat” start with?",
            "\U0001F431", "C", _letters("C", "T"),
        ),
        (
            "l-3", "Which picture starts with the letter B?",
            None, "Ball",
            _pictures(
                ("Ball", "Ball", "\u26BD"),
                ("Cat", "Cat", "\U0001F431"),
                ("Sun", "Sun", "\u2600"),
            ),
        ),
        (
            "l-4", "Which picture starts with the letter S?",
            None, "Sun",
            _pictures(
                ("Sun", "Sun", "\u2600"),
                ("Moon", "Moon", "\U0001F319"),
                ("Dog", "Dog", "\U0001F436"),
            ),
        ),
        (
            "l-5", "Which letter does the word “Sun” start with?",
            "\u2600", "S", _letters("S", "N"),
        ),
        (
            "l-6", "Which picture starts with the letter M?",
            None, "Moon",
            _pictures(
                ("Moon", "Moon", "\U0001F319"),
                ("Fish", "Fish", "\U0001F41F"),
                ("Tree", "Tree", "\U0001F333"),
            ),
        ),
        (
            "l-7", "Which letter does the word “Dog” start with?",
            "\U0001F436", "D", _letters("D", "G"),
        ),
        (
            "l-8", "Which picture starts with the letter T?",
            None, "Tree",
            _pictures(
                ("Tree", "Tree", "\U0001F333"),
                ("Fish", "Fish", "\U0001F41F"),
                ("House", "House", "\U0001F3E0"),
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
        if len(expected) == 1:
            hint = f"Listen again. It starts with {expected}."
        else:
            hint = f"Listen again. {expected} starts with {expected[0]}."
        return GradeResult(
            correct=correct,
            hint=None if correct else hint,
            points=10 if correct else 0,
        )
