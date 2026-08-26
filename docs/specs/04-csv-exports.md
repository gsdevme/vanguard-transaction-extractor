# CSV Exports

## Canonical raw CSV

The raw CSV uses this exact 23-column order from `raw_csv.COLUMNS`:

```text
kind, date, account, account_hierarchy_id, direction, is_switch, status, description, quantity,
unit_price, value, total, amount, balance, currency, isin, sedol, cusip, citi_code, ric,
product_code, date_created, order_id
```

`kind` distinguishes `order` from `cash`. Fields not applicable to that kind are blank. Cash
amounts remain signed, and account names are normalized from discovery when available. The schema
does not store `Instrument.Name` separately from `InvestmentName`: `description` stores
`InvestmentName`, and reconstruction uses it for both `OrderRecord.investment_name` and
`Security.name`.

`convert` reconstructs typed records from the canonical raw CSV, rebuilds the Wealthfolio exports
without browser access, and rejects unknown `kind` values.

## Wealthfolio CSV

The Wealthfolio CSV uses this exact 14-column order from `wealthfolio.COLUMNS`:

```text
date, symbol, instrumentType, quantity, activityType, unitPrice, currency, fee, amount, fxRate,
subtype, isin, account, comment
```

Only completed status `4` orders are emitted. `BuyOrSell` determines BUY or SELL, the total amount
remains emitted, a product-code mapping overrides `symbol` when present (otherwise the original
product code remains), and ISIN remains a separate field. Switches use the comment `switch`.

## Cash classification

| Narrative classification | Result |
| --- | --- |
| Bought or sold cash legs | Skip |
| `Account fee cleared` narrative (regardless of amount) | DEPOSIT |
| Selling investments for payment of a fee | Skip |
| Account fee charge | FEE |
| Interest | INTEREST |
| Pension or generic transfer in | TRANSFER_IN with subtype EXTERNAL |
| Dividend | DIVIDEND |
| Deposit, contribution, or tax relief | DEPOSIT |
| Unmatched narrative | Report and omit |

Cash rows use `$CASH-<currency>`, quantity and unit price `1`, the absolute amount, and the
original narrative as the comment. Rows are written per normalized account using safe slugs and are
sorted by date, then by cash-safe activity order: TRANSFER_IN, DEPOSIT, DIVIDEND, INTEREST, SELL,
FEE, BUY.

## Product-symbol mapping

A missing mapping file is an empty mapping. Its content must be a JSON object of non-empty string
pairs. Invalid content raises `ProductSymbolMapError`, which the CLI reports with exit code `2`.

## Evidence

- [Raw CSV exporter](../../src/vanguard_extractor/export/raw_csv.py)
- [Wealthfolio exporter](../../src/vanguard_extractor/export/wealthfolio.py)
- [Raw CSV reconstruction](../../src/vanguard_extractor/extract/from_raw.py)
- [Raw CSV tests](../../tests/test_raw_csv_export.py)
- [Wealthfolio tests](../../tests/test_wealthfolio_export.py)
- [Raw-conversion tests](../../tests/test_from_raw.py)
- [CLI tests](../../tests/test_cli.py)
