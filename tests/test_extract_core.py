"""Tests for request builders and pagination (pure logic)."""

from __future__ import annotations

from datetime import date
from typing import Any

import pytest

from vanguard_extractor.extract.paginate import paginate
from vanguard_extractor.extract.requests import cash_request, orders_request


def test_orders_request_shape() -> None:
    body = orders_request("001-X", date(2021, 10, 8), date(2026, 8, 26), page=2, per_page=100)
    assert body["hierarchyId"] == "001-X"
    assert body["query"]["CurrentPage"] == 2
    assert body["query"]["ResultsPerPage"] == 100
    assert body["query"]["DateCreatedFrom"] == "2021-10-08T00:00:00.000Z"
    assert body["query"]["DateCreatedTo"] == "2026-08-26T00:00:00.000Z"
    assert body["query"]["ExecutionTypes"] == [0]


def test_cash_request_shape() -> None:
    body = cash_request("000-Y", date(2025, 12, 30), date(2026, 8, 26), page=1, per_page=50)
    assert body["hierarchyId"] == "000-Y"
    assert body["query"]["FromDate"] == "2025-12-30T00:00:00.000"  # no Z, matches SPA
    assert body["query"]["Sorting"] == [{"Direction": 1, "Field": 2}]


def _page(current: int, total: int, records: int) -> dict[str, Any]:
    return {
        "Result": {
            "Pager": {
                "CurrentPage": current,
                "TotalPages": total,
                "TotalRecords": records,
                "ResultsPerPage": 20,
            },
            "Results": [],
        }
    }


def test_paginate_fetches_all_pages() -> None:
    calls: list[int] = []

    def fetch(page: int) -> dict[str, Any]:
        calls.append(page)
        return _page(page, total=3, records=45)

    payloads = paginate(fetch)

    assert calls == [1, 2, 3]
    assert len(payloads) == 3


def test_paginate_stops_on_single_page() -> None:
    payloads = paginate(lambda page: _page(1, total=1, records=5))
    assert len(payloads) == 1


def test_paginate_stops_when_empty() -> None:
    payloads = paginate(lambda page: _page(1, total=0, records=0))
    assert len(payloads) == 1


def test_paginate_respects_max_pages() -> None:
    with pytest.raises(Exception, match="max_pages"):
        paginate(lambda page: _page(page, total=999, records=10), max_pages=3)
