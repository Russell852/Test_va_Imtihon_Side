"""Dashboards, results history and group analytics (MVP stage 5).

Metrics: docs/architecture.md section 7. Scores come from attempts.score /
max_score, which grading (services/attempts._finalize, regrade after a late
verdict) already fills with MCQ points plus C++ problem points (best counted
submission per attempt, created before deadline_at).

Every function loads its data with a fixed number of queries (no N+1): rows are
fetched in bulk and grouped in Python. A student's history and a group are small.
"""

import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import defer
from sqlmodel import Session, select

from app.core.errors import AppError
from app.db.models import (
    Attempt,
    AttemptAnswer,
    Exam,
    ExamExtraAttempt,
    ExamItem,
    Group,
    GroupMember,
    Problem,
    Question,
    Submission,
    Test,
    User,
)
from app.schemas.dashboard import (
    ExamBrief,
    ExamStat,
    GroupAnalytics,
    MonthPoint,
    ProblemStat,
    QuestionStat,
    ResultRow,
    ResultsMe,
    ResultStats,
    StudentDashboard,
    StudentStat,
    TeacherDashboard,
)
from app.services import attempts as attempts_service
from app.services.attempts import now, percent, scaled
from app.services.exams import final_attempt, status_of

# Practice tests have no pass mark; this one is used for "O'tganlar".
DEFAULT_PASS_PERCENT = 60
# Tashkent is UTC+5 all year (no DST); months are counted in local time.
TASHKENT = timezone(timedelta(hours=5))
DYNAMICS_MONTHS = 6
RECENT_COUNT = 5
HARDEST_COUNT = 5
FINISHED = ("submitted", "expired")


def _mean(values: list[int]) -> int | None:
    return round(sum(values) / len(values)) if values else None


def _rate(part: int, whole: int) -> int | None:
    return round(part * 100 / whole) if whole else None


# --- student ----------------------------------------------------------------------


def _student_rows(session: Session, student: User) -> list[ResultRow]:
    """All finished attempts of the student, newest first (3 queries)."""
    attempts_service.expire_overdue(session, Attempt.user_id == student.id)
    rows = session.exec(
        select(Attempt, Test.title, Exam.title, Exam.pass_percent)
        .outerjoin(Test, Test.id == Attempt.test_id)
        .outerjoin(Exam, Exam.id == Attempt.exam_id)
        .where(Attempt.user_id == student.id, Attempt.status.in_(FINISHED))
        .order_by(Attempt.submitted_at.desc(), Attempt.id)
    ).all()
    ids = [a.id for a, *_ in rows]
    pending = (
        set(
            session.exec(
                select(Submission.attempt_id)
                .where(Submission.attempt_id.in_(ids), Submission.status != "done")
                .distinct()
            ).all()
        )
        if ids
        else set()
    )
    by_exam: dict[uuid.UUID, list[Attempt]] = defaultdict(list)
    for a, *_ in rows:
        if a.exam_id is not None:
            by_exam[a.exam_id].append(a)
    finals = {best.id for best in (final_attempt(group) for group in by_exam.values()) if best}

    result = []
    for a, test_title, exam_title, exam_pass in rows:
        is_exam = a.exam_id is not None
        pass_percent = exam_pass if is_exam else DEFAULT_PASS_PERCENT
        value = percent(a.score, a.max_score)
        result.append(
            ResultRow(
                attempt_id=a.id,
                kind="exam" if is_exam else "test",
                target_id=a.exam_id if is_exam else a.test_id,
                title=exam_title if is_exam else test_title,
                attempt_no=a.attempt_no,
                status=a.status,
                submitted_at=a.submitted_at,
                score=a.score,
                max_score=a.max_score,
                percent=value,
                pass_percent=pass_percent,
                passed=None if value is None else value >= pass_percent,
                is_final=a.id in finals,
                pending=a.id in pending,
            )
        )
    return result


def _stats(rows: list[ResultRow]) -> ResultStats:
    values = [r.percent for r in rows if r.percent is not None]
    return ResultStats(
        completed=len(rows),
        average_percent=_mean(values),
        passed_percent=_rate(sum(1 for r in rows if r.passed), len(values)),
        best_percent=max(values, default=None),
    )


def _month_key(dt: datetime) -> str:
    return dt.astimezone(TASHKENT).strftime("%Y-%m")


def _dynamics(rows: list[ResultRow], at: datetime) -> list[MonthPoint]:
    """Mean percent per month for the last DYNAMICS_MONTHS months (oldest first)."""
    local = at.astimezone(TASHKENT)
    months = []
    year, month = local.year, local.month
    for _ in range(DYNAMICS_MONTHS):
        months.append(f"{year:04d}-{month:02d}")
        year, month = (year, month - 1) if month > 1 else (year - 1, 12)
    months.reverse()
    values: dict[str, list[int]] = defaultdict(list)
    for r in rows:
        if r.submitted_at is not None and r.percent is not None:
            values[_month_key(r.submitted_at)].append(r.percent)
    return [MonthPoint(month=m, average_percent=_mean(values.get(m, [])), count=len(values.get(m, []))) for m in months]


def _briefs(session: Session, exams: list[Exam]) -> list[ExamBrief]:
    if not exams:
        return []
    ids = [e.id for e in exams]
    counts = dict(
        session.exec(
            select(ExamItem.exam_id, func.count()).where(ExamItem.exam_id.in_(ids)).group_by(ExamItem.exam_id)
        ).all()
    )
    groups = dict(session.exec(select(Group.id, Group.name).where(Group.id.in_({e.group_id for e in exams}))).all())
    return [
        ExamBrief(
            id=e.id,
            title=e.title,
            group_name=groups.get(e.group_id, ""),
            starts_at=e.starts_at,
            ends_at=e.ends_at,
            duration_minutes=e.duration_minutes,
            question_count=counts.get(e.id, 0),
        )
        for e in exams
    ]


def _open_exams_with_attempts_left(session: Session, student: User, exams: list[Exam]) -> list[Exam]:
    if not exams:
        return []
    ids = [e.id for e in exams]
    used: dict[uuid.UUID, int] = defaultdict(int)
    running: set[uuid.UUID] = set()
    for exam_id, status in session.exec(
        select(Attempt.exam_id, Attempt.status).where(Attempt.user_id == student.id, Attempt.exam_id.in_(ids))
    ).all():
        used[exam_id] += 1
        if status == "in_progress":
            running.add(exam_id)
    extras = dict(
        session.exec(
            select(ExamExtraAttempt.exam_id, ExamExtraAttempt.extra_count).where(
                ExamExtraAttempt.user_id == student.id, ExamExtraAttempt.exam_id.in_(ids)
            )
        ).all()
    )
    return [e for e in exams if e.id in running or used[e.id] < 1 + extras.get(e.id, 0)]


def student_dashboard(session: Session, student: User) -> StudentDashboard:
    rows = _student_rows(session, student)
    at = now()
    my_groups = select(GroupMember.group_id).where(GroupMember.user_id == student.id)
    visible = Exam.is_published.is_(True) & Exam.group_id.in_(my_groups)
    next_exam = session.exec(
        select(Exam).where(visible, Exam.starts_at > at).order_by(Exam.starts_at, Exam.id).limit(1)
    ).first()
    open_now = list(
        session.exec(
            select(Exam).where(visible, Exam.starts_at <= at, Exam.ends_at > at).order_by(Exam.ends_at, Exam.id)
        ).all()
    )
    return StudentDashboard(
        server_now=at,
        stats=_stats(rows),
        dynamics=_dynamics(rows, at),
        recent=rows[:RECENT_COUNT],
        next_exam=_briefs(session, [next_exam])[0] if next_exam else None,
        open_exams=_briefs(session, _open_exams_with_attempts_left(session, student, open_now)),
    )


def my_results(
    session: Session, student: User, kind: str | None, limit: int, offset: int
) -> ResultsMe:
    """History (filtered by kind, paginated) plus stats and dynamics over all of it."""
    rows = _student_rows(session, student)
    shown = [r for r in rows if kind is None or r.kind == kind]
    return ResultsMe(
        items=shown[offset : offset + limit],
        total=len(shown),
        stats=_stats(rows),
        dynamics=_dynamics(rows, now()),
    )


# --- teacher ----------------------------------------------------------------------


def teacher_dashboard(session: Session, teacher: User) -> TeacherDashboard:
    at = now()
    total_tests = session.exec(select(func.count()).select_from(Test).where(Test.owner_id == teacher.id)).one()
    total_exams = session.exec(select(func.count()).select_from(Exam).where(Exam.owner_id == teacher.id)).one()
    total_students = session.exec(
        select(func.count(func.distinct(GroupMember.user_id)))
        .join(Group, Group.id == GroupMember.group_id)
        .where(Group.owner_id == teacher.id)
    ).one()
    active = list(
        session.exec(
            select(Exam)
            .where(Exam.owner_id == teacher.id, Exam.is_published.is_(True), Exam.starts_at <= at, Exam.ends_at > at)
            .order_by(Exam.ends_at, Exam.id)
        ).all()
    )
    return TeacherDashboard(
        server_now=at,
        total_tests=total_tests,
        total_exams=total_exams,
        total_students=total_students,
        active_exams=len(active),
        active_exam_list=_briefs(session, active),
    )


def _owned_group(session: Session, teacher: User, group_id: uuid.UUID) -> Group:
    group = session.get(Group, group_id)
    if group is None:
        raise AppError("NOT_FOUND", status=404, detail="Group not found")
    if group.owner_id != teacher.id:
        raise AppError("FORBIDDEN", status=403, detail="Not the owner of this group")
    return group


def group_analytics(
    session: Session, teacher: User, group_id: uuid.UUID, exam_id: uuid.UUID | None = None
) -> GroupAnalytics:
    group = _owned_group(session, teacher, group_id)
    cond = [Exam.group_id == group.id, Exam.is_published.is_(True)]
    if exam_id is not None:
        cond.append(Exam.id == exam_id)
    exams = list(session.exec(select(Exam).where(*cond).order_by(Exam.starts_at, Exam.id)).all())
    if exam_id is not None and not exams:
        raise AppError("NOT_FOUND", status=404, detail="Exam not found in this group")
    exam_ids = [e.id for e in exams]
    if exam_ids:
        attempts_service.expire_overdue(session, Attempt.exam_id.in_(exam_ids))

    # Counted (best) attempt per (exam, student).
    by_pair: dict[tuple[uuid.UUID, uuid.UUID], list[Attempt]] = defaultdict(list)
    if exam_ids:
        for a in session.exec(
            select(Attempt).where(Attempt.exam_id.in_(exam_ids), Attempt.status.in_(FINISHED))
        ).all():
            by_pair[(a.exam_id, a.user_id)].append(a)
    finals: dict[tuple[uuid.UUID, uuid.UUID], Attempt] = {}
    for key, group_attempts in by_pair.items():
        best = final_attempt(group_attempts)
        if best is not None:
            finals[key] = best
    exam_by_id = {e.id: e for e in exams}

    # Students: current members plus anyone outside the group who wrote.
    member_ids = set(session.exec(select(GroupMember.user_id).where(GroupMember.group_id == group.id)).all())
    writer_ids = {user_id for _, user_id in finals}
    users = (
        session.exec(
            select(User).where(User.id.in_(member_ids | writer_ids)).order_by(User.full_name, User.id)
        ).all()
        if member_ids | writer_ids
        else []
    )

    students = []
    for u in users:
        results = {
            e.id: percent(finals[(e.id, u.id)].score, finals[(e.id, u.id)].max_score)
            for e in exams
            if (e.id, u.id) in finals
        }
        values = [v for v in results.values() if v is not None]
        students.append(
            StudentStat(
                student_id=u.id,
                student_name=u.full_name,
                student_email=u.email,
                is_member=u.id in member_ids,
                exams_written=len(results),
                passed_count=sum(
                    1 for eid, v in results.items() if v is not None and v >= exam_by_id[eid].pass_percent
                ),
                average_percent=_mean(values),
                best_percent=max(values, default=None),
                results={eid: v for eid, v in results.items() if v is not None},
            )
        )

    at = now()
    exam_stats = []
    all_values: list[int] = []
    all_passed = 0
    for e in exams:
        values = [
            v
            for (eid, _), a in finals.items()
            if eid == e.id and (v := percent(a.score, a.max_score)) is not None
        ]
        passed = sum(1 for v in values if v >= e.pass_percent)
        all_values += values
        all_passed += passed
        exam_stats.append(
            ExamStat(
                id=e.id,
                title=e.title,
                starts_at=e.starts_at,
                ends_at=e.ends_at,
                status=status_of(e, at),
                pass_percent=e.pass_percent,
                written=len(values),
                passed=passed,
                average_percent=_mean(values),
            )
        )

    questions, problems = _item_stats(session, exams, list(finals.values()))
    hardest = sorted(
        (q for q in questions if q.correct_rate is not None), key=lambda q: (q.correct_rate, -q.attempts)
    )[:HARDEST_COUNT]
    return GroupAnalytics(
        group_id=group.id,
        group_name=group.name,
        member_count=len(member_ids),
        exam_id=exam_id,
        average_percent=_mean(all_values),
        pass_rate=_rate(all_passed, len(all_values)),
        exams=exam_stats,
        students=students,
        questions=questions,
        problems=problems,
        hardest_questions=hardest,
    )


def _item_stats(
    session: Session, exams: list[Exam], finals: list[Attempt]
) -> tuple[list[QuestionStat], list[ProblemStat]]:
    """Per-question correct rate and per-problem solve rate over the counted attempts."""
    if not exams:
        return [], []
    exam_ids = [e.id for e in exams]
    titles = {e.id: e.title for e in exams}
    order = {e.id: i for i, e in enumerate(exams)}
    items = sorted(
        session.exec(select(ExamItem).where(ExamItem.exam_id.in_(exam_ids))).all(),
        key=lambda i: (order[i.exam_id], i.position),
    )
    attempts_by_exam: dict[uuid.UUID, list[Attempt]] = defaultdict(list)
    for a in finals:
        attempts_by_exam[a.exam_id].append(a)
    attempt_ids = [a.id for a in finals]

    # MCQ questions.
    qids = {i.question_id for i in items if i.question_id}
    texts = dict(session.exec(select(Question.id, Question.text).where(Question.id.in_(qids))).all()) if qids else {}
    answers: dict[tuple[uuid.UUID, uuid.UUID], bool | None] = {}
    if attempt_ids and qids:
        for attempt_id, question_id, is_correct in session.exec(
            select(AttemptAnswer.attempt_id, AttemptAnswer.question_id, AttemptAnswer.is_correct).where(
                AttemptAnswer.attempt_id.in_(attempt_ids)
            )
        ).all():
            answers[(attempt_id, question_id)] = is_correct
    questions = []
    for item in items:
        if not item.question_id:
            continue
        # Only attempts that were given this question (exam items may change before the start).
        seen = [a for a in attempts_by_exam[item.exam_id] if item.question_id in a.question_ids]
        answered = [answers[(a.id, item.question_id)] for a in seen if (a.id, item.question_id) in answers]
        correct = sum(1 for ok in answered if ok)
        questions.append(
            QuestionStat(
                question_id=item.question_id,
                text=texts.get(item.question_id, ""),
                exam_id=item.exam_id,
                exam_title=titles[item.exam_id],
                attempts=len(seen),
                answered=len(answered),
                correct=correct,
                correct_rate=_rate(correct, len(seen)),
            )
        )

    # C++ problems: best counted submission of each attempt (same rule as grading).
    pids = {i.problem_id for i in items if i.problem_id}
    if not pids:
        return questions, []
    problem_titles = dict(session.exec(select(Problem.id, Problem.title).where(Problem.id.in_(pids))).all())
    best: dict[tuple[uuid.UUID, uuid.UUID], Submission] = {}
    if attempt_ids:
        by_attempt = {a.id: a for a in finals}
        for sub in session.exec(
            select(Submission)
            .options(defer(Submission.source_code), defer(Submission.compile_output))
            .where(Submission.attempt_id.in_(attempt_ids), Submission.problem_id.in_(pids))
        ).all():
            if not attempts_service.counted(sub, by_attempt[sub.attempt_id]):
                continue
            key = (sub.attempt_id, sub.problem_id)
            current = best.get(key)
            rank = (sub.score / sub.max_score, -sub.created_at.timestamp())
            if current is None or rank > (current.score / current.max_score, -current.created_at.timestamp()):
                best[key] = sub
    problems = []
    for item in items:
        if not item.problem_id:
            continue
        written = attempts_by_exam[item.exam_id]
        subs = [best.get((a.id, item.problem_id)) for a in written]
        solved = sum(1 for s in subs if s is not None and s.score == s.max_score)
        earned = [scaled(item.points, s.score, s.max_score) if s else 0 for s in subs]
        problems.append(
            ProblemStat(
                problem_id=item.problem_id,
                title=problem_titles.get(item.problem_id, ""),
                exam_id=item.exam_id,
                exam_title=titles[item.exam_id],
                attempts=len(written),
                solved=solved,
                solve_rate=_rate(solved, len(written)),
                average_percent=_mean([round(e * 100 / item.points) for e in earned]),
            )
        )
    return questions, problems
