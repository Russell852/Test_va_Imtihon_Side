import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.deps import CurrentUser, SessionDep, StudentUser
from app.schemas.attempt import AnswerIn, AnswerSaved, AttemptResult, AttemptSummary, AttemptView, ProctorEventIn
from app.schemas.common import Page
from app.services import attempts as attempts_service

router = APIRouter(prefix="/api/v1/attempts", tags=["attempts"])


@router.get("", response_model=Page[AttemptSummary])
def list_my_attempts(
    session: SessionDep,
    student: StudentUser,
    test_id: uuid.UUID | None = None,
    exam_id: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[AttemptSummary]:
    return attempts_service.list_my_attempts(session, student, test_id, exam_id, limit, offset)


@router.get("/{attempt_id}", response_model=AttemptView)
def get_attempt(attempt_id: uuid.UUID, session: SessionDep, student: StudentUser) -> AttemptView:
    return attempts_service.get_attempt(session, student, attempt_id)


@router.put("/{attempt_id}/answers/{question_id}", response_model=AnswerSaved)
def save_answer(
    attempt_id: uuid.UUID, question_id: uuid.UUID, data: AnswerIn, session: SessionDep, student: StudentUser
) -> AnswerSaved:
    return attempts_service.save_answer(session, student, attempt_id, question_id, data.option_id)


@router.post("/{attempt_id}/submit", response_model=AttemptResult)
def submit(attempt_id: uuid.UUID, session: SessionDep, student: StudentUser) -> AttemptResult:
    return attempts_service.submit(session, student, attempt_id)


# The student who made the attempt, or the teacher who owns the test/exam.
@router.get("/{attempt_id}/result", response_model=AttemptResult)
def get_result(attempt_id: uuid.UUID, session: SessionDep, user: CurrentUser) -> AttemptResult:
    return attempts_service.get_result(session, user, attempt_id)


# Exam anti-cheat event (tab_hidden, window_blur, ...). Information only.
@router.post("/{attempt_id}/events", status_code=204)
def record_event(attempt_id: uuid.UUID, data: ProctorEventIn, session: SessionDep, student: StudentUser) -> Response:
    attempts_service.record_event(session, student, attempt_id, data)
    return Response(status_code=204)
