import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.schemas.question import Difficulty, Topic
from app.schemas.test import Title

ProblemVisibility = Literal["private", "group", "public"]
ProblemScope = Literal["mine", "public"]

Statement = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)]
# Source and test data keep their whitespace exactly.
SOURCE_MAX_BYTES = 64 * 1024
TEST_DATA_MAX = 100_000
TESTS_MAX = 50


class ProblemIn(BaseModel):
    """Create and full update of the problem settings (tests are set separately)."""

    title: Title
    statement: Statement
    difficulty: Difficulty = "medium"
    topic: Topic | None = None
    time_limit_ms: int = Field(default=1000, ge=100, le=10000)
    memory_limit_mb: int = Field(default=256, ge=16, le=1024)
    starter_code: str | None = Field(default=None, max_length=SOURCE_MAX_BYTES)
    visibility: ProblemVisibility = "private"
    # Required for "group" (must be the teacher's own group); ignored otherwise.
    group_id: uuid.UUID | None = None
    # Publishing needs at least one test (PROBLEM_EMPTY).
    is_published: bool = False

    @model_validator(mode="after")
    def _group_only_for_group_visibility(self) -> "ProblemIn":
        if self.visibility != "group":
            self.group_id = None
        return self


class TestCaseIn(BaseModel):
    __test__ = False

    input: str = Field(default="", max_length=TEST_DATA_MAX)
    expected_output: str = Field(max_length=TEST_DATA_MAX)
    # Sample tests are shown to students, hidden ones never are.
    is_sample: bool = False
    points: int = Field(default=1, ge=1, le=100)


class TestCasesIn(BaseModel):
    """Full ordered list of the problem's tests."""

    __test__ = False

    test_cases: list[TestCaseIn] = Field(max_length=TESTS_MAX)


class SampleTest(BaseModel):
    position: int
    input: str
    expected_output: str


class TestCaseRead(SampleTest):
    """Owner (teacher) only."""

    __test__ = False

    is_sample: bool
    points: int


class MyProblemState(BaseModel):
    """Student's own practice progress (submissions outside exams)."""

    submission_count: int
    best_score: int | None
    best_max_score: int | None
    solved: bool
    # The queued/running submission, if any (one at a time).
    active_submission_id: uuid.UUID | None


class ProblemRead(BaseModel):
    """Safe for students: only the sample tests."""

    id: uuid.UUID
    title: str
    statement: str
    difficulty: str
    topic: str | None
    time_limit_ms: int
    memory_limit_mb: int
    starter_code: str | None
    visibility: str
    group_id: uuid.UUID | None
    group_name: str | None
    owner_name: str
    is_mine: bool
    is_published: bool
    test_count: int
    total_points: int
    samples: list[SampleTest]
    created_at: datetime
    # Students only.
    my: MyProblemState | None = None


class ProblemDetail(ProblemRead):
    """Owner (teacher) only: every test with expected output."""

    has_submissions: bool
    test_cases: list[TestCaseRead]


class ProblemBrief(BaseModel):
    """List item (no statement, no tests)."""

    id: uuid.UUID
    title: str
    difficulty: str
    topic: str | None
    visibility: str
    group_name: str | None
    owner_name: str
    is_mine: bool
    is_published: bool
    test_count: int
    total_points: int
    created_at: datetime
    my: MyProblemState | None = None

