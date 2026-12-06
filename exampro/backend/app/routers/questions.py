import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.deps import SessionDep, TeacherUser
from app.schemas.common import Page
from app.schemas.question import Difficulty, QuestionIn, QuestionRead, QuestionScope
from app.services import questions as questions_service

# Question bank: teachers only (responses contain is_correct).
router = APIRouter(prefix="/api/v1/questions", tags=["questions"])


@router.post("", response_model=QuestionRead, status_code=201)
def create_question(data: QuestionIn, session: SessionDep, teacher: TeacherUser) -> QuestionRead:
    return questions_service.create_question(session, teacher, data)


@router.get("", response_model=Page[QuestionRead])
def list_questions(
    session: SessionDep,
    teacher: TeacherUser,
    scope: QuestionScope = "mine",
    topic: Annotated[str | None, Query(max_length=100)] = None,
    difficulty: Difficulty | None = None,
    q: Annotated[str | None, Query(max_length=200)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[QuestionRead]:
    return questions_service.list_questions(
        session,
        teacher,
        scope=scope,
        topic=topic,
        difficulty=difficulty,
        search=q,
        limit=limit,
        offset=offset,
    )


@router.get("/{question_id}", response_model=QuestionRead)
def get_question(question_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> QuestionRead:
    return questions_service.get_question(session, teacher, question_id)


@router.put("/{question_id}", response_model=QuestionRead)
def update_question(
    question_id: uuid.UUID, data: QuestionIn, session: SessionDep, teacher: TeacherUser
) -> QuestionRead:
    return questions_service.update_question(session, teacher, question_id, data)


@router.delete("/{question_id}", status_code=204)
def delete_question(question_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> Response:
    questions_service.delete_question(session, teacher, question_id)
    return Response(status_code=204)


@router.post("/{question_id}/copy", response_model=QuestionRead, status_code=201)
def copy_question(question_id: uuid.UUID, session: SessionDep, teacher: TeacherUser) -> QuestionRead:
    return questions_service.copy_question(session, teacher, question_id)
