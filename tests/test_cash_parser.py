"""Tests for the CashTransactions parser, driven by a synthetic fixture."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from vanguard_extractor.model import ParseError
from vanguard_extractor.parse.cash import parse_cash

FIXTURES = Path(__file__).parent / "fixtures"
ACCOUNT = "001-0000000000"


@pytest.fixture
def cash_payload() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / "cash_page1.json").read_text())
    return data


def test_parses_all_rows(cash_payload: dict[str, Any]) -> None:
    rows = parse_cash(cash_payload, account_hierarchy_id=ACCOUNT)
    assert len(rows) == 6
    assert all(r.account_hierarchy_id == ACCOUNT for r in rows)


def test_interest_row(cash_payload: dict[str, Any]) -> None:
    interest = parse_cash(cash_payload, account_hierarchy_id=ACCOUNT)[0]
    assert interest.narrative == "Cash Account Interest"
    assert interest.amount.amount == Decimal("1.23")
    assert interest.amount.currency == "GBP"
    assert interest.date == date(2025, 6, 30)
    assert interest.sub_account_name == "Stocks and Shares ISA"


def test_fee_row_is_negative(cash_payload: dict[str, Any]) -> None:
    fee = parse_cash(cash_payload, account_hierarchy_id=ACCOUNT)[2]
    assert fee.narrative == "Account fee charged"
    assert fee.amount.amount == Decimal("-2.50")


def test_transfer_in_row(cash_payload: dict[str, Any]) -> None:
    transfer = parse_cash(cash_payload, account_hierarchy_id=ACCOUNT)[3]
    assert transfer.narrative.startswith("Pension Transfer In")
    assert transfer.sub_account_name == "Personal Pension"


def test_bought_and_sold_rows_present(cash_payload: dict[str, Any]) -> None:
    rows = parse_cash(cash_payload, account_hierarchy_id=ACCOUNT)
    narratives = [r.narrative for r in rows]
    assert any(n.startswith("Bought ") for n in narratives)
    assert any(n.startswith("Sold ") for n in narratives)


def test_missing_date_raises() -> None:
    payload = {
        "Result": {
            "Results": [
                {
                    "Amount": {"Amount": 1, "Currency": 40},
                    "Balance": {"Amount": 1, "Currency": 40},
                    "TransactionDate": "",
                    "Narrative": "X",
                    "SubAccountName": {"Preferred": "Y"},
                }
            ]
        }
    }
    with pytest.raises(ParseError, match="TransactionDate"):
        parse_cash(payload, account_hierarchy_id=ACCOUNT)
