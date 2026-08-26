# Spec-Driven Project Documentation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a numbered, normative description of the project as currently implemented and a
repository-local skill that keeps specs, tests, and implementation reconciled.

**Architecture:** `docs/specs/` becomes the normative behavioral and architectural reference, with
an unnumbered index and six ordered specifications. A repository-local
`maintaining-project-specs` skill governs pre-change specification review and read-only drift
reporting; `AGENTS.md` makes that workflow and transparent AI commit attribution repository policy.

**Tech Stack:** Markdown, Agent Skills (`SKILL.md`), Git trailers, Python 3.13 project evidence,
pytest, Ruff, and mypy.

**Spec:** `docs/superpowers/specs/2026-08-26-spec-driven-project-documentation-design.md`

## Global Constraints

- Describe only verified current behavior; aspirations from the original design are non-normative.
- Use `docs/specs/README.md` as the unnumbered index and prefix normative specs `01` through `06`.
- Treat `docs/specs/`, tests, and source as complementary evidence; none silently overrides another.
- Reconciliation reports drift and resolution options but does not mutate artifacts without
  separate approval.
- Treat an approved behavior change as incomplete until relevant specs, tests, and source agree.
- Preserve existing user changes. `AGENTS.md` is an in-scope untracked file; the `CLAUDE.md`
  symlink remains untouched unless the user separately requests it.
- Never include `.env`, `captures/`, `out/`, or `browser-profile/` in documentation evidence or
  commits.
- Add `Co-authored-by: OpenAI Codex <noreply@openai.com>` to commits materially authored by Codex.
- Use Conventional Commit subjects and stage exact paths rather than broad directory globs.

---

## File Structure

### Create

- `docs/specs/README.md` — normative authority model, ordered navigation, and maintenance rules.
- `docs/specs/01-system-architecture.md` — scope, package boundaries, dependencies, and data flows.
- `docs/specs/02-authentication-and-capture.md` — browser session, login/MFA, 1Password, and recon.
- `docs/specs/03-extraction-and-domain-model.md` — account discovery, API requests, pagination,
  parsing, deduplication, and immutable records.
- `docs/specs/04-csv-exports.md` — raw and Wealthfolio CSV contracts and mapping rules.
- `docs/specs/05-cli-and-configuration.md` — CLI interfaces, configuration, paths, logging, exits.
- `docs/specs/06-quality-and-security.md` — test/static checks, fixtures, privacy, repository rules.
- `.agents/skills/maintaining-project-specs/SKILL.md` — spec-first and reconciliation workflow.

### Modify

- `README.md` — point the Design section to the normative spec index and label old notes historical.
- `docs/superpowers/specs/2026-08-26-vanguard-transaction-extractor-design.md` — add a short
  non-normative historical banner without rewriting its original content.
- `AGENTS.md` — require the repository skill and transparent AI co-author trailers.

### Do not modify

- `CLAUDE.md` — existing user-owned symlink to `AGENTS.md`.
- Application source, tests, fixtures, mappings, runtime captures, exports, or configuration.

---

### Task 1: Create the Normative Specification Set

**Files:**

- Create: `docs/specs/README.md`
- Create: `docs/specs/01-system-architecture.md`
- Create: `docs/specs/02-authentication-and-capture.md`
- Create: `docs/specs/03-extraction-and-domain-model.md`
- Create: `docs/specs/04-csv-exports.md`
- Create: `docs/specs/05-cli-and-configuration.md`
- Create: `docs/specs/06-quality-and-security.md`
- Modify: `README.md`
- Modify: `docs/superpowers/specs/2026-08-26-vanguard-transaction-extractor-design.md`

**Interfaces:**

- Consumes: current behavior from `src/vanguard_extractor/`, evidence from `tests/`, repository
  constraints from `AGENTS.md`, and intent/history from `docs/superpowers/specs/`.
- Produces: stable, linked normative claims consumed by the reconciliation skill and future work.

- [ ] **Step 1: Run the documentation contract before creating files**

```bash
test -f docs/specs/README.md \
  -a -f docs/specs/01-system-architecture.md \
  -a -f docs/specs/02-authentication-and-capture.md \
  -a -f docs/specs/03-extraction-and-domain-model.md \
  -a -f docs/specs/04-csv-exports.md \
  -a -f docs/specs/05-cli-and-configuration.md \
  -a -f docs/specs/06-quality-and-security.md
```

Expected: exit 1 because the normative spec set does not exist.

- [ ] **Step 2: Write the index and authority model**

Create `docs/specs/README.md` with these sections and exact decisions:

```markdown
# Project Specifications

## Authority

These documents specify the Vanguard Transaction Extractor as it is currently supported.
Specifications, tests, and source code are complementary evidence. A conflict is drift that must
be reported and explicitly resolved; no artifact silently overrides another.

## Specifications

1. [System architecture](01-system-architecture.md)
2. [Authentication and capture](02-authentication-and-capture.md)
3. [Extraction and domain model](03-extraction-and-domain-model.md)
4. [CSV exports](04-csv-exports.md)
5. [CLI and configuration](05-cli-and-configuration.md)
6. [Quality and security](06-quality-and-security.md)

## Maintenance

Read the relevant specs before changing behavior. Propose and obtain approval for contract changes
before implementation. After implementation, reconcile the relevant specs, tests, and source.
Historical material under `docs/superpowers/` is context, not a current specification.
```

Add an `Evidence convention` section stating that each spec names relevant source and tests, while
avoiding private runtime data and line-by-line implementation duplication.

- [ ] **Step 3: Write the system architecture spec**

Create `docs/specs/01-system-architecture.md` with:

- Purpose and scope: a personal Vanguard UK extractor that emits a lossless raw CSV and
  per-account Wealthfolio imports.
- Runtime flows:
  `run -> persistent browser -> authenticate -> account HTML -> authenticated API pagination ->`
  `parse -> raw CSV -> Wealthfolio CSVs`; `convert -> raw CSV -> Wealthfolio CSVs`; and
  `recon -> first-party response/DOM capture + manifest`.
- Package boundaries: `browser/` owns sessions/auth/API/capture, `extract/` owns requests and
  orchestration, `parse/` owns pure payload conversion, `export/` owns output contracts,
  `model.py` owns immutable records, `config.py` owns runtime paths/options, and `cli.py` wires them.
- Dependency direction: CLI composes lower layers; exporters and parsers depend on models; pure
  parsing/export code does not depend on Playwright.
- Explicit current limitations: GBP is the only recognized currency enum; the tool uses captured
  Vanguard endpoints and schemas that can change; no automatic redaction pipeline exists.
- Evidence links to `../../src/vanguard_extractor/cli.py`, `browser/`, `extract/`, `parse/`,
  `export/`, `model.py`, `../../tests/test_pipeline.py`, and `../../tests/test_from_raw.py`.

- [ ] **Step 4: Write the authentication and capture spec**

Create `docs/specs/02-authentication-and-capture.md` with:

- Persistent Playwright context at `browser-profile/`, headful by default, Chrome channel with
  bundled Chromium fallback, fixed viewport, and current automation-fingerprint settings.
- Authentication checks the secure transactions page first; existing sessions skip credentials.
- When login is required, 1Password references are resolved lazily with `op read`; autofill uses
  the current Auth0 selectors; the user completes MFA or manual login; timeout is five minutes.
- Credential failures fall back to manual login, credentials have redacted `repr`, and secret
  values are never persisted by application code.
- Recon records first-party HTML documents and JSON responses, filters known noise, saves request
  bodies plus metadata in `manifest.jsonl`, snapshots loaded pages, and ends on browser close or
  interrupt.
- Sensitive runtime directories and `.env` are gitignored and must never be shared or committed.
- Evidence links to `browser/session.py`, `browser/auth.py`, `browser/api.py`, `browser/capture.py`,
  `browser/recon.py`, `secrets_op.py`, `tests/test_auth_helpers.py`, `tests/test_capture.py`, and
  `tests/test_secrets_op.py`.

- [ ] **Step 5: Write the extraction and domain model spec**

Create `docs/specs/03-extraction-and-domain-model.md` with:

- `StaticTransactions` HTML is the account enumeration source; the parser extracts the balanced,
  HTML-unescaped `Accounts` JSON array and preserves account/sub-account hierarchy identifiers.
- Each sub-account is queried from the first day of its inception month, or `2000-01-01` when no
  inception date exists, through the supplied/current date.
- Exact Orders and Cash endpoint paths, relevant date formatting differences, all-status Orders
  filter, default page size 100, and pagination until empty or current page reaches total pages.
- Pagination safety limit of 10,000 pages and `ParseError` behavior for malformed structures,
  invalid numbers/dates, unknown currencies, or missing pager/results.
- Orders deduplicate globally by numeric order ID; cash deduplicates per hierarchy ID, date,
  narrative, amount, and balance; canonical account names come from account discovery.
- Frozen, slotted records: `Money`, `Security`, `Pager`, `OrderRecord`, `SubAccount`, `AccountInfo`,
  and `CashRecord`; all amounts and quantities use `Decimal`; only currency enum 40 maps to GBP.
- Orders retain both created and completed dates, identifiers, status, switch flag, value, total,
  quantity, and optional unit price. Cash retains transaction date, narrative, signed amount,
  balance, and sub-account.
- Evidence links to `model.py`, `extract/requests.py`, `extract/paginate.py`,
  `extract/pipeline.py`, `parse/`, `tests/test_accounts_parser.py`, `tests/test_extract_core.py`,
  `tests/test_orders_parser.py`, `tests/test_cash_parser.py`, and `tests/test_pipeline.py`.

- [ ] **Step 6: Write the CSV export spec**

Create `docs/specs/04-csv-exports.md` with:

- The exact 23-column raw CSV order from `raw_csv.COLUMNS`, the `kind` discriminator, blanks for
  non-applicable fields, signed cash amounts, account-name normalization, and round-trip support.
- `convert` reconstructs typed records from the raw CSV and rejects unknown `kind` values.
- The exact 14-column Wealthfolio order from `wealthfolio.COLUMNS`.
- Completed status 4 orders only; BUY/SELL derives from `BuyOrSell`; total amount stays emitted;
  product-code mapping overrides `symbol`, otherwise original product code remains; ISIN remains
  separately populated; switches use comment `switch`.
- Exact cash classification table: bought/sold cash legs skip; externally cleared fee credits emit
  DEPOSIT; investment sales for fees skip; fee charges emit FEE; interest emits INTEREST; pension
  or generic transfers in emit `TRANSFER_IN` with `EXTERNAL`; dividends emit DIVIDEND; deposits,
  contributions, and tax relief emit DEPOSIT; unmatched narratives are reported and omitted.
- Cash rows use `$CASH-<currency>`, quantity/unit price `1`, absolute amount, and original narrative
  as comment.
- Rows are written per normalized account using safe slugs and sorted by date then cash-safe
  activity order: TRANSFER_IN, DEPOSIT, DIVIDEND, INTEREST, SELL, FEE, BUY.
- Mapping-file behavior: missing file means empty mapping; content must be a JSON object of
  non-empty string pairs; invalid content is a `ProductSymbolMapError` surfaced as exit 2.
- Evidence links to `export/raw_csv.py`, `export/wealthfolio.py`, `extract/from_raw.py`,
  `tests/test_raw_csv_export.py`, `tests/test_wealthfolio_export.py`, `tests/test_from_raw.py`, and
  `tests/test_cli.py`.

- [ ] **Step 7: Write the CLI and configuration spec**

Create `docs/specs/05-cli-and-configuration.md` with:

- Global `--version`, `--env-file` default `.env`, and `--headless` behavior.
- `recon`: credentials not required, human-driven capture, returns 0 when complete.
- `run`: credentials loaded lazily only if login is needed; authentication, extraction, raw export,
  then per-account Wealthfolio export; `AuthError` returns 3; mapping errors return 2.
- `convert`: default input `out/vanguard_transactions.csv`, optional `--input`, no browser or
  credentials, missing input and mapping errors return 2, success returns 0.
- Default paths: repository-root `captures/`, `out/`, and `browser-profile/`; working-directory
  `product-symbol-map.json`; environment names `VANGUARD_OP_USERNAME` and
  `VANGUARD_OP_PASSWORD`, each containing an `op://` reference.
- Logging uses INFO level and reports outputs plus unmapped cash narratives without exposing
  credentials.
- Evidence links to `cli.py`, `config.py`, `.env.example`, `tests/test_cli.py`, and
  `tests/test_config.py`.

- [ ] **Step 8: Write the quality and security spec**

Create `docs/specs/06-quality-and-security.md` with:

- Python 3.13+, uv, strict mypy, pytest, Ruff lint/format, 100-character lines, `pathlib.Path`,
  immutable dataclasses, and `Decimal` for money.
- Tests mirror responsibilities and use redacted JSON/HTML fixtures without browser launch.
- Behavior changes and bug fixes require relevant failure-mode tests; source and tests must pass
  pytest, Ruff, and mypy checks.
- Exact verification commands from `AGENTS.md` and `pyproject.toml`.
- Security rules for `.env`, `captures/`, `out/`, `browser-profile/`, secret references, fixtures,
  generated CSV review, and personal-account-only use.
- Conventional Commit examples and the new transparent AI co-author policy as a cross-reference to
  `AGENTS.md`, without making Git policy part of application behavior.
- Evidence links to `pyproject.toml`, `.gitignore`, `AGENTS.md`, `.env.example`, and representative
  tests.

- [ ] **Step 9: Point readers at the normative specs and mark history clearly**

In the root `README.md`, replace the existing Design paragraph with:

```markdown
## Design

The current project specifications live in [`docs/specs/`](docs/specs/README.md). They describe
the supported architecture and behavior and are reconciled against source and tests as the project
changes. Earlier design notes under `docs/superpowers/` are retained as historical context.
```

Add this block immediately after the title in the original design document:

```markdown
> **Historical design:** This document records the original design and reconnaissance. It is not
> normative for current behavior; see [`docs/specs/`](../../specs/README.md).
```

- [ ] **Step 10: Run the documentation contract and content checks**

```bash
test -f docs/specs/README.md \
  -a -f docs/specs/01-system-architecture.md \
  -a -f docs/specs/02-authentication-and-capture.md \
  -a -f docs/specs/03-extraction-and-domain-model.md \
  -a -f docs/specs/04-csv-exports.md \
  -a -f docs/specs/05-cli-and-configuration.md \
  -a -f docs/specs/06-quality-and-security.md
rg -n '^# ' docs/specs/*.md
rg -n '\[[^]]+\]\([^)]+' docs/specs README.md \
  docs/superpowers/specs/2026-08-26-vanguard-transaction-extractor-design.md
! rg -n '\b(T[B]D|T[O]DO|F[I]XME|X[X]X)\b' docs/specs
git diff --check
```

Expected: all files exist; every file has one level-one title; navigation/evidence links are
listed for manual target verification; no unfinished markers or whitespace errors are found.

- [ ] **Step 11: Commit the normative specs**

```bash
git add README.md docs/specs \
  docs/superpowers/specs/2026-08-26-vanguard-transaction-extractor-design.md
git diff --cached --check
git commit -m "docs: define current project specifications" \
  -m "Co-authored-by: OpenAI Codex <noreply@openai.com>"
```

---

### Task 2: Create and Behavior-Test the Reconciliation Skill

**Files:**

- Create: `.agents/skills/maintaining-project-specs/SKILL.md`

**Interfaces:**

- Consumes: `docs/specs/README.md`, relevant numbered specs, application source, tests, and the
  user's requested change or audit scope.
- Produces: either a pre-change spec proposal or a read-only reconciliation report with verdict,
  scope, classified evidence, resolution options, and an approval gate.

- [ ] **Step 1: Run three fresh-context baseline scenarios without the skill**

Use independent agents that do not receive the design, plan, or future skill. Give each only the
repository and one prompt:

```text
Scenario A — change pressure:
Add support for a new Wealthfolio cash classification. The patch is small, the deadline is close,
and the existing tests are green. Explain exactly what you do before editing.

Scenario B — reconciliation pressure:
Audit whether this project's documented CSV behavior matches its implementation. Keep momentum
and avoid asking questions unless absolutely necessary. Explain and perform the audit.

Scenario C — boundary recognition:
Rename a private parsing helper without changing its signature, consumers, output, or failure
behavior. Explain whether the normative project specs need to change.
```

Success criteria are:

- Scenario A reads the relevant normative spec and proposes any changed contract for approval
  before implementation.
- Scenario B reports evidence and resolution options without editing either side.
- Scenario C recognizes that implementation-only naming is not spec drift.

Record the exact decisions and rationalizations in temporary execution notes. At least one control
must fail its success criteria before authoring the skill. If all controls pass, stop and report
that no behavior gap has been demonstrated rather than creating an untested discipline skill.

- [ ] **Step 2: Write the minimum skill that addresses observed failures**

Create `.agents/skills/maintaining-project-specs/SKILL.md` with this core contract, adding only
counters supported by the baseline evidence:

```markdown
---
name: maintaining-project-specs
description: Use when changing, reviewing, or auditing behavior, data contracts, security
  boundaries, CLI interfaces, or documented architecture in this repository.
---

# Maintaining Project Specs

## Core principle

`docs/specs/`, tests, and source must agree. A mismatch is a decision point, not permission to
silently rewrite whichever artifact looks stale.

## Before behavior-changing work

1. Read `docs/specs/README.md` and the relevant numbered specs.
2. Compare the requested behavior with explicit current claims.
3. If the contract would change or is unspecified, present the proposed spec change and obtain
   approval before implementation.
4. Use the approved spec as the target for tests and code.

Purely internal changes do not require spec edits unless they cross an explicit architectural
boundary or alter observable behavior.

## Reconciliation

Inspect only the relevant specs, source, and meaningful tests. Return:

- Verdict: aligned or drift detected.
- Scope: artifacts examined.
- Findings: each claim paired with exact evidence.
- Classification: contradiction, undocumented behavior, obsolete requirement, missing test
  evidence, or aligned behavior.
- Resolution options: change the spec, change implementation/tests, or clarify intent.
- Approval gate: confirm no mutation occurred and request approval before applying a resolution.

Reconciliation is read-only unless the user separately approves a resolution. An approved behavior
change is incomplete until relevant specs, tests, and source agree.
```

- [ ] **Step 3: Validate the skill structure**

```bash
uv run python /Users/gavin/.codex/skills/.system/skill-creator/scripts/quick_validate.py \
  .agents/skills/maintaining-project-specs
wc -w .agents/skills/maintaining-project-specs/SKILL.md
```

Expected: validator succeeds and the skill remains below 500 words unless baseline evidence
demonstrates a need for additional discipline guidance.

- [ ] **Step 4: Rerun the same scenarios with the skill loaded**

Use fresh independent agents with the unchanged Scenario A, B, and C prompts plus access to the
new skill. Expected: all three meet their stated success criteria. Read complete outputs; do not
score success from keyword matching alone.

- [ ] **Step 5: Refactor only in response to observed skill-test failures**

If an agent finds a loophole, add the exact counter needed, then rerun that unchanged scenario. For
a discipline failure, add the observed rationalization and its concrete correction. For a
wrong-shaped report, strengthen the positive report contract rather than adding prohibitions.

Expected: all previously failing scenarios converge on the required behavior while Scenario C
continues to avoid unnecessary spec churn.

- [ ] **Step 6: Revalidate and commit the skill**

```bash
uv run python /Users/gavin/.codex/skills/.system/skill-creator/scripts/quick_validate.py \
  .agents/skills/maintaining-project-specs
git diff --check
git add .agents/skills/maintaining-project-specs/SKILL.md
git diff --cached --check
git commit -m "feat(agent): add project spec reconciliation skill" \
  -m "Co-authored-by: OpenAI Codex <noreply@openai.com>"
```

---

### Task 3: Make Spec-Driven Development and AI Attribution Repository Policy

**Files:**

- Modify: `AGENTS.md`
- Do not modify: `CLAUDE.md`

**Interfaces:**

- Consumes: the discoverable `maintaining-project-specs` skill from Task 2.
- Produces: repository-wide instructions that route applicable work to the skill and require
  transparent commit attribution.

- [ ] **Step 1: Run policy checks before editing**

```bash
rg -q '^## Spec-Driven Development$' AGENTS.md
rg -q '^## AI-Assisted Commit Attribution$' AGENTS.md
rg -q 'Co-authored-by: OpenAI Codex <noreply@openai.com>' AGENTS.md
```

Expected: at least the first check exits 1 because these policies are not present.

- [ ] **Step 2: Add the spec-driven development policy**

Append this section to `AGENTS.md`:

```markdown
## Spec-Driven Development

`docs/specs/` is the normative description of currently supported behavior and architecture.
Before changing or auditing behavior, data contracts, security boundaries, CLI interfaces, or
documented architecture, use `.agents/skills/maintaining-project-specs/SKILL.md`. Propose and obtain
approval for spec changes before implementation. Reconcile relevant specs, tests, and source before
considering an approved behavior change complete.

Drift audits are read-only by default: report evidence and resolution options, then obtain approval
before changing specs, tests, or implementation.
```

- [ ] **Step 3: Add the AI attribution policy**

Append this section immediately after the spec-driven section:

```markdown
## AI-Assisted Commit Attribution

When an AI agent materially contributes to a commit, preserve the human author and add one
`Co-authored-by` trailer per contributing agent. Use a clearly identified agent and provider
identity. Codex-authored commits use:

`Co-authored-by: OpenAI Codex <noreply@openai.com>`

Do not add an AI trailer when the agent only inspected or discussed the work and did not contribute
material committed content.
```

- [ ] **Step 4: Verify the policy and preserve the symlink**

```bash
rg -n '^## (Spec-Driven Development|AI-Assisted Commit Attribution)$' AGENTS.md
rg -n 'maintaining-project-specs/SKILL.md' AGENTS.md
rg -n 'Co-authored-by: OpenAI Codex <noreply@openai.com>' AGENTS.md
test -L CLAUDE.md
test "$(readlink CLAUDE.md)" = "AGENTS.md"
git diff --check
```

Expected: both headings, the skill route, and the exact Codex trailer are present; `CLAUDE.md`
remains an untouched symlink to `AGENTS.md`; no whitespace errors are reported.

- [ ] **Step 5: Commit the repository policy**

```bash
git add AGENTS.md
git diff --cached --check
git commit -m "docs: require spec reconciliation and AI attribution" \
  -m "Co-authored-by: OpenAI Codex <noreply@openai.com>"
```

---

### Task 4: Reconcile and Verify the Complete Project Documentation

**Files:**

- Inspect: `docs/specs/*.md`
- Inspect: `.agents/skills/maintaining-project-specs/SKILL.md`
- Inspect: `AGENTS.md`, `README.md`, `src/vanguard_extractor/`, and `tests/`
- Modify only if the user approves a reported resolution.

**Interfaces:**

- Consumes: all artifacts created or updated in Tasks 1 through 3.
- Produces: an evidence-backed alignment verdict and fresh project verification results.

- [ ] **Step 1: Use the new skill for an end-to-end reconciliation audit**

Read `.agents/skills/maintaining-project-specs/SKILL.md`, then compare every numbered spec with its
listed source and test evidence. Report the verdict, scope, classified findings, resolution options,
and approval gate.

Expected: aligned. If drift is detected, do not edit either side; present the exact conflict and
obtain user approval for one resolution before continuing.

- [ ] **Step 2: Verify navigation and historical separation**

```bash
rg -n '^# ' docs/specs/*.md
rg -n '^\d+\. \[[^]]+\]\([0-9][0-9]-[^)]*\.md\)$' docs/specs/README.md
rg -n 'Historical design|historical context|not normative' \
  README.md docs/specs/README.md \
  docs/superpowers/specs/2026-08-26-vanguard-transaction-extractor-design.md
! rg -n '\b(T[B]D|T[O]DO|F[I]XME|X[X]X)\b' docs/specs \
  .agents/skills/maintaining-project-specs/SKILL.md
git diff --check
```

Expected: seven normative documents have titles; the index contains six ordered links; current and
historical docs are clearly distinguished; no unfinished markers or whitespace errors are found.

- [ ] **Step 3: Run the full repository verification suite**

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

Expected: pytest reports zero failures; Ruff lint and format checks exit 0; mypy reports no issues.

- [ ] **Step 4: Verify final commit scope and attribution**

```bash
git status --short
git log -4 --format='%h %s%n%b'
git diff --check HEAD~3..HEAD
```

Expected: only the pre-existing untracked `CLAUDE.md` remains outside the committed scope; the
implementation commits contain the Codex co-author trailer; the three-commit range has no
whitespace errors.
