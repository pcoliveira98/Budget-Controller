import sqlite3
from dataclasses import dataclass

from ..database.ownership import claim_unowned
from ..database.seed import seed_user
from ..errors import ConflictError, ForbiddenError, TooManyRequestsError, UnauthorizedError
from ..repositories import sessions, users
from ..security import clock
from ..security.passwords import hash_password, verify_password
from ..security.throttle import Throttle
from ..security.tokens import REFRESH_TTL, create_access_token, decode_access_token, hash_token, new_refresh_token
from ..settings import allowed_emails

INVALID_CREDENTIALS = "E-mail ou senha inválidos."
SESSION_EXPIRED = "Sessão expirada. Entre novamente."
TOO_MANY_ATTEMPTS = "Muitas tentativas. Tente novamente em alguns minutos."
SIGN_UP_CLOSED = "Cadastro não permitido para este e-mail."
WRONG_PASSWORD = "Senha incorreta."

login_throttle = Throttle(limit=5, window=15 * 60)
address_throttle = Throttle(limit=20, window=15 * 60)
signup_throttle = Throttle(limit=5, window=60 * 60)
THROTTLES = (login_throttle, address_throttle, signup_throttle)


@dataclass(frozen=True)
class SignedIn:
    access_token: str
    refresh_token: str
    user: dict


def register(conn: sqlite3.Connection, email: str, password: str, address: str) -> SignedIn:
    if signup_throttle.blocked(address):
        raise TooManyRequestsError(TOO_MANY_ATTEMPTS)
    signup_throttle.record(address)
    if not _may_sign_up(conn, email):
        raise ForbiddenError(SIGN_UP_CLOSED)
    if users.get_by_email(conn, email):
        raise ConflictError("E-mail já cadastrado.")
    user_id = users.create(conn, email, hash_password(password))
    _prepare_data(conn, user_id)
    return _start_session(conn, {"id": user_id, "email": email})


def login(conn: sqlite3.Connection, email: str, password: str, address: str) -> SignedIn:
    user = _check_password(conn, email, password, address)
    if not user:
        raise UnauthorizedError(INVALID_CREDENTIALS)
    sessions.delete_expired_tokens(conn, clock.now())
    return _start_session(conn, {"id": user["id"], "email": user["email"]})


def confirm_password(conn: sqlite3.Connection, email: str, password: str, address: str) -> None:
    """Asked before irreversible actions, so a stolen access token alone cannot perform them."""
    if not _check_password(conn, email, password, address):
        raise ForbiddenError(WRONG_PASSWORD)


def refresh(conn: sqlite3.Connection, refresh_token: str | None) -> SignedIn:
    token_hash = hash_token(refresh_token or "")
    token = sessions.find_refresh_token(conn, token_hash)
    if not token or token["revoked_at"] is not None or token["expires_at"] <= clock.now():
        raise UnauthorizedError(SESSION_EXPIRED)
    if not sessions.mark_used(conn, token_hash, clock.now()):
        sessions.revoke(conn, token["session_id"], clock.now())
        conn.commit()  # keep the revocation even though this request fails
        raise UnauthorizedError(SESSION_EXPIRED)
    return _issue(conn, users.get(conn, token["user_id"]), token["session_id"])


def logout(conn: sqlite3.Connection, refresh_token: str | None) -> None:
    token = sessions.find_refresh_token(conn, hash_token(refresh_token or ""))
    if token:
        sessions.revoke(conn, token["session_id"], clock.now())


def authenticate(conn: sqlite3.Connection, access_token: str | None) -> dict:
    claims = decode_access_token(access_token) if access_token else None
    if not claims or not sessions.is_active(conn, claims["sid"], int(claims["sub"])):
        raise UnauthorizedError(SESSION_EXPIRED)
    return users.get(conn, int(claims["sub"]))


def _check_password(conn: sqlite3.Connection, email: str, password: str, address: str) -> dict | None:
    """Failures lock an e-mail only for the address they came from, so others cannot lock its owner out."""
    attempt = f"{address} {email}"
    if login_throttle.blocked(attempt) or address_throttle.blocked(address):
        raise TooManyRequestsError(TOO_MANY_ATTEMPTS)
    user = users.get_by_email(conn, email)
    if not verify_password(password, user and user["password_hash"]):
        login_throttle.record(attempt)
        address_throttle.record(address)
        return None
    login_throttle.reset(attempt)
    return user


def _may_sign_up(conn: sqlite3.Connection, email: str) -> bool:
    """Checked before looking the e-mail up, so people outside the list learn nothing about who is signed up."""
    allowed = allowed_emails()
    if not allowed:
        return users.count(conn) == 0
    return "*" in allowed or email in allowed


def _prepare_data(conn: sqlite3.Connection, user_id: int) -> None:
    """The first user takes over data created before sign-in existed; everyone else starts from defaults."""
    is_first = users.count(conn) == 1
    if not (is_first and claim_unowned(conn, user_id)):
        seed_user(conn, user_id)


def _start_session(conn: sqlite3.Connection, user: dict) -> SignedIn:
    return _issue(conn, user, sessions.create(conn, user["id"], clock.now()))


def _issue(conn: sqlite3.Connection, user: dict, session_id: int) -> SignedIn:
    now = clock.now()
    refresh_token = new_refresh_token()
    sessions.add_refresh_token(conn, session_id, hash_token(refresh_token), now + REFRESH_TTL)
    return SignedIn(create_access_token(user["id"], session_id, now), refresh_token, user)
