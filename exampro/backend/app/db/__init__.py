"""Everything about the database lives here.

engine.py     engine (connection pool) creation
session.py    get_session / SessionDep for FastAPI endpoints
models/       SQLModel table classes (import each one in models/__init__.py)
migrations/   Alembic migrations (alembic.ini in backend/ points here)
"""
