from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel

import app.db.models  # noqa: F401  (register tables on SQLModel.metadata)
from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.db.engine import make_engine
from app.db.models import User, UserRole
from app.db.session import get_session
from app.main import app


@pytest.fixture(scope="session")
def engine():
    if settings.test_database_url == settings.database_url:
        pytest.exit("TEST_DATABASE_URL must differ from DATABASE_URL", returncode=2)
    eng = make_engine(settings.test_database_url)
    # create_all() is allowed only here (tests), never in app code.
    SQLModel.metadata.drop_all(eng)
    SQLModel.metadata.create_all(eng)
    yield eng
    SQLModel.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture
def session(engine) -> Iterator[Session]:
    """Each test runs inside a transaction that is rolled back afterwards."""
    connection = engine.connect()
    transaction = connection.begin()
    sess = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield sess
    finally:
        sess.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# --- users and auth -------------------------------------------------------

TEACHER_CODE = "test-teacher-code"
PASSWORD = "secret-pass-123"


@pytest.fixture(autouse=True)
def _teacher_signup_code(monkeypatch):
    monkeypatch.setattr(settings, "teacher_signup_code", TEACHER_CODE)
    # The background sweep would use the dev database, not the test one.
    monkeypatch.setattr(settings, "attempt_sweep_seconds", 0)


def _make_user(session: Session, email: str, role: UserRole, full_name: str) -> User:
    user = User(email=email, password_hash=hash_password(PASSWORD), full_name=full_name, role=role)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture
def teacher(session: Session) -> User:
    return _make_user(session, "teacher@example.com", UserRole.teacher, "Ali Valiyev")


@pytest.fixture
def other_teacher(session: Session) -> User:
    return _make_user(session, "other@example.com", UserRole.teacher, "Olim Karimov")


@pytest.fixture
def student(session: Session) -> User:
    return _make_user(session, "student@example.com", UserRole.student, "Bekzod Tursunov")


@pytest.fixture
def other_student(session: Session) -> User:
    return _make_user(session, "student2@example.com", UserRole.student, "Dilnoza Rahimova")


@pytest.fixture
def auth_headers():
    def make(user: User) -> dict[str, str]:
        return {"Authorization": f"Bearer {create_access_token(user.id)}"}

    return make
