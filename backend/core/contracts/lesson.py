"""Shared activity contract.

Every learning activity implements this interface.  Nothing in the rest of
the backend imports a concrete lesson: the API, the pipeline and the services
only ever see ``Lesson``.  This is what makes a new activity a drop-in folder
(see ``core/lessons``) instead of an edit to existing code.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import ClassVar, Sequence


# --------------------------------------------------------------------------
# value objects shared by all activities
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Choice:
    """One selectable answer on the child's screen.

    ``glyph`` is the picture on the button. Our learners cannot read, so a
    choice that is only a word is not answerable; the glyph is what makes the
    button meaningful.

    There is deliberately no ``audio`` or ``image`` field: the question is
    spoken by the browser's speech synthesiser, and a field that pointed at an
    audio file that does not exist would be a promise the prototype cannot keep.
    """

    value: str
    label: str
    glyph: str | None = None


@dataclass(frozen=True)
class Item:
    """One question/prompt presented to the child.

    ``visual`` is the stimulus the question is about — the apples to count, or
    the picture of the word being asked about. Without it the question is only
    words, which is exactly what a non-reading child cannot use.
    """

    item_id: str
    prompt: str
    visual: str | None = None
    choices: Sequence[Choice] = field(default_factory=tuple)


@dataclass(frozen=True)
class GradeResult:
    """Outcome of checking one submitted answer."""

    correct: bool
    hint: str | None = None
    # points awarded when correct; the reward service decides the final number
    points: int = 0


@dataclass(frozen=True)
class LessonInfo:
    """Read-only description used by the dashboard to list activities."""

    lesson_id: str
    title: str
    skill: str
    item_count: int


# --------------------------------------------------------------------------
# the contract itself
# --------------------------------------------------------------------------
class Lesson(ABC):
    """Abstract base class for one learning activity.

    Subclasses declare their identity and chapter, then implement three
    methods. No other coupling to the rest of the system is allowed.

    A *chapter* is the curriculum grouping a teacher thinks in: the practice
    screen lists "Chapter 1 · Numbers" and the activities inside it, rather than
    one flat list of every activity in the product.
    """

    lesson_id: ClassVar[str]
    title: ClassVar[str]
    skill: ClassVar[str]

    # curriculum grouping; the defaults keep a bare-bones lesson working
    chapter_id: ClassVar[str] = "ch-1"
    chapter_title: ClassVar[str] = "Chapter 1"
    chapter_order: ClassVar[int] = 1
    # position inside the chapter, so teaching order does not depend on the
    # alphabetical order of lesson ids
    lesson_order: ClassVar[int] = 50
    # a hidden lesson is not part of any chapter a child browses; the question
    # bank is hidden because its questions only reach a child through a test
    hidden: ClassVar[bool] = False

    # -- read side ---------------------------------------------------------
    @property
    @abstractmethod
    def item_count(self) -> int:
        """How many items this activity contains."""

    @abstractmethod
    def item(self, index: int) -> Item:
        """Return the item at ``index`` (0-based)."""

    # -- write side --------------------------------------------------------
    @abstractmethod
    def grade(self, item: Item, answer: str) -> GradeResult:
        """Check ``answer`` against ``item`` and return the outcome."""

    # -- convenience -------------------------------------------------------
    def info(self) -> LessonInfo:
        return LessonInfo(
            lesson_id=self.lesson_id,
            title=self.title,
            skill=self.skill,
            item_count=self.item_count,
        )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<{type(self).__name__} {self.lesson_id}>"
