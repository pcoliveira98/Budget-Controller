"""User input must reach SQLite only as data, never as part of a statement."""
import pytest

PAYLOADS = [
    "' OR '1'='1",
    "'; DROP TABLE transactions; --",
    '" OR ""="',
    "1) OR (1=1",
    "x' UNION SELECT id, email, password_hash FROM users --",
    "Robert'); DELETE FROM accounts WHERE ('1'='1",
]
MONTH = "2026-03"
OWNER_EMAIL = "owner@example.com"


def entry(account_id, description, category_id=None):
    return {"account_id": account_id, "category_id": category_id, "amount": 1000, "type": "expense",
            "date": f"{MONTH}-10", "description": description}


def created(response):
    assert response.status_code == 201, response.text
    return response.json()["id"]


def everything_seen_by(client):
    paths = ["/api/accounts", "/api/categories", "/api/rules", "/api/transactions", f"/api/summary?month={MONTH}"]
    return {path: client.get(path).json() for path in paths}


@pytest.fixture
def bystander(other_client):
    """Another user's data, which no payload may reveal, change or delete."""
    account = created(other_client.post("/api/accounts", json={"name": "Bystander bank"}))
    created(other_client.post("/api/transactions", json=entry(account, "Bystander entry")))
    return everything_seen_by(other_client)


def assert_untouched(other_client, bystander):
    assert everything_seen_by(other_client) == bystander


@pytest.mark.parametrize("payload", PAYLOADS)
def test_text_fields_are_stored_verbatim(client, other_client, bystander, payload):
    account = created(client.post("/api/accounts", json={"name": payload}))
    category = created(client.post("/api/categories", json={"name": payload, "type": "expense"}))
    created(client.post("/api/transactions", json=entry(account, payload, category)))
    created(client.post("/api/rules", json={"pattern": payload, "category_id": category}))

    assert payload in [a["name"] for a in client.get("/api/accounts").json()]
    assert payload in [c["name"] for c in client.get("/api/categories").json()]
    assert [r["pattern"] for r in client.get("/api/rules").json()] == [payload]
    [stored] = client.get("/api/transactions").json()
    assert (stored["description"], stored["account_name"], stored["category_name"]) == (payload, payload, payload)
    assert_untouched(other_client, bystander)


@pytest.mark.parametrize("payload", PAYLOADS)
def test_updates_store_payloads_verbatim(client, make_account, other_client, bystander, payload):
    account = make_account("Bank")
    transaction = created(client.post("/api/transactions", json=entry(account, "Plain")))

    assert client.put(f"/api/accounts/{account}", json={"name": payload}).status_code == 200
    assert client.put(f"/api/transactions/{transaction}", json=entry(account, payload)).status_code == 200

    [stored] = client.get("/api/transactions").json()
    assert (stored["description"], stored["account_name"]) == (payload, payload)
    assert_untouched(other_client, bystander)


@pytest.mark.parametrize("payload", PAYLOADS)
def test_search_matches_payloads_only_as_text(client, make_account, other_client, bystander, payload):
    account = make_account()
    created(client.post("/api/transactions", json=entry(account, "Plain")))
    created(client.post("/api/transactions", json=entry(account, f"before {payload} after")))

    found = client.get("/api/transactions", params={"search": payload}).json()

    assert [t["description"] for t in found] == [f"before {payload} after"]
    assert other_client.get("/api/transactions", params={"search": payload}).json() == []
    assert_untouched(other_client, bystander)


@pytest.mark.parametrize("payload", PAYLOADS)
def test_month_filters_treat_payloads_as_a_month_that_has_no_data(client, make_account, other_client, bystander,
                                                                  payload):
    created(client.post("/api/transactions", json=entry(make_account(), "Mine")))
    month = f"{MONTH}{payload}"

    assert client.get("/api/transactions", params={"month": month}).json() == []
    summary = client.get("/api/summary", params={"month": month}).json()
    assert (summary["income"], summary["expenses"], summary["by_category"], summary["top_expenses"]) == (0, 0, [], [])
    assert_untouched(other_client, bystander)


@pytest.mark.parametrize("payload", PAYLOADS)
def test_id_parameters_reject_payloads(client, make_account, other_client, bystander, payload):
    account = make_account()
    transaction = created(client.post("/api/transactions", json=entry(account, "Mine")))
    before = everything_seen_by(client)

    for method, path, params in [
        ("GET", "/api/transactions", {"account_id": f"{account}{payload}"}),
        ("GET", "/api/transactions", {"category_id": payload}),
        ("DELETE", f"/api/transactions/{transaction}{payload}", None),
        ("DELETE", f"/api/accounts/{account}{payload}", None),
        ("GET", f"/api/import/profile/{account}{payload}", None),
    ]:
        assert client.request(method, path, params=params).status_code in (404, 422), path

    assert everything_seen_by(client) == before
    assert_untouched(other_client, bystander)


@pytest.mark.parametrize("payload", PAYLOADS)
def test_imported_entries_store_payloads_verbatim(client, make_account, other_client, bystander, payload):
    account = make_account()
    imported = {"date": f"{MONTH}-11", "amount": 500, "type": "expense", "description": payload,
                "external_id": payload}
    body = {"account_id": account, "entries": [imported], "mapping": {"note": payload}}

    assert client.post("/api/import/commit", json=body).json() == {"inserted": 1, "ignored": 0}
    assert client.post("/api/import/commit", json=body).json() == {"inserted": 0, "ignored": 1}

    assert [t["description"] for t in client.get("/api/transactions").json()] == [payload]
    assert client.get(f"/api/import/profile/{account}").json() == {"mapping": {"note": payload}}
    assert_untouched(other_client, bystander)


@pytest.mark.parametrize("payload", PAYLOADS)
def test_sign_in_payloads_never_bypass_the_password(client, other_client, bystander, payload):
    attempts = [
        {"email": OWNER_EMAIL, "password": payload},
        {"email": f"{OWNER_EMAIL}{payload}", "password": payload},
        {"email": payload, "password": payload},
        {"email": f"{OWNER_EMAIL}'--", "password": "anything"},
    ]
    for credentials in attempts:
        response = client.post("/api/auth/login", json=credentials)
        assert response.status_code in (401, 422), credentials
        assert "access_token" not in response.json()
    assert_untouched(other_client, bystander)


@pytest.mark.parametrize("payload", PAYLOADS)
def test_payload_passwords_and_emails_work_as_plain_text(anonymous_client, payload):
    credentials = {"email": "o'brien--@example.com", "password": f"{payload}-long-enough"}

    assert anonymous_client.post("/api/auth/register", json=credentials).status_code == 201
    response = anonymous_client.post("/api/auth/login", json=credentials)

    assert response.status_code == 200
    assert response.json()["user"]["email"] == credentials["email"]
    wrong = anonymous_client.post("/api/auth/login", json={**credentials, "password": payload})
    assert wrong.status_code == 401
