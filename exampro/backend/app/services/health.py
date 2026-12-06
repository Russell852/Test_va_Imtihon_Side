from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlmodel import Session

from app.core.errors import AppError


def check_database(session: Session) -> None:
    try:
        session.execute(text("SELECT 1"))
    except OperationalError as exc:
        raise AppError("DB_UNAVAILABLE", status=503, detail="Database is unavailable") from exc
