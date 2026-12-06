import pytest

P_URL = "/api/v1/problems"

STATEMENT = "Ikki son yig'indisini chiqaring."
TESTS = [
    {"input": "1 2\n", "expected_output": "3\n", "is_sample": True, "points": 1},
    {"input": "5 7\n", "expected_output": "12\n", "is_sample": False, "points": 2},
    {"input": "SECRET-INPUT\n", "expected_output": "SECRET-OUTPUT\n", "is_sample": False, "points": 3},
]


def problem_body(**extra):
    return {"title": "A+B", "statement": STATEMENT, "difficulty": "easy", "topic": "Kirish", **extra}


@pytest.fixture
def make_problem(client, teacher, auth_headers):
    """Factory: a problem with TESTS (published, public by default)."""

    def make(user=None, tests=TESTS, **settings):
        user = user or teacher
        h = auth_headers(user)
        res = client.post(P_URL, json=problem_body(), headers=h)
        assert res.status_code == 201, res.text
        problem = res.json()
        res = client.put(f"{P_URL}/{problem['id']}/test-cases", json={"test_cases": tests}, headers=h)
        assert res.status_code == 200, res.text
        body = problem_body(visibility="public", is_published=True) | settings
        res = client.put(f"{P_URL}/{problem['id']}", json=body, headers=h)
        assert res.status_code == 200, res.text
        return res.json()

    return make


def no_hidden(data) -> bool:
    return "SECRET" not in str(data)


# --- teacher CRUD -----------------------------------------------------------------


def test_create_problem(client, teacher, auth_headers):
    res = client.post(P_URL, json=problem_body(time_limit_ms=2000), headers=auth_headers(teacher))
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["time_limit_ms"] == 2000 and data["memory_limit_mb"] == 256
    assert data["test_cases"] == [] and data["is_published"] is False


def test_create_problem_requires_token_and_teacher(client, student, auth_headers):
    assert client.post(P_URL, json=problem_body()).status_code == 401
    assert client.post(P_URL, json=problem_body(), headers=auth_headers(student)).status_code == 403


def test_limits_are_validated(client, teacher, auth_headers):
    h = auth_headers(teacher)
    assert client.post(P_URL, json=problem_body(time_limit_ms=50), headers=h).status_code == 422
    assert client.post(P_URL, json=problem_body(memory_limit_mb=4096), headers=h).status_code == 422


def test_publish_without_tests(client, teacher, auth_headers):
    res = client.post(P_URL, json=problem_body(is_published=True), headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "PROBLEM_EMPTY"


def test_group_visibility_needs_own_group(client, teacher, other_teacher, auth_headers):
    g = client.post("/api/v1/groups", json={"name": "G"}, headers=auth_headers(other_teacher)).json()
    res = client.post(P_URL, json=problem_body(visibility="group", group_id=g["id"]), headers=auth_headers(teacher))
    assert res.status_code == 400 and res.json()["code"] == "INVALID_GROUP"


def test_set_test_cases_numbers_them(make_problem):
    problem = make_problem()
    assert [t["position"] for t in problem["test_cases"]] == [1, 2, 3]
    assert problem["test_count"] == 3 and problem["total_points"] == 6
    assert [s["position"] for s in problem["samples"]] == [1]


def test_published_problem_cannot_lose_all_tests(client, make_problem, teacher, auth_headers):
    problem = make_problem()
    res = client.put(f"{P_URL}/{problem['id']}/test-cases", json={"test_cases": []}, headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "PROBLEM_EMPTY"


def test_other_teacher_cannot_change_problem(client, make_problem, other_teacher, auth_headers):
    problem = make_problem(visibility="private")
    h = auth_headers(other_teacher)
    assert client.get(f"{P_URL}/{problem['id']}", headers=h).status_code == 403
    assert client.put(f"{P_URL}/{problem['id']}", json=problem_body(), headers=h).status_code == 403
    assert client.put(f"{P_URL}/{problem['id']}/test-cases", json={"test_cases": []}, headers=h).status_code == 403
    assert client.delete(f"{P_URL}/{problem['id']}", headers=h).status_code == 403
    assert client.post(f"{P_URL}/{problem['id']}/copy", headers=h).status_code == 403


def test_other_teacher_reads_public_problem_without_hidden_tests(client, make_problem, other_teacher, auth_headers):
    problem = make_problem()
    res = client.get(f"{P_URL}/{problem['id']}", headers=auth_headers(other_teacher))
    assert res.status_code == 200
    assert "test_cases" not in res.json() and no_hidden(res.json())


def test_copy_public_problem(client, make_problem, other_teacher, auth_headers):
    problem = make_problem()
    res = client.post(f"{P_URL}/{problem['id']}/copy", headers=auth_headers(other_teacher))
    assert res.status_code == 201, res.text
    copy = res.json()
    assert copy["is_mine"] and copy["visibility"] == "private" and not copy["is_published"]
    assert len(copy["test_cases"]) == 3


def test_list_scopes(client, make_problem, teacher, other_teacher, auth_headers):
    make_problem()
    make_problem(visibility="private")
    mine = client.get(P_URL, headers=auth_headers(teacher)).json()
    assert mine["total"] == 2
    bank = client.get(P_URL, params={"scope": "public"}, headers=auth_headers(other_teacher)).json()
    assert bank["total"] == 1 and not bank["items"][0]["is_mine"]


def test_delete_problem(client, make_problem, teacher, auth_headers):
    problem = make_problem()
    assert client.delete(f"{P_URL}/{problem['id']}", headers=auth_headers(teacher)).status_code == 204
    assert client.get(f"{P_URL}/{problem['id']}", headers=auth_headers(teacher)).status_code == 404


def test_unknown_problem_404(client, teacher, auth_headers):
    res = client.get(f"{P_URL}/00000000-0000-0000-0000-000000000000", headers=auth_headers(teacher))
    assert res.status_code == 404


# --- student view -----------------------------------------------------------------


def test_student_sees_samples_only(client, make_problem, student, auth_headers):
    problem = make_problem()
    res = client.get(f"{P_URL}/{problem['id']}", headers=auth_headers(student))
    assert res.status_code == 200
    data = res.json()
    assert "test_cases" not in data and no_hidden(data)
    assert data["samples"] == [{"position": 1, "input": "1 2\n", "expected_output": "3\n"}]
    assert data["my"]["submission_count"] == 0
    listed = client.get(P_URL, headers=auth_headers(student)).json()
    assert listed["total"] == 1 and no_hidden(listed)


def test_student_cannot_see_private_or_draft(client, make_problem, teacher, student, auth_headers):
    private = make_problem(visibility="private")
    draft = client.post(P_URL, json=problem_body(visibility="public"), headers=auth_headers(teacher)).json()
    for p in (private, draft):
        assert client.get(f"{P_URL}/{p['id']}", headers=auth_headers(student)).status_code == 404
    assert client.get(P_URL, headers=auth_headers(student)).json()["total"] == 0


def test_group_problem_for_members_only(client, make_problem, teacher, student, other_student, auth_headers):
    g = client.post("/api/v1/groups", json={"name": "G"}, headers=auth_headers(teacher)).json()
    client.post("/api/v1/groups/join", json={"invite_code": g["invite_code"]}, headers=auth_headers(student))
    problem = make_problem(visibility="group", group_id=g["id"])
    assert client.get(f"{P_URL}/{problem['id']}", headers=auth_headers(student)).status_code == 200
    assert client.get(f"{P_URL}/{problem['id']}", headers=auth_headers(other_student)).status_code == 404


def test_student_cannot_write(client, make_problem, student, auth_headers):
    problem = make_problem()
    h = auth_headers(student)
    assert client.put(f"{P_URL}/{problem['id']}", json=problem_body(), headers=h).status_code == 403
    assert client.post(f"{P_URL}/{problem['id']}/copy", headers=h).status_code == 403


def test_list_search_and_difficulty(client, make_problem, teacher, student, auth_headers):
    make_problem()  # "A+B", easy, topic "Kirish"
    make_problem(title="Fibonachchi", difficulty="hard", topic="Rekursiya")
    make_problem(title="Yashirin", visibility="private")
    h = auth_headers(teacher)
    titles = lambda user, **p: sorted(x["title"] for x in client.get(P_URL, params=p, headers=auth_headers(user)).json()["items"])  # noqa: E731
    assert titles(teacher, q="fibo") == ["Fibonachchi"]
    assert titles(teacher, q="rekur") == ["Fibonachchi"]  # topic matches too
    assert titles(teacher, difficulty="easy") == ["A+B", "Yashirin"]
    assert titles(student, q="a") == ["A+B", "Fibonachchi"]  # private one stays hidden
    assert client.get(P_URL, params={"difficulty": "x"}, headers=h).status_code == 422
