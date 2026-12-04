"""Domain entities for the PPDK prototype.

Plain data holders: no framework types leak in here, which keeps the models
usable from tests and services without a running web server.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    user_id: str
    name: str
    role: str            # "child" | "teacher"
    avatar: str | None = None


@dataclass(frozen=True)
class ProgressEntry:
    child_id: str
    lesson_id: str
    item_id: str
    attempts: int
    solved: bool
    final_answer: str | None
    updated_at: str


@dataclass(frozen=True)
class RewardEntry:
    child_id: str
    points: int
    updated_at: str


@dataclass(frozen=True)
class Assignment:
    """A task a teacher has set for one child."""

    assignment_id: str
    child_id: str
    lesson_id: str
    assigned_by: str
    assigned_at: str
    note: str | None = None


@dataclass(frozen=True)
class RewardEvent:
    """One manual adjustment made by a teacher."""

    event_id: str
    child_id: str
    points: int
    reason: str
    awarded_by: str
    awarded_at: str


@dataclass(frozen=True)
class TeacherQuestion:
    """A question a teacher wrote, stored apart from the built-in bank."""

    question_id: str
    prompt: str
    visual: str | None
    answer: str
    distractor_a: str
    distractor_b: str
    created_by: str
    created_at: str


@dataclass(frozen=True)
class AttemptOutcome:
    """What the API returns after one submitted answer."""

    correct: bool
    hint: str | None
    points_awarded: int
    reward_total: int
    attempt_no: int
    retries_left: int
    solved: bool
