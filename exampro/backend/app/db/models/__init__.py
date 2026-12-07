# Import every table model here so Alembic autogenerate sees it via SQLModel.metadata.
from sqlmodel import SQLModel

# Explicit constraint/index names (ix_<table>_<col>, uq_<table>_<col>, ...).
# Must be set before any table class is defined, so keep it above the imports.
SQLModel.metadata.naming_convention = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

from app.db.models.attempt import Attempt, AttemptAnswer  # noqa: E402
from app.db.models.exam import Exam, ExamExtraAttempt, ExamItem, ProctorEvent  # noqa: E402
from app.db.models.group import Group, GroupMember  # noqa: E402
from app.db.models.problem import Problem, TestCase  # noqa: E402
from app.db.models.question import Question, QuestionOption  # noqa: E402
from app.db.models.submission import Submission, SubmissionResult  # noqa: E402
from app.db.models.test import Test, TestQuestion  # noqa: E402
from app.db.models.user import User, UserRole  # noqa: E402

__all__ = [
    "Attempt",
    "AttemptAnswer",
    "Exam",
    "ExamExtraAttempt",
    "ExamItem",
    "Group",
    "GroupMember",
    "Problem",
    "ProctorEvent",
    "Question",
    "QuestionOption",
    "Submission",
    "SubmissionResult",
    "Test",
    "TestCase",
    "TestQuestion",
    "User",
    "UserRole",
]
