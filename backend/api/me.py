"""What the signed-in user can see about themselves.

Assignment 1 says children "review their progress", so this is the child's own
progress endpoint — the same numbers the teacher sees, scoped to whoever holds
the token. A child can only ever read their own row.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ..auth import current_user
from ..models.entities import User
from ..services import dashboard_service, progress_service, reward_service

router = APIRouter(prefix="/api/me", tags=["me"])


@router.get("")
def my_progress(user: User = Depends(current_user)) -> dict:
    per_lesson = progress_service.summary(user.user_id)
    overall = progress_service.overall(user.user_id)
    return {
        "user_id": user.user_id,
        "name": user.name,
        "role": user.role,
        "points": reward_service.total(user.user_id),
        "solved_items": overall["solved"],
        "total_items": overall["total"],
        "percent": overall["percent"],
        "chapters": dashboard_service.chapter_view(per_lesson),
    }
