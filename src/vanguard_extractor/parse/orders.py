"""Parse the Orders (trades) endpoint response into OrderRecords."""

from __future__ import annotations

from typing import Any

from vanguard_extractor.model import OrderRecord, ParseError, Security
from vanguard_extractor.parse.common import money_from, money_or_none, parse_iso_date, to_decimal


def parse_orders(payload: dict[str, Any]) -> list[OrderRecord]:
    """Parse an Orders/Post JSON payload into a list of OrderRecords."""
    try:
        results = payload["Result"]["Results"]
    except (KeyError, TypeError) as exc:
        raise ParseError(f"missing Result.Results: {exc}") from exc

    try:
        return [_parse_order(row) for row in results]
    except (KeyError, TypeError) as exc:
        raise ParseError(f"malformed order row: {exc}") from exc


def _parse_order(row: dict[str, Any]) -> OrderRecord:
    amounts = row["Amounts"]
    return OrderRecord(
        id=row["Id"],
        investment_name=row["InvestmentName"],
        sub_account_name=row["SubAccountName"],
        sub_account_hierarchy_id=row["SubAccountHierarchyId"],
        buy_or_sell=row["BuyOrSell"],
        is_switch=row["IsSwitch"],
        status=row["Status"],
        quantity=to_decimal(amounts["Quantity"]),
        unit_price=money_or_none(amounts.get("UnitPrice")),
        value=money_from(amounts["Value"]),
        total=money_from(amounts["TotalAmount"]),
        date_created=parse_iso_date(row.get("DateCreated")),
        date_completed=parse_iso_date(row.get("DateCompleted")),
        security=_parse_security(row["Instrument"]),
    )


def _parse_security(instrument: dict[str, Any]) -> Security:
    return Security(
        name=instrument["Name"],
        isin=instrument.get("Isin") or None,
        sedol=instrument.get("Sedol") or None,
        cusip=instrument.get("Cusip") or None,
        citi_code=instrument.get("CitiCode") or None,
        ric=instrument.get("Ric") or None,
        product_code=instrument.get("ProductCode") or None,
    )
