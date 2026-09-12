import importlib.util
from pathlib import Path
import sys

MODULE_PATH = Path(__file__).resolve().parents[1] / "research" / "spot_v4_candidate_trigger_promotion_shadow_v1.py"
spec = importlib.util.spec_from_file_location("promotion_shadow_v1", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules["promotion_shadow_v1"] = mod
spec.loader.exec_module(mod)


def row(symbol, readiness, trigger_stage=True, geometry=True, blockers=None, forward=None):
    return {
        "symbol": symbol,
        "geometry_valid": geometry,
        "execution_readiness_score": readiness,
        "trigger_stage": trigger_stage,
        "blockers": blockers or [],
        "forward_max_pct": forward,
    }


def test_sc_positive_fixture_routes_to_review_shadow_without_ready():
    decision = mod.classify_candidate(row("SCUSDT", 5, forward=8.87))
    assert decision.action == "PROMOTION_REVIEW_SHADOW"
    assert decision.canonical_ready_allowed is False
    assert decision.execution_effect == "NONE"
    assert decision.outcome_used_for_selection is False


def test_ff_negative_control_readiness4_is_held():
    decision = mod.classify_candidate(row("FFUSDT", 4, forward=0.1387))
    assert decision.action == "HOLD_CONFIRMATION_SHADOW"


def test_scr_negative_control_readiness4_is_held():
    decision = mod.classify_candidate(row("SCRUSDT", 4, forward=1.5267))
    assert decision.action == "HOLD_CONFIRMATION_SHADOW"


def test_iost_readiness3_stays_requalification_case():
    decision = mod.classify_candidate(row("IOSTUSDT", 3, forward=16.7074))
    assert decision.action == "WAIT_READINESS_REQUALIFICATION"


def test_hard_room_blocker_prevents_review_even_at_readiness5():
    decision = mod.classify_candidate(row("XUSDT", 5, blockers=["ROOM_BELOW_MIN:3.9<4.0"]))
    assert decision.action == "HOLD_HARD_BLOCKER"


def test_outcome_is_audit_only_and_does_not_change_selection():
    a = mod.classify_candidate(row("XUSDT", 4, forward=0.0))
    b = mod.classify_candidate(row("XUSDT", 4, forward=100.0))
    assert a == b
