from datetime import date
from typing import Annotated, Optional

from pydantic import Base64Bytes, BaseModel, Field, StringConstraints

EntryType = Annotated[str, Field(pattern="^(income|expense)$")]
Pattern = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]


class AccountIn(BaseModel):
    name: str = Field(min_length=1)
    type: str = "checking"
    initial_balance: int = 0
    color: str = "#4f7cff"
    active: bool = True


class CategoryIn(BaseModel):
    name: str = Field(min_length=1)
    type: EntryType
    color: str = "#888888"
    monthly_budget: Optional[int] = None


class TransactionIn(BaseModel):
    date: date
    amount: int = Field(gt=0)
    type: EntryType
    description: str = ""
    account_id: int
    category_id: Optional[int] = None


class RuleIn(BaseModel):
    pattern: Pattern
    category_id: int


class ImportPreviewIn(BaseModel):
    account_id: int
    filename: str
    content: Base64Bytes
    mapping: Optional[dict] = None


class ImportEntry(BaseModel):
    date: date
    amount: int = Field(gt=0)
    type: EntryType
    description: str = ""
    category_id: Optional[int] = None
    external_id: str


class ImportCommitIn(BaseModel):
    account_id: int
    entries: list[ImportEntry]
    mapping: Optional[dict] = None


class Credentials(BaseModel):
    email: Email
    password: str = Field(max_length=128)


class NewUser(Credentials):
    password: str = Field(min_length=8, max_length=128)
