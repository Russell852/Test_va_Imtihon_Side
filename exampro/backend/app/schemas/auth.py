import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import Name

Password = Annotated[str, Field(min_length=8, max_length=128)]

# Profile picture: a base64 data URL of a PNG/JPEG/WebP image. The frontend
# resizes it to 256px, so ~200 KB of text is plenty.
AVATAR_MAX_CHARS = 200_000
Avatar = Annotated[
    str,
    Field(max_length=AVATAR_MAX_CHARS, pattern=r"^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/]+={0,2}$"),
]


class RegisterIn(BaseModel):
    email: EmailStr
    password: Password
    full_name: Name
    # Filled only by teachers; must equal TEACHER_SIGNUP_CODE.
    teacher_code: str | None = Field(default=None, max_length=128)
    avatar: Avatar | None = None


class AvatarIn(BaseModel):
    avatar: Avatar


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class UserRead(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: str
    avatar: str | None = None
    created_at: datetime


class TokenRead(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead
