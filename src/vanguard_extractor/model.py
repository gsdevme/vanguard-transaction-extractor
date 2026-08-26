"""Domain model: typed records the parsers produce from captured JSON.

Money is always ``Decimal`` (never float). Records stay close to the source
shape; normalisation into export rows happens in the export layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

# Vanguard encodes currency as an integer enum. Extend as new ones appear.
_CURRENCY_CODES = {40: "GBP"}


class ParseError(ValueError):
    """Raised when captured JSON does not match the expected shape."""


def currency_code(value: int) -> str:
    """Map Vanguard's integer currency enum to an ISO 4217 code."""
    try:
        return _CURRENCY_CODES[value]
    except KeyError:
        raise ParseError(f"unknown currency enum: {value}") from None


@dataclass(frozen=True, slots=True)
class Money:
    amount: Decimal
    currency: str


@dataclass(frozen=True, slots=True)
class Security:
    name: str
    isin: str | None
    sedol: str | None
    cusip: str | None
    citi_code: str | None
    ric: str | None
    product_code: str | None


@dataclass(frozen=True, slots=True)
class Pager:
    current_page: int
    total_pages: int
    total_records: int
    results_per_page: int


@dataclass(frozen=True, slots=True)
class OrderRecord:
    """A trade (buy/sell/switch) from the Orders endpoint."""

    id: int
    investment_name: str
    sub_account_name: str
    sub_account_hierarchy_id: str
    buy_or_sell: int  # 1 = Buy, 2 = Sell
    is_switch: bool
    status: int  # 4 = Completed, 1 = Pending
    quantity: Decimal
    unit_price: Money | None  # null on pending/uncleared orders
    value: Money
    total: Money
    date_created: date | None
    date_completed: date | None
    security: Security

    @property
    def is_buy(self) -> bool:
        return self.buy_or_sell == 1

    @property
    def is_sell(self) -> bool:
        return self.buy_or_sell == 2


@dataclass(frozen=True, slots=True)
class SubAccount:
    hierarchy_id: str  # "000-..." — used by the transaction endpoints
    sub_account_id: str
    type: str
    preferred_name: str
    inception_date: date | None
    homepage_url: str


@dataclass(frozen=True, slots=True)
class AccountInfo:
    account_id: str  # "VG..."
    hierarchy_id: str  # "001-..." — account-level id
    role_type: int
    sub_accounts: list[SubAccount]


@dataclass(frozen=True, slots=True)
class CashRecord:
    """A cash-statement entry, classified downstream by ``narrative``."""

    account_hierarchy_id: str
    date: date
    narrative: str
    amount: Money
    balance: Money
    sub_account_name: str
