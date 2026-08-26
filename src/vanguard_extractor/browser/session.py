"""Launch a persistent, headful Playwright session.

Uses the real Chrome channel with automation fingerprints removed, which avoids
most of Vanguard's bot detection (ThreatMetrix et al.). A persistent context (a
real on-disk profile) keeps cookies between runs, reducing MFA frequency.
"""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from vanguard_extractor.config import RunConfig

if TYPE_CHECKING:
    from playwright.sync_api import BrowserContext, Playwright

logger = logging.getLogger("vanguard_extractor.session")

# Removes navigator.webdriver so scripts can't trivially detect automation.
_STEALTH_INIT = "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"


def _launch(playwright: Playwright, config: RunConfig, channel: str | None) -> BrowserContext:
    return playwright.chromium.launch_persistent_context(
        user_data_dir=str(config.browser_profile_dir),
        channel=channel,
        headless=config.headless,
        viewport={"width": 1440, "height": 900},
        args=["--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--enable-automation"],
    )


@contextmanager
def browser_session(config: RunConfig) -> Iterator[BrowserContext]:
    """Yield a persistent browser context, closing it on exit."""
    config.browser_profile_dir.mkdir(parents=True, exist_ok=True)
    logger.info(
        "launching browser (channel=%s, headless=%s, profile=%s)",
        config.browser_channel,
        config.headless,
        config.browser_profile_dir,
    )
    with sync_playwright() as playwright:
        try:
            context = _launch(playwright, config, config.browser_channel)
        except PlaywrightError as exc:
            logger.warning(
                "channel %r unavailable (%s); falling back to bundled Chromium",
                config.browser_channel,
                exc,
            )
            context = _launch(playwright, config, None)

        context.add_init_script(_STEALTH_INIT)
        try:
            yield context
        finally:
            # The user may have already closed the browser.
            with contextlib.suppress(PlaywrightError):
                context.close()
