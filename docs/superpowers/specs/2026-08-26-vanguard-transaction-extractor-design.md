# Vanguard UK Transaction Extractor — Design Spec

Status: **draft** (data-model + mapping sections are firm; page-structure
sections are pinned during M1 reconnaissance).
Date: 2026-08-26.

## 1. Problem & goal

Vanguard UK (`vanguardinvestor.co.uk`) offers no transaction export. We want a
personal tool that logs into the user's own account with a real browser,
paginates through **all accounts** and their **full transaction history**, and
produces:

- `out/vanguard_transactions.csv` — lossless capture of every field we can read.
- `out/wealthfolio.csv` — a [Wealthfolio](https://wealthfolio.app) activity
  import, enriched with security identifiers (ISIN, SEDOL, ticker where
  available).

## 2. Constraints & decisions

- Python 3.13+, managed by **uv**; **ruff** (lint+format), **mypy** (strict),
  **pytest**. src layout.
- **Playwright + real Chromium**, run **headful**. On MFA the run **pauses** and
  waits for the user to complete the challenge, then resumes.
- Credentials from **1Password `op`** at runtime (prompts each run). Secrets
  live only in memory; never logged or written to disk. (`secrets_op.py`.)
- **Hybrid capture**: intercept and save both raw HTML documents and every
  XHR/JSON response. Parsers prefer JSON, fall back to DOM.
- **Redacted fixtures**: captures contain real PII; a deterministic redaction
  step produces committable fixtures for the test suite. A test asserts no
  known-PII markers survive.
- Personal use, own account only. Polite pacing; persistent browser profile to
  reduce MFA frequency.

## 3. Architecture

Core principle: **capture is decoupled from parsing.** The browser layer only
navigates and writes raw captures to disk; pure parsers read from disk. This
keeps parsers TDD-able without a browser, allows re-parsing without re-hitting
Vanguard, and confines the fragile browser code.

```
CLI ─► auth (op + Playwright, headful, MFA pause)
    ─► navigate + capture ─► captures/  (raw HTML + JSON per page + manifest)
    ─► redact             ─► fixtures/  (safe to commit)
    ─► parse (JSON-first, DOM fallback) ─► records
    ─► enrich identifiers (fund → ISIN/SEDOL/ticker, joined)
    ─► export ─► out/vanguard_transactions.csv  (lossless)
             └─► out/wealthfolio.csv             (mapped)
```

### Modules (`src/vanguard_extractor/`)
- `config.py` — URLs, run paths, `RunConfig`. *(done)*
- `secrets_op.py` — `op` wrapper → `Credentials`. *(done, tested)*
- `cli.py` — argparse + orchestration entry point. *(scaffold done)*
- `browser/session.py` — persistent Playwright context, headful launch, pacing.
- `browser/auth.py` — login; MFA detect → pause/resume; success detect.
- `browser/navigate.py` — enumerate accounts; open + paginate transactions;
  open holdings/product pages.
- `browser/capture.py` — response interception → `captures/<account>/…` + manifest.
- `redact.py` — deterministic PII scrub → `fixtures/`.
- `model.py` — `Account`, `Security`, `Transaction` dataclasses.
- `parse/{accounts,transactions,securities}.py` — pure parsers (JSON-first).
- `enrich.py` — build `fund → Security` map; join onto transactions.
- `export/{raw_csv,wealthfolio}.py` — the two writers.

## 4. Data model (`model.py`)

```python
@dataclass(frozen=True, slots=True)
class Security:
    name: str
    isin: str | None
    sedol: str | None
    ticker: str | None          # exchange ticker / Bloomberg where available

@dataclass(frozen=True, slots=True)
class Account:
    id: str                     # Vanguard internal account id
    name: str                   # e.g. "Stocks and Shares ISA"
    wrapper: str                # ISA | GIA | SIPP | JISA | ...

@dataclass(frozen=True, slots=True)
class Transaction:
    account: Account
    date: date                  # settlement/trade date (M1 confirms which)
    kind: str                   # raw Vanguard type string (verbatim)
    description: str
    security: Security | None   # None for pure-cash rows
    quantity: Decimal | None
    unit_price: Decimal | None  # normalised to GBP (see GBX note)
    amount: Decimal             # signed total cash impact
    fee: Decimal | None
    currency: str               # ISO 4217, usually GBP
```

Money is `Decimal` end-to-end (never float). Amount sign convention pinned in
M1; the Wealthfolio exporter re-derives sign from activityType regardless.

## 5. Wealthfolio export mapping (`export/wealthfolio.py`)

Target columns (confirmed from docs):
`date, symbol, instrumentType, quantity, activityType, unitPrice, currency,
fee, amount, fxRate, subtype` (+ optional `isin`, `account`, `comment`).

- **symbol / isin**: prefer `ticker` in `symbol`; when absent, leave `symbol`
  blank and put ISIN in the `isin` column (Wealthfolio accepts it as a ticker
  alternative). Pure-cash rows use `$CASH-GBP`.
- **instrumentType**: `EQUITY` for funds/ETFs (refined if Vanguard exposes
  asset class).
- **quantity**: always positive; sign implied by activityType.
- **unitPrice**: per-unit in `currency`; `1` for cash rows.
- **amount**: required for all cash rows (DEPOSIT/WITHDRAWAL/DIVIDEND/FEE/…);
  for BUY/SELL, Wealthfolio derives it, but we emit it for reconciliation.
- **currency**: usually `GBP`. **fxRate** only when currency ≠ base.

### Vanguard type → Wealthfolio activityType (initial; verbatim strings pinned in M1)
| Vanguard (observed) | activityType | subtype |
|---|---|---|
| Buy / Purchase | `BUY` | |
| Sell / Sale | `SELL` | |
| Dividend (paid) | `DIVIDEND` | |
| Dividend (reinvested) | `DIVIDEND` | `DRIP` |
| Cash in / Debit card / Bank transfer | `DEPOSIT` | |
| Withdrawal / Payment out | `WITHDRAWAL` | |
| ISA/pension transfer in | `TRANSFER_IN` | |
| Transfer out | `TRANSFER_OUT` | |
| Account fee / ongoing charge | `FEE` | |
| Cash interest | `INTEREST` | |
| Tax | `TAX` | |

Unknown/unmapped types are surfaced loudly (log + non-zero exit), never
silently dropped.

## 6. Testing strategy

- **Parsers**: table-driven tests against committed redacted fixtures (JSON and
  HTML variants), red→green per parser.
- **Redaction**: asserts synthetic values are deterministic and no known PII
  markers remain.
- **Enrichment**: coverage assertions on the fixture fund set.
- **Exporters**: golden-file tests covering each activityType/subtype, GBP and
  GBX (pence) handling, cash rows, and the ticker-vs-ISIN symbol rule.
- **Browser/auth/navigate**: kept thin; validated by a manual integration run
  (they mostly move bytes to disk, so little needs mocking).

## 7. Open items — pinned during M1 reconnaissance

1. Exact login flow + selectors; MFA challenge markers (for pause/resume).
2. Whether an internal JSON API backs accounts/transactions/holdings, and its
   shapes; else DOM selectors.
3. Verbatim Vanguard transaction-type strings (to finalise §5 table).
4. Pagination mechanism (page params, infinite scroll, "load more").
5. Which date is exposed (trade vs settlement) and amount sign convention.
6. GBP vs GBX (pence) price quoting per fund; normalise to GBP in `model`.
7. Where identifiers live (transaction rows vs product/holdings pages).

## 8. Milestones

M0 scaffolding *(done)* → M1 recon & fixtures → M2 parsers → M3 enrichment →
M4 exporters → M5 orchestration. Each post-M1 milestone is implemented under
TDD against committed fixtures.
