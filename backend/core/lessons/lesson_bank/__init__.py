"""The second question bank: material a teacher may hand out.

These 24 questions are *not* part of the curriculum a child sees on arrival.
They sit in a pool, and a child only meets the ones a teacher has put into a
test and sent — see ``services.test_service``.

Every question is answerable without reading, because the same rule applies here
as in the curriculum: the children this product is for cannot read the prompt.
Counting questions show the objects to count, and the other two kinds answer
with pictures.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


def _count_choices(*numbers: int) -> tuple[Choice, ...]:
    return tuple(Choice(value=str(n), label=str(n)) for n in numbers)


def _picture_choices(*options: tuple[str, str, str]) -> tuple[Choice, ...]:
    """options are (value, label, glyph)."""
    return tuple(
        Choice(value=value, label=label, glyph=glyph)
        for value, label, glyph in options
    )


@register
class BankLesson(Lesson):
    lesson_id = "bank"
    title = "Question bank"
    skill = "bank"

    # hidden from the chapter list: a child never browses this directly
    hidden = True

    # Counting: item_id, prompt, glyph, the true count, the two numbers offered.
    # The count is stated explicitly and the choices are checked against it —
    # taking "the first choice" as the answer was a real defect: it marked the
    # correct count wrong for seven of these eight questions.
    _COUNTING = (
        ("b-1", "How many cups?", "\u2615", 5, (4, 5)),
        ("b-2", "How many birds?", "\U0001F426", 3, (2, 3)),
        ("b-3", "How many shoes?", "\U0001F45F", 2, (1, 2)),
        ("b-4", "How many trees?", "\U0001F333", 4, (3, 4)),
        ("b-5", "How many chairs?", "\U0001FA91", 6, (5, 6)),
        ("b-6", "How many bananas?", "\U0001F34C", 3, (3, 4)),
        ("b-7", "How many keys?", "\U0001F511", 7, (6, 7)),
        ("b-8", "How many eggs?", "\U0001F95A", 4, (2, 4)),
    )

    # Everything else answers with a picture, so the choice itself is readable
    _PICTURE = (
        (
            "b-9",
            "words",
            "Which animal says meow?",
            _picture_choices(
                ("Cat", "Cat", "\U0001F431"),
                ("Dog", "Dog", "\U0001F436"),
                ("Cow", "Cow", "\U0001F42E"),
            ),
        ),
        (
            "b-10",
            "words",
            "Which one do we drink?",
            _picture_choices(
                ("Water", "Water", "\U0001F4A7"),
                ("Sand", "Sand", "\U0001F3D6"),
                ("Stone", "Stone", "\U0001FAA8"),
            ),
        ),
        (
            "b-11",
            "words",
            "Which one is red?",
            _picture_choices(
                ("Apple", "Apple", "\U0001F34E"),
                ("Leaf", "Leaf", "\U0001F343"),
                ("Sky", "Sky", "\u2601"),
            ),
        ),
        (
            "b-12",
            "words",
            "Which one can fly?",
            _picture_choices(
                ("Bird", "Bird", "\U0001F426"),
                ("Fish", "Fish", "\U0001F41F"),
                ("Cat", "Cat", "\U0001F431"),
            ),
        ),
        (
            "b-13",
            "words",
            "Which one is cold?",
            _picture_choices(
                ("Ice", "Ice", "\U0001F9CA"),
                ("Fire", "Fire", "\U0001F525"),
                ("Sun", "Sun", "\u2600"),
            ),
        ),
        (
            "b-14",
            "words",
            "Which one do we wear?",
            _picture_choices(
                ("Shirt", "Shirt", "\U0001F455"),
                ("Chair", "Chair", "\U0001FA91"),
                ("Plate", "Plate", "\U0001F37D"),
            ),
        ),
        (
            "b-15",
            "words",
            "Which one has wheels?",
            _picture_choices(
                ("Car", "Car", "\U0001F697"),
                ("Tree", "Tree", "\U0001F333"),
                ("House", "House", "\U0001F3E0"),
            ),
        ),
        (
            "b-16",
            "words",
            "Which one is soft?",
            _picture_choices(
                ("Pillow", "Pillow", "\U0001F6CF"),
                ("Rock", "Rock", "\U0001FAA8"),
                ("Glass", "Glass", "\U0001F943"),
            ),
        ),
        (
            "b-17",
            "shapes",
            "Which shape is round?",
            _picture_choices(
                ("Circle", "Circle", "\u25CF"),
                ("Square", "Square", "\u25A0"),
                ("Triangle", "Triangle", "\u25B2"),
            ),
        ),
        (
            "b-18",
            "shapes",
            "Which shape has 3 sides?",
            _picture_choices(
                ("Triangle", "Triangle", "\u25B2"),
                ("Circle", "Circle", "\u25CF"),
                ("Square", "Square", "\u25A0"),
            ),
        ),
        (
            "b-19",
            "shapes",
            "Which shape has 4 sides?",
            _picture_choices(
                ("Square", "Square", "\u25A0"),
                ("Circle", "Circle", "\u25CF"),
                ("Triangle", "Triangle", "\u25B2"),
            ),
        ),
        (
            "b-20",
            "shapes",
            "Which shape is like a ball?",
            _picture_choices(
                ("Circle", "Circle", "\u25CF"),
                ("Square", "Square", "\u25A0"),
                ("Triangle", "Triangle", "\u25B2"),
            ),
        ),
        (
            "b-21",
            "shapes",
            "Which shape has no corners?",
            _picture_choices(
                ("Circle", "Circle", "\u25CF"),
                ("Square", "Square", "\u25A0"),
                ("Triangle", "Triangle", "\u25B2"),
            ),
        ),
        (
            "b-22",
            "shapes",
            "Which shape is like a box?",
            _picture_choices(
                ("Square", "Square", "\u25A0"),
                ("Circle", "Circle", "\u25CF"),
                ("Triangle", "Triangle", "\u25B2"),
            ),
        ),
        (
            "b-23",
            "shapes",
            "Which shape is like a roof?",
            _picture_choices(
                ("Triangle", "Triangle", "\u25B2"),
                ("Circle", "Circle", "\u25CF"),
                ("Square", "Square", "\u25A0"),
            ),
        ),
        (
            "b-24",
            "shapes",
            "Which shape has the most sides?",
            _picture_choices(
                ("Square", "Square", "\u25A0"),
                ("Circle", "Circle", "\u25CF"),
                ("Triangle", "Triangle", "\u25B2"),
            ),
        ),
    )

    def __init__(self) -> None:
        self._all: list[dict] = []
        answers: dict[str, str] = {}

        for iid, prompt, glyph, count, offered in self._COUNTING:
            if count not in offered:
                raise ValueError(
                    f"{iid}: the count {count} is not among the choices {offered}"
                )
            answers[iid] = str(count)
            self._all.append(
                {
                    "question_id": iid,
                    "category": "counting",
                    "prompt": prompt,
                    "visual": glyph * count,
                    "choices": _count_choices(*offered),
                }
            )

        for iid, category, prompt, choices in self._PICTURE:
            # for picture questions the first choice really is the answer
            answers[iid] = choices[0].value
            self._all.append(
                {
                    "question_id": iid,
                    "category": category,
                    "prompt": prompt,
                    "visual": None,
                    "choices": choices,
                }
            )

        self._answers = answers

    @property
    def item_count(self) -> int:
        return len(self._all)

    def item(self, index: int) -> Item:
        entry = self._all[index]
        choices = list(entry["choices"])
        # rotate so the right answer is not always in the same place
        shift = index % len(choices)
        choices = choices[shift:] + choices[:shift]
        return Item(
            item_id=entry["question_id"],
            prompt=entry["prompt"],
            audio=f"{self.lesson_id}/{entry['question_id']}.mp3",
            visual=entry["visual"],
            choices=tuple(choices),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = self._answers.get(item.item_id)
        if expected is None:
            return GradeResult(correct=False, hint="Try again.", points=0)
        correct = answer.strip().lower() == expected.strip().lower()
        return GradeResult(
            correct=correct,
            hint=None if correct else "Not that one. Have another look.",
            points=10 if correct else 0,
        )

    # ---- helpers used by the dashboard -------------------------------
    def catalogue(self) -> list[dict]:
        """Every question, for the teacher's picker.

        The picture is included: a teacher choosing between "How many cups?"
        and "How many birds?" should see what the child will see.
        """
        return [
            {
                "question_id": entry["question_id"],
                "category": entry["category"],
                "prompt": entry["prompt"],
                "visual": entry["visual"],
                "answer": self._answers[entry["question_id"]],
                "choices": [
                    {"value": c.value, "label": c.label, "glyph": c.glyph}
                    for c in entry["choices"]
                ],
            }
            for entry in self._all
        ]

    def question_ids(self) -> list[str]:
        return [entry["question_id"] for entry in self._all]

    def by_id(self, question_id: str) -> Item | None:
        for index, entry in enumerate(self._all):
            if entry["question_id"] == question_id:
                return self.item(index)
        return None
