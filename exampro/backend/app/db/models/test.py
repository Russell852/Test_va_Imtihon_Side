import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, Text
from sqlmodel import Field, SQLModel

from app.db.models._columns import created_at_field
from app.db.models.question import DIFFICULTIES, sql_in

TEST_VISIBILITIES = ("private", "group", "public")


class Test(SQLModel, table=True):
    """Practice test: unlimited attempts, never affects exam grades."""

    __tablename__ = "tests"
    __test__ = False  # not a pytest test class
    __table_args__ = (
        CheckConstraint(sql_in("difficulty", DIFFICULTIES), name="difficulty"),
        CheckConstraint(sql_in("visibility", TEST_VISIBILITIES), name="visibility"),
        CheckConstraint("visibility <> 'group' OR group_id IS NOT NULL", name="group_required"),
        CheckConstraint(
            "duration_minutes IS NULL OR duration_minutes BETWEEN 1 AND 600", name="duration_range"
        ),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    title: str = Field(max_length=200)
    description: str | None = Field(default=None, sa_type=Text)
    difficulty: str = Field(default="medium", max_length=8)
    # NULL = untimed.
    duration_minutes: int | None = Field(default=None)
    visibility: str = Field(default="private", max_length=8)
    # Required when visibility = 'group'. A group with tests cannot be deleted
    # (FK default NO ACTION: checked at statement end, so owner cascades still work).
    group_id: uuid.UUID | None = Field(default=None, foreign_key="groups.id", index=True)
    is_published: bool = Field(default=False)
    created_at: datetime = created_at_field()


class TestQuestion(SQLModel, table=True):
    __tablename__ = "test_questions"
    __test__ = False

    test_id: uuid.UUID = Field(foreign_key="tests.id", primary_key=True, ondelete="CASCADE")
    # A question used in a test cannot be deleted (FK NO ACTION; the service
    # returns QUESTION_IN_USE first).
    question_id: uuid.UUID = Field(foreign_key="questions.id", primary_key=True, index=True)
    position: int
