import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.db.models import Attempt, Exam
from tests.test_attempts import answer, correct_option, force_deadline_passed, make_question, wrong_option

E_URL = "/api/v1/exams"
A_URL = "/api/v1/attempts"


def iso(dt: datetime) -> str:
    return dt.isoformat()


@pytest.fixture
def group(client, teacher, student, auth_headers):
    """Teacher's group with `student` as a member."""
    g = client.post("/api/v1/groups", json={"name": "K-101"}, headers=auth_headers(teacher)).json()
    res = client.post("/api/v1/groups/join", json={"invite_code": g["invite_code"]}, headers=auth_headers(student))
    assert res.status_code == 200, res.text
    return g


def exam_body(group_id, *, starts=-5, ends=60, duration=30, published=False, **extra):
    """starts/ends in minutes from now."""
    at = datetime.now(UTC)
    return {
        "title": "Oraliq nazorat",
        "group_id": group_id,
        "starts_at": iso(at + timedelta(minutes=starts)),
        "ends_at": iso(at + timedelta(minutes=ends)),
        "duration_minutes": duration,
        "is_published": published,
        **extra,
    }


@pytest.fixture
def make_exam(client, teacher, group, auth_headers):
    """Factory: a published exam for `group` (open now by default). Returns (exam, questions)."""

    def make(points=(1, 2), starts=-5, ends=60, duration=30, item_points=None):
        questions = [make_question(client, auth_headers, teacher, f"Imtihon savol {i}", p) for i, p in enumerate(points)]
        # Create in the future so it is not locked while we set items, then move the window.
        body = exam_body(group["id"], starts=10, ends=70, duration=duration)
        res = client.post(E_URL, json=body, headers=auth_headers(teacher))
        assert res.status_code == 201, res.text
        exam = res.json()
        items = [
            {"question_id": q["id"], "points": item_points[i] if item_points else None} for i, q in enumerate(questions)
        ]
        res = client.put(f"{E_URL}/{exam['id']}/items", json={"items": items}, headers=auth_headers(teacher))
        assert res.status_code == 200, res.text
        body = exam_body(group["id"], starts=starts, ends=ends, duration=duration, published=True)
        res = client.put(f"{E_URL}/{exam['id']}", json=body, headers=auth_headers(teacher))
        assert res.status_code == 200, res.text
        return res.json(), questions

    return make


def start(client, auth_headers, user, exam_id):
    return client.post(f"{E_URL}/{exam_id}/attempts", headers=auth_headers(user))


def submit(client, auth_headers, user, attempt_id):
    return client.post(f"{A_URL}/{attempt_id}/submit", headers=auth_headers(user))


def set_window(session, exam_id, *, starts=None, ends=None):
    exam = session.get(Exam, uuid.UUID(exam_id))
    at = datetime.now(UTC)
    if starts is not None:
        exam.starts_at = at + timedelta(minutes=starts)
    if ends is not None:
        exam.ends_at = at + timedelta(minutes=ends)
    session.add(exam)
    session.commit()


def no_is_correct(data) -> bool:
    text = str(data)
    return "'is_correct': True" not in text and "'is_correct': False" not in text


# --- teacher CRUD -----------------------------------------------------------------


def test_create_exam(client, teacher, group, auth_headers):
    res = client.post(E_URL, json=exam_body(group["id"], starts=10), headers=auth_headers(teacher))
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["status"] == "scheduled" and data["items"] == [] and data["group_name"] == "K-101"


def test_create_exam_requires_token_and_teacher(client, student, group, auth_headers):
    assert client.post(E_URL, json=exam_body(group["id"])).status_code == 401
    res = client.post(E_URL, json=exam_body(group["id"]), headers=auth_headers(student))
    assert res.status_code == 403


def test_create_exam_for_foreign_group(client, other_teacher, group, auth_headers):
    res = client.post(E_URL, json=exam_body(group["id"]), headers=auth_headers(other_teacher))
    assert res.status_code == 400 and res.json()["code"] == "INVALID_GROUP"


def test_create_exam_bad_window(client, teacher, group, auth_headers):
    res = client.post(E_URL, json=exam_body(group["id"], starts=30, ends=10), headers=auth_headers(teacher))
    assert res.status_code == 422


def test_publish_empty_exam(client, teacher, group, auth_headers):
    exam = client.post(E_URL, json=exam_body(group["id"], starts=10), headers=auth_headers(teacher)).json()
    res = client.put(
        f"{E_URL}/{exam['id']}", json=exam_body(group["id"], starts=10, published=True), headers=auth_headers(teacher)
    )
    assert res.status_code == 409 and res.json()["code"] == "EXAM_EMPTY"


def test_item_points_override(make_exam):
    exam, _ = make_exam(points=(1, 2), item_points=[5, None])
    assert [i["points"] for i in exam["items"]] == [5, 2]
    assert exam["total_points"] == 7


def test_other_teacher_cannot_touch_exam(client, make_exam, other_teacher, group, auth_headers):
    exam, _ = make_exam()
    h = auth_headers(other_teacher)
    assert client.get(f"{E_URL}/{exam['id']}", headers=h).status_code == 403
    assert client.put(f"{E_URL}/{exam['id']}", json=exam_body(group["id"]), headers=h).status_code == 403
    assert client.put(f"{E_URL}/{exam['id']}/items", json={"items": []}, headers=h).status_code == 403
    assert client.delete(f"{E_URL}/{exam['id']}", headers=h).status_code == 403
    assert client.get(f"{E_URL}/{exam['id']}/results", headers=h).status_code == 403


def test_unknown_exam_404(client, teacher, auth_headers):
    assert client.get(f"{E_URL}/{uuid.uuid4()}", headers=auth_headers(teacher)).status_code == 404


def test_started_exam_is_locked(client, make_exam, teacher, group, auth_headers):
    exam, questions = make_exam()
    h = auth_headers(teacher)
    res = client.put(f"{E_URL}/{exam['id']}/items", json={"items": []}, headers=h)
    assert res.status_code == 409 and res.json()["code"] == "EXAM_LOCKED"
    moved = {**exam_body(group["id"], published=True), "starts_at": exam["starts_at"], "duration_minutes": 45}
    res = client.put(f"{E_URL}/{exam['id']}", json=moved, headers=h)
    assert res.status_code == 409 and res.json()["code"] == "EXAM_LOCKED"
    # Title and pass mark may still change.
    same = {
        "title": "Yangi nom",
        "group_id": group["id"],
        "starts_at": exam["starts_at"],
        "ends_at": exam["ends_at"],
        "duration_minutes": exam["duration_minutes"],
        "pass_percent": 50,
        "shuffle": exam["shuffle"],
        "is_published": True,
    }
    res = client.put(f"{E_URL}/{exam['id']}", json=same, headers=h)
    assert res.status_code == 200 and res.json()["title"] == "Yangi nom"


def test_question_in_exam_cannot_be_deleted(client, make_exam, teacher, auth_headers):
    _, questions = make_exam()
    res = client.delete(f"/api/v1/questions/{questions[0]['id']}", headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "QUESTION_IN_USE"


def test_delete_exam_with_attempts_refused(client, make_exam, teacher, student, auth_headers):
    exam, _ = make_exam()
    start(client, auth_headers, student, exam["id"])
    res = client.delete(f"{E_URL}/{exam['id']}", headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "EXAM_HAS_ATTEMPTS"


def test_delete_draft_exam(client, teacher, group, auth_headers):
    exam = client.post(E_URL, json=exam_body(group["id"], starts=10), headers=auth_headers(teacher)).json()
    assert client.delete(f"{E_URL}/{exam['id']}", headers=auth_headers(teacher)).status_code == 204


# --- student visibility --------------------------------------------------------


def test_student_lists_only_published_exams_of_own_groups(
    client, make_exam, teacher, group, student, other_student, auth_headers
):
    exam, _ = make_exam()
    client.post(E_URL, json=exam_body(group["id"], starts=10), headers=auth_headers(teacher))  # draft
    data = client.get(E_URL, headers=auth_headers(student)).json()
    assert [e["id"] for e in data["items"]] == [exam["id"]]
    mine = data["items"][0]
    assert mine["status"] == "open" and mine["my"]["attempts_used"] == 0 and mine["my"]["attempts_allowed"] == 1
    assert "items" not in mine
    assert client.get(E_URL, headers=auth_headers(other_student)).json()["total"] == 0


def test_student_get_exam_has_no_questions(client, make_exam, student, auth_headers):
    exam, _ = make_exam()
    data = client.get(f"{E_URL}/{exam['id']}", headers=auth_headers(student)).json()
    assert "items" not in data and data["my"] is not None


# --- start / resume ----------------------------------------------------------------


def test_start_by_non_member_is_403(client, make_exam, other_student, auth_headers):
    exam, _ = make_exam()
    res = start(client, auth_headers, other_student, exam["id"])
    assert res.status_code == 403


def test_start_requires_student(client, make_exam, teacher, auth_headers):
    exam, _ = make_exam()
    assert start(client, auth_headers, teacher, exam["id"]).status_code == 403


def test_start_before_window_is_409(client, session, make_exam, student, auth_headers):
    exam, _ = make_exam()
    set_window(session, exam["id"], starts=10, ends=70)
    res = start(client, auth_headers, student, exam["id"])
    assert res.status_code == 409 and res.json()["code"] == "EXAM_NOT_OPEN"


def test_start_after_window_is_409(client, session, make_exam, student, auth_headers):
    exam, _ = make_exam()
    set_window(session, exam["id"], starts=-60, ends=-1)
    res = start(client, auth_headers, student, exam["id"])
    assert res.status_code == 409 and res.json()["code"] == "EXAM_NOT_OPEN"


def test_start_returns_questions_without_answers(client, make_exam, student, auth_headers):
    exam, questions = make_exam(points=(1, 2, 3))
    res = start(client, auth_headers, student, exam["id"])
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["exam_id"] == exam["id"] and data["test_id"] is None and data["title"] == exam["title"]
    assert sorted(q["id"] for q in data["questions"]) == sorted(q["id"] for q in questions)
    assert no_is_correct(data) and "explanation" not in str(data)
    assert 29 * 60 <= data["remaining_seconds"] <= 30 * 60


def test_deadline_capped_by_exam_end(client, session, make_exam, student, auth_headers):
    exam, _ = make_exam(duration=60)
    set_window(session, exam["id"], ends=10)
    data = start(client, auth_headers, student, exam["id"]).json()
    assert data["remaining_seconds"] <= 10 * 60


def test_second_start_resumes_same_attempt(client, make_exam, student, auth_headers):
    exam, _ = make_exam()
    first = start(client, auth_headers, student, exam["id"]).json()
    second = start(client, auth_headers, student, exam["id"]).json()
    assert first["id"] == second["id"]
    assert [q["id"] for q in first["questions"]] == [q["id"] for q in second["questions"]]


def test_after_submit_new_start_refused_until_extra_granted(client, make_exam, teacher, student, auth_headers):
    exam, _ = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    submit(client, auth_headers, student, attempt["id"])
    res = start(client, auth_headers, student, exam["id"])
    assert res.status_code == 409 and res.json()["code"] == "NO_ATTEMPTS_LEFT"

    res = client.post(
        f"{E_URL}/{exam['id']}/extra-attempts",
        json={"user_id": student.id.hex, "extra_count": 1},
        headers=auth_headers(teacher),
    )
    assert res.status_code == 200 and res.json()["attempts_allowed"] == 2
    res = start(client, auth_headers, student, exam["id"])
    assert res.status_code == 200 and res.json()["attempt_no"] == 2


def test_extra_attempts_owner_only_and_members_only(client, make_exam, other_teacher, other_student, auth_headers, teacher):
    exam, _ = make_exam()
    res = client.post(
        f"{E_URL}/{exam['id']}/extra-attempts",
        json={"user_id": other_student.id.hex, "extra_count": 1},
        headers=auth_headers(other_teacher),
    )
    assert res.status_code == 403
    res = client.post(
        f"{E_URL}/{exam['id']}/extra-attempts",
        json={"user_id": other_student.id.hex, "extra_count": 1},
        headers=auth_headers(teacher),
    )
    assert res.status_code == 400 and res.json()["code"] == "INVALID_STUDENT"


# --- answers, deadline, grading, visibility -------------------------------------------


def test_answer_after_deadline_rejected_and_not_scored(client, session, make_exam, student, auth_headers):
    exam, questions = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    force_deadline_passed(session, attempt["id"])
    res = answer(client, auth_headers, student, attempt["id"], questions[0]["id"], correct_option(questions[0]))
    assert res.status_code == 409 and res.json()["code"] == "ATTEMPT_EXPIRED"
    result = client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(student)).json()
    assert result["status"] == "expired" and result["score"] == 0


def test_grading_uses_exam_points_and_hides_answers_until_end(client, session, make_exam, student, auth_headers):
    exam, questions = make_exam(points=(1, 1), item_points=[3, 2])
    attempt = start(client, auth_headers, student, exam["id"]).json()
    answer(client, auth_headers, student, attempt["id"], questions[0]["id"], correct_option(questions[0]))
    answer(client, auth_headers, student, attempt["id"], questions[1]["id"], wrong_option(questions[1]))
    res = submit(client, auth_headers, student, attempt["id"])
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["score"] == 3 and data["max_score"] == 5 and data["percent"] == 60 and data["passed"] is True
    assert data["answers_hidden"] is True and no_is_correct(data)
    assert all(q["explanation"] is None for q in data["questions"])
    # Same via GET result while the exam is still open.
    data = client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(student)).json()
    assert data["answers_hidden"] is True and no_is_correct(data)

    set_window(session, exam["id"], starts=-60, ends=-1)
    data = client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(student)).json()
    assert data["answers_hidden"] is False
    assert any(o["is_correct"] for q in data["questions"] for o in q["options"])


def test_owner_teacher_sees_answers_during_exam(client, make_exam, teacher, student, auth_headers):
    exam, _ = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    submit(client, auth_headers, student, attempt["id"])
    data = client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(teacher)).json()
    assert data["answers_hidden"] is False


def test_other_teacher_cannot_read_exam_attempt(client, make_exam, other_teacher, student, auth_headers):
    exam, _ = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    submit(client, auth_headers, student, attempt["id"])
    assert client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(other_teacher)).status_code == 403


def test_other_student_cannot_read_or_write_exam_attempt(
    client, make_exam, group, student, other_student, auth_headers
):
    exam, questions = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    h = auth_headers(other_student)
    assert client.get(f"{A_URL}/{attempt['id']}", headers=h).status_code == 403
    res = answer(client, auth_headers, other_student, attempt["id"], questions[0]["id"], correct_option(questions[0]))
    assert res.status_code == 403
    assert client.post(f"{A_URL}/{attempt['id']}/events", json={"kind": "copy"}, headers=h).status_code == 403


def test_best_attempt_is_the_result(client, make_exam, teacher, student, auth_headers):
    exam, questions = make_exam(points=(1, 1))
    client.post(
        f"{E_URL}/{exam['id']}/extra-attempts",
        json={"user_id": student.id.hex, "extra_count": 1},
        headers=auth_headers(teacher),
    )
    first = start(client, auth_headers, student, exam["id"]).json()
    for q in questions:
        answer(client, auth_headers, student, first["id"], q["id"], correct_option(q))
    submit(client, auth_headers, student, first["id"])
    second = start(client, auth_headers, student, exam["id"]).json()
    submit(client, auth_headers, student, second["id"])

    rows = client.get(f"{E_URL}/{exam['id']}/results", headers=auth_headers(teacher)).json()["items"]
    row = next(r for r in rows if r["student_id"] == str(student.id))
    assert row["best_attempt_id"] == first["id"] and row["percent"] == 100 and row["attempts_used"] == 2
    mine = client.get(f"{E_URL}/{exam['id']}", headers=auth_headers(student)).json()["my"]
    assert mine["best_percent"] == 100 and mine["passed"] is True


def test_results_list_members_who_did_not_write(client, make_exam, teacher, student, auth_headers):
    exam, _ = make_exam()
    rows = client.get(f"{E_URL}/{exam['id']}/results", headers=auth_headers(teacher)).json()["items"]
    assert len(rows) == 1 and rows[0]["attempts_used"] == 0 and rows[0]["percent"] is None


def test_my_attempts_filter_by_exam(client, make_exam, student, auth_headers):
    exam, _ = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    data = client.get(f"{A_URL}?exam_id={exam['id']}", headers=auth_headers(student)).json()
    assert data["total"] == 1 and data["items"][0]["id"] == attempt["id"] and data["items"][0]["title"] == exam["title"]


# --- anti-cheat events -------------------------------------------------------------


def test_events_recorded_and_shown_to_teacher(client, make_exam, teacher, student, auth_headers):
    exam, _ = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    for kind in ("tab_hidden", "tab_hidden", "paste"):
        res = client.post(
            f"{A_URL}/{attempt['id']}/events",
            json={"kind": kind, "client_at": iso(datetime.now(UTC))},
            headers=auth_headers(student),
        )
        assert res.status_code == 204, res.text
    rows = client.get(f"{E_URL}/{exam['id']}/results", headers=auth_headers(teacher)).json()["items"]
    assert rows[0]["event_count"] == 3 and rows[0]["in_progress"] is True
    detail = client.get(f"{E_URL}/{exam['id']}/results/{student.id}", headers=auth_headers(teacher)).json()
    assert detail["attempts"][0]["events_by_kind"] == {"tab_hidden": 2, "paste": 1}
    assert [e["kind"] for e in detail["events"]] == ["tab_hidden", "tab_hidden", "paste"]


def test_event_unknown_kind_is_422(client, make_exam, student, auth_headers):
    exam, _ = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    res = client.post(f"{A_URL}/{attempt['id']}/events", json={"kind": "hack"}, headers=auth_headers(student))
    assert res.status_code == 422


def test_events_rate_limited(client, make_exam, student, auth_headers):
    exam, _ = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    codes = [
        client.post(f"{A_URL}/{attempt['id']}/events", json={"kind": "window_blur"}, headers=auth_headers(student)).status_code
        for _ in range(31)
    ]
    assert codes[:30] == [204] * 30 and codes[30] == 429


def test_events_refused_after_submit(client, make_exam, student, auth_headers):
    exam, _ = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    submit(client, auth_headers, student, attempt["id"])
    res = client.post(f"{A_URL}/{attempt['id']}/events", json={"kind": "copy"}, headers=auth_headers(student))
    assert res.status_code == 409


def test_student_result_detail_other_teacher_403(client, make_exam, other_teacher, student, auth_headers):
    exam, _ = make_exam()
    res = client.get(f"{E_URL}/{exam['id']}/results/{student.id}", headers=auth_headers(other_teacher))
    assert res.status_code == 403


def test_sweep_closes_overdue_exam_attempts(client, session, make_exam, student, auth_headers):
    from app.services.attempts import expire_all_overdue

    exam, _ = make_exam()
    attempt = start(client, auth_headers, student, exam["id"]).json()
    force_deadline_passed(session, attempt["id"])
    expire_all_overdue(session)
    session.expire_all()
    assert session.get(Attempt, uuid.UUID(attempt["id"])).status == "expired"
