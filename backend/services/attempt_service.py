"""Activity engine: orchestrates one submitted answer.

    lookup lesson -> check retry budget -> grade -> record progress -> reward

This is the only place where grading, progress and rewards meet, which keeps
the API layer thin and the core layer free of persistence concerns.
"""

from __future__ import annotations

import os

from ..core import pipeline, registry
from ..models.entities import AttemptOutcome
from . import lesson_service, progress_service, reward_service

# Assignment 1: one retry by default, adjustable per deployment.
MAX_RETRIES = int(os.environ.get("PPDK_MAX_RETRIES", "1"))


class LessonNotFound(LookupError):
    pass


class ItemNotFound(LookupError):
    pass


class RetryBudgetExhausted(RuntimeError):
    """The child already used every allowed attempt for this item."""


def evaluate(child_id: str, lesson_id: str, item_id: str, answer: str) -> AttemptOutcome:
    # registry first, then a test sent to this child; a test they were not sent
    # is treated as not found rather than forbidden, so nothing leaks
    try:
        lesson = lesson_service.resolve(lesson_id, child_id)
    except lesson_service.LessonNotVisible as exc:
        raise LessonNotFound(lesson_id) from exc
    if lesson is None:
        raise LessonNotFound(lesson_id)

    try:
        item = pipeline.find_item(lesson, item_id)
    except pipeline.UnknownItem as exc:
        raise ItemNotFound(str(exc)) from exc

    previous = progress_service.for_child(child_id)
    prior = next(
        (
            p
            for p in previous
            if p.lesson_id == lesson_id and p.item_id == item_id
        ),
        None,
    )
    attempt_no = (prior.attempts if prior else 0) + 1
    was_solved = bool(prior and prior.solved)

    # already mastered: accept the answer but never pay twice
    if was_solved:
        result = lesson.grade(item, answer)
        return AttemptOutcome(
            correct=result.correct,
            hint=None,
            points_awarded=0,
            reward_total=reward_service.total(child_id),
            attempt_no=attempt_no,
            retries_left=0,
            solved=True,
        )

    if attempt_no > MAX_RETRIES + 1:
        raise RetryBudgetExhausted(
            f"{lesson_id}/{item_id}: retry budget of {MAX_RETRIES} exhausted"
        )

    result = lesson.grade(item, answer)
    progress_service.record(child_id, lesson_id, item_id, answer, result.correct)

    # pay only on the transition unsolved -> solved, and only once for a bank
    # question even if a teacher put it into two different tests
    total_before = reward_service.total(child_id)
    pays = result.correct and not progress_service.solved_elsewhere(
        child_id, item_id, lesson_id
    )
    if pays:
        total_after = reward_service.award(child_id, result.points).points
    else:
        total_after = total_before
    awarded = max(0, total_after - total_before)

    return AttemptOutcome(
        correct=result.correct,
        hint=result.hint,
        points_awarded=awarded,
        reward_total=total_after,
        attempt_no=attempt_no,
        retries_left=max(0, MAX_RETRIES + 1 - attempt_no),
        solved=result.correct,
    )
