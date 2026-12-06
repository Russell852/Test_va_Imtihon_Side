"""C++ problems: teacher CRUD and tests, student browsing.

Rules: .claude/skills/code-judge-sandbox. Hidden tests never leave this module in a
student-facing schema: students get ProblemRead (samples only), owners ProblemDetail.
"""

import uuid
from collections import defaultdict
from datetime import UTC, datetime

from sqlalchemy import delete, func, or_
from sqlmodel import Session, select

from app.core.errors import AppError
from app.db.models import Exam, ExamItem, Group, GroupMember, Problem, Submission, TestCase, User, UserRole
from app.schemas.common import Page
from app.schemas.problem import (
    MyProblemState,
    ProblemBrief,
    ProblemDetail,
    ProblemIn,
    ProblemRead,
    ProblemScope,
    SampleTest,
    TestCaseRead,
    TestCasesIn,
)
from app.services import questions as questions_service


def now() -> datetime:
    # Not imported from services.attempts: attempts imports this module.
    return datetime.now(UTC)


# --- access -------------------------------------------------------------------


def student_visible_condition(student: User):
    """Published and either public or for a group the student is in (as tests)."""
    my_groups = select(GroupMember.group_id).where(GroupMember.user_id == student.id)
    return Problem.is_published.is_(True) & or_(
        Problem.visibility == "public",
        (Problem.visibility == "group") & Problem.group_id.in_(my_groups),
    )


def _get(session: Session, problem_id: uuid.UUID) -> Problem:
    problem = session.get(Problem, problem_id)
    if problem is None:
        raise AppError("NOT_FOUND", status=404, detail="Problem not found")
    return problem


def get_owned(session: Session, teacher: User, problem_id: uuid.UUID) -> Problem:
    problem = _get(session, problem_id)
    if problem.owner_id != teacher.id:
        raise AppError("FORBIDDEN", status=403, detail="Not your problem")
    return problem


def get_for_student(session: Session, student: User, problem_id: uuid.UUID) -> Problem:
    """404 for problems the student may not see (do not reveal they exist)."""
    problem = session.exec(select(Problem).where(Problem.id == problem_id, student_visible_condition(student))).first()
    if problem is None:
        raise AppError("NOT_FOUND", status=404, detail="Problem not found")
    return problem


def _get_visible_for_teacher(session: Session, teacher: User, problem_id: uuid.UUID) -> Problem:
    """Own problems and public problems of other teachers (to read or copy)."""
    problem = _get(session, problem_id)
    if problem.owner_id != teacher.id and not (problem.visibility == "public" and problem.is_published):
        raise AppError("FORBIDDEN", status=403, detail="Not your problem")
    return problem


def test_cases(session: Session, problem_id: uuid.UUID) -> list[TestCase]:
    return list(
        session.exec(select(TestCase).where(TestCase.problem_id == problem_id).order_by(TestCase.position)).all()
    )


def has_submissions(session: Session, problem_id: uuid.UUID) -> bool:
    return session.exec(select(Submission.id).where(Submission.problem_id == problem_id).limit(1)).first() is not None


def _in_open_exam(session: Session, problem_id: uuid.UUID) -> bool:
    """Used by a published exam that is running now: tests must not change mid-exam."""
    at = now()
    return (
        session.exec(
            select(Exam.id)
            .join(ExamItem, ExamItem.exam_id == Exam.id)
            .where(
                ExamItem.problem_id == problem_id,
                Exam.is_published.is_(True),
                Exam.starts_at <= at,
                Exam.ends_at > at,
            )
            .limit(1)
        ).first()
        is not None
    )


# --- views --------------------------------------------------------------------


def _stats(session: Session, ids: list[uuid.UUID]) -> dict[uuid.UUID, tuple[int, int]]:
    """problem_id -> (test count, total points)"""
    return {
        pid: (count, points or 0)
        for pid, count, points in session.exec(
            select(TestCase.problem_id, func.count(), func.sum(TestCase.points))
            .where(TestCase.problem_id.in_(ids))
            .group_by(TestCase.problem_id)
        ).all()
    }


def _my_states(session: Session, student: User, ids: list[uuid.UUID]) -> dict[uuid.UUID, MyProblemState]:
    """Practice progress only (submissions outside exam attempts)."""
    subs: dict[uuid.UUID, list[Submission]] = defaultdict(list)
    for s in session.exec(
        select(Submission).where(
            Submission.user_id == student.id, Submission.problem_id.in_(ids), Submission.attempt_id.is_(None)
        )
    ).all():
        subs[s.problem_id].append(s)
    states = {}
    for pid in ids:
        mine = subs.get(pid, [])
        scored = [s for s in mine if s.status == "done" and s.max_score]
        best = max(scored, key=lambda s: (s.score / s.max_score, -s.created_at.timestamp()), default=None)
        states[pid] = MyProblemState(
            submission_count=len(mine),
            best_score=best.score if best else None,
            best_max_score=best.max_score if best else None,
            solved=any(s.verdict == "accepted" for s in mine),
            active_submission_id=next((s.id for s in mine if s.status != "done"), None),
        )
    return states


def _names(session: Session, problems: list[Problem]) -> tuple[dict, dict]:
    owners = dict(session.exec(select(User.id, User.full_name).where(User.id.in_({p.owner_id for p in problems}))).all())
    group_ids = {p.group_id for p in problems if p.group_id}
    groups = dict(session.exec(select(Group.id, Group.name).where(Group.id.in_(group_ids))).all()) if group_ids else {}
    return owners, groups


def to_brief(session: Session, problems: list[Problem], viewer: User) -> list[ProblemBrief]:
    if not problems:
        return []
    ids = [p.id for p in problems]
    stats = _stats(session, ids)
    owners, groups = _names(session, problems)
    my = _my_states(session, viewer, ids) if viewer.role == UserRole.student else {}
    return [
        ProblemBrief(
            id=p.id,
            title=p.title,
            difficulty=p.difficulty,
            topic=p.topic,
            visibility=p.visibility,
            group_name=groups.get(p.group_id),
            owner_name=owners.get(p.owner_id, ""),
            is_mine=p.owner_id == viewer.id,
            is_published=p.is_published,
            test_count=stats.get(p.id, (0, 0))[0],
            total_points=stats.get(p.id, (0, 0))[1],
            created_at=p.created_at,
            my=my.get(p.id),
        )
        for p in problems
    ]


def samples(cases: list[TestCase]) -> list[SampleTest]:
    return [
        SampleTest(position=c.position, input=c.input, expected_output=c.expected_output) for c in cases if c.is_sample
    ]


def to_read(session: Session, problem: Problem, viewer: User) -> ProblemRead:
    """Student-safe: sample tests only."""
    cases = test_cases(session, problem.id)
    owners, groups = _names(session, [problem])
    my = _my_states(session, viewer, [problem.id]).get(problem.id) if viewer.role == UserRole.student else None
    return ProblemRead(
        id=problem.id,
        title=problem.title,
        statement=problem.statement,
        difficulty=problem.difficulty,
        topic=problem.topic,
        time_limit_ms=problem.time_limit_ms,
        memory_limit_mb=problem.memory_limit_mb,
        starter_code=problem.starter_code,
        visibility=problem.visibility,
        group_id=problem.group_id,
        group_name=groups.get(problem.group_id),
        owner_name=owners.get(problem.owner_id, ""),
        is_mine=problem.owner_id == viewer.id,
        is_published=problem.is_published,
        test_count=len(cases),
        total_points=sum(c.points for c in cases),
        samples=samples(cases),
        created_at=problem.created_at,
        my=my,
    )


def _detail(session: Session, problem: Problem, teacher: User) -> ProblemDetail:
    cases = test_cases(session, problem.id)
    return ProblemDetail(
        **to_read(session, problem, teacher).model_dump(),
        has_submissions=has_submissions(session, problem.id),
        test_cases=[
            TestCaseRead(
                position=c.position,
                input=c.input,
                expected_output=c.expected_output,
                is_sample=c.is_sample,
                points=c.points,
            )
            for c in cases
        ],
    )


# --- use cases ----------------------------------------------------------------


def _check_settings(session: Session, teacher: User, data: ProblemIn, test_count: int) -> None:
    if data.visibility == "group":
        group = session.get(Group, data.group_id) if data.group_id else None
        if group is None or group.owner_id != teacher.id:
            raise AppError("INVALID_GROUP", status=400, detail="Choose one of your groups")
    if data.is_published and test_count == 0:
        raise AppError("PROBLEM_EMPTY", status=409, detail="Add tests before publishing")


def _apply(problem: Problem, data: ProblemIn) -> None:
    problem.title = data.title
    problem.statement = data.statement
    problem.difficulty = data.difficulty
    problem.topic = (data.topic or "").strip() or None
    problem.time_limit_ms = data.time_limit_ms
    problem.memory_limit_mb = data.memory_limit_mb
    problem.starter_code = data.starter_code or None
    problem.visibility = data.visibility
    problem.group_id = data.group_id
    problem.is_published = data.is_published


def create_problem(session: Session, teacher: User, data: ProblemIn) -> ProblemDetail:
    _check_settings(session, teacher, data, test_count=0)
    problem = Problem(owner_id=teacher.id, title=data.title, statement=data.statement)
    _apply(problem, data)
    session.add(problem)
    session.commit()
    session.refresh(problem)
    return _detail(session, problem, teacher)


def list_problems(
    session: Session,
    user: User,
    scope: ProblemScope,
    limit: int,
    offset: int,
    *,
    search: str | None = None,
    difficulty: str | None = None,
) -> Page[ProblemBrief]:
    """Teacher: own problems (drafts too) or the public bank. Student: published ones open to them.
    search: part of the title or topic (case-insensitive); difficulty: easy | medium | hard."""
    if user.role == UserRole.teacher:
        if scope == "mine":
            condition = Problem.owner_id == user.id
        else:
            condition = (Problem.visibility == "public") & Problem.is_published.is_(True)
    else:
        condition = student_visible_condition(user)
    if difficulty:
        condition = condition & (Problem.difficulty == difficulty)
    if search and search.strip():
        pattern = f"%{questions_service.escape_like(search.strip())}%"
        condition = condition & or_(
            Problem.title.ilike(pattern, escape="\\"), Problem.topic.ilike(pattern, escape="\\")
        )
    total = session.exec(select(func.count()).select_from(Problem).where(condition)).one()
    rows = session.exec(
        select(Problem).where(condition).order_by(Problem.created_at.desc(), Problem.id).limit(limit).offset(offset)
    ).all()
    return Page[ProblemBrief](items=to_brief(session, list(rows), user), total=total)


def get_problem(session: Session, user: User, problem_id: uuid.UUID) -> ProblemDetail | ProblemRead:
    if user.role == UserRole.teacher:
        problem = _get_visible_for_teacher(session, user, problem_id)
        if problem.owner_id == user.id:
            return _detail(session, problem, user)
        return to_read(session, problem, user)
    return to_read(session, get_for_student(session, user, problem_id), user)


def update_problem(session: Session, teacher: User, problem_id: uuid.UUID, data: ProblemIn) -> ProblemDetail:
    problem = get_owned(session, teacher, problem_id)
    _check_settings(session, teacher, data, test_count=len(test_cases(session, problem.id)))
    if _in_open_exam(session, problem.id) and (
        data.time_limit_ms != problem.time_limit_ms or data.memory_limit_mb != problem.memory_limit_mb
    ):
        raise AppError("EXAM_LOCKED", status=409, detail="A running exam uses this problem; limits cannot change")
    _apply(problem, data)
    session.add(problem)
    session.commit()
    session.refresh(problem)
    return _detail(session, problem, teacher)


def set_test_cases(session: Session, teacher: User, problem_id: uuid.UUID, data: TestCasesIn) -> ProblemDetail:
    """Replaces every test. Old submissions keep their verdicts (results are stored
    by test number)."""
    problem = get_owned(session, teacher, problem_id)
    if _in_open_exam(session, problem.id):
        raise AppError("EXAM_LOCKED", status=409, detail="A running exam uses this problem; tests cannot change")
    if problem.is_published and not data.test_cases:
        raise AppError("PROBLEM_EMPTY", status=409, detail="A published problem needs at least one test")
    session.exec(delete(TestCase).where(TestCase.problem_id == problem.id))
    for position, case in enumerate(data.test_cases, start=1):
        session.add(
            TestCase(
                problem_id=problem.id,
                position=position,
                input=case.input,
                expected_output=case.expected_output,
                is_sample=case.is_sample,
                points=case.points,
            )
        )
    session.commit()
    session.refresh(problem)
    return _detail(session, problem, teacher)


def delete_problem(session: Session, teacher: User, problem_id: uuid.UUID) -> None:
    problem = get_owned(session, teacher, problem_id)
    in_exam = session.exec(select(ExamItem.id).where(ExamItem.problem_id == problem.id).limit(1)).first()
    if in_exam is not None or has_submissions(session, problem.id):
        raise AppError("PROBLEM_IN_USE", status=409, detail="The problem has submissions or is used in an exam")
    session.delete(problem)
    session.commit()


def copy_problem(session: Session, teacher: User, problem_id: uuid.UUID) -> ProblemDetail:
    """Private draft copy owned by the teacher, tests included."""
    source = _get_visible_for_teacher(session, teacher, problem_id)
    copy = Problem(
        owner_id=teacher.id,
        title=source.title,
        statement=source.statement,
        difficulty=source.difficulty,
        topic=source.topic,
        time_limit_ms=source.time_limit_ms,
        memory_limit_mb=source.memory_limit_mb,
        starter_code=source.starter_code,
        visibility="private",
        is_published=False,
    )
    session.add(copy)
    session.flush()
    for c in test_cases(session, source.id):
        session.add(
            TestCase(
                problem_id=copy.id,
                position=c.position,
                input=c.input,
                expected_output=c.expected_output,
                is_sample=c.is_sample,
                points=c.points,
            )
        )
    session.commit()
    session.refresh(copy)
    return _detail(session, copy, teacher)
