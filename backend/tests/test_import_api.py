import pytest

OFX = """<OFX><BANKTRANLIST>
<STMTTRN><DTPOSTED>20260305<TRNAMT>-15.00<FITID>1<MEMO>UBER TRIP
<STMTTRN><DTPOSTED>20260306<TRNAMT>-90.00<FITID>2<MEMO>MARKET
<STMTTRN><DTPOSTED>20260307<TRNAMT>5000.00<FITID>3<MEMO>SALARY
</BANKTRANLIST></OFX>"""

CSV = "date;title;amount\n05/03/2026;Streaming;39,90\n"
CSV_MAPPING = {"header_row": 0, "date_column": 0, "description_column": 1, "amount_column": 2,
               "date_format": "auto", "invert": True}


@pytest.fixture
def bank(make_account):
    return make_account()


def commit(client, account_id, entries, mapping=None):
    keys = ("date", "amount", "type", "description", "category_id", "external_id", "replaces_id")
    body = {"account_id": account_id, "entries": [{k: e.get(k) for k in keys} for e in entries], "mapping": mapping}
    return client.post("/api/import/commit", json=body)


class TestPreview:
    def test_suggests_categories_from_rules(self, client, bank, preview, make_category):
        transport = make_category("Transport")
        client.post("/api/rules", json={"pattern": "uber", "category_id": transport})

        entries = preview(bank, OFX).json()["entries"]
        assert [e["category_id"] for e in entries] == [transport, None, None]

    def test_flags_entries_already_imported_into_the_same_account(self, client, bank, preview, make_account):
        entries = preview(bank, OFX).json()["entries"]
        commit(client, bank, entries[:1])

        assert [e["duplicate"] for e in preview(bank, OFX).json()["entries"]] == [True, False, False]
        assert not any(e["duplicate"] for e in preview(make_account("Other"), OFX).json()["entries"])

    def test_flags_manual_entries_with_same_date_amount_and_type(self, bank, preview, make_transaction):
        make_transaction(bank, 9000, date="2026-03-06", description="typed by hand")
        make_transaction(bank, 1500, "income", date="2026-03-05")

        entries = preview(bank, OFX).json()["entries"]
        assert [e["possible_duplicate"] for e in entries] == [False, True, False]

    def test_invalid_base64_is_rejected(self, client, bank):
        body = {"account_id": bank, "filename": "x.ofx", "content": "not base64!"}
        response = client.post("/api/import/preview", json=body)
        assert response.status_code == 422

    def test_parse_errors_return_their_message(self, bank, preview):
        response = preview(bank, "", filename="empty.csv")
        assert response.status_code == 422
        assert response.json()["detail"] == "Arquivo CSV vazio."

    def test_uses_the_mapping_saved_for_the_account(self, client, bank, preview):
        entries = preview(bank, CSV, filename="card.csv", mapping=CSV_MAPPING).json()["entries"]
        assert entries[0]["type"] == "expense"
        commit(client, bank, entries, CSV_MAPPING)

        assert client.get(f"/api/import/profile/{bank}").json() == {"mapping": CSV_MAPPING}
        result = preview(bank, CSV, filename="card.csv").json()
        assert result["mapping"]["invert"] is True
        assert result["entries"][0]["type"] == "expense"


class TestCommit:
    def test_is_idempotent(self, client, bank, preview):
        entries = preview(bank, OFX).json()["entries"]

        assert commit(client, bank, entries).json() == {"inserted": 3, "updated": 0, "ignored": 0}
        assert commit(client, bank, entries).json() == {"inserted": 0, "updated": 0, "ignored": 3}
        assert len(client.get("/api/transactions").json()) == 3

    def test_same_file_can_go_to_different_accounts(self, client, bank, preview, make_account):
        entries = preview(bank, OFX).json()["entries"]
        commit(client, bank, entries)
        assert commit(client, make_account("Other"), entries).json()["inserted"] == 3

    def test_stores_imported_entries_as_regular_transactions(self, client, bank, preview):
        commit(client, bank, preview(bank, OFX).json()["entries"])

        salary = client.get("/api/transactions", params={"search": "SALARY"}).json()[0]
        assert (salary["date"], salary["amount"], salary["type"], salary["external_id"]) == ("2026-03-07", 500000, "income", "ofx:3")
        assert client.get("/api/accounts").json()[-1]["balance"] == 500000 - 1500 - 9000

    def test_without_mapping_keeps_no_profile(self, client, bank, preview):
        commit(client, bank, preview(bank, OFX).json()["entries"])
        assert client.get(f"/api/import/profile/{bank}").json() == {"mapping": None}

    def test_unknown_category_is_rejected_without_partial_import(self, client, bank, preview):
        entries = preview(bank, OFX).json()["entries"]
        entries[2]["category_id"] = 999

        assert commit(client, bank, entries).status_code == 400
        assert client.get("/api/transactions").json() == []


BILL_OFX = """<OFX><BANKTRANLIST>
<STMTTRN><DTPOSTED>20260312<TRNAMT>-1830.50<FITID>a<MEMO>PAGTO FATURA
<STMTTRN><DTPOSTED>20260305<TRNAMT>-15.00<FITID>u<MEMO>UBER TRIP
<STMTTRN><DTPOSTED>20260210<TRNAMT>-1500.00<FITID>b<MEMO>PAGTO FATURA
<STMTTRN><DTPOSTED>20260310<TRNAMT>1500.00<FITID>r<MEMO>REFUND
</BANKTRANLIST></OFX>"""


def one_line_ofx(posted, amount, fitid="x"):
    return f"<OFX><BANKTRANLIST>\n<STMTTRN><DTPOSTED>{posted}<TRNAMT>{amount}<FITID>{fitid}<MEMO>BILL\n</BANKTRANLIST></OFX>"


def accept_matches(entries):
    return [{**e, "replaces_id": e["replaces"] and e["replaces"]["id"]} for e in entries]


class TestRecurringEntries:
    @pytest.fixture
    def bill(self, client, bank, make_category):
        """A monthly card bill estimated at 1500.00, created on 2026-02-10 and 2026-03-10."""
        category = make_category("Card")
        client.post("/api/recurring", json={"description": "Card bill", "amount": 150000, "type": "expense",
                                            "account_id": bank, "category_id": category,
                                            "start_date": "2026-02-10"})
        client.post("/api/recurring/generate", json={"today": "2026-03-20"})
        ids = {t["date"]: t["id"] for t in client.get("/api/transactions").json()}
        return {"category": category, "february": ids["2026-02-10"], "march": ids["2026-03-10"]}

    def test_preview_pairs_lines_with_the_recurring_entries_they_pay(self, bank, preview, bill):
        entries = preview(bank, BILL_OFX).json()["entries"]

        assert [e["replaces"] for e in entries] == [
            {"id": bill["march"], "date": "2026-03-10", "description": "Card bill", "amount": 150000},
            None,
            {"id": bill["february"], "date": "2026-02-10", "description": "Card bill", "amount": 150000},
            None,
        ]
        assert [e["category_id"] for e in entries] == [bill["category"], None, bill["category"], None]
        assert [e["possible_duplicate"] for e in entries] == [False] * 4

    def test_importing_updates_the_recurring_entries_instead_of_adding_new_ones(self, client, bank, preview, bill):
        entries = accept_matches(preview(bank, BILL_OFX).json()["entries"])

        assert commit(client, bank, entries).json() == {"inserted": 2, "updated": 2, "ignored": 0}

        march = next(t for t in client.get("/api/transactions").json() if t["id"] == bill["march"])
        assert (march["date"], march["amount"], march["description"], march["external_id"]) == (
            "2026-03-12", 183050, "Card bill", "ofx:a")
        assert march["recurring_id"] is not None
        assert len(client.get("/api/transactions").json()) == 4

        again = preview(bank, BILL_OFX).json()["entries"]
        assert [e["duplicate"] for e in again] == [True] * 4
        assert [e["replaces"] for e in again] == [None] * 4
        assert commit(client, bank, entries).json() == {"inserted": 0, "updated": 0, "ignored": 4}

    def test_a_line_not_accepted_as_the_recurring_entry_is_imported_as_new(self, client, bank, preview, bill):
        entries = preview(bank, BILL_OFX).json()["entries"]
        assert commit(client, bank, entries[:1]).json() == {"inserted": 1, "updated": 0, "ignored": 0}
        assert len(client.get("/api/transactions").json()) == 3

        again = preview(bank, BILL_OFX).json()["entries"][0]
        assert (again["duplicate"], again["replaces"]) == (True, None)

    @pytest.mark.parametrize("posted, amount, pairs", [
        ("20260315", "-1500.00", True),
        ("20260316", "-1500.00", False),
        ("20260305", "-1500.00", True),
        ("20260304", "-1500.00", False),
        ("20260310", "-3000.00", True),
        ("20260310", "-3000.01", False),
        ("20260310", "-750.00", True),
        ("20260310", "-749.99", False),
    ])
    def test_pairs_only_within_five_days_and_twice_the_amount(self, bank, preview, bill, posted, amount, pairs):
        ofx = one_line_ofx(posted, amount).replace("</BANKTRANLIST>", "<STMTTRN><DTPOSTED>20260301<TRNAMT>-1.00"
                                                                      "<FITID>far<MEMO>COFFEE\n</BANKTRANLIST>")
        [entry, coffee] = preview(bank, ofx).json()["entries"]
        assert (entry["replaces"] is not None) == pairs
        assert coffee["replaces"] is None

    def test_an_entry_already_paired_is_not_offered_or_updated_again(self, client, bank, preview, bill):
        commit(client, bank, accept_matches(preview(bank, BILL_OFX).json()["entries"][:1]))
        [entry] = preview(bank, one_line_ofx("20260311", "-1500.00", "new")).json()["entries"]
        assert entry["replaces"] is None

        forged = {**entry, "replaces_id": bill["march"]}
        assert commit(client, bank, [forged]).json() == {"inserted": 1, "updated": 0, "ignored": 0}
        march = next(t for t in client.get("/api/transactions").json() if t["id"] == bill["march"])
        assert (march["amount"], march["external_id"]) == (183050, "ofx:a")

    def test_an_entry_typed_by_hand_is_never_updated(self, client, bank, preview, bill, make_transaction):
        make_transaction(bank, 150000, date="2026-03-11", description="typed")
        typed = next(t for t in client.get("/api/transactions").json() if t["description"] == "typed")
        line = {**preview(bank, BILL_OFX).json()["entries"][0], "replaces_id": typed["id"]}

        assert commit(client, bank, [line]).json() == {"inserted": 1, "updated": 0, "ignored": 0}
        assert next(t for t in client.get("/api/transactions").json() if t["id"] == typed["id"])["amount"] == 150000

    def test_the_closest_line_wins_and_each_entry_is_paired_once(self, bank, preview, bill):
        ofx = """<OFX><BANKTRANLIST>
<STMTTRN><DTPOSTED>20260311<TRNAMT>-1500.00<FITID>1<MEMO>A
<STMTTRN><DTPOSTED>20260310<TRNAMT>-1400.00<FITID>2<MEMO>B
<STMTTRN><DTPOSTED>20260315<TRNAMT>-1500.00<FITID>3<MEMO>C
<STMTTRN><DTPOSTED>20260316<TRNAMT>-1500.00<FITID>4<MEMO>D
<STMTTRN><DTPOSTED>20260310<TRNAMT>-3001.00<FITID>5<MEMO>E
</BANKTRANLIST></OFX>"""
        entries = preview(bank, ofx).json()["entries"]
        assert [e["replaces"] and e["replaces"]["id"] for e in entries] == [None, bill["march"], None, None, None]

    def test_the_date_stays_when_the_recurrence_already_has_an_entry_on_it(self, client, bank, preview, bill):
        [line] = preview(bank, BILL_OFX).json()["entries"][:1]
        forged = {**line, "date": "2026-03-10", "replaces_id": bill["february"]}

        assert commit(client, bank, [forged]).json()["updated"] == 1
        february = next(t for t in client.get("/api/transactions").json() if t["id"] == bill["february"])
        assert (february["date"], february["amount"]) == ("2026-02-10", 183050)

    @pytest.mark.parametrize("change", [{"type": "income"}, {"external_id": "ofx:u"}])
    def test_only_a_matching_recurring_entry_without_a_statement_line_is_updated(self, client, bank, preview,
                                                                                 bill, change):
        entries = preview(bank, BILL_OFX).json()["entries"]
        commit(client, bank, entries[1:2])
        forged = {**entries[0], **change, "replaces_id": bill["march"]}

        assert commit(client, bank, [forged]).json()["updated"] == 0
        march = next(t for t in client.get("/api/transactions").json() if t["id"] == bill["march"])
        assert march["amount"] == 150000

    def test_cannot_update_entries_of_other_accounts_or_users(self, client, other_client, bank, preview, bill,
                                                              make_account):
        line = {**accept_matches(preview(bank, BILL_OFX).json()["entries"])[0]}
        assert commit(client, make_account("Other"), [line]).json() == {"inserted": 1, "updated": 0, "ignored": 0}

        other_bank = other_client.get("/api/accounts").json()[0]["id"]
        assert commit(other_client, other_bank, [{**line, "category_id": None}]).json() == {
            "inserted": 1, "updated": 0, "ignored": 0}
        march = next(t for t in client.get("/api/transactions").json() if t["id"] == bill["march"])
        assert (march["amount"], march["external_id"]) == (150000, None)
