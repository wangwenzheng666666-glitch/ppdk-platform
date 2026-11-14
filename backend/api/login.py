"""Sign-in endpoints.

`/api/login/avatars` and `/api/login/child` are deliberately unauthenticated:
the avatar tiles must be shown before anyone has signed in, and a child has no
credential to present. `/api/login/teacher` takes an account name and password
and is the only path to a teacher token.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from ..auth import authenticate_teacher, issue_token
from ..repositories import user_repo

router = APIRouter(prefix="/api/login", tags=["login"])


class ChildSignIn(BaseModel):
    user_id: str = Field(min_length=1)


class TeacherSignIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


def _session_payload(user, token: str) -> dict:
    return {
        "token": token,
        "user": {
            "user_id": user.user_id,
            "name": user.name,
            "role": user.role,
            "avatar": user.avatar,
        },
    }


@router.get("/avatars")
def avatars() -> list[dict]:
    """The avatar tiles shown on the child sign-in screen."""
    return [
        {"user_id": c.user_id, "name": c.name, "avatar": c.avatar}
        for c in user_repo.list_children()
    ]


@router.post("/child")
def sign_in_child(body: ChildSignIn) -> dict:
    """Avatar sign-in: one tap, no typing. Returns a session token."""
    user = user_repo.get(body.user_id)
    if user is None or user.role != "child":
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"unknown child {body.user_id!r}"
        )
    return _session_payload(user, issue_token(user.user_id))


@router.post("/teacher")
def sign_in_teacher(body: TeacherSignIn) -> dict:
    """Account name plus password. A wrong pair is a plain 401, with no hint
    about which of the two was wrong."""
    user = authenticate_teacher(body.username, body.password)
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "incorrect account name or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _session_payload(user, issue_token(user.user_id))


@router.post("/sign-out", status_code=status.HTTP_204_NO_CONTENT)
def sign_out() -> None:
    """Client-side sign-out drops its token; this endpoint documents the intent."""
    return None
