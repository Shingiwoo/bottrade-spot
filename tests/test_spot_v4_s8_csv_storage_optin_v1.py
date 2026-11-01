"""Storage-only output parity tests; never run live scanner or Binance API."""
import json
import subprocess
from pathlib import Path
from unittest.mock import patch

from screener_v33.engine import save_outputs


def _save(where: Path, write_csv: bool):
    record = {"symbol": "TESTUSDT", "price": 1.2, "gainer_diagnostic_member": True}
    with patch("screener_v33.engine.partition_main_results", return_value=([record], [], [])),          patch("screener_v33.engine.partition_main_blocked_results", return_value=([], [])),          patch("screener_v33.engine.partition_pump_results", return_value=([], [])),          patch("screener_v33.engine.ready_signals", return_value=[]):
        save_outputs(where, [record], [], write_csv=write_csv)


def test_json_parity_without_csv(tmp_path: Path):
    regular, compact = tmp_path / "regular", tmp_path / "compact"
    _save(regular, True)
    _save(compact, False)
    regular_json = {p.name:p.read_bytes() for p in regular.glob("*.json")}
    compact_json = {p.name:p.read_bytes() for p in compact.glob("*.json")}
    assert regular_json
    assert regular_json == compact_json, "JSON read-model changed when CSV omitted"
    assert list(regular.glob("*.csv")), "baseline CSV output missing"
    assert not list(compact.glob("*.csv")), "CSV artifact still emitted"
    assert json.loads((compact / "hasil_screener_v3_3.json").read_text())[0]["symbol"] == "TESTUSDT"


def test_stale_csv_in_same_output_dir_removed(tmp_path: Path):
    _save(tmp_path, True)
    assert list(tmp_path.glob("*.csv"))
    _save(tmp_path, False)
    assert list(tmp_path.glob("*.json"))
    assert not list(tmp_path.glob("*.csv"))


def test_default_emits_original_csv(tmp_path: Path):
    with patch("screener_v33.engine.partition_main_results", return_value=([], [], [])),          patch("screener_v33.engine.partition_main_blocked_results", return_value=([], [])),          patch("screener_v33.engine.partition_pump_results", return_value=([], [])),          patch("screener_v33.engine.ready_signals", return_value=[]):
        save_outputs(tmp_path, [], [], scan_metrics=None)
    assert (tmp_path / "hasil_gainer_diagnostic_v3_3.csv").is_file()
    assert (tmp_path / "hasil_gainer_diagnostic_v3_3.json").is_file()


def test_explicit_scanner_flag_and_s8_optin_are_gated():
    root=Path(__file__).resolve().parents[1]
    scanner=(root/"coin_screener_v3_3.py").read_text()
    cycle=(root/"scripts/spot_v4_discovery_cycle_rc1.py").read_text()
    assert 'parser.add_argument(' in scanner
    assert '"--omit-csv", action="store_true"' in scanner
    assert "write_csv=not args.omit_csv" in scanner
    assert 'os.environ.get("SPOT_V4_S8_DISCOVERY_OMIT_CSV") == "1"' in cycle
    assert 'command.append("--omit-csv")' in cycle
