"""Tests for the Orders (trades) parser, driven by a synthetic fixture."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from vanguard_extractor.model import ParseError
from vanguard_extractor.parse.common import parse_pager
from vanguard_extractor.parse.orders import parse_orders

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def orders_payload() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / "orders_page1.json").read_text())
    return data


def test_parses_all_rows(orders_payload: dict[str, Any]) -> None:
    orders = parse_orders(orders_payload)
    assert len(orders) == 4


def test_buy_row_fields(orders_payload: dict[str, Any]) -> None:
    buy = parse_orders(orders_payload)[0]

    assert buy.id == 1001
    assert buy.is_buy and not buy.is_sell
    assert buy.is_switch is False
    assert buy.status == 4
    assert buy.quantity == Decimal("2.5")
    assert buy.unit_price is not None
    assert buy.unit_price.amount == Decimal("200.00")
    assert buy.unit_price.currency == "GBP"
    assert buy.total.amount == Decimal("500.00")
    assert buy.date_completed == date(2024, 1, 17)
    assert buy.security.isin == "GB00TEST0001"
    assert buy.security.sedol == "TEST001"
    assert buy.security.citi_code == "AAAA"


def test_sell_row(orders_payload: dict[str, Any]) -> None:
    sell = parse_orders(orders_payload)[1]
    assert sell.is_sell and not sell.is_buy
    assert sell.security.cusip is None  # empty string normalises to None


def test_switch_flag(orders_payload: dict[str, Any]) -> None:
    switch = parse_orders(orders_payload)[2]
    assert switch.is_switch is True
    assert switch.sub_account_name == "Personal Pension"


def test_pending_row_has_no_completion_date(orders_payload: dict[str, Any]) -> None:
    pending = parse_orders(orders_payload)[3]
    assert pending.status == 1
    assert pending.unit_price is None  # no execution price yet
    assert pending.date_completed is None
    assert pending.date_created == date(2026, 7, 30)


def test_pager(orders_payload: dict[str, Any]) -> None:
    pager = parse_pager(orders_payload)
    assert pager.current_page == 1
    assert pager.total_pages == 2
    assert pager.total_records == 9
    assert pager.results_per_page == 5


def test_unknown_currency_raises() -> None:
    payload = {
        "Result": {
            "Results": [
                {
                    "Id": 1,
                    "InvestmentName": "X",
                    "SubAccountName": "Y",
                    "SubAccountHierarchyId": "z",
                    "BuyOrSell": 1,
                    "IsSwitch": False,
                    "Status": 4,
                    "Amounts": {
                        "Value": {"Amount": 1, "Currency": 999},
                        "Quantity": 1,
                        "TotalAmount": {"Amount": 1, "Currency": 999},
                        "UnitPrice": {"Amount": 1, "Currency": 999},
                    },
                    "Instrument": {"Name": "X"},
                }
            ]
        }
    }
    with pytest.raises(ParseError, match="currency"):
        parse_orders(payload)


def test_missing_results_raises() -> None:
    with pytest.raises(ParseError, match=r"Result\.Results"):
        parse_orders({"Result": {}})
