from fastapi import APIRouter

from app.core.deps import CurrentUser, SessionDep
from app.schemas.auth import AvatarIn, LoginIn, RegisterIn, TokenRead, UserRead
from app.services import auth as auth_service

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=TokenRead, status_code=201)
def register(data: RegisterIn, session: SessionDep) -> TokenRead:
    return auth_service.register(session, data)


@router.post("/login", response_model=TokenRead)
def login(data: LoginIn, session: SessionDep) -> TokenRead:
    return auth_service.login(session, data)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser) -> UserRead:
    return UserRead.model_validate(user, from_attributes=True)


# Only the user's own picture: there is no user id in the path to change someone else's.
@router.put("/me/avatar", response_model=UserRead)
def set_avatar(data: AvatarIn, user: CurrentUser, session: SessionDep) -> UserRead:
    return auth_service.set_avatar(session, user, data.avatar)


@router.delete("/me/avatar", response_model=UserRead)
def delete_avatar(user: CurrentUser, session: SessionDep) -> UserRead:
    return auth_service.set_avatar(session, user, None)
