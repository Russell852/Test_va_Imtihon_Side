import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.problem import SOURCE_MAX_BYTES


class SubmissionIn(BaseModel):
    # Byte size is checked in the service (SOURCE_TOO_LARGE); this is a cheap first cut.
    source_code: str = Field(min_length=1, max_length=SOURCE_MAX_BYTES)
    # Set when solving inside an exam attempt.
    attempt_id: uuid.UUID | None = None


class SubmissionTestRead(BaseModel):
    """One test's verdict. For hidden tests this is all a student ever gets:
    the number and the verdict, never the input or the expected output."""

    position: int
    is_sample: bool
    verdict: str
    time_ms: int | None
    memory_kb: int | None


class SubmissionSummary(BaseModel):
    id: uuid.UUID
    problem_id: uuid.UUID
    problem_title: str
    attempt_id: uuid.UUID | None
    user_id: uuid.UUID
    student_name: str
    # queued | running | done
    status: str
    verdict: str | None
    passed_count: int
    total_count: int
    score: int | None
    max_score: int | None
    time_ms: int | None
    memory_kb: int | None
    created_at: datetime
    finished_at: datetime | None


class SubmissionRead(SubmissionSummary):
    """The author or the problem owner only."""

    source_code: str
    compile_output: str | None
    results: list[SubmissionTestRead]
