"""Reconnaissance capture: record a human-driven browsing session.

For milestone M1 we don't yet know Vanguard's selectors or JSON endpoints, so
the most reliable way to discover them is to record everything while a human
logs in (completing MFA) and clicks through the pages we care about. The
resulting captures drive redaction and the M2 parsers.

The session is driven entirely in the browser window — there is no terminal
prompt. It records all traffic, snapshots each page as it loads, and finishes
when you **close the browser window** (or press Ctrl-C in the terminal).
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from playwright.sync_api import Error as PlaywrightError

from vanguard_extractor.browser.capture import CaptureRecorder
from vanguard_extractor.browser.session import browser_session
from vanguard_extractor.config import HOME_URL, RunConfig

if TYPE_CHECKING:
    from playwright.sync_api import BrowserContext, Page

logger = logging.getLogger("vanguard_extractor.recon")

_INSTRUCTIONS = """
==============================================================================
 RECON CAPTURE — the open browser window is recording all traffic.

 In that window, please:
   1. Click "Log in" (top right), then sign in (1Password can autofill;
      complete MFA if prompted).
   2. Open EACH account in turn.
   3. For each account, open its Transactions/Activity and page through the
      ENTIRE history (click every "next"/"load more").
   4. Open Holdings/Investments and each holding's product page (for ISIN /
      SEDOL / ticker).

 Saving to: {session_dir}

 >>> When you have visited every page, CLOSE THE BROWSER WINDOW to finish. <<<
==============================================================================
"""


def _safe_snapshot(recorder: CaptureRecorder, page: Page) -> None:
    url = page.url
    if not url.startswith("http"):
        return
    try:
        recorder.snapshot(page, url)
    except PlaywrightError as exc:
        logger.debug("could not snapshot %s: %s", url, exc)


def _wait_until_closed(context: BrowserContext) -> None:
    """Block until the user closes the browser (all pages gone)."""
    try:
        while context.pages:
            context.pages[0].wait_for_timeout(1000)
    except PlaywrightError:
        pass  # browser/page closed mid-wait


def run_recon(
    config: RunConfig,
    *,
    wait_for_finish: Callable[[BrowserContext], None] = _wait_until_closed,
    now: Callable[[], str] = lambda: time.strftime("%Y%m%d-%H%M%S"),
) -> Path:
    """Record a human-driven session and return the capture directory."""
    session_dir = config.captures_dir / now()
    recorder = CaptureRecorder(session_dir)

    with browser_session(config) as context:
        recorder.attach(context)

        def on_load(loaded: Page) -> None:
            _safe_snapshot(recorder, loaded)

        def register(page: Page) -> None:
            page.on("load", on_load)

        context.on("page", register)
        page = context.pages[0] if context.pages else context.new_page()
        register(page)
        page.goto(HOME_URL)

        logger.info(_INSTRUCTIONS.format(session_dir=session_dir))
        try:
            wait_for_finish(context)
        except KeyboardInterrupt:
            logger.info("interrupted — finishing capture")

        for open_page in list(context.pages):
            _safe_snapshot(recorder, open_page)
        manifest = recorder.write_manifest()

    logger.info("recon complete: %d captures, manifest at %s", recorder.count, manifest)
    return session_dir
