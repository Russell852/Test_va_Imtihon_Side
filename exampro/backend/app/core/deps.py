"""Shared FastAPI dependencies: DB session, current user, role checks."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.errors import AppError
from app.core.security import decode_access_token
from app.db.models import User, UserRole
from app.db.session import SessionDep, get_session

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials is None:
        raise AppError("UNAUTHORIZED", status=401, detail="Not authenticated")
    user_id = decode_access_token(credentials.credentials)
    user = session.get(User, user_id) if user_id else None
    if user is None:
        raise AppError("UNAUTHORIZED", status=401, detail="Invalid or expired token")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: UserRole):
    def checker(user: CurrentUser) -> User:
        if user.role not in roles:
            raise AppError("FORBIDDEN", status=403, detail="Wrong role")
        return user

    return checker


TeacherUser = Annotated[User, Depends(require_role(UserRole.teacher))]
StudentUser = Annotated[User, Depends(require_role(UserRole.student))]

__all__ = [
    "CurrentUser",
    "SessionDep",
    "StudentUser",
    "TeacherUser",
    "get_current_user",
    "get_session",
    "require_role",
]
