# Extraction and Domain Model

## Account discovery and history range

`StaticTransactions` HTML is the account-enumeration source. The parser HTML-unescapes the page,
extracts the balanced `Accounts` JSON array, and preserves account and sub-account hierarchy
identifiers.

Each sub-account is queried from the first day of its inception month through the supplied date or
the current date. A sub-account with no inception date starts at `2000-01-01`.

## Requests and pagination

Orders are requested from `/en-GB/Api/Transactions/Orders/Post`; their date fields use
`YYYY-MM-DDT00:00:00.000Z`. Cash is requested from
`/en-GB/Api/Transactions/CashTransactions/Post`; its date fields use
`YYYY-MM-DDT00:00:00.000`. Orders request all statuses `1` through `13`. Both endpoints default to
100 results per page.

Pagination stops when `Pager.TotalRecords` is zero or the locally requested page number reaches or
exceeds `Pager.TotalPages`. The safety limit is 10,000 pages.

`ParseError` normalizes missing response envelopes, results, or pager structure. It also normalizes
malformed order or cash row access caught by the parser wrappers; invalid decimals, dates, or
currencies; and pagination safety guard failures. Malformed required account fields and invalid
pager value types are not uniformly normalized and may instead raise native `KeyError` or
`TypeError`.

## Identity and deduplication

Orders deduplicate globally by numeric order ID. Cash deduplicates by hierarchy ID, date, narrative,
amount, and balance. Canonical account names are taken from account discovery.

## Domain records

The frozen, slotted records are `Money`, `Security`, `Pager`, `OrderRecord`, `SubAccount`,
`AccountInfo`, and `CashRecord`. Amounts and quantities use `Decimal`; only currency enum `40`
maps to GBP.

Orders retain created and completed dates, identifiers, status, switch flag, value, total, quantity,
and optional unit price. Cash retains its transaction date, narrative, signed amount, balance, and
sub-account.

## Evidence

- [Domain models](../../src/vanguard_extractor/model.py)
- [Request builders](../../src/vanguard_extractor/extract/requests.py)
- [Paginator](../../src/vanguard_extractor/extract/paginate.py)
- [Extraction pipeline](../../src/vanguard_extractor/extract/pipeline.py)
- [Parsers](../../src/vanguard_extractor/parse/)
- [Account-parser tests](../../tests/test_accounts_parser.py)
- [Extraction-core tests](../../tests/test_extract_core.py)
- [Orders-parser tests](../../tests/test_orders_parser.py)
- [Cash-parser tests](../../tests/test_cash_parser.py)
- [Pipeline tests](../../tests/test_pipeline.py)
