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
class AttemptOutcome:
    """What the API returns after one submitted answer."""

    correct: bool
    hint: str | None
    points_awarded: int
    reward_total: int
    attempt_no: int
    retries_left: int
    solved: bool
