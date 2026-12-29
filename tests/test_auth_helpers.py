"""Tests for auth helpers, using a fake page instead of a browser."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest
from playwright.sync_api import Error as PlaywrightError

from vanguard_extractor.browser.auth import _attempt_autofill, _is_secure_area
from vanguard_extractor.secrets_op import Credentials

if TYPE_CHECKING:
    from playwright.sync_api import Page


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


class _UnfillablePage:
    """Fails like Playwright does, quoting the attempted value in the call log."""

    def fill(self, selector: str, value: str, *, timeout: float) -> None:
        raise PlaywrightError(f'Page.fill: Timeout {timeout}ms exceeded.\n  - fill("{value}")')


def test_autofill_failure_does_not_log_credentials(caplog: pytest.LogCaptureFixture) -> None:
    page = cast("Page", _UnfillablePage())

    _attempt_autofill(page, lambda: Credentials(username="fake-user", password="fake-pass"))

    assert "log in manually" in caplog.text
    assert "fake-user" not in caplog.text
    assert "fake-pass" not in caplog.text
