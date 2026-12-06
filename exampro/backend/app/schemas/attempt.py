import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.problem import SampleTest


# --- while the attempt runs: NEVER is_correct or explanation here -------------


class LiveOption(BaseModel):
    id: uuid.UUID
    text: str


class LiveQuestion(BaseModel):
    id: uuid.UUID
    text: str
    points: int
    options: list[LiveOption]


class SubmissionState(BaseModel):
    """Short state of one submission (poll GET /submissions/{id} while not done)."""

    id: uuid.UUID
    status: str
    verdict: str | None
    score: int | None
    max_score: int | None


class LiveProblem(BaseModel):
    """A C++ problem of an exam attempt: sample tests only, never hidden ones."""

    id: uuid.UUID
    title: str
    statement: str
    difficulty: str
    time_limit_ms: int
    memory_limit_mb: int
    starter_code: str | None
    samples: list[SampleTest]
    # Exam item points; earned = points * best score fraction.
    points: int
    last_submission: SubmissionState | None
    submission_count: int
    best_score: int | None
    best_max_score: int | None


class AttemptView(BaseModel):
    """What the student sees while taking a test or exam (also used to resume)."""

    id: uuid.UUID
    # Exactly one of test_id / exam_id is set.
    test_id: uuid.UUID | None
    exam_id: uuid.UUID | None
    title: str
    attempt_no: int
    status: str
    started_at: datetime
    deadline_at: datetime | None
    submitted_at: datetime | None
    # The client shows time from these two, never from its own clock alone.
    server_now: datetime
    remaining_seconds: int | None
    questions: list[LiveQuestion]
    # question_id -> selected option id
    answers: dict[uuid.UUID, uuid.UUID]
    # Exams only: C++ problems, after the questions.
    problems: list[LiveProblem] = []


class AnswerIn(BaseModel):
    # None clears the answer.
    option_id: uuid.UUID | None


class AnswerSaved(BaseModel):
    question_id: uuid.UUID
    option_id: uuid.UUID | None
    server_now: datetime


# --- after the attempt is finished ---------------------------------------------


# Exams: before exam.ends_at a student gets answers_hidden=True and every
# is_correct / explanation below is None (others may still be writing).


class ResultOption(BaseModel):
    id: uuid.UUID
    text: str
    is_correct: bool | None


class ResultQuestion(BaseModel):
    id: uuid.UUID
    text: str
    explanation: str | None
    points: int
    options: list[ResultOption]
    selected_option_id: uuid.UUID | None
    is_correct: bool | None


class ResultProblem(BaseModel):
    id: uuid.UUID
    title: str
    points: int
    # Best submission made before deadline_at, scaled to points.
    earned: int
    best_submission_id: uuid.UUID | None
    verdict: str | None
    submission_count: int
    # A submission is still being judged: the score may still go up.
    pending: bool


class AttemptSummary(BaseModel):
    id: uuid.UUID
    test_id: uuid.UUID | None
    exam_id: uuid.UUID | None
    title: str
    attempt_no: int
    status: str
    started_at: datetime
    submitted_at: datetime | None
    score: int | None
    max_score: int | None
    percent: int | None
    # Exams only (pass_percent); None for practice tests.
    passed: bool | None = None


class AttemptResult(AttemptSummary):
    student_name: str
    answers_hidden: bool = False
    # Exams: when the correct answers become visible (exam.ends_at).
    answers_visible_at: datetime | None = None
    questions: list[ResultQuestion]
    problems: list[ResultProblem] = []
    # Submissions sent before the deadline that are still being judged.
    pending_submissions: int = 0


class ProctorEventIn(BaseModel):
    kind: Literal["tab_hidden", "window_blur", "fullscreen_exit", "copy", "paste", "context_menu"]
    client_at: datetime | None = None


class TestAttemptRow(AttemptSummary):
    """Teacher's view of one attempt on their test."""

    __test__ = False

    student_id: uuid.UUID
    student_name: str
    student_email: str
