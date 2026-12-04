"""Teacher-facing endpoints: dashboard, assignments, rewards and reports.

The rules live in ``services.dashboard_service`` (Assignment 1 calls it the
Dashboard Service); this module only validates input, checks the role and
shapes the response.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ..auth import current_user, require_teacher
from ..core import registry
from ..models.entities import User
from ..repositories import question_repo
from ..services import dashboard_service, reward_service

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


class AssignIn(BaseModel):
    child_id: str = Field(min_length=1)
    lesson_id: str = Field(min_length=1)
    note: str | None = Field(default=None, max_length=120)


class RewardIn(BaseModel):
    child_id: str = Field(min_length=1)
    # positive only. These are children with special needs; a system that lets
    # an adult take points away from them is a design mistake, not a feature.
    points: int = Field(ge=1, le=100)
    reason: str = Field(min_length=1, max_length=120)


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
    ]


# ---------------------------------------------------------------- assignments
@router.get("/assignments")
def all_assignments(user: User = Depends(require_teacher)) -> list[dict]:
    return dashboard_service.summary_report()["assignments"]


@router.post("/assignments", status_code=status.HTTP_201_CREATED)
def create_assignment(body: AssignIn, user: User = Depends(require_teacher)) -> dict:
    try:
        return dashboard_service.assign(
            body.child_id, body.lesson_id, user.user_id, body.note
        )
    except dashboard_service.UnknownChild:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown child {body.child_id!r}")
    except dashboard_service.UnknownLesson:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown lesson {body.lesson_id!r}")


@router.delete("/assignments/{child_id}/{lesson_id}",
               status_code=status.HTTP_204_NO_CONTENT)
def delete_assignment(child_id: str, lesson_id: str,
                      user: User = Depends(require_teacher)) -> None:
    try:
        removed = dashboard_service.unassign(child_id, lesson_id)
    except dashboard_service.UnknownChild:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown child {child_id!r}")
    if not removed:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "assignment does not exist")


# -------------------------------------------------------------------- rewards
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
    """Clear recorded answers, rewards and tasks (one child, or everyone).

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

# -------------------------------------------------------------- own questions
class QuestionIn(BaseModel):
    prompt: str = Field(min_length=3, max_length=160)
    answer: str = Field(min_length=1, max_length=40)
    distractor_a: str = Field(min_length=1, max_length=40)
    distractor_b: str = Field(min_length=1, max_length=40)
    visual: str | None = Field(default=None, max_length=8)


def _question_out(q) -> dict:
    return {
        "question_id": q.question_id,
        "prompt": q.prompt,
        "visual": q.visual,
        "answer": q.answer,
        "choices": [q.answer, q.distractor_a, q.distractor_b],
        "created_by": q.created_by,
        "created_at": q.created_at,
    }


@router.get("/questions")
def list_questions(user: User = Depends(require_teacher)) -> list[dict]:
    """Questions the teacher wrote, kept apart from the built-in bank."""
    return [_question_out(q) for q in question_repo.list_all()]


@router.post("/questions", status_code=status.HTTP_201_CREATED)
def create_question(body: QuestionIn, user: User = Depends(require_teacher)) -> dict:
    answer = body.answer.strip()
    a = body.distractor_a.strip()
    b = body.distractor_b.strip()
    if len({answer.lower(), a.lower(), b.lower()}) != 3:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "the three answers must be different from each other",
        )
    question = question_repo.create(
        prompt=body.prompt.strip(),
        answer=answer,
        distractor_a=a,
        distractor_b=b,
        created_by=user.user_id,
        visual=(body.visual or None),
    )
    return _question_out(question)


@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_question(question_id: str, user: User = Depends(require_teacher)) -> None:
    if not question_repo.delete(question_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "question does not exist")