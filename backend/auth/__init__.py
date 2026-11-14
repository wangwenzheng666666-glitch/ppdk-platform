"""Authentication and role-based access control.

Two sign-in methods, matching the Assignment 1 design:

  * children pick an avatar (they cannot type a password)
  * teachers type an account name and a password

Both end in a **server-issued session token**. Every protected endpoint looks
that token up and re-reads the role from the database, so a child account
cannot reach a teacher endpoint even by crafting the request by hand.

Assignment 1 already noted the trade-off: avatar sign-in identifies a learner
but is not strong identity assurance. That is why the teacher path, which
reaches other children's data, requires a password.
"""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status

from ..models.entities import User
from ..repositories import db, session_repo, user_repo


def issue_token(user_id: str) -> str:
    return session_repo.create(user_id)


def authenticate_teacher(username: str, password: str) -> User | None:
    """Return the teacher when the credentials match, otherwise None."""
    user = user_repo.get(username)
    if user is None or user.role != "teacher":
        return None
    stored = user_repo.password_hash(username)
    if not db.verify_password(password, stored):
        return None
    return user


def _token_from_header(authorization: str | None) -> str | None:
    if not authorization:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def current_user(authorization: str | None = Header(default=None)) -> User:
    token = _token_from_header(authorization)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = session_repo.user_id_for(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = user_repo.get(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="token refers to a user that no longer exists",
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
