import sqlite3
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from .. import recurrence
from ..errors import NotFoundError
from ..repositories import recurring as repository
from ..repositories import transactions
from ..security import clock
from .references import check_references

NOT_FOUND = "Recorrência não encontrada"


def _date(value: Optional[str]) -> Optional[date]:
    return date.fromisoformat(value) if value else None


def _next_date(recurring: dict) -> Optional[str]:
    day = recurrence.next_after(recurring["frequency"], _date(recurring["start_date"]),
                                _date(recurring["generated_until"]), _date(recurring["end_date"]))
    return day.isoformat() if day else None


def list_recurring(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    return [{**item, "next_date": _next_date(item)} for item in repository.list_all(conn, user_id)]


def create_recurring(conn: sqlite3.Connection, user_id: int, recurring: dict) -> int:
    check_references(conn, user_id, recurring["account_id"], [recurring["category_id"]])
    return repository.create(conn, user_id, recurring)


def update_recurring(conn: sqlite3.Connection, user_id: int, recurring_id: int, recurring: dict,
                     update_entries_from: Optional[str] = None) -> None:
    """Changes apply to the next entries. The ones already created stay as they are, except those dated on or
    after `update_entries_from`, which get the new amount, type, description, account and category."""
    check_references(conn, user_id, recurring["account_id"], [recurring["category_id"]])
    if not repository.update(conn, user_id, recurring_id, recurring):
        raise NotFoundError(NOT_FOUND)
    if update_entries_from:
        transactions.update_recurring_entries(conn, user_id, recurring_id, recurring, update_entries_from)


def delete_recurring(conn: sqlite3.Connection, user_id: int, recurring_id: int) -> None:
    """The entries already created are kept."""
    if not repository.delete(conn, user_id, recurring_id):
        raise NotFoundError(NOT_FOUND)


PROJECTED_FIELDS = ("amount", "type", "description", "account_id", "account_name", "category_id", "category_name",
                    "category_color")


def projected(conn: sqlite3.Connection, user_id: int, first: Optional[date], last: date,
              account_id: Optional[int] = None, category_id: Optional[int] = None,
              text: Optional[str] = None) -> list[dict]:
    """The entries the recurrences will still create from `first` (or from now) to `last`, up to their end date."""
    entries = []
    for item in repository.list_all(conn, user_id, account_id, category_id, text):
        bounds = [day for day in (_date(item["generated_until"]), first and first - timedelta(days=1)) if day]
        after = max(bounds) if bounds else None
        end = _date(item["end_date"])
        until = min(last, end) if end else last
        for day in recurrence.dates_between(item["frequency"], _date(item["start_date"]), after, until):
            entries.append({"id": None, "projected": True, "recurring_id": item["id"], "date": day.isoformat(),
                            **{field: item[field] for field in PROJECTED_FIELDS}})
    return entries


def generate_due(conn: sqlite3.Connection, user_id: int, today: date) -> int:
    """Creates the entries due up to the user's `today`. Returns how many were created.

    The browser sends its own date because the server runs in UTC. It may be at most one day past the
    server's, so a wrong clock cannot create entries far in the future."""
    server_today = datetime.fromtimestamp(clock.now(), timezone.utc).date()
    today = min(today, server_today + timedelta(days=1))
    created = 0
    for item in repository.due(conn, user_id, today.isoformat()):
        end = _date(item["end_date"])
        until = min(today, end) if end else today
        for day in recurrence.dates_between(item["frequency"], _date(item["start_date"]),
                                            _date(item["generated_until"]), until):
            created += transactions.insert_recurring(conn, user_id, item, day.isoformat())
        repository.mark_generated(conn, item["id"], today.isoformat())
    return created
