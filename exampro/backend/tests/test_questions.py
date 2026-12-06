import uuid

import pytest

URL = "/api/v1/questions"


def payload(**overrides):
    body = {
        "text": "  2 + 2 = ?  ",
        "explanation": "To'rt.",
        "topic": "Matematika",
        "difficulty": "easy",
        "points": 2,
        "visibility": "private",
        "options": [
            {"text": "3", "is_correct": False},
            {"text": "4", "is_correct": True},
            {"text": "5"},
        ],
    }
    body.update(overrides)
    return body


@pytest.fixture
def create(client, auth_headers):
    def make(user, **overrides):
        res = client.post(URL, json=payload(**overrides), headers=auth_headers(user))
        assert res.status_code == 201, res.text
        return res.json()

    return make


# --- create -------------------------------------------------------------------


def test_create_question(create, teacher):
    q = create(teacher)
    assert q["text"] == "2 + 2 = ?"
    assert q["owner_name"] == teacher.full_name and q["is_mine"] is True
    assert q["type"] == "mcq_single" and q["points"] == 2
    assert [(o["text"], o["is_correct"], o["position"]) for o in q["options"]] == [
        ("3", False, 0),
        ("4", True, 1),
        ("5", False, 2),
    ]


def test_create_blank_optional_fields_become_null(create, teacher):
    q = create(teacher, explanation="   ", topic="")
    assert q["explanation"] is None and q["topic"] is None


@pytest.mark.parametrize(
    "options",
    [
        [{"text": "a"}, {"text": "b"}],  # no correct option
        [{"text": "a", "is_correct": True}, {"text": "b", "is_correct": True}],  # two correct
    ],
)
def test_create_requires_exactly_one_correct(client, teacher, auth_headers, options):
    res = client.post(URL, json=payload(options=options), headers=auth_headers(teacher))
    assert res.status_code == 400
    assert res.json()["code"] == "INVALID_OPTIONS"


@pytest.mark.parametrize("count", [1, 7])
def test_create_option_count_limits(client, teacher, auth_headers, count):
    options = [{"text": str(i), "is_correct": i == 0} for i in range(count)]
    res = client.post(URL, json=payload(options=options), headers=auth_headers(teacher))
    assert res.status_code == 422


def test_create_requires_token(client):
    assert client.post(URL, json=payload()).status_code == 401


def test_student_cannot_use_question_bank(client, student, auth_headers):
    assert client.post(URL, json=payload(), headers=auth_headers(student)).status_code == 403
    assert client.get(URL, headers=auth_headers(student)).status_code == 403


# --- list ---------------------------------------------------------------------


def test_list_mine_only_own(client, create, teacher, other_teacher, auth_headers):
    mine = create(teacher)
    create(other_teacher, visibility="public")
    res = client.get(URL, headers=auth_headers(teacher)).json()
    assert res["total"] == 1 and res["items"][0]["id"] == mine["id"]


def test_list_public_scope(client, create, teacher, other_teacher, auth_headers):
    create(other_teacher, visibility="private")
    public = create(other_teacher, visibility="public", text="Ochiq savol")
    res = client.get(f"{URL}?scope=public", headers=auth_headers(teacher)).json()
    assert [q["id"] for q in res["items"]] == [public["id"]]
    assert res["items"][0]["is_mine"] is False


def test_list_filters_and_search(client, create, teacher, auth_headers):
    create(teacher, text="Sikl for nima?", topic="C++", difficulty="hard")
    create(teacher, text="Python ro'yxat", topic="Python", difficulty="easy")
    create(teacher, text="100% to'g'ri_mi?", topic="c++", difficulty="easy")

    def ids(query):
        return sorted(q["text"] for q in client.get(f"{URL}?{query}", headers=auth_headers(teacher)).json()["items"])

    assert ids("topic=C%2B%2B") == ["100% to'g'ri_mi?", "Sikl for nima?"]
    assert ids("difficulty=easy") == ["100% to'g'ri_mi?", "Python ro'yxat"]
    assert ids("q=SIKL") == ["Sikl for nima?"]
    assert ids("q=%25") == ["100% to'g'ri_mi?"]  # LIKE wildcards are escaped
    assert ids("q=_") == ["100% to'g'ri_mi?"]


def test_list_pagination(client, create, teacher, auth_headers):
    for i in range(3):
        create(teacher, text=f"Savol {i}")
    page = client.get(f"{URL}?limit=2&offset=2", headers=auth_headers(teacher)).json()
    assert page["total"] == 3 and len(page["items"]) == 1


# --- read ---------------------------------------------------------------------


def test_get_own_and_public(client, create, teacher, other_teacher, auth_headers):
    own = create(teacher)
    public = create(other_teacher, visibility="public")
    assert client.get(f"{URL}/{own['id']}", headers=auth_headers(teacher)).status_code == 200
    assert client.get(f"{URL}/{public['id']}", headers=auth_headers(teacher)).status_code == 200


def test_get_others_private_forbidden(client, create, teacher, other_teacher, auth_headers):
    private = create(other_teacher)
    assert client.get(f"{URL}/{private['id']}", headers=auth_headers(teacher)).status_code == 403


def test_get_not_found(client, teacher, auth_headers):
    assert client.get(f"{URL}/{uuid.uuid4()}", headers=auth_headers(teacher)).status_code == 404


# --- update -------------------------------------------------------------------


def test_update_replaces_options(client, create, teacher, auth_headers):
    q = create(teacher)
    body = payload(
        text="Yangi matn",
        visibility="public",
        options=[{"text": "Ha", "is_correct": True}, {"text": "Yo'q"}],
    )
    res = client.put(f"{URL}/{q['id']}", json=body, headers=auth_headers(teacher))
    assert res.status_code == 200
    data = res.json()
    assert data["text"] == "Yangi matn" and data["visibility"] == "public"
    assert [o["text"] for o in data["options"]] == ["Ha", "Yo'q"]


def test_update_invalid_options_keeps_old(client, create, teacher, auth_headers):
    q = create(teacher)
    res = client.put(
        f"{URL}/{q['id']}", json=payload(options=[{"text": "a"}, {"text": "b"}]), headers=auth_headers(teacher)
    )
    assert res.status_code == 400
    assert len(client.get(f"{URL}/{q['id']}", headers=auth_headers(teacher)).json()["options"]) == 3


def test_update_not_owner(client, create, teacher, other_teacher, auth_headers):
    public = create(other_teacher, visibility="public")
    res = client.put(f"{URL}/{public['id']}", json=payload(), headers=auth_headers(teacher))
    assert res.status_code == 403


def test_update_not_found(client, teacher, auth_headers):
    res = client.put(f"{URL}/{uuid.uuid4()}", json=payload(), headers=auth_headers(teacher))
    assert res.status_code == 404


# --- delete -------------------------------------------------------------------


def test_delete(client, create, teacher, auth_headers):
    q = create(teacher)
    assert client.delete(f"{URL}/{q['id']}", headers=auth_headers(teacher)).status_code == 204
    assert client.get(f"{URL}/{q['id']}", headers=auth_headers(teacher)).status_code == 404


def test_delete_not_owner(client, create, teacher, other_teacher, auth_headers):
    public = create(other_teacher, visibility="public")
    assert client.delete(f"{URL}/{public['id']}", headers=auth_headers(teacher)).status_code == 403


def test_delete_not_found(client, teacher, auth_headers):
    assert client.delete(f"{URL}/{uuid.uuid4()}", headers=auth_headers(teacher)).status_code == 404


# --- copy ---------------------------------------------------------------------


def test_copy_public_question(client, create, teacher, other_teacher, auth_headers):
    public = create(other_teacher, visibility="public")
    res = client.post(f"{URL}/{public['id']}/copy", headers=auth_headers(teacher))
    assert res.status_code == 201
    copy = res.json()
    assert copy["id"] != public["id"]
    assert copy["is_mine"] is True and copy["visibility"] == "private"
    assert [(o["text"], o["is_correct"]) for o in copy["options"]] == [
        (o["text"], o["is_correct"]) for o in public["options"]
    ]
    # the copy is editable by its new owner
    assert client.put(f"{URL}/{copy['id']}", json=payload(), headers=auth_headers(teacher)).status_code == 200


def test_copy_private_of_other_forbidden(client, create, teacher, other_teacher, auth_headers):
    private = create(other_teacher)
    assert client.post(f"{URL}/{private['id']}/copy", headers=auth_headers(teacher)).status_code == 403


def test_copy_not_found(client, teacher, auth_headers):
    assert client.post(f"{URL}/{uuid.uuid4()}/copy", headers=auth_headers(teacher)).status_code == 404
