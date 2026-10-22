from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.capital_rotation_shadow_v1 import (
    build_shadow_snapshot,
    project_ui_files,
)


NOW = datetime(2026, 10, 6, 1, 0, tzinfo=UTC)


def _memory():
    return {
        "model": "SPOT_V4_BS_CAPITAL_ROTATION_V1",
        "snapshot_at": "2026-10-05T23:59:59Z",
        "rows": [
            {
                "symbol": "AAAUSDT",
                "active_at_snapshot": True,
                "latest_close": 1.0,
                "latest_close_source_at": "2026-10-05T23:59:59Z",
                "history": {
                    "return_30d_0": 30.0,
                    "periods_available": 4,
                    "trajectory_score": 90.0,
                },
                "relative_strength": {
                    "rs30_accel_score": 80.0,
                },
            }
        ],
    }


def _sector():
    return {
        "model": "SPOT_V4_CAPITAL_ROTATION_SECTOR_MAP_V1",
        "taxonomy_version": "TEST",
        "taxonomy_mode": "RETROSPECTIVE_STATIC",
        "taxonomy_declared_exhaustive": True,
        "taxonomy_exhaustive": True,
        "taxonomy_exhaustive_invalidated_by_unclassified": False,
        "taxonomy_coverage_state": "EXHAUSTIVE",
        "taxonomy_coverage_pct": 100.0,
        "promotion_eligible": True,
        "promotion_blocked_reason": None,
        "counts": {
            "classified_active_symbols": 1,
            "unclassified_active_symbols": 0,
        },
        "sectors": [
            {
                "sector_id": "L1_L2",
                "label": "L1/L2",
                "sector_state": "ROTATING",
                "sector_strength_score": 85.0,
                "sector_coverage": 1.0,
                "observed_member_count": 8,
                "leaders": ["LEADERUSDT"],
                "followers_activating": ["AAAUSDT"],
                "members": [
                    {
                        "symbol": "AAAUSDT",
                        "capital_gap_pct": 20.0,
                        "rs30_accel_raw": 5.0,
                        "move_consumed_pct": 42.0,
                    }
                ],
            }
        ],
        "unclassified_symbols": [],
    }


def _live():
    return {
        "model": "SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1",
        "rows": {
            "AAAUSDT": {
                "symbol": "AAAUSDT",
                "age_seconds": 30.0,
                "live_rs_score": 80.0,
                "rank_velocity_score": 90.0,
                "volume_acceleration_score": 85.0,
                "oi_impulse_score": 70.0,
                "immediate_buy_flow_score": 80.0,
                "structure_trigger_score": 85.0,
                "price_persistence_score": 75.0,
                "oi_reservoir_score": 70.0,
                "room_score": 90.0,
                "base_structure_score": 80.0,
                "base_type": "ROLE_REVERSAL_RETEST",
                "base_timestamp": "2026-10-06T00:59:00Z",
                "base_valid": True,
                "reaccumulation_state": "STRUCTURAL_BASE_CONFIRMED",
                "flow_present_factor": 1.0,
                "trigger_accepted": False,
                "leader_history": False,
                "penalties": [],
            }
        },
    }


def _qualification(status="WAIT_RETEST"):
    return {
        "model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1",
        "rows": [
            {
                "symbol": "AAAUSDT",
                "qualification_status": status,
                "reason_codes": ["TEST_QUALIFICATION"],
            }
        ],
    }


def _entry(action="WAIT_RETEST", actionable=False):
    return {
        "model": "SPOT_V4_SONAR_ENTRY_DECISION_V1",
        "rows": [
            {
                "symbol": "AAAUSDT",
                "action": action,
                "actionable_entry_shadow": actionable,
                "decision_id": "SD-test",
                "decision_lane": "FRESH",
                "entry_mode": "RETEST",
                "reason_codes": ["TEST_DECISION"],
            }
        ],
    }


def test_downstream_decision_is_display_only_and_cannot_change_rotation_score():
    wait = build_shadow_snapshot(
        memory_snapshot=_memory(),
        sector_map=_sector(),
        live_context=_live(),
        fast_qualification=_qualification(),
        entry_decision=_entry("WAIT_RETEST", False),
        evaluated_at=NOW,
    )
    entry = build_shadow_snapshot(
        memory_snapshot=_memory(),
        sector_map=_sector(),
        live_context=_live(),
        fast_qualification=_qualification("BREAKOUT_CONFIRMATION"),
        entry_decision=_entry("BREAKOUT_CONFIRMATION", True),
        evaluated_at=NOW,
    )

    a = wait["candidates"][0]
    b = entry["candidates"][0]
    assert a["scores"] == b["scores"]
    assert a["rotation_state"] == b["rotation_state"]
    assert a["downstream"]["action"] == "WAIT_RETEST"
    assert b["downstream"]["action"] == "BREAKOUT_CONFIRMATION"
    assert b["downstream"]["actionable_entry_shadow"] is True
    assert wait["authority"]["downstream_decision_is_display_only"] is True
    assert wait["authority"]["rotation_score_is_entry_authority"] is False
    assert a["move_consumed_pct"] == 42.0
    assert a["base_type"] == "ROLE_REVERSAL_RETEST"
    assert a["base_timestamp"] == "2026-10-06T00:59:00Z"
    assert a["base_valid"] is True
    assert a["reaccumulation_state"] == "STRUCTURAL_BASE_CONFIRMED"


def test_ui_projection_contains_all_required_read_models():
    snapshot = build_shadow_snapshot(
        memory_snapshot=_memory(),
        sector_map=_sector(),
        live_context=_live(),
        fast_qualification=_qualification(),
        entry_decision=_entry(),
        evaluated_at=NOW,
    )
    files = project_ui_files(snapshot)
    assert set(files) == {
        "latest.json",
        "sector_map.json",
        "candidates.json",
        "summary.json",
        "health.json",
    }
    assert files["summary.json"]["top_candidates"][0]["symbol"] == "AAAUSDT"
    assert files["sector_map.json"]["sectors"][0]["sector_id"] == "L1_L2"
    assert files["health.json"]["authority"]["decision_authority"] == "NONE"


def _load_shadow_runner_module():
    root = Path(__file__).resolve().parents[1]
    path = root / "scripts" / "spot_v4_capital_rotation_shadow_v1.py"
    spec = importlib.util.spec_from_file_location(
        "spot_v4_capital_rotation_shadow_runner_test",
        path,
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_forward_event_append_is_transition_only_and_idempotent(tmp_path):
    runner = _load_shadow_runner_module()
    first = build_shadow_snapshot(
        memory_snapshot=_memory(),
        sector_map=_sector(),
        live_context=_live(),
        fast_qualification=_qualification(),
        entry_decision=_entry("WAIT_RETEST", False),
        evaluated_at=NOW,
    )
    a = runner.append_transition_events(tmp_path, first)
    assert a["events_appended"] == 1

    b = runner.append_transition_events(tmp_path, first)
    assert b["events_appended"] == 0

    changed = build_shadow_snapshot(
        memory_snapshot=_memory(),
        sector_map=_sector(),
        live_context=_live(),
        fast_qualification=_qualification("BREAKOUT_CONFIRMATION"),
        entry_decision=_entry("BREAKOUT_CONFIRMATION", True),
        evaluated_at=datetime(2026, 10, 6, 1, 1, tzinfo=UTC),
    )
    c = runner.append_transition_events(tmp_path, changed)
    assert c["events_appended"] == 1

    lines = [
        json.loads(line)
        for line in (tmp_path / "events.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(lines) == 2
    assert lines[0]["event_reasons"] == ["FIRST_OBSERVED"]
    assert "DOWNSTREAM_CHANGED" in lines[1]["event_reasons"]
    assert lines[1]["downstream"]["action"] == "BREAKOUT_CONFIRMATION"
    assert lines[1]["decision_authority"] == "NONE"


def test_shadow_runner_defaults_to_runtime_t10_taxonomy():
    runner = _load_shadow_runner_module()
    args = runner.parser().parse_args([])
    assert args.taxonomy is None
    assert str(runner.FINAL_TAXONOMY_REL) == (
        "research/spot_v4_global_taxonomy_v2/t10/"
        "primary_breadth_taxonomy.json"
    )


def test_taxonomy_exhaustive_metadata_reaches_ui_projection():
    snapshot = build_shadow_snapshot(
        memory_snapshot=_memory(),
        sector_map=_sector(),
        live_context=_live(),
        fast_qualification=_qualification(),
        entry_decision=_entry(),
        evaluated_at=NOW,
    )
    assert snapshot["taxonomy_exhaustive"] is True
    assert snapshot["taxonomy_coverage_state"] == "EXHAUSTIVE"
    assert snapshot["promotion_eligible"] is True

    files = project_ui_files(snapshot)
    for name in ("summary.json", "sector_map.json", "health.json"):
        assert files[name]["taxonomy_exhaustive"] is True
        assert files[name]["taxonomy_coverage_state"] == "EXHAUSTIVE"
        assert files[name]["promotion_eligible"] is True


def test_d1_candidate_exposes_evidence_coverage_without_state_mutation():
    snapshot = build_shadow_snapshot(
        memory_snapshot=_memory(),
        sector_map=_sector(),
        live_context=_live(),
        evaluated_at=NOW,
    )
    row = next(item for item in snapshot["candidates"] if item["symbol"] == "AAAUSDT")

    assert row["rotation_evidence_coverage"] == row["rotation_components"]["component_coverage"]
    assert row["ignition_evidence_coverage"] == row["ignition_components"]["component_coverage"]
    assert isinstance(row["critical_evidence_flags"], list)
    assert row["evidence_coverage_contract"]["state_gate_applied"] is True


def test_d2_candidate_exports_ignition_ready_gate_contract():
    snapshot = build_shadow_snapshot(
        memory_snapshot=_memory(),
        sector_map=_sector(),
        live_context=_live(),
        evaluated_at=NOW,
    )
    row = next(item for item in snapshot["candidates"] if item["symbol"] == "AAAUSDT")

    assert row["ignition_ready_gate"]["required_trigger_accepted"] is True
    assert row["ignition_ready_gate"]["passed"] is (row["trigger_accepted"] is True)



def test_d3_candidate_exports_hyper_armed_evidence_gate_contract():
    snapshot = build_shadow_snapshot(
        memory_snapshot=_memory(),
        sector_map=_sector(),
        live_context=_live(),
        evaluated_at=NOW,
    )
    row = next(item for item in snapshot["candidates"] if item["symbol"] == "AAAUSDT")

    gate = row["hyper_armed_evidence_gate"]
    assert gate["min_ignition_evidence_coverage"] == 0.60
    assert gate["live_rs_required"] is True
    assert row["state_before_evidence_gate"] is not None


def test_capital_rotation_writer_lock_prevents_second_writer(tmp_path):
    import fcntl
    import stat

    runner = _load_shadow_runner_module()
    payload = {"evaluated_at": "2026-10-22T01:00:00Z", "candidates": []}
    result = runner.append_transition_events(tmp_path, payload)
    assert result["events_appended"] == 0
    lock_path = tmp_path / ".events-writer.lock"
    assert lock_path.is_file()
    assert stat.S_IMODE(lock_path.stat().st_mode) == 0o600
    before = (tmp_path / "state.json").read_bytes()
    with lock_path.open("r+b") as held:
        fcntl.flock(held.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(RuntimeError, match="CAPITAL_ROTATION_EVENT_WRITER_BUSY"):
            runner.append_transition_events(tmp_path, payload)
        fcntl.flock(held.fileno(), fcntl.LOCK_UN)
    assert (tmp_path / "state.json").read_bytes() == before
    assert runner.append_transition_events(tmp_path, payload)["events_appended"] == 0


def test_capital_rotation_writer_symlink_root_or_lock_fails_closed(tmp_path):
    runner = _load_shadow_runner_module()
    payload = {"evaluated_at": "2026-10-22T01:00:00Z", "candidates": []}
    actual = tmp_path / "actual"
    actual.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(actual, target_is_directory=True)
    with pytest.raises(ValueError, match="STATE_ROOT_SYMLINK_BLOCKED"):
        runner.append_transition_events(linked, payload)
    assert not (actual / "state.json").exists()
    (actual / ".events-writer.lock").symlink_to(tmp_path / "other")
    with pytest.raises(OSError):
        runner.append_transition_events(actual, payload)
    assert not (actual / "state.json").exists()
