"""Exams: teacher CRUD, student start, results and extra attempts.

Rules: .claude/skills/exam-session-rules. Status (scheduled/open/closed) is always
computed on the server from starts_at/ends_at. The attempt lifecycle itself
(autosave, submit, grading) is shared with practice tests in services/attempts.py.
"""

import random
import secrets
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from sqlalchemy import delete, func, or_
from sqlmodel import Session, select

from app.core.errors import AppError
from app.db.models import (
    Attempt,
    Exam,
    ExamExtraAttempt,
    ExamItem,
    Group,
    GroupMember,
    Problem,
    ProctorEvent,
    Question,
    TestCase,
    User,
    UserRole,
)
from app.schemas.attempt import AttemptView
from app.schemas.common import Page
from app.schemas.exam import (
    ExamDetail,
    ExamIn,
    ExamItemRead,
    ExamItemsIn,
    ExamRead,
    ExamResultRow,
    ExamStudentResult,
    ExtraAttemptsIn,
    MyExamState,
    ProctorEventRead,
    StudentAttemptRow,
)
from app.services import attempts as attempts_service
from app.services import problems as problems_service
from app.services import questions as questions_service
from app.services.attempts import now, percent


def status_of(exam: Exam, at: datetime) -> str:
    if at < exam.starts_at:
        return "scheduled"
    if at < exam.ends_at:
        return "open"
    return "closed"


def is_locked(exam: Exam, at: datetime) -> bool:
    """Published and started: students may have seen it, so no more changes."""
    return exam.is_published and at >= exam.starts_at


def final_attempt(attempts: list[Attempt]) -> Attempt | None:
    """The exam result: the best finished attempt (highest percent, earliest on a tie).
    The one place this rule lives (docs/architecture.md, decision 2)."""
    finished = [a for a in attempts if a.status != "in_progress" and a.score is not None]
    if not finished:
        return None
    return max(finished, key=lambda a: (percent(a.score, a.max_score) or 0, -a.started_at.timestamp()))


# --- access -------------------------------------------------------------------


def _get(session: Session, exam_id: uuid.UUID) -> Exam:
    exam = session.get(Exam, exam_id)
    if exam is None:
        raise AppError("NOT_FOUND", status=404, detail="Exam not found")
    return exam


def get_owned(session: Session, teacher: User, exam_id: uuid.UUID) -> Exam:
    exam = _get(session, exam_id)
    if exam.owner_id != teacher.id:
        raise AppError("FORBIDDEN", status=403, detail="Not your exam")
    return exam


def _is_member(session: Session, user: User, group_id: uuid.UUID) -> bool:
    return session.get(GroupMember, (group_id, user.id)) is not None


def get_for_student(session: Session, student: User, exam_id: uuid.UUID) -> Exam:
    """Drafts are hidden (404); a published exam of another group is 403."""
    exam = session.get(Exam, exam_id)
    if exam is None or not exam.is_published:
        raise AppError("NOT_FOUND", status=404, detail="Exam not found")
    if not _is_member(session, student, exam.group_id):
        raise AppError("FORBIDDEN", status=403, detail="Not a member of the exam group")
    return exam


def _allowed_attempts(session: Session, exam_id: uuid.UUID, user_id: uuid.UUID) -> tuple[int, int]:
    """-> (allowed, extra_count)"""
    extra = session.get(ExamExtraAttempt, (exam_id, user_id))
    count = extra.extra_count if extra else 0
    return 1 + count, count


def _has_attempts(session: Session, exam_id: uuid.UUID) -> bool:
    return session.exec(select(Attempt.id).where(Attempt.exam_id == exam_id).limit(1)).first() is not None


# --- views --------------------------------------------------------------------


def _items(session: Session, exam_id: uuid.UUID) -> list[ExamItem]:
    return list(session.exec(select(ExamItem).where(ExamItem.exam_id == exam_id).order_by(ExamItem.position)).all())


def _my_states(session: Session, student: User, exams: list[Exam]) -> dict[uuid.UUID, MyExamState]:
    ids = [e.id for e in exams]
    attempts: dict[uuid.UUID, list[Attempt]] = defaultdict(list)
    for a in session.exec(select(Attempt).where(Attempt.user_id == student.id, Attempt.exam_id.in_(ids))).all():
        attempts[a.exam_id].append(a)
    extras = dict(
        session.exec(
            select(ExamExtraAttempt.exam_id, ExamExtraAttempt.extra_count).where(
                ExamExtraAttempt.user_id == student.id, ExamExtraAttempt.exam_id.in_(ids)
            )
        ).all()
    )
    states = {}
    for exam in exams:
        mine = attempts.get(exam.id, [])
        best = final_attempt(mine)
        best_percent = percent(best.score, best.max_score) if best else None
        states[exam.id] = MyExamState(
            attempts_used=len(mine),
            attempts_allowed=1 + extras.get(exam.id, 0),
            open_attempt_id=next((a.id for a in mine if a.status == "in_progress"), None),
            best_attempt_id=best.id if best else None,
            best_percent=best_percent,
            passed=None if best_percent is None else best_percent >= exam.pass_percent,
        )
    return states


def _to_read(session: Session, exams: list[Exam], viewer: User) -> list[ExamRead]:
    if not exams:
        return []
    ids = [e.id for e in exams]
    stats = {
        exam_id: (count, points or 0)
        for exam_id, count, points in session.exec(
            select(ExamItem.exam_id, func.count(), func.sum(ExamItem.points))
            .where(ExamItem.exam_id.in_(ids))
            .group_by(ExamItem.exam_id)
        ).all()
    }
    owners = dict(session.exec(select(User.id, User.full_name).where(User.id.in_({e.owner_id for e in exams}))).all())
    groups = dict(session.exec(select(Group.id, Group.name).where(Group.id.in_({e.group_id for e in exams}))).all())
    my = _my_states(session, viewer, exams) if viewer.role == UserRole.student else {}
    at = now()
    return [
        ExamRead(
            id=e.id,
            title=e.title,
            description=e.description,
            group_id=e.group_id,
            group_name=groups.get(e.group_id, ""),
            owner_name=owners.get(e.owner_id, ""),
            is_mine=e.owner_id == viewer.id,
            starts_at=e.starts_at,
            ends_at=e.ends_at,
            duration_minutes=e.duration_minutes,
            pass_percent=e.pass_percent,
            shuffle=e.shuffle,
            is_published=e.is_published,
            status=status_of(e, at),
            server_now=at,
            question_count=stats.get(e.id, (0, 0))[0],
            total_points=stats.get(e.id, (0, 0))[1],
            created_at=e.created_at,
            my=my.get(e.id),
        )
        for e in exams
    ]


def _detail(session: Session, exam: Exam, teacher: User) -> ExamDetail:
    items = _items(session, exam.id)
    ids = [i.question_id for i in items if i.question_id]
    by_id = {q.id: q for q in session.exec(select(Question).where(Question.id.in_(ids))).all()} if ids else {}
    reads = {q.id: q for q in questions_service.to_read(session, [by_id[i] for i in ids], teacher)}
    pids = [i.problem_id for i in items if i.problem_id]
    problems = list(session.exec(select(Problem).where(Problem.id.in_(pids))).all()) if pids else []
    briefs = {p.id: p for p in problems_service.to_brief(session, problems, teacher)}
    return ExamDetail(
        **_to_read(session, [exam], teacher)[0].model_dump(),
        is_locked=is_locked(exam, now()),
        has_attempts=_has_attempts(session, exam.id),
        items=[
            ExamItemRead(
                position=i.position,
                points=i.points,
                question=reads.get(i.question_id) if i.question_id else None,
                problem=briefs.get(i.problem_id) if i.problem_id else None,
            )
            for i in items
        ],
    )


# --- teacher use cases ----------------------------------------------------------


def _check_group(session: Session, teacher: User, group_id: uuid.UUID) -> None:
    group = session.get(Group, group_id)
    if group is None or group.owner_id != teacher.id:
        raise AppError("INVALID_GROUP", status=400, detail="Choose one of your groups")


def _apply(exam: Exam, data: ExamIn) -> None:
    exam.title = data.title
    exam.description = data.description or None
    exam.group_id = data.group_id
    exam.starts_at = data.starts_at
    exam.ends_at = data.ends_at
    exam.duration_minutes = data.duration_minutes
    exam.pass_percent = data.pass_percent
    exam.shuffle = data.shuffle
    exam.is_published = data.is_published


def create_exam(session: Session, teacher: User, data: ExamIn) -> ExamDetail:
    _check_group(session, teacher, data.group_id)
    if data.is_published:
        raise AppError("EXAM_EMPTY", status=409, detail="Add questions before publishing")
    exam = Exam(owner_id=teacher.id, **data.model_dump(exclude={"description"}), description=data.description or None)
    session.add(exam)
    session.commit()
    session.refresh(exam)
    return _detail(session, exam, teacher)


def list_exams(session: Session, user: User, limit: int, offset: int) -> Page[ExamRead]:
    """Teacher: own exams (drafts too). Student: published exams of their groups."""
    if user.role == UserRole.teacher:
        condition = Exam.owner_id == user.id
        order = (Exam.starts_at.desc(), Exam.id)
    else:
        my_groups = select(GroupMember.group_id).where(GroupMember.user_id == user.id)
        condition = Exam.is_published.is_(True) & Exam.group_id.in_(my_groups)
        order = (Exam.starts_at.desc(), Exam.id)
        attempts_service.expire_overdue(session, Attempt.user_id == user.id, Attempt.exam_id.is_not(None))
    total = session.exec(select(func.count()).select_from(Exam).where(condition)).one()
    rows = session.exec(select(Exam).where(condition).order_by(*order).limit(limit).offset(offset)).all()
    return Page[ExamRead](items=_to_read(session, list(rows), user), total=total)


def get_exam(session: Session, user: User, exam_id: uuid.UUID) -> ExamDetail | ExamRead:
    if user.role == UserRole.teacher:
        return _detail(session, get_owned(session, user, exam_id), user)
    exam = get_for_student(session, user, exam_id)
    attempts_service.expire_overdue(session, Attempt.user_id == user.id, Attempt.exam_id == exam.id)
    return _to_read(session, [exam], user)[0]


def update_exam(session: Session, teacher: User, exam_id: uuid.UUID, data: ExamIn) -> ExamDetail:
    exam = get_owned(session, teacher, exam_id)
    _check_group(session, teacher, data.group_id)
    if is_locked(exam, now()):
        # Only wording and the pass mark may change once students could start.
        changed = (
            data.group_id != exam.group_id
            or data.starts_at != exam.starts_at
            or data.ends_at != exam.ends_at
            or data.duration_minutes != exam.duration_minutes
            or data.shuffle != exam.shuffle
            or not data.is_published
        )
        if changed:
            raise AppError("EXAM_LOCKED", status=409, detail="The exam has started; only title, description and pass mark can change")
    if data.is_published and not _items(session, exam.id):
        raise AppError("EXAM_EMPTY", status=409, detail="Add questions before publishing")
    _apply(exam, data)
    session.add(exam)
    session.commit()
    session.refresh(exam)
    return _detail(session, exam, teacher)


def set_items(session: Session, teacher: User, exam_id: uuid.UUID, data: ExamItemsIn) -> ExamDetail:
    exam = get_owned(session, teacher, exam_id)
    if is_locked(exam, now()) or _has_attempts(session, exam.id):
        raise AppError("EXAM_LOCKED", status=409, detail="The exam has started; questions cannot change")
    ids = [i.question_id for i in data.items if i.question_id]
    pids = [i.problem_id for i in data.items if i.problem_id]
    if len(set(ids)) != len(ids) or len(set(pids)) != len(pids):
        raise AppError("INVALID_QUESTIONS", status=400, detail="Duplicate question or problem ids")
    own_points = {}
    if ids:
        own_points = dict(
            session.exec(
                select(Question.id, Question.points).where(Question.id.in_(ids), Question.owner_id == teacher.id)
            ).all()
        )
        if len(own_points) != len(ids):
            raise AppError("INVALID_QUESTIONS", status=400, detail="Unknown question or not yours (copy it first)")
    if pids:
        # Own problems with at least one test; default points = the problem's test points.
        problem_points = dict(
            session.exec(
                select(Problem.id, func.coalesce(func.sum(TestCase.points), 0))
                .outerjoin(TestCase, TestCase.problem_id == Problem.id)
                .where(Problem.id.in_(pids), Problem.owner_id == teacher.id)
                .group_by(Problem.id)
            ).all()
        )
        if len(problem_points) != len(pids):
            raise AppError("INVALID_QUESTIONS", status=400, detail="Unknown problem or not yours (copy it first)")
        if not all(problem_points.values()):
            raise AppError("PROBLEM_EMPTY", status=409, detail="Every problem needs at least one test")
        own_points.update({pid: min(points, 100) for pid, points in problem_points.items()})
    if exam.is_published and not data.items:
        raise AppError("EXAM_EMPTY", status=409, detail="A published exam needs at least one question")

    session.exec(delete(ExamItem).where(ExamItem.exam_id == exam.id))
    for position, item in enumerate(data.items):
        session.add(
            ExamItem(
                exam_id=exam.id,
                question_id=item.question_id,
                problem_id=item.problem_id,
                position=position,
                points=item.points or own_points[item.question_id or item.problem_id],
            )
        )
    session.commit()
    session.refresh(exam)
    return _detail(session, exam, teacher)


def delete_exam(session: Session, teacher: User, exam_id: uuid.UUID) -> None:
    exam = get_owned(session, teacher, exam_id)
    if _has_attempts(session, exam.id):
        raise AppError("EXAM_HAS_ATTEMPTS", status=409, detail="Students already wrote this exam")
    session.delete(exam)
    session.commit()


def grant_extra_attempts(session: Session, teacher: User, exam_id: uuid.UUID, data: ExtraAttemptsIn) -> ExamResultRow:
    exam = get_owned(session, teacher, exam_id)
    student = session.get(User, data.user_id)
    if student is None or student.role != UserRole.student or not _is_member(session, student, exam.group_id):
        raise AppError("INVALID_STUDENT", status=400, detail="The student is not in the exam group")
    extra = session.get(ExamExtraAttempt, (exam.id, student.id))
    if extra is None:
        extra = ExamExtraAttempt(exam_id=exam.id, user_id=student.id, granted_by=teacher.id)
    extra.extra_count = data.extra_count
    extra.granted_by = teacher.id
    extra.granted_at = now()
    session.add(extra)
    session.commit()
    return next(r for r in _result_rows(session, exam, [student.id]) if r.student_id == student.id)


# --- student use case -----------------------------------------------------------


def start_exam_attempt(session: Session, student: User, exam_id: uuid.UUID) -> AttemptView:
    """Resume the unfinished attempt, or start a new one if the window is open
    and attempts are left. deadline_at = min(start + duration, ends_at)."""
    exam = get_for_student(session, student, exam_id)
    attempts_service.expire_overdue(session, Attempt.user_id == student.id, Attempt.exam_id == exam.id)

    open_attempt = select(Attempt).where(
        Attempt.user_id == student.id, Attempt.exam_id == exam.id, Attempt.status == "in_progress"
    )
    existing = session.exec(open_attempt).first()
    if existing:
        return attempts_service.view(session, existing)

    started = now()
    if status_of(exam, started) != "open":
        raise AppError("EXAM_NOT_OPEN", status=409, detail="The exam is not open now")
    used = session.exec(
        select(func.count()).select_from(Attempt).where(Attempt.user_id == student.id, Attempt.exam_id == exam.id)
    ).one()
    allowed, _ = _allowed_attempts(session, exam.id, student.id)
    if used >= allowed:
        raise AppError("NO_ATTEMPTS_LEFT", status=409, detail="No attempts left for this exam")

    items = _items(session, exam.id)
    if not items:
        raise AppError("EXAM_EMPTY", status=409, detail="The exam has no questions")
    # Problems are not shuffled; they follow the questions in item order.
    ids = [i.question_id for i in items if i.question_id]
    seed = secrets.randbelow(2**31)
    if exam.shuffle:
        random.Random(seed).shuffle(ids)
    attempt = Attempt(
        user_id=student.id,
        exam_id=exam.id,
        attempt_no=used + 1,
        question_ids=ids,
        seed=seed,
        started_at=started,
        deadline_at=min(started + timedelta(minutes=exam.duration_minutes), exam.ends_at),
    )
    return attempts_service.create_attempt(session, attempt, open_attempt)


# --- teacher results ------------------------------------------------------------


def _result_rows(session: Session, exam: Exam, only: list[uuid.UUID] | None = None) -> list[ExamResultRow]:
    members = select(GroupMember.user_id).where(GroupMember.group_id == exam.group_id)
    writers = select(Attempt.user_id).where(Attempt.exam_id == exam.id)
    user_cond = or_(User.id.in_(members), User.id.in_(writers))
    if only is not None:
        user_cond = user_cond & User.id.in_(only)
    users = session.exec(select(User).where(user_cond).order_by(User.full_name, User.id)).all()

    attempts: dict[uuid.UUID, list[Attempt]] = defaultdict(list)
    for a in session.exec(select(Attempt).where(Attempt.exam_id == exam.id)).all():
        attempts[a.user_id].append(a)
    extras = dict(
        session.exec(
            select(ExamExtraAttempt.user_id, ExamExtraAttempt.extra_count).where(ExamExtraAttempt.exam_id == exam.id)
        ).all()
    )
    events = dict(
        session.exec(
            select(Attempt.user_id, func.count())
            .join(ProctorEvent, ProctorEvent.attempt_id == Attempt.id)
            .where(Attempt.exam_id == exam.id)
            .group_by(Attempt.user_id)
        ).all()
    )
    rows = []
    for u in users:
        mine = attempts.get(u.id, [])
        best = final_attempt(mine)
        best_percent = percent(best.score, best.max_score) if best else None
        rows.append(
            ExamResultRow(
                student_id=u.id,
                student_name=u.full_name,
                student_email=u.email,
                attempts_used=len(mine),
                attempts_allowed=1 + extras.get(u.id, 0),
                extra_count=extras.get(u.id, 0),
                in_progress=any(a.status == "in_progress" for a in mine),
                best_attempt_id=best.id if best else None,
                score=best.score if best else None,
                max_score=best.max_score if best else None,
                percent=best_percent,
                passed=None if best_percent is None else best_percent >= exam.pass_percent,
                event_count=events.get(u.id, 0),
            )
        )
    return rows


def exam_results(session: Session, teacher: User, exam_id: uuid.UUID) -> Page[ExamResultRow]:
    """Every member of the exam group (also those who did not write) plus anyone
    with an attempt. Not paginated: a group is small."""
    exam = get_owned(session, teacher, exam_id)
    attempts_service.expire_overdue(session, Attempt.exam_id == exam.id)
    rows = _result_rows(session, exam)
    return Page[ExamResultRow](items=rows, total=len(rows))


def student_result(session: Session, teacher: User, exam_id: uuid.UUID, user_id: uuid.UUID) -> ExamStudentResult:
    exam = get_owned(session, teacher, exam_id)
    attempts_service.expire_overdue(session, Attempt.exam_id == exam.id, Attempt.user_id == user_id)
    student = session.get(User, user_id)
    if student is None or student.role != UserRole.student:
        raise AppError("NOT_FOUND", status=404, detail="Student not found")
    attempts = list(
        session.exec(
            select(Attempt).where(Attempt.exam_id == exam.id, Attempt.user_id == student.id).order_by(Attempt.attempt_no)
        ).all()
    )
    if not attempts and not _is_member(session, student, exam.group_id):
        raise AppError("NOT_FOUND", status=404, detail="Student not found")
    events = (
        session.exec(
            select(ProctorEvent)
            .where(ProctorEvent.attempt_id.in_([a.id for a in attempts]))
            .order_by(ProctorEvent.at, ProctorEvent.id)
        ).all()
        if attempts
        else []
    )
    counts: dict[uuid.UUID, Counter] = defaultdict(Counter)
    for e in events:
        counts[e.attempt_id][e.kind] += 1
    allowed, extra = _allowed_attempts(session, exam.id, student.id)
    best = final_attempt(attempts)
    return ExamStudentResult(
        exam_id=exam.id,
        exam_title=exam.title,
        student_id=student.id,
        student_name=student.full_name,
        student_email=student.email,
        attempts_allowed=allowed,
        extra_count=extra,
        best_attempt_id=best.id if best else None,
        attempts=[
            StudentAttemptRow(
                **attempts_service.summary_fields(a, exam.title, exam.pass_percent),
                events_by_kind=dict(counts.get(a.id, {})),
            )
            for a in attempts
        ],
        events=[ProctorEventRead(attempt_id=e.attempt_id, kind=e.kind, at=e.at, client_at=e.client_at) for e in events],
    )
