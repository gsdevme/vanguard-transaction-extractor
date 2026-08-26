"""Resolve secrets from 1Password via the `op` CLI.

Credentials are configured as 1Password **secret references** using the
`op://<vault>/<item>/<field>` notation (typically supplied through a `.env`
file), so the vault/item/field are fully configurable without code changes.

`op` prompts for authorization (e.g. Touch ID) on each invocation. Secrets are
only ever held in memory and are never logged or written to disk.
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from dataclasses import dataclass

Runner = Callable[[list[str]], str]
"""Runs a command and returns its stdout, raising on failure."""


class OpError(RuntimeError):
    """Raised when a secret cannot be resolved from 1Password."""


@dataclass(frozen=True, slots=True, repr=False)
class Credentials:
    username: str
    password: str

    def __repr__(self) -> str:
        # Never expose secret material via repr / logs / tracebacks.
        return "Credentials(username=<redacted>, password=<redacted>)"


def _default_runner(cmd: list[str]) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return result.stdout


def resolve_secret(reference: str, *, runner: Runner = _default_runner) -> str:
    """Resolve a single `op://vault/item/field` secret reference to its value."""
    if not reference.startswith("op://"):
        raise OpError(
            f"secret reference must use op:// notation, got: {reference!r}",
        )
    try:
        raw = runner(["op", "read", reference])
    except Exception as exc:  # normalise any runner failure into OpError
        raise OpError(f"failed to read secret {reference!r} from 1Password: {exc}") from exc

    value = raw.strip()
    if not value:
        raise OpError(f"secret {reference!r} resolved to an empty value")
    return value


def fetch_credentials(
    username_ref: str,
    password_ref: str,
    *,
    runner: Runner = _default_runner,
) -> Credentials:
    """Resolve username/password from two `op://` secret references."""
    return Credentials(
        username=resolve_secret(username_ref, runner=runner),
        password=resolve_secret(password_ref, runner=runner),
    )
