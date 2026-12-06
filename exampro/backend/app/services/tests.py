import uuid

from sqlalchemy import delete, func, or_
from sqlmodel import Session, select

from app.core.errors import AppError
from app.db.models import Group, GroupMember, Question, Test, TestQuestion, User, UserRole
from app.schemas.common import Page
from app.schemas.test import TestDetail, TestIn, TestQuestionsIn, TestRead
from app.services import questions as questions_service

# --- access -------------------------------------------------------------------


def student_visible_condition(student: User):
    """SQL condition: published and either public or for a group the student is in."""
    my_groups = select(GroupMember.group_id).where(GroupMember.user_id == student.id)
    return (Test.is_published.is_(True)) & or_(
        Test.visibility == "public",
        (Test.visibility == "group") & Test.group_id.in_(my_groups),
    )


def get_for_student(session: Session, student: User, test_id: uuid.UUID) -> Test:
    """404 for tests the student may not see (do not reveal they exist)."""
    test = session.exec(select(Test).where(Test.id == test_id, student_visible_condition(student))).first()
    if test is None:
        raise AppError("NOT_FOUND", status=404, detail="Test not found")
    return test


def _get(session: Session, test_id: uuid.UUID) -> Test:
    test = session.get(Test, test_id)
    if test is None:
        raise AppError("NOT_FOUND", status=404, detail="Test not found")
    return test


def get_owned(session: Session, teacher: User, test_id: uuid.UUID) -> Test:
    test = _get(session, test_id)
    if test.owner_id != teacher.id:
        raise AppError("FORBIDDEN", status=403, detail="Not your test")
    return test


# --- helpers ------------------------------------------------------------------


def question_ids(session: Session, test_id: uuid.UUID) -> list[uuid.UUID]:
    return list(
        session.exec(
            select(TestQuestion.question_id).where(TestQuestion.test_id == test_id).order_by(TestQuestion.position)
        ).all()
    )


def _check_settings(session: Session, teacher: User, data: TestIn, question_count: int) -> None:
    if data.visibility == "group":
        group = session.get(Group, data.group_id) if data.group_id else None
        if group is None or group.owner_id != teacher.id:
            raise AppError("INVALID_GROUP", status=400, detail="Choose one of your groups")
    if data.is_published and question_count == 0:
        raise AppError("TEST_EMPTY", status=409, detail="Add questions before publishing")


def _apply(test: Test, data: TestIn) -> None:
    test.title = data.title
    test.description = data.description or None
    test.difficulty = data.difficulty
    test.duration_minutes = data.duration_minutes
    test.visibility = data.visibility
    test.group_id = data.group_id
    test.is_published = data.is_published


def _to_read(session: Session, tests: list[Test], viewer: User) -> list[TestRead]:
    if not tests:
        return []
    ids = [t.id for t in tests]
    stats = {
        test_id: (count, points or 0)
        for test_id, count, points in session.exec(
            select(TestQuestion.test_id, func.count(), func.sum(Question.points))
            .join(Question, Question.id == TestQuestion.question_id)
            .where(TestQuestion.test_id.in_(ids))
            .group_by(TestQuestion.test_id)
        ).all()
    }
    owners = dict(session.exec(select(User.id, User.full_name).where(User.id.in_({t.owner_id for t in tests}))).all())
    group_ids = {t.group_id for t in tests if t.group_id}
    groups = dict(session.exec(select(Group.id, Group.name).where(Group.id.in_(group_ids))).all()) if group_ids else {}
    return [
        TestRead(
            id=t.id,
            title=t.title,
            description=t.description,
            difficulty=t.difficulty,
            duration_minutes=t.duration_minutes,
            visibility=t.visibility,
            group_id=t.group_id,
            group_name=groups.get(t.group_id),
            owner_name=owners.get(t.owner_id, ""),
            is_mine=t.owner_id == viewer.id,
            is_published=t.is_published,
            question_count=stats.get(t.id, (0, 0))[0],
            total_points=stats.get(t.id, (0, 0))[1],
            created_at=t.created_at,
        )
        for t in tests
    ]


def _detail(session: Session, test: Test, teacher: User) -> TestDetail:
    ids = question_ids(session, test.id)
    by_id = {q.id: q for q in session.exec(select(Question).where(Question.id.in_(ids))).all()} if ids else {}
    questions = questions_service.to_read(session, [by_id[i] for i in ids], teacher)
    return TestDetail(**_to_read(session, [test], teacher)[0].model_dump(), questions=questions)


# --- use cases ----------------------------------------------------------------


def create_test(session: Session, teacher: User, data: TestIn) -> TestDetail:
    _check_settings(session, teacher, data, question_count=0)
    test = Test(owner_id=teacher.id, title=data.title)
    _apply(test, data)
    session.add(test)
    session.commit()
    session.refresh(test)
    return _detail(session, test, teacher)


def list_tests(
    session: Session,
    user: User,
    limit: int,
    offset: int,
    *,
    search: str | None = None,
    difficulty: str | None = None,
) -> Page[TestRead]:
    """Teacher: own tests (drafts too). Student: published tests open to them.
    search: part of the title (case-insensitive); difficulty: easy | medium | hard."""
    if user.role == UserRole.teacher:
        condition = Test.owner_id == user.id
    else:
        condition = student_visible_condition(user)
    if difficulty:
        condition = condition & (Test.difficulty == difficulty)
    if search and search.strip():
        condition = condition & Test.title.ilike(f"%{questions_service.escape_like(search.strip())}%", escape="\\")
    total = session.exec(select(func.count()).select_from(Test).where(condition)).one()
    rows = session.exec(
        select(Test).where(condition).order_by(Test.created_at.desc(), Test.id).limit(limit).offset(offset)
    ).all()
    return Page[TestRead](items=_to_read(session, list(rows), user), total=total)


def get_test(session: Session, user: User, test_id: uuid.UUID) -> TestRead | TestDetail:
    if user.role == UserRole.teacher:
        return _detail(session, get_owned(session, user, test_id), user)
    return _to_read(session, [get_for_student(session, user, test_id)], user)[0]


def update_test(session: Session, teacher: User, test_id: uuid.UUID, data: TestIn) -> TestDetail:
    test = get_owned(session, teacher, test_id)
    _check_settings(session, teacher, data, question_count=len(question_ids(session, test.id)))
    _apply(test, data)
    session.add(test)
    session.commit()
    session.refresh(test)
    return _detail(session, test, teacher)


def set_questions(session: Session, teacher: User, test_id: uuid.UUID, data: TestQuestionsIn) -> TestDetail:
    test = get_owned(session, teacher, test_id)
    ids = data.question_ids
    if len(set(ids)) != len(ids):
        raise AppError("INVALID_QUESTIONS", status=400, detail="Duplicate question ids")
    if ids:
        owned = set(
            session.exec(select(Question.id).where(Question.id.in_(ids), Question.owner_id == teacher.id)).all()
        )
        if len(owned) != len(ids):
            raise AppError("INVALID_QUESTIONS", status=400, detail="Unknown question or not yours (copy it first)")
    if test.is_published and not ids:
        raise AppError("TEST_EMPTY", status=409, detail="A published test needs at least one question")

    session.exec(delete(TestQuestion).where(TestQuestion.test_id == test.id))
    for position, question_id in enumerate(ids):
        session.add(TestQuestion(test_id=test.id, question_id=question_id, position=position))
    session.commit()
    session.refresh(test)
    return _detail(session, test, teacher)


def delete_test(session: Session, teacher: User, test_id: uuid.UUID) -> None:
    test = get_owned(session, teacher, test_id)
    session.delete(test)
    session.commit()
