"""Sign-in and sign-out."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from pydantic import BaseModel, Field

from ..auth import authenticate_teacher, current_user, issue_token
from ..models.entities import User
from ..repositories import session_repo, user_repo

router = APIRouter(prefix="/api/login", tags=["login"])


class ChildIn(BaseModel):
    user_id: str = Field(min_length=1)


class TeacherIn(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


@router.get("/avatars")
def avatars() -> list[dict]:
    """The child profiles offered on the sign-in screen."""
    return [
        {"user_id": u.user_id, "name": u.name, "avatar": u.avatar}
        for u in user_repo.list_children()
    ]


@router.post("/child")
def login_child(body: ChildIn) -> dict:
    """Avatar sign-in: choosing a profile is the whole authentication."""
    user = user_repo.get(body.user_id)
    if user is None or user.role != "child":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown child profile")
    token = issue_token(user.user_id)
    return _payload(user, token)


@router.post("/teacher")
def login_teacher(body: TeacherIn) -> dict:
    user = authenticate_teacher(body.username, body.password)
    if user is None:
        # the same message for an unknown account and a wrong password
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "account name or password is incorrect"
        )
    token = issue_token(user.user_id)
    return _payload(user, token)


@router.post("/sign-out", status_code=status.HTTP_204_NO_CONTENT)
def sign_out(authorization: str | None = Header(default=None)) -> Response:
    """Drop the caller's session on the server.

    Clearing the token in the browser is not enough: the row would stay valid,
    so a token captured from the device would keep working after the user had
    visibly signed out. The token is revoked here, and the client calls this
    before it forgets the token.
    """
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if token:
        session_repo.revoke(token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/whoami")
def whoami(user: User = Depends(current_user)) -> dict:
    return {"user_id": user.user_id, "name": user.name, "role": user.role}


def _payload(user: User, token: str) -> dict:
    return {
        "token": token,
        "user": {
            "user_id": user.user_id,
            "name": user.name,
            "role": user.role,
            "avatar": user.avatar,
        },
    }
