from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_candidate_quality_mi_forward_shadow_v1.py"


def _load():
    spec = importlib.util.spec_from_file_location("spot_v4_candidate_quality_mi_forward_shadow_v1_testdep", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


M = _load()


def _ready(signal_id: str = "SIG-1") -> dict:
    return {
        "signal_id": signal_id,
        "symbol": "AAVEUSDT",
        "generation_id": "GEN-1",
        "trigger_at": "2026-08-26T00:00:00+00:00",
        "entry_reference": 100.0,
        "invalid_below": 98.0,
        "tp1": 104.0,
        "ex_ante_features": {
            "risk_pct": 2.0,
            "rr_tp1": 2.0,
            "ema13_hold_5m": 4,
            "ema13_hold_15m": 2,
            "local_chase_pct": 1.0,
            "local_chase_limit_pct": 2.0,
            "local_chase_headroom_pct": 1.0,
            "volume_accel": 1.8,
            "volume_accel_min": 1.5,
            "volume_accel_ratio_to_min": 1.2,
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "room_pct": None,
            "room_minimum_pct": 4.0,
            "room_headroom_pct": None,
            "open_room_no_active_resistance": True,
            "support_mature": True,
            "support_source": "SUPPORT_15M",
            "support_timeframe": "15m",
            "smc_direction_pass": True,
            "smc_structure_score": 2.0,
            "smc_execution_readiness_score": 3.0,
            "opposing_volume_contracting": True,
            "trigger_valid": True,
            "structure_valid": True,
        },
    }


def test_candidate_snapshot_is_exante_and_derives_q3_features():
    snapshot = M.build_candidate_snapshot(_ready(), observed_at=datetime(2026, 8, 26, 0, 1, tzinfo=UTC))
    q = snapshot["quality_features"]
    assert snapshot["execution_effect"] == "NONE"
    assert snapshot["ready_mutation"] == "NO"
    assert snapshot["market_fetch"] == "NO"
    assert snapshot["outcome_used_for_selection"] is False
    assert q["risk_pct"] == pytest.approx(2.0)
    assert q["reward_pct"] == pytest.approx(4.0)
    assert q["rr_tp1"] == pytest.approx(2.0)
    assert q["ema13_hold_max"] == 4
    assert q["chase_utilization"] == pytest.approx(0.5)
    assert q["volume_accel_ratio"] == pytest.approx(1.2)


def test_candidate_snapshot_rejects_outcome_evidence():
    row = _ready()
    row["outcome"] = "TP1_FIRST"
    with pytest.raises(ValueError, match="OUTCOME_EVIDENCE_PRESENT_AT_CANDIDATE_FREEZE"):
        M.build_candidate_snapshot(row, observed_at=datetime.now(UTC))


def test_mi_join_uses_exact_spot_signal_identity(tmp_path: Path):
    path = tmp_path / "mi.jsonl"
    rows = [
        {"consumer": "FUTURES", "canonical_record_id": "SIG-1", "mi_flow_state": "FLOW_WATCH"},
        {"consumer": "SPOT", "canonical_record_id": "SIG-X", "mi_flow_state": "FLOW_WATCH"},
        {"consumer": "SPOT", "canonical_record_id": "SIG-1", "mi_flow_state": "NO_SPECIAL_FLOW", "mi_available": True},
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    result = M.mi_by_signal(path, {"SIG-1"})
    assert set(result) == {"SIG-1"}
    assert result["SIG-1"]["consumer"] == "SPOT"
    assert result["SIG-1"]["mi_flow_state"] == "NO_SPECIAL_FLOW"


def test_run_once_freezes_candidate_then_adds_mi_and_outcome(tmp_path: Path):
    runtime = tmp_path / "runtime"
    paper = runtime / "paper"
    paper.mkdir(parents=True)
    (paper / "ready_feed.json").write_text(json.dumps([_ready()]), encoding="utf-8")

    frozen = paper / "frozen"
    settlements = paper / "settlements"
    frozen.mkdir()
    settlements.mkdir()

    (frozen / "P4F-X.json").write_text(
        json.dumps({"signal_id": "SIG-1", "snapshot_id": "P4F-X"}),
        encoding="utf-8",
    )
    (settlements / "P4F-X.json").write_text(
        json.dumps({
            "snapshot_id": "P4F-X",
            "finalized": True,
            "canonical_resolution": {"state": "TP1_FIRST", "event_at": "2026-08-26T01:00:00+00:00"},
        }),
        encoding="utf-8",
    )

    mi = tmp_path / "mi.jsonl"
    mi.write_text(
        json.dumps({
            "consumer": "SPOT",
            "canonical_record_id": "SIG-1",
            "annotation_id": "MIAB1-X",
            "mi_available": True,
            "mi_stale": False,
            "mi_flow_state": "FLOW_WATCH",
            "mi_continuation_score": 61.0,
            "execution_effect": "NONE",
            "promotion_effect": "NONE",
            "ready_mutation": "NO",
        }) + "\n",
        encoding="utf-8",
    )

    state = tmp_path / "state"
    summary = M.run_once(
        runtime_root=runtime,
        mi_annotations=mi,
        state_dir=state,
        observed_at=datetime(2026, 8, 26, 0, 2, tzinfo=UTC),
    )

    assert summary["candidate_snapshot_count"] == 1
    assert summary["mi_overlay_count"] == 1
    assert summary["outcome_overlay_count"] == 1
    assert summary["candidate_rejected"] == 0

    candidates = list((state / "candidates").glob("*.json"))
    overlays = list((state / "mi").glob("*.json"))
    outcomes = list((state / "outcomes").glob("*.json"))
    assert len(candidates) == len(overlays) == len(outcomes) == 1

    frozen_candidate = json.loads(candidates[0].read_text(encoding="utf-8"))
    assert "settlement" not in frozen_candidate
    assert frozen_candidate["quality_features"]["ema13_hold_max"] == 4


def test_immutable_collision_is_fail_closed(tmp_path: Path):
    path = tmp_path / "x.json"
    assert M.immutable_json(path, {"a": 1}) is True
    assert M.immutable_json(path, {"a": 1}) is False
    with pytest.raises(RuntimeError, match="IMMUTABLE_COLLISION"):
        M.immutable_json(path, {"a": 2})
