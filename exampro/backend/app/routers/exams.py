import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.deps import CurrentUser, SessionDep, StudentUser, TeacherUser
from app.schemas.attempt import AttemptView
from app.schemas.common import Page
from app.schemas.exam import (
    ExamDetail,
    ExamIn,
    ExamItemsIn,
    ExamRead,
    ExamResultRow,
    ExamStudentResult,
    ExtraAttemptsIn,
)
from app.services import exams as exams_service

router = APIRouter(prefix="/api/v1/exams", tags=["exams"])


@router.post("", response_model=ExamDetail, status_code=201)
def create_exam(data: ExamIn, session: SessionDep, teacher: TeacherUser) -> ExamDetail:
    return exams_service.create_exam(session, teacher, data)


@router.get("", response_model=Page[ExamRead])
def list_exams(
    session: SessionDep,
    user: CurrentUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[ExamRead]:
    return exams_service.list_exams(session, user, limit, offset)


# Owner teacher gets ExamDetail (with questions and answers); a student gets ExamRead only.
@router.get("/{exam_id}", response_model=ExamDetail | ExamRead)
def get_exam(exam_id: uuid.UUID, session: SessionDep, user: CurrentUser) -> ExamDetail | ExamRead:
    return exams_service.get_exam(session, user, exam_id)


@router.put("/{exam_id}", response_model=ExamDetail)
def update_exam(exam_id: uuid.UUID, data: ExamIn, session: SessionDep, teacher: TeacherUser) -> ExamDetail:
    return exams_service.update_exam(session, teacher, exam_id, data)


@router.put("/{exam_id}/items", response_model=ExamDetail)
def set_items(exam_id: uuid.UUID, data: ExamItemsIn, session: SessionDep, teacher: TeacherUser) -> ExamDetail:
    return exams_service.set_items(session, teacher, exam_id, data)


@router.delete("/{exam_id}", status_code=204)
def delete_exam(exam_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> Response:
    exams_service.delete_exam(session, teacher, exam_id)
    return Response(status_code=204)


# Start an exam attempt, or resume the unfinished one.
@router.post("/{exam_id}/attempts", response_model=AttemptView)
def start_attempt(exam_id: uuid.UUID, session: SessionDep, student: StudentUser) -> AttemptView:
    return exams_service.start_exam_attempt(session, student, exam_id)


@router.get("/{exam_id}/results", response_model=Page[ExamResultRow])
def exam_results(exam_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> Page[ExamResultRow]:
    return exams_service.exam_results(session, teacher, exam_id)


@router.get("/{exam_id}/results/{user_id}", response_model=ExamStudentResult)
def student_result(
    exam_id: uuid.UUID, user_id: uuid.UUID, session: SessionDep, teacher: TeacherUser
) -> ExamStudentResult:
    return exams_service.student_result(session, teacher, exam_id, user_id)


@router.post("/{exam_id}/extra-attempts", response_model=ExamResultRow)
def grant_extra_attempts(
    exam_id: uuid.UUID, data: ExtraAttemptsIn, session: SessionDep, teacher: TeacherUser
) -> ExamResultRow:
    return exams_service.grant_extra_attempts(session, teacher, exam_id, data)
