import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.errors import register_error_handlers
from app.db.engine import engine
from app.routers import attempts, auth, dashboard, exams, groups, health, problems, questions, submissions, tests
from app.services import attempts as attempts_service

log = logging.getLogger(__name__)


def _sweep_once() -> None:
    with Session(engine) as session:
        attempts_service.expire_all_overdue(session)


async def _sweep_overdue_attempts(interval: int) -> None:
    """Close attempts whose deadline passed even if nobody opens them again
    (they are also closed lazily on the next read/write)."""
    while True:
        await asyncio.sleep(interval)
        try:
            await run_in_threadpool(_sweep_once)
        except SQLAlchemyError:
            log.exception("attempt sweep failed")


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = None
    if settings.attempt_sweep_seconds > 0:
        task = asyncio.create_task(_sweep_overdue_attempts(settings.attempt_sweep_seconds))
    yield
    if task:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


def create_app() -> FastAPI:
    app = FastAPI(title="ExamPro API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=settings.cors_origin_regex,
        allow_credentials=False,
        allow_methods=["*"],
        # The last one lets API calls skip the dev tunnel's browser warning page.
        allow_headers=["Authorization", "Content-Type", "X-Tunnel-Skip-AntiPhishing-Page"],
    )
    register_error_handlers(app)

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        # Opening the bare API address (localhost:8000 or a tunnel) shows the docs, not 404.
        return RedirectResponse("/docs")

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(groups.router)
    app.include_router(questions.router)
    app.include_router(tests.router)
    app.include_router(attempts.router)
    app.include_router(exams.router)
    app.include_router(problems.router)
    app.include_router(submissions.router)
    app.include_router(dashboard.router)
    return app


app = create_app()
