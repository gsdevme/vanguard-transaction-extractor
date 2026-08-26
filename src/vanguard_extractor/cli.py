"""Command-line entry point.

Milestone M0 provides argument scaffolding and configuration loading;
orchestration (login → capture → parse → enrich → export) is wired up in M5.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from dotenv import load_dotenv

from vanguard_extractor import __version__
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
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    args = _build_parser().parse_args(argv)

    load_dotenv(dotenv_path=args.env_file if args.env_file.exists() else None)

    try:
        config = load_run_config(headless=args.headless)
    except ConfigError as exc:
        logger.error("%s", exc)
        return 2

    logger.info("vanguard-extract %s", __version__)
    logger.error("Extraction pipeline is not implemented yet (milestones M1-M5).")
    _ = config
    return 1


if __name__ == "__main__":
    sys.exit(main())
