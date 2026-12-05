from dataclasses import dataclass
from typing import Iterable, Optional

from .text import normalize


@dataclass(frozen=True)
class Rule:
    pattern: str
    category_id: int
    category_type: str


class Categorizer:
    """Picks the category of the longest rule pattern found in the description, matching the entry type."""

    def __init__(self, rules: Iterable[Rule]):
        normalized = ((normalize(rule.pattern), rule) for rule in rules)
        self._rules = sorted((item for item in normalized if item[0]), key=lambda item: len(item[0]), reverse=True)

    def categorize(self, description: str, entry_type: str) -> Optional[int]:
        text = normalize(description)
        return next((rule.category_id for pattern, rule in self._rules
                     if rule.category_type == entry_type and pattern in text), None)
