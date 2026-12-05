import pytest


@pytest.fixture
def transport(make_category):
    return make_category("Transport")


def categories_by_description(client):
    return {t["description"]: t["category_id"] for t in client.get("/api/transactions").json()}


def test_create_trims_pattern_and_lists_category(client, transport):
    client.post("/api/rules", json={"pattern": "  uber ", "category_id": transport})

    rule = client.get("/api/rules").json()[0]
    assert (rule["pattern"], rule["category_name"], rule["category_type"]) == ("uber", "Transport", "expense")


def test_pattern_needs_two_characters(client, transport):
    assert client.post("/api/rules", json={"pattern": "u", "category_id": transport}).status_code == 422


def test_update_and_missing_rule(client, transport, make_category):
    rule = client.post("/api/rules", json={"pattern": "uber", "category_id": transport}).json()["id"]
    other = make_category("Food")

    assert client.put(f"/api/rules/{rule}", json={"pattern": "ifood", "category_id": other}).status_code == 200
    assert client.get("/api/rules").json()[0]["pattern"] == "ifood"
    assert client.put("/api/rules/999", json={"pattern": "x1", "category_id": other}).status_code == 404


def test_delete(client, transport):
    rule = client.post("/api/rules", json={"pattern": "uber", "category_id": transport}).json()["id"]
    client.delete(f"/api/rules/{rule}")
    assert client.get("/api/rules").json() == []


def test_rules_are_removed_with_their_category(client, transport):
    client.post("/api/rules", json={"pattern": "uber", "category_id": transport})
    client.delete(f"/api/categories/{transport}")
    assert client.get("/api/rules").json() == []


def test_apply_only_fills_uncategorized_entries_of_matching_type(
        client, transport, make_category, make_account, make_transaction):
    manual = make_category("Manual choice")
    bank = make_account()
    make_transaction(bank, 100, description="UBER *TRIP")
    make_transaction(bank, 100, description="Uber chosen by hand", category_id=manual)
    make_transaction(bank, 100, "income", description="Uber refund")
    make_transaction(bank, 100, description="Pharmacy")
    client.post("/api/rules", json={"pattern": "uber", "category_id": transport})

    assert client.post("/api/rules/apply").json() == {"updated": 1}
    assert categories_by_description(client) == {
        "UBER *TRIP": transport, "Uber chosen by hand": manual, "Uber refund": None, "Pharmacy": None,
    }
