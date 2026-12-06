"""C++ submissions: create (enqueue), read, list, cancel.

Rules: .claude/skills/code-judge-sandbox and docs/architecture.md decisions 6-8.
The API never runs user code: it only stores a queued row; the judge worker
(judge/worker.py, through services/judging.py) does the rest.
"""

import uuid

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.errors import AppError
from app.db.models import Attempt, ExamItem, Problem, Submission, SubmissionResult, TestCase, User, UserRole
from app.schemas.common import Page
from app.schemas.problem import SOURCE_MAX_BYTES
from app.schemas.submission import SubmissionIn, SubmissionRead, SubmissionSummary, SubmissionTestRead
from app.services import attempts as attempts_service
from app.services import problems as problems_service
from app.services.attempts import now

ACTIVE = ("queued", "running")


def _summary_fields(sub: Submission, problem_title: str, student_name: str) -> dict:
    return {
        "id": sub.id,
        "problem_id": sub.problem_id,
        "problem_title": problem_title,
        "attempt_id": sub.attempt_id,
        "user_id": sub.user_id,
        "student_name": student_name,
        "status": sub.status,
        "verdict": sub.verdict,
        "passed_count": sub.passed_count,
        "total_count": sub.total_count,
        "score": sub.score,
        "max_score": sub.max_score,
        "time_ms": sub.time_ms,
        "memory_kb": sub.memory_kb,
        "created_at": sub.created_at,
        "finished_at": sub.finished_at,
    }


def _read(session: Session, sub: Submission) -> SubmissionRead:
    problem = session.get(Problem, sub.problem_id)
    student_name = session.exec(select(User.full_name).where(User.id == sub.user_id)).one()
    results = session.exec(
        select(SubmissionResult)
        .where(SubmissionResult.submission_id == sub.id)
        .order_by(SubmissionResult.position)
    ).all()
    return SubmissionRead(
        **_summary_fields(sub, problem.title, student_name),
        source_code=sub.source_code,
        compile_output=sub.compile_output,
        # Number and verdict only: no input, expected or actual output (hidden tests).
        results=[
            SubmissionTestRead(
                position=r.position, is_sample=r.is_sample, verdict=r.verdict, time_ms=r.time_ms, memory_kb=r.memory_kb
            )
            for r in results
        ],
    )


def _get_readable(session: Session, user: User, submission_id: uuid.UUID, *, lock: bool = False) -> Submission:
    """The author, or the teacher who owns the problem."""
    stmt = select(Submission).where(Submission.id == submission_id)
    if lock:
        stmt = stmt.with_for_update()
    sub = session.exec(stmt).first()
    if sub is None:
        raise AppError("NOT_FOUND", status=404, detail="Submission not found")
    if sub.user_id != user.id:
        owner_id = session.exec(select(Problem.owner_id).where(Problem.id == sub.problem_id)).one()
        if owner_id != user.id:
            raise AppError("FORBIDDEN", status=403, detail="Not your submission")
    return sub


def _exam_problem(session: Session, student: User, attempt_id: uuid.UUID, problem_id: uuid.UUID) -> Attempt:
    """The student's running exam attempt that contains the problem (locked)."""
    attempt = session.exec(select(Attempt).where(Attempt.id == attempt_id).with_for_update()).first()
    if attempt is None:
        raise AppError("NOT_FOUND", status=404, detail="Attempt not found")
    if attempt.user_id != student.id:
        raise AppError("FORBIDDEN", status=403, detail="Not your attempt")
    if attempt.exam_id is None:
        raise AppError("NOT_FOUND", status=404, detail="Problem not found in this attempt")
    in_exam = session.exec(
        select(ExamItem.id).where(ExamItem.exam_id == attempt.exam_id, ExamItem.problem_id == problem_id)
    ).first()
    if in_exam is None:
        raise AppError("NOT_FOUND", status=404, detail="Problem not found in this attempt")
    if attempt.status != "in_progress":
        raise AppError("ATTEMPT_FINISHED", status=409, detail="The attempt is already finished")
    if attempt.deadline_at is not None and now() >= attempt.deadline_at:
        # Decision 6: nothing is accepted after the deadline.
        attempts_service.expire_overdue(session, Attempt.id == attempt.id)
        raise AppError("ATTEMPT_EXPIRED", status=409, detail="Time is up")
    return attempt


def create_submission(session: Session, student: User, problem_id: uuid.UUID, data: SubmissionIn) -> SubmissionRead:
    if len(data.source_code.encode("utf-8")) > SOURCE_MAX_BYTES:
        raise AppError("SOURCE_TOO_LARGE", status=400, detail="The source code is larger than 64 KB")
    if data.attempt_id is not None:
        _exam_problem(session, student, data.attempt_id, problem_id)
    else:
        problems_service.get_for_student(session, student, problem_id)
    has_tests = session.exec(select(TestCase.id).where(TestCase.problem_id == problem_id).limit(1)).first()
    if has_tests is None:
        raise AppError("PROBLEM_EMPTY", status=409, detail="The problem has no tests")

    sub = Submission(
        user_id=student.id, problem_id=problem_id, attempt_id=data.attempt_id, source_code=data.source_code
    )
    session.add(sub)
    try:
        session.commit()
    except IntegrityError:
        # uq_submissions_one_active: one queued/running submission per student (decision 8).
        session.rollback()
        raise AppError(
            "SUBMISSION_IN_PROGRESS", status=409, detail="Wait for the previous submission or cancel it"
        ) from None
    session.refresh(sub)
    return _read(session, sub)


def get_submission(session: Session, user: User, submission_id: uuid.UUID) -> SubmissionRead:
    return _read(session, _get_readable(session, user, submission_id))


def cancel_submission(session: Session, student: User, submission_id: uuid.UUID) -> SubmissionRead:
    """The author stops a queued or running submission. Idempotent. The worker sees
    the new status before the next test and kills the sandbox; the row is free at
    once, so the student can send a fixed version right away."""
    sub = _get_readable(session, student, submission_id, lock=True)
    if sub.user_id != student.id:
        raise AppError("FORBIDDEN", status=403, detail="Not your submission")
    if sub.status in ACTIVE:
        sub.status = "done"
        sub.verdict = "cancelled"
        sub.finished_at = now()
        session.add(sub)
        session.commit()
        session.refresh(sub)
    return _read(session, sub)


def list_submissions(
    session: Session,
    user: User,
    problem_id: uuid.UUID,
    attempt_id: uuid.UUID | None,
    limit: int,
    offset: int,
) -> Page[SubmissionSummary]:
    """Student: own submissions. Owner teacher: everyone's."""
    problem = session.get(Problem, problem_id)
    if problem is None:
        raise AppError("NOT_FOUND", status=404, detail="Problem not found")
    conditions = [Submission.problem_id == problem.id]
    if user.role == UserRole.teacher:
        if problem.owner_id != user.id:
            raise AppError("FORBIDDEN", status=403, detail="Not your problem")
    else:
        conditions.append(Submission.user_id == user.id)
    if attempt_id is not None:
        conditions.append(Submission.attempt_id == attempt_id)
    total = session.exec(select(func.count()).select_from(Submission).where(*conditions)).one()
    rows = session.exec(
        select(Submission, User.full_name)
        .join(User, User.id == Submission.user_id)
        .where(*conditions)
        .order_by(Submission.created_at.desc(), Submission.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return Page[SubmissionSummary](
        items=[SubmissionSummary(**_summary_fields(s, problem.title, name)) for s, name in rows],
        total=total,
    )
