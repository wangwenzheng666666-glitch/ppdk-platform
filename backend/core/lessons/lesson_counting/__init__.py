"""Numeracy activity: counting, then comparing what was counted.

The objects are part of the item — a child who cannot read "how many apples?" has
nothing to count otherwise.

This used to be ten copies of "how many X?" differing only in the object. A
drill has its place, but most of the lesson now asks the child to *use* the count
they just made: which group has more, which has fewer.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register

GAP = "\u2003"  # em space, keeps two groups visibly apart


def _numbers(*values: int) -> tuple[Choice, ...]:
    """Numbers stay as numerals: they are the one symbol set we teach directly."""
    return tuple(Choice(value=str(v), label=str(v)) for v in values)


def _groups(*options: tuple[str, str, str]) -> tuple[Choice, ...]:
    return tuple(
        Choice(value=value, label=label, glyph=glyph)
        for value, label, glyph in options
    )


@register
class CountingLesson(Lesson):
    lesson_id = "counting"
    chapter_id = "ch-1"
    chapter_title = "Numbers"
    chapter_order = 1
    lesson_order = 10
    title = "Count and compare"
    skill = "numeracy"

    # item_id, prompt, visual, answer, choices
    _ITEMS = (
        ("c-1", "How many apples can you see in the picture?", "\U0001F34E" * 2, "2", _numbers(2, 3)),
        ("c-2", "How many stars can you see in the picture?", "\u2B50" * 3, "3", _numbers(1, 3)),
        ("c-3", "How many ducks can you see in the picture?", "\U0001F986", "1", _numbers(1, 2)),
        (
            "c-4",
            "Which group has more? Tap the group below.",
            "\U0001F34E" * 3 + GAP + "\U0001F34C" * 2,
            "Apples",
            _groups(
                ("Apples", "Apples", "\U0001F34E"),
                ("Bananas", "Bananas", "\U0001F34C"),
            ),
        ),
        ("c-5", "How many balloons can you see in the picture?", "\U0001F388" * 4, "4", _numbers(3, 4)),
        (
            "c-6",
            "Which group has fewer? Tap the group below.",
            "\U0001F41F" * 3 + GAP + "\U0001F986",
            "Ducks",
            _groups(
                ("Ducks", "Ducks", "\U0001F986"),
                ("Fish", "Fish", "\U0001F41F"),
            ),
        ),
        ("c-7", "How many cakes can you see in the picture?", "\U0001F370" * 2, "2", _numbers(2, 4)),
        ("c-8", "How many flowers can you see in the picture?", "\U0001F338" * 5, "5", _numbers(4, 5)),
        (
            "c-9",
            "Which group has more? Tap the group below.",
            "\u2B50" * 4 + GAP + "\U0001F319" * 2,
            "Stars",
            _groups(
                ("Stars", "Stars", "\u2B50"),
                ("Moons", "Moons", "\U0001F319"),
            ),
        ),
        ("c-10", "How many cars can you see in the picture?", "\U0001F697" * 3, "3", _numbers(3, 5)),
    )

    def __init__(self) -> None:
        self._answers = {iid: answer for iid, _, _, answer, _ in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, prompt, visual, _answer, choices = self._ITEMS[index]
        rotated = list(choices)
        shift = index % len(rotated)
        rotated = rotated[shift:] + rotated[:shift]
        return Item(
            item_id=iid,
            prompt=prompt,
            visual=visual,
            choices=tuple(rotated),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = self._answers[item.item_id]
        if expected.isdigit():
            correct = answer.strip() == expected
            hint = "Count them again, one at a time."
        else:
            correct = answer.strip().lower() == expected.lower()
            hint = "Look at both groups before you choose."
        return GradeResult(
            correct=correct,
            hint=None if correct else hint,
            points=10 if correct else 0,
        )
