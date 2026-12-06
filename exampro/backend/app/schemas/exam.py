import uuid
from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field, model_validator

from app.schemas.attempt import AttemptSummary
from app.schemas.problem import ProblemBrief
from app.schemas.question import OptionalText, QuestionRead
from app.schemas.test import Title

ExamStatus = Literal["scheduled", "open", "closed"]


class ExamIn(BaseModel):
    """Create and full update of the exam settings (questions are set separately)."""

    title: Title
    description: OptionalText | None = None
    # Must be one of the teacher's own groups (INVALID_GROUP).
    group_id: uuid.UUID
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    duration_minutes: int = Field(ge=1, le=600)
    pass_percent: int = Field(default=60, ge=0, le=100)
    shuffle: bool = True
    # Publishing needs at least one question (EXAM_EMPTY).
    is_published: bool = False

    @model_validator(mode="after")
    def _window(self) -> "ExamIn":
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be after starts_at")
        return self


class ExamItemIn(BaseModel):
    """An MCQ question or a C++ problem: exactly one of the two ids."""

    question_id: uuid.UUID | None = None
    problem_id: uuid.UUID | None = None
    # None = the question's own points / the problem's total test points.
    points: int | None = Field(default=None, ge=1, le=100)

    @model_validator(mode="after")
    def _one_target(self) -> "ExamItemIn":
        if (self.question_id is None) == (self.problem_id is None):
            raise ValueError("set exactly one of question_id and problem_id")
        return self


class ExamItemsIn(BaseModel):
    """Full ordered list of exam questions (own questions only)."""

    items: list[ExamItemIn] = Field(max_length=200)


class MyExamState(BaseModel):
    """Student's own progress on the exam."""

    attempts_used: int
    attempts_allowed: int
    open_attempt_id: uuid.UUID | None
    # Best finished attempt (services/exams.final_attempt).
    best_attempt_id: uuid.UUID | None
    best_percent: int | None
    passed: bool | None


class ExamRead(BaseModel):
    """Safe for students: no questions, no answers."""

    id: uuid.UUID
    title: str
    description: str | None
    group_id: uuid.UUID
    group_name: str
    owner_name: str
    is_mine: bool
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int
    pass_percent: int
    shuffle: bool
    is_published: bool
    # Computed on the server from starts_at/ends_at.
    status: ExamStatus
    server_now: datetime
    question_count: int
    total_points: int
    created_at: datetime
    # Students only.
    my: MyExamState | None = None


class ExamItemRead(BaseModel):
    position: int
    points: int
    # Exactly one is set.
    question: QuestionRead | None = None
    problem: ProblemBrief | None = None


class ExamDetail(ExamRead):
    """Owner (teacher) only: includes the questions with correct answers."""

    # Published and started: settings and questions can no longer change.
    is_locked: bool
    has_attempts: bool
    items: list[ExamItemRead]


class ExamResultRow(BaseModel):
    """One student of the exam group (or anyone who has an attempt)."""

    student_id: uuid.UUID
    student_name: str
    student_email: str
    attempts_used: int
    attempts_allowed: int
    extra_count: int
    in_progress: bool
    best_attempt_id: uuid.UUID | None
    score: int | None
    max_score: int | None
    percent: int | None
    passed: bool | None
    event_count: int


class ProctorEventRead(BaseModel):
    attempt_id: uuid.UUID
    kind: str
    at: datetime
    client_at: datetime | None


class StudentAttemptRow(AttemptSummary):
    events_by_kind: dict[str, int]


class ExamStudentResult(BaseModel):
    """Teacher: one student's attempts and the event timeline."""

    exam_id: uuid.UUID
    exam_title: str
    student_id: uuid.UUID
    student_name: str
    student_email: str
    attempts_allowed: int
    extra_count: int
    best_attempt_id: uuid.UUID | None
    attempts: list[StudentAttemptRow]
    events: list[ProctorEventRead]


class ExtraAttemptsIn(BaseModel):
    user_id: uuid.UUID
    # Absolute value: allowed attempts = 1 + extra_count.
    extra_count: int = Field(ge=0, le=20)
