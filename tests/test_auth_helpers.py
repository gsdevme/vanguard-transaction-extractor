"""Tests for pure auth helpers."""

from __future__ import annotations

import pytest

from vanguard_extractor.browser.auth import _is_secure_area


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://secure.vanguardinvestor.co.uk/en-GB/Customer/Home/StaticTransactions", True),
        ("https://my.vanguardinvestor.co.uk/secure/dashboard", True),
        ("https://login.vanguardinvestor.co.uk/login?state=abc", False),
        ("https://my.vanguardinvestor.co.uk/auth/login-mfa?ticketId=x", False),
        ("https://my.vanguardinvestor.co.uk/auth/error", False),
    ],
)
def test_is_secure_area(url: str, expected: bool) -> None:
    assert _is_secure_area(url) is expected
