"""Public sign-in helpers.

Avatar sign-in has to show the choice *before* a user is authenticated, so this
router is intentionally the only unauthenticated one.  It exposes nothing but
the display name and avatar id of the demo children.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from ..repositories import user_repo

router = APIRouter(prefix="/api/login", tags=["login"])


@router.get("/avatars")
def avatars() -> list[dict]:
    """The avatar tiles shown on the child sign-in screen."""
    return [
        {"user_id": c.user_id, "name": c.name, "avatar": c.avatar}
        for c in user_repo.list_children()
    ]


@router.get("/user/{user_id}")
def profile(user_id: str) -> dict:
    """Minimal profile used after a tap, before any protected call is made."""
    user = user_repo.get(user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown user {user_id!r}")
    return {"user_id": user.user_id, "name": user.name, "role": user.role,
            "avatar": user.avatar}
