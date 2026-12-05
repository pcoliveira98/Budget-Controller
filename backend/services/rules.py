import sqlite3

from ..categorization import Categorizer, Rule
from ..errors import NotFoundError
from ..repositories import rules as repository
from ..repositories import transactions


def list_rules(conn: sqlite3.Connection) -> list[dict]:
    return repository.list_with_category(conn)


def create_rule(conn: sqlite3.Connection, rule: dict) -> int:
    return repository.create(conn, rule)


def update_rule(conn: sqlite3.Connection, rule_id: int, rule: dict) -> None:
    if not repository.update(conn, rule_id, rule):
        raise NotFoundError("Regra não encontrada")


def delete_rule(conn: sqlite3.Connection, rule_id: int) -> None:
    repository.delete(conn, rule_id)


def load_categorizer(conn: sqlite3.Connection) -> Categorizer:
    return Categorizer(Rule(**row) for row in repository.list_for_matching(conn))


def categorize_uncategorized(conn: sqlite3.Connection) -> int:
    """Fills only entries without a category, so manual choices are never overwritten."""
    categorizer = load_categorizer(conn)
    matches = {t["id"]: categorizer.categorize(t["description"], t["type"]) for t in transactions.uncategorized(conn)}
    found = {transaction_id: category_id for transaction_id, category_id in matches.items() if category_id}
    transactions.set_categories(conn, found)
    return len(found)
