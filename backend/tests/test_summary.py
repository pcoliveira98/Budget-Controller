def summary(client, month="2026-03"):
    return client.get("/api/summary", params={"month": month}).json()


def test_month_totals_ignore_other_months(client, make_account, make_transaction):
    bank = make_account(initial_balance=100000)
    make_transaction(bank, 500000, "income", date="2026-03-01")
    make_transaction(bank, 120000, date="2026-03-31")
    make_transaction(bank, 70000, date="2026-04-01")

    s = summary(client)
    assert (s["income"], s["expenses"], s["month_balance"]) == (500000, 120000, 380000)
    assert s["net_worth"] == 100000 + 500000 - 120000 - 70000


def test_empty_month(client):
    s = summary(client, "2030-01")
    assert (s["income"], s["expenses"], s["by_category"], s["top_expenses"]) == (0, 0, [], [])


def test_expenses_by_category_with_uncategorized_bucket(client, make_account, make_category, make_transaction):
    bank, food = make_account(), make_category("Food", color="#ff0000")
    make_transaction(bank, 3000, category_id=food)
    make_transaction(bank, 2000, category_id=food)
    make_transaction(bank, 1000)
    make_transaction(bank, 999999, "income")

    assert summary(client)["by_category"] == [
        {"category_id": food, "name": "Food", "color": "#ff0000", "total": 5000},
        {"category_id": None, "name": "Sem categoria", "color": "#a1a1aa", "total": 1000},
    ]


def test_top_five_expenses(client, make_account, make_transaction):
    bank = make_account()
    for amount in (100, 600, 200, 500, 300, 400):
        make_transaction(bank, amount, description=f"spent {amount}")
    make_transaction(bank, 10000, "income")

    assert [e["amount"] for e in summary(client)["top_expenses"]] == [600, 500, 400, 300, 200]


def test_history_has_last_twelve_months_up_to_selected_in_order(client, make_account, make_transaction):
    bank = make_account()
    for month in range(1, 13):
        make_transaction(bank, month * 100, date=f"2025-{month:02d}-15")
    make_transaction(bank, 5000, "income", date="2026-01-10")
    make_transaction(bank, 7000, date="2026-02-10")

    history = summary(client, "2026-01")["history"]
    assert [h["month"] for h in history] == [f"2025-{m:02d}" for m in range(2, 13)] + ["2026-01"]
    assert history[-1] == {"month": "2026-01", "income": 5000, "expenses": 0, "projected_income": 0,
                           "projected_expenses": 0}
