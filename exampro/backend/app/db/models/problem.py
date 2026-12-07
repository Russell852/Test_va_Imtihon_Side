import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, Text, UniqueConstraint
from sqlmodel import Field, SQLModel

from app.db.models._columns import created_at_field
from app.db.models.question import DIFFICULTIES, sql_in

PROBLEM_VISIBILITIES = ("private", "group", "public")


class Problem(SQLModel, table=True):
    """C++ programming problem: stdin -> stdout, judged in the sandbox.
    Rules: .claude/skills/code-judge-sandbox."""

    __tablename__ = "problems"
    __table_args__ = (
        CheckConstraint(sql_in("difficulty", DIFFICULTIES), name="difficulty"),
        CheckConstraint(sql_in("visibility", PROBLEM_VISIBILITIES), name="visibility"),
        CheckConstraint("visibility <> 'group' OR group_id IS NOT NULL", name="group_required"),
        CheckConstraint("time_limit_ms BETWEEN 100 AND 10000", name="time_limit_range"),
        CheckConstraint("memory_limit_mb BETWEEN 16 AND 1024", name="memory_limit_range"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    title: str = Field(max_length=200)
    # Markdown, rendered safely on the client (no raw HTML).
    statement: str = Field(sa_type=Text)
    difficulty: str = Field(default="medium", max_length=8)
    topic: str | None = Field(default=None, max_length=100)
    time_limit_ms: int = Field(default=1000)
    memory_limit_mb: int = Field(default=256)
    starter_code: str | None = Field(default=None, sa_type=Text)
    visibility: str = Field(default="private", max_length=8)
    # Required when visibility = 'group' (same rule as tests).
    group_id: uuid.UUID | None = Field(default=None, foreign_key="groups.id", index=True)
    is_published: bool = Field(default=False)
    created_at: datetime = created_at_field()


class TestCase(SQLModel, table=True):
    """Sample cases are shown to students; hidden ones never are."""

    __tablename__ = "test_cases"
    __test__ = False
    __table_args__ = (
        UniqueConstraint("problem_id", "position", name="uq_test_cases_problem_id_position"),
        CheckConstraint("points BETWEEN 1 AND 100", name="points_range"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    problem_id: uuid.UUID = Field(foreign_key="problems.id", index=True, ondelete="CASCADE")
    position: int
    input: str = Field(sa_type=Text)
    expected_output: str = Field(sa_type=Text)
    is_sample: bool = Field(default=False)
    points: int = Field(default=1)
