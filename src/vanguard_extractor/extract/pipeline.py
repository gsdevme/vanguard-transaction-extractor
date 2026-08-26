"""Orchestrate extraction: enumerate accounts, paginate Orders + Cash, dedupe.

The pipeline talks to a small ``TransactionsApi`` protocol, so it can be unit
tested with a fake and driven by the real browser-backed API at runtime.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Any, Protocol

from vanguard_extractor.extract.paginate import paginate
from vanguard_extractor.extract.requests import CASH_PATH, ORDERS_PATH, cash_request, orders_request
from vanguard_extractor.model import CashRecord, OrderRecord
from vanguard_extractor.parse.accounts import parse_accounts
from vanguard_extractor.parse.cash import parse_cash
from vanguard_extractor.parse.orders import parse_orders

logger = logging.getLogger("vanguard_extractor.pipeline")

_EARLIEST = date(2000, 1, 1)


class TransactionsApi(Protocol):
    def load_static_transactions(self) -> str: ...
    def post_json(self, path: str, body: dict[str, Any]) -> dict[str, Any]: ...


def extract_all(
    api: TransactionsApi,
    *,
    to_date: date | None = None,
    per_page: int = 100,
) -> tuple[list[OrderRecord], list[CashRecord], dict[str, str]]:
    """Return all orders, cash records, and a hierarchy-id -> account-name map.

    The name map (canonical sub-account names) lets exporters label orders and
    cash consistently, so each account appears once rather than under the
    differing names the two endpoints use.
    """
    to = to_date or date.today()
    accounts = parse_accounts(api.load_static_transactions())

    orders_by_id: dict[int, OrderRecord] = {}
    cash: list[CashRecord] = []
    seen_cash: set[tuple[Any, ...]] = set()
    account_names: dict[str, str] = {}

    for account in accounts:
        for sub in account.sub_accounts:
            hierarchy_id = sub.hierarchy_id
            inception_date = sub.inception_date or _EARLIEST
            from_date = date(inception_date.year, inception_date.month, 1)
            account_names[hierarchy_id] = sub.preferred_name.strip()
            logger.info("extracting %s (%s) from %s", sub.preferred_name, hierarchy_id, from_date)

            for payload in _collect(api, ORDERS_PATH, hierarchy_id, from_date, to, per_page):
                for order in parse_orders(payload):
                    orders_by_id[order.id] = order

            for payload in _collect(api, CASH_PATH, hierarchy_id, from_date, to, per_page):
                for record in parse_cash(payload, account_hierarchy_id=hierarchy_id):
                    key = (
                        hierarchy_id,
                        record.date,
                        record.narrative,
                        str(record.amount.amount),
                        str(record.balance.amount),
                    )
                    if key not in seen_cash:
                        seen_cash.add(key)
                        cash.append(record)

    logger.info("extracted %d orders, %d cash records", len(orders_by_id), len(cash))
    return list(orders_by_id.values()), cash, account_names


def _collect(
    api: TransactionsApi,
    path: str,
    hierarchy_id: str,
    from_date: date,
    to_date: date,
    per_page: int,
) -> list[dict[str, Any]]:
    """Paginate one endpoint for one account, returning every payload."""
    build = orders_request if path == ORDERS_PATH else cash_request

    def fetch(page: int) -> dict[str, Any]:
        body = build(hierarchy_id, from_date, to_date, page=page, per_page=per_page)
        return api.post_json(path, body)

    return paginate(fetch)
