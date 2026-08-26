"""Test the extraction pipeline with a fake API (no browser)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from vanguard_extractor.extract.pipeline import extract_all
from vanguard_extractor.extract.requests import CASH_PATH, ORDERS_PATH

FIXTURES = Path(__file__).parent / "fixtures"


class FakeApi:
    """Serves fixtures; single page per endpoint."""

    def __init__(self) -> None:
        self.static = (FIXTURES / "static_transactions.html").read_text()
        self.orders: dict[str, Any] = json.loads((FIXTURES / "orders_page1.json").read_text())
        self.cash: dict[str, Any] = json.loads((FIXTURES / "cash_page1.json").read_text())
        self.calls: list[str] = []

    def load_static_transactions(self) -> str:
        return self.static

    def post_json(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        self.calls.append(body["hierarchyId"])
        if path == ORDERS_PATH:
            return self.orders
        if path == CASH_PATH:
            return self.cash
        raise AssertionError(path)


def test_extract_all_aggregates_and_dedupes() -> None:
    api = FakeApi()

    orders, cash, account_names = extract_all(api, per_page=100)

    # Two sub-accounts in the fixture, each served the same fixture page.
    # Orders dedupe by id -> 4 unique; cash dedupe by key per hierarchy -> 12 (6 x 2 accounts).
    assert len(orders) == 4
    assert len(cash) == 12
    # Queried each sub-account's hierarchy id (000-...).
    assert set(api.calls) == {"000-0000000002", "000-0000000004"}
    # Canonical account names keyed by sub-account hierarchy id.
    assert account_names == {
        "000-0000000002": "Stocks and Shares ISA",
        "000-0000000004": "Junior ISA",
    }


def test_extract_all_queries_from_start_of_inception_month() -> None:
    captured: list[tuple[str, dict[str, Any]]] = []

    class RecordingApi(FakeApi):
        def load_static_transactions(self) -> str:
            return self.static.replace("2021-02-01T00:00:00", "2021-10-08T00:00:00")

        def post_json(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
            captured.append((path, body))
            return super().post_json(path, body)

    extract_all(RecordingApi())
    assert captured  # sanity: requests were issued

    isa_orders = next(
        b for path, b in captured if path == ORDERS_PATH and b["hierarchyId"] == "000-0000000002"
    )
    assert isa_orders["query"]["DateCreatedFrom"] == "2021-10-01T00:00:00.000Z"

    isa_cash = next(
        b for path, b in captured if path == CASH_PATH and b["hierarchyId"] == "000-0000000002"
    )
    assert isa_cash["query"]["FromDate"] == "2021-10-01T00:00:00.000"
