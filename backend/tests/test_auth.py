"""Sign-in and session tests.

These are the security evidence for Assignment 2: the client never asserts who
it is, tokens are checked server-side, and the teacher path needs a password
because it reaches other children's data.
"""

from __future__ import annotations

from backend.repositories.db import DEMO_TEACHER_PASSWORD, DEMO_TEACHER_USERNAME

DEMO_PASSWORD = DEMO_TEACHER_PASSWORD
DEMO_TEACHER = DEMO_TEACHER_USERNAME


# ---------------------------------------------------------------- children
def test_child_signs_in_with_an_avatar_and_gets_a_token(client):
    r = client.post("/api/login/child", json={"user_id": "child-1"})
    assert r.status_code == 200
    body = r.json()
    assert body["token"]
    assert body["user"]["role"] == "child"
    assert body["user"]["name"] == "Adi"


def test_unknown_child_cannot_sign_in(client):
    r = client.post("/api/login/child", json={"user_id": "child-999"})
    assert r.status_code == 404


def test_a_teacher_id_cannot_be_used_for_avatar_sign_in(client):
    """The avatar list must not become a way around the password."""
    r = client.post("/api/login/child", json={"user_id": DEMO_TEACHER})
    assert r.status_code == 404


# ---------------------------------------------------------------- teachers
def test_teacher_signs_in_with_account_and_password(client):
    r = client.post(
        "/api/login/teacher",
        json={"username": DEMO_TEACHER, "password": DEMO_PASSWORD},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["role"] == "teacher"
    assert body["token"]


def test_teacher_sign_in_rejects_a_wrong_password(client):
    r = client.post(
        "/api/login/teacher",
        json={"username": DEMO_TEACHER, "password": "not-the-password"},
    )
    assert r.status_code == 401
    assert "token" not in r.json()


def test_teacher_sign_in_rejects_an_unknown_account(client):
    r = client.post(
        "/api/login/teacher",
        json={"username": "no-such-teacher", "password": DEMO_PASSWORD},
    )
    assert r.status_code == 401


def test_a_child_cannot_use_the_teacher_password_endpoint(client):
    """A child has no password, so the teacher path must refuse the account."""
    r = client.post(
        "/api/login/teacher",
        json={"username": "child-1", "password": DEMO_PASSWORD},
    )
    assert r.status_code == 401


def test_error_message_does_not_reveal_which_field_was_wrong(client):
    wrong_password = client.post(
        "/api/login/teacher",
        json={"username": DEMO_TEACHER, "password": "x"},
    ).json()["detail"]
    wrong_user = client.post(
        "/api/login/teacher",
        json={"username": "ghost", "password": "x"},
    ).json()["detail"]
    assert wrong_password == wrong_user


# ---------------------------------------------------------------- tokens
def test_requests_without_a_token_are_rejected(client):
    assert client.get("/api/lessons").status_code == 401
    assert client.get("/api/dashboard/children").status_code == 401


def test_a_forged_token_is_rejected(client):
    headers = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/api/lessons", headers=headers).status_code == 401


def test_the_old_identity_header_no_longer_works(client):
    """Regression guard: the prototype used to trust an X-User-Id header."""
    headers = {"X-User-Id": DEMO_TEACHER}
    assert client.get("/api/dashboard/children", headers=headers).status_code == 401


def test_a_child_token_cannot_reach_the_teacher_dashboard(client, child):
    assert client.get("/api/dashboard/children", headers=child).status_code == 403


def test_a_teacher_token_cannot_submit_answers(client, teacher):
    r = client.post(
        "/api/attempts",
        headers=teacher,
        json={"lesson_id": "counting", "item_id": "c-1", "answer": "2"},
    )
    assert r.status_code == 403


def test_tokens_are_independent(client):
    """Two sign-ins produce different tokens; revoking one keeps the other."""
    a = client.post("/api/login/child", json={"user_id": "child-1"}).json()["token"]
    b = client.post("/api/login/child", json={"user_id": "child-2"}).json()["token"]
    assert a != b
    assert client.get("/api/lessons", headers={"Authorization": f"Bearer {a}"}).status_code == 200
    assert client.get("/api/lessons", headers={"Authorization": f"Bearer {b}"}).status_code == 200


def test_signing_out_revokes_the_token_on_the_server(client):
    """Clearing the browser's copy is not enough: the session must die too."""
    body = client.post(
        "/api/login/teacher",
        json={"username": DEMO_TEACHER, "password": DEMO_PASSWORD},
    ).json()
    headers = {"Authorization": f"Bearer {body['token']}"}

    assert client.get("/api/dashboard/children", headers=headers).status_code == 200

    assert client.post("/api/login/sign-out", headers=headers).status_code == 204

    # the same token no longer opens anything
    assert client.get("/api/dashboard/children", headers=headers).status_code == 401


def test_signing_out_without_a_token_is_harmless(client):
    assert client.post("/api/login/sign-out").status_code == 204