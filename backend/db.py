import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.environ.get("DATABASE_PATH", Path(__file__).resolve().parent.parent / "data" / "finance.db"))

# Monetary values are stored as integer cents.
SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT NOT NULL DEFAULT 'checking',
    initial_balance INTEGER NOT NULL DEFAULT 0,
    color TEXT NOT NULL DEFAULT '#4f7cff',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('income','expense')),
    color TEXT NOT NULL DEFAULT '#888888',
    monthly_budget INTEGER
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    amount INTEGER NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('income','expense')),
    description TEXT NOT NULL DEFAULT '',
    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE RESTRICT,
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);

CREATE TABLE IF NOT EXISTS rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pattern TEXT NOT NULL,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS import_profiles (
    account_id INTEGER PRIMARY KEY REFERENCES accounts(id) ON DELETE CASCADE,
    mapping TEXT NOT NULL
);
"""

MIGRATIONS = [
    ("transactions", "external_id", "ALTER TABLE transactions ADD COLUMN external_id TEXT"),
]

POST_MIGRATION = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_transactions_external
    ON transactions(account_id, external_id) WHERE external_id IS NOT NULL;
"""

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


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)
        for table, column, sql in MIGRATIONS:
            columns = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
            if column not in columns:
                conn.execute(sql)
        conn.executescript(POST_MIGRATION)
        if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
            conn.executemany("INSERT INTO categories (name, type, color) VALUES (?,?,?)", DEFAULT_CATEGORIES)
        if conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 0:
            conn.executemany("INSERT INTO accounts (name, type, color) VALUES (?,?,?)", DEFAULT_ACCOUNTS)
