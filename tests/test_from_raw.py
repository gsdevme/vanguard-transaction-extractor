"""Round-trip: records -> raw CSV -> records -> same Wealthfolio output."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from vanguard_extractor.export import raw_csv, wealthfolio
from vanguard_extractor.extract.from_raw import records_from_raw_csv
from vanguard_extractor.parse.cash import parse_cash
from vanguard_extractor.parse.orders import parse_orders

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / name).read_text())
    return data


def test_raw_csv_roundtrip_reproduces_wealthfolio(tmp_path: Path) -> None:
    orders = parse_orders(_load("orders_page1.json"))
    cash = parse_cash(_load("cash_page1.json"), account_hierarchy_id="000-0000000001")
    names = {"000-0000000001": "ISA", "000-0000000002": "Pension"}

    # Direct Wealthfolio output.
    direct = wealthfolio.build_rows(orders, cash, account_names=names).rows

    # Write raw CSV (with normalized names), then rebuild from it.
    raw_path = tmp_path / "vanguard_transactions.csv"
    raw_csv.write_csv(raw_csv.build_rows(orders, cash, account_names=names), raw_path)
    reorders, recash = records_from_raw_csv(raw_path)
    rebuilt = wealthfolio.build_rows(reorders, recash).rows

    assert Counter(r["activityType"] for r in rebuilt) == Counter(r["activityType"] for r in direct)
    assert {r["account"] for r in rebuilt} == {r["account"] for r in direct}
    assert len(rebuilt) == len(direct)


def test_roundtrip_preserves_identifiers_and_amounts(tmp_path: Path) -> None:
    orders = parse_orders(_load("orders_page1.json"))
    raw_path = tmp_path / "raw.csv"
    raw_csv.write_csv(raw_csv.build_rows(orders, []), raw_path)

    reorders, _ = records_from_raw_csv(raw_path)

    original = {o.id: o for o in orders}
    for ro in reorders:
        assert ro.security.isin == original[ro.id].security.isin
        assert ro.quantity == original[ro.id].quantity
        assert ro.buy_or_sell == original[ro.id].buy_or_sell
        assert ro.is_switch == original[ro.id].is_switch
