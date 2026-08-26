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
from vanguard_extractor.extract.from_raw import records_from_raw_csv
from vanguard_extractor.extract.pipeline import extract_all
from vanguard_extractor.model import CashRecord, OrderRecord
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
    convert = subparsers.add_parser(
        "convert",
        help="Rebuild the Wealthfolio CSVs from an existing raw transactions CSV (no browser).",
    )
    convert.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Raw transactions CSV to convert (default: <out>/vanguard_transactions.csv).",
    )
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
        try:
            return _run_extraction(config)
        except wealthfolio.ProductSymbolMapError as exc:
            logger.error("%s", exc)
            return 2

    if args.command == "convert":
        config = load_run_config(headless=args.headless, require_credentials=False)
        try:
            return _run_convert(config, args.input)
        except wealthfolio.ProductSymbolMapError as exc:
            logger.error("%s", exc)
            return 2

    return 2


def _write_wealthfolio(
    config: RunConfig,
    orders: list[OrderRecord],
    cash: list[CashRecord],
    account_names: dict[str, str] | None,
) -> None:
    product_symbol_map = wealthfolio.load_product_symbol_map(config.product_symbol_map_path)
    export = wealthfolio.build_rows(
        orders,
        cash,
        account_names=account_names,
        product_symbol_map=product_symbol_map,
    )
    for path in wealthfolio.write_csv_per_account(export.rows, config.output_dir):
        logger.info("wrote %s", path)
    if export.unmapped_narratives:
        unique = sorted(set(export.unmapped_narratives))
        logger.warning(
            "%d unmapped cash narrative(s) left out of Wealthfolio: %s", len(unique), unique
        )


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
    raw_csv.write_csv(raw_csv.build_rows(orders, cash, account_names=account_names), raw_path)
    logger.info("wrote %s (%d rows)", raw_path, len(orders) + len(cash))
    _write_wealthfolio(config, orders, cash, account_names)
    return 0


def _run_convert(config: RunConfig, input_path: Path | None) -> int:
    source = input_path or (config.output_dir / "vanguard_transactions.csv")
    if not source.exists():
        logger.error("raw CSV not found: %s (run `vanguard-extract run` first)", source)
        return 2
    orders, cash = records_from_raw_csv(source)
    config.output_dir.mkdir(parents=True, exist_ok=True)
    # The raw CSV already carries normalized account names, so no map is needed.
    _write_wealthfolio(config, orders, cash, None)
    logger.info("converted %s -> Wealthfolio CSV(s)", source)
    return 0


if __name__ == "__main__":
    sys.exit(main())
