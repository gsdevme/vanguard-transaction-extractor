# CLI and Configuration

## Global options

The CLI provides `--version`, `--env-file` (default `.env`), and `--headless`. Headless mode
requests a headless browser; the default is headful so the user can complete MFA.

## Commands and exit status

- `recon` needs no credentials, performs human-driven capture, and returns `0` when complete.
- `run` loads credentials lazily only if login is required, then authenticates, extracts, writes the
  raw export, and writes per-account Wealthfolio exports. `AuthError` returns `3`; mapping errors
  return `2`.
- `convert` defaults to `out/vanguard_transactions.csv`, accepts `--input`, and needs neither a
  browser nor credentials. A missing input or mapping error returns `2`; success returns `0`.

## Runtime configuration

Default `captures/`, `out/`, and `browser-profile/` paths are rooted at the repository. The
`product-symbol-map.json` path is relative to the working directory. `VANGUARD_OP_USERNAME` and
`VANGUARD_OP_PASSWORD` each contain an `op://` reference.

Logging uses INFO level. It reports output paths and unmapped cash narratives without exposing
credentials.

## Evidence

- [CLI](../../src/vanguard_extractor/cli.py)
- [Configuration](../../src/vanguard_extractor/config.py)
- [Environment template](../../.env.example)
- [CLI tests](../../tests/test_cli.py)
- [Configuration tests](../../tests/test_config.py)
