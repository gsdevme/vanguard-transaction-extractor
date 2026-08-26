"""Build the POST request bodies for the Orders and Cash endpoints.

Templates reproduce exactly what the SPA sends (captured during recon); only
the page, date range and account id vary.
"""

from __future__ import annotations

from datetime import date
from typing import Any

ORDERS_PATH = "/en-GB/Api/Transactions/Orders/Post"
CASH_PATH = "/en-GB/Api/Transactions/CashTransactions/Post"

# All order statuses (pending..completed) so nothing is filtered server-side.
_ALL_STATUSES = list(range(1, 14))


def _iso_z(day: date) -> str:
    return f"{day.isoformat()}T00:00:00.000Z"


def _iso_naive(day: date) -> str:
    return f"{day.isoformat()}T00:00:00.000"


def orders_request(
    hierarchy_id: str, from_date: date, to_date: date, *, page: int, per_page: int
) -> dict[str, Any]:
    """Build the Orders/Post request body."""
    return {
        "query": {
            "CurrentPage": page,
            "ResultsPerPage": per_page,
            "DateCreatedFrom": _iso_z(from_date),
            "DateCreatedTo": _iso_z(to_date),
            "ExecutionTypes": [0],
            "Statuses": _ALL_STATUSES,
            "IsHideZeroAmount": True,
            "MoveRegularBuyDateAfterClearingPeriod": True,
        },
        "hierarchyId": hierarchy_id,
    }


def cash_request(
    hierarchy_id: str, from_date: date, to_date: date, *, page: int, per_page: int
) -> dict[str, Any]:
    """Build the CashTransactions/Post request body."""
    return {
        "query": {
            "FromDate": _iso_naive(from_date),
            "ToDate": _iso_naive(to_date),
            "ResultsPerPage": per_page,
            "CurrentPage": page,
            "Sorting": [{"Direction": 1, "Field": 2}],
            "IsHideZeroAmount": True,
            "IsHideUnclearedDirectDebits": True,
        },
        "hierarchyId": hierarchy_id,
    }
