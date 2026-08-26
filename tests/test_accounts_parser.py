"""Tests for the StaticTransactions accounts parser."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from vanguard_extractor.model import ParseError
from vanguard_extractor.parse.accounts import parse_accounts

FIXTURES = Path(__file__).parent / "fixtures"


def test_parses_accounts_and_subaccounts() -> None:
    html = (FIXTURES / "static_transactions.html").read_text()

    accounts = parse_accounts(html)

    assert len(accounts) == 2
    isa = accounts[0]
    assert isa.account_id == "VG1111111"
    assert isa.hierarchy_id == "001-0000000001"
    assert len(isa.sub_accounts) == 1

    sub = isa.sub_accounts[0]
    assert sub.hierarchy_id == "000-0000000002"
    assert sub.preferred_name == "Stocks and Shares ISA"
    assert sub.inception_date == date(2021, 2, 1)
    assert sub.homepage_url == "/en-GB/Customer/Home/000-0000000002"


def test_second_account_is_jisa() -> None:
    accounts = parse_accounts((FIXTURES / "static_transactions.html").read_text())
    jisa = accounts[1]
    assert jisa.role_type == 5
    assert jisa.sub_accounts[0].inception_date == date(2025, 12, 30)


def test_missing_config_raises() -> None:
    with pytest.raises(ParseError, match="no Accounts config"):
        parse_accounts("<html><body>no config here</body></html>")
