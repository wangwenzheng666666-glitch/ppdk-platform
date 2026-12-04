"""The second question bank: material a teacher may hand out.

These 24 questions are *not* part of the curriculum a child sees on arrival.
They sit in a pool, and a child only meets the ones a teacher has put into a
test and sent — see ``services.test_service``.

Nothing here is authored from the application: a teacher selects from this bank,
which keeps the content fixed and reviewable.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


@register
class BankLesson(Lesson):
    lesson_id = "bank"
    title = "Question bank"
    skill = "bank"

    # hidden from the chapter list: a child never browses this directly
    hidden = True

    # item_id, category, prompt, correct answer, two distractors
    _ITEMS = (
        # ---- counting (8)
        ("b-1", "counting", "How many birds?", "3", "2", "4"),
        ("b-2", "counting", "How many cups?", "5", "4", "6"),
        ("b-3", "counting", "How many shoes?", "2", "1", "3"),
        ("b-4", "counting", "How many trees?", "4", "3", "5"),
        ("b-5", "counting", "How many chairs?", "6", "5", "7"),
        ("b-6", "counting", "How many bananas?", "3", "2", "5"),
        ("b-7", "counting", "How many keys?", "7", "6", "8"),
        ("b-8", "counting", "How many eggs?", "4", "2", "6"),
        # ---- words (8)
        ("b-9", "words", "Which animal says meow?", "Cat", "Dog", "Cow"),
        ("b-10", "words", "Which one do we drink?", "Water", "Sand", "Stone"),
        ("b-11", "words", "Which one is red?", "Apple", "Leaf", "Sky"),
        ("b-12", "words", "Which one can fly?", "Bird", "Fish", "Cat"),
        ("b-13", "words", "Which one is cold?", "Ice", "Fire", "Sun"),
        ("b-14", "words", "Which one do we wear?", "Shirt", "Chair", "Plate"),
        ("b-15", "words", "Which one has wheels?", "Car", "Tree", "House"),
        ("b-16", "words", "Which one is soft?", "Pillow", "Rock", "Glass"),
        # ---- shapes (8)
        ("b-17", "shapes", "Which shape is round?", "Circle", "Square", "Triangle"),
        ("b-18", "shapes", "Which shape has 3 sides?", "Triangle", "Circle", "Square"),
        ("b-19", "shapes", "Which shape has 4 sides?", "Square", "Circle", "Triangle"),
        ("b-20", "shapes", "Which shape is like a ball?", "Circle", "Square", "Triangle"),
        ("b-21", "shapes", "Which shape has no corners?", "Circle", "Square", "Triangle"),
        ("b-22", "shapes", "Which shape is like a box?", "Square", "Circle", "Triangle"),
        ("b-23", "shapes", "Which shape is like a roof?", "Triangle", "Circle", "Square"),
        ("b-24", "shapes", "Which shape has the most sides?", "Square", "Circle", "Triangle"),
    )

    def __init__(self) -> None:
        self._by_id = {iid: (cat, prompt, ans, a, b) for iid, cat, prompt, ans, a, b in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, category, prompt, answer, other_a, other_b = self._ITEMS[index]
        choices = [answer, other_a, other_b]
        shift = index % len(choices)
        choices = choices[shift:] + choices[:shift]
        return Item(
            item_id=iid,
            prompt=prompt,
            audio=f"{self.lesson_id}/{iid}.mp3",
            choices=tuple(Choice(value=c, label=c) for c in choices),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        record = self._by_id.get(item.item_id)
        if record is None:
            return GradeResult(correct=False, hint="Try again.", points=0)
        expected = record[2]
        correct = answer.strip().lower() == expected.strip().lower()
        return GradeResult(
            correct=correct,
            hint=None if correct else "Not that one. Read it once more.",
            points=10 if correct else 0,
        )

    # ---- helpers used by the dashboard -------------------------------
    def catalogue(self) -> list[dict]:
        """Every question, for the teacher's picker."""
        return [
            {
                "question_id": iid,
                "category": category,
                "prompt": prompt,
                "answer": answer,
                "choices": [answer, other_a, other_b],
            }
            for iid, category, prompt, answer, other_a, other_b in self._ITEMS
        ]

    def question_ids(self) -> list[str]:
        return [iid for iid, *_ in self._ITEMS]

    def by_id(self, question_id: str) -> Item | None:
        for index, (iid, *_rest) in enumerate(self._ITEMS):
            if iid == question_id:
                return self.item(index)
        return None
