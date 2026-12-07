import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, Text
from sqlmodel import Field, SQLModel

from app.db.models._columns import created_at_field


class UserRole(StrEnum):
    teacher = "teacher"
    student = "student"


class User(SQLModel, table=True):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('teacher', 'student')", name="role"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    # Stored lower-cased (see services/auth.py).
    email: str = Field(max_length=255, unique=True)
    password_hash: str = Field(max_length=255)
    full_name: str = Field(max_length=100)
    role: str = Field(max_length=16)
    # Profile picture as a small data URL (the browser resizes it to 256px first).
    avatar: str | None = Field(default=None, sa_type=Text)
    created_at: datetime = created_at_field()
