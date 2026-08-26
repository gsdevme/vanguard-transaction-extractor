# Spec-Driven Project Documentation Design

Status: approved design

Date: 2026-08-26

## Purpose

Establish `docs/specs/` as the normative, current description of the Vanguard Transaction
Extractor and make specification reconciliation a routine part of development. The new specs
describe the project exactly as implemented; they do not preserve unfinished aspirations from
the original design as current requirements.

The existing `docs/superpowers/specs/` directory remains historical design context. Its documents
can explain how the project evolved, but they are not authoritative for current behavior.

## Authority model

The project has three complementary sources of evidence:

1. `docs/specs/` states intended, currently supported behavior and project boundaries.
2. Tests provide executable evidence for behavior and failure modes.
3. Source code provides implementation evidence.

Agreement among all three is the desired state. None silently overrides the others when they
disagree. A discrepancy must be reported with evidence and resolved through an explicit decision
to change the spec, tests, implementation, or some combination of them.

Historical design notes, README summaries, comments, and commit messages are supporting context,
not normative specifications.

## Normative specification set

`docs/specs/README.md` is an unnumbered index. It explains the authority model, identifies the
normative documents, and describes how to maintain them.

The specification documents use numeric prefixes to give readers a stable order:

1. `01-system-architecture.md` — system purpose, package boundaries, dependencies, and the
   extraction and conversion data flows.
2. `02-authentication-and-capture.md` — persistent browser sessions, 1Password integration,
   interactive MFA, reconnaissance capture, and handling of sensitive data.
3. `03-extraction-and-domain-model.md` — account discovery, request construction, pagination,
   parsing, record models, deduplication, dates, and currency handling.
4. `04-csv-exports.md` — the lossless raw CSV contract, Wealthfolio mappings, narrative
   classification, symbol overrides, ordering, and per-account output files.
5. `05-cli-and-configuration.md` — the `run`, `recon`, and `convert` commands, configuration
   sources, runtime paths, logging, and exit behavior.
6. `06-quality-and-security.md` — test and static-analysis expectations, fixture policy,
   credential and financial-data safeguards, and repository conventions.

Each document describes verified current behavior. It links claims to relevant source and test
files, and explicitly records unsupported behavior only where doing so prevents ambiguity. The
specs avoid copying implementation details that do not form part of a behavior, contract, or
architectural boundary.

## Repository-local skill

Create `.agents/skills/maintaining-project-specs/SKILL.md` so compatible coding agents can discover
and apply the workflow from the repository. Update `AGENTS.md` to require this skill for work that
changes or audits externally visible behavior, data contracts, security boundaries, or documented
architecture.

`AGENTS.md` also requires transparent commit attribution when an AI agent materially contributes
to a commit. Each contributing agent adds a `Co-authored-by` trailer using a clearly identified
agent and provider identity. Codex uses:

```text
Co-authored-by: OpenAI Codex <noreply@openai.com>
```

If more than one AI agent materially contributes, the commit includes one trailer per agent. The
trailers supplement the human author's normal Git authorship; they do not replace it.

The skill has two related modes:

### Before a behavior change

1. Read `docs/specs/README.md` and the specs relevant to the requested change.
2. Determine whether the requested behavior is already specified.
3. If it is not specified, or the request changes a contract, propose the necessary spec change
   and obtain approval before implementation.
4. Use the approved spec as the behavioral target for tests and code.

### Reconciliation

1. Select the relevant specs, implementation modules, and tests.
2. Compare explicit spec claims against source and executable evidence.
3. Classify findings as contradictions, undocumented behavior, obsolete requirements, missing
   test evidence, or aligned behavior.
4. Produce a report containing the verdict, examined scope, evidence for each finding, and
   concrete resolution options.
5. Stop before changing specs, tests, or implementation. Reconciliation is read-only unless the
   user separately approves a proposed resolution.

An approved behavior change is incomplete until its relevant specs, tests, and implementation
agree.

## Drift boundaries

Contract-level drift includes changes to:

- authentication, credential, browser-profile, capture, or financial-data safeguards;
- CLI commands, inputs, outputs, exit behavior, or configuration;
- Vanguard request construction, pagination, parsing, deduplication, domain records, dates, or
  currencies;
- raw CSV schemas or semantics;
- Wealthfolio classification, schemas, symbols, ordering, or file partitioning; and
- explicit package responsibilities or dependency boundaries.

Internal naming and organization are not drift unless they contradict an explicit specification
or change an observable contract. This prevents the specs from becoming a line-by-line mirror of
the code.

## Reconciliation report contract

Every report contains:

- **Verdict:** aligned or drift detected.
- **Scope:** specs, source files, and tests examined.
- **Findings:** the relevant spec claim and exact implementation or test evidence.
- **Classification:** contradiction, undocumented behavior, obsolete requirement, missing test
  evidence, or aligned behavior.
- **Resolution options:** change the spec, change the implementation/tests, or clarify intent.
- **Approval gate:** an explicit statement that no mutation has occurred and approval is required
  before applying a resolution.

Security boundaries, CSV schemas, transaction classification, and CLI behavior receive
contract-level treatment. Findings should be specific enough that another developer can reproduce
the comparison without relying on the reporting agent's unstated judgment.

## Validation strategy

The documentation set is checked for:

- working relative links and complete navigation from `docs/specs/README.md`;
- unfinished placeholder markers;
- contradictory claims within and across specs;
- agreement with the current source and meaningful tests; and
- clear separation between normative specifications and historical design notes.

The skill is created using a test-first process: capture baseline behavior without the skill, add
the minimum instructions needed to correct observed failures, then rerun realistic reconciliation
and behavior-change scenarios with the skill. Validate its structure with the skill validator.

Run the repository's existing verification commands after implementation:

```text
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
```

Documentation-only changes need not alter application tests merely to exercise prose, but every
behavioral claim should have identifiable implementation or test evidence.

## Scope exclusions

This change does not alter extraction behavior, CSV formats, authentication, configuration, or
runtime dependencies. It does not automatically generate specifications from code, automatically
rewrite drifted artifacts, or elevate historical design notes to normative status.
