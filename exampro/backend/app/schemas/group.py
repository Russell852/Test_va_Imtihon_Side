import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import Name


class GroupCreate(BaseModel):
    name: Name


class JoinGroupIn(BaseModel):
    invite_code: str = Field(min_length=1, max_length=16)


class GroupRead(BaseModel):
    id: uuid.UUID
    name: str
    owner_name: str
    member_count: int
    # Only the owner (teacher) sees the invite code; students get null.
    invite_code: str | None
    created_at: datetime


class MemberRead(BaseModel):
    user_id: uuid.UUID
    full_name: str
    email: str
    joined_at: datetime


class GroupDetail(GroupRead):
    members: list[MemberRead]
