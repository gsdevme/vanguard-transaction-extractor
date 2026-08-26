"""Tests for the lossless raw CSV exporter."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from vanguard_extractor.export.raw_csv import COLUMNS, build_rows, write_csv
from vanguard_extractor.parse.cash import parse_cash
from vanguard_extractor.parse.orders import parse_orders

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / name).read_text())
    return data


def test_build_rows_includes_all_records() -> None:
    orders = parse_orders(_load("orders_page1.json"))
    cash = parse_cash(_load("cash_page1.json"), account_hierarchy_id="001-0000000000")

    rows = build_rows(orders, cash)

    assert len(rows) == len(orders) + len(cash)  # lossless: nothing dropped
    assert rows[0]["kind"] == "order"
    assert rows[-1]["kind"] == "cash"


def test_order_row_has_identifiers() -> None:
    orders = parse_orders(_load("orders_page1.json"))
    row = build_rows(orders, [])[0]
    assert row["isin"] == "GB00TEST0001"
    assert row["sedol"] == "TEST001"
    assert row["direction"] == "BUY"
    assert row["order_id"] == "1001"


def test_cash_row_has_balance_and_signed_amount() -> None:
    cash = parse_cash(_load("cash_page1.json"), account_hierarchy_id="acct")
    fee = next(r for r in build_rows([], cash) if r["description"] == "Account fee charged")
    assert fee["amount"].startswith("-")  # signed, lossless
    assert fee["balance"] != ""
    assert fee["account_hierarchy_id"] == "acct"


def test_write_csv_roundtrip(tmp_path: Path) -> None:
    orders = parse_orders(_load("orders_page1.json"))
    cash = parse_cash(_load("cash_page1.json"), account_hierarchy_id="x")
    out = tmp_path / "vanguard_transactions.csv"

    write_csv(build_rows(orders, cash), out)

    with out.open() as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == COLUMNS
        loaded = list(reader)
    assert len(loaded) == len(orders) + len(cash)
