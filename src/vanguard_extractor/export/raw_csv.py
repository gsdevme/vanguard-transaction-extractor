"""Lossless CSV of everything parsed: one row per order or cash transaction.

A single file with a ``kind`` discriminator and the union of order/cash fields
(blank where not applicable), so nothing captured is thrown away.
"""

from __future__ import annotations

import csv
from collections.abc import Mapping
from pathlib import Path

from vanguard_extractor.model import CashRecord, Money, OrderRecord

COLUMNS = [
    "kind",
    "date",
    "account",
    "account_hierarchy_id",
    "direction",
    "is_switch",
    "status",
    "description",
    "quantity",
    "unit_price",
    "value",
    "total",
    "amount",
    "balance",
    "currency",
    "isin",
    "sedol",
    "cusip",
    "citi_code",
    "ric",
    "product_code",
    "date_created",
    "order_id",
]


def _amount(money: Money | None) -> str:
    return str(money.amount) if money else ""


def _order_row(order: OrderRecord, names: Mapping[str, str]) -> dict[str, str]:
    return {
        "kind": "order",
        "date": order.date_completed.isoformat() if order.date_completed else "",
        "account": names.get(order.sub_account_hierarchy_id) or order.sub_account_name,
        "account_hierarchy_id": order.sub_account_hierarchy_id,
        "direction": "BUY" if order.is_buy else "SELL",
        "is_switch": str(order.is_switch),
        "status": str(order.status),
        "description": order.investment_name,
        "quantity": str(order.quantity),
        "unit_price": _amount(order.unit_price),
        "value": _amount(order.value),
        "total": _amount(order.total),
        "amount": "",
        "balance": "",
        "currency": order.total.currency,
        "isin": order.security.isin or "",
        "sedol": order.security.sedol or "",
        "cusip": order.security.cusip or "",
        "citi_code": order.security.citi_code or "",
        "ric": order.security.ric or "",
        "product_code": order.security.product_code or "",
        "date_created": order.date_created.isoformat() if order.date_created else "",
        "order_id": str(order.id),
    }


def _cash_row(record: CashRecord, names: Mapping[str, str]) -> dict[str, str]:
    row = dict.fromkeys(COLUMNS, "")
    row.update(
        {
            "kind": "cash",
            "date": record.date.isoformat(),
            "account": names.get(record.account_hierarchy_id) or record.sub_account_name,
            "account_hierarchy_id": record.account_hierarchy_id,
            "description": record.narrative,
            "amount": str(record.amount.amount),
            "balance": str(record.balance.amount),
            "currency": record.amount.currency,
        }
    )
    return row


def build_rows(
    orders: list[OrderRecord],
    cash: list[CashRecord],
    *,
    account_names: Mapping[str, str] | None = None,
) -> list[dict[str, str]]:
    """Build the lossless rows (orders first, then cash)."""
    names = account_names or {}
    return [_order_row(o, names) for o in orders] + [_cash_row(c, names) for c in cash]


def write_csv(rows: list[dict[str, str]], path: Path) -> None:
    """Write the lossless CSV to ``path``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
