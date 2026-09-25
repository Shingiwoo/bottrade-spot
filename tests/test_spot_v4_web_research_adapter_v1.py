from __future__ import annotations

from datetime import UTC, datetime, timedelta
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "spot_v4_web" / "research_adapter.py"
SPEC = importlib.util.spec_from_file_location("f4_research_adapter_tested", P)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def canonical_sha(value) -> str:
    raw = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    ).encode()
    return hashlib.sha256(raw).hexdigest()


def setup_sources(root: Path, *, refresh_status="PASS", tamper_a2=False, f2_future=False):
    now = datetime(2026, 9, 25, 9, 30, tzinfo=UTC)
    a2_root = root / "spot_v4_multi_horizon_outcome_dataset_v1"
    f2_root = root / "spot_v4_expected_move_research_v1" / "frozen" / "precalibration_v1_20260925"

    a2_rows = [
        {
            "identity": {"signal_id": "BSP-A", "symbol": "AAAUSDT"},
            "decision": {"lane": "FAST"},
            "evaluated_at": now.isoformat().replace("+00:00", "Z"),
            "horizons": {
                "6h": {
                    "state": "MATURE_COMPLETE", "data_complete": True,
                    "mfe_pct": 12.0, "mae_pct": -2.0, "close_return_pct": 7.0,
                }
            },
        },
        {
            "identity": {"signal_id": "BSP-B", "symbol": "BBBUSDT"},
            "decision": {"lane": "MEDIUM"},
            "evaluated_at": now.isoformat().replace("+00:00", "Z"),
            "horizons": {
                "48h": {
                    "state": "PARTIAL", "data_complete": False,
                    "mfe_pct": 5.0, "mae_pct": -1.0, "close_return_pct": 3.0,
                }
            },
        },
    ]
    write_jsonl(a2_root / "dataset.jsonl", a2_rows)
    file_sha = hashlib.sha256((a2_root / "dataset.jsonl").read_bytes()).hexdigest()
    a2_summary = {
        "model": MOD.A2_MODEL,
        "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        "decision_authority": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "dataset_row_count": len(a2_rows),
        "eligible_anchor_count": len(a2_rows),
        "dataset_file_sha256": file_sha,
        "dataset_sha256": canonical_sha(a2_rows),
        "lane_counts": {"FAST": 1, "MEDIUM": 1},
        "horizons": {
            "6h": {"mature_complete": 1, "mature_incomplete": 0, "partial": 1, "median_mfe_pct": 12.0, "median_mae_pct": -2.0},
            "48h": {"mature_complete": 0, "mature_incomplete": 0, "partial": 2, "median_mfe_pct": None, "median_mae_pct": None},
        },
        "thresholds": {
            "plus_4pct": {"hit": 1, "pending_7d": 1, "not_hit_7d": 0, "unresolved_data_incomplete": 0}
        },
        "incremental_refresh": {"model": MOD.A2_REFRESH_MODEL},
        "horizon_contract": {
            "FAST": {"capture_horizon": "0-6h", "research_objective_pct": "20-50"},
            "MEDIUM": {"capture_horizon": "~1-2d", "research_objective_pct": "80-150"},
            "SWING": {"capture_horizon": "<=7d", "research_objective_pct": "300-500"},
            "objective_bands_are_hard_gates": False,
        },
    }
    if tamper_a2:
        a2_summary["dataset_file_sha256"] = "0" * 64
    write_json(a2_root / "latest_summary.json", a2_summary)
    write_json(a2_root / "last_refresh_attempt.json", {
        "model": MOD.A2_REFRESH_MODEL,
        "status": refresh_status,
        "finished_at": now.isoformat().replace("+00:00", "Z"),
        "decision_authority": "NONE",
    })

    f2_rows = [
        {
            "model": MOD.F2_MODEL,
            "schema_version": "1.0.0",
            "mode": MOD.F2_MODE,
            "identity": {"signal_id": "BSP-A", "symbol": "AAAUSDT", "opportunity_id": "UO-A", "generation_id": "UG-A"},
            "lane": "FAST",
            "expected_window": "0-6H",
            "minimum_edge_pct": 4.0,
            "base_case_pct": 8.0,
            "primary_case_pct": 10.0,
            "stretch_case_pct": 15.0,
            "magnitude_candidates": ["NORMAL", "STRONG"],
            "evidence_quality": "MEDIUM",
            "continuation_capacity": {"state": "POSITIVE"},
            "provenance": {
                "decision_at": "2026-09-25T01:00:00Z",
                "feature_cutoff_at": "2026-09-25T00:59:59Z",
                "future_data_read": f2_future,
                "outcome_source_read": False,
            },
            "authority": {"decision_authority": "NONE"},
        },
        {
            "model": MOD.F2_MODEL,
            "schema_version": "1.0.0",
            "mode": MOD.F2_MODE,
            "identity": {"signal_id": "BSP-B", "symbol": "BBBUSDT", "opportunity_id": "UO-B", "generation_id": "UG-B"},
            "lane": "MEDIUM",
            "expected_window": "~1-2D",
            "minimum_edge_pct": 4.0,
            "base_case_pct": 7.0,
            "primary_case_pct": 12.0,
            "stretch_case_pct": 18.0,
            "magnitude_candidates": ["NORMAL", "STRONG"],
            "evidence_quality": "MEDIUM",
            "continuation_capacity": {"state": "MIXED"},
            "provenance": {
                "decision_at": "2026-09-25T02:00:00Z",
                "feature_cutoff_at": "2026-09-25T01:59:59Z",
                "future_data_read": False,
                "outcome_source_read": False,
            },
            "authority": {"decision_authority": "NONE"},
        },
        {
            "model": MOD.F2_MODEL,
            "schema_version": "1.0.0",
            "mode": MOD.F2_MODE,
            "identity": {"signal_id": "BSP-C", "symbol": "CCCUSDT", "opportunity_id": "UO-C", "generation_id": "UG-C"},
            "lane": "SWING",
            "expected_window": "<=7D",
            "minimum_edge_pct": 4.0,
            "base_case_pct": 9.0,
            "primary_case_pct": 16.0,
            "stretch_case_pct": 24.0,
            "magnitude_candidates": ["NORMAL", "STRONG"],
            "evidence_quality": "MEDIUM",
            "continuation_capacity": {"state": "STRONG"},
            "provenance": {
                "decision_at": "2026-09-25T03:00:00Z",
                "feature_cutoff_at": "2026-09-25T02:59:59Z",
                "future_data_read": False,
                "outcome_source_read": False,
            },
            "authority": {"decision_authority": "NONE"},
        },
    ]
    write_jsonl(f2_root / "expected_move.jsonl", f2_rows)
    f2_sha = hashlib.sha256((f2_root / "expected_move.jsonl").read_bytes()).hexdigest()
    write_json(f2_root / "summary.json", {
        "model": MOD.F2_MODEL,
        "schema_version": "1.0.0",
        "mode": MOD.F2_MODE,
        "source_git_sha": "f2-sha",
        "source_f1_dataset_sha256": "f" * 64,
        "dataset_sha256": f2_sha,
        "source_row_count": len(f2_rows),
        "output_row_count": len(f2_rows),
        "decision_authority": "NONE",
        "future_data_read": False,
        "outcome_source_read": False,
    })
    write_json(f2_root / "precalibration_evaluation.json", {
        "prediction_regenerated_from_outcomes": False,
        "outcome_read_after_prediction_freeze": True,
        "calibration_change_allowed": False,
    })
    return now


def test_research_snapshot_is_maturity_aware_and_read_only():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        now = setup_sources(root)
        result = MOD.snapshot(root, now=now + timedelta(minutes=10))
        assert result["ui"]["status"] == "FRESH"
        assert result["ui"]["decision_authority"] == "NONE"
        assert result["ui"]["market_fetch"] is False
        assert result["a1"]["objective_bands_are_hard_gates"] is False
        assert result["a3"]["historically_calibrated"] is False
        assert result["predicted_vs_actual"]["summary"]["overlap_rows"] == 2
        rows = {row["signal_id"]: row for row in result["predicted_vs_actual"]["rows"]}
        assert rows["BSP-A"]["actual"]["mature_complete"] is True
        assert rows["BSP-A"]["actual"]["prediction_error_pp"] == 2.0
        assert rows["BSP-A"]["actual"]["base_hit"] is True
        assert rows["BSP-A"]["actual"]["primary_hit"] is True
        assert rows["BSP-A"]["actual"]["stretch_hit"] is False
        assert rows["BSP-B"]["actual"]["mature_complete"] is False
        assert rows["BSP-B"]["actual"]["prediction_error_pp"] is None
        assert rows["BSP-C"]["actual"]["available"] is False


def test_failed_last_refresh_marks_stale_but_preserves_readable_dataset():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        now = setup_sources(root, refresh_status="STALE_ERROR")
        result = MOD.snapshot(root, now=now + timedelta(minutes=5))
        assert result["ui"]["status"] == "STALE"
        assert result["a2"]["dataset_row_count"] == 2
        assert len(result["predicted_vs_actual"]["rows"]) == 3


def test_old_a2_marks_stale_without_fabricating_new_data():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        now = setup_sources(root)
        result = MOD.snapshot(root, now=now + timedelta(hours=4))
        assert result["ui"]["status"] == "STALE"
        assert result["ui"]["a2_age_seconds"] > MOD.MAX_A2_AGE_SECONDS


def test_a2_hash_mismatch_fails_closed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        now = setup_sources(root, tamper_a2=True)
        try:
            MOD.snapshot(root, now=now)
        except MOD.Unavailable as exc:
            assert str(exc) == "A2_FILE_HASH_MISMATCH"
        else:
            raise AssertionError("A2 hash mismatch must fail closed")


def test_future_tainted_f2_row_fails_closed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        now = setup_sources(root, f2_future=True)
        try:
            MOD.snapshot(root, now=now)
        except MOD.Unavailable as exc:
            assert str(exc) == "F2_ROW_FUTURE_READ_INVALID"
        else:
            raise AssertionError("future-tainted F2 row must fail closed")
