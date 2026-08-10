from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_opportunity_ranking_discrimination_p1_v3.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_p1_v3_discrimination_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def row(score: float, outcome: str, symbol: str = "AAAUSDT", generation: int = 1) -> dict:
    return {
        "score": score,
        "canonical_outcome": outcome,
        "symbol": symbol,
        "generation_number": generation,
    }


def test_pairwise_discrimination_perfect_order_is_one() -> None:
    result = MOD.pairwise_discrimination([
        row(90, "TP1_FIRST"),
        row(80, "TP1_FIRST"),
        row(70, "STOP_FIRST"),
        row(60, "STOP_FIRST"),
    ])
    assert result["auc_like"] == 1.0
    assert result["tp1_score_gt_stop_pairs"] == 4


def test_pairwise_discrimination_inverse_order_is_zero() -> None:
    result = MOD.pairwise_discrimination([
        row(50, "TP1_FIRST"),
        row(40, "TP1_FIRST"),
        row(70, "STOP_FIRST"),
        row(60, "STOP_FIRST"),
    ])
    assert result["auc_like"] == 0.0
    assert result["tp1_score_lt_stop_pairs"] == 4


def test_pairwise_ties_receive_half_credit() -> None:
    result = MOD.pairwise_discrimination([
        row(70, "TP1_FIRST"),
        row(70, "STOP_FIRST"),
    ])
    assert result["auc_like"] == 0.5
    assert result["score_tie_pairs"] == 1


def test_top_k_curve_uses_descending_score_without_changing_outcomes() -> None:
    rows = [
        row(90, "TP1_FIRST", "A", 1),
        row(80, "STOP_FIRST", "B", 1),
        row(70, "TP1_FIRST", "C", 1),
        row(60, "STOP_FIRST", "D", 1),
        row(50, "TP1_FIRST", "E", 1),
    ]
    result = MOD.top_k_curve(rows, ks=(3, 5))
    assert result["3"]["tp1_first_count"] == 2
    assert result["3"]["stop_first_count"] == 1
    assert result["3"]["tp1_rate_pct"] == 66.667
    assert result["5"]["tp1_rate_pct"] == 60.0


def test_build_report_scores_before_outcome_join_and_never_mutates_ready() -> None:
    def generation(number: int, outcome: str, *, volume: float, chase: float) -> dict:
        return {
            "generation_number": number,
            "strategy_ready_executable_shadow": True,
            "entry_reference": 100.0,
            "volume_accel": volume,
            "volume_accel_min": 1.0,
            "local_chase_pct": chase,
            "local_chase_limit_pct": 2.5,
            "support_resistance": {"room_gate_pass": True, "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE"},
            "execution_support": {
                "state": "EXECUTION_SUPPORT_SELECTED",
                "selected": {
                    "confirmed_at": "2026-08-08T00:55:00+00:00",
                    "maturity_pass": True,
                    "within_mode_risk_cap": True,
                    "risk_pct": 1.8,
                },
            },
            "smc": {"execution_readiness_score": 4, "ready_direction_gate": {"passed": True}},
            "research_plan": {"invalid_below": 98.2, "tp1": 104.0, "failures": []},
            "trigger_at": "2026-08-08T01:00:00+00:00",
            "ordered_tp1_replay": {"state": outcome},
        }

    report = MOD.build_report({
        "rows": [{
            "symbol": "AAAUSDT",
            "generations": [
                generation(1, "TP1_FIRST", volume=1.5, chase=0.2),
                generation(2, "STOP_FIRST", volume=0.8, chase=2.0),
            ],
        }],
    })
    assert report["baseline"]["ready_generation_count"] == 2
    assert report["outcome_leakage_field_count"] == 0
    assert report["ready_mutation_count"] == 0
    assert report["pairwise_discrimination"]["pair_count"] == 1
