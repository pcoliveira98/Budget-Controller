import pytest

from backend.categorization import Categorizer, Rule

RULES = [
    Rule("uber", 1, "expense"),
    Rule("uber eats", 2, "expense"),
    Rule("São João", 3, "expense"),
    Rule("acme", 4, "income"),
    Rule("   ", 5, "expense"),
]


@pytest.mark.parametrize("description, entry_type, category_id", [
    ("UBER *TRIP", "expense", 1),
    ("Uber Eats pedido", "expense", 2),
    ("PADARIA SAO JOAO", "expense", 3),
    ("ACME refund", "expense", None),
    ("Salário ACME", "income", 4),
    ("Pharmacy", "expense", None),
])
def test_longest_matching_rule_of_the_same_type_wins(description, entry_type, category_id):
    assert Categorizer(RULES).categorize(description, entry_type) == category_id


def test_ties_keep_the_first_rule():
    categorizer = Categorizer([Rule("cafe", 1, "expense"), Rule("café", 2, "expense")])
    assert categorizer.categorize("CAFE DA ESQUINA", "expense") == 1
