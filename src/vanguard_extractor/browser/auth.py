"""Ensure the browser session is authenticated.

Strategy (agreed with the user): rely on the persistent profile; when a real
login is needed, auto-fill the username/password from 1Password and then wait
for the user to complete MFA (or anything else) in the browser window. If
auto-fill fails, the same wait covers a fully manual login.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

from playwright.sync_api import Error as PlaywrightError

from vanguard_extractor.browser.api import STATIC_TRANSACTIONS_URL

if TYPE_CHECKING:
    from playwright.sync_api import Page

    from vanguard_extractor.secrets_op import Credentials

logger = logging.getLogger("vanguard_extractor.auth")

CredentialsProvider = Callable[[], "Credentials"]

_USERNAME_SELECTOR = "#vg-auth0-login-username"
_PASSWORD_SELECTOR = "#vg-auth0-login-password"
_ACCOUNTS_MARKER = '"Accounts"'


class AuthError(RuntimeError):
    """Raised when the session cannot be authenticated."""


def ensure_authenticated(
    page: Page,
    credentials_provider: CredentialsProvider | None,
    *,
    poll_seconds: float = 3.0,
    timeout_seconds: float = 300.0,
) -> None:
    """Make sure the page's session can reach the secure transactions area."""
    page.goto(STATIC_TRANSACTIONS_URL, wait_until="domcontentloaded")
    if _ACCOUNTS_MARKER in page.content():
        logger.info("existing session is already authenticated")
        return

    logger.info("login required")
    if credentials_provider is not None:
        _attempt_autofill(page, credentials_provider)
    logger.info("Please complete login / MFA in the browser window — waiting…")
    _wait_until_secure(page, poll_seconds, timeout_seconds)
    logger.info("authentication successful")


def _attempt_autofill(page: Page, credentials_provider: CredentialsProvider) -> None:
    """Fill and submit the login form, leaving any failure to manual login.

    Playwright errors quote the value being filled, so only the error type is logged.
    """
    try:
        creds = credentials_provider()
    except Exception as exc:  # 1Password unavailable / not configured
        logger.warning("could not get credentials from 1Password (%s); log in manually", exc)
        return
    try:
        page.fill(_USERNAME_SELECTOR, creds.username, timeout=10_000)
        page.fill(_PASSWORD_SELECTOR, creds.password, timeout=10_000)
        page.press(_PASSWORD_SELECTOR, "Enter")
        logger.info("submitted credentials from 1Password")
    except PlaywrightError as exc:
        logger.warning(
            "could not auto-fill the login form (%s); log in manually", type(exc).__name__
        )


def _wait_until_secure(page: Page, poll_seconds: float, timeout_seconds: float) -> None:
    """Poll (without navigating) until the browser reaches the secure area."""
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        page.wait_for_timeout(poll_seconds * 1000)
        if _is_secure_area(page.url):
            return
    raise AuthError("timed out waiting for authentication")


def _is_secure_area(url: str) -> bool:
    if "login" in url or "/auth" in url:
        return False
    return "my.vanguardinvestor.co.uk/secure" in url or "secure.vanguardinvestor.co.uk" in url
