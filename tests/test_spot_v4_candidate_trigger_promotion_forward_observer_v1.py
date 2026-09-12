import importlib.util
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[1] / "research"
cspec = importlib.util.spec_from_file_location("spot_v4_candidate_trigger_promotion_shadow_v1", BASE / "spot_v4_candidate_trigger_promotion_shadow_v1.py")
classifier = importlib.util.module_from_spec(cspec)
assert cspec.loader is not None
sys.modules["spot_v4_candidate_trigger_promotion_shadow_v1"] = classifier
cspec.loader.exec_module(classifier)
ospec = importlib.util.spec_from_file_location("spot_v4_candidate_trigger_promotion_forward_observer_v1", BASE / "spot_v4_candidate_trigger_promotion_forward_observer_v1.py")
observer = importlib.util.module_from_spec(ospec)
assert ospec.loader is not None
sys.modules["spot_v4_candidate_trigger_promotion_forward_observer_v1"] = observer
ospec.loader.exec_module(observer)


def raw(symbol="SCUSDT", readiness=5, room=True, support=True, direction=True, status="WAIT_TRIGGER", blockers=None):
    return {
        "symbol": symbol,
        "snapshot_as_of": "2026-09-09T12:15:02+00:00",
        "status": status,
        "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
        "pre_pump_structure": {
            "eligible": True,
            "status": status,
            "execution_readiness_score": readiness,
            "support_maturity_gate_pass": support,
            "room_gate_pass": room,
            "room_pct": 11.0,
            "blockers": blockers or [],
        },
        "smc_confluence": {"ready_direction_gate": {"passed": direction}},
        "support_resistance": {"support_maturity_gate_pass": support, "room_gate_pass": room},
        "plan_blockers": blockers or [],
    }


def test_sc_like_row_routes_to_review_shadow():
    c = observer.build_classifier_row(raw())
    d = classifier.classify_candidate(c)
    assert c["geometry_valid"] is True
    assert c["trigger_stage"] is True
    assert d.action == "PROMOTION_REVIEW_SHADOW"
    assert d.canonical_ready_allowed is False


def test_readiness4_stays_hold():
    d = classifier.classify_candidate(observer.build_classifier_row(raw("FFUSDT", readiness=4)))
    assert d.action == "HOLD_CONFIRMATION_SHADOW"


def test_room_fail_is_not_geometry_valid():
    c = observer.build_classifier_row(raw(room=False))
    assert c["geometry_valid"] is False
    assert classifier.classify_candidate(c).action == "NO_SHADOW"


def test_hard_blocker_holds_even_readiness5():
    c = observer.build_classifier_row(raw(blockers=["ANTI_CHASE_REVALIDATION_REQUIRED"]))
    assert classifier.classify_candidate(c).action == "HOLD_HARD_BLOCKER"
