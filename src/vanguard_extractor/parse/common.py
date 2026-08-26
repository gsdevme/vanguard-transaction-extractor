"""Shared helpers for turning captured JSON values into domain types."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from vanguard_extractor.model import Money, Pager, ParseError, currency_code


def to_decimal(value: Any) -> Decimal:
    """Parse a JSON number into Decimal via str (avoids binary-float noise)."""
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError) as exc:
        raise ParseError(f"not a number: {value!r}") from exc


def money_from(node: dict[str, Any]) -> Money:
    """Build Money from a ``{"Amount": .., "Currency": <int>}`` node."""
    return Money(amount=to_decimal(node["Amount"]), currency=currency_code(node["Currency"]))


def money_or_none(node: dict[str, Any] | None) -> Money | None:
    """Like ``money_from`` but returns None for a null node (e.g. pending price)."""
    return money_from(node) if node else None


def parse_iso_date(value: Any) -> date | None:
    """Parse the date portion of an ISO timestamp; blank/None -> None."""
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError as exc:
        raise ParseError(f"not an ISO date: {value!r}") from exc


def parse_pager(payload: dict[str, Any]) -> Pager:
    """Read the pagination block shared by the Orders/Cash endpoints."""
    try:
        p = payload["Result"]["Pager"]
        return Pager(
            current_page=p["CurrentPage"],
            total_pages=p["TotalPages"],
            total_records=p["TotalRecords"],
            results_per_page=p["ResultsPerPage"],
        )
    except (KeyError, TypeError) as exc:
        raise ParseError(f"missing pager: {exc}") from exc
