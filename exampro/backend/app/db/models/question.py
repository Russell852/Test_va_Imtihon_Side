import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, Index, Text, text
from sqlmodel import Field, SQLModel

from app.db.models._columns import created_at_field

QUESTION_TYPES = ("mcq_single",)
DIFFICULTIES = ("easy", "medium", "hard")
QUESTION_VISIBILITIES = ("private", "public")


def sql_in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Question(SQLModel, table=True):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint(sql_in("type", QUESTION_TYPES), name="type"),
        CheckConstraint(sql_in("difficulty", DIFFICULTIES), name="difficulty"),
        CheckConstraint(sql_in("visibility", QUESTION_VISIBILITIES), name="visibility"),
        CheckConstraint("points > 0", name="points_positive"),
        Index("ix_questions_visibility_topic", "visibility", "topic"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    type: str = Field(default="mcq_single", max_length=16)
    text: str = Field(sa_type=Text)
    explanation: str | None = Field(default=None, sa_type=Text)
    topic: str | None = Field(default=None, max_length=100)
    difficulty: str = Field(default="medium", max_length=8)
    points: int = Field(default=1)
    visibility: str = Field(default="private", max_length=8)
    created_at: datetime = created_at_field()


class QuestionOption(SQLModel, table=True):
    """Answer variant. Exactly one per question has is_correct: checked in the
    service and enforced by a partial unique index."""

    __tablename__ = "question_options"
    __table_args__ = (
        Index(
            "uq_question_options_one_correct",
            "question_id",
            unique=True,
            postgresql_where=text("is_correct"),
        ),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    question_id: uuid.UUID = Field(foreign_key="questions.id", index=True, ondelete="CASCADE")
    text: str = Field(sa_type=Text)
    is_correct: bool = Field(default=False)
    position: int
