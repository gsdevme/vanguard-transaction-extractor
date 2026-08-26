"""Command-line entry point.

Subcommands:
  recon   Record a human-driven browsing session to discover page structure.
  run     Full extraction pipeline: authenticate -> paginate -> export CSVs.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from dotenv import load_dotenv

from vanguard_extractor import __version__
from vanguard_extractor.browser.api import SecureApi
from vanguard_extractor.browser.auth import AuthError, ensure_authenticated
from vanguard_extractor.browser.recon import run_recon
from vanguard_extractor.browser.session import browser_session
from vanguard_extractor.config import RunConfig, load_run_config
from vanguard_extractor.export import raw_csv, wealthfolio
from vanguard_extractor.extract.pipeline import extract_all
from vanguard_extractor.secrets_op import Credentials, fetch_credentials

logger = logging.getLogger("vanguard_extractor")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vanguard-extract",
        description="Extract Vanguard UK transaction history into CSV.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--env-file",
        type=Path,
        default=Path(".env"),
        help="Path to a .env file with op:// secret references (default: %(default)s).",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run the browser headless (not recommended: you cannot complete MFA).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("recon", help="Record a human-driven session to discover structure.")
    subparsers.add_parser("run", help="Authenticate, paginate all history, and write CSVs.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    args = _build_parser().parse_args(argv)

    load_dotenv(dotenv_path=args.env_file if args.env_file.exists() else None)
    logger.info("vanguard-extract %s", __version__)

    if args.command == "recon":
        config = load_run_config(headless=args.headless, require_credentials=False)
        session_dir = run_recon(config)
        logger.info("captures written to %s", session_dir)
        return 0

    if args.command == "run":
        config = load_run_config(headless=args.headless, require_credentials=False)
        return _run_extraction(config)

    return 2


def _run_extraction(config: RunConfig) -> int:
    def provider() -> Credentials:
        username_ref, password_ref = config.require_credentials()
        return fetch_credentials(username_ref, password_ref)

    try:
        with browser_session(config) as context:
            page = context.pages[0] if context.pages else context.new_page()
            ensure_authenticated(page, provider)
            orders, cash, account_names = extract_all(SecureApi(page))
    except AuthError as exc:
        logger.error("%s", exc)
        return 3

    config.output_dir.mkdir(parents=True, exist_ok=True)
    raw_path = config.output_dir / "vanguard_transactions.csv"
    wealthfolio_path = config.output_dir / "wealthfolio.csv"

    raw_csv.write_csv(raw_csv.build_rows(orders, cash, account_names=account_names), raw_path)
    export = wealthfolio.build_rows(orders, cash, account_names=account_names)
    wealthfolio.write_csv(export.rows, wealthfolio_path)

    logger.info(
        "wrote %s (%d rows) and %s (%d rows)",
        raw_path,
        len(orders) + len(cash),
        wealthfolio_path,
        len(export.rows),
    )
    if export.unmapped_narratives:
        unique = sorted(set(export.unmapped_narratives))
        logger.warning(
            "%d unmapped cash narrative(s) left out of Wealthfolio: %s", len(unique), unique
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
