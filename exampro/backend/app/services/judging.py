"""The judge queue, used by the judge worker (judge/worker.py). No user code runs here:
this module only moves rows queued -> running -> done and stores results.

Locking: finishing a submission that belongs to an exam attempt locks the attempt
row first, the same row the attempt's own finalize locks, so a late verdict and
the end of the attempt never miss each other (decision 6).
"""

import uuid
from dataclasses import dataclass, field
from datetime import timedelta

from sqlalchemy import update
from sqlmodel import Session, select

from app.db.models import Attempt, Problem, Submission, SubmissionResult, TestCase
from app.services import attempts as attempts_service
from app.services.attempts import now

COMPILE_OUTPUT_MAX = 8000
# A "running" row older than this lost its worker (crash, restart): queue it again.
STUCK_AFTER = timedelta(minutes=10)


@dataclass
class Job:
    """Everything the worker needs. Hidden test data stays inside the worker."""

    submission_id: uuid.UUID
    source_code: str
    time_limit_ms: int
    memory_limit_mb: int
    tests: list[TestCase]


@dataclass
class TestOutcome:
    __test__ = False

    position: int
    is_sample: bool
    verdict: str
    time_ms: int | None = None
    memory_kb: int | None = None


@dataclass
class Outcome:
    verdict: str
    tests: list[TestOutcome] = field(default_factory=list)
    compile_output: str | None = None


def claim_next(session: Session) -> Job | None:
    """Take the oldest queued submission (FOR UPDATE SKIP LOCKED) and mark it running."""
    sub_id = session.exec(
        select(Submission.id)
        .where(Submission.status == "queued")
        .order_by(Submission.created_at, Submission.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    ).first()
    if sub_id is None:
        session.rollback()
        return None
    session.exec(update(Submission).where(Submission.id == sub_id).values(status="running", started_at=now()))
    session.commit()
    sub = session.get(Submission, sub_id)
    problem = session.get(Problem, sub.problem_id)
    tests = list(
        session.exec(select(TestCase).where(TestCase.problem_id == problem.id).order_by(TestCase.position)).all()
    )
    for t in tests:
        session.expunge(t)
    return Job(sub.id, sub.source_code, problem.time_limit_ms, problem.memory_limit_mb, tests)


def is_cancelled(session: Session, submission_id: uuid.UUID) -> bool:
    """Checked by the worker before each test."""
    status = session.exec(select(Submission.status).where(Submission.id == submission_id)).first()
    session.rollback()
    return status != "running"


def finish(session: Session, job: Job, outcome: Outcome) -> bool:
    """Store the verdict. Returns False if the submission was cancelled meanwhile
    (then nothing is written). Regrades a finished exam attempt."""
    attempt_id = session.exec(select(Submission.attempt_id).where(Submission.id == job.submission_id)).first()
    attempt = None
    if attempt_id is not None:
        attempt = session.exec(select(Attempt).where(Attempt.id == attempt_id).with_for_update()).first()
    sub = session.exec(select(Submission).where(Submission.id == job.submission_id).with_for_update()).first()
    if sub is None or sub.status != "running":
        session.rollback()
        return False

    points = {t.position: t.points for t in job.tests}
    passed = [t for t in outcome.tests if t.verdict == "accepted"]
    sub.status = "done"
    sub.verdict = outcome.verdict
    sub.total_count = len(job.tests)
    sub.passed_count = len(passed)
    sub.max_score = sum(points.values())
    sub.score = sum(points.get(t.position, 0) for t in passed)
    times = [t.time_ms for t in outcome.tests if t.time_ms is not None]
    memories = [t.memory_kb for t in outcome.tests if t.memory_kb is not None]
    sub.time_ms = max(times) if times else None
    sub.memory_kb = max(memories) if memories else None
    sub.compile_output = (outcome.compile_output or "")[:COMPILE_OUTPUT_MAX] or None
    sub.finished_at = now()
    session.add(sub)
    for t in outcome.tests:
        session.add(
            SubmissionResult(
                submission_id=sub.id,
                position=t.position,
                is_sample=t.is_sample,
                verdict=t.verdict,
                time_ms=t.time_ms,
                memory_kb=t.memory_kb,
            )
        )
    session.flush()
    if attempt is not None:
        attempts_service.regrade(session, attempt)
    session.commit()
    return True


def requeue_stuck(session: Session) -> int:
    """Put back rows whose worker died mid-run. Returns how many."""
    result = session.exec(
        update(Submission)
        .where(Submission.status == "running", Submission.started_at < now() - STUCK_AFTER)
        .values(status="queued", started_at=None)
    )
    session.commit()
    return result.rowcount

