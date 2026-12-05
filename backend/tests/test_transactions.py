import pytest


@pytest.fixture
def seeded(make_account, make_category, make_transaction):
    bank, wallet = make_account("Bank"), make_account("Wallet")
    food = make_category("Food")
    ids = {
        "market": make_transaction(bank, 1000, date="2026-03-10", description="Market Extra", category_id=food),
        "bakery": make_transaction(wallet, 500, date="2026-03-12", description="Bakery"),
        "salary": make_transaction(bank, 900000, "income", date="2026-02-28", description="Salary"),
    }
    return {"bank": bank, "wallet": wallet, "food": food, **ids}


def listed(client, **params):
    return [t["description"] for t in client.get("/api/transactions", params=params).json()]


class TestFilters:
    def test_by_month_newest_first(self, client, seeded):
        assert listed(client, month="2026-03") == ["Bakery", "Market Extra"]

    def test_by_account_and_category(self, client, seeded):
        assert listed(client, account_id=seeded["wallet"]) == ["Bakery"]
        assert listed(client, category_id=seeded["food"]) == ["Market Extra"]

    def test_by_description_case_insensitive(self, client, seeded):
        assert listed(client, search="extra") == ["Market Extra"]

    def test_includes_account_and_category_names(self, client, seeded):
        market = client.get("/api/transactions", params={"search": "Market"}).json()[0]
        assert (market["account_name"], market["category_name"]) == ("Bank", "Food")


class TestValidation:
    @pytest.mark.parametrize("change", [
        {"amount": 0},
        {"amount": -100},
        {"type": "transfer"},
        {"date": "2026-02-30"},
    ])
    def test_rejects_invalid_entries(self, client, make_account, change):
        body = {"date": "2026-03-01", "amount": 100, "type": "expense", "account_id": make_account(), **change}
        assert client.post("/api/transactions", json=body).status_code == 422

    @pytest.mark.parametrize("change", [{"account_id": 999}, {"category_id": 999}])
    def test_rejects_unknown_references(self, client, make_account, change):
        body = {"date": "2026-03-01", "amount": 100, "type": "expense", "account_id": make_account(), **change}
        response = client.post("/api/transactions", json=body)
        assert response.status_code == 400
        assert "não existe" in response.json()["detail"]


class TestUpdateDelete:
    def test_update(self, client, seeded):
        body = {"date": "2026-04-01", "amount": 2000, "type": "expense", "description": "Moved", "account_id": seeded["wallet"]}
        assert client.put(f"/api/transactions/{seeded['market']}", json=body).status_code == 200
        assert listed(client, month="2026-04") == ["Moved"]

    def test_update_missing(self, client, make_account):
        body = {"date": "2026-04-01", "amount": 1, "type": "expense", "account_id": make_account()}
        assert client.put("/api/transactions/999", json=body).status_code == 404

    def test_delete(self, client, seeded):
        client.delete(f"/api/transactions/{seeded['bakery']}")
        assert "Bakery" not in listed(client)
