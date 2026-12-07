import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Text, UniqueConstraint
from sqlmodel import Field, SQLModel

from app.db.models._columns import created_at_field, utcnow
from app.db.models.question import sql_in

PROCTOR_KINDS = ("tab_hidden", "window_blur", "fullscreen_exit", "copy", "paste", "context_menu")


class Exam(SQLModel, table=True):
    """Scheduled exam for one group. Status (scheduled/open/closed) is computed
    from starts_at/ends_at on the server, never stored.
    Rules: .claude/skills/exam-session-rules."""

    __tablename__ = "exams"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="window"),
        CheckConstraint("duration_minutes BETWEEN 1 AND 600", name="duration_range"),
        CheckConstraint("pass_percent BETWEEN 0 AND 100", name="pass_percent_range"),
        Index("ix_exams_group_id_starts_at", "group_id", "starts_at"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(foreign_key="users.id", index=True, ondelete="CASCADE")
    # A group with exams cannot be deleted (FK NO ACTION), same as tests.
    group_id: uuid.UUID = Field(foreign_key="groups.id")
    title: str = Field(max_length=200)
    description: str | None = Field(default=None, sa_type=Text)
    starts_at: datetime = Field(sa_type=DateTime(timezone=True))
    ends_at: datetime = Field(sa_type=DateTime(timezone=True))
    duration_minutes: int
    pass_percent: int = Field(default=60)
    is_published: bool = Field(default=False)
    # Shuffle question order per attempt (options are always shuffled).
    shuffle: bool = Field(default=True)
    created_at: datetime = created_at_field()


class ExamItem(SQLModel, table=True):
    """One item of an exam: an MCQ question or a C++ problem (exactly one of the two)."""

    __tablename__ = "exam_items"
    __table_args__ = (
        UniqueConstraint("exam_id", "question_id", name="uq_exam_items_exam_id_question_id"),
        UniqueConstraint("exam_id", "problem_id", name="uq_exam_items_exam_id_problem_id"),
        CheckConstraint("points > 0", name="points_positive"),
        CheckConstraint("num_nonnulls(question_id, problem_id) = 1", name="one_item"),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    exam_id: uuid.UUID = Field(foreign_key="exams.id", index=True, ondelete="CASCADE")
    # A question or problem used in an exam cannot be deleted (FK NO ACTION).
    question_id: uuid.UUID | None = Field(default=None, foreign_key="questions.id", index=True)
    problem_id: uuid.UUID | None = Field(default=None, foreign_key="problems.id", index=True)
    position: int
    points: int = Field(default=1)


class ExamExtraAttempt(SQLModel, table=True):
    """Extra attempts a teacher granted to one student. Allowed = 1 + extra_count."""

    __tablename__ = "exam_extra_attempts"
    __table_args__ = (CheckConstraint("extra_count BETWEEN 0 AND 20", name="extra_count_range"),)

    exam_id: uuid.UUID = Field(foreign_key="exams.id", primary_key=True, ondelete="CASCADE")
    user_id: uuid.UUID = Field(foreign_key="users.id", primary_key=True, ondelete="CASCADE")
    extra_count: int = Field(default=0)
    granted_by: uuid.UUID = Field(foreign_key="users.id", ondelete="CASCADE")
    granted_at: datetime = Field(default_factory=utcnow, sa_type=DateTime(timezone=True))


class ProctorEvent(SQLModel, table=True):
    """Browser event during an exam attempt. Information, not proof of cheating."""

    __tablename__ = "proctor_events"
    __table_args__ = (CheckConstraint(sql_in("kind", PROCTOR_KINDS), name="kind"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    attempt_id: uuid.UUID = Field(foreign_key="attempts.id", index=True, ondelete="CASCADE")
    kind: str = Field(max_length=16)
    client_at: datetime | None = Field(default=None, sa_type=DateTime(timezone=True))
    at: datetime = Field(default_factory=utcnow, sa_type=DateTime(timezone=True))
