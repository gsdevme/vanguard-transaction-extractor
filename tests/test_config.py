"""Tests for run configuration loading from the environment."""

from __future__ import annotations

import pytest

from vanguard_extractor.config import (
    ENV_PASSWORD_REF,
    ENV_USERNAME_REF,
    ConfigError,
    RunConfig,
    load_run_config,
)


def test_load_run_config_reads_references_from_env() -> None:
    env = {
        ENV_USERNAME_REF: "op://Private/Vanguard/username",
        ENV_PASSWORD_REF: "op://Private/Vanguard/password",
    }

    config = load_run_config(env=env)

    assert config.op_username_ref == "op://Private/Vanguard/username"
    assert config.op_password_ref == "op://Private/Vanguard/password"
    assert config.headless is False


def test_load_run_config_missing_password_raises() -> None:
    env = {ENV_USERNAME_REF: "op://Private/Vanguard/username"}

    with pytest.raises(ConfigError, match=ENV_PASSWORD_REF):
        load_run_config(env=env)


def test_load_run_config_blank_value_is_missing() -> None:
    env = {ENV_USERNAME_REF: "   ", ENV_PASSWORD_REF: "op://Private/Vanguard/password"}

    with pytest.raises(ConfigError, match=ENV_USERNAME_REF):
        load_run_config(env=env)


def test_load_run_config_without_required_credentials() -> None:
    config = load_run_config(env={}, require_credentials=False)

    assert config.op_username_ref is None
    assert config.op_password_ref is None


def test_require_credentials_raises_when_unset() -> None:
    config = RunConfig()

    with pytest.raises(ConfigError, match="not configured"):
        config.require_credentials()


def test_require_credentials_returns_refs() -> None:
    config = RunConfig(op_username_ref="op://v/i/u", op_password_ref="op://v/i/p")

    assert config.require_credentials() == ("op://v/i/u", "op://v/i/p")
