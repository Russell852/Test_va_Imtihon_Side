"""Submissions, the judge queue (services/judging.py, without Docker: the worker's
sandbox is tested in judge/tests) and C++ problems inside exams."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.db.models import Submission
from app.services import judging
from tests.test_attempts import force_deadline_passed, make_question
from tests.test_exams import E_URL, exam_body, group, start, submit  # noqa: F401  (fixture)
from tests.test_problems import P_URL, make_problem  # noqa: F401  (fixture)

S_URL = "/api/v1/submissions"
SOURCE = "#include <iostream>\nint main() { int a, b; std::cin >> a >> b; std::cout << a + b; }\n"


def send(client, auth_headers, user, problem_id, attempt_id=None, source=SOURCE):
    body = {"source_code": source} | ({"attempt_id": attempt_id} if attempt_id else {})
    return client.post(f"{P_URL}/{problem_id}/submissions", json=body, headers=auth_headers(user))


def fake_judge(session, verdicts: list[str], compile_output=None) -> uuid.UUID:
    """What the worker does, with fixed per-test verdicts instead of the sandbox."""
    job = judging.claim_next(session)
    assert job is not None
    tests = [
        judging.TestOutcome(t.position, t.is_sample, v, 10, 2048) for t, v in zip(job.tests, verdicts, strict=False)
    ]
    overall = next((t.verdict for t in tests if t.verdict != "accepted"), "accepted")
    if compile_output is not None:
        overall, tests = "compile_error", []
    judging.finish(session, job, judging.Outcome(overall, tests, compile_output))
    return job.submission_id


# --- practice submissions ----------------------------------------------------------


def test_submit_is_queued(client, make_problem, student, auth_headers):
    problem = make_problem()
    res = send(client, auth_headers, student, problem["id"])
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["status"] == "queued" and data["verdict"] is None and data["results"] == []


def test_submit_requires_student_and_visible_problem(client, make_problem, teacher, student, auth_headers):
    problem = make_problem(visibility="private")
    assert client.post(f"{P_URL}/{problem['id']}/submissions", json={"source_code": SOURCE}).status_code == 401
    assert send(client, auth_headers, teacher, problem["id"]).status_code == 403
    assert send(client, auth_headers, student, problem["id"]).status_code == 404


def test_source_size_limit(client, make_problem, student, auth_headers):
    problem = make_problem()
    res = send(client, auth_headers, student, problem["id"], source="я" * 40000)  # 80 KB in UTF-8
    assert res.status_code == 400 and res.json()["code"] == "SOURCE_TOO_LARGE"


def test_one_active_submission_per_student(client, make_problem, student, other_student, auth_headers):
    problem = make_problem()
    assert send(client, auth_headers, student, problem["id"]).status_code == 201
    res = send(client, auth_headers, student, problem["id"])
    assert res.status_code == 409 and res.json()["code"] == "SUBMISSION_IN_PROGRESS"
    # Other students are not blocked.
    assert send(client, auth_headers, other_student, problem["id"]).status_code == 201


def test_judged_result_and_score(client, session, make_problem, student, auth_headers):
    problem = make_problem()
    sub_id = send(client, auth_headers, student, problem["id"]).json()["id"]
    fake_judge(session, ["accepted", "accepted", "wrong_answer"])
    data = client.get(f"{S_URL}/{sub_id}", headers=auth_headers(student)).json()
    assert data["status"] == "done" and data["verdict"] == "wrong_answer"
    assert (data["passed_count"], data["total_count"], data["score"], data["max_score"]) == (2, 3, 3, 6)
    assert [r["verdict"] for r in data["results"]] == ["accepted", "accepted", "wrong_answer"]
    # Hidden tests: number and verdict only.
    assert "SECRET" not in str(data)
    assert set(data["results"][2]) == {"position", "is_sample", "verdict", "time_ms", "memory_kb"}
    # A new submission is allowed now (decision 7: resubmit any number of times).
    assert send(client, auth_headers, student, problem["id"]).status_code == 201
    my = client.get(f"{P_URL}/{problem['id']}", headers=auth_headers(student)).json()["my"]
    assert my["submission_count"] == 2 and my["best_score"] == 3 and not my["solved"]


def test_compile_error_result(client, session, make_problem, student, auth_headers):
    problem = make_problem()
    sub_id = send(client, auth_headers, student, problem["id"]).json()["id"]
    fake_judge(session, [], compile_output="main.cpp:1: error: expected ';'")
    data = client.get(f"{S_URL}/{sub_id}", headers=auth_headers(student)).json()
    assert data["verdict"] == "compile_error" and "expected" in data["compile_output"] and data["score"] == 0


def test_queue_order_and_skip_locked(client, session, make_problem, student, other_student, auth_headers):
    problem = make_problem()
    first = send(client, auth_headers, student, problem["id"]).json()["id"]
    send(client, auth_headers, other_student, problem["id"])
    job = judging.claim_next(session)
    assert str(job.submission_id) == first
    assert [t.position for t in job.tests] == [1, 2, 3]
    assert session.get(Submission, job.submission_id).status == "running"


def test_cancel_queued_and_running(client, session, make_problem, student, auth_headers):
    problem = make_problem()
    sub_id = send(client, auth_headers, student, problem["id"]).json()["id"]
    res = client.post(f"{S_URL}/{sub_id}/cancel", headers=auth_headers(student))
    assert res.status_code == 200 and res.json()["verdict"] == "cancelled"
    assert client.post(f"{S_URL}/{sub_id}/cancel", headers=auth_headers(student)).status_code == 200

    # Running: the worker sees the cancel and its late result is dropped.
    sub_id = send(client, auth_headers, student, problem["id"]).json()["id"]
    job = judging.claim_next(session)
    assert not judging.is_cancelled(session, job.submission_id)
    client.post(f"{S_URL}/{sub_id}/cancel", headers=auth_headers(student))
    assert judging.is_cancelled(session, job.submission_id)
    assert not judging.finish(session, job, judging.Outcome("accepted", []))
    data = client.get(f"{S_URL}/{sub_id}", headers=auth_headers(student)).json()
    assert data["verdict"] == "cancelled" and data["score"] is None
    # Free to send a fixed version at once.
    assert send(client, auth_headers, student, problem["id"]).status_code == 201


def test_requeue_stuck(client, session, make_problem, student, auth_headers):
    problem = make_problem()
    send(client, auth_headers, student, problem["id"])
    job = judging.claim_next(session)
    sub = session.get(Submission, job.submission_id)
    sub.started_at = datetime.now(UTC) - timedelta(hours=1)
    session.add(sub)
    session.commit()
    assert judging.requeue_stuck(session) == 1
    session.refresh(sub)
    assert sub.status == "queued"


def test_who_can_read_submissions(
    client, make_problem, teacher, student, other_student, other_teacher, auth_headers
):
    problem = make_problem()
    sub_id = send(client, auth_headers, student, problem["id"]).json()["id"]
    assert client.get(f"{S_URL}/{sub_id}").status_code == 401
    assert client.get(f"{S_URL}/{sub_id}", headers=auth_headers(other_student)).status_code == 403
    assert client.get(f"{S_URL}/{sub_id}", headers=auth_headers(other_teacher)).status_code == 403
    assert client.post(f"{S_URL}/{sub_id}/cancel", headers=auth_headers(other_student)).status_code == 403
    assert client.get(f"{S_URL}/{sub_id}", headers=auth_headers(teacher)).status_code == 200
    assert client.get(f"{S_URL}/{uuid.uuid4()}", headers=auth_headers(student)).status_code == 404


def test_list_submissions(client, make_problem, teacher, student, other_student, other_teacher, auth_headers):
    problem = make_problem()
    send(client, auth_headers, student, problem["id"])
    send(client, auth_headers, other_student, problem["id"])
    url = f"{P_URL}/{problem['id']}/submissions"
    assert client.get(url, headers=auth_headers(student)).json()["total"] == 1
    assert client.get(url, headers=auth_headers(teacher)).json()["total"] == 2
    assert client.get(url, headers=auth_headers(other_teacher)).status_code == 403


def test_problem_with_submissions_cannot_be_deleted(client, make_problem, teacher, student, auth_headers):
    problem = make_problem()
    send(client, auth_headers, student, problem["id"])
    res = client.delete(f"{P_URL}/{problem['id']}", headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "PROBLEM_IN_USE"


# --- problems in exams ----------------------------------------------------------------


@pytest.fixture
def problem_exam(client, teacher, group, make_problem, auth_headers):  # noqa: F811
    """Open, published exam: 1 MCQ question (2 points) + 1 problem (10 points)."""
    problem = make_problem(visibility="private")
    question = make_question(client, auth_headers, teacher, "2 + 2 = ?", 2)
    h = auth_headers(teacher)
    exam = client.post(E_URL, json=exam_body(group["id"], starts=10, ends=70), headers=h).json()
    items = [{"question_id": question["id"]}, {"problem_id": problem["id"], "points": 10}]
    res = client.put(f"{E_URL}/{exam['id']}/items", json={"items": items}, headers=h)
    assert res.status_code == 200, res.text
    assert res.json()["items"][1]["problem"]["title"] == "A+B"
    res = client.put(f"{E_URL}/{exam['id']}", json=exam_body(group["id"], published=True), headers=h)
    assert res.status_code == 200, res.text
    return res.json(), problem, question


def test_exam_items_default_points_and_validation(client, teacher, other_teacher, group, make_problem, auth_headers):  # noqa: F811
    problem = make_problem()
    foreign = make_problem(user=other_teacher)
    h = auth_headers(teacher)
    exam = client.post(E_URL, json=exam_body(group["id"], starts=10, ends=70), headers=h).json()
    url = f"{E_URL}/{exam['id']}/items"
    res = client.put(url, json={"items": [{"problem_id": problem["id"]}]}, headers=h)
    assert res.status_code == 200 and res.json()["items"][0]["points"] == 6
    res = client.put(url, json={"items": [{"problem_id": foreign["id"]}]}, headers=h)
    assert res.status_code == 400 and res.json()["code"] == "INVALID_QUESTIONS"
    both = {"problem_id": problem["id"], "question_id": problem["id"]}
    assert client.put(url, json={"items": [both]}, headers=h).status_code == 422


def test_exam_attempt_shows_problem_without_hidden_tests(client, problem_exam, student, auth_headers):
    exam, problem, _ = problem_exam
    view = start(client, auth_headers, student, exam["id"]).json()
    assert len(view["questions"]) == 1 and len(view["problems"]) == 1
    live = view["problems"][0]
    assert live["id"] == problem["id"] and live["points"] == 10 and live["last_submission"] is None
    assert [s["position"] for s in live["samples"]] == [1]
    assert "SECRET" not in str(view)


def test_private_exam_problem_only_through_the_attempt(client, problem_exam, student, auth_headers):
    exam, problem, _ = problem_exam
    assert client.get(f"{P_URL}/{problem['id']}", headers=auth_headers(student)).status_code == 404
    assert send(client, auth_headers, student, problem["id"]).status_code == 404
    attempt = start(client, auth_headers, student, exam["id"]).json()
    assert send(client, auth_headers, student, problem["id"], attempt["id"]).status_code == 201


def test_exam_score_uses_best_submission(client, session, problem_exam, student, auth_headers):
    exam, problem, question = problem_exam
    attempt = start(client, auth_headers, student, exam["id"]).json()
    send(client, auth_headers, student, problem["id"], attempt["id"])
    fake_judge(session, ["accepted", "accepted", "wrong_answer"])  # 3 / 6 -> 5 of 10
    send(client, auth_headers, student, problem["id"], attempt["id"])
    fake_judge(session, ["accepted", "wrong_answer", "wrong_answer"])  # 1 / 6, worse
    view = client.get(f"/api/v1/attempts/{attempt['id']}", headers=auth_headers(student)).json()
    live = view["problems"][0]
    assert live["submission_count"] == 2 and live["best_score"] == 3 and live["last_submission"]["score"] == 1
    result = submit(client, auth_headers, student, attempt["id"]).json()
    assert (result["score"], result["max_score"]) == (5, 12)
    assert result["problems"][0]["earned"] == 5 and result["pending_submissions"] == 0


def test_no_submissions_after_submit_or_deadline(client, session, problem_exam, student, auth_headers):
    exam, problem, _ = problem_exam
    attempt = start(client, auth_headers, student, exam["id"]).json()
    force_deadline_passed(session, attempt["id"])
    res = send(client, auth_headers, student, problem["id"], attempt["id"])
    assert res.status_code == 409 and res.json()["code"] == "ATTEMPT_EXPIRED"
    res = send(client, auth_headers, student, problem["id"], attempt["id"])
    assert res.status_code == 409 and res.json()["code"] == "ATTEMPT_FINISHED"


def test_late_verdict_regrades_finished_attempt(client, session, problem_exam, teacher, student, auth_headers):
    """Decision 6: sent before the end, judged after it -> still counted."""
    exam, problem, _ = problem_exam
    attempt = start(client, auth_headers, student, exam["id"]).json()
    send(client, auth_headers, student, problem["id"], attempt["id"])
    result = submit(client, auth_headers, student, attempt["id"]).json()
    assert result["score"] == 0 and result["pending_submissions"] == 1 and result["problems"][0]["pending"]
    fake_judge(session, ["accepted", "accepted", "accepted"])
    result = client.get(f"/api/v1/attempts/{attempt['id']}/result", headers=auth_headers(student)).json()
    assert result["score"] == 10 and result["pending_submissions"] == 0
    rows = client.get(f"{E_URL}/{exam['id']}/results", headers=auth_headers(teacher)).json()["items"]
    assert rows[0]["score"] == 10 and rows[0]["max_score"] == 12


def test_other_students_attempt_is_403(client, problem_exam, student, other_student, group, auth_headers):  # noqa: F811
    exam, problem, _ = problem_exam
    attempt = start(client, auth_headers, student, exam["id"]).json()
    res = send(client, auth_headers, other_student, problem["id"], attempt["id"])
    assert res.status_code == 403


def test_problem_in_exam_cannot_be_deleted(client, problem_exam, teacher, auth_headers):
    _, problem, _ = problem_exam
    res = client.delete(f"{P_URL}/{problem['id']}", headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "PROBLEM_IN_USE"


def test_tests_locked_while_exam_runs(client, problem_exam, teacher, auth_headers):
    _, problem, _ = problem_exam
    res = client.put(f"{P_URL}/{problem['id']}/test-cases", json={"test_cases": []}, headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "EXAM_LOCKED"
