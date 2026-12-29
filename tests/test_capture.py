"""Tests for the capture recorder and its pure helpers."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast

import pytest

from vanguard_extractor.browser.capture import (
    CaptureRecorder,
    extension_for,
    is_first_party,
    is_interesting,
    is_noise,
    slugify_url,
)

if TYPE_CHECKING:
    from playwright.sync_api import Response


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


def _manifest_entry(tmp_path: Path, url: str, post_data: str) -> dict[str, Any]:
    """Record one JSON response and return its line from the written manifest."""
    response = SimpleNamespace(
        url=url,
        status=200,
        headers={"content-type": "application/json"},
        request=SimpleNamespace(resource_type="fetch", method="POST", post_data=post_data),
        body=lambda: b"{}",
    )
    recorder = CaptureRecorder(tmp_path)
    recorder._on_response(cast("Response", response))
    entry: dict[str, Any] = json.loads(recorder.write_manifest().read_text(encoding="utf-8"))
    return entry


def test_recorder_keeps_secure_api_request_body(tmp_path: Path) -> None:
    url = "https://secure.vanguardinvestor.co.uk/en-GB/Api/Transactions/Orders/Post"

    assert _manifest_entry(tmp_path, url, '{"page": 1}')["request_body"] == '{"page": 1}'


@pytest.mark.parametrize(
    "url",
    [
        "https://login.vanguardinvestor.co.uk/co/authenticate",
        "https://my.vanguardinvestor.co.uk/auth/api/login",
        "https://secure.vanguardinvestor.co.uk/signin-callback",
    ],
)
def test_recorder_omits_request_body_outside_secure_api(tmp_path: Path, url: str) -> None:
    entry = _manifest_entry(tmp_path, url, '{"password": "fake-pass"}')

    assert entry["url"] == url
    assert entry["request_body"] is None
