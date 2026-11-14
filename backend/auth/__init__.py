"""Role-based access control.

The prototype keeps identity deliberately simple: the client sends the id of
the user it signed in as, and every protected endpoint re-checks the role in
the database.  This is the "Authentication/Authorisation component" that
Assignment 2 uses as its security evidence: a child token cannot reach a
teacher endpoint even if the client is modified.
"""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status

from ..models.entities import User
from ..repositories import user_repo


def current_user(x_user_id: str | None = Header(default=None)) -> User:
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="missing X-User-Id header",
        )
    user = user_repo.get(x_user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"unknown user {x_user_id!r}",
        )
    return user


def require_child(user: User = Depends(current_user)) -> User:
    if user.role != "child":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="only a child account can submit activity answers",
        )
    return user


def require_teacher(user: User = Depends(current_user)) -> User:
    if user.role != "teacher":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="teacher role required",
        )
    return user
