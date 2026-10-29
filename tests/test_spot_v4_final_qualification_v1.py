from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import fcntl
import importlib.util
from pathlib import Path
import sys

import pytest

from screener_v33.spot_v4.final_qualification_research_v1 import (
    MODEL,
    build_qualification_registry,
    classify_qualification_changes,
)

NOW = datetime(2026, 9, 22, 7, 0, tzinfo=UTC)
ACT = NOW


def _entry_row(status="ENTRYABLE_RESEARCH_CANDIDATE", started=None):
    return {
        "model": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1",
        "entry_policy_id": "EP-A",
        "opportunity_id": "UO-A",
        "generation_id": "UG-A",
        "generation_seq": 1,
        "generation_started_at": (started or (ACT + timedelta(minutes=1))).isoformat(),
        "generation_source": "SONAR_ACTIONABLE_CANONICAL_BRIDGE",
        "sonar_request_id": "SGR-S4",
        "sonar_decision_id": "SD-S4",
        "fast_strength_episode_id": "FSI-S4",
        "sonar_action": "DIRECT_ENTRY",
        "sonar_decision_at": (started or (ACT + timedelta(minutes=1))).isoformat(),
        "sonar_evaluated_at": (started or (ACT + timedelta(minutes=1))).isoformat(),
        "sonar_lineage_decision_authority": "NONE",
        "market_context_id": "MC-A",
        "symbol": "AAAUSDT",
        "side": "LONG",
        "entry_policy_status": status,
        "candidate_entry_reference": 100.0,
        "entry_reference_observed": 100.0,
        "entry_drift_pct_from_origin": 0.0,
        "candidate_invalidation": {
            "scope": "GENERATION",
            "timeframe": "5m",
            "anchor": {"price": 98.0, "timeframe": "5m"},
            "causal_boundary_verified": True,
        },
        "thesis_invalidation_reference": {
            "scope": "THESIS",
            "timeframe": "15m",
            "anchor": {"price": 95.0, "timeframe": "15m"},
            "causal_boundary_verified": True,
        },
        "invalidation_candidates": [
            {
                "scope": "GENERATION",
                "timeframe": "5m",
                "anchor": {"price": 98.0, "timeframe": "5m"},
                "provenance": "TEST_GENERATION_5M",
                "causal_boundary_verified": True,
            },
            {
                "scope": "THESIS",
                "timeframe": "15m",
                "anchor": {"price": 95.0, "timeframe": "15m"},
                "provenance": "TEST_THESIS_15M",
                "causal_boundary_verified": True,
            },
        ],
        "generation_risk_pct": 2.0,
        "entry_momentum_flow_guard": {
            "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
            "gate_pass": True,
            "state": "MOMENTUM_FLOW_HEALTHY",
            "closed_bar_only": True,
            "uses_oi_or_funding_as_hard_gate": False,
        },
        "entry_execution_readiness": {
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
        "anti_chase": {"state": "CLEAR"},
        "source_telemetry": {},
        "evaluated_at": (NOW + timedelta(minutes=1)).isoformat(),
    }


def _entry_state(row=None):
    return {
        "model": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1",
        "schema_version": "1.0.0",
        "evaluated_at": (NOW + timedelta(minutes=1)).isoformat(),
        "contexts": [row or _entry_row()],
    }


def _market_row():
    return {
        "opportunity_id": "UO-A",
        "market_context_id": "MC-A",
        "symbol": "AAAUSDT",
        "context_complete": True,
        "causal_boundary_verified": True,
        "coin_context": {"from_1h_high_pct": -5.0, "from_4h_high_pct": -8.0},
        "relative_strength": {"relative_strength_1h_state": "OUTPERFORMING"},
        "btc": {"btc_stress_state": "NEUTRAL"},
    }


def _market_state(row=None):
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "evaluated_at": (NOW + timedelta(minutes=1)).isoformat(),
        "contexts": [row or _market_row()],
    }


def _evidence(**updates):
    row = {
        "opportunity_id": "UO-A",
        "generation_id": "UG-A",
        "market_context_id": "MC-A",
        "entry_policy_id": "EP-A",
        "symbol": "AAAUSDT",
        "side": "LONG",
        "evidence_as_of": (NOW + timedelta(minutes=1)).isoformat(),
        "causal_identity_verified": True,
        "lane": "FAST",
        "strategy_id": "MOMENTUM",
        "profile_id": "FAST_EXPLOSIVE",
        "market_context_compatible": True,
        "room_pct": 6.0,
        "risk_max_pct": 3.0,
    }
    row.update(updates)
    if str(row.get("lane") or "").upper() == "SWING" and "swing_bias_regime" not in updates:
        row["swing_bias_regime"] = {
            "role": "BIAS", "gate_pass": True, "status": "PASS",
            "mode": "REVERSAL_OR_TRANSITION_REGIME_ALLOWED",
            "trend_reinforcement": False,
            "adverse_continuation_active": False,
            "timeframe": "1w",
        }
    if "risk_max_pct" not in updates:
        row["risk_max_pct"] = {
            "FAST": 3.0,
            "MEDIUM": 3.5,
            "SWING": 5.0,
        }.get(str(row.get("lane") or "").upper(), 3.0)
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1",
        "schema_version": "1.0.0",
        "contexts": [row],
    }


def _native_invalidation_candidate(timeframe: str, price: float):
    return {
        "scope": "NATIVE_HTF_STRUCTURE",
        "timeframe": timeframe,
        "anchor": {
            "price": price,
            "timeframe": timeframe,
            "label": f"{timeframe.upper()}_THESIS_BUFFERED_INVALIDATION",
            "confirmed_at": "2026-09-22T06:30:00Z",
        },
        "canonical_sl": False,
        "stop_widening": "FORBIDDEN",
        "provenance": "TEST_NATIVE_HTF_STRUCTURE",
        "causal_boundary_verified": True,
    }


def _liq(**updates):
    row = {
        "observed_at": (NOW + timedelta(minutes=1)).isoformat(),
        "exchange_status": "TRADING",
        "is_spot_trading_allowed": True,
        "bid_price": 100.0,
        "ask_price": 100.1,
        "bid_qty": 1000.0,
        "ask_qty": 1000.0,
        "quote_volume_24h": 1_000_000.0,
    }
    row.update(updates)
    return {"AAAUSDT": row}


def _build(*, entry=None, market=None, evidence="default", liq="default", owner=None, activation=ACT, prior=None, now=None):
    return build_qualification_registry(
        entry_policy_state=_entry_state(entry),
        market_context_state=_market_state(market) if market is not False else {
            "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1", "contexts": []
        },
        qualification_evidence_state=_evidence() if evidence == "default" else evidence,
        liquidity_by_symbol=_liq() if liq == "default" else liq,
        owner_state=owner or {},
        prior_state=prior,
        activation_watermark=activation,
        evaluated_at=now or (NOW + timedelta(minutes=2)),
    )


def test_phase6_clean_exact_identity_candidate_qualifies_research_only():
    state = _build()
    row = state["contexts"][0]
    assert state["model"] == MODEL
    assert row["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert row["qualification_pass"] is True
    assert row["requires_phase7_target_exit"] is True
    assert row["ready_mutation"] is False
    assert row["targets_exit_deferred_to_phase7"] is True
    assert row["canonical_ready_deferred_to_phase8"] is True
    assert row["lane"] == "FAST"
    assert row["candidate_invalidation"]["timeframe"] == "5m"
    assert row["candidate_invalidation"]["anchor"]["price"] == pytest.approx(98.0)
    assert row["selected_structural_risk_pct"] == pytest.approx(2.0)
    assert row["invalidation_selection"]["policy_id"] == "LANE_AWARE_STRUCTURAL_INVALIDATION_V1"
    assert row["strategy_id"] is None
    assert row["profile_id"] is None
    assert row["lane_evidence_used_for_decision"] is True
    assert row["research_annotations"]["strategy_profile"]["lane_used_for_decision"] is True
    assert row["generation_source"] == "SONAR_ACTIONABLE_CANONICAL_BRIDGE"
    assert row["sonar_request_id"] == "SGR-S4"
    assert row["sonar_decision_id"] == "SD-S4"
    assert row["fast_strength_episode_id"] == "FSI-S4"
    assert row["sonar_action"] == "DIRECT_ENTRY"
    assert row["sonar_lineage_decision_authority"] == "NONE"
    assert row["sonar_lineage_used_for_qualification"] is False


def test_phase6_pre_activation_candidate_is_observation_only():
    row = _entry_row(started=ACT - timedelta(seconds=1))
    cur = _build(entry=row)["contexts"][0]
    assert cur["qualification_status"] == "OBSERVE_PRE_ACTIVATION_ENTRY_CANDIDATE"


def test_phase6_non_entryable_phase5_state_waits():
    cur = _build(entry=_entry_row(status="WAIT_RETEST"))["contexts"][0]
    assert cur["qualification_status"] == "WAIT_ENTRY_POLICY"


def test_phase6_market_context_missing_waits():
    cur = _build(market=False)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_MARKET_CONTEXT"


def test_phase6_market_context_identity_mismatch_waits():
    m = _market_row()
    m["market_context_id"] = "MC-WRONG"
    cur = _build(market=m)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_MARKET_CONTEXT"


def test_phase6_missing_lane_evidence_waits_fail_closed():
    cur = _build(evidence=None)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_LANE_EVIDENCE"
    assert cur["research_dependency_used_for_decision"] is False
    assert cur["lane_evidence_used_for_decision"] is False
    assert cur["research_annotations"]["strategy_profile"]["status"] == "ABSENT"
    assert cur["symbol_only_strategy_join"] is False


def test_phase6_wrong_generation_lane_evidence_is_not_symbol_joined_and_waits():
    cur = _build(evidence=_evidence(generation_id="UG-WRONG"))["contexts"][0]
    assert cur["qualification_status"] == "WAIT_LANE_EVIDENCE"
    assert cur["research_annotations"]["strategy_profile"]["status"] == "ABSENT"
    assert cur["symbol_only_strategy_join"] is False


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("market_context_id", "MC-OLD"),
        ("entry_policy_id", "EP-OLD"),
        ("symbol", "OTHERUSDT"),
        ("side", "SHORT"),
    ],
)
def test_phase6_lane_evidence_exact_handoff_binding_mismatch_waits(field, value):
    cur = _build(evidence=_evidence(**{field: value}))["contexts"][0]

    assert cur["qualification_status"] == "WAIT_LANE_EVIDENCE"
    assert cur["reason_codes"] == ["CANONICAL_LANE_EVIDENCE_EXACT_BINDING_MISMATCH"]
    assert cur["lane_evidence_binding_mismatches"] == [field]
    assert cur["lane_evidence_used_for_decision"] is False


def test_phase6_frozen_lane_source_context_may_be_older_when_current_envelope_is_exact():
    cur = _build(
        evidence=_evidence(
            market_context_id="MC-A",
            identity_source_market_context_id="MC-ORIGINAL",
        )
    )["contexts"][0]

    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["lane"] == "FAST"
    assert cur["lane_evidence_used_for_decision"] is True
    assert cur["lane_evidence_binding_mismatches"] == []


def test_phase6_stale_lane_evidence_waits_fail_closed():
    ev = _evidence(evidence_as_of=(NOW - timedelta(hours=1)).isoformat())
    cur = _build(evidence=ev)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_LANE_EVIDENCE"
    assert cur["research_annotations"]["strategy_profile"]["status"] == "IGNORED_STALE"


def test_phase6_future_lane_evidence_waits_fail_closed():
    ev = _evidence(evidence_as_of=(NOW + timedelta(hours=1)).isoformat())
    cur = _build(evidence=ev)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_LANE_EVIDENCE"
    assert cur["research_annotations"]["strategy_profile"]["status"] == "IGNORED_FUTURE"


def test_phase6_no_reviewable_lane_is_requalification_wait_not_integrity_fault():
    ev = _evidence(
        causal_identity_verified=False,
        evidence_status="WAIT_STRATEGY_PROFILE",
        reason_codes=["NO_REVIEWABLE_MATCH"],
        lane=None,
        strategy_id=None,
        profile_id="NO_EDGE_UNCLASSIFIED",
    )
    cur = _build(evidence=ev)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_LANE_EVIDENCE"
    assert cur["reason_codes"] == ["CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE"]
    annotation = cur["research_annotations"]["strategy_profile"]
    assert annotation["status"] == "WAIT_REVIEWABLE_LANE"
    assert annotation["source_evidence_status"] == "WAIT_STRATEGY_PROFILE"
    assert annotation["source_reason_codes"] == ["NO_REVIEWABLE_MATCH"]
    assert cur["lane_evidence_used_for_decision"] is False
    assert cur["ready_mutation"] is False


def test_phase6_unverified_integrity_evidence_remains_hard_wait_reason():
    ev = _evidence(
        causal_identity_verified=False,
        evidence_status="WAIT_INTEGRITY",
        reason_codes=["FROZEN_IDENTITY_BINDING_MISMATCH"],
        lane=None,
    )
    cur = _build(evidence=ev)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_LANE_EVIDENCE"
    assert cur["reason_codes"] == ["CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED"]
    assert cur["research_annotations"]["strategy_profile"]["status"] == "IGNORED_UNVERIFIED"


def test_phase6_missing_room_research_does_not_block():
    m = _market_row()
    m["coin_context"]["from_4h_high_pct"] = None
    cur = _build(market=m)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["room_evidence"]["used_for_decision"] is False
    assert cur["room_evidence"]["room_pct"] is None


def test_phase6_sub_four_percent_room_proxy_is_annotation_only():
    m = _market_row()
    m["coin_context"]["from_4h_high_pct"] = -3.9
    cur = _build(market=m)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["room_evidence"]["room_pct"] == pytest.approx(3.9)
    assert cur["room_evidence"]["used_for_decision"] is False


def test_phase6_research_lane_risk_cap_does_not_block():
    cur = _build(evidence=_evidence(risk_max_pct=1.5))["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["risk_policy"]["research_lane_cap_used"] is False


def test_phase6_owner_conflict_waits():
    owner = {"AAAUSDT": {"state": "V4_POSITION_ACTIVE_SHADOW", "generation_id": "SG-X"}}
    cur = _build(owner=owner)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_OWNER_CONFLICT"


def test_phase6_missing_liquidity_waits():
    cur = _build(liq={})["contexts"][0]
    assert cur["qualification_status"] == "WAIT_LIQUIDITY"


def test_phase6_non_trading_symbol_rejects_current_candidate_only():
    cur = _build(liq=_liq(exchange_status="BREAK"))["contexts"][0]
    assert cur["qualification_status"] == "REJECT_RESEARCH_CANDIDATE"
    assert cur["opportunity_mutation"] is False


def test_phase6_active_generation_drift_at_rebase_threshold_waits():
    row = _entry_row()
    row["entry_reference_observed"] = 103.0
    row["entry_drift_pct_from_origin"] = 3.0
    row["anti_chase"] = {"state": "NOT_EVALUATED"}
    cur = _build(entry=row)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_ANTI_CHASE"
    assert cur["reason_codes"] == ["EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED"]
    assert cur["execution_anti_chase_gate"]["gate_pass"] is False
    assert cur["execution_anti_chase_gate"]["threshold_pct"] == pytest.approx(3.0)


def test_phase6_active_generation_drift_below_threshold_remains_eligible():
    row = _entry_row()
    row["entry_reference_observed"] = 102.99
    row["entry_drift_pct_from_origin"] = 2.99
    row["anti_chase"] = {"state": "NOT_EVALUATED"}
    cur = _build(entry=row)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["execution_anti_chase_gate"]["gate_pass"] is True


def test_phase6_missing_active_generation_drift_evidence_fails_closed():
    row = _entry_row()
    row["entry_reference_observed"] = None
    row["entry_drift_pct_from_origin"] = None
    cur = _build(entry=row)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_ANTI_CHASE"
    assert cur["reason_codes"] == ["EXECUTION_ENTRY_DRIFT_EVIDENCE_MISSING"]


def test_phase6_anti_chase_block_waits():
    row = _entry_row()
    row["anti_chase"] = {"state": "CHASE_PREMIUM_WITHOUT_REBASE"}
    cur = _build(entry=row)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_ANTI_CHASE"


def test_phase6_event_semantics_ignore_liquidity_jitter_but_capture_state_change():
    first = _build()
    assert classify_qualification_changes(None, first)[0]["event"] == "FINAL_QUALIFICATION_INITIALIZED"
    second = deepcopy(first)
    second["contexts"][0]["liquidity"]["bid_price"] = 99.99
    second["contexts"][0]["liquidity"]["ask_price"] = 100.11
    second["evaluated_at"] = (NOW + timedelta(minutes=7)).isoformat()
    assert classify_qualification_changes(first, second) == []
    second["contexts"][0]["qualification_status"] = "WAIT_ROOM"
    second["contexts"][0]["reason_codes"] = ["TEST"]
    changed = classify_qualification_changes(first, second)
    assert changed[0]["event"] == "FINAL_QUALIFICATION_STATE_CHANGED"


def test_phase6_stale_phase5_upstream_fails_closed():
    state = _entry_state()
    state["evaluated_at"] = (NOW - timedelta(hours=1)).isoformat()
    with pytest.raises(ValueError, match="PHASE6_UPSTREAM_STALE"):
        build_qualification_registry(
            entry_policy_state=state,
            market_context_state=_market_state(),
            evaluated_at=NOW,
            activation_watermark=ACT,
        )


def _load_runner_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_final_qualification_v1.py"
    spec = importlib.util.spec_from_file_location("phase6_runner_lock_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_phase6_runner_serializes_state_writers(tmp_path):
    runner = _load_runner_module()
    with runner._exclusive_state_lock(tmp_path):
        lock_path = tmp_path / ".runner.lock"
        with lock_path.open("a+", encoding="utf-8") as second:
            with pytest.raises(BlockingIOError):
                fcntl.flock(second.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def test_phase6_runner_default_state_root_isolated_from_legacy():
    runner = _load_runner_module()
    assert runner.DEFAULT_STATE_ROOT.name == "spot_v4_unified_final_qualification_v1"
    assert runner.DEFAULT_STATE_ROOT.name != "spot_v4_final_qualification_v1"


def test_phase6_scheduler_hook_uses_existing_runner_and_isolated_state_root():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_strategy_matrix_shadow_v1.py"
    text = path.read_text(encoding="utf-8")
    assert 'script = _s8_unified_code_app(app_root) / "scripts" / "spot_v4_final_qualification_v1.py"' in text
    assert 'state_root = app_root / "research" / "spot_v4_unified_final_qualification_v1"' in text
    assert 'script = app_root / "app" / "scripts" / "spot_v4_unified_final_qualification_v1.py"' not in text


def test_phase6_lane_promotion_requires_exact_lane_evidence():
    with_lane = _build()
    without_lane = _build(evidence=None)
    assert with_lane["contexts"][0]["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert without_lane["contexts"][0]["qualification_status"] == "WAIT_LANE_EVIDENCE"
    changed = classify_qualification_changes(without_lane, with_lane)
    assert len(changed) == 1
    annotation = with_lane["contexts"][0]["research_annotations"]["strategy_profile"]
    assert annotation["status"] == "AVAILABLE_EXACT_IDENTITY"
    assert annotation["used_for_decision"] is False
    assert annotation["lane_used_for_decision"] is True


def test_phase6_resolved_lane_does_not_require_strategy_or_profile_annotation():
    cur = _build(
        evidence=_evidence(
            lane="FAST",
            strategy_id=None,
            profile_id=None,
        )
    )["contexts"][0]

    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["lane"] == "FAST"
    assert cur["strategy_id"] is None
    assert cur["profile_id"] is None
    assert cur["lane_evidence_used_for_decision"] is True
    annotation = cur["research_annotations"]["strategy_profile"]
    assert annotation["status"] == "AVAILABLE_EXACT_IDENTITY"
    assert annotation["lane"] == "FAST"
    assert annotation["strategy_id"] is None
    assert annotation["profile_id"] is None
    assert annotation["used_for_decision"] is False


def test_phase6_medium_separates_15m_execution_from_1h_thesis_invalidation() -> None:
    entry = _entry_row()
    entry["candidate_invalidation"]["anchor"]["price"] = 99.0
    entry["thesis_invalidation_reference"]["anchor"]["price"] = 98.0
    entry["invalidation_candidates"][0]["anchor"]["price"] = 99.0
    entry["invalidation_candidates"][1]["anchor"]["price"] = 98.0
    entry["generation_risk_pct"] = 1.0
    evidence = _evidence(
        lane="MEDIUM",
        lane_native_invalidation_candidates=[
            _native_invalidation_candidate("1h", 97.0),
            _native_invalidation_candidate("4h", 96.0),
        ],
    )
    cur = _build(entry=entry, evidence=evidence)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["candidate_invalidation"] == cur["execution_invalidation"]
    assert cur["execution_invalidation"]["scope"] == "EXECUTION"
    assert cur["execution_invalidation"]["source_scope"] == "THESIS"
    assert cur["execution_invalidation"]["timeframe"] == "15m"
    assert cur["execution_invalidation"]["anchor"]["price"] == pytest.approx(98.0)
    assert cur["thesis_invalidation"]["scope"] == "THESIS"
    assert cur["thesis_invalidation"]["source_scope"] == "NATIVE_HTF_STRUCTURE"
    assert cur["thesis_invalidation"]["timeframe"] == "1h"
    assert cur["thesis_invalidation"]["anchor"]["price"] == pytest.approx(97.0)
    assert cur["selected_structural_risk_pct"] == pytest.approx(2.0)
    assert cur["thesis_structural_risk_pct"] == pytest.approx(3.0)
    assert cur["invalidation_selection"]["allowed_structural_timeframes"] == ["15m", "5m"]
    assert cur["thesis_invalidation_selection"]["thesis_timeframes"] == ["1h", "4h"]
    assert cur["thesis_invalidation_selection"]["automatic_stop_widening"] is False


def test_phase6_medium_thesis_too_far_waits_better_entry_without_widening_execution_stop() -> None:
    entry = _entry_row()
    entry["candidate_invalidation"]["anchor"]["price"] = 99.0
    entry["thesis_invalidation_reference"]["anchor"]["price"] = 98.0
    entry["invalidation_candidates"][0]["anchor"]["price"] = 99.0
    entry["invalidation_candidates"][1]["anchor"]["price"] = 98.0
    entry["generation_risk_pct"] = 1.0
    evidence = _evidence(
        lane="MEDIUM",
        risk_max_pct=3.5,
        lane_native_invalidation_candidates=[
            _native_invalidation_candidate("1h", 94.0),
            _native_invalidation_candidate("4h", 92.0),
        ],
    )
    cur = _build(entry=entry, evidence=evidence)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_BETTER_ENTRY"
    assert cur["qualification_pass"] is False
    assert cur["execution_invalidation"]["timeframe"] == "15m"
    assert cur["execution_invalidation"]["anchor"]["price"] == pytest.approx(98.0)
    assert cur["candidate_invalidation"] == cur["execution_invalidation"]
    assert cur["thesis_invalidation"]["timeframe"] == "1h"
    assert cur["thesis_invalidation"]["anchor"]["price"] == pytest.approx(94.0)
    assert cur["thesis_structural_risk_pct"] == pytest.approx(6.0)
    assert cur["thesis_invalidation_selection"]["status"] == "WAIT_BETTER_ENTRY"
    assert cur["thesis_invalidation_selection"]["economic_stop_mutation"] is False
    assert cur["risk_policy"]["risk_max_pct"] == pytest.approx(3.5)
    assert cur["risk_policy"]["stop_widening"] == "FORBIDDEN"
    assert cur["reason_codes"] == ["THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP"]


def test_phase6_swing_without_4h_or_d1_thesis_anchor_waits_fail_closed() -> None:
    cur = _build(evidence=_evidence(lane="SWING"))["contexts"][0]
    assert cur["qualification_status"] == "WAIT_THESIS_INVALIDATION"
    assert cur["qualification_pass"] is False
    assert cur["execution_invalidation"]["timeframe"] == "15m"
    assert cur["candidate_invalidation"] == cur["execution_invalidation"]
    assert cur["thesis_invalidation"] is None
    assert cur["reason_codes"] == ["LANE_NATIVE_THESIS_INVALIDATION_EVIDENCE_MISSING"]
    assert cur["thesis_invalidation_selection"]["thesis_timeframes"] == ["4h", "1d"]
    assert cur["thesis_invalidation_selection"]["fail_closed"] is True


def test_phase6_swing_selects_1h_execution_and_4h_thesis_when_supplied() -> None:
    entry = _entry_row()
    entry["invalidation_candidates"].append({
        "scope": "EXECUTION_STRUCTURE",
        "timeframe": "1h",
        "anchor": {"price": 98.0, "timeframe": "1h"},
        "provenance": "TEST_EXECUTION_1H",
        "causal_boundary_verified": True,
    })
    evidence = _evidence(
        lane="SWING",
        lane_native_invalidation_candidates=[
            _native_invalidation_candidate("4h", 95.0),
            _native_invalidation_candidate("1d", 90.0),
        ],
    )
    cur = _build(entry=entry, evidence=evidence)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["execution_invalidation"]["timeframe"] == "1h"
    assert cur["execution_invalidation"]["anchor"]["price"] == pytest.approx(98.0)
    assert cur["thesis_invalidation"]["timeframe"] == "4h"
    assert cur["thesis_invalidation"]["anchor"]["price"] == pytest.approx(95.0)
    assert cur["selected_structural_risk_pct"] == pytest.approx(2.0)
    assert cur["thesis_structural_risk_pct"] == pytest.approx(5.0)
    assert cur["invalidation_selection"]["selected_provenance"] == "TEST_EXECUTION_1H"
    assert cur["thesis_invalidation_selection"]["selected_provenance"] == "TEST_NATIVE_HTF_STRUCTURE"


def _with_support_geometry(entry: dict, *, bottom: float, top: float, structural: float, timeframe: str = "15m") -> dict:
    row = deepcopy(entry)
    row["support_resistance_geometry"] = {
        "schema_version": "1.0.0",
        "policy": "SNR_STRUCTURAL_BUFFER_AT_GENERATION_BOUNDARY_V1",
        "available": True,
        "causal_boundary_verified": True,
        "nearest_support": {
            "bottom": bottom,
            "top": top,
            "base_price": (bottom + top) / 2.0,
            "timeframe": timeframe,
            "zone_id": f"{timeframe}:SUPPORT:fixture",
            "origin_at": "2026-09-22T06:00:00Z",
            "available_at": "2026-09-22T06:15:00Z",
        },
        "structural_invalid_long": structural,
        "long_invalidation_buffer": bottom - structural,
    }
    return row


def test_s3_medium_stop_inside_support_reselects_existing_buffered_structural_invalid() -> None:
    entry = _entry_row()
    entry["candidate_entry_reference"] = 0.5629
    entry["candidate_invalidation"] = {
        "scope": "GENERATION",
        "timeframe": "5m",
        "anchor": {"price": 0.5590, "timeframe": "5m"},
        "causal_boundary_verified": True,
    }
    entry["thesis_invalidation_reference"] = {
        "scope": "THESIS",
        "timeframe": "15m",
        "anchor": {"price": 0.5570, "timeframe": "15m"},
        "causal_boundary_verified": True,
    }
    entry["invalidation_candidates"] = [
        entry["candidate_invalidation"],
        {
            **entry["thesis_invalidation_reference"],
            "provenance": "TEST_THESIS_15M",
        },
    ]
    entry["generation_risk_pct"] = (0.5629 - 0.5590) / 0.5629 * 100.0
    entry = _with_support_geometry(
        entry,
        bottom=0.55489,
        top=0.56438,
        structural=0.54956,
        timeframe="15m",
    )
    evidence = _evidence(
        lane="MEDIUM",
        lane_native_invalidation_candidates=[
            _native_invalidation_candidate("1h", 0.5450),
            _native_invalidation_candidate("4h", 0.5400),
        ],
    )
    cur = _build(entry=entry, evidence=evidence)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["candidate_invalidation"]["anchor"]["price"] == pytest.approx(0.54956)
    assert cur["candidate_invalidation"]["timeframe"] == "15m"
    assert cur["invalidation_selection"]["support_safe_reselection"] is True
    assert cur["invalidation_selection"]["support_safe_status"] == "RESELECTED_TO_BUFFERED_STRUCTURAL_BOUNDARY"
    assert cur["invalidation_selection"]["original_selected_price"] == pytest.approx(0.5570)
    assert cur["selected_structural_risk_pct"] == pytest.approx(
        (0.5629 - 0.54956) / 0.5629 * 100.0
    )


def test_s4_swing_execution_can_reselect_to_15m_support_while_4h_thesis_stays_separate() -> None:
    entry = _entry_row()
    entry["candidate_entry_reference"] = 0.5629
    entry["candidate_invalidation"] = {
        "scope": "GENERATION",
        "timeframe": "5m",
        "anchor": {"price": 0.5590, "timeframe": "5m"},
        "causal_boundary_verified": True,
    }
    entry["thesis_invalidation_reference"] = {
        "scope": "THESIS",
        "timeframe": "15m",
        "anchor": {"price": 0.5570, "timeframe": "15m"},
        "causal_boundary_verified": True,
    }
    entry["invalidation_candidates"] = [
        entry["candidate_invalidation"],
        entry["thesis_invalidation_reference"],
        {
            "scope": "THESIS",
            "timeframe": "1h",
            "anchor": {"price": 0.5570, "timeframe": "1h"},
            "provenance": "TEST_SWING_1H_MICRO_EQUIVALENT",
            "causal_boundary_verified": True,
        },
    ]
    entry["generation_risk_pct"] = (0.5629 - 0.5590) / 0.5629 * 100.0
    entry = _with_support_geometry(
        entry,
        bottom=0.55489,
        top=0.56438,
        structural=0.54956,
        timeframe="15m",
    )
    evidence = _evidence(
        lane="SWING",
        lane_native_invalidation_candidates=[
            _native_invalidation_candidate("4h", 0.5400),
            _native_invalidation_candidate("1d", 0.5300),
        ],
    )
    cur = _build(entry=entry, evidence=evidence)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["candidate_invalidation"] == cur["execution_invalidation"]
    assert cur["execution_invalidation"]["timeframe"] == "15m"
    assert cur["execution_invalidation"]["anchor"]["price"] == pytest.approx(0.54956)
    assert cur["invalidation_selection"]["support_safe_reselection"] is True
    assert cur["thesis_invalidation"]["timeframe"] == "4h"
    assert cur["thesis_invalidation"]["anchor"]["price"] == pytest.approx(0.5400)
    assert cur["thesis_invalidation_selection"]["automatic_stop_widening"] is False


def test_s3_nom_like_stop_already_below_buffered_support_is_preserved() -> None:
    entry = _entry_row()
    entry["candidate_entry_reference"] = 0.002445
    entry["candidate_invalidation"] = {
        "scope": "GENERATION",
        "timeframe": "5m",
        "anchor": {"price": 0.002410, "timeframe": "5m"},
        "provenance": "NOM_SAFE_5M",
        "causal_boundary_verified": True,
    }
    entry["invalidation_candidates"] = [entry["candidate_invalidation"]]
    entry["generation_risk_pct"] = (0.002445 - 0.002410) / 0.002445 * 100.0
    entry = _with_support_geometry(
        entry,
        bottom=0.002420,
        top=0.002435,
        structural=0.002415,
        timeframe="5m",
    )
    cur = _build(entry=entry, evidence=_evidence(lane="FAST"))["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["candidate_invalidation"]["anchor"]["price"] == pytest.approx(0.002410)
    assert cur["invalidation_selection"]["support_safe_reselection"] is False
    assert cur["invalidation_selection"]["support_safe_status"] == "SAFE_OUTSIDE_BUFFERED_ZONE"


def _with_entry_resistance_gate(entry: dict, *, gate: dict, room_pct: float | None = 0.0) -> dict:
    row = deepcopy(entry)
    row["entry_support_resistance_geometry"] = {
        "schema_version": "1.1.0",
        "policy": "SNR_STRUCTURAL_BUFFER_AT_GENERATION_BOUNDARY_V1",
        "available": True,
        "causal_boundary_verified": True,
        "market_data_as_of": "2026-09-22T07:00:00Z",
        "inside_active_resistance": bool(gate.get("inside_active_resistance")),
        "nearest_resistance_room_pct": room_pct,
        "nearest_resistance": gate.get("nearest_resistance"),
        "resistance_entry_gate": gate,
    }
    return row


def test_s4_rlc_like_role_reversal_resistance_blocks_current_admission() -> None:
    entry = _entry_row()
    entry = _with_entry_resistance_gate(
        entry,
        gate={
            "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
            "gate_pass": False,
            "state": "WAIT_INSIDE_ACTIVE_RESISTANCE",
            "inside_active_resistance": True,
            "role_reversal_resistance": True,
            "reason": "ROLE_REVERSAL_RESISTANCE",
            "nearest_resistance": {
                "zone_id": "5m:RESISTANCE:ROLE_REVERSAL:597:0.557666666667",
                "bottom": 0.5483881667,
                "top": 0.5603176667,
                "timeframe": "5m",
                "method": "ROLE_REVERSAL",
                "role_reversed_from": "5m:SUPPORT:PIVOT:569:0.557666666667",
            },
            "nearest_resistance_room_pct": 0.0,
            "accepted_breakout_or_reclaim": False,
        },
        room_pct=0.0,
    )
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_ACTIVE_RESISTANCE"
    assert cur["qualification_pass"] is False
    assert cur["reason_codes"] == ["WAIT_INSIDE_ACTIVE_RESISTANCE"]
    assert cur["sonar_request_id"] == "SGR-S4"
    assert cur["sonar_lineage_used_for_qualification"] is False
    assert cur["active_resistance_gate"]["role_reversal_resistance"] is True
    assert cur["active_resistance_gate"]["nearest_resistance_room_pct"] == pytest.approx(0.0)


def test_s4_wick_rejection_waits_for_reclaim() -> None:
    entry = _entry_row()
    entry = _with_entry_resistance_gate(
        entry,
        gate={
            "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
            "gate_pass": False,
            "state": "WAIT_RESISTANCE_REJECTION_RECLAIM",
            "inside_active_resistance": False,
            "reason": "WICK_REJECTION",
            "nearest_resistance": {
                "zone_id": "15m:RESISTANCE:PIVOT:test",
                "bottom": 101.0,
                "top": 102.0,
                "timeframe": "15m",
                "sweep_episodes": 1,
            },
            "nearest_resistance_room_pct": 1.0,
            "accepted_breakout_or_reclaim": False,
        },
        room_pct=1.0,
    )
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_ACTIVE_RESISTANCE"
    assert cur["reason_codes"] == ["WAIT_RESISTANCE_REJECTION_RECLAIM"]


def test_s4_breakout_retest_acceptance_does_not_overfilter() -> None:
    entry = _entry_row()
    entry = _with_entry_resistance_gate(
        entry,
        gate={
            "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
            "gate_pass": True,
            "state": "BREAKOUT_RETEST_ACCEPTED",
            "inside_active_resistance": False,
            "accepted_breakout_or_reclaim": True,
            "acceptance_mode": "ROLE_REVERSAL_RETEST_HOLD",
            "nearest_resistance_room_pct": 6.0,
            "accepted_support": {
                "zone_id": "15m:SUPPORT:ROLE_REVERSAL:test",
                "timeframe": "15m",
                "accepted_retest": True,
                "maturity_pass": True,
            },
        },
        room_pct=6.0,
    )
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["active_resistance_gate"]["state"] == "BREAKOUT_RETEST_ACCEPTED"
    assert cur["active_resistance_gate"]["accepted_breakout_or_reclaim"] is True


def test_s4_shallow_breakout_hold_is_minimum_sufficient_acceptance() -> None:
    entry = _entry_row()
    entry = _with_entry_resistance_gate(
        entry,
        gate={
            "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
            "gate_pass": True,
            "state": "SHALLOW_BREAKOUT_HOLD_ACCEPTED",
            "inside_active_resistance": False,
            "accepted_breakout_or_reclaim": True,
            "acceptance_mode": "ROLE_REVERSAL_SHALLOW_HOLD",
            "nearest_resistance_room_pct": 5.0,
        },
        room_pct=5.0,
    )
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["active_resistance_gate"]["state"] == "SHALLOW_BREAKOUT_HOLD_ACCEPTED"


def test_s4_noncausal_current_resistance_evidence_fails_closed() -> None:
    entry = deepcopy(_entry_row())
    entry["entry_support_resistance_geometry"] = {
        "available": True,
        "causal_boundary_verified": False,
        "inside_active_resistance": False,
    }
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_ACTIVE_RESISTANCE"
    assert cur["reason_codes"] == ["WAIT_NONCAUSAL_RESISTANCE_EVIDENCE"]


def test_s5_missing_execution_readiness_fails_closed() -> None:
    entry = deepcopy(_entry_row())
    entry.pop("entry_execution_readiness", None)
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_EXECUTION_READINESS"
    assert cur["reason_codes"] == ["WAIT_EXECUTION_EVIDENCE_MISSING"]
    assert cur["sonar_request_id"] == "SGR-S4"
    assert cur["sonar_lineage_used_for_qualification"] is False


def test_s5_noncausal_execution_readiness_fails_closed() -> None:
    entry = deepcopy(_entry_row())
    entry["entry_execution_readiness"] = {
        "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
        "gate_pass": True,
        "state": "EXECUTION_READY_NORMAL_RETEST",
        "causal_boundary_verified": False,
    }
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_EXECUTION_READINESS"
    assert cur["reason_codes"] == ["WAIT_NONCAUSAL_EXECUTION_EVIDENCE"]


def test_s5_5m_lh_ll_waits_even_when_15m_setup_is_hl() -> None:
    entry = deepcopy(_entry_row())
    entry["entry_execution_readiness"] = {
        "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
        "gate_pass": False,
        "state": "WAIT_5M_BEARISH_STRUCTURE",
        "causal_boundary_verified": True,
        "latest_15m_high_label": "HH",
        "latest_15m_low_label": "HL",
        "latest_5m_high_label": "LH",
        "latest_5m_low_label": "LL",
        "uses_flow_or_momentum_inputs": False,
    }
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_EXECUTION_READINESS"
    assert cur["reason_codes"] == ["WAIT_5M_BEARISH_STRUCTURE"]


def test_s6_execution_wait_preserves_momentum_flow_evidence_for_lane_timing() -> None:
    entry = deepcopy(_entry_row())
    entry["entry_execution_readiness"] = {
        "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
        "gate_pass": False,
        "state": "WAIT_5M_RECLAIM_OR_HL",
        "causal_boundary_verified": True,
        "latest_15m_high_label": "HH",
        "latest_15m_low_label": "HL",
        "last_15m_event_direction": "BULLISH",
        "close_15m_above_ema13": True,
        "ema13_hold_bars_15m": 4,
        "latest_5m_high_label": "LH",
        "latest_5m_low_label": "HL",
        "last_5m_event_direction": None,
        "close_5m_above_ema13": False,
        "uses_flow_or_momentum_inputs": False,
    }
    entry["entry_momentum_flow_guard"] = {
        "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
        "gate_pass": True,
        "state": "MOMENTUM_FLOW_HEALTHY",
        "closed_bar_only": True,
    }
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_EXECUTION_READINESS"
    assert cur["reason_codes"] == ["WAIT_5M_RECLAIM_OR_HL"]
    assert cur["momentum_flow_gate"]["gate_pass"] is True
    assert cur["momentum_flow_gate"]["state"] == "MOMENTUM_FLOW_HEALTHY"


def test_s5_shallow_acceptance_and_reacceleration_modes_can_pass() -> None:
    for mode, state in (
        ("SHALLOW_ACCEPTANCE", "EXECUTION_READY_SHALLOW_ACCEPTANCE"),
        ("REACCELERATION", "EXECUTION_READY_REACCELERATION"),
    ):
        entry = deepcopy(_entry_row())
        entry["entry_execution_readiness"] = {
            "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
            "gate_pass": True,
            "state": state,
            "mode": mode,
            "causal_boundary_verified": True,
            "uses_flow_or_momentum_inputs": False,
        }
        cur = _build(entry=entry)["contexts"][0]
        assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
        assert cur["execution_readiness_gate"]["mode"] == mode


def test_s6_missing_momentum_flow_evidence_fails_closed_after_s5_passes() -> None:
    entry = deepcopy(_entry_row())
    entry.pop("entry_momentum_flow_guard", None)
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_MOMENTUM_FLOW"
    assert cur["reason_codes"] == ["WAIT_MOMENTUM_EVIDENCE_MISSING"]
    assert cur["sonar_request_id"] == "SGR-S4"
    assert cur["sonar_lineage_used_for_qualification"] is False


def test_s6_two_timeframe_cooling_blocks_fresh_entry() -> None:
    entry = deepcopy(_entry_row())
    entry["entry_momentum_flow_guard"] = {
        "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
        "gate_pass": False,
        "state": "WAIT_COOLING",
        "closed_bar_only": True,
        "severe_ltf_cooling": True,
        "flow_weak": True,
        "uses_oi_or_funding_as_hard_gate": False,
    }
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_MOMENTUM_FLOW"
    assert cur["reason_codes"] == ["WAIT_COOLING"]


def test_s6_reload_ready_passes_without_confirmation_stacking() -> None:
    entry = deepcopy(_entry_row())
    entry["entry_momentum_flow_guard"] = {
        "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
        "gate_pass": True,
        "state": "RELOAD_READY",
        "closed_bar_only": True,
        "reload_turn": True,
        "flow_recovering": True,
        "uses_oi_or_funding_as_hard_gate": False,
    }
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["momentum_flow_gate"]["state"] == "RELOAD_READY"


def test_s6_mixed_single_family_warning_is_caution_not_hard_block() -> None:
    entry = deepcopy(_entry_row())
    entry["entry_momentum_flow_guard"] = {
        "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
        "gate_pass": True,
        "state": "MIXED_CONFIRMATION_CAUTION",
        "closed_bar_only": True,
        "momentum_warning": True,
        "flow_weak": False,
        "rs_deteriorating": False,
        "uses_oi_or_funding_as_hard_gate": False,
    }
    cur = _build(entry=entry)["contexts"][0]
    assert cur["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert cur["momentum_flow_gate"]["state"] == "MIXED_CONFIRMATION_CAUTION"


def test_p13_swing_gtc_style_thesis_risk_veto_precedes_legacy_sub4h_execution_wait() -> None:
    entry = _entry_row()
    entry["candidate_entry_reference"] = 100.0
    entry["entry_reference_observed"] = 100.0
    entry["generation_risk_pct"] = 1.0
    entry["entry_execution_readiness"] = {
        "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
        "gate_pass": False,
        "state": "WAIT_15M_STRUCTURE_RESET",
        "causal_boundary_verified": True,
    }
    # 13.8826% from entry, mirroring the natural GTC structural-risk veto.
    evidence = _evidence(
        lane="SWING",
        risk_max_pct=5.0,
        lane_native_invalidation_candidates=[
            _native_invalidation_candidate("4h", 86.1174),
            _native_invalidation_candidate("1d", 82.0),
        ],
    )
    cur = _build(entry=entry, evidence=evidence)["contexts"][0]
    assert cur["qualification_status"] == "WAIT_BETTER_ENTRY"
    assert cur["qualification_pass"] is False
    assert cur["thesis_invalidation"]["timeframe"] == "4h"
    assert cur["thesis_structural_risk_pct"] == pytest.approx(13.8826, abs=1e-7)
    assert cur["risk_policy"]["risk_max_pct"] == pytest.approx(5.0)
    assert cur["risk_policy"]["stop_widening"] == "FORBIDDEN"
    assert cur["reason_codes"] == ["THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP"]
