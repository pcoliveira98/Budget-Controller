import hashlib
from datetime import date

import pytest

from backend.errors import InvalidInputError
from backend.statements import parse_statement
from backend.statements.amounts import parse_amount
from backend.statements.csv_parser import parse_csv
from backend.statements.dates import parse_date
from backend.statements.encoding import decode
from backend.statements.models import StatementEntry, assign_external_ids
from backend.statements.ofx_parser import parse_ofx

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


def summary(entries):
    return [(e.date.isoformat(), e.amount, e.type, e.description) for e in entries]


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
    assert parse_amount(text) == cents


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
    assert parse_date(text, fmt) == expected


@pytest.mark.parametrize("raw, expected", [
    ("Padaria São João".encode("utf-8-sig"), "Padaria São João"),
    ("Padaria São João".encode("cp1252"), "Padaria São João"),
    (b"\x81ok", "\x81ok"),
])
def test_decode_handles_bank_encodings(raw, expected):
    assert decode(raw) == expected


class TestEntry:
    def test_sign_defines_type_and_description_is_collapsed(self):
        entry = StatementEntry(date(2026, 3, 5), -500, "  Coffee   shop ")
        assert (entry.amount, entry.type, entry.description) == (500, "expense", "Coffee shop")

    def test_identical_entries_on_the_same_day_get_distinct_ids(self):
        entries = assign_external_ids([
            StatementEntry(date(2026, 3, 5), -500, "Coffee"),
            StatementEntry(date(2026, 3, 5), -500, "COFFEE"),
            StatementEntry(date(2026, 3, 6), -500, "Coffee"),
        ])
        assert len({e.external_id for e in entries}) == 3

    def test_hash_ids_are_stable(self):
        """Changing this hash would make every previously imported entry look new."""
        entry = assign_external_ids([StatementEntry(date(2026, 3, 5), -500, "Coffee")])[0]
        assert entry.external_id == "h:" + hashlib.sha1(b"2026-03-05|-500|coffee|1").hexdigest()[:20]


class TestOfx:
    def test_parses_sgml_without_closing_tags(self):
        assert [(d, a, t) for d, a, t, _ in summary(parse_ofx(OFX))] == [
            ("2026-03-05", 4590, "expense"),
            ("2026-03-06", 150000, "income"),
            ("2026-03-08", 1000, "expense"),
        ]

    def test_uses_memo_then_name(self):
        assert [e.description for e in parse_ofx(OFX)][:2] == ["PADARIA SAO JOAO", "SALARIO ACME"]

    def test_external_id_comes_from_fitid_or_a_hash(self):
        entries = parse_ofx(OFX)
        assert [e.external_id for e in entries[:2]] == ["ofx:A1", "ofx:A2"]
        assert entries[2].external_id.startswith("h:")

    def test_file_without_transactions_is_an_error(self):
        with pytest.raises(InvalidInputError):
            parse_ofx("<OFX><BANKTRANLIST></BANKTRANLIST></OFX>")


class TestCsv:
    def test_finds_header_after_preamble_and_guesses_columns(self):
        statement = parse_csv(BANK_CSV)

        assert statement.columns == ["Data", "Histórico", "Valor", "Saldo"]
        assert statement.mapping == {"header_row": 2, "date_column": 0, "description_column": 1, "amount_column": 2,
                                     "date_format": "auto", "invert": False}
        assert summary(statement.entries) == [
            ("2026-03-05", 2590, "expense", "Padaria São João"),
            ("2026-03-07", 123456, "income", "Transferência recebida"),
        ]
        assert statement.skipped == 2

    def test_debit_and_credit_columns(self):
        text = "Data,Descrição,Débito,Crédito\n05/03/2026,Market,\"1.200,00\",\n06/03/2026,Refund,,30\n"
        statement = parse_csv(text)

        assert "amount_column" not in statement.mapping
        assert [(e.amount, e.type) for e in statement.entries] == [(120000, "expense"), (3000, "income")]

    def test_saved_columns_replace_the_guess(self):
        text = "Data;Valor;Débito;Crédito\n05/03/2026;999;10,00;\n"
        saved = {"header_row": 0, "date_column": 0, "debit_column": 2, "credit_column": 3}

        assert [e.signed_amount for e in parse_csv(text, saved).entries] == [-1000]

    def test_invert_alone_keeps_guessed_columns(self):
        text = "date,title,amount\n2026-03-05,Streaming,39.90\n2026-03-06,Payment received,-500.00\n"
        entries = parse_csv(text, {"invert": True}).entries

        assert [(e.description, e.type) for e in entries] == [("Streaming", "expense"), ("Payment received", "income")]

    def test_explicit_date_format(self):
        text = "foo;bar;baz\n2026-03-05;Rent;-1500\n"
        saved = {"header_row": 0, "date_column": 0, "description_column": 1, "amount_column": 2, "date_format": "%Y-%m-%d"}

        assert parse_csv(text, saved).entries[0].amount == 150000

    def test_empty_file_is_an_error(self):
        with pytest.raises(InvalidInputError):
            parse_csv("\n \n")


class TestParseStatement:
    def test_detects_ofx_by_content(self):
        statement = parse_statement("statement.txt", OFX.encode())
        assert (statement.format, statement.mapping) == ("ofx", None)

    def test_reads_cp1252_csv(self):
        statement = parse_statement("statement.csv", BANK_CSV.encode("cp1252"))
        assert statement.format == "csv"
        assert statement.entries[0].description == "Padaria São João"
