import base64
import json
import time

import jwt
import pytest

from backend import settings
from backend.database import connection
from backend.security import tokens
from backend.security.passwords import hash_password, verify_password
from backend.security.throttle import Throttle


def sign(claims, key=None):
    return jwt.encode(claims, key or settings.jwt_secret(), algorithm="HS256")


def valid_claims(**overrides):
    now = int(time.time())
    return {"sub": "7", "sid": 3, "type": "access", "iat": now, "exp": now + 60, **overrides}


def unsigned(claims):
    encode = lambda part: base64.urlsafe_b64encode(json.dumps(part).encode()).rstrip(b"=").decode()  # noqa: E731
    return f"{encode({'alg': 'none', 'typ': 'JWT'})}.{encode(claims)}."


def tampered():
    header, payload, signature = tokens.create_access_token(7, 3, int(time.time())).split(".")
    forged = base64.urlsafe_b64encode(json.dumps(valid_claims(sub="1")).encode()).rstrip(b"=").decode()
    return f"{header}.{forged}.{signature}"


class TestPasswords:
    def test_hashes_are_salted_argon2_and_verifiable(self):
        first, second = hash_password("correct horse"), hash_password("correct horse")
        assert first != second
        assert first.startswith("$argon2id$") and "correct horse" not in first
        assert verify_password("correct horse", first)

    @pytest.mark.parametrize("password, stored", [
        ("wrong horse", hash_password("correct horse")),
        ("correct horse", None),
        ("correct horse", "not-a-hash"),
        ("correct horse", "$argon2id$v=19$m=65536,t=3,p=4$broken"),
    ])
    def test_rejects_wrong_passwords_missing_users_and_corrupt_hashes(self, password, stored):
        assert verify_password(password, stored) is False


class TestAccessTokens:
    def test_round_trip_carries_user_and_session(self):
        now = int(time.time())
        claims = tokens.decode_access_token(tokens.create_access_token(7, 3, now))
        assert (claims["sub"], claims["sid"], claims["exp"]) == ("7", 3, now + tokens.ACCESS_TTL)

    def test_lives_five_minutes(self):
        assert tokens.ACCESS_TTL == 300
        expired = tokens.create_access_token(7, 3, int(time.time()) - tokens.ACCESS_TTL - 1)
        assert tokens.decode_access_token(expired) is None

    @pytest.mark.parametrize("token", [
        pytest.param(lambda: sign(valid_claims(), key="another-secret-that-is-long-enough"), id="foreign key"),
        pytest.param(lambda: unsigned(valid_claims()), id="alg none"),
        pytest.param(tampered, id="tampered payload"),
        pytest.param(lambda: sign(valid_claims(type="refresh")), id="wrong type"),
        pytest.param(lambda: sign({k: v for k, v in valid_claims().items() if k != "sid"}), id="no session"),
        pytest.param(lambda: sign({k: v for k, v in valid_claims().items() if k != "exp"}), id="no expiry"),
        pytest.param(lambda: "not.a.token", id="garbage"),
    ])
    def test_rejects_forged_or_incomplete_tokens(self, token):
        assert tokens.decode_access_token(token()) is None


class TestRefreshTokens:
    def test_are_random_and_lives_thirty_days(self):
        first, second = tokens.new_refresh_token(), tokens.new_refresh_token()
        assert first != second and len(first) >= 43
        assert tokens.REFRESH_TTL == 30 * 24 * 60 * 60

    def test_are_stored_as_sha256(self):
        token = tokens.new_refresh_token()
        assert tokens.hash_token(token) == tokens.hash_token(token)
        assert len(tokens.hash_token(token)) == 64 and token not in tokens.hash_token(token)


class TestThrottle:
    def test_blocks_a_key_after_the_limit_until_the_window_passes(self):
        now = [0.0]
        throttle = Throttle(limit=2, window=60, clock=lambda: now[0])
        throttle.record("a")
        assert not throttle.blocked("a")
        throttle.record("a")
        assert throttle.blocked("a")
        assert not throttle.blocked("b")
        now[0] = 60.0
        assert not throttle.blocked("a")

    def test_reset_and_clear_forget_failures(self):
        throttle = Throttle(limit=1, window=60)
        throttle.record("a")
        throttle.record("b")
        throttle.reset("a")
        assert not throttle.blocked("a") and throttle.blocked("b")
        throttle.clear()
        assert not throttle.blocked("b")

    def test_forgets_expired_keys_once_it_tracks_too_many(self):
        now = [0.0]
        throttle = Throttle(limit=1, window=60, clock=lambda: now[0], max_keys=2)
        throttle.record("old")
        now[0] = 61.0
        throttle.record("a")
        throttle.record("b")
        assert len(throttle) == 2
        assert throttle.blocked("a") and throttle.blocked("b")


class TestSecret:
    def test_generates_a_private_secret_once_when_none_is_configured(self, tmp_path, monkeypatch):
        monkeypatch.delenv("JWT_SECRET")
        monkeypatch.setattr(connection, "DB_PATH", tmp_path / "data" / "finance.db")
        secret = settings.jwt_secret()
        stored = tmp_path / "data" / "jwt-secret"
        assert len(secret) >= 64 and secret == settings.jwt_secret() == stored.read_text()
        assert stored.stat().st_mode & 0o777 == 0o600

    def test_prefers_the_configured_secret(self, monkeypatch):
        monkeypatch.setenv("JWT_SECRET", "configured-secret")
        assert settings.jwt_secret() == "configured-secret"
