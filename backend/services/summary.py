import sqlite3

from ..repositories import reports

HISTORY_MONTHS = 12
TOP_EXPENSES = 5


def monthly_summary(conn: sqlite3.Connection, month: str) -> dict:
    totals = reports.month_totals(conn, month)
    return {
        **totals,
        "month_balance": totals["income"] - totals["expenses"],
        "net_worth": reports.net_worth(conn),
        "by_category": reports.expenses_by_category(conn, month),
        "history": reports.monthly_history(conn, month, HISTORY_MONTHS),
        "top_expenses": reports.top_expenses(conn, month, TOP_EXPENSES),
    }
