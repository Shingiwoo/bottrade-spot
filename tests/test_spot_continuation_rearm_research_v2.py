from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v2.py"
spec = importlib.util.spec_from_file_location("spot_cont_rearm_v2", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def base_snapshot(**kw):
    out = {
        "symbol": "TUTUSDT",
        "snapshot_as_of": "2026-08-05T15:54:12+00:00",
        "revalidation_validated_at": "2026-08-05T15:54:30+00:00",
        "mode": "CONTINUATION_RECLAIM",
        "price": 0.02588,
        "local_chase_pct": 0.193573,
        "local_max_chase_pct": 2.5,
        "local_reference": 0.02583,
        "local_reference_source": "CONTINUATION_MICRO_LH",
        "core_price_not_chasing": False,
        "room_pct": None,
        "room_min_pct": 4.0,
        "room_pass": False,
        "nearest_resistance": {},
        "active_resistance_count": 0,
        "canonical_room_available": False,
        "room_gate_applicable": True,
        "core_snr_room_gate": False,
        "pre_pump_retest_required": False,
        "trigger_state": {"initial_impulse_status": None},
        "core_pre_pump_retest_acceptance": False,
        "pre_pump_risk_geometry": {"applicable": False, "passed": True, "reason": "NOT_PRE_PUMP_MODE"},
        "core_pre_pump_risk_geometry": False,
        "local_structural_risk_pct": 3.0,
        "core_strategy_trigger_contract": False,
        "core_closed_trigger_confirmed": True,
        "core_closed_trigger_hold": True,
        "strategy_trigger_reason": "CONTINUATION_TRIGGER_PENDING",
        "fresh_structure_candidate": True,
        "core_smc_direction_consistency": True,
        "core_support_maturity_gate": True,
        "revalidation_checks": {
            "price_not_chasing": False,
            "snr_room_gate": False,
            "pre_pump_retest_acceptance": False,
            "pre_pump_risk_geometry": False,
            "strategy_trigger_contract": False,
            "closed_trigger_confirmed": True,
            "closed_trigger_hold": True,
            "smc_direction_consistency": True,
            "support_maturity_gate": True,
        },
    }
    out.update(kw)
    return out


def test_local_chase_flags_core_fail_when_local_reference_is_safe():
    got = mod.chase_reconstruction(base_snapshot())
    assert got["state"] == "MISMATCH_CORE_FAIL_LOCAL_SAFE"
    assert got["local_pass"] is True


def test_local_chase_agrees_when_both_fail():
    got = mod.chase_reconstruction(base_snapshot(local_chase_pct=3.5))
    assert got["state"] == "AGREE_FAIL"


def test_room_missing_after_expiry_is_not_promoted_to_pass():
    got = mod.room_reconstruction(base_snapshot(), True)
    assert got["state"] == "NOT_AVAILABLE_AFTER_BLOCKER_EXPIRY"
    assert got["core_context_mismatch"] is False


def test_room_open_no_active_resistance_can_expose_core_mismatch():
    snap = base_snapshot(room_pass=True, active_resistance_count=0, core_snr_room_gate=False)
    got = mod.room_reconstruction(snap, True)
    assert got["state"] == "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    assert got["core_context_mismatch"] is True


def test_numeric_room_fail_remains_genuine_hard_block():
    snap = base_snapshot(room_pct=1.5, room_pass=False, nearest_resistance={"zone_id": "5m:R:1"})
    got = mod.room_reconstruction(snap, True)
    assert got["state"] == "FAIL"


def test_continuation_retest_false_without_explicit_requirement_is_mismatch_candidate():
    got = mod.retest_reconstruction(base_snapshot())
    assert got["state"] == "NOT_APPLICABLE_CANDIDATE"
    assert got["core_context_mismatch"] is True


def test_initial_impulse_wait_retest_remains_applicable():
    snap = base_snapshot(mode="INITIAL_IMPULSE_15M", trigger_state={"initial_impulse_status": "WAIT_RETEST"})
    got = mod.retest_reconstruction(snap)
    assert got["applicable"] is True
    assert got["state"] == "FAIL"


def test_non_pre_pump_false_risk_check_is_applicability_mismatch_candidate():
    got = mod.risk_reconstruction(base_snapshot())
    assert got["state"] == "NOT_APPLICABLE"
    assert got["core_context_mismatch"] is True


def test_final_trigger_failure_remains_pending_not_auto_ready():
    got = mod.trigger_reconstruction(base_snapshot())
    assert got["state"] == "FINAL_TRIGGER_PENDING"
    assert "strategy_trigger_contract" in got["failures"]


def test_point_in_time_timestamp_mismatch_is_visible():
    snap = base_snapshot(revalidation_validated_at="2026-08-05T16:10:00+00:00")
    got = mod.pit_revalidation_context(snap)
    assert got["state"] == "POINT_IN_TIME_TIMESTAMP_MISMATCH"


def test_audit_snapshot_never_converts_mismatch_into_strict_ready():
    got = mod.audit_snapshot(base_snapshot(room_pass=True), True)
    assert got["primary_classification"] in {"FINAL_TRIGGER_PENDING", "CORE_CONTEXT_MISMATCH_CANDIDATE"}
    assert got["primary_classification"] != "STRICT_READY_EVIDENCE"


def test_pre_pump_retest_fail_remains_genuine():
    snap = base_snapshot(mode="PRE_PUMP_STRUCTURE_ARMED", pre_pump_retest_required=True)
    got = mod.audit_snapshot(snap, True)
    assert "RETEST_PENDING" in got["genuine_hard_blocks"]
