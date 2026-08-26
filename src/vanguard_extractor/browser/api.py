"""Browser-backed implementation of the transactions API.

Runs authenticated POSTs as same-origin ``fetch`` calls inside the logged-in
page, so they inherit the session cookies exactly as the SPA's own calls do.
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from playwright.sync_api import Page

logger = logging.getLogger("vanguard_extractor.api")

SECURE_BASE = "https://secure.vanguardinvestor.co.uk"
STATIC_TRANSACTIONS_URL = f"{SECURE_BASE}/en-GB/Customer/Home/StaticTransactions"

_FETCH_JS = """
async ({ path, body }) => {
    const response = await fetch(path, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'X-Requested-With': 'XMLHttpRequest',
        },
        credentials: 'include',
        body: JSON.stringify(body),
    });
    return { status: response.status, text: await response.text() };
}
"""


class VanguardApiError(RuntimeError):
    """Raised when an authenticated API call fails."""


class SecureApi:
    """Talks to the secure FNZ API through a logged-in Playwright page."""

    def __init__(self, page: Page) -> None:
        self._page = page

    def load_static_transactions(self) -> str:
        """Navigate to the transactions page (secure origin) and return its HTML."""
        self._page.goto(STATIC_TRANSACTIONS_URL, wait_until="domcontentloaded")
        return self._page.content()

    def post_json(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        """POST ``body`` to a secure-origin ``path`` and return the parsed JSON."""
        result = cast(
            "dict[str, Any]",
            self._page.evaluate(_FETCH_JS, {"path": path, "body": body}),
        )
        status = result.get("status")
        if status != 200:
            raise VanguardApiError(f"POST {path} returned HTTP {status}")
        return cast("dict[str, Any]", json.loads(result["text"]))
