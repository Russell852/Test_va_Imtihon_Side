"""Dashboards, results history and group analytics (docs/architecture.md section 7)."""

import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from app.core.deps import SessionDep, StudentUser, TeacherUser
from app.schemas.dashboard import GroupAnalytics, ResultsMe, StudentDashboard, TeacherDashboard
from app.services import dashboard as dashboard_service

router = APIRouter(prefix="/api/v1", tags=["dashboard"])


@router.get("/dashboard/student", response_model=StudentDashboard)
def student_dashboard(session: SessionDep, student: StudentUser) -> StudentDashboard:
    return dashboard_service.student_dashboard(session, student)


@router.get("/dashboard/teacher", response_model=TeacherDashboard)
def teacher_dashboard(session: SessionDep, teacher: TeacherUser) -> TeacherDashboard:
    return dashboard_service.teacher_dashboard(session, teacher)


@router.get("/results/me", response_model=ResultsMe)
def my_results(
    session: SessionDep,
    student: StudentUser,
    kind: Literal["exam", "test"] | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ResultsMe:
    return dashboard_service.my_results(session, student, kind, limit, offset)


@router.get("/groups/{group_id}/analytics", response_model=GroupAnalytics)
def group_analytics(
    group_id: uuid.UUID,
    session: SessionDep,
    teacher: TeacherUser,
    exam_id: uuid.UUID | None = None,
) -> GroupAnalytics:
    return dashboard_service.group_analytics(session, teacher, group_id, exam_id)
