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


def seed_user(conn: sqlite3.Connection, user_id: int) -> None:
    conn.executemany("INSERT INTO categories (user_id, name, type, color) VALUES (?, ?, ?, ?)",
                     [(user_id, *category) for category in DEFAULT_CATEGORIES])
    conn.executemany("INSERT INTO accounts (user_id, name, type, color) VALUES (?, ?, ?, ?)",
                     [(user_id, *account) for account in DEFAULT_ACCOUNTS])
