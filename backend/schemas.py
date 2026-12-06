from datetime import date
from typing import Annotated, Literal, Optional

from pydantic import Base64Bytes, BaseModel, Field, StringConstraints, model_validator

from .statements.models import MAX_DESCRIPTION

MAX_CENTS = 10**13

EntryType = Annotated[str, Field(pattern="^(income|expense)$")]
AccountType = Literal["checking", "savings", "credit_card", "cash", "investment", "crypto"]
Name = Annotated[str, Field(min_length=1, max_length=100)]
Description = Annotated[str, Field(max_length=MAX_DESCRIPTION)]
Color = Annotated[str, Field(pattern="^#[0-9a-fA-F]{6}$")]
Amount = Annotated[int, Field(gt=0, le=MAX_CENTS)]
Pattern = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]


class AccountIn(BaseModel):
    name: Name
    type: AccountType = "checking"
    initial_balance: int = Field(default=0, ge=-MAX_CENTS, le=MAX_CENTS)
    color: Color = "#4f7cff"
    active: bool = True


class CategoryIn(BaseModel):
    name: Name
    type: EntryType
    color: Color = "#888888"
    monthly_budget: Optional[int] = Field(default=None, ge=0, le=MAX_CENTS)


class TransactionIn(BaseModel):
    date: date
    amount: Amount
    type: EntryType
    description: Description = ""
    account_id: int
    category_id: Optional[int] = None


class RecurringIn(BaseModel):
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_DESCRIPTION)]
    amount: Amount
    type: EntryType
    account_id: int
    category_id: Optional[int] = None
    frequency: Literal["weekly", "monthly", "yearly"] = "monthly"
    start_date: date
    end_date: Optional[date] = None

    @model_validator(mode="after")
    def ends_after_it_starts(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("A data final deve ser depois do início.")
        return self


class RecurringUpdate(RecurringIn):
    update_entries_from: Optional[date] = None


class GenerateIn(BaseModel):
    today: date


class RuleIn(BaseModel):
    pattern: Pattern
    category_id: int


class ImportPreviewIn(BaseModel):
    account_id: int
    filename: Annotated[str, Field(max_length=255)]
    content: Base64Bytes
    mapping: Optional[dict] = None


class ImportEntry(BaseModel):
    date: date
    amount: Amount
    type: EntryType
    description: Description = ""
    category_id: Optional[int] = None
    external_id: Annotated[str, Field(min_length=1, max_length=300)]
    replaces_id: Optional[int] = None


class ImportCommitIn(BaseModel):
    account_id: int
    entries: list[ImportEntry]
    mapping: Optional[dict] = None


class Credentials(BaseModel):
    email: Email
    password: str = Field(max_length=128)


class NewUser(Credentials):
    password: str = Field(min_length=8, max_length=128)


class PasswordConfirmation(BaseModel):
    password: str = Field(max_length=128)
