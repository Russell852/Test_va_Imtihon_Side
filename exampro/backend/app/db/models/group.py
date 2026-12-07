import uuid
from datetime import datetime

from sqlmodel import Field, SQLModel

from app.db.models._columns import created_at_field


class Group(SQLModel, table=True):
    __tablename__ = "groups"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(max_length=100)
    owner_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    invite_code: str = Field(max_length=16, unique=True)
    created_at: datetime = created_at_field()


class GroupMember(SQLModel, table=True):
    """Student <-> group, many-to-many (a student may be in several groups)."""

    __tablename__ = "group_members"

    group_id: uuid.UUID = Field(foreign_key="groups.id", primary_key=True, ondelete="CASCADE")
    user_id: uuid.UUID = Field(
        foreign_key="users.id", primary_key=True, index=True, ondelete="CASCADE"
    )
    joined_at: datetime = created_at_field()
