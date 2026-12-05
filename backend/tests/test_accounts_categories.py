def account(client, account_id):
    return next(a for a in client.get("/api/accounts").json() if a["id"] == account_id)


class TestAccounts:
    def test_balance_is_initial_plus_income_minus_expenses(self, client, make_account, make_transaction):
        bank = make_account(initial_balance=10000)
        make_transaction(bank, 5000, "income")
        make_transaction(bank, 2500, "expense")
        make_transaction(make_account(), 99999, "income")

        assert account(client, bank)["balance"] == 12500

    def test_inactive_accounts_are_listed_last(self, client, make_account):
        make_account("A closed", active=False)
        make_account("Z open")

        names = [a["name"] for a in client.get("/api/accounts").json()]
        assert names.index("Z open") < names.index("A closed")

    def test_update(self, client, make_account):
        bank = make_account()
        response = client.put(f"/api/accounts/{bank}", json={"name": "Renamed", "active": False})

        assert response.status_code == 200
        assert account(client, bank)["name"] == "Renamed"
        assert account(client, bank)["active"] == 0

    def test_update_missing_account(self, client):
        assert client.put("/api/accounts/999", json={"name": "x"}).status_code == 404

    def test_account_with_transactions_cannot_be_deleted(self, client, make_account, make_transaction):
        bank = make_account()
        make_transaction(bank, 100)

        response = client.delete(f"/api/accounts/{bank}")
        assert response.status_code == 409
        assert "Desative" in response.json()["detail"]
        assert account(client, bank)

    def test_empty_account_can_be_deleted(self, client, make_account):
        bank = make_account()
        assert client.delete(f"/api/accounts/{bank}").status_code == 200
        assert all(a["id"] != bank for a in client.get("/api/accounts").json())

    def test_name_is_required(self, client):
        assert client.post("/api/accounts", json={"name": ""}).status_code == 422


class TestCategories:
    def test_rejects_unknown_type(self, client):
        assert client.post("/api/categories", json={"name": "X", "type": "transfer"}).status_code == 422

    def test_update_keeps_budget(self, client, make_category):
        category = make_category()
        client.put(f"/api/categories/{category}", json={"name": "Food", "type": "expense", "monthly_budget": 80000})

        saved = next(c for c in client.get("/api/categories").json() if c["id"] == category)
        assert (saved["name"], saved["monthly_budget"]) == ("Food", 80000)

    def test_update_missing_category(self, client):
        assert client.put("/api/categories/999", json={"name": "X", "type": "expense"}).status_code == 404

    def test_deleting_a_category_uncategorizes_its_transactions(self, client, make_account, make_category, make_transaction):
        category = make_category()
        make_transaction(make_account(), 100, category_id=category)

        assert client.delete(f"/api/categories/{category}").status_code == 200
        transaction = client.get("/api/transactions").json()[0]
        assert transaction["category_id"] is None
