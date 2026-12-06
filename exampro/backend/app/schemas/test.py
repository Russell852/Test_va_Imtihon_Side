import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.schemas.question import Difficulty, OptionalText, QuestionRead

TestVisibility = Literal["private", "group", "public"]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class TestIn(BaseModel):
    """Create and full update of the test settings (questions are set separately)."""

    __test__ = False

    title: Title
    description: OptionalText | None = None
    difficulty: Difficulty = "medium"
    # None = untimed.
    duration_minutes: int | None = Field(default=None, ge=1, le=600)
    visibility: TestVisibility = "private"
    # Required for "group" (must be the teacher's own group); ignored otherwise.
    group_id: uuid.UUID | None = None
    # Publishing needs at least one question (TEST_EMPTY).
    is_published: bool = False

    @model_validator(mode="after")
    def _group_only_for_group_visibility(self) -> "TestIn":
        if self.visibility != "group":
            self.group_id = None
        return self


class TestQuestionsIn(BaseModel):
    """Full ordered list of question ids (own questions only)."""

    __test__ = False

    question_ids: list[uuid.UUID] = Field(max_length=200)


class TestRead(BaseModel):
    """Safe for students: no questions, no answers."""

    __test__ = False

    id: uuid.UUID
    title: str
    description: str | None
    difficulty: str
    duration_minutes: int | None
    visibility: str
    group_id: uuid.UUID | None
    group_name: str | None
    owner_name: str
    is_mine: bool
    is_published: bool
    question_count: int
    total_points: int
    created_at: datetime


class TestDetail(TestRead):
    """Owner (teacher) only: includes the questions with correct answers."""

    questions: list[QuestionRead]
