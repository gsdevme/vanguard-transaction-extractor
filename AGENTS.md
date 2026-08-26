# Repository Guidelines

## Project Structure & Module Organization

Application code lives in `src/vanguard_extractor/`. Packages are organized by responsibility:
`browser/` handles Playwright sessions and authentication, `extract/`
coordinates API pagination, `parse/` converts captured payloads into domain records, and
`export/` produces raw and Wealthfolio CSVs. Shared models and runtime configuration belong in
`model.py` and `config.py`; CLI wiring belongs in `cli.py`.

Tests live in `tests/` and generally mirror the source modules. Redacted JSON and HTML samples
belong in `tests/fixtures/`. Design notes are under `docs/`; the root
`product-symbol-map.json` contains the editable Vanguard-to-Yahoo symbol mapping.

## Build, Test, and Development Commands

- `uv sync` installs the locked runtime and development dependencies.
- `uv run pytest` runs the full test suite without launching a browser.
- `uv run ruff check .` checks lint rules and import ordering.
- `uv run ruff format --check .` verifies formatting without rewriting files.
- `uv run mypy src tests` runs strict static type checking.
- `uv build` creates source and wheel distributions.
- `uv run vanguard-extract convert` rebuilds Wealthfolio files from an existing raw export.

Run `uv run playwright install chromium` once before using `vanguard-extract run` or `recon`.

## Coding Style & Naming Conventions

Target Python 3.13, use four-space indentation, and keep lines within 100 characters. Add precise
type annotations; mypy strict mode applies to source and tests. Prefer `pathlib.Path`, immutable
dataclasses for records, and `Decimal` for money. Use `snake_case` for modules, functions, and
variables; `CapWords` for classes; and descriptive constants in `UPPER_SNAKE_CASE`.

## Testing Guidelines

Use pytest. Name files `test_<module>.py` and tests `test_<behavior>`. Add a regression test before
fixing a bug, and cover mapped/unmapped, missing, malformed, and boundary cases relevant to a
change. No coverage threshold is configured; prioritize meaningful failure-mode coverage.

## Commit & Pull Request Guidelines

Follow the repository's Conventional Commit pattern: `feat(export): ...`, `fix(extract): ...`,
and `docs: ...`. Keep commits atomic and imperative. Pull requests should explain the user impact,
summarize implementation choices, and list verification commands and results. Link any related
issue. Include screenshots only for browser-visible behavior, and call out changes to CSV formats,
mappings, authentication, or captured data.

## Security & Configuration Tips

Never commit `.env`, `captures/`, `out/`, or `browser-profile/`; they may contain credentials,
financial data, or live sessions. Store only `op://` references in environment configuration,
use redacted fixtures, and review generated CSVs before sharing them.

## Spec-Driven Development

`docs/specs/` is the normative description of currently supported behavior and architecture.
Before changing or auditing behavior, data contracts, security boundaries, CLI interfaces, or
documented architecture, use `.agents/skills/maintaining-project-specs/SKILL.md`. Propose and obtain
approval for spec changes before implementation. Reconcile relevant specs, tests, and source before
considering an approved behavior change complete.

Drift audits are read-only by default: report evidence and resolution options, then obtain approval
before changing specs, tests, or implementation.

## AI-Assisted Commit Attribution

When an AI agent materially contributes to a commit, preserve the human author and add one
`Co-authored-by` trailer per contributing agent. Use a clearly identified agent and provider
identity. Codex-authored commits use:

`Co-authored-by: OpenAI Codex <noreply@openai.com>`

Do not add an AI trailer when the agent only inspected or discussed the work and did not contribute
material committed content.
