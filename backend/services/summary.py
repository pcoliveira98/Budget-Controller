import sqlite3

from ..repositories import reports

HISTORY_MONTHS = 12
TOP_EXPENSES = 5


def monthly_summary(conn: sqlite3.Connection, user_id: int, month: str) -> dict:
    totals = reports.month_totals(conn, user_id, month)
    return {
        **totals,
        "month_balance": totals["income"] - totals["expenses"],
        "net_worth": reports.net_worth(conn, user_id),
        "by_category": reports.expenses_by_category(conn, user_id, month),
        "history": reports.monthly_history(conn, user_id, month, HISTORY_MONTHS),
        "top_expenses": reports.top_expenses(conn, user_id, month, TOP_EXPENSES),
    }
