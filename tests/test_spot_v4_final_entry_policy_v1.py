from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import fcntl
import importlib.util
from pathlib import Path
import sys

import pytest

from screener_v33.spot_v4.final_entry_policy_research_v1 import (
    MODEL,
    build_entry_policy_registry,
    classify_entry_policy_changes,
)

NOW = datetime(2026, 9, 22, 6, 30, tzinfo=UTC)
ACT = NOW


def _generation(started=None, gen_anchor=100.0, thesis_anchor=95.0, origin=105.0):
    started = started or (NOW + timedelta(minutes=1))
    return {
        "generation_id": "UG-new",
        "generation_seq": 2,
        "parent_generation_id": "UG-old",
        "started_at": started.isoformat(),
        "origin_reference": origin,
        "generation_anchor_5m": {"price": gen_anchor, "timeframe": "5m", "label": "HL"},
        "thesis_anchor_15m": {"price": thesis_anchor, "timeframe": "15m", "label": "HL"},
        "generation_source": "SONAR_ACTIONABLE_CANONICAL_BRIDGE",
        "request_id": "SGR-S4",
        "sonar_decision_id": "SD-S4",
        "fast_strength_episode_id": "FSI-S4",
        "sonar_action": "DIRECT_ENTRY",
        "sonar_decision_at": started.isoformat(),
        "sonar_evaluated_at": started.isoformat(),
        "support_resistance_at_birth": {
            "policy": "SNR_STRUCTURAL_BUFFER_AT_GENERATION_BOUNDARY_V1",
            "available": True,
            "causal_boundary_verified": True,
            "nearest_support": {
                "bottom": 94.0,
                "top": 96.0,
                "timeframe": "15m",
                "zone_id": "15m:SUPPORT:test",
            },
            "structural_invalid_long": 93.5,
            "long_invalidation_buffer": 0.5,
        },
        "status": "ACTIVE_RESEARCH",
    }


def _row(
    lifecycle="GENERATION_ACTIVE_RESEARCH",
    generation=None,
    guard="CLEAR",
    disposition="GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE",
    thesis_alive=True,
    geometry=True,
):
    generation = _generation() if generation is None and lifecycle == "GENERATION_ACTIVE_RESEARCH" else generation
    return {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "schema_version": "1.0.0",
        "opportunity_id": "UO-A",
        "invalidation_research_id": "INV-A",
        "market_context_id": "MC-A",
        "symbol": "AAAUSDT",
        "side": "LONG",
        "source_class": "PURE_BS_ONLY",
        "sources": ["PURE_BS"],
        "evaluated_at": NOW.isoformat(),
        "entry_reference_observed": 105.1,
        "lifecycle_state": lifecycle,
        "generation_seq": generation.get("generation_seq", 2) if generation else 1,
        "generation": generation,
        "generation_alive": bool(generation),
        "thesis_alive": thesis_alive,
        "phase3_geometry_complete": geometry,
        "phase3_micro_guard_state": guard,
        "phase3_research_disposition": disposition,
        "anti_chase": {"state": "CLEAR", "canonical_threshold": False},
        "source_telemetry": {},
        "current_momentum_flow_guard": {
            "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
            "gate_pass": True,
            "state": "MOMENTUM_FLOW_HEALTHY",
            "closed_bar_only": True,
            "uses_oi_or_funding_as_hard_gate": False,
        },
        "current_execution_readiness": {
            "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
            "gate_pass": True,
            "state": "EXECUTION_READY_NORMAL_RETEST",
            "mode": "NORMAL_RETEST",
            "causal_boundary_verified": True,
            "latest_15m_low_label": "HL",
            "latest_5m_high_label": "HH",
            "latest_5m_low_label": "HL",
            "uses_flow_or_momentum_inputs": False,
        },
        "current_support_resistance_geometry": {
            "schema_version": "1.1.0",
            "available": True,
            "causal_boundary_verified": True,
            "inside_active_resistance": False,
            "nearest_resistance_room_pct": 8.0,
            "resistance_entry_gate": {
                "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
                "gate_pass": True,
                "state": "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT",
                "inside_active_resistance": False,
            },
        },
    }


def _state(row=None, observed=NOW):
    return {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "schema_version": "1.0.0",
        "evaluated_at": observed.isoformat(),
        "counts": {"opportunities": 1},
        "contexts": [row or _row()],
    }


def _build(row=None, prior=None, now=None, activation=ACT):
    return build_entry_policy_registry(
        generation_state=_state(row),
        prior_state=prior,
        evaluated_at=now or (NOW + timedelta(seconds=5)),
        activation_watermark=activation,
    )


def test_phase5_post_activation_clean_generation_is_entryable_research_only():
    state = _build()
    row = state["contexts"][0]
    assert state["model"] == MODEL
    assert row["entry_policy_status"] == "ENTRYABLE_RESEARCH_CANDIDATE"
    assert row["candidate_entry_reference"] == pytest.approx(105.0)
    assert row["candidate_invalidation"]["anchor"]["price"] == pytest.approx(100.0)
    assert row["candidate_invalidation"]["canonical_sl"] is False
    assert [item["timeframe"] for item in row["invalidation_candidates"]] == ["5m", "15m"]
    assert row["invalidation_candidates"][0]["provenance"] == "PHASE4_FROZEN_GENERATION_ANCHOR_5M"
    assert row["invalidation_candidates"][1]["provenance"] == "PHASE4_FROZEN_THESIS_ANCHOR_15M"
    assert row["support_resistance_geometry"]["structural_invalid_long"] == pytest.approx(93.5)
    assert row["entry_support_resistance_geometry"]["resistance_entry_gate"]["gate_pass"] is True
    assert row["entry_execution_readiness"]["state"] == "EXECUTION_READY_NORMAL_RETEST"
    assert row["entry_momentum_flow_guard"]["state"] == "MOMENTUM_FLOW_HEALTHY"
    assert row["generation_source"] == "SONAR_ACTIONABLE_CANONICAL_BRIDGE"
    assert row["sonar_request_id"] == "SGR-S4"
    assert row["sonar_decision_id"] == "SD-S4"
    assert row["fast_strength_episode_id"] == "FSI-S4"
    assert row["sonar_action"] == "DIRECT_ENTRY"
    assert row["sonar_lineage_decision_authority"] == "NONE"
    assert row["requires_final_qualification"] is True
    for key in (
        "entry_mutation", "ready_mutation", "paper_mutation", "telegram_mutation",
        "be_mutation", "live_order_change",
    ):
        assert state[key] is False


def test_phase5_pre_activation_generation_is_observation_only():
    old = _generation(started=ACT - timedelta(minutes=1))
    row = _build(_row(generation=old))["contexts"][0]
    assert row["entry_policy_status"] == "OBSERVE_PRE_ACTIVATION_GENERATION"
    assert row["candidate_entry_reference"] is None


def test_phase5_micro_invalidation_requires_retest_not_stop_widening():
    row = _row(guard="ELEVATED_MICRO", disposition="DEEPER_STRUCTURAL_ANCHOR_CANDIDATE")
    cur = _build(row)["contexts"][0]
    assert cur["entry_policy_status"] == "WAIT_RETEST"
    assert cur["candidate_invalidation"] is None
    assert "MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP" in cur["reason_codes"]


def test_phase5_active_generation_wait_retest_can_bridge_current_causal_admission():
    row = _row(disposition="WAIT_RETEST_CANDIDATE", guard="CLEAR")
    cur = _build(row)["contexts"][0]
    assert cur["entry_policy_status"] == "ENTRYABLE_RESEARCH_CANDIDATE"
    assert cur["candidate_entry_reference"] == pytest.approx(105.0)
    assert cur["entry_reference_observed"] == pytest.approx(105.1)
    assert cur["adaptive_current_admission_bridge"]["gate_pass"] is True
    assert cur["adaptive_current_admission_bridge"]["execution_mode"] == "NORMAL_RETEST"
    assert cur["adaptive_current_admission_bridge"]["current_price_reanchor"] is False
    assert "ADAPTIVE_CURRENT_ADMISSION_BRIDGE_PASS" in cur["reason_codes"]
    assert cur["requires_final_qualification"] is True


def test_phase5_wait_retest_bridge_requires_execution_readiness():
    row = _row(disposition="WAIT_RETEST_CANDIDATE", guard="CLEAR")
    row["current_execution_readiness"]["gate_pass"] = False
    row["current_execution_readiness"]["state"] = "WAIT_5M_RECLAIM_OR_HL"
    row["current_execution_readiness"]["mode"] = None
    cur = _build(row)["contexts"][0]
    assert cur["entry_policy_status"] == "WAIT_RETEST"
    assert cur["adaptive_current_admission_bridge"]["gate_pass"] is False
    assert "EXECUTION_READINESS_NOT_READY" in cur["adaptive_current_admission_bridge"]["failure_reasons"]


def test_phase5_wait_retest_bridge_requires_resistance_clearance():
    row = _row(disposition="WAIT_RETEST_CANDIDATE", guard="CLEAR")
    gate = row["current_support_resistance_geometry"]["resistance_entry_gate"]
    gate["gate_pass"] = False
    gate["state"] = "WAIT_INSIDE_ACTIVE_RESISTANCE"
    cur = _build(row)["contexts"][0]
    assert cur["entry_policy_status"] == "WAIT_RETEST"
    assert cur["adaptive_current_admission_bridge"]["gate_pass"] is False
    assert "ACTIVE_RESISTANCE_NOT_CLEARED" in cur["adaptive_current_admission_bridge"]["failure_reasons"]


def test_phase5_wait_retest_bridge_requires_closed_bar_momentum_flow_pass():
    row = _row(disposition="WAIT_RETEST_CANDIDATE", guard="CLEAR")
    row["current_momentum_flow_guard"]["gate_pass"] = False
    row["current_momentum_flow_guard"]["state"] = "WAIT_COOLING"
    cur = _build(row)["contexts"][0]
    assert cur["entry_policy_status"] == "WAIT_RETEST"
    assert cur["adaptive_current_admission_bridge"]["gate_pass"] is False
    assert "MOMENTUM_FLOW_NOT_READY" in cur["adaptive_current_admission_bridge"]["failure_reasons"]


def test_phase5_wait_retest_bridge_does_not_override_micro_guard():
    row = _row(disposition="WAIT_RETEST_CANDIDATE", guard="ELEVATED_MICRO")
    cur = _build(row)["contexts"][0]
    assert cur["entry_policy_status"] == "WAIT_RETEST"
    assert cur["candidate_entry_reference"] is None
    assert "MICRO_GUARD_NOT_CLEAR" in cur["adaptive_current_admission_bridge"]["failure_reasons"]


def test_phase5_wait_retest_without_generation_still_maps_phase4_wait():
    row = _row(lifecycle="WAIT_RETEST_CANDIDATE", generation=None, disposition="WAIT_RETEST_CANDIDATE")
    cur = _build(row)["contexts"][0]
    assert cur["entry_policy_status"] == "WAIT_RETEST"
    assert cur["candidate_entry_reference"] is None
    assert cur["adaptive_current_admission_bridge"] is None


def test_phase5_wait_retest_bridge_never_overrides_anti_chase():
    row = _row(disposition="WAIT_RETEST_CANDIDATE", guard="CLEAR")
    row["anti_chase"] = {"state": "CHASE_PREMIUM_WITHOUT_REBASE", "canonical_threshold": False}
    cur = _build(row)["contexts"][0]
    assert cur["entry_policy_status"] == "WAIT_REBASE"
    assert cur["candidate_entry_reference"] is None
    assert cur["adaptive_current_admission_bridge"]["gate_pass"] is True
    assert cur["reason_codes"] == ["ANTI_CHASE_REBASE_REQUIRED"]


@pytest.mark.parametrize("lifecycle,status", [
    ("WAIT_REQUALIFICATION", "WAIT_REQUALIFICATION"),
    ("WAIT_RETEST_CANDIDATE", "WAIT_RETEST"),
    ("WAIT_REBASE_CANDIDATE", "WAIT_REBASE"),
    ("THESIS_INVALIDATED_RESEARCH", "WAIT_THESIS_RESET"),
    ("WAIT_GEOMETRY", "WAIT_GEOMETRY"),
    ("WAIT_INTEGRITY", "WAIT_INTEGRITY"),
])
def test_phase5_maps_phase4_wait_states_without_entry(lifecycle, status):
    cur = _build(_row(lifecycle=lifecycle, generation=None))["contexts"][0]
    assert cur["entry_policy_status"] == status
    assert cur["candidate_entry_reference"] is None


def test_phase5_frozen_generation_geometry_drives_candidate_not_current_jitter():
    state = _build()
    cur = state["contexts"][0]
    assert cur["candidate_entry_reference"] == pytest.approx(105.0)
    assert cur["entry_reference_observed"] == pytest.approx(105.1)
    assert cur["generation_risk_pct"] == pytest.approx((105.0 - 100.0) / 105.0 * 100.0)


def test_phase5_stale_upstream_fails_closed():
    old = NOW - timedelta(hours=1)
    with pytest.raises(ValueError, match="PHASE5_UPSTREAM_STALE"):
        build_entry_policy_registry(
            generation_state=_state(_row(), observed=old),
            evaluated_at=NOW,
            activation_watermark=ACT,
        )


def test_phase5_model_mismatch_fails_closed():
    bad = _state()
    bad["model"] = "WRONG"
    with pytest.raises(ValueError, match="PHASE5_GENERATION_MODEL_MISMATCH"):
        build_entry_policy_registry(generation_state=bad, evaluated_at=NOW)


def test_phase5_event_semantics_ignore_reference_jitter():
    first = _build()
    assert classify_entry_policy_changes(None, first)[0]["event"] == "ENTRY_POLICY_INITIALIZED"
    second = deepcopy(first)
    second["contexts"][0]["entry_reference_observed"] = 105.2
    second["evaluated_at"] = (NOW + timedelta(minutes=5)).isoformat()
    assert classify_entry_policy_changes(first, second) == []
    second["contexts"][0]["entry_policy_status"] = "WAIT_RETEST"
    second["contexts"][0]["reason_codes"] = ["TEST"]
    changed = classify_entry_policy_changes(first, second)
    assert changed[0]["event"] == "ENTRY_POLICY_STATE_CHANGED"


def _load_runner_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_final_entry_policy_v1.py"
    spec = importlib.util.spec_from_file_location("phase5_runner_lock_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_phase5_runner_serializes_state_writers(tmp_path):
    runner = _load_runner_module()
    with runner._exclusive_state_lock(tmp_path):
        lock_path = tmp_path / ".runner.lock"
        with lock_path.open("a+", encoding="utf-8") as second:
            with pytest.raises(BlockingIOError):
                fcntl.flock(second.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
