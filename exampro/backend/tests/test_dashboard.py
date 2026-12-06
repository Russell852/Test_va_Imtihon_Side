"""Dashboards, results history and group analytics (routers/dashboard.py)."""

import uuid
from datetime import timedelta

from sqlmodel import select

from app.db.models import Attempt, GroupMember, Submission
from tests.test_attempts import answer, correct_option, make_published, wrong_option  # noqa: F401  (fixture)
from tests.test_attempts import start as start_test
from tests.test_exams import E_URL, exam_body, group, make_exam, start, submit  # noqa: F401  (fixtures)
from tests.test_problems import make_problem  # noqa: F401  (fixture)
from tests.test_submissions import fake_judge, problem_exam, send  # noqa: F401  (fixture)

D_URL = "/api/v1/dashboard"
R_URL = "/api/v1/results/me"


def analytics_url(group_id) -> str:
    return f"/api/v1/groups/{group_id}/analytics"


def write_exam(client, auth_headers, user, exam, questions, correct: list[bool]):
    attempt = start(client, auth_headers, user, exam["id"]).json()
    for q, ok in zip(questions, correct, strict=True):
        option = correct_option(q) if ok else wrong_option(q)
        assert answer(client, auth_headers, user, attempt["id"], q["id"], option).status_code == 200
    res = submit(client, auth_headers, user, attempt["id"])
    assert res.status_code == 200, res.text
    return res.json()


def join(client, auth_headers, user, group):
    res = client.post("/api/v1/groups/join", json={"invite_code": group["invite_code"]}, headers=auth_headers(user))
    assert res.status_code == 200, res.text


# --- student ----------------------------------------------------------------------


def test_student_dashboard_and_history(
    client, make_published, make_exam, teacher, student, other_student, group, auth_headers
):
    # Practice test: all correct -> 100% (passes the default 60%).
    test, test_questions = make_published(points=(1, 1))
    attempt = start_test(client, auth_headers, student, test["id"]).json()
    for q in test_questions:
        answer(client, auth_headers, student, attempt["id"], q["id"], correct_option(q))
    client.post(f"/api/v1/attempts/{attempt['id']}/submit", headers=auth_headers(student))
    # Open exam: 1 of 2 -> 50% (fails pass_percent 60).
    exam, exam_questions = make_exam(points=(1, 1))
    write_exam(client, auth_headers, student, exam, exam_questions, [True, False])
    # Future exams: a published one and an earlier draft (hidden).
    upcoming, _ = make_exam(points=(1,), starts=120, ends=240)
    h = auth_headers(teacher)
    assert client.post(E_URL, json=exam_body(group["id"], starts=30, ends=90), headers=h).status_code == 201

    res = client.get(f"{D_URL}/student", headers=auth_headers(student))
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["stats"] == {"completed": 2, "average_percent": 75, "passed_percent": 50, "best_percent": 100}
    assert [r["title"] for r in data["recent"]] == [exam["title"], test["title"]]
    assert data["dynamics"][-1]["count"] == 2 and data["dynamics"][-1]["average_percent"] == 75
    assert len(data["dynamics"]) == 6
    assert data["next_exam"]["id"] == upcoming["id"] and data["next_exam"]["question_count"] == 1
    assert data["open_exams"] == []  # the only open exam is used up
    assert "server_now" in data

    res = client.get(f"{R_URL}?kind=exam", headers=auth_headers(student))
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["total"] == 1 and data["stats"]["completed"] == 2
    row = data["items"][0]
    assert (row["kind"], row["percent"], row["passed"], row["is_final"]) == ("exam", 50, False, True)

    # Students see only their own data.
    other = client.get(f"{D_URL}/student", headers=auth_headers(other_student)).json()
    assert other["stats"]["completed"] == 0 and other["recent"] == [] and other["next_exam"] is None
    assert client.get(R_URL, headers=auth_headers(other_student)).json()["total"] == 0


def test_open_exam_listed_until_used(client, make_exam, student, auth_headers):
    exam, questions = make_exam(points=(1,))
    assert [e["id"] for e in client.get(f"{D_URL}/student", headers=auth_headers(student)).json()["open_exams"]] == [
        exam["id"]
    ]
    write_exam(client, auth_headers, student, exam, questions, [True])
    assert client.get(f"{D_URL}/student", headers=auth_headers(student)).json()["open_exams"] == []


def test_exam_percent_counts_problem_before_deadline_only(
    client, session, problem_exam, teacher, student, group, auth_headers
):
    """MCQ 2 points + problem 10 points; the best submission before deadline_at counts."""
    exam, problem, question = problem_exam
    attempt = start(client, auth_headers, student, exam["id"]).json()
    answer(client, auth_headers, student, attempt["id"], question["id"], correct_option(question))
    send(client, auth_headers, student, problem["id"], attempt["id"])
    fake_judge(session, ["accepted", "accepted", "wrong_answer"])  # 3 / 6 -> 5 of 10
    # A full-score submission dated after the deadline must not count.
    row = session.get(Attempt, uuid.UUID(attempt["id"]))
    session.add(
        Submission(
            user_id=student.id,
            problem_id=uuid.UUID(problem["id"]),
            attempt_id=row.id,
            source_code="late",
            status="done",
            verdict="accepted",
            passed_count=3,
            total_count=3,
            score=6,
            max_score=6,
            created_at=row.deadline_at + timedelta(minutes=1),
        )
    )
    session.commit()
    submit(client, auth_headers, student, attempt["id"])

    item = client.get(R_URL, headers=auth_headers(student)).json()["items"][0]
    assert (item["score"], item["max_score"], item["percent"]) == (7, 12, 58)
    assert item["pending"] is False

    data = client.get(analytics_url(group["id"]), headers=auth_headers(teacher)).json()
    assert data["questions"][0]["correct_rate"] == 100
    p = data["problems"][0]
    assert (p["attempts"], p["solved"], p["solve_rate"], p["average_percent"]) == (1, 0, 0, 50)


def test_student_endpoints_permissions(client, teacher, student, auth_headers):
    assert client.get(f"{D_URL}/student").status_code == 401
    assert client.get(R_URL).status_code == 401
    assert client.get(f"{D_URL}/student", headers=auth_headers(teacher)).status_code == 403
    assert client.get(R_URL, headers=auth_headers(teacher)).status_code == 403
    assert client.get(f"{R_URL}?kind=bad", headers=auth_headers(student)).status_code == 422


# --- teacher ----------------------------------------------------------------------


def test_teacher_dashboard(
    client, make_published, make_exam, teacher, other_teacher, student, other_student, group, auth_headers
):
    join(client, auth_headers, other_student, group)
    make_published(points=(1,))
    make_exam(points=(1,))
    make_exam(points=(1,), starts=60, ends=120)

    res = client.get(f"{D_URL}/teacher", headers=auth_headers(teacher))
    assert res.status_code == 200, res.text
    data = res.json()
    assert (data["total_tests"], data["total_exams"], data["total_students"], data["active_exams"]) == (1, 2, 2, 1)
    assert len(data["active_exam_list"]) == 1

    other = client.get(f"{D_URL}/teacher", headers=auth_headers(other_teacher)).json()
    assert (other["total_tests"], other["total_exams"], other["total_students"], other["active_exams"]) == (0, 0, 0, 0)

    assert client.get(f"{D_URL}/teacher").status_code == 401
    assert client.get(f"{D_URL}/teacher", headers=auth_headers(student)).status_code == 403


def test_group_analytics(
    client, session, make_exam, teacher, student, other_student, group, auth_headers
):
    join(client, auth_headers, other_student, group)
    exam, questions = make_exam(points=(1, 1))
    write_exam(client, auth_headers, student, exam, questions, [True, True])  # 100%
    write_exam(client, auth_headers, other_student, exam, questions, [True, False])  # 50%
    # other_student leaves the group: still listed, the teacher owns the exam.
    member = session.exec(
        select(GroupMember).where(GroupMember.group_id == uuid.UUID(group["id"]), GroupMember.user_id == other_student.id)
    ).one()
    session.delete(member)
    session.commit()

    res = client.get(analytics_url(group["id"]), headers=auth_headers(teacher))
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["member_count"] == 1 and data["average_percent"] == 75 and data["pass_rate"] == 50
    assert data["exams"][0]["written"] == 2 and data["exams"][0]["passed"] == 1
    by_id = {s["student_id"]: s for s in data["students"]}
    assert by_id[str(student.id)]["is_member"] and by_id[str(student.id)]["results"] == {exam["id"]: 100}
    assert not by_id[str(other_student.id)]["is_member"] and by_id[str(other_student.id)]["average_percent"] == 50
    rates = {q["question_id"]: q["correct_rate"] for q in data["questions"]}
    assert rates == {questions[0]["id"]: 100, questions[1]["id"]: 50}
    assert data["hardest_questions"][0]["question_id"] == questions[1]["id"]
    assert data["problems"] == []

    res = client.get(f"{analytics_url(group['id'])}?exam_id={exam['id']}", headers=auth_headers(teacher))
    assert res.status_code == 200 and res.json()["exam_id"] == exam["id"]


def test_group_analytics_permissions(client, make_exam, teacher, other_teacher, student, group, auth_headers):
    url = analytics_url(group["id"])
    assert client.get(url).status_code == 401
    assert client.get(url, headers=auth_headers(student)).status_code == 403
    assert client.get(url, headers=auth_headers(other_teacher)).status_code == 403
    assert client.get(analytics_url(uuid.uuid4()), headers=auth_headers(teacher)).status_code == 404
    # An exam of another group (or unknown) is 404 in this group's analytics.
    res = client.get(f"{url}?exam_id={uuid.uuid4()}", headers=auth_headers(teacher))
    assert res.status_code == 404 and res.json()["code"] == "NOT_FOUND"
