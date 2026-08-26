# Quality and Security

## Engineering standards

The project requires Python 3.13 or later and uses uv, strict mypy, pytest, and Ruff linting and
formatting. Keep lines to 100 characters; prefer `pathlib.Path`, immutable dataclasses, and
`Decimal` for money. Tests mirror their responsibilities and use redacted JSON and HTML fixtures
without launching a browser.

Behavior changes and bug fixes require relevant failure-mode tests. Source and tests must pass the
project's pytest, Ruff, and mypy checks.

## Verification commands

The supported commands are:

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv build
uv run vanguard-extract convert
```

Run `uv run playwright install chromium` once before `vanguard-extract run` or `recon`.

## Security and usage

Never commit, share, or inspect real contents from `.env`, `captures/`, `out/`, or
`browser-profile/`. Environment configuration contains only `op://` secret references; fixtures
must remain redacted; and generated CSVs require review before sharing. The tool is for personal
use against the user's own account only.

Use Conventional Commit messages such as `feat(export): add symbol mapping`,
`fix(extract): preserve cash balance`, and `docs: define current project specifications`. The
transparent AI co-author policy is a repository Git policy cross-referenced in
[AGENTS.md](../../AGENTS.md); it is not application behavior.

## Evidence

- [Project configuration](../../pyproject.toml)
- [Git ignore rules](../../.gitignore)
- [Repository guidelines](../../AGENTS.md)
- [Environment template](../../.env.example)
- [Representative parser tests](../../tests/test_orders_parser.py)
- [Representative export tests](../../tests/test_wealthfolio_export.py)
