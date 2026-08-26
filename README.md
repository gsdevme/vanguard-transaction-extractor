# vanguard-transaction-extractor

Extract full transaction history from a **Vanguard UK** investor account
(`vanguardinvestor.co.uk`), which provides no built-in export.

`run` drives a real browser (Playwright + Chromium), logs in using credentials
from **1Password (`op`)**, pauses for you to complete MFA when prompted, then
paginates the authenticated Vanguard APIs for **all accounts** and their **full history**. It parses
those in-memory responses into transactions with security identifiers (ISIN, SEDOL, ticker) and
writes:

- `out/vanguard_transactions.csv` — canonical raw export of the fields represented by its schema
- `out/wealthfolio_<account>.csv` — per-account [Wealthfolio](https://wealthfolio.app) imports

The separate `recon` command persists first-party HTML and JSON captures for debugging; `run` does
not.

> Personal use only, against your own account.

## Usage

```bash
uv sync
uv run playwright install chromium   # first time only

# Configure 1Password secret references (op:// notation):
cp .env.example .env                  # then edit VANGUARD_OP_* refs

# Extract the full supported history:
uv run vanguard-extract run

# Rebuild the Wealthfolio CSVs from an existing raw export (no browser):
uv run vanguard-extract convert
```

`run` opens Chrome (reusing a persistent profile so you rarely re-login), and
when a login is needed it auto-fills your credentials from 1Password and waits
for you to complete MFA in the window. It then paginates all accounts' full
history and writes the canonical `out/vanguard_transactions.csv` raw export plus one
`out/wealthfolio_<account>.csv` per account.

`convert` reads an existing `out/vanguard_transactions.csv` (or `--input PATH`)
and re-emits the per-account Wealthfolio CSVs — handy for tweaking the mapping
without re-fetching from Vanguard.

Wealthfolio symbols can be corrected in the root-level
`product-symbol-map.json`, which maps Vanguard product codes to Yahoo Finance
symbols:

```json
{
  "VUAG.XLON.GB": "VUAA.L",
  "NGLY.GB": "0P00018XAR.L"
}
```

Both `run` and `convert` apply this mapping. Product codes without an entry are
exported unchanged, and the canonical raw CSV always retains Vanguard's original
product code.

`uv run vanguard-extract recon` records a human-driven session to `captures/`
for debugging or rediscovering page structure.

> `captures/`, `out/`, `browser-profile/` and `.env` are gitignored — they hold
> real account data, a live session, and secret references.

## Development

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                      # create env + install deps
uv run playwright install chromium
uv run pytest                # tests (run against redacted fixtures, no browser)
uv run ruff check            # lint
uv run ruff format --check   # format check
uv run mypy src tests        # types
```

## Design

The current project specifications live in [`docs/specs/`](docs/specs/README.md). They describe
the supported architecture and behavior and are reconciled against source and tests as the project
changes. Earlier design notes under `docs/superpowers/` are retained as historical context.
