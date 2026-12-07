from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlmodel import Session

from app.db.engine import engine


def get_session() -> Iterator[Session]:
    """One sync session per request. Services own commit/rollback."""
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
