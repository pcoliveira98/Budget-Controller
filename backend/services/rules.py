import sqlite3

from ..categorization import Categorizer, Rule
from ..errors import NotFoundError
from ..repositories import rules as repository
from ..repositories import transactions
from .references import check_references

NOT_FOUND = "Regra não encontrada"


def list_rules(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    return repository.list_with_category(conn, user_id)


def create_rule(conn: sqlite3.Connection, user_id: int, rule: dict) -> int:
    check_references(conn, user_id, category_ids=[rule["category_id"]])
    return repository.create(conn, user_id, rule)


def update_rule(conn: sqlite3.Connection, user_id: int, rule_id: int, rule: dict) -> None:
    check_references(conn, user_id, category_ids=[rule["category_id"]])
    if not repository.update(conn, user_id, rule_id, rule):
        raise NotFoundError(NOT_FOUND)


def delete_rule(conn: sqlite3.Connection, user_id: int, rule_id: int) -> None:
    if not repository.delete(conn, user_id, rule_id):
        raise NotFoundError(NOT_FOUND)


def load_categorizer(conn: sqlite3.Connection, user_id: int) -> Categorizer:
    return Categorizer(Rule(**row) for row in repository.list_for_matching(conn, user_id))


def categorize_uncategorized(conn: sqlite3.Connection, user_id: int) -> int:
    """Fills only entries without a category, so manual choices are never overwritten."""
    categorizer = load_categorizer(conn, user_id)
    matches = {t["id"]: categorizer.categorize(t["description"], t["type"])
               for t in transactions.uncategorized(conn, user_id)}
    found = {transaction_id: category_id for transaction_id, category_id in matches.items() if category_id}
    transactions.set_categories(conn, found)
    return len(found)
