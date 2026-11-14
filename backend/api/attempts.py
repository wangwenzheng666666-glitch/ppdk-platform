"""Answer submission endpoint (the child's side of the process view)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ..auth import require_child
from ..models.entities import User
from ..services import attempt_service

router = APIRouter(prefix="/api/attempts", tags=["attempts"])


class AttemptIn(BaseModel):
    lesson_id: str = Field(min_length=1)
    item_id: str = Field(min_length=1)
    answer: str = Field(min_length=1, max_length=64)


@router.post("", status_code=status.HTTP_200_OK)
def submit(body: AttemptIn, user: User = Depends(require_child)) -> dict:
    """Grade one answer, record progress and award points when solved.

    A child account is required: answering is gated by role, not by the
    client's cooperation.
    """
    try:
        outcome = attempt_service.evaluate(
            child_id=user.user_id,
            lesson_id=body.lesson_id,
            item_id=body.item_id,
            answer=body.answer,
        )
    except attempt_service.LessonNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown lesson {body.lesson_id!r}")
    except attempt_service.ItemNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown item {body.item_id!r}")
    except attempt_service.RetryBudgetExhausted as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))

    return {
        "correct": outcome.correct,
        "hint": outcome.hint,
        "points_awarded": outcome.points_awarded,
        "reward_total": outcome.reward_total,
        "attempt_no": outcome.attempt_no,
        "retries_left": outcome.retries_left,
        "solved": outcome.solved,
    }
