import uuid
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import settings
from tests.conftest import PASSWORD, TEACHER_CODE


def _register(client, **overrides):
    body = {"email": "New@Example.com", "password": PASSWORD, "full_name": "  Yangi Talaba "}
    body.update(overrides)
    return client.post("/api/v1/auth/register", json=body)


def test_register_student(client):
    res = _register(client)
    assert res.status_code == 201
    data = res.json()
    assert data["token_type"] == "bearer" and data["access_token"]
    assert data["user"]["email"] == "new@example.com"
    assert data["user"]["full_name"] == "Yangi Talaba"
    assert data["user"]["role"] == "student"
    assert "password_hash" not in data["user"]


def test_register_teacher_with_code(client):
    res = _register(client, teacher_code=TEACHER_CODE)
    assert res.status_code == 201
    assert res.json()["user"]["role"] == "teacher"


def test_register_wrong_teacher_code(client):
    res = _register(client, teacher_code="wrong")
    assert res.status_code == 403
    assert res.json()["code"] == "INVALID_TEACHER_CODE"


def test_register_teacher_disabled_when_code_unset(client, monkeypatch):
    monkeypatch.setattr(settings, "teacher_signup_code", "")
    res = _register(client, teacher_code="anything")
    assert res.status_code == 403
    assert res.json()["code"] == "INVALID_TEACHER_CODE"


def test_register_duplicate_email(client, student):
    res = _register(client, email="STUDENT@example.com")
    assert res.status_code == 409
    assert res.json()["code"] == "EMAIL_TAKEN"


def test_register_validation(client):
    res = _register(client, password="short", email="not-an-email")
    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"


def test_login_ok(client, student):
    res = client.post(
        "/api/v1/auth/login", json={"email": "Student@Example.com", "password": PASSWORD}
    )
    assert res.status_code == 200
    assert res.json()["user"]["id"] == str(student.id)


def test_login_wrong_password(client, student):
    res = client.post("/api/v1/auth/login", json={"email": student.email, "password": "nope-nope"})
    assert res.status_code == 401
    assert res.json()["code"] == "INVALID_CREDENTIALS"


def test_login_unknown_email(client):
    res = client.post("/api/v1/auth/login", json={"email": "ghost@example.com", "password": PASSWORD})
    assert res.status_code == 401
    assert res.json()["code"] == "INVALID_CREDENTIALS"


def test_me(client, teacher, auth_headers):
    res = client.get("/api/v1/auth/me", headers=auth_headers(teacher))
    assert res.status_code == 200
    assert res.json()["role"] == "teacher"


def test_me_requires_token(client):
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401
    assert res.json()["code"] == "UNAUTHORIZED"


def test_me_rejects_bad_and_expired_tokens(client, student):
    bad = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"})
    assert bad.status_code == 401

    past = datetime.now(UTC) - timedelta(hours=1)
    expired = jwt.encode({"sub": str(student.id), "exp": past}, settings.jwt_secret, algorithm="HS256")
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert res.status_code == 401

    forged = jwt.encode(
        {"sub": str(student.id), "exp": past + timedelta(days=1)}, "wrong-secret", algorithm="HS256"
    )
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert res.status_code == 401


def test_me_unknown_user(client, auth_headers):
    class Ghost:
        id = uuid.uuid4()

    res = client.get("/api/v1/auth/me", headers=auth_headers(Ghost))
    assert res.status_code == 401


# --- profile picture -------------------------------------------------------

AVATAR = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="


def test_register_with_avatar(client):
    res = _register(client, avatar=AVATAR)
    assert res.status_code == 201
    assert res.json()["user"]["avatar"] == AVATAR


def test_register_rejects_non_image_avatar(client):
    res = _register(client, avatar="data:image/svg+xml;base64,PHN2Zz48L3N2Zz4=")
    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"


def test_set_and_delete_own_avatar(client, student, auth_headers):
    headers = auth_headers(student)
    res = client.put("/api/v1/auth/me/avatar", json={"avatar": AVATAR}, headers=headers)
    assert res.status_code == 200
    assert res.json()["avatar"] == AVATAR
    assert client.get("/api/v1/auth/me", headers=headers).json()["avatar"] == AVATAR

    res = client.delete("/api/v1/auth/me/avatar", headers=headers)
    assert res.status_code == 200
    assert res.json()["avatar"] is None


def test_avatar_only_changes_own_user(client, student, other_student, auth_headers):
    client.put("/api/v1/auth/me/avatar", json={"avatar": AVATAR}, headers=auth_headers(student))
    assert client.get("/api/v1/auth/me", headers=auth_headers(other_student)).json()["avatar"] is None


def test_avatar_too_large(client, student, auth_headers):
    big = "data:image/png;base64," + "A" * 200_000
    res = client.put("/api/v1/auth/me/avatar", json={"avatar": big}, headers=auth_headers(student))
    assert res.status_code == 422


def test_avatar_requires_auth(client):
    assert client.put("/api/v1/auth/me/avatar", json={"avatar": AVATAR}).status_code == 401
    assert client.delete("/api/v1/auth/me/avatar").status_code == 401
