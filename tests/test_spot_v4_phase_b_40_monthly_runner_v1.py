from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_phase_b_40_monthly_runner_v1.py"
spec = importlib.util.spec_from_file_location("phase_b_monthly_runner_tested", P)
assert spec and spec.loader
MOD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(MOD)


def write_ok(root: Path, symbol: str, value: float) -> None:
    (root / f"{symbol}.json").write_text(json.dumps({
        "ok": True,
        "value": {
            "symbol": symbol,
            "sample_days": 7,
            "sample_median_daily_quote_volume_usdt": value,
        },
    }))


def write_404(root: Path, symbol: str) -> None:
    (root / f"{symbol}.json").write_text(json.dumps({
        "ok": False,
        "error": {
            "symbol": symbol,
            "error": "HTTPError:HTTP Error 404: Not Found",
            "structural_absence": True,
        },
    }))


def test_prefilter_is_deterministic_and_adds_missing_phase_a():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        symbols = list(MOD.freezer.PHASE_A) + ["ZZZUSDT", "YYYUSDT"]
        for i, symbol in enumerate(symbols):
            write_ok(root, symbol, 1000.0 - i)
        write_404(root, "LATEUSDT")
        result = MOD.load_completed_prefilter(
            root,
            expected_cache_rows=len(symbols) + 1,
            prefilter_limit=5,
        )
        assert result["sample_pass_count"] == len(symbols)
        assert result["sample_structural_absence_count"] == 1
        assert result["sample_transient_error_count"] == 0
        assert result["prefilter_symbols"][:5] == symbols[:5]
        for symbol in MOD.freezer.PHASE_A:
            assert symbol in result["prefilter_symbols"]
        assert len(result["prefilter_digest_sha256"]) == 64


def test_prefilter_rejects_incomplete_cache_row_count():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_ok(root, "BTCUSDT", 10.0)
        try:
            MOD.load_completed_prefilter(root, expected_cache_rows=2, prefilter_limit=1)
        except RuntimeError as exc:
            assert str(exc).startswith("SAMPLE_CACHE_ROW_COUNT:")
        else:
            raise AssertionError("expected RuntimeError")


def test_prefilter_rejects_transient_cached_error():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        for i, symbol in enumerate(MOD.freezer.PHASE_A):
            write_ok(root, symbol, 1000.0 - i)
        (root / "BROKENUSDT.json").write_text(json.dumps({
            "ok": False,
            "error": {
                "symbol": "BROKENUSDT",
                "error": "RuntimeError:HTTP_RETRY_EXHAUSTED:test",
                "structural_absence": False,
            },
        }))
        try:
            MOD.load_completed_prefilter(
                root,
                expected_cache_rows=len(MOD.freezer.PHASE_A) + 1,
                prefilter_limit=5,
            )
        except RuntimeError as exc:
            assert str(exc) == "SAMPLE_TRANSIENT_ERRORS:1"
        else:
            raise AssertionError("expected RuntimeError")


def test_digest_is_order_sensitive():
    assert MOD.symbols_digest(["BTCUSDT", "ETHUSDT"]) != MOD.symbols_digest(["ETHUSDT", "BTCUSDT"])
