from typing import Optional


def entry_filters(alias: str, user_id: int, account_id: Optional[int] = None, category_id: Optional[int] = None,
                  text: Optional[str] = None) -> tuple[str, list]:
    """WHERE clause shared by the entries list and the recurring entries projected into it."""
    filters = [
        (f"{alias}.account_id = ?", account_id),
        (f"{alias}.category_id = ?", category_id),
        (f"{alias}.description LIKE ?", f"%{text}%" if text else None),
    ]
    active = [(clause, value) for clause, value in filters if value]
    where = " AND ".join([f"{alias}.user_id = ?", *(clause for clause, _ in active)])
    return where, [user_id, *(value for _, value in active)]
