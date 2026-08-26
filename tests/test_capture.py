"""Tests for the pure helpers in the capture recorder."""

from __future__ import annotations

import pytest

from vanguard_extractor.browser.capture import (
    extension_for,
    is_first_party,
    is_interesting,
    is_noise,
    slugify_url,
)


@pytest.mark.parametrize(
    ("content_type", "expected"),
    [
        ("application/json", "json"),
        ("application/json; charset=utf-8", "json"),
        ("text/html; charset=utf-8", "html"),
        ("application/xhtml+xml", "html"),
        ("text/plain", "txt"),
        ("image/png", "bin"),
        ("", "bin"),
    ],
)
def test_extension_for(content_type: str, expected: str) -> None:
    assert extension_for(content_type) == expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.vanguardinvestor.co.uk/", "root"),
        ("https://www.vanguardinvestor.co.uk/api/accounts", "api-accounts"),
        (
            "https://www.vanguardinvestor.co.uk/Investor/secure/transactions?page=2",
            "investor-secure-transactions",
        ),
    ],
)
def test_slugify_url(url: str, expected: str) -> None:
    assert slugify_url(url) == expected


def test_slugify_url_truncates() -> None:
    url = "https://x.test/" + "a" * 200
    assert len(slugify_url(url, max_len=60)) == 60


@pytest.mark.parametrize(
    ("content_type", "resource_type", "expected"),
    [
        ("text/html", "document", True),
        ("application/json", "xhr", True),
        ("application/json", "fetch", True),
        ("text/css", "stylesheet", False),
        ("image/png", "image", False),
        ("application/javascript", "script", False),
    ],
)
def test_is_interesting(content_type: str, resource_type: str, expected: bool) -> None:
    assert is_interesting(content_type, resource_type) is expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.vanguardinvestor.co.uk/api/productList", True),
        ("https://my.vanguardinvestor.co.uk/auth/api/config", True),
        ("https://corp-pmj-ukpi.web.vanguard.com/files/x.json", True),
        ("https://h.online-metrix.net/abc", False),
        ("https://4598102.fls.doubleclick.net/activityi", False),
        ("https://evil-vanguardinvestor.co.uk.attacker.com/x", False),
    ],
)
def test_is_first_party(url: str, expected: bool) -> None:
    assert is_first_party(url) is expected


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://my.vanguardinvestor.co.uk/auth/api/csp-violation", True),
        ("https://corp-pmj-ukpi.web.vanguard.com/files/uk_b2c/cc/prod/onetrust/x.json", True),
        ("https://www.vanguardinvestor.co.uk/api/productList", False),
    ],
)
def test_is_noise(url: str, expected: bool) -> None:
    assert is_noise(url) is expected
