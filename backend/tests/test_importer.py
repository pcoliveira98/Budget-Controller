from datetime import date

import pytest

from backend import importer

OFX = """OFXHEADER:100
DATA:OFXSGML

<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20260305120000[-3:BRT]<TRNAMT>-45,90<FITID>A1<MEMO>PADARIA   SAO JOAO
<STMTTRN><TRNTYPE>CREDIT<DTPOSTED>20260306<TRNAMT>1500.00<FITID>A2<NAME>SALARIO ACME
<STMTTRN><TRNTYPE>OTHER<DTPOSTED>20260307<TRNAMT>0.00<FITID>A3<MEMO>ZERO
<STMTTRN><TRNTYPE>DEBIT<DTPOSTED>20260308<TRNAMT>-10.00<MEMO>NO FITID</STMTTRN>
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>
"""

BANK_CSV = """Extrato de conta corrente
Agência 0000 Conta 00000-0

Data;Histórico;Valor;Saldo
05/03/2026;Padaria São João;-25,90;1.000,00
06/03/2026;SALDO DO DIA;;974,10
07/03/2026;Transferência recebida;1.234,56;2.208,66
data inválida;Linha quebrada;10,00;
"""


@pytest.mark.parametrize("text, cents", [
    ("1.234,56", 123456),
    ("1,234.56", 123456),
    ("-50,00", -5000),
    ("50,00-", -5000),
    ("(12.30)", -1230),
    ("R$ 1.500", 150000),
    ("1.000.000", 100000000),
    ("0.500", 50),
    ("10.5", 1050),
    ("1,234,567", 123456700),
    ("1\xa0234,00", 123400),
    ("+25", 2500),
    ("", None),
    ("abc", None),
])
def test_parse_amount(text, cents):
    assert importer.parse_amount(text) == cents


@pytest.mark.parametrize("text, fmt, expected", [
    ("05/03/2026", "auto", date(2026, 3, 5)),
    ("2026-03-05T10:00:00", "auto", date(2026, 3, 5)),
    ("05/03/2026 23:59", "auto", date(2026, 3, 5)),
    ("20260305", "auto", date(2026, 3, 5)),
    ("05/03/26", "auto", date(2026, 3, 5)),
    ("05.03.2026", "auto", date(2026, 3, 5)),
    ("2026-03-05", "%d/%m/%Y", None),
    ("31/02/2026", "auto", None),
    ("", "auto", None),
])
def test_parse_date_is_day_first(text, fmt, expected):
    assert importer.parse_date(text, fmt) == expected


@pytest.mark.parametrize("raw", [
    "Padaria São João".encode("utf-8-sig"),
    "Padaria São João".encode("cp1252"),
])
def test_decode_handles_bank_encodings(raw):
    assert importer.decode(raw) == "Padaria São João"


def test_decode_falls_back_to_latin1():
    assert importer.decode(b"\x81ok") == "\x81ok"


class TestOfx:
    def test_parses_sgml_without_closing_tags(self):
        entries = importer.parse_ofx(OFX)

        assert [(e["date"], e["amount"], e["type"]) for e in entries] == [
            ("2026-03-05", 4590, "expense"),
            ("2026-03-06", 150000, "income"),
            ("2026-03-08", 1000, "expense"),
        ]

    def test_uses_memo_then_name_and_collapses_whitespace(self):
        descriptions = [e["description"] for e in importer.parse_ofx(OFX)]
        assert descriptions[:2] == ["PADARIA SAO JOAO", "SALARIO ACME"]

    def test_external_id_comes_from_fitid_or_a_stable_hash(self):
        first, second = importer.parse_ofx(OFX), importer.parse_ofx(OFX)

        assert [e["external_id"] for e in first[:2]] == ["ofx:A1", "ofx:A2"]
        assert first[2]["external_id"].startswith("h:")
        assert first[2]["external_id"] == second[2]["external_id"]

    def test_file_without_transactions_is_an_error(self):
        with pytest.raises(importer.ParseError):
            importer.parse_ofx("<OFX><BANKTRANLIST></BANKTRANLIST></OFX>")


def test_identical_entries_on_the_same_day_get_distinct_ids():
    entries = importer.with_external_ids([
        importer.to_entry(date(2026, 3, 5), -500, "Coffee"),
        importer.to_entry(date(2026, 3, 5), -500, "COFFEE"),
        importer.to_entry(date(2026, 3, 6), -500, "Coffee"),
    ])
    ids = [e["external_id"] for e in entries]
    assert len(set(ids)) == 3


class TestCsv:
    def test_finds_header_after_preamble_and_guesses_columns(self):
        entries, columns, mapping, skipped = importer.parse_csv(BANK_CSV, None)

        assert columns == ["Data", "Histórico", "Valor", "Saldo"]
        assert mapping["header_row"] == 2
        assert (mapping["date_column"], mapping["description_column"], mapping["amount_column"]) == (0, 1, 2)
        assert [(e["date"], e["amount"], e["type"], e["description"]) for e in entries] == [
            ("2026-03-05", 2590, "expense", "Padaria São João"),
            ("2026-03-07", 123456, "income", "Transferência recebida"),
        ]
        assert skipped == 2

    def test_debit_and_credit_columns(self):
        text = "Data,Descrição,Débito,Crédito\n05/03/2026,Market,\"1.200,00\",\n06/03/2026,Refund,,30\n"
        entries, _, mapping, _ = importer.parse_csv(text, None)

        assert "amount_column" not in mapping
        assert [(e["amount"], e["type"]) for e in entries] == [(120000, "expense"), (3000, "income")]

    def test_invert_turns_card_purchases_into_expenses(self):
        text = "date,title,amount\n2026-03-05,Streaming,39.90\n2026-03-06,Payment received,-500.00\n"
        entries, _, _, _ = importer.parse_csv(text, {"invert": True})

        assert [(e["description"], e["type"]) for e in entries] == [("Streaming", "expense"), ("Payment received", "income")]

    def test_saved_mapping_overrides_the_guess(self):
        text = "foo;bar;baz\n2026-03-05;Rent;-1500\n"
        mapping = {"header_row": 0, "date_column": 0, "description_column": 1, "amount_column": 2, "date_format": "%Y-%m-%d"}
        entries, _, _, _ = importer.parse_csv(text, mapping)

        assert entries[0]["amount"] == 150000

    def test_ids_are_stable_between_imports(self):
        first = [e["external_id"] for e in importer.parse_csv(BANK_CSV, None)[0]]
        second = [e["external_id"] for e in importer.parse_csv(BANK_CSV, None)[0]]
        assert first == second

    def test_empty_file_is_an_error(self):
        with pytest.raises(importer.ParseError):
            importer.parse_csv("\n \n", None)


def test_parse_file_detects_ofx_by_content():
    result = importer.parse_file("statement.txt", OFX.encode())
    assert result["format"] == "ofx"
    assert result["mapping"] is None


def test_parse_file_reads_cp1252_csv():
    result = importer.parse_file("statement.csv", BANK_CSV.encode("cp1252"))
    assert result["format"] == "csv"
    assert result["entries"][0]["description"] == "Padaria São João"
    assert result["skipped"] == 2


class TestMatchRule:
    RULES = [
        {"pattern": "uber", "category_id": 1, "category_type": "expense"},
        {"pattern": "uber eats", "category_id": 2, "category_type": "expense"},
        {"pattern": "São João", "category_id": 3, "category_type": "expense"},
        {"pattern": "acme", "category_id": 4, "category_type": "income"},
    ]

    @pytest.mark.parametrize("description, entry_type, category_id", [
        ("UBER *TRIP", "expense", 1),
        ("Uber Eats pedido", "expense", 2),
        ("PADARIA SAO JOAO", "expense", 3),
        ("ACME refund", "expense", None),
        ("Salário ACME", "income", 4),
        ("Pharmacy", "expense", None),
    ])
    def test_longest_matching_rule_of_the_same_type_wins(self, description, entry_type, category_id):
        assert importer.match_rule(description, entry_type, self.RULES) == category_id
