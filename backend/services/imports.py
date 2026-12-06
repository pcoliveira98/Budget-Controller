import sqlite3
from datetime import date, timedelta
from typing import Optional

from ..categorization import Categorizer
from ..repositories import import_profiles, transactions
from ..statements import StatementEntry, parse_statement
from .references import check_references, require_account
from .rules import load_categorizer

MATCH_WINDOW_DAYS = 5
MAX_AMOUNT_RATIO = 2


class DuplicateChecker:
    """Flags entries already imported into the account and entries that look like ones typed by hand."""

    def __init__(self, imported_ids: set[str], manual_keys: set[tuple]):
        self._imported_ids = imported_ids
        self._manual_keys = manual_keys

    def is_duplicate(self, entry: StatementEntry) -> bool:
        return entry.external_id in self._imported_ids

    def is_possible_duplicate(self, entry: StatementEntry) -> bool:
        return (entry.date.isoformat(), entry.amount, entry.type) in self._manual_keys


def match_recurring(entries: list[tuple[int, StatementEntry]], candidates: list[dict]) -> dict[int, dict]:
    """Pairs statement lines with entries created by recurrences, which may have an estimated amount.

    A pair needs the same type, dates at most MATCH_WINDOW_DAYS apart and amounts at most MAX_AMOUNT_RATIO
    times each other. The closest pairs win and each side is used once. Returns the candidate per line index."""
    pairs = []
    for index, entry in entries:
        for position, candidate in enumerate(candidates):
            days = abs((entry.date - date.fromisoformat(candidate["date"])).days)
            low, high = sorted((entry.amount, candidate["amount"]))
            if entry.type == candidate["type"] and days <= MATCH_WINDOW_DAYS and high <= low * MAX_AMOUNT_RATIO:
                pairs.append(((high - low) / high + days / (MATCH_WINDOW_DAYS + 1), index, position))
    matches, used = {}, set()
    for _, index, position in sorted(pairs):
        if index not in matches and position not in used:
            matches[index] = candidates[position]
            used.add(position)
    return matches


def preview_entry(entry: StatementEntry, categorizer: Categorizer, duplicates: DuplicateChecker,
                  replaces: Optional[dict]) -> dict:
    category_id = replaces and replaces["category_id"]
    return {
        **entry.to_dict(),
        "category_id": category_id or categorizer.categorize(entry.description, entry.type),
        "duplicate": duplicates.is_duplicate(entry),
        "possible_duplicate": not replaces and duplicates.is_possible_duplicate(entry),
        "replaces": replaces and {key: replaces[key] for key in ("id", "date", "description", "amount")},
    }


def _recurring_matches(conn: sqlite3.Connection, account_id: int, entries: list[StatementEntry],
                       duplicates: DuplicateChecker) -> dict[int, dict]:
    fresh = [(index, entry) for index, entry in enumerate(entries) if not duplicates.is_duplicate(entry)]
    if not fresh:
        return {}
    window = timedelta(days=MATCH_WINDOW_DAYS)
    first = min(entry.date for _, entry in fresh) - window
    last = max(entry.date for _, entry in fresh) + window
    return match_recurring(fresh, transactions.unmatched_recurring(conn, account_id, first.isoformat(),
                                                                   last.isoformat()))


def get_profile(conn: sqlite3.Connection, user_id: int, account_id: int) -> Optional[dict]:
    require_account(conn, user_id, account_id)
    return import_profiles.get(conn, account_id)


def preview_import(conn: sqlite3.Connection, user_id: int, account_id: int, filename: str, raw: bytes,
                   mapping: Optional[dict] = None) -> dict:
    require_account(conn, user_id, account_id)
    statement = parse_statement(filename, raw, mapping or import_profiles.get(conn, account_id))
    categorizer = load_categorizer(conn, user_id)
    duplicates = DuplicateChecker(transactions.imported_ids(conn, account_id), transactions.manual_keys(conn, account_id))
    matches = _recurring_matches(conn, account_id, statement.entries, duplicates)
    return {
        "format": statement.format,
        "entries": [preview_entry(entry, categorizer, duplicates, matches.get(index))
                    for index, entry in enumerate(statement.entries)],
        "columns": statement.columns,
        "mapping": statement.mapping,
        "skipped": statement.skipped,
    }


def commit_import(conn: sqlite3.Connection, user_id: int, account_id: int, entries: list[dict],
                  mapping: Optional[dict] = None) -> dict:
    require_account(conn, user_id, account_id)
    check_references(conn, user_id, category_ids=[entry["category_id"] for entry in entries])
    inserted = updated = 0
    for entry in entries:
        if entry.get("replaces_id") and transactions.reconcile(conn, user_id, account_id, entry):
            updated += 1
        elif transactions.insert_imported(conn, user_id, account_id, entry):
            inserted += 1
    if mapping:
        import_profiles.save(conn, account_id, mapping)
    return {"inserted": inserted, "updated": updated, "ignored": len(entries) - inserted - updated}
