from datetime import date
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
ENTRY_TYPE = "^(income|expense)$"

app = FastAPI(title="Budget Controller")
db.init()


class AccountIn(BaseModel):
    name: str = Field(min_length=1)
    type: str = "checking"
    initial_balance: int = 0
    color: str = "#4f7cff"
    active: bool = True


class CategoryIn(BaseModel):
    name: str = Field(min_length=1)
    type: str = Field(pattern=ENTRY_TYPE)
    color: str = "#888888"
    monthly_budget: Optional[int] = None


class TransactionIn(BaseModel):
    date: date
    amount: int = Field(gt=0)
    type: str = Field(pattern=ENTRY_TYPE)
    description: str = ""
    account_id: int
    category_id: Optional[int] = None


def rows(cursor):
    return [dict(r) for r in cursor.fetchall()]


@app.get("/api/accounts")
def list_accounts():
    with db.connect() as conn:
        return rows(conn.execute("""
            SELECT a.*, a.initial_balance + COALESCE(SUM(
                CASE WHEN t.type='income' THEN t.amount ELSE -t.amount END), 0) AS balance
            FROM accounts a LEFT JOIN transactions t ON t.account_id = a.id
            GROUP BY a.id ORDER BY a.active DESC, a.name"""))


@app.post("/api/accounts", status_code=201)
def create_account(a: AccountIn):
    with db.connect() as conn:
        cur = conn.execute("INSERT INTO accounts (name,type,initial_balance,color,active) VALUES (?,?,?,?,?)",
                           (a.name, a.type, a.initial_balance, a.color, int(a.active)))
        return {"id": cur.lastrowid}


@app.put("/api/accounts/{id}")
def update_account(id: int, a: AccountIn):
    with db.connect() as conn:
        cur = conn.execute("UPDATE accounts SET name=?,type=?,initial_balance=?,color=?,active=? WHERE id=?",
                           (a.name, a.type, a.initial_balance, a.color, int(a.active), id))
        if cur.rowcount == 0:
            raise HTTPException(404, "Conta não encontrada")
    return {"ok": True}


@app.delete("/api/accounts/{id}")
def delete_account(id: int):
    with db.connect() as conn:
        if conn.execute("SELECT 1 FROM transactions WHERE account_id=? LIMIT 1", (id,)).fetchone():
            raise HTTPException(409, "Conta possui lançamentos. Desative-a em vez de excluir.")
        conn.execute("DELETE FROM accounts WHERE id=?", (id,))
    return {"ok": True}


@app.get("/api/categories")
def list_categories():
    with db.connect() as conn:
        return rows(conn.execute("SELECT * FROM categories ORDER BY type, name"))


@app.post("/api/categories", status_code=201)
def create_category(c: CategoryIn):
    with db.connect() as conn:
        cur = conn.execute("INSERT INTO categories (name,type,color,monthly_budget) VALUES (?,?,?,?)",
                           (c.name, c.type, c.color, c.monthly_budget))
        return {"id": cur.lastrowid}


@app.put("/api/categories/{id}")
def update_category(id: int, c: CategoryIn):
    with db.connect() as conn:
        cur = conn.execute("UPDATE categories SET name=?,type=?,color=?,monthly_budget=? WHERE id=?",
                           (c.name, c.type, c.color, c.monthly_budget, id))
        if cur.rowcount == 0:
            raise HTTPException(404, "Categoria não encontrada")
    return {"ok": True}


@app.delete("/api/categories/{id}")
def delete_category(id: int):
    with db.connect() as conn:
        conn.execute("DELETE FROM categories WHERE id=?", (id,))
    return {"ok": True}


@app.get("/api/transactions")
def list_transactions(month: Optional[str] = None, account_id: Optional[int] = None,
                      category_id: Optional[int] = None, search: Optional[str] = None):
    sql = """SELECT t.*, a.name AS account_name, c.name AS category_name, c.color AS category_color
             FROM transactions t JOIN accounts a ON a.id=t.account_id
             LEFT JOIN categories c ON c.id=t.category_id WHERE 1=1"""
    args = []
    if month:
        sql += " AND substr(t.date,1,7)=?"; args.append(month)
    if account_id:
        sql += " AND t.account_id=?"; args.append(account_id)
    if category_id:
        sql += " AND t.category_id=?"; args.append(category_id)
    if search:
        sql += " AND t.description LIKE ?"; args.append(f"%{search}%")
    sql += " ORDER BY t.date DESC, t.id DESC"
    with db.connect() as conn:
        return rows(conn.execute(sql, args))


@app.post("/api/transactions", status_code=201)
def create_transaction(t: TransactionIn):
    with db.connect() as conn:
        cur = conn.execute("""INSERT INTO transactions (date,amount,type,description,account_id,category_id)
                              VALUES (?,?,?,?,?,?)""",
                           (t.date.isoformat(), t.amount, t.type, t.description, t.account_id, t.category_id))
        return {"id": cur.lastrowid}


@app.put("/api/transactions/{id}")
def update_transaction(id: int, t: TransactionIn):
    with db.connect() as conn:
        cur = conn.execute("""UPDATE transactions SET date=?,amount=?,type=?,description=?,account_id=?,category_id=?
                              WHERE id=?""",
                           (t.date.isoformat(), t.amount, t.type, t.description, t.account_id, t.category_id, id))
        if cur.rowcount == 0:
            raise HTTPException(404, "Lançamento não encontrado")
    return {"ok": True}


@app.delete("/api/transactions/{id}")
def delete_transaction(id: int):
    with db.connect() as conn:
        conn.execute("DELETE FROM transactions WHERE id=?", (id,))
    return {"ok": True}


@app.get("/api/summary")
def summary(month: str):
    with db.connect() as conn:
        totals = dict(conn.execute("""SELECT
                COALESCE(SUM(CASE WHEN type='income' THEN amount END),0) AS income,
                COALESCE(SUM(CASE WHEN type='expense' THEN amount END),0) AS expenses
                FROM transactions WHERE substr(date,1,7)=?""", (month,)).fetchone())
        by_category = rows(conn.execute("""
                SELECT COALESCE(c.name,'Sem categoria') AS name, COALESCE(c.color,'#a1a1aa') AS color,
                       SUM(t.amount) AS total
                FROM transactions t LEFT JOIN categories c ON c.id=t.category_id
                WHERE t.type='expense' AND substr(t.date,1,7)=?
                GROUP BY c.id ORDER BY total DESC""", (month,)))
        history = rows(conn.execute("""
                SELECT substr(date,1,7) AS month,
                       SUM(CASE WHEN type='income' THEN amount ELSE 0 END) AS income,
                       SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) AS expenses
                FROM transactions WHERE substr(date,1,7) <= ?
                GROUP BY 1 ORDER BY 1 DESC LIMIT 12""", (month,)))[::-1]
        top_expenses = rows(conn.execute("""
                SELECT t.date, t.description, t.amount, c.name AS category_name
                FROM transactions t LEFT JOIN categories c ON c.id=t.category_id
                WHERE t.type='expense' AND substr(t.date,1,7)=? ORDER BY t.amount DESC LIMIT 5""", (month,)))
        net_worth = conn.execute("""SELECT
                (SELECT COALESCE(SUM(initial_balance),0) FROM accounts) +
                (SELECT COALESCE(SUM(CASE WHEN type='income' THEN amount ELSE -amount END),0) FROM transactions)
                """).fetchone()[0]
    return {**totals, "month_balance": totals["income"] - totals["expenses"], "net_worth": net_worth,
            "by_category": by_category, "history": history, "top_expenses": top_expenses}


@app.middleware("http")
async def no_cache(request, call_next):
    response = await call_next(request)
    if not request.url.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-cache"
    return response


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html")
