"""Teacher-facing dashboard endpoints (role protected)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import current_user, require_teacher
from ..core import registry
from ..models.entities import User
from ..repositories import user_repo
from ..services import progress_service, reward_service

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/children")
def children(user: User = Depends(require_teacher)) -> list[dict]:
    """Every child account with completion against each activity's real size."""
    out = []
    for child in user_repo.list_children():
        per_lesson = progress_service.summary(child.user_id)
        overall = progress_service.overall(child.user_id)
        out.append(
            {
                "child_id": child.user_id,
                "name": child.name,
                "avatar": child.avatar,
                "points": reward_service.total(child.user_id),
                "solved_items": overall["solved"],
                "total_items": overall["total"],
                "percent": overall["percent"],
                "per_lesson": per_lesson,
            }
        )
    return out


@router.get("/children/{child_id}/progress")
def child_progress(child_id: str, user: User = Depends(require_teacher)) -> dict:
    child = user_repo.get(child_id)
    if child is None or child.role != "child":
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown child {child_id!r}")
    entries = progress_service.for_child(child_id)
    overall = progress_service.overall(child_id)
    return {
        "child_id": child_id,
        "name": child.name,
        "points": reward_service.total(child_id),
        "solved_items": overall["solved"],
        "total_items": overall["total"],
        "percent": overall["percent"],
        "per_lesson": progress_service.summary(child_id),
        "items": [
            {
                "lesson_id": e.lesson_id,
                "item_id": e.item_id,
                "attempts": e.attempts,
                "solved": e.solved,
                "final_answer": e.final_answer,
                "updated_at": e.updated_at,
            }
            for e in entries
        ],
    }


@router.get("/me")
def me(user: User = Depends(current_user)) -> dict:
    """Who am I, plus my own reward total (works for a child too)."""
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
            "lesson_id": l.lesson_id,
            "title": l.title,
            "skill": l.skill,
            "item_count": l.item_count,
        }
        for l in registry.all_lessons()
    ]
