import json
import sqlite3
from typing import Optional


def get(conn: sqlite3.Connection, account_id: int) -> Optional[dict]:
    row = conn.execute("SELECT mapping FROM import_profiles WHERE account_id = ?", (account_id,)).fetchone()
    return json.loads(row["mapping"]) if row else None


def save(conn: sqlite3.Connection, account_id: int, mapping: dict) -> None:
    conn.execute("INSERT OR REPLACE INTO import_profiles (account_id, mapping) VALUES (?, ?)",
                 (account_id, json.dumps(mapping)))
