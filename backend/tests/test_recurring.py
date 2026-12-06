from contextlib import closing
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from backend.database import connection
from backend.recurrence import dates_between, next_after, nth
from backend.services import recurring as service

TODAY = "2026-03-20"


class TestOccurrences:
    @pytest.mark.parametrize("frequency, start, expected", [
        ("monthly", date(2026, 1, 5), [date(2026, 1, 5), date(2026, 2, 5), date(2026, 3, 5)]),
        ("monthly", date(2026, 1, 31), [date(2026, 1, 31), date(2026, 2, 28), date(2026, 3, 31)]),
        ("monthly", date(2027, 12, 15), [date(2027, 12, 15), date(2028, 1, 15), date(2028, 2, 15)]),
        ("yearly", date(2024, 2, 29), [date(2024, 2, 29), date(2025, 2, 28), date(2026, 2, 28)]),
        ("weekly", date(2026, 2, 26), [date(2026, 2, 26), date(2026, 3, 5), date(2026, 3, 12)]),
    ])
    def test_keeps_the_start_day_or_the_last_day_of_shorter_months(self, frequency, start, expected):
        assert [nth(frequency, start, n) for n in range(3)] == expected

    def test_lists_the_dates_after_the_last_generated_one(self):
        start = date(2026, 1, 10)
        assert dates_between("monthly", start, None, date(2026, 3, 9)) == [date(2026, 1, 10), date(2026, 2, 10)]
        assert dates_between("monthly", start, date(2026, 1, 10), date(2026, 3, 10)) == [date(2026, 2, 10),
                                                                                           date(2026, 3, 10)]
        assert dates_between("monthly", start, None, date(2026, 1, 9)) == []

    def test_finds_the_next_date_until_the_end(self):
        start = date(2026, 1, 10)
        assert next_after("monthly", start, None, None) == start
        assert next_after("monthly", start, date(2026, 3, 20), None) == date(2026, 4, 10)
        assert next_after("monthly", start, date(2026, 3, 20), date(2026, 4, 10)) == date(2026, 4, 10)
        assert next_after("monthly", start, date(2026, 3, 20), date(2026, 4, 9)) is None


def recurring(account_id, category_id=None, **fields):
    return {"description": "Rent", "amount": 150000, "type": "expense", "account_id": account_id,
            "category_id": category_id, "frequency": "monthly", "start_date": "2026-01-05", **fields}


def generate(client, today=TODAY):
    response = client.post("/api/recurring/generate", json={"today": today})
    assert response.status_code == 200, response.text
    return response.json()["created"]


def generated(client):
    return [(t["date"], t["amount"]) for t in client.get("/api/transactions").json() if t["recurring_id"]]


def rows(sql, params=()):
    with closing(connection.connect()) as conn:
        return connection.fetch_all(conn, sql, params)


@pytest.fixture(autouse=True)
def server_today(monkeypatch):
    """The server clock, which caps how far ahead the browser's date may be."""
    def set_today(day):
        moment = datetime.fromisoformat(day).replace(hour=12, tzinfo=timezone.utc).timestamp()
        monkeypatch.setattr(service, "clock", SimpleNamespace(now=lambda: int(moment)))
    set_today(TODAY)
    return set_today


@pytest.fixture
def account(make_account):
    return make_account("Main bank")


@pytest.fixture
def create(client):
    def make(body):
        response = client.post("/api/recurring", json=body)
        assert response.status_code == 201, response.text
        return response.json()["id"]
    return make


class TestGenerate:
    def test_creates_every_entry_due_up_to_today(self, client, account, make_category, create):
        category = make_category("Housing")
        recurring_id = create(recurring(account, category))

        assert generate(client) == 3

        entries = [t for t in client.get("/api/transactions").json() if t["recurring_id"] == recurring_id]
        assert [t["date"] for t in entries] == ["2026-03-05", "2026-02-05", "2026-01-05"]
        assert {(t["amount"], t["type"], t["description"], t["account_id"], t["category_id"]) for t in entries} == {
            (150000, "expense", "Rent", account, category)}

    def test_running_again_creates_nothing(self, client, account, create):
        create(recurring(account))
        generate(client)
        assert generate(client) == 0
        assert len(generated(client)) == 3

    def test_new_entries_appear_as_days_pass(self, client, account, create, server_today):
        create(recurring(account))
        generate(client)
        server_today("2026-04-05")
        assert generate(client, "2026-04-04") == 0
        assert generate(client, "2026-04-05") == 1

    def test_a_deleted_entry_does_not_come_back(self, client, account, create, server_today):
        create(recurring(account))
        generate(client)
        march = next(t for t in client.get("/api/transactions").json() if t["date"] == "2026-03-05")
        assert client.delete(f"/api/transactions/{march['id']}").status_code == 200

        assert generate(client) == 0
        server_today("2026-04-05")
        assert generate(client, "2026-04-05") == 1
        assert sorted(generated(client)) == [("2026-01-05", 150000), ("2026-02-05", 150000),
                                             ("2026-04-05", 150000)]

    def test_never_creates_the_same_date_twice(self, client, account, create):
        recurring_id = create(recurring(account))
        generate(client)
        with closing(connection.connect()) as conn, conn:
            conn.execute("UPDATE recurring SET generated_until = NULL WHERE id = ?", (recurring_id,))

        assert generate(client) == 0
        assert len(generated(client)) == 3

    def test_stops_at_the_end_date(self, client, account, create):
        create(recurring(account, end_date="2026-02-28"))
        assert generate(client) == 2
        assert client.get("/api/recurring").json()[0]["next_date"] is None

    def test_waits_for_a_future_start(self, client, account, create):
        create(recurring(account, start_date="2026-04-01"))
        create(recurring(account, description="Gym", start_date="2026-03-01"))
        assert generate(client) == 1
        [gym, rent] = client.get("/api/recurring").json()
        assert rent["next_date"] == "2026-04-01"
        assert rent["last_entry_date"] is None
        assert gym["last_entry_date"] == "2026-03-01"

    def test_the_browser_date_may_be_at_most_one_day_ahead(self, client, account, create, server_today):
        create(recurring(account, frequency="weekly", start_date="2026-03-19"))
        server_today("2026-03-19")

        assert generate(client, "2030-01-01") == 1
        assert generated(client) == [("2026-03-19", 150000)]

    def test_edits_apply_only_to_the_next_entries(self, client, account, create, server_today):
        recurring_id = create(recurring(account))
        generate(client)
        server_today("2026-04-06")

        assert client.put(f"/api/recurring/{recurring_id}",
                          json=recurring(account, amount=170000)).status_code == 200
        assert generate(client, "2026-04-06") == 1

        assert sorted(generated(client)) == [("2026-01-05", 150000), ("2026-02-05", 150000),
                                             ("2026-03-05", 150000), ("2026-04-05", 170000)]

    def test_can_also_update_the_entries_already_created_from_a_date(self, client, account, create):
        recurring_id = create(recurring(account))
        create(recurring(account, description="Gym", amount=9000))
        generate(client)
        rent = next(r for r in client.get("/api/recurring").json() if r["id"] == recurring_id)
        assert rent["last_entry_date"] == "2026-03-05"

        body = recurring(account, amount=170000, description="New rent", update_entries_from="2026-03-01")
        assert client.put(f"/api/recurring/{recurring_id}", json=body).status_code == 200

        entries = sorted((t["date"], t["description"], t["amount"]) for t in client.get("/api/transactions").json())
        assert entries == [("2026-01-05", "Gym", 9000), ("2026-01-05", "Rent", 150000),
                           ("2026-02-05", "Gym", 9000), ("2026-02-05", "Rent", 150000),
                           ("2026-03-05", "Gym", 9000), ("2026-03-05", "New rent", 170000)]

    def test_deleting_keeps_the_entries_already_created(self, client, account, create):
        recurring_id = create(recurring(account))
        generate(client)

        assert client.delete(f"/api/recurring/{recurring_id}").status_code == 200

        assert client.get("/api/recurring").json() == []
        descriptions = [t["description"] for t in client.get("/api/transactions").json()]
        assert descriptions == ["Rent"] * 3
        assert rows("SELECT COUNT(*) AS n FROM transactions WHERE recurring_id IS NOT NULL")[0]["n"] == 0


def month_entries(client, month, query=""):
    return [(t["date"], t["description"], t.get("projected", False))
            for t in client.get(f"/api/transactions?month={month}{query}").json()]


class TestProjected:
    def test_later_months_show_the_entries_to_come_until_the_end_date(self, client, account, make_category, create):
        category = make_category("Housing")
        recurring_id = create(recurring(account, category, end_date="2026-05-31"))
        generate(client)

        [april] = client.get("/api/transactions?month=2026-04").json()
        assert april == {"id": None, "projected": True, "recurring_id": recurring_id, "date": "2026-04-05",
                         "amount": 150000, "type": "expense", "description": "Rent", "account_id": account,
                         "account_name": "Main bank", "category_id": category, "category_name": "Housing",
                         "category_color": april["category_color"]}
        assert month_entries(client, "2026-05") == [("2026-05-05", "Rent", True)]
        assert month_entries(client, "2026-06") == []
        assert month_entries(client, "2026-03") == [("2026-03-05", "Rent", False)]

    def test_this_month_shows_the_days_still_to_come_after_the_created_ones(self, client, account, create):
        create(recurring(account, frequency="weekly", start_date="2026-03-06"))
        generate(client)
        assert month_entries(client, "2026-03") == [("2026-03-27", "Rent", True), ("2026-03-20", "Rent", False),
                                                    ("2026-03-13", "Rent", False), ("2026-03-06", "Rent", False)]

    def test_a_deleted_entry_is_not_shown_as_projected(self, client, account, create):
        create(recurring(account))
        generate(client)
        march = client.get("/api/transactions?month=2026-03").json()[0]
        client.delete(f"/api/transactions/{march['id']}")
        assert month_entries(client, "2026-03") == []

    def test_a_future_start_shows_from_its_first_date(self, client, account, create):
        create(recurring(account, start_date="2026-04-10"))
        assert month_entries(client, "2026-03") == []
        assert month_entries(client, "2026-04") == [("2026-04-10", "Rent", True)]

    def test_follows_the_list_filters(self, client, account, make_account, make_category, create):
        category = make_category("Housing")
        wallet = make_account("Wallet")
        create(recurring(account, category))
        create(recurring(wallet, description="Gym"))

        assert month_entries(client, "2026-04", f"&account_id={wallet}") == [("2026-04-05", "Gym", True)]
        assert month_entries(client, "2026-04", f"&category_id={category}") == [("2026-04-05", "Rent", True)]
        assert month_entries(client, "2026-04", "&search=gy") == [("2026-04-05", "Gym", True)]

    @pytest.mark.parametrize("month", ["2026-13", "2026-1", "march"])
    def test_rejects_an_invalid_month(self, client, month):
        assert client.get(f"/api/transactions?month={month}").status_code == 422
        assert client.get(f"/api/summary?month={month}").status_code == 422


class TestProjectedSummary:
    @pytest.fixture
    def scenario(self, client, account, make_category, make_transaction, create):
        housing = make_category("Housing")
        create(recurring(account, housing, end_date="2026-05-31"))
        create(recurring(account, description="Salary", type="income", amount=500000, start_date="2026-01-25"))
        make_transaction(account, 20000, date="2026-04-02", description="Market")
        generate(client)
        return housing

    @staticmethod
    def summary(client, month):
        return client.get(f"/api/summary?month={month}").json()

    def test_this_month_counts_what_is_still_to_come(self, client, scenario):
        s = self.summary(client, "2026-03")
        assert (s["income"], s["projected_income"], s["expenses"], s["projected_expenses"]) == (500000, 500000,
                                                                                                150000, 0)
        assert s["month_balance"] == 350000
        assert s["net_worth"] == 2 * 500000 - 3 * 150000 - 20000
        assert s["projected_net_worth"] == s["net_worth"] + 500000

    def test_a_later_month_mixes_real_and_projected_entries(self, client, scenario):
        s = self.summary(client, "2026-04")
        assert (s["income"], s["projected_income"], s["expenses"], s["projected_expenses"]) == (500000, 500000,
                                                                                                170000, 150000)
        assert s["by_category"] == [
            {"category_id": scenario, "name": "Housing", "color": s["by_category"][0]["color"], "total": 150000},
            {"category_id": None, "name": "Sem categoria", "color": "#a1a1aa", "total": 20000},
        ]
        assert [(e["description"], e["amount"], e.get("projected", False)) for e in s["top_expenses"]] == [
            ("Rent", 150000, True), ("Market", 20000, False)]
        assert s["projected_net_worth"] == s["net_worth"] + 2 * 500000 - 150000
        assert s["history"][-2:] == [
            {"month": "2026-03", "income": 500000, "expenses": 150000, "projected_income": 500000,
             "projected_expenses": 0},
            {"month": "2026-04", "income": 500000, "expenses": 170000, "projected_income": 500000,
             "projected_expenses": 150000},
        ]

    def test_stops_at_the_end_date_and_keeps_twelve_months_of_history(self, client, scenario):
        s = self.summary(client, "2026-06")
        assert (s["income"], s["expenses"]) == (500000, 0)
        assert s["projected_net_worth"] == s["net_worth"] + 4 * 500000 - 2 * 150000

        history = self.summary(client, "2027-03")["history"]
        assert [h["month"] for h in history] == [f"2026-{m:02d}" for m in range(4, 13)] + [
            f"2027-{m:02d}" for m in range(1, 4)]

    def test_top_expenses_keep_the_five_largest_of_both(self, client, account, make_transaction, create):
        create(recurring(account, start_date="2026-04-05"))
        for amount in (100, 200, 300, 400, 500):
            make_transaction(account, amount, date="2026-04-01")
        top = self.summary(client, "2026-04")["top_expenses"]
        assert [e["amount"] for e in top] == [150000, 500, 400, 300, 200]

    def test_past_months_have_nothing_projected(self, client, scenario):
        s = self.summary(client, "2026-02")
        assert (s["income"], s["projected_income"], s["expenses"], s["projected_expenses"]) == (500000, 0,
                                                                                                150000, 0)
        assert s["projected_net_worth"] == s["net_worth"]


class TestManage:
    def test_lists_with_names_and_next_date(self, client, account, make_category, create):
        category = make_category("Housing")
        create(recurring(account, category))
        generate(client)

        [item] = client.get("/api/recurring").json()
        assert item["account_name"] == "Main bank"
        assert item["category_name"] == "Housing"
        assert item["next_date"] == "2026-04-05"
        assert item["frequency"] == "monthly"

    @pytest.mark.parametrize("method", ["PUT", "DELETE"])
    def test_unknown_ids_are_not_found(self, client, account, method):
        assert client.request(method, "/api/recurring/999", json=recurring(account)).status_code == 404

    @pytest.mark.parametrize("fields", [
        {"description": "  "},
        {"description": "x" * 501},
        {"amount": 0},
        {"frequency": "daily"},
        {"end_date": "2026-01-04"},
        {"type": "transfer"},
    ])
    def test_rejects_invalid_input(self, client, account, fields):
        assert client.post("/api/recurring", json=recurring(account, **fields)).status_code == 422
        assert client.get("/api/recurring").json() == []

    def test_an_account_with_recurring_entries_cannot_be_deleted(self, client, account, create):
        recurring_id = create(recurring(account, start_date="2027-01-01"))
        response = client.delete(f"/api/accounts/{account}")
        assert response.status_code == 409
        assert "recorrentes" in response.json()["detail"]

        client.delete(f"/api/recurring/{recurring_id}")
        assert client.delete(f"/api/accounts/{account}").status_code == 200

    def test_deleting_the_category_keeps_the_recurring_entry(self, client, account, make_category, create):
        category = make_category("Housing")
        create(recurring(account, category))
        assert client.delete(f"/api/categories/{category}").status_code == 200
        assert client.get("/api/recurring").json()[0]["category_id"] is None


class TestIsolation:
    def test_other_users_cannot_see_change_or_trigger_it(self, client, other_client, account, create):
        recurring_id = create(recurring(account))
        other_account = other_client.get("/api/accounts").json()[0]["id"]

        assert other_client.get("/api/recurring").json() == []
        assert other_client.put(f"/api/recurring/{recurring_id}",
                                json=recurring(other_account)).status_code == 404
        assert other_client.delete(f"/api/recurring/{recurring_id}").status_code == 404
        assert generate(other_client) == 0
        assert other_client.get("/api/transactions?month=2026-04").json() == []
        assert generated(client) == []
        assert client.get("/api/recurring").json()[0]["account_id"] == account

    def test_cannot_point_to_another_users_account_or_category(self, client, other_client, account, make_category):
        category = make_category()
        other_account = other_client.get("/api/accounts").json()[0]["id"]

        assert other_client.post("/api/recurring", json=recurring(account)).status_code == 400
        assert other_client.post("/api/recurring", json=recurring(other_account, category)).status_code == 400
        assert other_client.get("/api/recurring").json() == []

        own = other_client.post("/api/recurring", json=recurring(other_account)).json()["id"]
        assert other_client.put(f"/api/recurring/{own}", json=recurring(account)).status_code == 400
        assert other_client.put(f"/api/recurring/{own}", json=recurring(other_account, category)).status_code == 400
        assert other_client.get("/api/recurring").json()[0]["account_id"] == other_account
