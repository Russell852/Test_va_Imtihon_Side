import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlmodel import select

from app.db.models import Attempt

T_URL = "/api/v1/tests"
A_URL = "/api/v1/attempts"


def make_question(client, auth_headers, teacher, text, points=1, correct=0):
    options = [{"text": f"{text} v{i}", "is_correct": i == correct} for i in range(3)]
    res = client.post(
        "/api/v1/questions",
        json={"text": text, "points": points, "explanation": f"{text} izoh", "options": options},
        headers=auth_headers(teacher),
    )
    assert res.status_code == 201, res.text
    return res.json()


@pytest.fixture
def make_published(client, teacher, auth_headers):
    """Factory: a published public test with given question points. Returns (test, questions)."""

    def make(points=(1, 2, 3), duration=30, visibility="public", group_id=None):
        questions = [make_question(client, auth_headers, teacher, f"Savol {i}", p) for i, p in enumerate(points)]
        body = {"title": "Amaliy", "duration_minutes": duration, "visibility": visibility, "group_id": group_id}
        test = client.post(T_URL, json=body, headers=auth_headers(teacher)).json()
        res = client.put(
            f"{T_URL}/{test['id']}/questions",
            json={"question_ids": [q["id"] for q in questions]},
            headers=auth_headers(teacher),
        )
        assert res.status_code == 200, res.text
        res = client.put(f"{T_URL}/{test['id']}", json={**body, "is_published": True}, headers=auth_headers(teacher))
        assert res.status_code == 200, res.text
        return res.json(), questions

    return make


def start(client, auth_headers, student, test_id):
    return client.post(f"{T_URL}/{test_id}/attempts", headers=auth_headers(student))


def answer(client, auth_headers, student, attempt_id, question_id, option_id):
    return client.put(
        f"{A_URL}/{attempt_id}/answers/{question_id}", json={"option_id": option_id}, headers=auth_headers(student)
    )


def correct_option(question):
    return next(o["id"] for o in question["options"] if o["is_correct"])


def wrong_option(question):
    return next(o["id"] for o in question["options"] if not o["is_correct"])


def force_deadline_passed(session, attempt_id):
    attempt = session.get(Attempt, uuid.UUID(attempt_id))
    attempt.deadline_at = datetime.now(UTC) - timedelta(seconds=1)
    session.add(attempt)
    session.commit()


# --- start / resume -------------------------------------------------------------


def test_start_returns_shuffled_questions_without_answers(client, make_published, student, auth_headers):
    test, questions = make_published()
    res = start(client, auth_headers, student, test["id"])
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["status"] == "in_progress" and data["attempt_no"] == 1
    assert sorted(q["id"] for q in data["questions"]) == sorted(q["id"] for q in questions)
    assert 29 * 60 <= data["remaining_seconds"] <= 30 * 60
    assert data["answers"] == {}
    # never leak the key while the attempt runs
    assert "is_correct" not in res.text and "izoh" not in res.text


def test_untimed_test_has_no_deadline(client, make_published, student, auth_headers):
    test, _ = make_published(duration=None)
    data = start(client, auth_headers, student, test["id"]).json()
    assert data["deadline_at"] is None and data["remaining_seconds"] is None


def test_second_start_resumes_same_attempt_in_same_order(client, make_published, student, auth_headers):
    test, _ = make_published()
    first = start(client, auth_headers, student, test["id"]).json()
    again = start(client, auth_headers, student, test["id"]).json()
    assert again["id"] == first["id"]
    assert again["questions"] == first["questions"]  # same question and option order
    reread = client.get(f"{A_URL}/{first['id']}", headers=auth_headers(student)).json()
    assert reread["questions"] == first["questions"]


def test_after_submit_a_new_practice_attempt_starts(client, make_published, student, auth_headers):
    test, _ = make_published()
    first = start(client, auth_headers, student, test["id"]).json()
    client.post(f"{A_URL}/{first['id']}/submit", headers=auth_headers(student))
    second = start(client, auth_headers, student, test["id"]).json()
    assert second["id"] != first["id"] and second["attempt_no"] == 2


def test_start_hidden_test_is_404(client, make_published, student, teacher, auth_headers):
    group = client.post("/api/v1/groups", json={"name": "G"}, headers=auth_headers(teacher)).json()
    test, _ = make_published(visibility="group", group_id=group["id"])
    assert start(client, auth_headers, student, test["id"]).status_code == 404  # not a member
    assert start(client, auth_headers, student, uuid.uuid4()).status_code == 404


def test_start_group_member_ok(client, make_published, student, teacher, auth_headers):
    group = client.post("/api/v1/groups", json={"name": "G"}, headers=auth_headers(teacher)).json()
    client.post("/api/v1/groups/join", json={"invite_code": group["invite_code"]}, headers=auth_headers(student))
    test, _ = make_published(visibility="group", group_id=group["id"])
    assert start(client, auth_headers, student, test["id"]).status_code == 200


def test_start_requires_student(client, make_published, teacher, auth_headers):
    test, _ = make_published()
    assert client.post(f"{T_URL}/{test['id']}/attempts").status_code == 401
    assert start(client, auth_headers, teacher, test["id"]).status_code == 403


# --- answers --------------------------------------------------------------------


def test_answer_autosave_last_write_wins_and_clear(client, make_published, student, auth_headers):
    test, questions = make_published()
    attempt = start(client, auth_headers, student, test["id"]).json()
    q = questions[0]
    assert answer(client, auth_headers, student, attempt["id"], q["id"], wrong_option(q)).status_code == 200
    res = answer(client, auth_headers, student, attempt["id"], q["id"], correct_option(q))
    assert res.status_code == 200 and "server_now" in res.json()
    data = client.get(f"{A_URL}/{attempt['id']}", headers=auth_headers(student)).json()
    assert data["answers"] == {q["id"]: correct_option(q)}
    answer(client, auth_headers, student, attempt["id"], q["id"], None)
    data = client.get(f"{A_URL}/{attempt['id']}", headers=auth_headers(student)).json()
    assert data["answers"] == {}


def test_answer_with_foreign_option_or_question(client, make_published, student, teacher, auth_headers):
    test, questions = make_published()
    attempt = start(client, auth_headers, student, test["id"]).json()
    q0, q1 = questions[0], questions[1]
    res = answer(client, auth_headers, student, attempt["id"], q0["id"], correct_option(q1))
    assert res.status_code == 400 and res.json()["code"] == "INVALID_ANSWER"
    other = make_question(client, auth_headers, teacher, "Begona")
    res = answer(client, auth_headers, student, attempt["id"], other["id"], correct_option(other))
    assert res.status_code == 400 and res.json()["code"] == "INVALID_ANSWER"


def test_other_student_cannot_read_or_write(client, make_published, student, other_student, auth_headers):
    test, questions = make_published()
    attempt = start(client, auth_headers, student, test["id"]).json()
    q = questions[0]
    assert client.get(f"{A_URL}/{attempt['id']}", headers=auth_headers(other_student)).status_code == 403
    assert answer(client, auth_headers, other_student, attempt["id"], q["id"], correct_option(q)).status_code == 403
    assert client.post(f"{A_URL}/{attempt['id']}/submit", headers=auth_headers(other_student)).status_code == 403
    assert client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(other_student)).status_code == 403
    assert client.get(f"{A_URL}/{uuid.uuid4()}", headers=auth_headers(student)).status_code == 404


# --- submit and grading ---------------------------------------------------------


def test_submit_grades_by_points_and_is_idempotent(client, make_published, student, auth_headers):
    test, questions = make_published(points=(1, 2, 3))
    attempt = start(client, auth_headers, student, test["id"]).json()
    answer(client, auth_headers, student, attempt["id"], questions[0]["id"], correct_option(questions[0]))
    answer(client, auth_headers, student, attempt["id"], questions[1]["id"], wrong_option(questions[1]))
    answer(client, auth_headers, student, attempt["id"], questions[2]["id"], correct_option(questions[2]))
    res = client.post(f"{A_URL}/{attempt['id']}/submit", headers=auth_headers(student))
    assert res.status_code == 200
    result = res.json()
    assert (result["status"], result["score"], result["max_score"], result["percent"]) == ("submitted", 4, 6, 67)
    by_id = {q["id"]: q for q in result["questions"]}
    assert by_id[questions[1]["id"]]["is_correct"] is False
    assert by_id[questions[1]["id"]]["explanation"] == "Savol 1 izoh"
    assert any(o["is_correct"] for o in by_id[questions[1]["id"]]["options"])
    again = client.post(f"{A_URL}/{attempt['id']}/submit", headers=auth_headers(student)).json()
    assert again == result
    # no more writes after submit
    res = answer(client, auth_headers, student, attempt["id"], questions[1]["id"], correct_option(questions[1]))
    assert res.status_code == 409 and res.json()["code"] == "ATTEMPT_FINISHED"


def test_result_only_after_finish(client, make_published, student, auth_headers):
    test, _ = make_published()
    attempt = start(client, auth_headers, student, test["id"]).json()
    res = client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(student))
    assert res.status_code == 409 and res.json()["code"] == "RESULT_NOT_READY"
    client.post(f"{A_URL}/{attempt['id']}/submit", headers=auth_headers(student))
    res = client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(student))
    assert res.status_code == 200 and res.json()["score"] == 0


def test_answer_after_deadline_rejected_and_not_scored(client, session, make_published, student, auth_headers):
    test, questions = make_published(points=(1, 1))
    attempt = start(client, auth_headers, student, test["id"]).json()
    q0, q1 = questions
    answer(client, auth_headers, student, attempt["id"], q0["id"], correct_option(q0))
    force_deadline_passed(session, attempt["id"])
    res = answer(client, auth_headers, student, attempt["id"], q1["id"], correct_option(q1))
    assert res.status_code == 409 and res.json()["code"] == "ATTEMPT_EXPIRED"
    result = client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(student)).json()
    assert (result["status"], result["score"], result["max_score"]) == ("expired", 1, 2)


def test_overdue_attempt_closes_on_read_and_start_makes_new(client, session, make_published, student, auth_headers):
    test, _ = make_published()
    attempt = start(client, auth_headers, student, test["id"]).json()
    force_deadline_passed(session, attempt["id"])
    data = client.get(f"{A_URL}/{attempt['id']}", headers=auth_headers(student)).json()
    assert data["status"] == "expired" and data["remaining_seconds"] == 0
    new = start(client, auth_headers, student, test["id"]).json()
    assert new["id"] != attempt["id"] and new["status"] == "in_progress"


def test_overdue_submit_is_expired(client, session, make_published, student, auth_headers):
    test, _ = make_published()
    attempt = start(client, auth_headers, student, test["id"]).json()
    force_deadline_passed(session, attempt["id"])
    result = client.post(f"{A_URL}/{attempt['id']}/submit", headers=auth_headers(student)).json()
    assert result["status"] == "expired"
    row = session.exec(select(Attempt).where(Attempt.id == uuid.UUID(attempt["id"]))).one()
    assert row.submitted_at == row.deadline_at


def test_test_edits_do_not_change_running_attempt(client, make_published, teacher, student, auth_headers):
    test, questions = make_published()
    attempt = start(client, auth_headers, student, test["id"]).json()
    client.put(
        f"{T_URL}/{test['id']}/questions", json={"question_ids": [questions[0]["id"]]}, headers=auth_headers(teacher)
    )
    data = client.get(f"{A_URL}/{attempt['id']}", headers=auth_headers(student)).json()
    assert len(data["questions"]) == 3


# --- questions used in attempts -------------------------------------------------


def test_question_seen_by_student_is_locked(client, make_published, teacher, student, auth_headers):
    test, questions = make_published()
    start(client, auth_headers, student, test["id"])
    q = questions[0]
    body = {"text": "Yangi", "options": [{"text": "A", "is_correct": True}, {"text": "B"}]}
    res = client.put(f"/api/v1/questions/{q['id']}", json=body, headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "QUESTION_IN_USE"
    assert client.post(f"/api/v1/questions/{q['id']}/copy", headers=auth_headers(teacher)).status_code == 201


# --- lists ----------------------------------------------------------------------


def test_my_attempts_history(client, make_published, student, other_student, auth_headers):
    test, _ = make_published()
    attempt = start(client, auth_headers, student, test["id"]).json()
    client.post(f"{A_URL}/{attempt['id']}/submit", headers=auth_headers(student))
    start(client, auth_headers, student, test["id"])
    data = client.get(f"{A_URL}?test_id={test['id']}", headers=auth_headers(student)).json()
    assert data["total"] == 2 and [a["attempt_no"] for a in data["items"]] == [2, 1]
    assert data["items"][1]["percent"] == 0 and data["items"][0]["score"] is None
    assert client.get(A_URL, headers=auth_headers(other_student)).json()["total"] == 0
    assert client.get(A_URL).status_code == 401


def test_teacher_sees_results_of_own_test(
    client, make_published, teacher, other_teacher, student, auth_headers
):
    test, questions = make_published(points=(1, 1, 1))
    attempt = start(client, auth_headers, student, test["id"]).json()
    answer(client, auth_headers, student, attempt["id"], questions[0]["id"], correct_option(questions[0]))
    client.post(f"{A_URL}/{attempt['id']}/submit", headers=auth_headers(student))
    data = client.get(f"{T_URL}/{test['id']}/results", headers=auth_headers(teacher)).json()
    assert data["total"] == 1
    row = data["items"][0]
    assert (row["student_name"], row["score"], row["percent"]) == (student.full_name, 1, 33)
    detail = client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(teacher))
    assert detail.status_code == 200 and detail.json()["student_name"] == student.full_name
    # another teacher: no access
    assert client.get(f"{T_URL}/{test['id']}/results", headers=auth_headers(other_teacher)).status_code == 403
    assert client.get(f"{A_URL}/{attempt['id']}/result", headers=auth_headers(other_teacher)).status_code == 403
    assert client.get(f"{T_URL}/{test['id']}/results", headers=auth_headers(student)).status_code == 403


def test_deleting_test_removes_attempts(client, session, make_published, teacher, student, auth_headers):
    test, _ = make_published()
    attempt = start(client, auth_headers, student, test["id"]).json()
    assert client.delete(f"{T_URL}/{test['id']}", headers=auth_headers(teacher)).status_code == 204
    session.expire_all()
    assert session.get(Attempt, uuid.UUID(attempt["id"])) is None
