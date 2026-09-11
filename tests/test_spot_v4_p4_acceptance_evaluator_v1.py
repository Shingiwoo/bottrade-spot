import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).parents[1] / "research" / "spot_v4_p4_acceptance_evaluator_v1.py"
spec = importlib.util.spec_from_file_location("p4accept", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def funnel(reviewable=0):
    routes = []
    for i in range(reviewable):
        routes.append({"route_key": f"rk-{i}", "symbol": f"S{i % 6}USDT", "p4_reviewable": True})
    return {
        "model": mod.FUNNEL_MODEL,
        "integrity": "PASS",
        "decision_effect": "NONE",
        "selection_uses_outcome": False,
        "cohort_reset": False,
        "watermark_reset": False,
        "historical_backfill": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "snapshot_sha256": "scan-1",
        "routes": routes,
    }


def timing(complete=0):
    return {
        "model": mod.TIMING_OUTCOME_MODEL,
        "integrity": {"status": "PASS", "error_count": 0, "errors": []},
        "selection_uses_outcome": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "counts": {"pair_complete": complete},
        "quality": {"alternative_target4_rate_complete": 0.7, "factual_target4_rate_complete": 0.6, "alternative_uplift_pp": 10.0},
        "distributions": {
            "entry_improvement_pct_long": {"median": 1.2},
            "timing_lead_seconds": {"median": 1800.0},
        },
    }


def test_wait_sample_before_minimum():
    out = mod.evaluate(funnel(2), [funnel(2)], timing(3))
    assert out["status"] == "WAIT_SAMPLE"
    assert out["automatic_promotion"] is False


def test_review_when_descriptive_minimum_met_without_policy():
    f = funnel(10)
    out = mod.evaluate(f, [f], timing(10))
    assert out["status"] == "REVIEW"
    assert out["descriptive_ready"] is True
    assert "NO_APPROVED_PROMOTION_POLICY" in out["promotion_policy_errors"]


def test_explicit_approved_policy_can_create_candidate_but_not_auto_promote():
    f = funnel(10)
    policy = {
        "approved": True,
        "policy_version": "TEST-V1",
        "requirements": {
            "reviewable_count": {"min": 10},
            "unique_symbol_count": {"min": 5},
            "timing_pair_complete": {"min": 10},
            "median_entry_improvement_pct_long": {"min": 0.0},
        },
    }
    out = mod.evaluate(f, [f], timing(10), policy)
    assert out["status"] == "PROMOTION_CANDIDATE"
    assert out["automatic_promotion"] is False
    assert out["ready_allowed"] is False


def test_duplicate_scan_does_not_inflate_reviewable_count():
    f = funnel(10)
    out = mod.evaluate(f, [f, f], timing(10))
    assert out["metrics"]["reviewable_count"] == 10
    assert out["metrics"]["independent_scan_count"] == 1


def test_integrity_fail_on_unsafe_funnel():
    f = funnel(10)
    f["ready_mutation"] = True
    out = mod.evaluate(f, [f], timing(10))
    assert out["status"] == "INTEGRITY_FAIL"
    assert out["integrity"] == "FAIL"
