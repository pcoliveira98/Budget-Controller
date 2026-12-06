"""Oversized or malformed input is rejected before it can exhaust memory or disk."""
import pytest

from backend.main import MAX_BODY_BYTES
from backend.security.body_limit import TOO_LARGE
from backend.statements.models import MAX_DESCRIPTION, StatementEntry

OVERSIZED = b'{"name": "' + b"x" * MAX_BODY_BYTES + b'"}'


def entry(account_id, **fields):
    return {"account_id": account_id, "amount": 1000, "type": "expense", "date": "2026-03-10", **fields}


def imported(**fields):
    return {"date": "2026-03-10", "amount": 1000, "type": "expense", "external_id": "ofx:1", **fields}


def test_rejects_a_body_above_the_limit(client):
    response = client.post("/api/accounts", content=OVERSIZED, headers={"Content-Type": "application/json"})
    assert response.status_code == 413
    assert response.json()["detail"] == TOO_LARGE
    assert response.headers["x-frame-options"] == "DENY"
    assert client.get("/api/accounts").json()[0]["name"] == "Carteira"


def test_rejects_a_chunked_body_above_the_limit(client):
    def chunks():
        for start in range(0, len(OVERSIZED), 65536):
            yield OVERSIZED[start:start + 65536]

    response = client.post("/api/accounts", content=chunks(), headers={"Content-Type": "application/json"})
    assert response.status_code == 413
    assert response.json()["detail"] == TOO_LARGE


def test_rejects_an_oversized_sign_in_before_hashing(anonymous_client):
    body = b'{"email": "a@b.co", "password": "' + b"x" * MAX_BODY_BYTES + b'"}'
    response = anonymous_client.post("/api/auth/login", content=body, headers={"Content-Type": "application/json"})
    assert response.status_code == 413


INVALID = {
    "long account name": ("/api/accounts", lambda ids: {"name": "x" * 101}),
    "unknown account type": ("/api/accounts", lambda ids: {"name": "Bank", "type": "bank"}),
    "color that is not hex": ("/api/accounts", lambda ids: {"name": "Bank", "color": "red"}),
    "color with css": ("/api/categories", lambda ids: {"name": "Food", "type": "expense",
                                                       "color": "#000;background:url(//x)"}),
    "huge initial balance": ("/api/accounts", lambda ids: {"name": "Bank", "initial_balance": 2**63}),
    "long category name": ("/api/categories", lambda ids: {"name": "x" * 101, "type": "expense"}),
    "negative budget": ("/api/categories", lambda ids: {"name": "Food", "type": "expense", "monthly_budget": -1}),
    "long description": ("/api/transactions", lambda ids: entry(ids["account"], description="x" * 501)),
    "amount beyond int64": ("/api/transactions", lambda ids: entry(ids["account"], amount=2**63)),
    "long rule pattern": ("/api/rules", lambda ids: {"pattern": "x" * 101, "category_id": ids["category"]}),
    "long file name": ("/api/import/preview", lambda ids: {"account_id": ids["account"], "filename": "x" * 256,
                                                           "content": ""}),
    "empty external id": ("/api/import/commit", lambda ids: {"account_id": ids["account"],
                                                             "entries": [imported(external_id="")]}),
    "long imported description": ("/api/import/commit", lambda ids: {"account_id": ids["account"],
                                                                     "entries": [imported(description="x" * 501)]}),
}


@pytest.fixture
def ids(make_account, make_category):
    return {"account": make_account(), "category": make_category()}


@pytest.mark.parametrize("path, body", INVALID.values(), ids=INVALID.keys())
def test_rejects_values_outside_the_limits(client, ids, path, body):
    before = client.get("/api/transactions").json(), client.get("/api/accounts").json()
    assert client.post(path, json=body(ids)).status_code == 422
    assert (client.get("/api/transactions").json(), client.get("/api/accounts").json()) == before


def test_accepts_values_at_the_limits(client, ids):
    account = {"name": "x" * 100, "type": "crypto", "color": "#ABCdef", "initial_balance": -(10**13)}
    assert client.post("/api/accounts", json=account).status_code == 201
    transaction = entry(ids["account"], description="x" * 500, amount=10**13)
    assert client.post("/api/transactions", json=transaction).status_code == 201
    assert client.post("/api/rules", json={"pattern": "x" * 100, "category_id": ids["category"]}).status_code == 201


def test_long_statement_descriptions_are_cut_to_fit():
    entry = StatementEntry(None, -100, "word " * 200)
    assert len(entry.description) == MAX_DESCRIPTION
