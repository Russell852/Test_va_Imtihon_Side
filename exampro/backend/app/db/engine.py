from sqlalchemy import Engine
from sqlmodel import create_engine

from app.core.config import settings


def make_engine(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True)


engine = make_engine(settings.database_url)
