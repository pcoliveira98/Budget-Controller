import sqlite3

from ..recurrence import month_range
from ..repositories import reports
from . import recurring

HISTORY_MONTHS = 12
TOP_EXPENSES = 5
UNCATEGORIZED = {"name": "Sem categoria", "color": "#a1a1aa"}


def monthly_summary(conn: sqlite3.Connection, user_id: int, month: str) -> dict:
    """Totals include the entries recurrences will still create in the month, which are also given apart."""
    upcoming = recurring.projected(conn, user_id, None, month_range(month)[1])
    in_month = [entry for entry in upcoming if entry["date"].startswith(month)]
    projected_income = _total(in_month, "income")
    projected_expenses = _total(in_month, "expense")
    totals = reports.month_totals(conn, user_id, month)
    income = totals["income"] + projected_income
    expenses = totals["expenses"] + projected_expenses
    net_worth = reports.net_worth(conn, user_id)
    return {
        "income": income,
        "expenses": expenses,
        "projected_income": projected_income,
        "projected_expenses": projected_expenses,
        "month_balance": income - expenses,
        "net_worth": net_worth,
        "projected_net_worth": net_worth + _total(upcoming, "income") - _total(upcoming, "expense"),
        "by_category": _by_category(reports.expenses_by_category(conn, user_id, month), in_month),
        "history": _history(reports.monthly_history(conn, user_id, month, HISTORY_MONTHS), upcoming),
        "top_expenses": _top_expenses(reports.top_expenses(conn, user_id, month, TOP_EXPENSES), in_month),
    }


def _total(entries: list[dict], entry_type: str) -> int:
    return sum(entry["amount"] for entry in entries if entry["type"] == entry_type)


def _by_category(rows: list[dict], upcoming: list[dict]) -> list[dict]:
    totals = {row["category_id"]: row for row in rows}
    for entry in upcoming:
        if entry["type"] == "expense":
            row = totals.setdefault(entry["category_id"], {"category_id": entry["category_id"], "total": 0,
                                                           "name": entry["category_name"],
                                                           "color": entry["category_color"]})
            row["total"] += entry["amount"]
    return [{**row, "name": row["name"] or UNCATEGORIZED["name"], "color": row["color"] or UNCATEGORIZED["color"]}
            for row in sorted(totals.values(), key=lambda row: row["total"], reverse=True)]


def _history(rows: list[dict], upcoming: list[dict]) -> list[dict]:
    months = {row["month"]: {**row, "projected_income": 0, "projected_expenses": 0} for row in rows}
    for entry in upcoming:
        month = entry["date"][:7]
        row = months.setdefault(month, {"month": month, "income": 0, "expenses": 0, "projected_income": 0,
                                        "projected_expenses": 0})
        field = "income" if entry["type"] == "income" else "expenses"
        row[field] += entry["amount"]
        row[f"projected_{field}"] += entry["amount"]
    return sorted(months.values(), key=lambda row: row["month"])[-HISTORY_MONTHS:]


def _top_expenses(rows: list[dict], upcoming: list[dict]) -> list[dict]:
    projected = [{"date": entry["date"], "description": entry["description"], "amount": entry["amount"],
                  "category_name": entry["category_name"], "projected": True}
                 for entry in upcoming if entry["type"] == "expense"]
    return sorted(rows + projected, key=lambda expense: expense["amount"], reverse=True)[:TOP_EXPENSES]
