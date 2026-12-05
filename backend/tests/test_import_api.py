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
    keys = ("date", "amount", "type", "description", "category_id", "external_id")
    body = {"account_id": account_id, "entries": [{k: e[k] for k in keys} for e in entries], "mapping": mapping}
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
        assert response.status_code == 400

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

        assert commit(client, bank, entries).json() == {"inserted": 3, "ignored": 0}
        assert commit(client, bank, entries).json() == {"inserted": 0, "ignored": 3}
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
