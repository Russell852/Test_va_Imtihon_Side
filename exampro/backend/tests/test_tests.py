import uuid

import pytest

URL = "/api/v1/tests"
Q_URL = "/api/v1/questions"


def question_body(text="Savol?", points=1):
    return {
        "text": text,
        "points": points,
        "options": [{"text": "A", "is_correct": True}, {"text": "B"}],
    }


@pytest.fixture
def make_question(client, auth_headers):
    def make(user, **kw):
        res = client.post(Q_URL, json=question_body(**kw), headers=auth_headers(user))
        assert res.status_code == 201, res.text
        return res.json()["id"]

    return make


@pytest.fixture
def make_test(client, auth_headers):
    def make(user, **overrides):
        body = {"title": "Python asoslari", "difficulty": "easy", "duration_minutes": 30}
        body.update(overrides)
        res = client.post(URL, json=body, headers=auth_headers(user))
        assert res.status_code == 201, res.text
        return res.json()

    return make


@pytest.fixture
def group_id(client, teacher, auth_headers):
    res = client.post("/api/v1/groups", json={"name": "FIT-21"}, headers=auth_headers(teacher))
    return res.json()


def set_questions(client, auth_headers, user, test_id, ids):
    return client.put(f"{URL}/{test_id}/questions", json={"question_ids": ids}, headers=auth_headers(user))


def publish(client, auth_headers, user, test, **overrides):
    body = {k: test[k] for k in ("title", "description", "difficulty", "duration_minutes", "visibility", "group_id")}
    body.update(overrides, is_published=True)
    return client.put(f"{URL}/{test['id']}", json=body, headers=auth_headers(user))


def join(client, auth_headers, student, group):
    res = client.post("/api/v1/groups/join", json={"invite_code": group["invite_code"]}, headers=auth_headers(student))
    assert res.status_code == 200


# --- create -------------------------------------------------------------------


def test_create_test_is_draft(make_test, teacher):
    test = make_test(teacher, description="  ")
    assert test["is_published"] is False and test["is_mine"] is True
    assert test["description"] is None
    assert test["question_count"] == 0 and test["questions"] == []
    assert test["owner_name"] == teacher.full_name


def test_create_untimed(make_test, teacher):
    assert make_test(teacher, duration_minutes=None)["duration_minutes"] is None


def test_create_published_without_questions(client, teacher, auth_headers):
    res = client.post(URL, json={"title": "X", "is_published": True}, headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "TEST_EMPTY"


def test_create_group_visibility_needs_own_group(client, teacher, other_teacher, auth_headers):
    res = client.post(URL, json={"title": "X", "visibility": "group"}, headers=auth_headers(teacher))
    assert res.status_code == 400 and res.json()["code"] == "INVALID_GROUP"
    other_group = client.post("/api/v1/groups", json={"name": "B"}, headers=auth_headers(other_teacher)).json()
    res = client.post(
        URL, json={"title": "X", "visibility": "group", "group_id": other_group["id"]}, headers=auth_headers(teacher)
    )
    assert res.status_code == 400 and res.json()["code"] == "INVALID_GROUP"


def test_create_for_group(make_test, teacher, group_id):
    test = make_test(teacher, visibility="group", group_id=group_id["id"])
    assert test["group_id"] == group_id["id"] and test["group_name"] == "FIT-21"


def test_group_id_dropped_for_other_visibility(make_test, teacher, group_id):
    assert make_test(teacher, visibility="public", group_id=group_id["id"])["group_id"] is None


def test_create_validation(client, teacher, auth_headers):
    assert client.post(URL, json={"title": " "}, headers=auth_headers(teacher)).status_code == 422
    assert client.post(URL, json={"title": "X", "duration_minutes": 0}, headers=auth_headers(teacher)).status_code == 422


def test_create_requires_teacher(client, student, auth_headers):
    assert client.post(URL, json={"title": "X"}).status_code == 401
    assert client.post(URL, json={"title": "X"}, headers=auth_headers(student)).status_code == 403


# --- questions ----------------------------------------------------------------


def test_set_questions_keeps_order_and_counts_points(client, make_test, make_question, teacher, auth_headers):
    test = make_test(teacher)
    q1, q2 = make_question(teacher, text="Birinchi", points=2), make_question(teacher, text="Ikkinchi", points=3)
    res = set_questions(client, auth_headers, teacher, test["id"], [q2, q1])
    assert res.status_code == 200
    data = res.json()
    assert [q["text"] for q in data["questions"]] == ["Ikkinchi", "Birinchi"]
    assert data["question_count"] == 2 and data["total_points"] == 5
    # replace with a shorter list
    data = set_questions(client, auth_headers, teacher, test["id"], [q1]).json()
    assert [q["id"] for q in data["questions"]] == [q1]


def test_set_questions_rejects_others_and_duplicates(
    client, make_test, make_question, teacher, other_teacher, auth_headers
):
    test = make_test(teacher)
    mine = make_question(teacher)
    public_other = client.post(
        Q_URL, json={**question_body(), "visibility": "public"}, headers=auth_headers(other_teacher)
    ).json()["id"]
    for ids in ([public_other], [mine, mine], [str(uuid.uuid4())]):
        res = set_questions(client, auth_headers, teacher, test["id"], ids)
        assert res.status_code == 400 and res.json()["code"] == "INVALID_QUESTIONS"


def test_set_questions_not_owner(client, make_test, teacher, other_teacher, auth_headers):
    test = make_test(teacher)
    assert set_questions(client, auth_headers, other_teacher, test["id"], []).status_code == 403


def test_question_in_test_cannot_be_deleted_but_can_be_edited(
    client, make_test, make_question, teacher, auth_headers
):
    test = make_test(teacher)
    q = make_question(teacher)
    set_questions(client, auth_headers, teacher, test["id"], [q])
    res = client.delete(f"{Q_URL}/{q}", headers=auth_headers(teacher))
    assert res.status_code == 409 and res.json()["code"] == "QUESTION_IN_USE"
    res = client.put(f"{Q_URL}/{q}", json=question_body(text="Tuzatildi"), headers=auth_headers(teacher))
    assert res.status_code == 200


# --- publish ------------------------------------------------------------------


def test_publish_needs_questions(client, make_test, make_question, teacher, auth_headers):
    test = make_test(teacher)
    res = publish(client, auth_headers, teacher, test)
    assert res.status_code == 409 and res.json()["code"] == "TEST_EMPTY"
    set_questions(client, auth_headers, teacher, test["id"], [make_question(teacher)])
    res = publish(client, auth_headers, teacher, test)
    assert res.status_code == 200 and res.json()["is_published"] is True
    # a published test cannot lose all its questions
    res = set_questions(client, auth_headers, teacher, test["id"], [])
    assert res.status_code == 409 and res.json()["code"] == "TEST_EMPTY"


def test_update_not_owner_and_not_found(client, make_test, teacher, other_teacher, auth_headers):
    test = make_test(teacher)
    assert client.put(f"{URL}/{test['id']}", json={"title": "Y"}, headers=auth_headers(other_teacher)).status_code == 403
    assert client.put(f"{URL}/{uuid.uuid4()}", json={"title": "Y"}, headers=auth_headers(teacher)).status_code == 404


# --- visibility for students --------------------------------------------------


@pytest.fixture
def published(client, make_test, make_question, teacher, auth_headers):
    """Factory: a published test with one question."""

    def make(**settings):
        test = make_test(teacher, **settings)
        set_questions(client, auth_headers, teacher, test["id"], [make_question(teacher)])
        res = publish(client, auth_headers, teacher, test)
        assert res.status_code == 200, res.text
        return res.json()

    return make


def student_titles(client, auth_headers, student):
    res = client.get(URL, headers=auth_headers(student))
    assert res.status_code == 200
    return sorted(t["title"] for t in res.json()["items"])


def test_student_sees_public_and_own_group_published_only(
    client, published, make_test, teacher, student, other_student, group_id, auth_headers
):
    published(title="Ochiq", visibility="public")
    published(title="Guruh", visibility="group", group_id=group_id["id"])
    published(title="Shaxsiy", visibility="private")
    make_test(teacher, title="Qoralama", visibility="public")  # draft
    join(client, auth_headers, student, group_id)
    assert student_titles(client, auth_headers, student) == ["Guruh", "Ochiq"]
    assert student_titles(client, auth_headers, other_student) == ["Ochiq"]


def test_student_detail_has_no_questions(client, published, student, auth_headers):
    test = published(visibility="public")
    res = client.get(f"{URL}/{test['id']}", headers=auth_headers(student))
    assert res.status_code == 200
    data = res.json()
    assert "questions" not in data and data["question_count"] == 1
    assert "is_correct" not in res.text


def test_student_cannot_open_hidden_test(client, published, make_test, teacher, student, group_id, auth_headers):
    hidden = [
        published(visibility="private"),
        published(visibility="group", group_id=group_id["id"]),  # student is not a member
        make_test(teacher, visibility="public"),  # draft
    ]
    for test in hidden:
        assert client.get(f"{URL}/{test['id']}", headers=auth_headers(student)).status_code == 404


def test_teacher_list_and_detail(client, published, make_test, teacher, other_teacher, auth_headers):
    published(title="Nashr")
    make_test(teacher, title="Qoralama")
    make_test(other_teacher, title="Begona")
    res = client.get(URL, headers=auth_headers(teacher)).json()
    assert sorted(t["title"] for t in res["items"]) == ["Nashr", "Qoralama"]
    detail = client.get(f"{URL}/{res['items'][0]['id']}", headers=auth_headers(teacher)).json()
    assert "questions" in detail
    # another teacher cannot open it
    assert client.get(f"{URL}/{detail['id']}", headers=auth_headers(other_teacher)).status_code == 403


def test_list_requires_token(client):
    assert client.get(URL).status_code == 401


# --- delete -------------------------------------------------------------------


def test_delete_test_frees_questions(client, make_test, make_question, teacher, auth_headers):
    test = make_test(teacher)
    q = make_question(teacher)
    set_questions(client, auth_headers, teacher, test["id"], [q])
    assert client.delete(f"{URL}/{test['id']}", headers=auth_headers(teacher)).status_code == 204
    assert client.get(f"{URL}/{test['id']}", headers=auth_headers(teacher)).status_code == 404
    assert client.delete(f"{Q_URL}/{q}", headers=auth_headers(teacher)).status_code == 204


def test_delete_not_owner_and_not_found(client, make_test, teacher, other_teacher, auth_headers):
    test = make_test(teacher)
    assert client.delete(f"{URL}/{test['id']}", headers=auth_headers(other_teacher)).status_code == 403
    assert client.delete(f"{URL}/{uuid.uuid4()}", headers=auth_headers(teacher)).status_code == 404


def test_list_search_and_difficulty(client, make_test, teacher, student, auth_headers):
    make_test(teacher, title="C++ asoslari", difficulty="easy")
    make_test(teacher, title="Python 100%_test", difficulty="hard")
    h = auth_headers(teacher)
    titles = lambda **p: sorted(t["title"] for t in client.get(URL, params=p, headers=h).json()["items"])  # noqa: E731
    assert titles(q="c++") == ["C++ asoslari"]
    assert titles(difficulty="hard") == ["Python 100%_test"]
    assert titles(q="%") == ["Python 100%_test"]  # % and _ are literal, not wildcards
    assert titles(q="asos", difficulty="hard") == []
    assert client.get(URL, params={"difficulty": "bad"}, headers=h).status_code == 422
    # A student still sees only published tests open to them.
    assert client.get(URL, params={"q": "c++"}, headers=auth_headers(student)).json()["total"] == 0
