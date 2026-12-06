import uuid

import pytest

URL = "/api/v1/groups"


@pytest.fixture
def group(client, teacher, auth_headers):
    res = client.post(URL, json={"name": "C++ 1-guruh"}, headers=auth_headers(teacher))
    assert res.status_code == 201
    return res.json()


def _join(client, user, code, auth_headers):
    return client.post(f"{URL}/join", json={"invite_code": code}, headers=auth_headers(user))


# --- create -----------------------------------------------------------------


def test_create_group(group, teacher):
    assert group["name"] == "C++ 1-guruh"
    assert group["owner_name"] == teacher.full_name
    assert group["member_count"] == 0
    assert len(group["invite_code"]) == 8


def test_create_group_requires_token(client):
    assert client.post(URL, json={"name": "X"}).status_code == 401


def test_student_cannot_create_group(client, student, auth_headers):
    res = client.post(URL, json={"name": "X"}, headers=auth_headers(student))
    assert res.status_code == 403
    assert res.json()["code"] == "FORBIDDEN"


def test_create_group_empty_name(client, teacher, auth_headers):
    res = client.post(URL, json={"name": "   "}, headers=auth_headers(teacher))
    assert res.status_code == 422


# --- join -------------------------------------------------------------------


def test_student_joins_with_code(client, group, student, auth_headers):
    res = _join(client, student, f" {group['invite_code'].lower()} ", auth_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == group["id"]
    assert data["member_count"] == 1
    assert data["invite_code"] is None  # students never see the code


def test_join_twice(client, group, student, auth_headers):
    _join(client, student, group["invite_code"], auth_headers)
    res = _join(client, student, group["invite_code"], auth_headers)
    assert res.status_code == 409
    assert res.json()["code"] == "ALREADY_MEMBER"


def test_join_unknown_code(client, student, auth_headers):
    res = _join(client, student, "ZZZZZZZZ", auth_headers)
    assert res.status_code == 404
    assert res.json()["code"] == "INVALID_INVITE_CODE"


def test_teacher_cannot_join(client, group, other_teacher, auth_headers):
    res = _join(client, other_teacher, group["invite_code"], auth_headers)
    assert res.status_code == 403


def test_student_in_several_groups(client, teacher, student, auth_headers):
    codes = []
    for name in ("A", "B"):
        res = client.post(URL, json={"name": name}, headers=auth_headers(teacher))
        codes.append(res.json()["invite_code"])
    for code in codes:
        assert _join(client, student, code, auth_headers).status_code == 200
    res = client.get(URL, headers=auth_headers(student))
    assert res.json()["total"] == 2


# --- list -------------------------------------------------------------------


def test_teacher_lists_only_own_groups(client, group, other_teacher, teacher, auth_headers):
    client.post(URL, json={"name": "Boshqa"}, headers=auth_headers(other_teacher))
    res = client.get(URL, headers=auth_headers(teacher))
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert [g["id"] for g in data["items"]] == [group["id"]]
    assert data["items"][0]["invite_code"] == group["invite_code"]


def test_student_lists_joined_groups_only(client, group, student, other_student, auth_headers):
    _join(client, student, group["invite_code"], auth_headers)
    mine = client.get(URL, headers=auth_headers(student)).json()
    assert mine["total"] == 1
    assert mine["items"][0]["invite_code"] is None
    assert client.get(URL, headers=auth_headers(other_student)).json() == {"items": [], "total": 0}


def test_list_pagination(client, teacher, auth_headers):
    for i in range(3):
        client.post(URL, json={"name": f"G{i}"}, headers=auth_headers(teacher))
    res = client.get(f"{URL}?limit=2&offset=0", headers=auth_headers(teacher)).json()
    assert res["total"] == 3 and len(res["items"]) == 2
    res = client.get(f"{URL}?limit=2&offset=2", headers=auth_headers(teacher)).json()
    assert len(res["items"]) == 1


def test_list_requires_token(client):
    assert client.get(URL).status_code == 401


# --- detail -----------------------------------------------------------------


def test_owner_sees_members(client, group, teacher, student, auth_headers):
    _join(client, student, group["invite_code"], auth_headers)
    res = client.get(f"{URL}/{group['id']}", headers=auth_headers(teacher))
    assert res.status_code == 200
    members = res.json()["members"]
    assert [m["email"] for m in members] == [student.email]


def test_other_teacher_cannot_see_group(client, group, other_teacher, auth_headers):
    res = client.get(f"{URL}/{group['id']}", headers=auth_headers(other_teacher))
    assert res.status_code == 403


def test_student_cannot_see_group_detail(client, group, student, auth_headers):
    _join(client, student, group["invite_code"], auth_headers)
    res = client.get(f"{URL}/{group['id']}", headers=auth_headers(student))
    assert res.status_code == 403


def test_group_not_found(client, teacher, auth_headers):
    res = client.get(f"{URL}/{uuid.uuid4()}", headers=auth_headers(teacher))
    assert res.status_code == 404


# --- regenerate code ----------------------------------------------------------


def test_regenerate_code(client, group, teacher, student, auth_headers):
    res = client.post(f"{URL}/{group['id']}/regenerate-code", headers=auth_headers(teacher))
    assert res.status_code == 200
    new_code = res.json()["invite_code"]
    assert new_code != group["invite_code"]
    assert _join(client, student, group["invite_code"], auth_headers).status_code == 404
    assert _join(client, student, new_code, auth_headers).status_code == 200


def test_regenerate_code_not_owner(client, group, other_teacher, auth_headers):
    res = client.post(f"{URL}/{group['id']}/regenerate-code", headers=auth_headers(other_teacher))
    assert res.status_code == 403


def test_regenerate_code_not_found(client, teacher, auth_headers):
    res = client.post(f"{URL}/{uuid.uuid4()}/regenerate-code", headers=auth_headers(teacher))
    assert res.status_code == 404
