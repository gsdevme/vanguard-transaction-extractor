"""Tests for the Wealthfolio exporter mapping."""

from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from vanguard_extractor.export.wealthfolio import (
    COLUMNS,
    ProductSymbolMapError,
    account_slug,
    build_rows,
    classify_cash,
    load_product_symbol_map,
    write_csv,
    write_csv_per_account,
)
from vanguard_extractor.parse.cash import parse_cash
from vanguard_extractor.parse.orders import parse_orders

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / name).read_text())
    return data


@pytest.mark.parametrize(
    ("narrative", "action", "activity_type"),
    [
        ("Cash Account Interest", "emit", "INTEREST"),
        ("Regular Deposit", "emit", "DEPOSIT"),
        ("Deposit for Investment Purchases", "emit", "DEPOSIT"),
        ("Single Personal Pension Contribution", "emit", "DEPOSIT"),
        ("Pension Contribution Tax Relief", "emit", "DEPOSIT"),
        ("Pension Transfer In from Example Scheme", "emit", "TRANSFER_IN"),
        ("Account fee charged", "emit", "FEE"),
        ("Account Fee for the period 02-Aug-2021 to 01-Nov-2021", "emit", "FEE"),
        ("Account fee cleared", "emit", "DEPOSIT"),
        ("Selling of account investments for payment of Account Fee", "skip", ""),
        ("Bought 2.5 Test Fund", "skip", ""),
        ("Sold 3 Test ETF", "skip", ""),
        ("Some brand new narrative", "unknown", ""),
    ],
)
def test_classify_cash(narrative: str, action: str, activity_type: str) -> None:
    mapping = classify_cash(narrative)
    assert mapping.action == action
    assert mapping.activity_type == activity_type


def test_build_rows_from_fixtures() -> None:
    orders = parse_orders(_load("orders_page1.json"))
    cash = parse_cash(_load("cash_page1.json"), account_hierarchy_id="001-0000000000")

    export = build_rows(orders, cash)
    rows = export.rows

    # 3 completed orders (pending skipped) + 4 emitted cash rows (2 bought/sold skipped).
    activity_types = [r["activityType"] for r in rows]
    assert activity_types.count("BUY") == 2
    assert activity_types.count("SELL") == 1
    assert activity_types.count("INTEREST") == 1
    assert activity_types.count("DEPOSIT") == 1
    assert activity_types.count("FEE") == 1
    assert activity_types.count("TRANSFER_IN") == 1
    assert not export.unmapped_narratives


def test_pending_order_excluded() -> None:
    orders = parse_orders(_load("orders_page1.json"))
    export = build_rows(orders, [])
    assert len(export.rows) == 3  # the pending status-1 order is dropped


def test_fee_amount_is_positive() -> None:
    cash = parse_cash(_load("cash_page1.json"), account_hierarchy_id="x")
    export = build_rows([], cash)
    fee = next(r for r in export.rows if r["activityType"] == "FEE")
    assert Decimal(fee["amount"]) == Decimal("2.50")  # abs of -2.50
    assert fee["symbol"] == "$CASH-GBP"


def test_externally_cleared_fee_has_zero_net_cash_impact() -> None:
    payload = {
        "Result": {
            "Results": [
                {
                    "Amount": {"Amount": -10.00, "Currency": 40},
                    "Balance": {"Amount": 90.00, "Currency": 40},
                    "TransactionDate": "2025-01-02T00:00:00",
                    "Narrative": "Account fee charged",
                    "SubAccountName": {"Preferred": "Pension"},
                },
                {
                    "Amount": {"Amount": 10.00, "Currency": 40},
                    "Balance": {"Amount": 100.00, "Currency": 40},
                    "TransactionDate": "2025-01-02T00:00:00",
                    "Narrative": "Account fee cleared",
                    "SubAccountName": {"Preferred": "Pension"},
                },
            ]
        }
    }
    cash = parse_cash(payload, account_hierarchy_id="x")

    rows = build_rows([], cash).rows

    assert [(row["activityType"], Decimal(row["amount"])) for row in rows] == [
        ("FEE", Decimal("10.00")),
        ("DEPOSIT", Decimal("10.00")),
    ]


def test_order_row_uses_product_code_symbol_with_isin() -> None:
    orders = parse_orders(_load("orders_page1.json"))
    buy = build_rows(orders, []).rows[0]
    assert buy["symbol"] == "TGAC"  # ProductCode as the ticker-like symbol
    assert buy["isin"] == "GB00TEST0001"
    assert buy["instrumentType"] == "EQUITY"


def test_order_row_uses_mapped_product_symbol() -> None:
    orders = parse_orders(_load("orders_page1.json"))

    buy = build_rows(orders, [], product_symbol_map={"TGAC": "TGAC.L"}).rows[0]

    assert buy["symbol"] == "TGAC.L"


def test_order_row_keeps_unmapped_product_code() -> None:
    orders = parse_orders(_load("orders_page1.json"))

    buy = build_rows(orders, [], product_symbol_map={"OTHER": "OTHER.L"}).rows[0]

    assert buy["symbol"] == "TGAC"


def test_load_product_symbol_map_returns_empty_mapping_when_missing(tmp_path: Path) -> None:
    assert load_product_symbol_map(tmp_path / "missing.json") == {}


def test_load_product_symbol_map_reads_string_pairs(tmp_path: Path) -> None:
    path = tmp_path / "product-symbol-map.json"
    path.write_text('{"VUAG.XLON.GB": "0P00018XAR.L"}', encoding="utf-8")

    assert load_product_symbol_map(path) == {"VUAG.XLON.GB": "0P00018XAR.L"}


@pytest.mark.parametrize(
    "contents",
    [
        "not json",
        "[]",
        '{"": "ABC.L"}',
        '{"VUAG.XLON.GB": ""}',
        '{"VUAG.XLON.GB": 123}',
    ],
)
def test_load_product_symbol_map_rejects_invalid_content(tmp_path: Path, contents: str) -> None:
    path = tmp_path / "product-symbol-map.json"
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(ProductSymbolMapError, match="product symbol mapping"):
        load_product_symbol_map(path)


def test_switch_comment() -> None:
    orders = parse_orders(_load("orders_page1.json"))
    rows = build_rows(orders, []).rows
    assert any(r["comment"] == "switch" for r in rows)


def test_account_names_override() -> None:
    orders = parse_orders(_load("orders_page1.json"))
    cash = parse_cash(_load("cash_page1.json"), account_hierarchy_id="000-0000000001")
    names = {"000-0000000001": "Canonical ISA", "000-0000000002": "Canonical Pension"}

    rows = build_rows(orders, cash, account_names=names).rows

    accounts = {r["account"] for r in rows}
    # Orders map by sub_account_hierarchy_id; cash by its account_hierarchy_id.
    assert accounts <= {"Canonical ISA", "Canonical Pension"}
    assert "Canonical ISA" in accounts


def test_unmapped_narrative_reported() -> None:
    payload = {
        "Result": {
            "Results": [
                {
                    "Amount": {"Amount": 5, "Currency": 40},
                    "Balance": {"Amount": 5, "Currency": 40},
                    "TransactionDate": "2025-01-01T00:00:00",
                    "Narrative": "Mysterious new thing",
                    "SubAccountName": {"Preferred": "ISA"},
                }
            ]
        }
    }
    cash = parse_cash(payload, account_hierarchy_id="x")
    export = build_rows([], cash)
    assert export.rows == []
    assert export.unmapped_narratives == ["Mysterious new thing"]


@pytest.mark.parametrize("separator", [" ", "'", "\u2011", " / ", "--"])
def test_account_slug_collapses_separators_to_one_hyphen(separator: str) -> None:
    assert account_slug(f"First{separator}Second") == "first-second"


def test_account_slug_trims_edge_punctuation() -> None:
    assert account_slug("(ISA)") == "isa"


@pytest.mark.parametrize("name", ["", "!!!"])
def test_account_slug_falls_back_when_nothing_usable_remains(name: str) -> None:
    assert account_slug(name) == "account"


def test_write_csv_per_account_splits_by_account(tmp_path: Path) -> None:
    rows = [
        {**dict.fromkeys(COLUMNS, ""), "account": "Pension", "activityType": "BUY"},
        {**dict.fromkeys(COLUMNS, ""), "account": "Pension", "activityType": "FEE"},
        {**dict.fromkeys(COLUMNS, ""), "account": "Junior ISA", "activityType": "DEPOSIT"},
    ]

    paths = write_csv_per_account(rows, tmp_path)

    names = sorted(p.name for p in paths)
    assert names == ["wealthfolio_junior-isa.csv", "wealthfolio_pension.csv"]

    pension = list(csv.DictReader((tmp_path / "wealthfolio_pension.csv").open()))
    assert len(pension) == 2
    assert {r["activityType"] for r in pension} == {"BUY", "FEE"}


def test_write_csv_roundtrip(tmp_path: Path) -> None:
    orders = parse_orders(_load("orders_page1.json"))
    rows = build_rows(orders, []).rows
    out = tmp_path / "wealthfolio.csv"

    write_csv(rows, out)

    with out.open() as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == COLUMNS
        loaded = list(reader)
    assert len(loaded) == len(rows)
    assert loaded[0]["activityType"] == "BUY"


def test_write_csv_sorts_by_date_then_cash_safe_activity_order(tmp_path: Path) -> None:
    rows = [
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-02", "activityType": "BUY"},
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-01", "activityType": "FEE"},
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-01", "activityType": "INTEREST"},
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-01", "activityType": "BUY"},
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-01", "activityType": "TRANSFER_IN"},
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-01", "activityType": "SELL"},
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-01", "activityType": "TAX"},
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-01", "activityType": "DIVIDEND"},
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-01", "activityType": "WITHDRAWAL"},
        {**dict.fromkeys(COLUMNS, ""), "date": "2024-01-01", "activityType": "DEPOSIT"},
    ]
    out = tmp_path / "wealthfolio.csv"

    write_csv(rows, out)

    loaded = list(csv.DictReader(out.open()))
    assert [(row["date"], row["activityType"]) for row in loaded] == [
        ("2024-01-01", "TRANSFER_IN"),
        ("2024-01-01", "DEPOSIT"),
        ("2024-01-01", "DIVIDEND"),
        ("2024-01-01", "INTEREST"),
        ("2024-01-01", "SELL"),
        ("2024-01-01", "FEE"),
        ("2024-01-01", "BUY"),
        ("2024-01-01", "TAX"),
        ("2024-01-01", "WITHDRAWAL"),
        ("2024-01-02", "BUY"),
    ]
