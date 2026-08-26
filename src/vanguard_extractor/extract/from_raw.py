"""Reconstruct typed records from the lossless raw CSV.

Lets the Wealthfolio CSV be rebuilt from ``vanguard_transactions.csv`` without
re-running the browser extraction.
"""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from vanguard_extractor.model import CashRecord, Money, OrderRecord, ParseError, Security


def records_from_raw_csv(path: Path) -> tuple[list[OrderRecord], list[CashRecord]]:
    """Read a raw transactions CSV back into orders and cash records."""
    orders: list[OrderRecord] = []
    cash: list[CashRecord] = []
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            kind = row.get("kind")
            if kind == "order":
                orders.append(_order(row))
            elif kind == "cash":
                cash.append(_cash(row))
            else:
                raise ParseError(f"unknown row kind: {kind!r}")
    return orders, cash


def _money(amount: str, currency: str) -> Money:
    return Money(amount=Decimal(amount), currency=currency)


def _opt_money(amount: str, currency: str) -> Money | None:
    return _money(amount, currency) if amount else None


def _opt_date(value: str) -> date | None:
    return date.fromisoformat(value) if value else None


def _order(row: dict[str, Any]) -> OrderRecord:
    currency = row["currency"]
    return OrderRecord(
        id=int(row["order_id"]),
        investment_name=row["description"],
        sub_account_name=row["account"],
        sub_account_hierarchy_id=row["account_hierarchy_id"],
        buy_or_sell=1 if row["direction"] == "BUY" else 2,
        is_switch=row["is_switch"] == "True",
        status=int(row["status"]),
        quantity=Decimal(row["quantity"]),
        unit_price=_opt_money(row["unit_price"], currency),
        value=_money(row["value"], currency),
        total=_money(row["total"], currency),
        date_created=_opt_date(row["date_created"]),
        date_completed=_opt_date(row["date"]),
        security=Security(
            name=row["description"],
            isin=row["isin"] or None,
            sedol=row["sedol"] or None,
            cusip=row["cusip"] or None,
            citi_code=row["citi_code"] or None,
            ric=row["ric"] or None,
            product_code=row["product_code"] or None,
        ),
    )


def _cash(row: dict[str, Any]) -> CashRecord:
    currency = row["currency"]
    return CashRecord(
        account_hierarchy_id=row["account_hierarchy_id"],
        date=date.fromisoformat(row["date"]),
        narrative=row["description"],
        amount=_money(row["amount"], currency),
        balance=_money(row["balance"], currency),
        sub_account_name=row["account"],
    )
