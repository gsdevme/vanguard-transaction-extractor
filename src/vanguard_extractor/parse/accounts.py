"""Parse the account list embedded in the StaticTransactions page.

The page contains an HTML-escaped JSON ``Accounts`` array describing every
account and sub-account (with hierarchy ids and inception dates). This is the
enumeration source that drives full-history pagination in the pipeline.
"""

from __future__ import annotations

import html
import json
from typing import Any

from vanguard_extractor.model import AccountInfo, ParseError, SubAccount
from vanguard_extractor.parse.common import parse_iso_date


def parse_accounts(page_html: str) -> list[AccountInfo]:
    """Extract the accounts config from the StaticTransactions HTML."""
    decoded = html.unescape(page_html)
    marker = decoded.find('"Accounts"')
    if marker == -1:
        raise ParseError("no Accounts config found in StaticTransactions page")
    open_bracket = decoded.find("[", marker)
    if open_bracket == -1:
        raise ParseError("malformed Accounts config (no array)")

    array_text = _extract_array(decoded, open_bracket)
    try:
        raw_accounts = json.loads(array_text)
    except json.JSONDecodeError as exc:
        raise ParseError(f"could not decode Accounts JSON: {exc}") from exc

    return [_parse_account(a) for a in raw_accounts]


def _extract_array(text: str, start: int) -> str:
    """Return the balanced ``[...]`` slice starting at ``start`` (string-aware)."""
    depth = 0
    in_string = False
    escaped = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    raise ParseError("unterminated Accounts array")


def _parse_account(node: dict[str, Any]) -> AccountInfo:
    return AccountInfo(
        account_id=node["AccountId"],
        hierarchy_id=node["HierarchyId"],
        role_type=node.get("CustomerRoleType", 0),
        sub_accounts=[_parse_sub(s) for s in node.get("SubAccounts", [])],
    )


def _parse_sub(node: dict[str, Any]) -> SubAccount:
    return SubAccount(
        hierarchy_id=node["HierarchyId"],
        sub_account_id=node.get("SubAccountId", ""),
        type=str(node.get("Type", "")),
        preferred_name=node.get("PreferredName") or "",
        inception_date=parse_iso_date(node.get("InceptionDate")),
        homepage_url=node.get("HomepageUrl", ""),
    )
