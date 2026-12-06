"""Judge worker: takes queued submissions from PostgreSQL and judges them in the
Docker sandbox. Runs as its own process/container, never inside the API.

    cd backend && python ../judge/worker.py        (local dev, needs Docker)

Queue and results: backend app/services/judging.py. Sandbox: judge/sandbox.py.
Rules: .claude/skills/code-judge-sandbox. Never log submitted source.
"""

import logging
import signal
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "judge"), str(ROOT / "backend")]

from sqlmodel import Session  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.db.engine import engine  # noqa: E402
from app.services import judging  # noqa: E402
from sandbox import TestData, judge, remove_leftovers  # noqa: E402

log = logging.getLogger("judge.worker")
stop = threading.Event()


def judge_one(session: Session) -> bool:
    """Judge the next queued submission. Returns False if the queue was empty."""
    job = judging.claim_next(session)
    if job is None:
        return False
    log.info("judging submission %s (%d tests)", job.submission_id, len(job.tests))
    tests = [TestData(t.position, t.input, t.expected_output, t.is_sample) for t in job.tests]
    result = judge(
        job.source_code,
        tests,
        job.time_limit_ms,
        job.memory_limit_mb,
        image=settings.judge_image,
        docker=settings.docker_bin,
        cancelled=lambda: judging.is_cancelled(session, job.submission_id),
    )
    if result is None:
        log.info("submission %s cancelled", job.submission_id)
        return True
    outcome = judging.Outcome(
        verdict=result.verdict,
        compile_output=result.compile_output,
        tests=[judging.TestOutcome(r.position, r.is_sample, r.verdict, r.time_ms, r.memory_kb) for r in result.tests],
    )
    if judging.finish(session, job, outcome):
        log.info("submission %s: %s", job.submission_id, result.verdict)
    return True


def loop(n: int) -> None:
    while not stop.is_set():
        try:
            with Session(engine) as session:
                busy = judge_one(session)
        except Exception:  # keep the worker alive; the row is requeued when stuck
            log.exception("worker %d failed", n)
            busy = False
        if not busy:
            stop.wait(settings.judge_poll_seconds)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    # Only one worker process may run: it removes sandbox containers left by a crash.
    remove_leftovers(settings.docker_bin)
    with Session(engine) as session:
        requeued = judging.requeue_stuck(session)
    if requeued:
        log.warning("requeued %d stuck submissions", requeued)
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    threads = [threading.Thread(target=loop, args=(i,), daemon=True) for i in range(settings.judge_concurrency)]
    for t in threads:
        t.start()
    log.info("judge worker started: %d slots, image %s", len(threads), settings.judge_image)
    while not stop.is_set():
        stop.wait(60)
        with Session(engine) as session:
            judging.requeue_stuck(session)
    for t in threads:
        t.join(timeout=60)


if __name__ == "__main__":
    main()
