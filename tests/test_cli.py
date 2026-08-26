"""Tests for command-level export integration."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from vanguard_extractor import cli
from vanguard_extractor.config import RunConfig
from vanguard_extractor.export import raw_csv
from vanguard_extractor.parse.orders import parse_orders

FIXTURES = Path(__file__).parent / "fixtures"


def _orders() -> list[Any]:
    payload = json.loads((FIXTURES / "orders_page1.json").read_text())
    return parse_orders(payload)


def _raw_orders_csv(path: Path) -> None:
    raw_csv.write_csv(raw_csv.build_rows(_orders(), []), path)


def test_convert_applies_product_symbol_mapping(tmp_path: Path) -> None:
    raw_path = tmp_path / "transactions.csv"
    mapping_path = tmp_path / "product-symbol-map.json"
    mapping_path.write_text('{"TGAC": "TGAC.L"}', encoding="utf-8")
    _raw_orders_csv(raw_path)
    config = RunConfig(output_dir=tmp_path / "out", product_symbol_map_path=mapping_path)

    result = cli._run_convert(config, raw_path)

    rows = [
        row
        for output_path in config.output_dir.glob("wealthfolio_*.csv")
        for row in csv.DictReader(output_path.open())
    ]
    assert result == 0
    assert any(row["symbol"] == "TGAC.L" for row in rows)


def test_convert_reports_invalid_product_symbol_mapping(
    tmp_path: Path, monkeypatch: Any, caplog: Any
) -> None:
    raw_path = tmp_path / "transactions.csv"
    mapping_path = tmp_path / "product-symbol-map.json"
    mapping_path.write_text("not json", encoding="utf-8")
    _raw_orders_csv(raw_path)
    config = RunConfig(output_dir=tmp_path / "out", product_symbol_map_path=mapping_path)
    monkeypatch.setattr(cli, "load_run_config", lambda **_kwargs: config)

    result = cli.main(["convert", "--input", str(raw_path)])

    assert result == 2
    assert "cannot load product symbol mapping" in caplog.text
