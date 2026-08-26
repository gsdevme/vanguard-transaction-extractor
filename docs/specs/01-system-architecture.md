# System Architecture

## Purpose and scope

Vanguard Transaction Extractor is a personal Vanguard UK extractor. It emits a canonical raw CSV
containing the fields represented by its schema and per-account Wealthfolio imports from the
transaction history of the user's own account.

## Runtime flows

The `run` flow is:

```text
run -> persistent browser -> authenticate -> account HTML -> authenticated API pagination
    -> parse -> raw CSV -> Wealthfolio CSVs
```

The browser-free conversion flow is:

```text
convert -> raw CSV -> Wealthfolio CSVs
```

Reconnaissance is a separate, human-driven flow:

```text
recon -> first-party response/DOM capture + manifest
```

## Package boundaries and dependencies

- `browser/` owns browser sessions, authentication, authenticated API access, and capture.
- `extract/` owns request construction, pagination, reconstruction from raw CSV, and orchestration.
- `parse/` owns pure conversion of account HTML and API payloads into domain records.
- `export/` owns the raw and Wealthfolio output contracts.
- [`model.py`](../../src/vanguard_extractor/model.py) owns immutable records.
- [`config.py`](../../src/vanguard_extractor/config.py) owns runtime paths and options.
- [`cli.py`](../../src/vanguard_extractor/cli.py) wires the layers together.

The CLI composes lower layers. Exporters and parsers depend on the domain models. Pure parsing and
export code does not depend on Playwright.

## Current limitations

- GBP is the only recognized currency enum.
- The tool relies on captured Vanguard endpoints and schemas, which can change.
- There is no automatic redaction pipeline.

## Evidence

- [CLI](../../src/vanguard_extractor/cli.py)
- [Browser package](../../src/vanguard_extractor/browser/)
- [Extraction package](../../src/vanguard_extractor/extract/)
- [Parsing package](../../src/vanguard_extractor/parse/)
- [Export package](../../src/vanguard_extractor/export/)
- [Domain models](../../src/vanguard_extractor/model.py)
- [Pipeline tests](../../tests/test_pipeline.py)
- [Raw-conversion tests](../../tests/test_from_raw.py)
