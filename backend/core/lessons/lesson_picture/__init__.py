"""Listening comprehension: "What is in the picture?"

This is the activity that makes the spoken question do real work. The child
sees a picture, hears the question, and answers by choosing a picture — so the
task is answerable without reading a single word, and the vocabulary is carried
by sound plus image rather than by text.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register


@register
class PictureLesson(Lesson):
    lesson_id = "picture"
    chapter_id = "ch-2"
    chapter_title = "Words and sounds"
    chapter_order = 2
    lesson_order = 20
    title = "What is in the picture?"
    skill = "listening"

    # item_id, spoken sentence, answer key, the picture shown, the three options
    # (key -> (word, emoji))
    _ITEMS = (
        (
            "p-1",
            "What is in the picture?",
            "apple",
            "\U0001F34E",
            {
                "apple": ("Apple", "\U0001F34E"),
                "ball": ("Ball", "\u26BD"),
                "car": ("Car", "\U0001F697"),
            },
        ),
        (
            "p-2",
            "What is in the picture?",
            "dog",
            "\U0001F436",
            {
                "dog": ("Dog", "\U0001F436"),
                "cat": ("Cat", "\U0001F431"),
                "cow": ("Cow", "\U0001F42E"),
            },
        ),
        (
            "p-3",
            "What is in the picture?",
            "bus",
            "\U0001F68C",
            {
                "bus": ("Bus", "\U0001F68C"),
                "car": ("Car", "\U0001F697"),
                "boat": ("Boat", "\u26F5"),
            },
        ),
        (
            "p-4",
            "What is in the picture?",
            "tree",
            "\U0001F333",
            {
                "tree": ("Tree", "\U0001F333"),
                "flower": ("Flower", "\U0001F338"),
                "house": ("House", "\U0001F3E0"),
            },
        ),
        (
            "p-5",
            "What is in the picture?",
            "fish",
            "\U0001F41F",
            {
                "fish": ("Fish", "\U0001F41F"),
                "bird": ("Bird", "\U0001F426"),
                "frog": ("Frog", "\U0001F438"),
            },
        ),
        (
            "p-6",
            "What is in the picture?",
            "house",
            "\U0001F3E0",
            {
                "house": ("House", "\U0001F3E0"),
                "school": ("School", "\U0001F3EB"),
                "shop": ("Shop", "\U0001F3EA"),
            },
        ),
        (
            "p-7",
            "What is in the picture?",
            "umbrella",
            "\u2602\uFE0F",
            {
                "umbrella": ("Umbrella", "\u2602\uFE0F"),
                "hat": ("Hat", "\U0001F452"),
                "bag": ("Bag", "\U0001F45C"),
            },
        ),
        (
            "p-8",
            "What is in the picture?",
            "bicycle",
            "\U0001F6B2",
            {
                "bicycle": ("Bicycle", "\U0001F6B2"),
                "bus": ("Bus", "\U0001F68C"),
                "train": ("Train", "\U0001F682"),
            },
        ),
    )

    def __init__(self) -> None:
        self._answers = {iid: key for iid, _, key, _, _ in self._ITEMS}

    @property
    def item_count(self) -> int:
        return len(self._ITEMS)

    def item(self, index: int) -> Item:
        iid, prompt, key, glyph, options = self._ITEMS[index]
        # rotate the option order so the answer is not always in the same place
        keys = list(options)
        shift = index % len(keys)
        keys = keys[shift:] + keys[:shift]
        return Item(
            item_id=iid,
            prompt=prompt,
            audio=f"{self.lesson_id}/{iid}.mp3",
            visual=glyph,
            choices=tuple(
                Choice(value=k, label=options[k][0], glyph=options[k][1])
                for k in keys
            ),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        expected = self._answers[item.item_id]
        correct = answer.strip().lower() == expected
        word = next(
            (c.label for c in item.choices if c.value == expected), expected
        )
        return GradeResult(
            correct=correct,
            hint=None if correct else f"Listen again. It is {word}.",
            points=10 if correct else 0,
        )
