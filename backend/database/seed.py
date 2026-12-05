import sqlite3

DEFAULT_CATEGORIES = [
    ("Salário", "income", "#2e9d5b"),
    ("Freelance / Extra", "income", "#4cc38a"),
    ("Rendimentos", "income", "#8fd694"),
    ("Outras receitas", "income", "#b5e3c0"),
    ("Moradia", "expense", "#e5484d"),
    ("Mercado", "expense", "#f76b15"),
    ("Alimentação fora", "expense", "#ffb224"),
    ("Transporte", "expense", "#3e63dd"),
    ("Saúde", "expense", "#12a594"),
    ("Educação", "expense", "#8e4ec6"),
    ("Lazer", "expense", "#d6409f"),
    ("Assinaturas", "expense", "#7c66dc"),
    ("Compras", "expense", "#ad7f58"),
    ("Contas (luz, água, internet)", "expense", "#0090ff"),
    ("Impostos e taxas", "expense", "#6f6e77"),
    ("Outros gastos", "expense", "#a1a1aa"),
]

DEFAULT_ACCOUNTS = [
    ("Carteira", "cash", "#6f6e77"),
]


def is_empty(conn: sqlite3.Connection, table: str) -> bool:
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0


def seed_defaults(conn: sqlite3.Connection) -> None:
    if is_empty(conn, "categories"):
        conn.executemany("INSERT INTO categories (name, type, color) VALUES (?,?,?)", DEFAULT_CATEGORIES)
    if is_empty(conn, "accounts"):
        conn.executemany("INSERT INTO accounts (name, type, color) VALUES (?,?,?)", DEFAULT_ACCOUNTS)
