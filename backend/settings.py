import os
import secrets
from functools import cache
from pathlib import Path

from .database import connection

COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "true").lower() != "false"


def jwt_secret() -> str:
    return os.environ.get("JWT_SECRET") or _stored_secret(connection.DB_PATH.parent / "jwt-secret")


@cache
def _stored_secret(path: Path) -> str:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_urlsafe(64))
        path.chmod(0o600)
    return path.read_text().strip()


def allowed_emails() -> frozenset[str]:
    """E-mails that may sign up. Empty: only the first account. "*": anyone."""
    emails = os.environ.get("ALLOWED_EMAILS", "").split(",")
    return frozenset(email.strip().lower() for email in emails if email.strip())
