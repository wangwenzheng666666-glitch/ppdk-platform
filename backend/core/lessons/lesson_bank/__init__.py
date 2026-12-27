"""The second question bank: material a teacher may hand out.

These 24 questions are *not* part of the curriculum a child sees on arrival.
They sit in a pool, and a child only meets the ones a teacher has put into a
test and sent — see ``services.test_service``.

Two rules shape every question here:

* answerable without reading — the counting ones show the objects, the rest
  answer with pictures;
* varied in what they *ask*, not only in which object they name. A bank of
  eighteen "how many X?" questions differing by one emoji teaches nothing about
  the question, so the pool covers counting, comparing, sorting by category,
  sorting by function, habitat, shape properties and matching.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register

GAP = "\u2003"  # em space, keeps two groups visibly apart


def _pictures(*options: tuple[str, str, str]) -> tuple[Choice, ...]:
    """options are (value, label, glyph)."""
    return tuple(
        Choice(value=value, label=label, glyph=glyph)
        for value, label, glyph in options
    )


def _numbers(*values: int) -> tuple[Choice, ...]:
    return tuple(Choice(value=str(v), label=str(v)) for v in values)


@register
class BankLesson(Lesson):
    lesson_id = "bank"
    title = "Question bank"
    skill = "bank"

    # hidden from the chapter list: a child never browses this directly
    hidden = True

    # question_id, category, prompt, visual, answer, choices
    _ITEMS = (
        # ---- counting: how many ---------------------------------------
        (
            "b-1", "counting", "How many cups can you see in the picture?",
            "\u2615" * 5, "5", _numbers(4, 5),
        ),
        (
            "b-2", "counting", "How many chairs can you see in the picture?",
            "\U0001FA91" * 6, "6", _numbers(5, 6),
        ),
        (
            "b-3", "counting", "How many keys can you see in the picture?",
            "\U0001F511" * 7, "7", _numbers(6, 7),
        ),
        # ---- comparing: more and fewer --------------------------------
        (
            "b-4", "comparing", "Which group has more? Tap the group below.",
            "\U0001F34E" * 3 + GAP + "\U0001F34C" * 2,
            "Apples",
            _pictures(
                ("Apples", "Apples", "\U0001F34E"),
                ("Bananas", "Bananas", "\U0001F34C"),
            ),
        ),
        (
            "b-5", "comparing", "Which group has more? Tap the group below.",
            "\u2B50" * 4 + GAP + "\U0001F319" * 2,
            "Stars",
            _pictures(
                ("Stars", "Stars", "\u2B50"),
                ("Moons", "Moons", "\U0001F319"),
            ),
        ),
        (
            "b-6", "comparing", "Which group has fewer? Tap the group below.",
            "\U0001F41F" * 3 + GAP + "\U0001F986",
            "Ducks",
            _pictures(
                ("Ducks", "Ducks", "\U0001F986"),
                ("Fish", "Fish", "\U0001F41F"),
            ),
        ),
        (
            "b-7", "comparing", "Which group has fewer? Tap the group below.",
            "\U0001F697" * 2 + GAP + "\U0001F68C" * 3,
            "Cars",
            _pictures(
                ("Cars", "Cars", "\U0001F697"),
                ("Buses", "Buses", "\U0001F68C"),
            ),
        ),
        # ---- sorting: the odd one out ---------------------------------
        (
            "b-8", "sorting", "Which one is different from the others?",
            "\U0001F431\U0001F436\U0001F42D\U0001F34E",
            "Apple",
            _pictures(
                ("Apple", "Apple", "\U0001F34E"),
                ("Cat", "Cat", "\U0001F431"),
                ("Dog", "Dog", "\U0001F436"),
            ),
        ),
        (
            "b-9", "sorting", "Which one is different from the others?",
            "\u25CF \u25CF \u25CF \u25A0",
            "Square",
            _pictures(
                ("Square", "Square", "\u25A0"),
                ("Circle", "Circle", "\u25CF"),
                ("Triangle", "Triangle", "\u25B2"),
            ),
        ),
        (
            "b-10", "sorting", "Which one is different from the others?",
            "\U0001F34E\U0001F34E\U0001F34C\U0001F34E",
            "Banana",
            _pictures(
                ("Banana", "Banana", "\U0001F34C"),
                ("Apple", "Apple", "\U0001F34E"),
                ("Grapes", "Grapes", "\U0001F347"),
            ),
        ),
        # ---- categories: what kind of thing is it ---------------------
        (
            "b-11", "categories", "Which one of these is an animal?",
            None, "Dog",
            _pictures(
                ("Dog", "Dog", "\U0001F436"),
                ("Car", "Car", "\U0001F697"),
                ("Bread", "Bread", "\U0001F35E"),
            ),
        ),
        (
            "b-12", "categories", "Which one of these is food?",
            None, "Bread",
            _pictures(
                ("Bread", "Bread", "\U0001F35E"),
                ("Shoe", "Shoe", "\U0001F45F"),
                ("Door", "Door", "\U0001F6AA"),
            ),
        ),
        (
            "b-13", "categories", "Which one of these is a vehicle?",
            None, "Bus",
            _pictures(
                ("Bus", "Bus", "\U0001F68C"),
                ("Fish", "Fish", "\U0001F41F"),
                ("Tree", "Tree", "\U0001F333"),
            ),
        ),
        # ---- function: what is it used for ----------------------------
        (
            "b-14", "function", "What do we use to eat our food?",
            None, "Fork",
            _pictures(
                ("Fork", "Fork", "\U0001F374"),
                ("Soap", "Soap", "\U0001F9FC"),
                ("Bed", "Bed", "\U0001F6CF"),
            ),
        ),
        (
            "b-15", "function", "What do we use to wash our hands?",
            None, "Soap",
            _pictures(
                ("Soap", "Soap", "\U0001F9FC"),
                ("Book", "Book", "\U0001F4DA"),
                ("Key", "Key", "\U0001F511"),
            ),
        ),
        (
            "b-16", "function", "What do we use to write on paper?",
            None, "Pencil",
            _pictures(
                ("Pencil", "Pencil", "\u270F"),
                ("Banana", "Banana", "\U0001F34C"),
                ("Car", "Car", "\U0001F697"),
            ),
        ),
        # ---- place: where does it belong ------------------------------
        (
            "b-17", "place", "Where does a fish live?",
            None, "Water",
            _pictures(
                ("Water", "Water", "\U0001F30A"),
                ("Mountain", "Mountain", "\U0001F3D4"),
                ("Tree", "Tree", "\U0001F333"),
            ),
        ),
        (
            "b-18", "place", "Where does a bird live?",
            None, "Tree",
            _pictures(
                ("Tree", "Tree", "\U0001F333"),
                ("Water", "Water", "\U0001F30A"),
                ("Car", "Car", "\U0001F697"),
            ),
        ),
        # ---- shape properties -----------------------------------------
        (
            "b-19", "shapes", "How many sides does this shape have?",
            "\u25B2", "3", _numbers(3, 4),
        ),
        (
            "b-20", "shapes", "How many sides does this shape have?",
            "\u25A0", "4", _numbers(3, 4),
        ),
        (
            "b-21", "shapes", "Which shape has three sides?",
            None, "Triangle",
            _pictures(
                ("Triangle", "Triangle", "\u25B2"),
                ("Circle", "Circle", "\u25CF"),
                ("Square", "Square", "\u25A0"),
            ),
        ),
        # ---- matching and size ----------------------------------------
        (
            "b-22", "shapes", "Which shape is the same as the one above?",
            "\u25CF", "Circle",
            _pictures(
                ("Circle", "Circle", "\u25CF"),
                ("Square", "Square", "\u25A0"),
                ("Triangle", "Triangle", "\u25B2"),
            ),
        ),
        (
            "b-23", "comparing", "Which one is bigger than the others?",
            None, "Elephant",
            _pictures(
                ("Elephant", "Elephant", "\U0001F418"),
                ("Mouse", "Mouse", "\U0001F42D"),
                ("Ant", "Ant", "\U0001F41C"),
            ),
        ),
        (
            "b-24", "comparing", "Which one is taller than the others?",
            None, "Tree",
            _pictures(
                ("Tree", "Tree", "\U0001F333"),
                ("Seedling", "Seedling", "\U0001F331"),
                ("Mushroom", "Mushroom", "\U0001F344"),
            ),
        ),
    )

    def __init__(self) -> None:
        self._all = [
            {
                "question_id": qid,
                "category": category,
                "prompt": prompt,
                "visual": visual,
                "answer": answer,
                "choices": choices,
            }
            for qid, category, prompt, visual, answer, choices in self._ITEMS
        ]
        self._answers = {entry["question_id"]: entry["answer"] for entry in self._all}

        # a question whose answer is not among its choices is unanswerable
        for entry in self._all:
            values = [c.value for c in entry["choices"]]
            if entry["answer"] not in values:
                raise ValueError(
                    f"{entry['question_id']}: answer {entry['answer']!r} is not "
                    f"among the choices {values}"
                )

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

        The picture is included: a teacher choosing between "How many cups can you see in the picture?" and
        "Which group has more? Tap the group below." should see what the child will see, and should be
        able to tell the questions apart by shape as well as by wording.
        """
        return [
            {
                "question_id": entry["question_id"],
                "category": entry["category"],
                "prompt": entry["prompt"],
                "visual": entry["visual"],
                "answer": entry["answer"],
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
