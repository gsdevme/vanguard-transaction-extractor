"""Static configuration and runtime paths.

Credentials are configured via environment variables (typically loaded from a
`.env` file) holding 1Password `op://vault/item/field` secret references. Real
DOM selectors / JSON endpoints are pinned during reconnaissance (milestone M1)
and live alongside the parsers, not here.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

BASE_URL = "https://www.vanguardinvestor.co.uk"
HOME_URL = f"{BASE_URL}/"
# The login page is an Auth0 OAuth flow reached by clicking "Log in" on the
# homepage; navigating to a bare /login corrupts the client/state parameters.

# Environment variables holding 1Password secret references (op:// notation).
ENV_USERNAME_REF = "VANGUARD_OP_USERNAME"
ENV_PASSWORD_REF = "VANGUARD_OP_PASSWORD"

# Repo-root-relative working directories. All are gitignored: they hold real
# account data (captures/out) or a browser profile with a live session.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CAPTURES_DIR = PROJECT_ROOT / "captures"
OUTPUT_DIR = PROJECT_ROOT / "out"
BROWSER_PROFILE_DIR = PROJECT_ROOT / "browser-profile"
PRODUCT_SYMBOL_MAP_PATH = Path("product-symbol-map.json")


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


@dataclass(frozen=True, slots=True)
class RunConfig:
    """Options for a single extraction run.

    Credential references may be ``None`` for flows that do not log in (e.g.
    reconnaissance capture). The login pipeline requires them via
    :meth:`require_credentials`.
    """

    op_username_ref: str | None = None
    """1Password secret reference for the Vanguard username (op://…)."""

    op_password_ref: str | None = None
    """1Password secret reference for the Vanguard password (op://…)."""

    headless: bool = False
    """Headful by default so you can complete MFA when prompted."""

    browser_channel: str | None = "chrome"
    """Playwright browser channel. Real Chrome avoids most bot detection; set
    to None to use Playwright's bundled Chromium."""

    captures_dir: Path = field(default=CAPTURES_DIR)
    output_dir: Path = field(default=OUTPUT_DIR)
    browser_profile_dir: Path = field(default=BROWSER_PROFILE_DIR)
    product_symbol_map_path: Path = field(default=PRODUCT_SYMBOL_MAP_PATH)

    def require_credentials(self) -> tuple[str, str]:
        """Return (username_ref, password_ref), raising if either is unset."""
        if not self.op_username_ref or not self.op_password_ref:
            raise ConfigError(
                "credential references are not configured; set "
                f"{ENV_USERNAME_REF} and {ENV_PASSWORD_REF} in .env (see .env.example)"
            )
        return self.op_username_ref, self.op_password_ref


def load_run_config(
    *,
    headless: bool = False,
    env: Mapping[str, str] | None = None,
    require_credentials: bool = True,
) -> RunConfig:
    """Build a `RunConfig`, reading credential references from the environment.

    Args:
        require_credentials: when True, raise if either reference is missing.
            Set False for flows that do not log in (e.g. reconnaissance).

    Raises:
        ConfigError: if ``require_credentials`` and a reference is missing.
    """
    source: Mapping[str, str] = os.environ if env is None else env
    username_ref = source.get(ENV_USERNAME_REF, "").strip() or None
    password_ref = source.get(ENV_PASSWORD_REF, "").strip() or None

    if require_credentials:
        missing = [
            name
            for name, value in ((ENV_USERNAME_REF, username_ref), (ENV_PASSWORD_REF, password_ref))
            if not value
        ]
        if missing:
            raise ConfigError(
                "missing required environment variable(s): "
                + ", ".join(missing)
                + " (set them in .env as op:// secret references; see .env.example)"
            )

    return RunConfig(
        op_username_ref=username_ref,
        op_password_ref=password_ref,
        headless=headless,
    )
