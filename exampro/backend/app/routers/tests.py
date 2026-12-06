import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.deps import CurrentUser, SessionDep, StudentUser, TeacherUser
from app.schemas.attempt import AttemptView, TestAttemptRow
from app.schemas.common import Page
from app.schemas.question import Difficulty
from app.schemas.test import TestDetail, TestIn, TestQuestionsIn, TestRead
from app.services import attempts as attempts_service
from app.services import tests as tests_service

router = APIRouter(prefix="/api/v1/tests", tags=["tests"])


@router.post("", response_model=TestDetail, status_code=201)
def create_test(data: TestIn, session: SessionDep, teacher: TeacherUser) -> TestDetail:
    return tests_service.create_test(session, teacher, data)


@router.get("", response_model=Page[TestRead])
def list_tests(
    session: SessionDep,
    user: CurrentUser,
    q: Annotated[str | None, Query(max_length=200)] = None,
    difficulty: Difficulty | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[TestRead]:
    return tests_service.list_tests(session, user, limit, offset, search=q, difficulty=difficulty)


# Owner teacher gets TestDetail (with questions and answers); a student gets TestRead only.
@router.get("/{test_id}", response_model=TestDetail | TestRead)
def get_test(test_id: uuid.UUID, session: SessionDep, user: CurrentUser) -> TestDetail | TestRead:
    return tests_service.get_test(session, user, test_id)


@router.put("/{test_id}", response_model=TestDetail)
def update_test(test_id: uuid.UUID, data: TestIn, session: SessionDep, teacher: TeacherUser) -> TestDetail:
    return tests_service.update_test(session, teacher, test_id, data)


@router.put("/{test_id}/questions", response_model=TestDetail)
def set_questions(
    test_id: uuid.UUID, data: TestQuestionsIn, session: SessionDep, teacher: TeacherUser
) -> TestDetail:
    return tests_service.set_questions(session, teacher, test_id, data)


@router.delete("/{test_id}", status_code=204)
def delete_test(test_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> Response:
    tests_service.delete_test(session, teacher, test_id)
    return Response(status_code=204)


# Start a practice attempt, or resume the unfinished one.
@router.post("/{test_id}/attempts", response_model=AttemptView)
def start_attempt(test_id: uuid.UUID, session: SessionDep, student: StudentUser) -> AttemptView:
    return attempts_service.start_test_attempt(session, student, test_id)


# Teacher: every attempt on their own test.
@router.get("/{test_id}/results", response_model=Page[TestAttemptRow])
def test_results(
    test_id: uuid.UUID,
    session: SessionDep,
    teacher: TeacherUser,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[TestAttemptRow]:
    return attempts_service.test_results(session, teacher, test_id, limit, offset)
