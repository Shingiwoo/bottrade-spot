import importlib.util
from pathlib import Path
import sys


MODULE_PATH = Path(__file__).resolve().parents[1] / "screener_v33" / "spot_v4" / "target_aware_room_shadow_v1.py"
MODULE_NAME = "spot_v4_target_aware_room_shadow_v1_test_module"
SPEC = importlib.util.spec_from_file_location(MODULE_NAME, MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[MODULE_NAME] = MODULE
SPEC.loader.exec_module(MODULE)
evaluate_target_aware_room = MODULE.evaluate_target_aware_room


def row(*, entry=100.0, invalid=99.0, room=3.0, tp1=102.5, inside=False, open_room=False):
    snr = {
        "inside_active_resistance": inside,
        "nearest_resistance_room_pct": None if open_room else room,
        "nearest_resistance": None if open_room else {"bottom": entry * (1 + room / 100)},
        "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE" if open_room else "FINITE_ROOM",
    }
    return {
        "entry_reference": entry,
        "invalid_below": invalid,
        "tp1": tp1,
        "support_resistance": snr,
    }


def test_rescues_sub4_room_when_2r_is_still_available():
    d = evaluate_target_aware_room(row(room=2.5, invalid=99.0, tp1=102.0))
    assert d.baseline_fixed4_pass is False
    assert d.target_aware_pass is True
    assert d.disposition == "WOULD_RESCUE_FIXED4"
    assert d.required_room_for_min_rr_pct == 2.0


def test_rejects_sub4_room_when_2r_is_not_available():
    d = evaluate_target_aware_room(row(room=2.5, invalid=98.0, tp1=102.0))
    assert d.baseline_fixed4_pass is False
    assert d.target_aware_pass is False
    assert d.disposition == "BLOCK_BOTH"
    assert d.reason == "ROOM_CANNOT_SUPPORT_MIN_RR"


def test_can_reject_fixed4_when_wide_structural_risk_needs_more_room():
    d = evaluate_target_aware_room(row(room=4.2, invalid=97.0, tp1=104.2))
    assert d.baseline_fixed4_pass is True
    assert d.target_aware_pass is False
    assert d.disposition == "WOULD_REJECT_FIXED4"
    assert d.required_room_for_min_rr_pct == 6.0


def test_open_room_does_not_invent_tp1_or_fail_room():
    d = evaluate_target_aware_room(row(open_room=True, tp1=None))
    assert d.baseline_fixed4_pass is True
    assert d.target_aware_pass is True
    assert d.reason == "OPEN_ROOM_DEFER_TARGET_CONSTRUCTION"


def test_inside_active_resistance_fails_closed():
    d = evaluate_target_aware_room(row(room=8.0, inside=True))
    assert d.target_aware_pass is False
    assert d.reason == "INSIDE_ACTIVE_RESISTANCE"


def test_missing_structural_risk_geometry_fails_closed():
    d = evaluate_target_aware_room({
        "entry_reference": 100,
        "support_resistance": {
            "nearest_resistance_room_pct": 10,
            "nearest_resistance": {"bottom": 110},
        },
    })
    assert d.valid_geometry is False
    assert d.target_aware_pass is False
    assert d.reason == "STRUCTURAL_RISK_GEOMETRY_REQUIRED"


def test_shadow_has_no_ready_or_live_authority():
    d = evaluate_target_aware_room(row())
    assert d.production_room_policy_changed is False
    assert d.ready_mutation is False
    assert d.live_order_change is False
    assert d.execution_effect == "NONE"
