"""Every user must only ever see, change or point to their own data."""
import base64

import pytest

from backend.database.seed import DEFAULT_ACCOUNTS, DEFAULT_CATEGORIES

MONTH = "2026-03"
OFX = base64.b64encode(b"""<OFX><BANKTRANLIST>
<STMTTRN><DTPOSTED>20260310<TRNAMT>-10.00<FITID>1<MEMO>UBER
</BANKTRANLIST></OFX>""").decode()


def transaction(account_id, category_id=None, description="Ride"):
    return {"account_id": account_id, "category_id": category_id, "amount": 1000, "type": "expense",
            "date": f"{MONTH}-10", "description": description}


def imported(category_id=None):
    return {"date": f"{MONTH}-11", "amount": 500, "type": "expense", "description": "Imported",
            "category_id": category_id, "external_id": "ofx:1"}


def create(client, path, body):
    response = client.post(path, json=body)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def ids(client, path):
    return {item["id"] for item in client.get(path).json()}


@pytest.fixture
def owner(client):
    account = create(client, "/api/accounts", {"name": "Owner bank", "initial_balance": 100000})
    category = create(client, "/api/categories", {"name": "Owner category", "type": "expense"})
    data = {
        "account": account,
        "category": category,
        "transaction": create(client, "/api/transactions", transaction(account, description="Uber trip")),
        "rule": create(client, "/api/rules", {"pattern": "uber", "category_id": category}),
    }
    assert client.post("/api/import/commit", json={"account_id": account, "entries": [],
                                                   "mapping": {"date_column": 0}}).status_code == 200
    return data


@pytest.fixture
def own(other_client):
    account = create(other_client, "/api/accounts", {"name": "Other bank"})
    category = create(other_client, "/api/categories", {"name": "Other category", "type": "expense"})
    return {
        "account": account,
        "category": category,
        "transaction": create(other_client, "/api/transactions", transaction(account, description="Uber ride")),
        "rule": create(other_client, "/api/rules", {"pattern": "ride", "category_id": category}),
    }


def everything_seen_by(client, owner):
    paths = ["/api/accounts", "/api/categories", "/api/rules", "/api/transactions",
             f"/api/summary?month={MONTH}", f"/api/import/profile/{owner['account']}"]
    return {path: client.get(path).json() for path in paths}


def test_every_new_user_starts_with_separate_defaults(client, other_client):
    assert [a["name"] for a in other_client.get("/api/accounts").json()] == [name for name, *_ in DEFAULT_ACCOUNTS]
    assert len(other_client.get("/api/categories").json()) == len(DEFAULT_CATEGORIES)
    for path in ("/api/accounts", "/api/categories"):
        assert ids(client, path).isdisjoint(ids(other_client, path))


def test_lists_and_reports_show_only_your_own_data(owner, other_client):
    assert owner["account"] not in ids(other_client, "/api/accounts")
    assert owner["category"] not in ids(other_client, "/api/categories")
    assert other_client.get("/api/transactions").json() == []
    assert other_client.get(f"/api/transactions?account_id={owner['account']}").json() == []
    assert other_client.get(f"/api/transactions?category_id={owner['category']}&search=uber").json() == []
    assert other_client.get("/api/rules").json() == []

    summary = other_client.get(f"/api/summary?month={MONTH}").json()
    assert (summary["expenses"], summary["net_worth"]) == (0, 0)
    assert summary["by_category"] == summary["history"] == summary["top_expenses"] == []


FOREIGN_RECORDS = {
    "update account": lambda owner, own: ("PUT", f"/api/accounts/{owner['account']}", {"name": "Taken"}),
    "delete account": lambda owner, own: ("DELETE", f"/api/accounts/{owner['account']}", None),
    "update category": lambda owner, own: ("PUT", f"/api/categories/{owner['category']}",
                                           {"name": "Taken", "type": "expense"}),
    "delete category": lambda owner, own: ("DELETE", f"/api/categories/{owner['category']}", None),
    "update transaction": lambda owner, own: ("PUT", f"/api/transactions/{owner['transaction']}",
                                              transaction(own["account"])),
    "delete transaction": lambda owner, own: ("DELETE", f"/api/transactions/{owner['transaction']}", None),
    "update rule": lambda owner, own: ("PUT", f"/api/rules/{owner['rule']}",
                                       {"pattern": "taken", "category_id": own["category"]}),
    "delete rule": lambda owner, own: ("DELETE", f"/api/rules/{owner['rule']}", None),
    "read import profile": lambda owner, own: ("GET", f"/api/import/profile/{owner['account']}", None),
    "preview into account": lambda owner, own: ("POST", "/api/import/preview",
                                                {"account_id": owner["account"], "filename": "s.ofx", "content": OFX}),
    "import into account": lambda owner, own: ("POST", "/api/import/commit",
                                               {"account_id": owner["account"], "entries": [imported()]}),
}

FOREIGN_REFERENCES = {
    "new entry in account": lambda owner, own: ("POST", "/api/transactions", transaction(owner["account"])),
    "new entry in category": lambda owner, own: ("POST", "/api/transactions",
                                                 transaction(own["account"], owner["category"])),
    "move entry to account": lambda owner, own: ("PUT", f"/api/transactions/{own['transaction']}",
                                                 transaction(owner["account"])),
    "move entry to category": lambda owner, own: ("PUT", f"/api/transactions/{own['transaction']}",
                                                  transaction(own["account"], owner["category"])),
    "new rule": lambda owner, own: ("POST", "/api/rules", {"pattern": "taken", "category_id": owner["category"]}),
    "move rule": lambda owner, own: ("PUT", f"/api/rules/{own['rule']}",
                                     {"pattern": "taken", "category_id": owner["category"]}),
    "import with category": lambda owner, own: ("POST", "/api/import/commit",
                                                {"account_id": own["account"], "entries": [imported(owner["category"])]}),
}


@pytest.mark.parametrize("attempt", FOREIGN_RECORDS.values(), ids=FOREIGN_RECORDS.keys())
def test_records_of_another_user_look_like_they_do_not_exist(client, other_client, owner, own, attempt):
    before = everything_seen_by(client, owner)
    method, path, body = attempt(owner, own)

    response = other_client.request(method, path, json=body)

    assert response.status_code == 404
    assert everything_seen_by(client, owner) == before


@pytest.mark.parametrize("attempt", FOREIGN_REFERENCES.values(), ids=FOREIGN_REFERENCES.keys())
def test_cannot_point_own_data_to_another_users_records(client, other_client, owner, own, attempt):
    before = everything_seen_by(client, owner), everything_seen_by(other_client, own)
    method, path, body = attempt(owner, own)

    response = other_client.request(method, path, json=body)

    assert response.status_code == 400
    assert response.json()["detail"] == "Referência inválida: a conta ou categoria não existe."
    assert (everything_seen_by(client, owner), everything_seen_by(other_client, own)) == before


def test_rules_only_categorize_their_owners_entries(client, other_client, owner, own):
    assert client.post("/api/rules/apply").json() == {"updated": 1}
    assert other_client.post("/api/rules/apply").json() == {"updated": 1}

    [mine] = client.get("/api/transactions").json()
    [theirs] = other_client.get("/api/transactions").json()
    assert (mine["category_id"], theirs["category_id"]) == (owner["category"], own["category"])


def test_import_preview_uses_only_own_rules(client, other_client, owner, own):
    response = other_client.post("/api/import/preview", json={
        "account_id": own["account"], "filename": "s.ofx", "content": OFX})
    assert response.status_code == 200, response.text
    entries = response.json()["entries"]
    assert [(e["description"], e["category_id"]) for e in entries] == [("UBER", None)]
