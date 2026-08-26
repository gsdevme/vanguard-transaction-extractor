"""Tests for run configuration loading from the environment."""

from __future__ import annotations

import pytest

from vanguard_extractor.config import (
    ENV_PASSWORD_REF,
    ENV_USERNAME_REF,
    ConfigError,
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
