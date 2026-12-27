"""Numeracy: combine two groups, or work out how many more are needed.

Both are addition, asked two ways. Eight copies of "How many are there altogether in the picture?" was a
drill with one instruction; the second half asks the child to count what is
missing to reach a total, which needs the same idea used backwards.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register

GAP = "\u2003"  # em space, keeps the two groups visibly apart


def _numbers(*values: int) -> tuple[Choice, ...]:
    return tuple(Choice(value=str(v), label=str(v)) for v in values)


@register
class AddLesson(Lesson):
    lesson_id = "add"
    chapter_id = "ch-1"
    chapter_title = "Numbers"
    chapter_order = 1
    lesson_order = 20
    title = "Add and complete"
    skill = "numeracy"

    # question_id, prompt, picture, answer, choices
    _ITEMS = (
        ("a-1", "How many are there altogether in the picture?", "\U0001F34E" * 2 + GAP + "\U0001F34E", "3",
         _numbers(3, 4)),
        ("a-2", "How many are there altogether in the picture?", "\u2B50" + GAP + "\u2B50" * 2, "3",
         _numbers(2, 3)),
        ("a-3", "How many more do you need to make 4?", "\U0001F34E" * 2, "2", _numbers(2, 3)),
        ("a-4", "How many are there altogether in the picture?", "\U0001F388" * 2 + GAP + "\U0001F388" * 2, "4",
         _numbers(3, 4)),
        ("a-5", "How many more do you need to make 4?", "\U0001F986", "3", _numbers(2, 3)),
        ("a-6", "How many more do you need to make 5?", "\U0001F986" * 2, "3", _numbers(3, 4)),
        ("a-7", "How many more do you need to make 5?", "\U0001F41F" * 2, "3", _numbers(3, 4)),
        ("a-8", "How many are there altogether in the picture?", "\U0001F338" * 2 + GAP + "\U0001F338" * 3, "5",
         _numbers(4, 5)),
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
        correct = answer.strip() == expected
        hint = (
            "Count the first group, then keep counting."
            if item.prompt.startswith("How many altogether")
            else "Count what is there, then count up to the total."
        )
        return GradeResult(
            correct=correct,
            hint=None if correct else hint,
            points=10 if correct else 0,
        )
