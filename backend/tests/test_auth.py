import re
import time
from contextlib import ExitStack, closing

import pytest
from fastapi.testclient import TestClient

from backend.database import connection
from backend.main import app
from backend.security import clock
from backend.security.tokens import ACCESS_TTL, REFRESH_TTL, create_access_token
from backend.services.auth import INVALID_CREDENTIALS, SESSION_EXPIRED, SIGN_UP_CLOSED

USER = {"email": "user@example.com", "password": "correct horse"}
PROTECTED = [
    (method.upper(), re.sub(r"\{\w+\}", "1", path))
    for path, operations in app.openapi()["paths"].items()
    if path.startswith("/api/") and not path.startswith("/api/auth")
    for method in operations
]


def register(client, **fields):
    return client.post("/api/auth/register", json={**USER, **fields})


def login(client, **fields):
    return client.post("/api/auth/login", json={**USER, **fields})


def refresh(client, token=None):
    client.cookies.clear()
    headers = {"Cookie": f"refresh_token={token}"} if token else {}
    return client.post("/api/auth/refresh", headers=headers)


def logout(client, token):
    client.cookies.clear()
    return client.post("/api/auth/logout", headers={"Cookie": f"refresh_token={token}"})


def accounts(client, access_token):
    return client.get("/api/accounts", headers={"Authorization": f"Bearer {access_token}"})


def signed_in(response):
    assert response.status_code in (200, 201), response.text
    refresh_token = response.cookies["refresh_token"]
    return response.json()["access_token"], refresh_token


def rows(sql):
    with closing(connection.connect()) as conn:
        return connection.fetch_all(conn, sql)


@pytest.fixture
def api(anonymous_client):
    anonymous_client.cookies.clear()
    return anonymous_client


@pytest.fixture
def from_address(anonymous_client):
    """Clients on the same database whose requests come from a given IP."""
    with ExitStack() as stack:
        yield lambda address: stack.enter_context(
            TestClient(app, base_url="https://testserver", client=(address, 50000)))


@pytest.fixture
def user(api):
    return signed_in(register(api))


def expect_unauthorized(response):
    assert response.status_code == 401
    assert response.json()["detail"] == SESSION_EXPIRED
    assert response.headers["www-authenticate"] == "Bearer"


class TestRegister:
    def test_signs_in_with_a_hardened_refresh_cookie(self, api):
        response = register(api)
        assert response.status_code == 201
        assert response.json()["user"] == {"id": 1, "email": USER["email"]}
        cookie = response.headers["set-cookie"].lower()
        for attribute in ("httponly", "secure", "samesite=strict", "path=/api/auth", f"max-age={REFRESH_TTL}"):
            assert attribute in cookie
        assert accounts(api, response.json()["access_token"]).status_code == 200

    def test_never_returns_the_refresh_token_in_the_body(self, api):
        body = register(api).json()
        assert set(body) == {"access_token", "user"}

    def test_normalizes_the_email_and_rejects_duplicates(self, api):
        assert register(api, email="  User@Example.COM ").json()["user"]["email"] == USER["email"]
        response = register(api)
        assert response.status_code == 409
        assert response.json()["detail"] == "E-mail já cadastrado."

    @pytest.mark.parametrize("fields", [
        {"password": "1234567"},
        {"password": "x" * 129},
        {"email": "not-an-email"},
        {"email": "a@b"},
        {"email": None},
    ])
    def test_validates_email_and_password_length(self, api, fields):
        assert register(api, **fields).status_code == 422

    def test_stores_only_hashes_of_passwords_and_refresh_tokens(self, api, user):
        _, refresh_token = user
        [stored_user] = rows("SELECT password_hash FROM users")
        assert stored_user["password_hash"].startswith("$argon2id$")
        assert USER["password"] not in stored_user["password_hash"]
        assert all(refresh_token not in row["token_hash"] for row in rows("SELECT token_hash FROM refresh_tokens"))

    def test_limits_sign_up_attempts_per_address(self, api, from_address):
        for i in range(4):
            assert register(api, email=f"user{i}@example.com").status_code == 201
        assert register(api, email="user0@example.com").status_code == 409
        response = register(api, email="user5@example.com")
        assert response.status_code == 429
        assert "set-cookie" not in response.headers
        assert register(from_address("198.51.100.4"), email="user5@example.com").status_code == 201


def users_count():
    return len(rows("SELECT id FROM users"))


def expect_sign_up_refused(response):
    assert response.status_code == 403
    assert response.json()["detail"] == SIGN_UP_CLOSED
    assert "set-cookie" not in response.headers


class TestSignUpPolicy:
    def test_without_a_list_only_the_first_account_can_be_created(self, api, monkeypatch):
        monkeypatch.delenv("ALLOWED_EMAILS")
        signed_in(register(api))
        expect_sign_up_refused(register(api, email="second@example.com"))
        assert users_count() == 1

    def test_with_a_list_only_listed_emails_can_sign_up(self, api, monkeypatch):
        monkeypatch.setenv("ALLOWED_EMAILS", " Friend@Example.com , user@example.com,")
        expect_sign_up_refused(register(api, email="stranger@example.com"))
        assert users_count() == 0
        signed_in(register(api))
        signed_in(register(api, email="friend@example.com"))
        assert users_count() == 2

    def test_people_outside_the_list_cannot_tell_who_signed_up(self, api, user, monkeypatch):
        monkeypatch.setenv("ALLOWED_EMAILS", "friend@example.com")
        expect_sign_up_refused(register(api))
        expect_sign_up_refused(register(api, email="nobody@example.com"))
        assert register(api, email="friend@example.com").status_code == 201
        assert register(api, email="friend@example.com").status_code == 409

    def test_a_star_lets_anyone_sign_up(self, api, monkeypatch):
        monkeypatch.setenv("ALLOWED_EMAILS", "*")
        for i in range(3):
            signed_in(register(api, email=f"user{i}@example.com"))


class TestLogin:
    def test_opens_a_new_session(self, api, user):
        access_token, _ = signed_in(login(api, email="USER@example.com"))
        assert accounts(api, access_token).status_code == 200
        assert len(rows("SELECT id FROM sessions")) == 2

    @pytest.mark.parametrize("fields", [{"password": "wrong horse"}, {"email": "nobody@example.com"}])
    def test_gives_the_same_answer_for_wrong_password_and_unknown_email(self, api, user, fields):
        response = login(api, **fields)
        assert response.status_code == 401
        assert response.json()["detail"] == INVALID_CREDENTIALS
        assert "set-cookie" not in response.headers

    def test_blocks_an_email_from_an_address_after_five_failures(self, api, user):
        for _ in range(5):
            assert login(api, password="wrong horse").status_code == 401
        assert login(api).status_code == 429
        assert register(api, email="other@example.com").status_code == 201
        assert login(api, email="other@example.com").status_code == 200

    def test_failures_from_another_address_do_not_lock_the_owner_out(self, user, from_address):
        attacker = from_address("203.0.113.7")
        for _ in range(10):
            assert login(attacker, password="wrong horse").status_code in (401, 429)
        assert login(attacker).status_code == 429
        signed_in(login(from_address("198.51.100.2")))

    def test_blocks_an_address_that_tries_many_emails(self, user, from_address):
        sprayer = from_address("203.0.113.8")
        for i in range(20):
            assert login(sprayer, email=f"victim{i}@example.com").status_code == 401
        assert login(sprayer).status_code == 429
        signed_in(login(from_address("198.51.100.3")))

    def test_signing_in_does_not_clear_the_address_count(self, user, from_address):
        sprayer = from_address("203.0.113.9")
        for i in range(19):
            login(sprayer, email=f"victim{i}@example.com")
        signed_in(login(sprayer))
        assert login(sprayer, email="victim19@example.com").status_code == 401
        assert login(sprayer).status_code == 429

    def test_success_clears_previous_failures(self, api, user):
        for _ in range(4):
            login(api, password="wrong horse")
        signed_in(login(api))
        for _ in range(4):
            assert login(api, password="wrong horse").status_code == 401
        assert login(api).status_code == 200

    def test_prunes_expired_refresh_tokens(self, api, user, monkeypatch):
        monkeypatch.setattr(clock, "now", lambda: int(time.time()) + REFRESH_TTL)
        signed_in(login(api))
        assert len(rows("SELECT token_hash FROM refresh_tokens")) == 1


class TestProtectedApi:
    def test_every_data_route_is_protected(self):
        assert len(PROTECTED) >= 15

    @pytest.mark.parametrize("method, path", PROTECTED)
    def test_rejects_requests_without_a_token(self, api, method, path):
        expect_unauthorized(api.request(method, path))

    @pytest.mark.parametrize("header", [
        "Bearer garbage",
        "Basic dXNlcjpwYXNz",
        "Bearer " + create_access_token(1, 999, int(time.time())),
    ])
    def test_rejects_invalid_credentials(self, api, user, header):
        expect_unauthorized(api.get("/api/accounts", headers={"Authorization": header}))

    def test_rejects_an_access_token_older_than_five_minutes(self, api, monkeypatch):
        with monkeypatch.context() as patch:
            patch.setattr(clock, "now", lambda: int(time.time()) - ACCESS_TTL - 1)
            access_token, _ = signed_in(register(api))
        expect_unauthorized(accounts(api, access_token))

    def test_rejects_a_refresh_token_used_as_bearer(self, api, user):
        expect_unauthorized(accounts(api, user[1]))

    def test_the_ui_stays_public(self, api):
        assert api.get("/").status_code == 200


class TestRefresh:
    def test_rotates_the_refresh_token(self, api, user):
        _, old = user
        access_token, new = signed_in(refresh(api, old))
        assert new != old
        assert accounts(api, access_token).status_code == 200

    def test_reusing_a_rotated_token_revokes_the_whole_session(self, api, user):
        first_access, old = user
        second_access, new = signed_in(refresh(api, old))

        expect_unauthorized(refresh(api, old))
        expect_unauthorized(refresh(api, new))
        expect_unauthorized(accounts(api, first_access))
        expect_unauthorized(accounts(api, second_access))

    def test_reuse_does_not_affect_other_sessions(self, api, user):
        _, old = user
        other_access, other_refresh = signed_in(login(api))
        signed_in(refresh(api, old))
        refresh(api, old)
        assert accounts(api, other_access).status_code == 200
        assert refresh(api, other_refresh).status_code == 200

    @pytest.mark.parametrize("token", [None, "unknown-token"])
    def test_requires_a_known_cookie(self, api, user, token):
        expect_unauthorized(refresh(api, token))

    def test_expires_thirty_days_after_it_was_issued(self, api, user, monkeypatch):
        _, refresh_token = user
        issued = rows("SELECT expires_at FROM refresh_tokens")[0]["expires_at"] - REFRESH_TTL
        monkeypatch.setattr(clock, "now", lambda: issued + REFRESH_TTL)
        expect_unauthorized(refresh(api, refresh_token))
        monkeypatch.setattr(clock, "now", lambda: issued + REFRESH_TTL - 1)
        assert refresh(api, refresh_token).status_code == 200

    def test_each_rotation_extends_the_session(self, api, user, monkeypatch):
        _, refresh_token = user
        start = int(time.time())
        monkeypatch.setattr(clock, "now", lambda: start + REFRESH_TTL - 10)
        _, refresh_token = signed_in(refresh(api, refresh_token))
        monkeypatch.setattr(clock, "now", lambda: start + REFRESH_TTL + 10)
        assert refresh(api, refresh_token).status_code == 200


class TestLogout:
    def test_ends_the_session_immediately_and_clears_the_cookie(self, api, user):
        access_token, refresh_token = user
        response = logout(api, refresh_token)

        assert response.status_code == 200
        cookie = response.headers["set-cookie"].lower()
        assert 'refresh_token=""' in cookie and "max-age=0" in cookie and "path=/api/auth" in cookie
        expect_unauthorized(accounts(api, access_token))
        expect_unauthorized(refresh(api, refresh_token))

    def test_only_ends_its_own_session(self, api, user):
        _, refresh_token = user
        other_access, other_refresh = signed_in(login(api))
        logout(api, refresh_token)
        assert accounts(api, other_access).status_code == 200
        assert refresh(api, other_refresh).status_code == 200

    @pytest.mark.parametrize("token", [None, "unknown-token"])
    def test_is_harmless_without_a_valid_session(self, api, user, token):
        api.cookies.clear()
        response = api.post("/api/auth/logout", headers={"Cookie": f"refresh_token={token}"} if token else {})
        assert response.status_code == 200
        assert accounts(api, user[0]).status_code == 200
