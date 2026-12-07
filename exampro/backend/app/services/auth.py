import secrets

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models import User, UserRole
from app.schemas.auth import LoginIn, RegisterIn, TokenRead, UserRead


def _token_for(user: User) -> TokenRead:
    return TokenRead(
        access_token=create_access_token(user.id), user=UserRead.model_validate(user, from_attributes=True)
    )


def _role_for(teacher_code: str | None) -> UserRole:
    if not teacher_code:
        return UserRole.student
    expected = settings.teacher_signup_code
    if not expected or not secrets.compare_digest(teacher_code.encode(), expected.encode()):
        raise AppError("INVALID_TEACHER_CODE", status=403, detail="Wrong teacher signup code")
    return UserRole.teacher


def register(session: Session, data: RegisterIn) -> TokenRead:
    email = data.email.strip().lower()
    role = _role_for(data.teacher_code)
    if session.exec(select(User.id).where(User.email == email)).first():
        raise AppError("EMAIL_TAKEN", status=409, detail="Email is already registered")
    user = User(
        email=email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role=role,
        avatar=data.avatar,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:  # two registrations with the same email at once
        session.rollback()
        raise AppError("EMAIL_TAKEN", status=409, detail="Email is already registered") from exc
    session.refresh(user)
    return _token_for(user)


def set_avatar(session: Session, user: User, avatar: str | None) -> UserRead:
    """Set (or with None remove) the acting user's own profile picture."""
    user.avatar = avatar
    session.add(user)
    session.commit()
    session.refresh(user)
    return UserRead.model_validate(user, from_attributes=True)


def login(session: Session, data: LoginIn) -> TokenRead:
    email = data.email.strip().lower()
    user = session.exec(select(User).where(User.email == email)).first()
    if not verify_password(user.password_hash if user else None, data.password):
        raise AppError("INVALID_CREDENTIALS", status=401, detail="Wrong email or password")
    return _token_for(user)
