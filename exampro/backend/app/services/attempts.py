"""Attempt lifecycle, shared by practice tests and exams.

Rules (.claude/skills/exam-session-rules):
- the server owns time: deadline_at is set at start, late writes are rejected;
- an overdue attempt is closed lazily (on the next read/write) as "expired",
  plus a periodic sweep (expire_all_overdue);
- question order and option order are fixed per attempt (stored order + seed);
- grading happens on the server; is_correct is never sent before the attempt ends,
  and for exams not before exam.ends_at.
Exam start and exam results live in services/exams.py.
"""

import random
import secrets
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.errors import AppError
from app.db.models import (
    Attempt,
    AttemptAnswer,
    Exam,
    ExamItem,
    Problem,
    ProctorEvent,
    Question,
    QuestionOption,
    Submission,
    Test,
    TestCase,
    User,
)
from app.schemas.attempt import (
    AnswerSaved,
    AttemptResult,
    AttemptSummary,
    AttemptView,
    LiveOption,
    LiveProblem,
    LiveQuestion,
    ProctorEventIn,
    ResultOption,
    ResultProblem,
    ResultQuestion,
    SubmissionState,
    TestAttemptRow,
)
from app.schemas.problem import SampleTest
from app.schemas.common import Page
from app.services import tests as tests_service

# Anti-cheat event limits per attempt.
EVENTS_PER_MINUTE = 30
EVENTS_MAX = 500


def now() -> datetime:
    return datetime.now(UTC)


def percent(score: int | None, max_score: int | None) -> int | None:
    if score is None or not max_score:
        return None
    return round(score * 100 / max_score)


def passed(score: int | None, max_score: int | None, pass_percent: int | None) -> bool | None:
    value = percent(score, max_score)
    if pass_percent is None or value is None:
        return None
    return value >= pass_percent


# --- loading helpers ------------------------------------------------------------


@dataclass
class Target:
    """What the attempt belongs to: a practice test or an exam."""

    title: str
    owner_id: uuid.UUID
    pass_percent: int | None = None  # exams only
    reveal_at: datetime | None = None  # exams: correct answers visible from ends_at


def target(session: Session, attempt: Attempt) -> Target:
    if attempt.exam_id is not None:
        exam = session.get(Exam, attempt.exam_id)
        return Target(exam.title, exam.owner_id, exam.pass_percent, exam.ends_at)
    test = session.get(Test, attempt.test_id)
    return Target(test.title, test.owner_id)


def _load_questions(session: Session, ids: list[uuid.UUID]):
    """-> ({question_id: Question}, {question_id: [QuestionOption by position]})"""
    if not ids:
        return {}, {}
    questions = {q.id: q for q in session.exec(select(Question).where(Question.id.in_(ids))).all()}
    options: dict[uuid.UUID, list[QuestionOption]] = defaultdict(list)
    for o in session.exec(
        select(QuestionOption).where(QuestionOption.question_id.in_(ids)).order_by(QuestionOption.position)
    ).all():
        options[o.question_id].append(o)
    return questions, options


def _points(session: Session, attempt: Attempt, questions: dict[uuid.UUID, Question]) -> dict[uuid.UUID, int]:
    """Exams use exam_items.points; practice tests use question.points."""
    points = {qid: q.points for qid, q in questions.items()}
    if attempt.exam_id is not None:
        points.update(
            session.exec(
                select(ExamItem.question_id, ExamItem.points).where(
                    ExamItem.exam_id == attempt.exam_id, ExamItem.question_id.is_not(None)
                )
            ).all()
        )
    return points


def _shuffled(attempt: Attempt, question_id: uuid.UUID, options: list[QuestionOption]) -> list[QuestionOption]:
    """Same order every time for this attempt and question."""
    result = list(options)
    random.Random(f"{attempt.seed}:{question_id}").shuffle(result)
    return result


def _answers(session: Session, attempt_id: uuid.UUID) -> dict[uuid.UUID, AttemptAnswer]:
    rows = session.exec(select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt_id)).all()
    return {a.question_id: a for a in rows}


# --- C++ problems in exam attempts ------------------------------------------------


@dataclass
class ProblemProgress:
    item: ExamItem
    problem: Problem
    submissions: list[Submission]  # newest first
    best: Submission | None  # best counted submission
    earned: int
    pending: bool  # sent before the deadline, still being judged


def _problem_items(session: Session, attempt: Attempt) -> list[tuple[ExamItem, Problem]]:
    if attempt.exam_id is None:
        return []
    return list(
        session.exec(
            select(ExamItem, Problem)
            .join(Problem, Problem.id == ExamItem.problem_id)
            .where(ExamItem.exam_id == attempt.exam_id)
            .order_by(ExamItem.position)
        ).all()
    )


def scaled(points: int, score: int | None, max_score: int | None) -> int:
    """points * score / max_score, rounded half up."""
    if not score or not max_score:
        return 0
    return (2 * points * score + max_score) // (2 * max_score)


def counted(sub: Submission, attempt: Attempt) -> bool:
    """Judged, not cancelled, and sent before the deadline (decision 6)."""
    if sub.status != "done" or sub.verdict == "cancelled" or not sub.max_score:
        return False
    return attempt.deadline_at is None or sub.created_at < attempt.deadline_at


def problem_progress(session: Session, attempt: Attempt) -> list[ProblemProgress]:
    """Problem score = the best submission of this attempt (decision 7)."""
    items = _problem_items(session, attempt)
    if not items:
        return []
    subs: dict[uuid.UUID, list[Submission]] = defaultdict(list)
    for sub in session.exec(
        select(Submission)
        .where(Submission.attempt_id == attempt.id)
        .order_by(Submission.created_at.desc(), Submission.id)
    ).all():
        subs[sub.problem_id].append(sub)
    result = []
    for item, problem in items:
        mine = subs.get(problem.id, [])
        eligible = [s for s in mine if counted(s, attempt)]
        best = max(eligible, key=lambda s: (s.score / s.max_score, -s.created_at.timestamp()), default=None)
        result.append(
            ProblemProgress(
                item=item,
                problem=problem,
                submissions=mine,
                best=best,
                earned=scaled(item.points, best.score, best.max_score) if best else 0,
                pending=any(s.status != "done" for s in mine),
            )
        )
    return result


# --- lifecycle helpers ----------------------------------------------------------


def _is_overdue(attempt: Attempt, at: datetime) -> bool:
    return attempt.status == "in_progress" and attempt.deadline_at is not None and at >= attempt.deadline_at


def _finalize(session: Session, attempt: Attempt, status: str, at: datetime) -> None:
    """Grade on the server and close the attempt. The caller commits."""
    questions, options = _load_questions(session, attempt.question_ids)
    points = _points(session, attempt, questions)
    correct = {qid: next((o.id for o in opts if o.is_correct), None) for qid, opts in options.items()}
    score = 0
    for answer in _answers(session, attempt.id).values():
        answer.is_correct = answer.selected_option_id == correct.get(answer.question_id)
        if answer.is_correct:
            score += points.get(answer.question_id, 0)
        session.add(answer)
    progress = problem_progress(session, attempt)
    attempt.score = score + sum(p.earned for p in progress)
    attempt.max_score = sum(points[qid] for qid in attempt.question_ids if qid in questions) + sum(
        p.item.points for p in progress
    )
    attempt.status = status
    attempt.submitted_at = at
    session.add(attempt)


def regrade(session: Session, attempt: Attempt) -> None:
    """A finished attempt whose submission was judged after the end: recount the
    score with the same status and end time. The caller holds the attempt lock and commits."""
    if attempt.status != "in_progress":
        _finalize(session, attempt, attempt.status, attempt.submitted_at)


def expire_overdue(session: Session, *conditions) -> None:
    """Close overdue attempts matching the conditions (lazy expiry)."""
    overdue = session.exec(
        select(Attempt)
        .where(Attempt.status == "in_progress", Attempt.deadline_at <= now(), *conditions)
        .with_for_update(skip_locked=True)
    ).all()
    for attempt in overdue:
        _finalize(session, attempt, "expired", attempt.deadline_at)
    if overdue:
        session.commit()


def expire_all_overdue(session: Session) -> None:
    """Periodic sweep (see app.main lifespan)."""
    expire_overdue(session)


def _get_own(session: Session, student: User, attempt_id: uuid.UUID, *, lock: bool = False) -> Attempt:
    stmt = select(Attempt).where(Attempt.id == attempt_id)
    if lock:
        stmt = stmt.with_for_update()
    attempt = session.exec(stmt).first()
    if attempt is None:
        raise AppError("NOT_FOUND", status=404, detail="Attempt not found")
    if attempt.user_id != student.id:
        raise AppError("FORBIDDEN", status=403, detail="Not your attempt")
    return attempt


def _close_if_overdue(session: Session, attempt: Attempt) -> None:
    if _is_overdue(attempt, now()):
        session.refresh(attempt, with_for_update=True)
        if _is_overdue(attempt, now()):
            _finalize(session, attempt, "expired", attempt.deadline_at)
        session.commit()


# --- views ----------------------------------------------------------------------


def _samples(session: Session, problem_ids: list[uuid.UUID]) -> dict[uuid.UUID, list[SampleTest]]:
    result: dict[uuid.UUID, list[SampleTest]] = defaultdict(list)
    if problem_ids:
        for c in session.exec(
            select(TestCase)
            .where(TestCase.problem_id.in_(problem_ids), TestCase.is_sample.is_(True))
            .order_by(TestCase.position)
        ).all():
            result[c.problem_id].append(SampleTest(position=c.position, input=c.input, expected_output=c.expected_output))
    return result


def _live_problems(session: Session, attempt: Attempt) -> list[LiveProblem]:
    progress = problem_progress(session, attempt)
    samples = _samples(session, [p.problem.id for p in progress])
    problems = []
    for p in progress:
        last = p.submissions[0] if p.submissions else None
        problems.append(
            LiveProblem(
                id=p.problem.id,
                title=p.problem.title,
                statement=p.problem.statement,
                difficulty=p.problem.difficulty,
                time_limit_ms=p.problem.time_limit_ms,
                memory_limit_mb=p.problem.memory_limit_mb,
                starter_code=p.problem.starter_code,
                samples=samples.get(p.problem.id, []),
                points=p.item.points,
                last_submission=SubmissionState(
                    id=last.id, status=last.status, verdict=last.verdict, score=last.score, max_score=last.max_score
                )
                if last
                else None,
                submission_count=len(p.submissions),
                best_score=p.best.score if p.best else None,
                best_max_score=p.best.max_score if p.best else None,
            )
        )
    return problems


def view(session: Session, attempt: Attempt) -> AttemptView:
    questions, options = _load_questions(session, attempt.question_ids)
    points = _points(session, attempt, questions)
    server_now = now()
    remaining = None
    if attempt.deadline_at is not None:
        remaining = max(0, int((attempt.deadline_at - server_now).total_seconds()))
    return AttemptView(
        id=attempt.id,
        test_id=attempt.test_id,
        exam_id=attempt.exam_id,
        title=target(session, attempt).title,
        attempt_no=attempt.attempt_no,
        status=attempt.status,
        started_at=attempt.started_at,
        deadline_at=attempt.deadline_at,
        submitted_at=attempt.submitted_at,
        server_now=server_now,
        remaining_seconds=remaining,
        questions=[
            LiveQuestion(
                id=qid,
                text=questions[qid].text,
                points=points[qid],
                options=[LiveOption(id=o.id, text=o.text) for o in _shuffled(attempt, qid, options[qid])],
            )
            for qid in attempt.question_ids
            if qid in questions
        ],
        answers={qid: a.selected_option_id for qid, a in _answers(session, attempt.id).items()},
        problems=_live_problems(session, attempt),
    )


def summary_fields(attempt: Attempt, title: str, pass_percent: int | None = None) -> dict:
    return {
        "id": attempt.id,
        "test_id": attempt.test_id,
        "exam_id": attempt.exam_id,
        "title": title,
        "attempt_no": attempt.attempt_no,
        "status": attempt.status,
        "started_at": attempt.started_at,
        "submitted_at": attempt.submitted_at,
        "score": attempt.score,
        "max_score": attempt.max_score,
        "percent": percent(attempt.score, attempt.max_score),
        "passed": passed(attempt.score, attempt.max_score, pass_percent),
    }


def _result(session: Session, attempt: Attempt, viewer: User) -> AttemptResult:
    info = target(session, attempt)
    # The owner teacher always sees answers; a student only after the exam window.
    reveal = viewer.id == info.owner_id or info.reveal_at is None or now() >= info.reveal_at
    questions, options = _load_questions(session, attempt.question_ids)
    points = _points(session, attempt, questions)
    answers = _answers(session, attempt.id)
    student_name = session.exec(select(User.full_name).where(User.id == attempt.user_id)).one()
    items = []
    for qid in attempt.question_ids:
        if qid not in questions:
            continue
        answer = answers.get(qid)
        items.append(
            ResultQuestion(
                id=qid,
                text=questions[qid].text,
                explanation=questions[qid].explanation if reveal else None,
                points=points[qid],
                options=[
                    ResultOption(id=o.id, text=o.text, is_correct=o.is_correct if reveal else None)
                    for o in _shuffled(attempt, qid, options[qid])
                ],
                selected_option_id=answer.selected_option_id if answer else None,
                is_correct=bool(answer and answer.is_correct) if reveal else None,
            )
        )
    progress = problem_progress(session, attempt)
    return AttemptResult(
        **summary_fields(attempt, info.title, info.pass_percent),
        student_name=student_name,
        answers_hidden=not reveal,
        answers_visible_at=info.reveal_at,
        questions=items,
        problems=[
            ResultProblem(
                id=p.problem.id,
                title=p.problem.title,
                points=p.item.points,
                earned=p.earned,
                best_submission_id=p.best.id if p.best else None,
                verdict=p.best.verdict if p.best else None,
                submission_count=len(p.submissions),
                pending=p.pending,
            )
            for p in progress
        ],
        pending_submissions=sum(1 for p in progress for s in p.submissions if s.status != "done"),
    )


# --- use cases ------------------------------------------------------------------


def create_attempt(session: Session, attempt: Attempt, open_attempt) -> AttemptView:
    """Insert a new attempt; on a double "start" return the one that won."""
    session.add(attempt)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        existing = session.exec(open_attempt).first()
        if existing is None:
            raise
        return view(session, existing)
    session.refresh(attempt)
    return view(session, attempt)


def start_test_attempt(session: Session, student: User, test_id: uuid.UUID) -> AttemptView:
    """Resume the unfinished attempt, or start a new one (practice: unlimited)."""
    test = tests_service.get_for_student(session, student, test_id)
    expire_overdue(session, Attempt.user_id == student.id, Attempt.test_id == test.id)

    open_attempt = select(Attempt).where(
        Attempt.user_id == student.id, Attempt.test_id == test.id, Attempt.status == "in_progress"
    )
    existing = session.exec(open_attempt).first()
    if existing:
        return view(session, existing)

    ids = tests_service.question_ids(session, test.id)
    if not ids:
        raise AppError("TEST_EMPTY", status=409, detail="The test has no questions")
    seed = secrets.randbelow(2**31)
    random.Random(seed).shuffle(ids)
    count = session.exec(
        select(func.count()).select_from(Attempt).where(Attempt.user_id == student.id, Attempt.test_id == test.id)
    ).one()
    started = now()
    attempt = Attempt(
        user_id=student.id,
        test_id=test.id,
        attempt_no=count + 1,
        question_ids=ids,
        seed=seed,
        started_at=started,
        deadline_at=started + timedelta(minutes=test.duration_minutes) if test.duration_minutes else None,
    )
    return create_attempt(session, attempt, open_attempt)


def get_attempt(session: Session, student: User, attempt_id: uuid.UUID) -> AttemptView:
    attempt = _get_own(session, student, attempt_id)
    _close_if_overdue(session, attempt)
    return view(session, attempt)


def save_answer(
    session: Session, student: User, attempt_id: uuid.UUID, question_id: uuid.UUID, option_id: uuid.UUID | None
) -> AnswerSaved:
    """Autosave: idempotent, last write wins. Rejected after the deadline."""
    attempt = _get_own(session, student, attempt_id, lock=True)
    if attempt.status != "in_progress":
        raise AppError("ATTEMPT_FINISHED", status=409, detail="The attempt is already finished")
    if _is_overdue(attempt, now()):
        _finalize(session, attempt, "expired", attempt.deadline_at)
        session.commit()
        raise AppError("ATTEMPT_EXPIRED", status=409, detail="Time is up")
    if question_id not in attempt.question_ids:
        raise AppError("INVALID_ANSWER", status=400, detail="The question is not part of this attempt")

    if option_id is None:
        session.exec(
            delete(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id, AttemptAnswer.question_id == question_id)
        )
    else:
        belongs = session.exec(
            select(QuestionOption.id).where(QuestionOption.id == option_id, QuestionOption.question_id == question_id)
        ).first()
        if belongs is None:
            raise AppError("INVALID_ANSWER", status=400, detail="The option does not belong to the question")
        answered_at = now()
        stmt = pg_insert(AttemptAnswer).values(
            attempt_id=attempt.id, question_id=question_id, selected_option_id=option_id, answered_at=answered_at
        )
        session.exec(
            stmt.on_conflict_do_update(
                index_elements=["attempt_id", "question_id"],
                set_={"selected_option_id": option_id, "answered_at": answered_at},
            )
        )
    session.commit()
    return AnswerSaved(question_id=question_id, option_id=option_id, server_now=now())


def submit(session: Session, student: User, attempt_id: uuid.UUID) -> AttemptResult:
    """Idempotent: a second call returns the same result."""
    attempt = _get_own(session, student, attempt_id, lock=True)
    if attempt.status == "in_progress":
        at = now()
        if _is_overdue(attempt, at):
            _finalize(session, attempt, "expired", attempt.deadline_at)
        else:
            _finalize(session, attempt, "submitted", at)
        session.commit()
        session.refresh(attempt)
    return _result(session, attempt, student)


def get_result(session: Session, user: User, attempt_id: uuid.UUID) -> AttemptResult:
    """The student who made it, or the teacher who owns the test/exam. Only when finished."""
    attempt = session.get(Attempt, attempt_id)
    if attempt is None:
        raise AppError("NOT_FOUND", status=404, detail="Attempt not found")
    if attempt.user_id != user.id and target(session, attempt).owner_id != user.id:
        raise AppError("FORBIDDEN", status=403, detail="Not your attempt")
    _close_if_overdue(session, attempt)
    if attempt.status == "in_progress":
        raise AppError("RESULT_NOT_READY", status=409, detail="Finish the attempt first")
    return _result(session, attempt, user)


def list_my_attempts(
    session: Session,
    student: User,
    test_id: uuid.UUID | None,
    exam_id: uuid.UUID | None,
    limit: int,
    offset: int,
) -> Page[AttemptSummary]:
    expire_overdue(session, Attempt.user_id == student.id)
    conditions = [Attempt.user_id == student.id]
    if test_id:
        conditions.append(Attempt.test_id == test_id)
    if exam_id:
        conditions.append(Attempt.exam_id == exam_id)
    total = session.exec(select(func.count()).select_from(Attempt).where(*conditions)).one()
    rows = session.exec(
        select(Attempt, Test.title, Exam.title, Exam.pass_percent)
        .outerjoin(Test, Test.id == Attempt.test_id)
        .outerjoin(Exam, Exam.id == Attempt.exam_id)
        .where(*conditions)
        .order_by(Attempt.started_at.desc(), Attempt.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return Page[AttemptSummary](
        items=[
            AttemptSummary(**summary_fields(a, test_title or exam_title, pass_percent))
            for a, test_title, exam_title, pass_percent in rows
        ],
        total=total,
    )


def test_results(
    session: Session, teacher: User, test_id: uuid.UUID, limit: int, offset: int
) -> Page[TestAttemptRow]:
    """All attempts on the teacher's own test, any student (also outside the group)."""
    test = tests_service.get_owned(session, teacher, test_id)
    expire_overdue(session, Attempt.test_id == test.id)
    total = session.exec(select(func.count()).select_from(Attempt).where(Attempt.test_id == test.id)).one()
    rows = session.exec(
        select(Attempt, User)
        .join(User, User.id == Attempt.user_id)
        .where(Attempt.test_id == test.id)
        .order_by(Attempt.started_at.desc(), Attempt.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return Page[TestAttemptRow](
        items=[
            TestAttemptRow(
                **summary_fields(a, test.title),
                student_id=u.id,
                student_name=u.full_name,
                student_email=u.email,
            )
            for a, u in rows
        ],
        total=total,
    )


# --- anti-cheat events ------------------------------------------------------------


def record_event(session: Session, student: User, attempt_id: uuid.UUID, data: ProctorEventIn) -> None:
    """Exam attempts only, while running. Rate-limited and capped per attempt."""
    attempt = _get_own(session, student, attempt_id, lock=True)
    if attempt.exam_id is None:
        raise AppError("NOT_FOUND", status=404, detail="Events are recorded for exams only")
    if attempt.status != "in_progress" or _is_overdue(attempt, now()):
        raise AppError("ATTEMPT_FINISHED", status=409, detail="The attempt is already finished")
    at = now()
    total, recent = session.exec(
        select(func.count(), func.count().filter(ProctorEvent.at > at - timedelta(minutes=1))).where(
            ProctorEvent.attempt_id == attempt.id
        )
    ).one()
    if total >= EVENTS_MAX or recent >= EVENTS_PER_MINUTE:
        raise AppError("TOO_MANY_EVENTS", status=429, detail="Too many events")
    session.add(ProctorEvent(attempt_id=attempt.id, kind=data.kind, client_at=data.client_at, at=at))
    session.commit()
