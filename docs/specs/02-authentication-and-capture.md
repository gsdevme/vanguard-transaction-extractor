# Authentication and Capture

## Browser session

The tool launches a persistent Playwright context at `browser-profile/`. It is headful by default,
uses the Chrome channel with bundled Chromium as a fallback, has a fixed 1440 by 900 viewport, and
uses the current automation-fingerprint settings: an AutomationControlled Blink flag, removed
`--enable-automation`, and an init script that masks `navigator.webdriver`.

## Authentication

Authentication first loads the secure transactions page. A session that already exposes the
`Accounts` marker skips credential resolution. When login is needed, 1Password references are
resolved lazily with `op read`; autofill uses the current Auth0 username and password selectors.
The user completes MFA or a fully manual login, and the authentication timeout is five minutes.

Credential-resolution and autofill failures fall back to manual login. Autofill failures log only
the error type, because Playwright error messages quote the attempted value. Credentials have a
redacted `repr`, and application code never persists credentials.

## Reconnaissance capture

Recon records first-party HTML documents and JSON responses, filters known noise, stores response
metadata in `manifest.jsonl`, and snapshots loaded pages. The manifest includes request bodies only
for API calls to `secure.vanguardinvestor.co.uk`; bodies of all other requests, including login, are
omitted because they can contain credentials. It ends when the browser closes or the process is
interrupted.

Sensitive runtime directories and `.env` are gitignored. They must never be shared or committed.

## Evidence

- [Persistent session](../../src/vanguard_extractor/browser/session.py)
- [Authentication](../../src/vanguard_extractor/browser/auth.py)
- [Authenticated API](../../src/vanguard_extractor/browser/api.py)
- [Capture recorder](../../src/vanguard_extractor/browser/capture.py)
- [Reconnaissance flow](../../src/vanguard_extractor/browser/recon.py)
- [1Password resolver](../../src/vanguard_extractor/secrets_op.py)
- [Authentication helper tests](../../tests/test_auth_helpers.py)
- [Capture tests](../../tests/test_capture.py)
- [Secret-resolution tests](../../tests/test_secrets_op.py)
