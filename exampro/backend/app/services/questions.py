import uuid
from collections import defaultdict

from sqlalchemy import any_, delete, func
from sqlmodel import Session, select

from app.core.errors import AppError
from app.db.models import Attempt, ExamItem, Question, QuestionOption, TestQuestion, User
from app.schemas.common import Page
from app.schemas.question import OptionRead, QuestionIn, QuestionRead, QuestionScope


def used_in_attempts(session: Session, question_id: uuid.UUID) -> bool:
    """True if any attempt (running or finished) contains it: editing would change
    what students saw or how they were graded. Copy the question instead."""
    return (
        session.exec(select(Attempt.id).where(any_(Attempt.question_ids) == question_id).limit(1)).first() is not None
    )


def in_any_test(session: Session, question_id: uuid.UUID) -> bool:
    """Used by a practice test or an exam."""
    in_test = select(TestQuestion.test_id).where(TestQuestion.question_id == question_id)
    in_exam = select(ExamItem.exam_id).where(ExamItem.question_id == question_id)
    return session.exec(in_test).first() is not None or session.exec(in_exam).first() is not None


# --- helpers ------------------------------------------------------------------


def _blank_to_none(value: str | None) -> str | None:
    return value or None


def _check_options(data: QuestionIn) -> None:
    if sum(o.is_correct for o in data.options) != 1:
        raise AppError("INVALID_OPTIONS", status=400, detail="Exactly one option must be correct")


def _apply(question: Question, data: QuestionIn) -> None:
    question.text = data.text
    question.explanation = _blank_to_none(data.explanation)
    question.topic = _blank_to_none(data.topic)
    question.difficulty = data.difficulty
    question.points = data.points
    question.visibility = data.visibility


def _add_options(session: Session, question_id: uuid.UUID, options) -> None:
    for position, option in enumerate(options):
        session.add(
            QuestionOption(
                question_id=question_id,
                text=option.text,
                is_correct=option.is_correct,
                position=position,
            )
        )


def to_read(session: Session, questions: list[Question], viewer: User) -> list[QuestionRead]:
    if not questions:
        return []
    ids = [q.id for q in questions]
    options: dict[uuid.UUID, list[OptionRead]] = defaultdict(list)
    for o in session.exec(
        select(QuestionOption)
        .where(QuestionOption.question_id.in_(ids))
        .order_by(QuestionOption.question_id, QuestionOption.position)
    ).all():
        options[o.question_id].append(
            OptionRead(id=o.id, text=o.text, is_correct=o.is_correct, position=o.position)
        )
    owner_ids = {q.owner_id for q in questions}
    names = dict(session.exec(select(User.id, User.full_name).where(User.id.in_(owner_ids))).all())
    return [
        QuestionRead(
            id=q.id,
            owner_id=q.owner_id,
            owner_name=names.get(q.owner_id, ""),
            is_mine=q.owner_id == viewer.id,
            type=q.type,
            text=q.text,
            explanation=q.explanation,
            topic=q.topic,
            difficulty=q.difficulty,
            points=q.points,
            visibility=q.visibility,
            created_at=q.created_at,
            options=options[q.id],
        )
        for q in questions
    ]


def _get(session: Session, question_id: uuid.UUID) -> Question:
    question = session.get(Question, question_id)
    if question is None:
        raise AppError("NOT_FOUND", status=404, detail="Question not found")
    return question


def get_visible(session: Session, teacher: User, question_id: uuid.UUID) -> Question:
    """Own questions and public questions of other teachers."""
    question = _get(session, question_id)
    if question.owner_id != teacher.id and question.visibility != "public":
        raise AppError("FORBIDDEN", status=403, detail="Not your question")
    return question


def _get_owned(session: Session, teacher: User, question_id: uuid.UUID) -> Question:
    question = _get(session, question_id)
    if question.owner_id != teacher.id:
        raise AppError("FORBIDDEN", status=403, detail="Not your question")
    return question


def escape_like(value: str) -> str:
    """For ILIKE with a backslash ESCAPE: user text never acts as a wildcard."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# --- use cases ----------------------------------------------------------------


def create_question(session: Session, teacher: User, data: QuestionIn) -> QuestionRead:
    _check_options(data)
    question = Question(owner_id=teacher.id, text=data.text)
    _apply(question, data)
    session.add(question)
    session.flush()
    _add_options(session, question.id, data.options)
    session.commit()
    session.refresh(question)
    return to_read(session, [question], teacher)[0]


def list_questions(
    session: Session,
    teacher: User,
    *,
    scope: QuestionScope,
    topic: str | None,
    difficulty: str | None,
    search: str | None,
    limit: int,
    offset: int,
) -> Page[QuestionRead]:
    conditions = [Question.owner_id == teacher.id] if scope == "mine" else [Question.visibility == "public"]
    if topic and topic.strip():
        conditions.append(func.lower(Question.topic) == topic.strip().lower())
    if difficulty:
        conditions.append(Question.difficulty == difficulty)
    if search and search.strip():
        conditions.append(Question.text.ilike(f"%{escape_like(search.strip())}%", escape="\\"))

    total = session.exec(select(func.count()).select_from(Question).where(*conditions)).one()
    rows = session.exec(
        select(Question)
        .where(*conditions)
        .order_by(Question.created_at.desc(), Question.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return Page[QuestionRead](items=to_read(session, list(rows), teacher), total=total)


def get_question(session: Session, teacher: User, question_id: uuid.UUID) -> QuestionRead:
    return to_read(session, [get_visible(session, teacher, question_id)], teacher)[0]


def update_question(
    session: Session, teacher: User, question_id: uuid.UUID, data: QuestionIn
) -> QuestionRead:
    question = _get_owned(session, teacher, question_id)
    _check_options(data)
    if used_in_attempts(session, question.id):
        raise AppError("QUESTION_IN_USE", status=409, detail="Students already got this question; copy it to edit")
    _apply(question, data)
    session.add(question)
    session.exec(delete(QuestionOption).where(QuestionOption.question_id == question.id))
    _add_options(session, question.id, data.options)
    session.commit()
    session.refresh(question)
    return to_read(session, [question], teacher)[0]


def delete_question(session: Session, teacher: User, question_id: uuid.UUID) -> None:
    question = _get_owned(session, teacher, question_id)
    if in_any_test(session, question.id) or used_in_attempts(session, question.id):
        raise AppError("QUESTION_IN_USE", status=409, detail="Question is used and cannot be deleted")
    session.delete(question)
    session.commit()


def copy_question(session: Session, teacher: User, question_id: uuid.UUID) -> QuestionRead:
    """Private copy owned by the teacher (own or someone's public question)."""
    source = get_visible(session, teacher, question_id)
    copy = Question(
        owner_id=teacher.id,
        type=source.type,
        text=source.text,
        explanation=source.explanation,
        topic=source.topic,
        difficulty=source.difficulty,
        points=source.points,
        visibility="private",
    )
    session.add(copy)
    session.flush()
    options = session.exec(
        select(QuestionOption)
        .where(QuestionOption.question_id == source.id)
        .order_by(QuestionOption.position)
    ).all()
    _add_options(session, copy.id, options)
    session.commit()
    session.refresh(copy)
    return to_read(session, [copy], teacher)[0]
