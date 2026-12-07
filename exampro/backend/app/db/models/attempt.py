import uuid
from datetime import datetime

from sqlalchemy import ARRAY, CheckConstraint, DateTime, Index, UniqueConstraint, Uuid, text
from sqlmodel import Field, SQLModel

from app.db.models._columns import utcnow
from app.db.models.question import sql_in

ATTEMPT_STATUSES = ("in_progress", "submitted", "expired")


class Attempt(SQLModel, table=True):
    """One try of a practice test or an exam (exactly one of test_id/exam_id).
    Rules: .claude/skills/exam-session-rules. The server owns time and grading."""

    __tablename__ = "attempts"
    __table_args__ = (
        CheckConstraint(sql_in("status", ATTEMPT_STATUSES), name="status"),
        CheckConstraint("num_nonnulls(test_id, exam_id) = 1", name="one_target"),
        # At most one unfinished attempt per student and test (also stops double "start").
        Index(
            "uq_attempts_one_open",
            "test_id",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'in_progress'"),
        ),
        Index(
            "uq_attempts_exam_one_open",
            "exam_id",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'in_progress'"),
        ),
        # NULL exam_id (practice) rows never collide.
        UniqueConstraint("exam_id", "user_id", "attempt_no", name="uq_attempts_exam_attempt_no"),
        Index("ix_attempts_user_id_submitted_at", "user_id", "submitted_at"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(foreign_key="users.id", ondelete="CASCADE")
    # Practice results go with the test when a teacher deletes it.
    test_id: uuid.UUID | None = Field(
        default=None, foreign_key="tests.id", index=True, ondelete="CASCADE"
    )
    # An exam with attempts cannot be deleted (service: EXAM_HAS_ATTEMPTS; FK NO ACTION).
    exam_id: uuid.UUID | None = Field(default=None, foreign_key="exams.id", index=True)
    attempt_no: int = Field(default=1)
    # Questions of the test at start time, already shuffled. Later test edits do not
    # change a running or finished attempt.
    question_ids: list[uuid.UUID] = Field(sa_type=ARRAY(Uuid()))
    # Seeds the per-question option shuffle, so a reload shows the same order.
    seed: int
    started_at: datetime = Field(default_factory=utcnow, sa_type=DateTime(timezone=True))
    # NULL = untimed.
    deadline_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    submitted_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    status: str = Field(default="in_progress", max_length=16)
    score: int | None = None
    max_score: int | None = None


class AttemptAnswer(SQLModel, table=True):
    __tablename__ = "attempt_answers"

    attempt_id: uuid.UUID = Field(foreign_key="attempts.id", primary_key=True, ondelete="CASCADE")
    question_id: uuid.UUID = Field(foreign_key="questions.id", primary_key=True)
    selected_option_id: uuid.UUID = Field(foreign_key="question_options.id")
    answered_at: datetime = Field(default_factory=utcnow, sa_type=DateTime(timezone=True))
    # Filled at grading.
    is_correct: bool | None = None
