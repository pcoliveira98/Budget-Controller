import hashlib
import secrets

import jwt

from ..settings import jwt_secret

ALGORITHM = "HS256"
ACCESS_TTL = 5 * 60
REFRESH_TTL = 30 * 24 * 60 * 60
REQUIRED_CLAIMS = ["exp", "iat", "sub", "sid", "type"]


def create_access_token(user_id: int, session_id: int, now: int) -> str:
    claims = {"sub": str(user_id), "sid": session_id, "type": "access", "iat": now, "exp": now + ACCESS_TTL}
    return jwt.encode(claims, jwt_secret(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    try:
        claims = jwt.decode(token, jwt_secret(), algorithms=[ALGORITHM], options={"require": REQUIRED_CLAIMS})
    except jwt.InvalidTokenError:
        return None
    return claims if claims["type"] == "access" else None


def new_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
