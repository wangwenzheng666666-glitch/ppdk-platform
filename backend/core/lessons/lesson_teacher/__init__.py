"""The teacher's own questions, presented as a separate chapter.

These are not part of the built-in bank: the bank lives in code and ships with
the product, while these are written by the teacher during the school year. They
are kept in their own chapter so a child never sees them mixed in with
"Chapter 1 · Numbers", and so a teacher can see exactly what is theirs.

The item count is read from the database on every call, so adding a question
makes the chapter grow without a restart.
"""

from __future__ import annotations

from ...contracts import Choice, GradeResult, Item, Lesson
from ...registry import register
from ....repositories import question_repo


def _question_count() -> int:
    """Item count from the database.

    Assignment 1 allows core to use repositories ("core uses repositories"), so
    this lesson reads the table directly. It still must not take the whole
    listing down if the table is not there yet — a freshly created database has
    no questions, which is exactly zero.
    """
    try:
        return question_repo.count()
    except Exception:  # noqa: BLE001 - missing table means "no questions yet"
        return 0


@register
class TeacherQuestionsLesson(Lesson):
    lesson_id = "teacher"
    chapter_id = "ch-0"
    chapter_title = "From your teacher"
    # last, not first: inserting it at the top renumbered the built-in chapters,
    # so "Chapter 1 - Numbers" silently became "Chapter 2" the moment a teacher
    # wrote a question. Its own place at the end keeps those numbers stable.
    chapter_order = 90
    lesson_order = 10
    title = "Questions from your teacher"
    skill = "teacher"

    @property
    def item_count(self) -> int:
        return _question_count()

    def item(self, index: int) -> Item:
        questions = question_repo.list_all()
        question = questions[index]
        choices = [question.answer, question.distractor_a, question.distractor_b]
        # rotate so the right answer is not always in the same place
        shift = index % len(choices)
        choices = choices[shift:] + choices[:shift]
        return Item(
            item_id=question.question_id,
            prompt=question.prompt,
            audio=f"{self.lesson_id}/{question.question_id}.mp3",
            visual=question.visual,
            choices=tuple(Choice(value=c, label=c) for c in choices),
        )

    def grade(self, item: Item, answer: str) -> GradeResult:
        question = question_repo.get(item.item_id)
        if question is None:
            # the teacher removed it while the child was answering
            return GradeResult(
                correct=False,
                hint="Your teacher changed this question. Go back and try again.",
                points=0,
            )
        correct = answer.strip().lower() == question.answer.strip().lower()
        return GradeResult(
            correct=correct,
            hint=None if correct else "That is not the one. Have another look.",
            points=10 if correct else 0,
        )
