"""Recovery-release preflight never executes writers, only formats approved review evidence."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import pytest

FILE = Path(__file__).resolve().parents[1] / "scripts/spot_v4_cr_recovery_release_preflight_v1.py"
spec = importlib.util.spec_from_file_location("cr_release_preflight_test", FILE)
assert spec and spec.loader
cr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cr)


def sample(*, status="TAIL_GAP_PREVIEW", failures=0, missing=8,
           first="2026-10-14T00:00:00Z", limit=4):
    anchor = {
        "recovery_status": status,
        "manifest_last_utc": "2026-10-13T00:00:00Z",
        "source_failures": failures,
        "rolling_coverage": {
            "missing_bars": missing,
            "first_missing_open_utc": first if missing else None,
            "latest_normalized_open_utc": "2026-10-13T00:00:00Z",
        },
        "catch_up_preview": {"windows": [
            {"from_utc": "2026-10-14T00:00:00Z",
             "through_utc": "2026-10-17T00:00:00Z", "bars": limit}
        ] if status == "TAIL_GAP_PREVIEW" else []},
    }
    report = {
        "as_of_utc": "2026-10-22T05:47:41Z",
        "health": "STALE" if missing else "FRESH",
        "anchors": {"BTCUSDT": {"1h": anchor, "1d": anchor}},
    }
    archive = {
        "eligible": True, "available_gib": 130.5,
        "blocked_reasons": [], "source_size": 3688678590,
        "segments_completed": 0, "start": 0, "end": 67108688,
    }
    return report, archive


def test_clean_tail_proposes_only_first_bounded_slice_and_never_executes():
    report, archive = sample()
    result = cr.summarize(report, archive, symbols=("BTCUSDT",))
    assert result["execution_allowed"] is False
    assert result["auto_backfill_enabled"] is False
    assert result["auto_archive_copy_enabled"] is False
    assert result["live_order_changes"] is False
    assert result["total_missing_bars"] == 16
    assert result["data_warnings"] == []
    assert result["anchors"]["BTCUSDT"]["1d"]["first_tranche"]["bars"] == 4
    assert result["anchors"]["BTCUSDT"]["1d"]["remaining_after_first_tranche"] == 4
    assert result["anchors"]["BTCUSDT"]["1h"]["execution_allowed"] is False
    assert result["archive_copy"]["eligible_at_storage_preview"] is True
    assert result["archive_copy"]["execution_allowed"] is False
    assert result["archive_copy"]["active_log_rotate"] is False


def test_internal_hole_is_hold_and_does_not_propose_window():
    report, archive = sample(status="HOLD_INTERNAL_GAPS")
    result = cr.summarize(report, archive, symbols=("BTCUSDT",))
    assert result["anchors"]["BTCUSDT"]["1h"]["first_tranche"] is None
    assert "BTCUSDT:1h:HOLD_INTERNAL_GAPS" in result["data_warnings"]


def test_first_missing_mismatch_fails_closed():
    report, archive = sample(first="2026-10-12T00:00:00Z")
    result = cr.summarize(report, archive, symbols=("BTCUSDT",))
    assert result["anchors"]["BTCUSDT"]["1d"]["status"] == "HOLD_INCONSISTENT_FIRST_MISSING"
    assert result["anchors"]["BTCUSDT"]["1d"]["first_tranche"] is None
    assert len(result["data_warnings"]) == 2


def test_source_errors_cannot_claim_safe_tranche():
    report, archive = sample(failures=2)
    result = cr.summarize(report, archive, symbols=("BTCUSDT",))
    assert result["anchors"]["BTCUSDT"]["1h"]["first_tranche"] is None
    assert "BTCUSDT:1h:HOLD_INCONSISTENT_FIRST_MISSING" in result["data_warnings"]


def test_current_history_yields_no_tranche():
    report, archive = sample(status="CURRENT", missing=0)
    result = cr.summarize(report, archive, symbols=("BTCUSDT",))
    assert result["total_missing_bars"] == 0
    assert result["data_warnings"] == []
    assert result["anchors"]["BTCUSDT"]["1d"]["first_tranche"] is None


@pytest.mark.parametrize("names", [
    (), ("BTCUSDT", "BTCUSDT"), ("btcusdt",), ("BTCUSDC",),
    tuple(f"SYM{i}USDT" for i in range(11)),
])
def test_invalid_symbols_refused(names):
    report, archive = sample()
    with pytest.raises(ValueError):
        cr.summarize(report, archive, symbols=names)


def test_no_write_or_network_code_path():
    source = FILE.read_text()
    for snippet in ("--execute", "subprocess.run(", ".write_text(", ".unlink(",
                    "backfill_symbol_interval(", "os.replace(", "requests.get(",
                    "shutil.rmtree("):
        assert snippet not in source
    assert "execution_allowed" in source


def test_covered_historical_404_does_not_cancel_clean_tail_plan():
    report, archive = sample(failures=1)
    for interval in ("1h", "1d"):
        report["anchors"]["BTCUSDT"][interval]["source_failure_review"] = {
            "covered": 1, "unresolved": 0,
        }
    result = cr.summarize(report, archive, symbols=("BTCUSDT",))
    first = result["anchors"]["BTCUSDT"]["1h"]
    assert first["status"] == "TAIL_GAP_PREVIEW"
    assert first["first_tranche"]["bars"] == 4
    assert first["source_failures"] == 1
    assert first["historical_failures_covered"] == 1
    assert first["unresolved_source_failures"] == 0
    assert result["execution_allowed"] is False
