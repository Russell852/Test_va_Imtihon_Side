import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.deps import CurrentUser, SessionDep, StudentUser, TeacherUser
from app.schemas.common import Page
from app.schemas.question import Difficulty
from app.schemas.problem import ProblemBrief, ProblemDetail, ProblemIn, ProblemRead, ProblemScope, TestCasesIn
from app.schemas.submission import SubmissionIn, SubmissionRead, SubmissionSummary
from app.services import problems as problems_service
from app.services import submissions as submissions_service

router = APIRouter(prefix="/api/v1/problems", tags=["problems"])


@router.post("", response_model=ProblemDetail, status_code=201)
def create_problem(data: ProblemIn, session: SessionDep, teacher: TeacherUser) -> ProblemDetail:
    return problems_service.create_problem(session, teacher, data)


# Teacher: scope=mine (own, drafts too) or scope=public (bank). Student: problems open to them.
@router.get("", response_model=Page[ProblemBrief])
def list_problems(
    session: SessionDep,
    user: CurrentUser,
    scope: ProblemScope = "mine",
    q: Annotated[str | None, Query(max_length=200)] = None,
    difficulty: Difficulty | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[ProblemBrief]:
    return problems_service.list_problems(session, user, scope, limit, offset, search=q, difficulty=difficulty)


# Owner gets ProblemDetail (all tests); everyone else ProblemRead (samples only).
@router.get("/{problem_id}", response_model=ProblemDetail | ProblemRead)
def get_problem(problem_id: uuid.UUID, session: SessionDep, user: CurrentUser) -> ProblemDetail | ProblemRead:
    return problems_service.get_problem(session, user, problem_id)


@router.put("/{problem_id}", response_model=ProblemDetail)
def update_problem(problem_id: uuid.UUID, data: ProblemIn, session: SessionDep, teacher: TeacherUser) -> ProblemDetail:
    return problems_service.update_problem(session, teacher, problem_id, data)


@router.put("/{problem_id}/test-cases", response_model=ProblemDetail)
def set_test_cases(
    problem_id: uuid.UUID, data: TestCasesIn, session: SessionDep, teacher: TeacherUser
) -> ProblemDetail:
    return problems_service.set_test_cases(session, teacher, problem_id, data)


@router.delete("/{problem_id}", status_code=204)
def delete_problem(problem_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> Response:
    problems_service.delete_problem(session, teacher, problem_id)
    return Response(status_code=204)


@router.post("/{problem_id}/copy", response_model=ProblemDetail, status_code=201)
def copy_problem(problem_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> ProblemDetail:
    return problems_service.copy_problem(session, teacher, problem_id)


# Enqueue a solution (practice, or inside an exam attempt with attempt_id).
@router.post("/{problem_id}/submissions", response_model=SubmissionRead, status_code=201)
def create_submission(
    problem_id: uuid.UUID, data: SubmissionIn, session: SessionDep, student: StudentUser
) -> SubmissionRead:
    return submissions_service.create_submission(session, student, problem_id, data)


# Student: own submissions. Owner teacher: everyone's.
@router.get("/{problem_id}/submissions", response_model=Page[SubmissionSummary])
def list_submissions(
    problem_id: uuid.UUID,
    session: SessionDep,
    user: CurrentUser,
    attempt_id: uuid.UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[SubmissionSummary]:
    return submissions_service.list_submissions(session, user, problem_id, attempt_id, limit, offset)
