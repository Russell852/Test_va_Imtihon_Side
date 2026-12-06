"""Dashboards, results history and group analytics (MVP stage 5).

Metric definitions: docs/architecture.md section 7. Percents are integers 0..100;
None means "no data yet" (the UI shows an empty state, not 0).
"""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.exam import ExamStatus

ResultKind = Literal["exam", "test"]


class ResultStats(BaseModel):
    """Over the student's finished attempts (submitted or expired)."""

    completed: int
    average_percent: int | None
    # Share (0..100) of finished attempts with percent >= pass mark.
    passed_percent: int | None
    best_percent: int | None


class MonthPoint(BaseModel):
    """One calendar month in Tashkent time, e.g. "2026-12"."""

    month: str
    average_percent: int | None
    count: int


class ResultRow(BaseModel):
    attempt_id: uuid.UUID
    kind: ResultKind
    # exam_id or test_id
    target_id: uuid.UUID
    title: str
    attempt_no: int
    status: str
    submitted_at: datetime | None
    score: int | None
    max_score: int | None
    percent: int | None
    pass_percent: int
    passed: bool | None
    # Exams: this attempt is the one that counts (the best one).
    is_final: bool
    # A C++ submission sent before the deadline is still being judged.
    pending: bool


class ResultsMe(BaseModel):
    """GET /results/me: {"items", "total"} plus the summary and monthly dynamics."""

    items: list[ResultRow]
    total: int
    stats: ResultStats
    dynamics: list[MonthPoint]


class ExamBrief(BaseModel):
    id: uuid.UUID
    title: str
    group_name: str
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int
    question_count: int


class StudentDashboard(BaseModel):
    server_now: datetime
    stats: ResultStats
    dynamics: list[MonthPoint]
    recent: list[ResultRow]
    # Nearest published exam of the student's groups with starts_at in the future.
    next_exam: ExamBrief | None
    # Open now and the student still has an attempt left or one running.
    open_exams: list[ExamBrief]


class TeacherDashboard(BaseModel):
    server_now: datetime
    total_tests: int
    total_exams: int
    # Distinct members of the teacher's groups.
    total_students: int
    # Published and starts_at <= now < ends_at.
    active_exams: int
    active_exam_list: list[ExamBrief]


# --- group analytics ------------------------------------------------------------------


class ExamStat(BaseModel):
    id: uuid.UUID
    title: str
    starts_at: datetime
    ends_at: datetime
    status: ExamStatus
    pass_percent: int
    written: int
    passed: int
    average_percent: int | None


class StudentStat(BaseModel):
    student_id: uuid.UUID
    student_name: str
    student_email: str
    # False: left the group (or was never in it) but wrote one of its exams.
    is_member: bool
    exams_written: int
    passed_count: int
    average_percent: int | None
    best_percent: int | None
    # exam_id -> percent of the counted attempt.
    results: dict[uuid.UUID, int]


class QuestionStat(BaseModel):
    question_id: uuid.UUID
    text: str
    exam_id: uuid.UUID
    exam_title: str
    attempts: int
    answered: int
    correct: int
    correct_rate: int | None


class ProblemStat(BaseModel):
    problem_id: uuid.UUID
    title: str
    exam_id: uuid.UUID
    exam_title: str
    attempts: int
    # Full score (every test passed) with a submission before the deadline.
    solved: int
    solve_rate: int | None
    # Mean of earned / points over the attempts.
    average_percent: int | None


class GroupAnalytics(BaseModel):
    """Counted (best) attempt per student and exam. Students outside the group who
    wrote one of its exams are included (docs/architecture.md decision 3)."""

    group_id: uuid.UUID
    group_name: str
    member_count: int
    exam_id: uuid.UUID | None
    average_percent: int | None
    pass_rate: int | None
    exams: list[ExamStat]
    students: list[StudentStat]
    questions: list[QuestionStat]
    problems: list[ProblemStat]
    hardest_questions: list[QuestionStat]
