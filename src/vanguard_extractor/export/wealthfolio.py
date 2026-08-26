"""Map parsed records to Wealthfolio activity-import rows.

Wealthfolio import columns (see https://wealthfolio.app/docs/guide/csv-import/):
    date, symbol, instrumentType, quantity, activityType, unitPrice, currency,
    fee, amount, fxRate, subtype, isin, account, comment

Design choices (agreed with the user):
- Orders are the source of truth for trades; the cash statement's
  ``Bought …``/``Sold …`` rows are their cash legs and are dropped.
- Account fees: one FEE per fee (the debit). An ``Account fee cleared`` credit
  is external funding and becomes a DEPOSIT; ``Selling … for payment of …
  fee`` is dropped because its completed order is the source of truth.
- Only completed orders (status 4) are exported; pending orders are skipped.
- Order symbols use the root product-symbol map when present and otherwise
  retain Vanguard's ProductCode. The canonical identifier remains in ``isin``.
"""

from __future__ import annotations

import csv
import json
import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from vanguard_extractor.model import CashRecord, OrderRecord

logger = logging.getLogger("vanguard_extractor.wealthfolio")

COLUMNS = [
    "date",
    "symbol",
    "instrumentType",
    "quantity",
    "activityType",
    "unitPrice",
    "currency",
    "fee",
    "amount",
    "fxRate",
    "subtype",
    "isin",
    "account",
    "comment",
]

STATUS_COMPLETED = 4

_ACTIVITY_TYPE_SORT_ORDER = {
    "TRANSFER_IN": 0,
    "DEPOSIT": 1,
    "DIVIDEND": 2,
    "INTEREST": 3,
    "SELL": 4,
    "FEE": 5,
    "BUY": 6,
}


class ProductSymbolMapError(ValueError):
    """Raised when the product-symbol mapping file is unusable."""


def load_product_symbol_map(path: Path) -> dict[str, str]:
    """Load a Vanguard product-code to Yahoo-symbol mapping from JSON."""
    try:
        raw: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError) as exc:
        raise ProductSymbolMapError(
            f"cannot load product symbol mapping from {path}: {exc}"
        ) from exc

    if not isinstance(raw, dict):
        raise ProductSymbolMapError(f"product symbol mapping in {path} must be a JSON object")

    mapping: dict[str, str] = {}
    for product_code, symbol in raw.items():
        if (
            not isinstance(product_code, str)
            or not product_code.strip()
            or not isinstance(symbol, str)
            or not symbol.strip()
        ):
            raise ProductSymbolMapError(
                f"product symbol mapping in {path} must contain non-empty string pairs"
            )
        mapping[product_code] = symbol
    return mapping


@dataclass(frozen=True, slots=True)
class CashMapping:
    """How a cash narrative maps to Wealthfolio."""

    action: str  # "emit" | "skip" | "unknown"
    activity_type: str = ""
    subtype: str = ""


def classify_cash(narrative: str) -> CashMapping:
    """Classify a cash-statement narrative into a Wealthfolio activity."""
    text = narrative.strip().lower()

    # Cash legs of trades (Orders is source of truth): drop.
    if text.startswith(("bought ", "sold ")):
        return CashMapping("skip")
    if text == "account fee cleared":
        return CashMapping("emit", "DEPOSIT")
    if text.startswith("selling of account investments for payment"):
        return CashMapping("skip")

    if text == "account fee charged" or text.startswith("account fee for the period"):
        return CashMapping("emit", "FEE")
    if "interest" in text:
        return CashMapping("emit", "INTEREST")
    if text.startswith("pension transfer in") or text.startswith("transfer in"):
        return CashMapping("emit", "TRANSFER_IN", "EXTERNAL")
    if "dividend" in text:
        return CashMapping("emit", "DIVIDEND")
    if (
        text.startswith(("regular deposit", "deposit for"))
        or "contribution" in text
        or "tax relief" in text
    ):
        return CashMapping("emit", "DEPOSIT")

    return CashMapping("unknown")


@dataclass(frozen=True, slots=True)
class WealthfolioExport:
    rows: list[dict[str, str]]
    unmapped_narratives: list[str] = field(default_factory=list)


def build_rows(
    orders: list[OrderRecord],
    cash: list[CashRecord],
    *,
    account_names: Mapping[str, str] | None = None,
    product_symbol_map: Mapping[str, str] | None = None,
) -> WealthfolioExport:
    """Build Wealthfolio rows from parsed orders and cash records."""
    names = account_names or {}
    symbols = product_symbol_map or {}
    rows = [_order_row(o, names, symbols) for o in orders if o.status == STATUS_COMPLETED]

    unmapped: list[str] = []
    for record in cash:
        mapping = classify_cash(record.narrative)
        if mapping.action == "emit":
            rows.append(_cash_row(record, mapping, names))
        elif mapping.action == "unknown":
            unmapped.append(record.narrative)

    for narrative in dict.fromkeys(unmapped):  # unique, order-preserving
        logger.warning("unmapped cash narrative (left out of Wealthfolio): %r", narrative)

    return WealthfolioExport(rows=rows, unmapped_narratives=unmapped)


def _order_row(
    order: OrderRecord, names: Mapping[str, str], product_symbol_map: Mapping[str, str]
) -> dict[str, str]:
    when = order.date_completed or order.date_created
    account = names.get(order.sub_account_hierarchy_id) or order.sub_account_name
    product_code = order.security.product_code or ""
    return {
        "date": when.isoformat() if when else "",
        "symbol": product_symbol_map.get(product_code, product_code),
        "instrumentType": "EQUITY",
        "quantity": str(order.quantity),
        "activityType": "BUY" if order.is_buy else "SELL",
        "unitPrice": str(order.unit_price.amount) if order.unit_price else "",
        "currency": order.total.currency,
        "fee": "0",
        "amount": str(order.total.amount),
        "fxRate": "",
        "subtype": "",
        "isin": order.security.isin or "",
        "account": account,
        "comment": "switch" if order.is_switch else "",
    }


def _cash_row(record: CashRecord, mapping: CashMapping, names: Mapping[str, str]) -> dict[str, str]:
    account = names.get(record.account_hierarchy_id) or record.sub_account_name
    return {
        "date": record.date.isoformat(),
        "symbol": f"$CASH-{record.amount.currency}",
        "instrumentType": "",
        "quantity": "1",
        "activityType": mapping.activity_type,
        "unitPrice": "1",
        "currency": record.amount.currency,
        "fee": "0",
        "amount": str(abs(record.amount.amount)),
        "fxRate": "",
        "subtype": mapping.subtype,
        "isin": "",
        "account": account,
        "comment": record.narrative,
    }


def write_csv(rows: list[dict[str, str]], path: Path) -> None:
    """Write Wealthfolio rows to ``path`` in cash-safe chronological order."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(
            sorted(
                rows,
                key=lambda row: (
                    row["date"],
                    _ACTIVITY_TYPE_SORT_ORDER.get(
                        row["activityType"], len(_ACTIVITY_TYPE_SORT_ORDER)
                    ),
                ),
            )
        )


def account_slug(name: str) -> str:
    """Filesystem-safe slug for an account name (for per-account filenames)."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "account"


def write_csv_per_account(
    rows: list[dict[str, str]], out_dir: Path, *, prefix: str = "wealthfolio"
) -> list[Path]:
    """Write one Wealthfolio CSV per account; returns the paths written."""
    by_account: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        by_account.setdefault(row["account"], []).append(row)

    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for account, account_rows in by_account.items():
        path = out_dir / f"{prefix}_{account_slug(account)}.csv"
        write_csv(account_rows, path)
        paths.append(path)
    return paths
