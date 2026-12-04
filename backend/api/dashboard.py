"""Teacher-facing endpoints: dashboard, the question bank, tests and reports.

The rules live in ``services.dashboard_service`` and ``services.test_service``
(Assignment 1 calls the first the Dashboard Service); this module only validates
input, checks the role and shapes the response.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ..auth import current_user, require_teacher
from ..core import registry
from ..models.entities import User
from ..services import dashboard_service, reward_service, test_service

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


# ------------------------------------------------------------------ overview
@router.get("/children")
def children(user: User = Depends(require_teacher)) -> list[dict]:
    return dashboard_service.children_overview()


@router.get("/me")
def me(user: User = Depends(current_user)) -> dict:
    return {
        "user_id": user.user_id,
        "name": user.name,
        "role": user.role,
        "points": reward_service.total(user.user_id),
    }


@router.get("/lessons")
def lesson_catalogue(user: User = Depends(require_teacher)) -> list[dict]:
    return [
        {
            "lesson_id": lesson.lesson_id,
            "title": lesson.title,
            "skill": lesson.skill,
            "item_count": lesson.item_count,
        }
        for lesson in registry.all_lessons()
        if not getattr(lesson, "hidden", False)
    ]


# --------------------------------------------------------------- the bank
@router.get("/bank")
def bank(user: User = Depends(require_teacher)) -> list[dict]:
    """Every question a teacher may put into a test."""
    return test_service.catalogue()


# ------------------------------------------------------------------- tests
class TestIn(BaseModel):
    title: str = Field(default="Test", max_length=60)
    question_ids: list[str] = Field(min_length=1)
    child_ids: list[str] = Field(min_length=1)


class RecallIn(BaseModel):
    child_id: str = Field(min_length=1)


@router.get("/tests")
def list_tests(user: User = Depends(require_teacher)) -> list[dict]:
    return test_service.all_tests()


@router.post("/tests", status_code=status.HTTP_201_CREATED)
def create_test(body: TestIn, user: User = Depends(require_teacher)) -> dict:
    try:
        return test_service.create(
            body.title, body.question_ids, body.child_ids, user.user_id
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))


@router.delete("/tests/{test_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_test(test_id: str, user: User = Depends(require_teacher)) -> None:
    if not test_service.delete(test_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "test does not exist")


@router.post("/tests/{test_id}/recall")
def recall_test(test_id: str, body: RecallIn,
                user: User = Depends(require_teacher)) -> dict:
    """Take a test back from one child. The record stays, revoked."""
    if not test_service.recall(test_id, body.child_id):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "that child does not currently hold this test",
        )
    return test_service.test_view(test_id)


# -------------------------------------------------------------------- rewards
class RewardIn(BaseModel):
    child_id: str = Field(min_length=1)
    # positive only. These are children with special needs; a system that lets
    # an adult take points away from them is a design mistake, not a feature.
    points: int = Field(ge=1, le=100)
    reason: str = Field(min_length=1, max_length=120)


@router.post("/rewards", status_code=status.HTTP_201_CREATED)
def award_reward(body: RewardIn, user: User = Depends(require_teacher)) -> dict:
    try:
        return dashboard_service.award_bonus(
            body.child_id, body.points, body.reason, user.user_id
        )
    except dashboard_service.UnknownChild:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown child {body.child_id!r}")


# -------------------------------------------------------------------- reports
@router.get("/reports")
def summary_report(user: User = Depends(require_teacher)) -> dict:
    return dashboard_service.summary_report()


@router.get("/children/{child_id}/report")
def child_report(child_id: str, user: User = Depends(require_teacher)) -> dict:
    try:
        return dashboard_service.report(child_id)
    except dashboard_service.UnknownChild:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown child {child_id!r}")


@router.get("/children/{child_id}/progress")
def child_progress(child_id: str, user: User = Depends(require_teacher)) -> dict:
    """Kept for the earlier shape: per-item rows plus the summary."""
    try:
        data = dashboard_service.report(child_id)
    except dashboard_service.UnknownChild:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown child {child_id!r}")
    return {
        "child_id": data["child_id"],
        "name": data["name"],
        "points": data["points"],
        "solved_items": data["solved_items"],
        "total_items": data["total_items"],
        "percent": data["percent"],
        "per_lesson": data["per_lesson"],
        "items": data["recent_items"],
    }


# --------------------------------------------------------------------- reset
class ResetIn(BaseModel):
    child_id: str | None = Field(default=None)
    # a destructive call should not be reachable by a stray request
    confirm: bool = Field(default=False)


@router.post("/reset")
def reset_data(body: ResetIn, user: User = Depends(require_teacher)) -> dict:
    """Clear recorded answers, rewards and sent work (one child, or everyone).

    Accounts and passwords are never touched. The caller must pass
    ``confirm: true`` so that this cannot happen by accident.
    """
    if not body.confirm:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "refusing to delete data without confirm: true",
        )
    try:
        return dashboard_service.reset(body.child_id)
    except dashboard_service.UnknownChild:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"unknown child {body.child_id!r}"
        )
