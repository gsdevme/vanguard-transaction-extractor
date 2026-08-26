"""Command-line entry point.

Subcommands:
  recon   Record a human-driven browsing session to discover page structure (M1).
  run     Full extraction pipeline (login → capture → parse → enrich → export).
          Wired up in later milestones.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from dotenv import load_dotenv

from vanguard_extractor import __version__
from vanguard_extractor.browser.recon import run_recon
from vanguard_extractor.config import ConfigError, load_run_config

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
    subparsers.add_parser("run", help="Run the full extraction pipeline (not implemented yet).")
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
        try:
            config = load_run_config(headless=args.headless)
        except ConfigError as exc:
            logger.error("%s", exc)
            return 2
        _ = config
        logger.error("Extraction pipeline is not implemented yet (milestones M2-M5).")
        return 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
