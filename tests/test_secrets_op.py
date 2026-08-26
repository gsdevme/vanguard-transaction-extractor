"""Tests for the 1Password (`op`) secret-reference resolver.

These never invoke the real `op` binary: a fake runner returns canned output.
"""

from __future__ import annotations

import pytest

from vanguard_extractor.secrets_op import (
    Credentials,
    OpError,
    fetch_credentials,
    resolve_secret,
)


def test_resolve_secret_calls_op_read_and_strips() -> None:
    seen: list[list[str]] = []

    def runner(cmd: list[str]) -> str:
        seen.append(cmd)
        return "s3cret\n"

    value = resolve_secret("op://Private/Vanguard/password", runner=runner)

    assert value == "s3cret"
    assert seen == [["op", "read", "op://Private/Vanguard/password"]]


def test_resolve_secret_rejects_non_op_reference() -> None:
    with pytest.raises(OpError, match="op:// notation"):
        resolve_secret("Private/Vanguard/password", runner=lambda cmd: "x")


def test_resolve_secret_rejects_empty_value() -> None:
    with pytest.raises(OpError, match="empty value"):
        resolve_secret("op://Private/Vanguard/password", runner=lambda cmd: "  \n")


def test_resolve_secret_wraps_runner_failure() -> None:
    def runner(cmd: list[str]) -> str:
        raise RuntimeError("op not signed in")

    with pytest.raises(OpError, match="op not signed in"):
        resolve_secret("op://Private/Vanguard/password", runner=runner)


def test_fetch_credentials_resolves_both_references() -> None:
    values = {
        "op://Private/Vanguard/username": "alice@example.com",
        "op://Private/Vanguard/password": "s3cret",
    }

    def runner(cmd: list[str]) -> str:
        return values[cmd[2]]

    creds = fetch_credentials(
        "op://Private/Vanguard/username",
        "op://Private/Vanguard/password",
        runner=runner,
    )

    assert creds == Credentials(username="alice@example.com", password="s3cret")


def test_repr_does_not_leak_secrets() -> None:
    creds = Credentials(username="alice@example.com", password="s3cret")

    text = repr(creds)

    assert "s3cret" not in text
    assert "alice@example.com" not in text
