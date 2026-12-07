import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Text, text
from sqlmodel import Field, SQLModel

from app.db.models._columns import created_at_field
from app.db.models.question import sql_in

SUBMISSION_STATUSES = ("queued", "running", "done")
VERDICTS = (
    "accepted",
    "wrong_answer",
    "time_limit_exceeded",
    "memory_limit_exceeded",
    "runtime_error",
    "compile_error",
    "output_limit_exceeded",
    "internal_error",
    "cancelled",
)


class Submission(SQLModel, table=True):
    """One C++ solution. Also the judge queue: queued -> running -> done
    (the worker takes rows with SELECT ... FOR UPDATE SKIP LOCKED)."""

    __tablename__ = "submissions"
    __table_args__ = (
        CheckConstraint(sql_in("status", SUBMISSION_STATUSES), name="status"),
        CheckConstraint(f"verdict IS NULL OR {sql_in('verdict', VERDICTS)}", name="verdict"),
        CheckConstraint("status <> 'done' OR verdict IS NOT NULL", name="done_has_verdict"),
        # Queue scan.
        Index(
            "ix_submissions_queued_created_at",
            "created_at",
            postgresql_where=text("status = 'queued'"),
        ),
        # One active submission per student (decision 8 in docs/architecture.md).
        Index(
            "uq_submissions_one_active",
            "user_id",
            unique=True,
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
        Index("ix_submissions_user_id_problem_id", "user_id", "problem_id"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", ondelete="CASCADE")
    # A problem with submissions cannot be deleted (service: PROBLEM_IN_USE; FK NO ACTION).
    problem_id: uuid.UUID = Field(foreign_key="problems.id", index=True)
    # Set when sent from inside an exam attempt.
    attempt_id: uuid.UUID | None = Field(default=None, foreign_key="attempts.id", index=True, ondelete="CASCADE")
    # Never write this to application logs.
    source_code: str = Field(sa_type=Text)
    status: str = Field(default="queued", max_length=8)
    verdict: str | None = Field(default=None, max_length=24)
    passed_count: int = Field(default=0)
    total_count: int = Field(default=0)
    # Sum of points of passed tests / sum of all points.
    score: int | None = None
    max_score: int | None = None
    # Max over the tests that ran.
    time_ms: int | None = None
    memory_kb: int | None = None
    # Compiler messages (compile_error only), truncated.
    compile_output: str | None = Field(default=None, sa_type=Text)
    created_at: datetime = created_at_field()
    started_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    finished_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))


class SubmissionResult(SQLModel, table=True):
    """Verdict of one test. Keyed by test number, not test_case id, so a teacher
    can still edit the tests of a problem that already has submissions."""

    __tablename__ = "submission_results"
    __table_args__ = (CheckConstraint(sql_in("verdict", VERDICTS), name="verdict"),)

    submission_id: uuid.UUID = Field(foreign_key="submissions.id", primary_key=True, ondelete="CASCADE")
    position: int = Field(primary_key=True)
    is_sample: bool = Field(default=False)
    verdict: str = Field(max_length=24)
    time_ms: int | None = None
    memory_kb: int | None = None
