import sqlite3
from typing import Optional

from ..categorization import Categorizer
from ..repositories import import_profiles, transactions
from ..statements import StatementEntry, parse_statement
from .references import check_references, require_account
from .rules import load_categorizer


class DuplicateChecker:
    """Flags entries already imported into the account and entries that look like ones typed by hand."""

    def __init__(self, imported_ids: set[str], manual_keys: set[tuple]):
        self._imported_ids = imported_ids
        self._manual_keys = manual_keys

    def is_duplicate(self, entry: StatementEntry) -> bool:
        return entry.external_id in self._imported_ids

    def is_possible_duplicate(self, entry: StatementEntry) -> bool:
        return (entry.date.isoformat(), entry.amount, entry.type) in self._manual_keys


def preview_entry(entry: StatementEntry, categorizer: Categorizer, duplicates: DuplicateChecker) -> dict:
    return {
        **entry.to_dict(),
        "category_id": categorizer.categorize(entry.description, entry.type),
        "duplicate": duplicates.is_duplicate(entry),
        "possible_duplicate": duplicates.is_possible_duplicate(entry),
    }


def get_profile(conn: sqlite3.Connection, user_id: int, account_id: int) -> Optional[dict]:
    require_account(conn, user_id, account_id)
    return import_profiles.get(conn, account_id)


def preview_import(conn: sqlite3.Connection, user_id: int, account_id: int, filename: str, raw: bytes,
                   mapping: Optional[dict] = None) -> dict:
    require_account(conn, user_id, account_id)
    statement = parse_statement(filename, raw, mapping or import_profiles.get(conn, account_id))
    categorizer = load_categorizer(conn, user_id)
    duplicates = DuplicateChecker(transactions.imported_ids(conn, account_id), transactions.manual_keys(conn, account_id))
    return {
        "format": statement.format,
        "entries": [preview_entry(entry, categorizer, duplicates) for entry in statement.entries],
        "columns": statement.columns,
        "mapping": statement.mapping,
        "skipped": statement.skipped,
    }


def commit_import(conn: sqlite3.Connection, user_id: int, account_id: int, entries: list[dict],
                  mapping: Optional[dict] = None) -> dict:
    require_account(conn, user_id, account_id)
    check_references(conn, user_id, category_ids=[entry["category_id"] for entry in entries])
    inserted = sum(transactions.insert_imported(conn, user_id, account_id, entry) for entry in entries)
    if mapping:
        import_profiles.save(conn, account_id, mapping)
    return {"inserted": inserted, "ignored": len(entries) - inserted}
