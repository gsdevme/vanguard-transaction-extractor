# vanguard-transaction-extractor

Extract full transaction history from a **Vanguard UK** investor account
(`vanguardinvestor.co.uk`), which provides no built-in export.

It drives a real browser (Playwright + Chromium), logs in using credentials
from **1Password (`op`)**, pauses for you to complete MFA when prompted, then
paginates through **all accounts** and their **full history**, capturing pages
as it goes. Captured pages are parsed into transactions — enriched with
security identifiers (ISIN, SEDOL, ticker) — and written to:

- `out/vanguard_transactions.csv` — lossless, everything we captured
- `out/wealthfolio.csv` — [Wealthfolio](https://wealthfolio.app) activity import

> Personal use only, against your own account.

## Development

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                      # create env + install deps
uv run playwright install chromium
uv run pytest                # tests (run against redacted fixtures, no browser)
uv run ruff check            # lint
uv run ruff format --check   # format check
uv run mypy src              # types
```

## Design

See the approved plan and the design spec under `docs/`. Core principle:
**capture is decoupled from parsing** — the browser only writes raw captures to
disk; pure, tested parsers read from disk.
