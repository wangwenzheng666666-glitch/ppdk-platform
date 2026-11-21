"""Child-facing assignment list.

A child has to see which tasks the teacher set, and how far through them they
are. The status rule ("not started" / "in progress" / "completed") is the
Dashboard Service's, so both sides of the system agree on what "done" means.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import require_child
from ..models.entities import User
from ..services import dashboard_service

router = APIRouter(prefix="/api/assignments", tags=["assignments"])


@router.get("/mine")
def mine(user: User = Depends(require_child)) -> list[dict]:
    try:
        return dashboard_service.assignments_for_child(user.user_id)
    except dashboard_service.UnknownChild:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"unknown child {user.user_id!r}"
        )
