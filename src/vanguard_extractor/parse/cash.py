"""Parse the CashTransactions (cash statement) endpoint into CashRecords.

Cash rows carry no account id (it is supplied in the request body), so the
caller passes the ``account_hierarchy_id`` it queried.
"""

from __future__ import annotations

from typing import Any

from vanguard_extractor.model import CashRecord, ParseError
from vanguard_extractor.parse.common import money_from, parse_iso_date


def parse_cash(payload: dict[str, Any], *, account_hierarchy_id: str) -> list[CashRecord]:
    """Parse a CashTransactions/Post payload into a list of CashRecords."""
    try:
        results = payload["Result"]["Results"]
    except (KeyError, TypeError) as exc:
        raise ParseError(f"missing Result.Results: {exc}") from exc

    try:
        return [_parse_row(row, account_hierarchy_id) for row in results]
    except (KeyError, TypeError) as exc:
        raise ParseError(f"malformed cash row: {exc}") from exc


def _parse_row(row: dict[str, Any], account_hierarchy_id: str) -> CashRecord:
    txn_date = parse_iso_date(row["TransactionDate"])
    if txn_date is None:
        raise ParseError("cash row missing TransactionDate")
    return CashRecord(
        account_hierarchy_id=account_hierarchy_id,
        date=txn_date,
        narrative=row["Narrative"],
        amount=money_from(row["Amount"]),
        balance=money_from(row["Balance"]),
        sub_account_name=_sub_account_name(row.get("SubAccountName")),
    )


def _sub_account_name(node: Any) -> str:
    """SubAccountName is a {Preferred, Short} object on the cash endpoint."""
    if isinstance(node, dict):
        return node.get("Preferred") or node.get("Short") or ""
    return str(node) if node else ""
