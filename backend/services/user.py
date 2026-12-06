import json
import sqlite3
from datetime import datetime, timezone

from ..repositories import export, users
from ..security import clock
from . import auth


def export_data(conn: sqlite3.Connection, user_id: int) -> dict:
    """Everything the user owns, in a format other tools can read. Amounts are in cents."""
    rows = export.owned_rows(conn, user_id)
    profiles = [{**profile, "mapping": json.loads(profile["mapping"])} for profile in rows["import_profiles"]]
    return {
        "exported_at": datetime.fromtimestamp(clock.now(), timezone.utc).isoformat(),
        "amounts_in": "cents",
        "user": export.user(conn, user_id),
        **rows,
        "import_profiles": profiles,
    }


def delete_account(conn: sqlite3.Connection, user: dict, password: str, address: str) -> None:
    auth.confirm_password(conn, user["email"], password, address)
    users.delete(conn, user["id"])
