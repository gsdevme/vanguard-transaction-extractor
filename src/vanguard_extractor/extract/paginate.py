"""Generic pagination over the Pager-based endpoints."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from vanguard_extractor.model import ParseError
from vanguard_extractor.parse.common import parse_pager

FetchPage = Callable[[int], dict[str, Any]]


def paginate(fetch_page: FetchPage, *, max_pages: int = 10_000) -> list[dict[str, Any]]:
    """Fetch pages 1..TotalPages, returning every payload.

    ``fetch_page(page)`` returns the raw JSON payload for that page. Iteration
    stops at ``Pager.TotalPages`` (or immediately if there are no records).
    """
    payloads: list[dict[str, Any]] = []
    page = 1
    while page <= max_pages:
        payload = fetch_page(page)
        payloads.append(payload)
        pager = parse_pager(payload)
        if pager.total_pages <= page or pager.total_records == 0:
            break
        page += 1
    else:
        raise ParseError(f"pagination exceeded max_pages={max_pages}")
    return payloads
