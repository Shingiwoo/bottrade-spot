from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_adaptive_target_runner_audit_p2_v2.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_p2_target_audit_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def lineage(symbol: str, rows: list[dict]) -> dict:
    return {"symbol": symbol, "generations": rows}


def ready(number: int, outcome: str = "TP1_FIRST") -> dict:
    return {
        "generation_number": number,
        "trigger_at": f"2026-08-08T0{number % 9}:00:00+00:00",
        "strategy_ready_executable_shadow": True,
        "ordered_tp1_replay": {"state": outcome},
    }


def summary_row(*, outcome: str, highest: int, p1_used: bool = False) -> dict:
    return {
        "ladder_valid": True,
        "canonical_tp1_preserved": True,
        "p1_fields_used": ["p1_score"] if p1_used else [],
        "p1_fields_present_but_ignored": [],
        "runner_eligible_shadow": True,
        "profile": "CONTINUATION",
        "target_count": 6,
        "highest_tp_hit": highest,
        "replay_state": "TARGETS_REACHED_WINDOW_END",
        "same_bar_target_stop_ambiguity_count": 0,
        "baseline_tp1_outcome": outcome,
        "post_tp1_next_bar_mfe_pct": 8.0 if outcome == "TP1_FIRST" else None,
        "final_target_excess_pct": 4.0 if highest >= 6 else None,
    }


def test_ready_rows_keeps_only_canonical_ready_shadow_generations() -> None:
    report = {
        "rows": [
            lineage("AAAUSDT", [ready(1), {"generation_number": 2, "strategy_ready_executable_shadow": False}]),
            lineage("BBBUSDT", [ready(3, "STOP_FIRST")]),
        ]
    }
    rows = MOD.ready_rows(report)
    assert len(rows) == 2
    assert {row["symbol"] for row in rows} == {"AAAUSDT", "BBBUSDT"}


def test_summary_promotes_only_to_next_runner_shadow_research_when_depth_is_broad_enough() -> None:
    rows = []
    # Five TP1 winners: 3 reach TP2+, 2 reach TP3+; five controls/losses.
    rows.extend([
        summary_row(outcome="TP1_FIRST", highest=6),
        summary_row(outcome="TP1_FIRST", highest=3),
        summary_row(outcome="TP1_FIRST", highest=2),
        summary_row(outcome="TP1_FIRST", highest=1),
        summary_row(outcome="TP1_FIRST", highest=1),
    ])
    rows.extend(summary_row(outcome="STOP_FIRST", highest=0) for _ in range(5))
    summary = MOD.summarize_rows(rows, frame_error_count=0)
    assert summary["ready_generation_count"] == 10
    assert summary["canonical_tp1_preserved_count"] == 10
    assert summary["tp1_winner_tp2plus_rate_pct"] == 60.0
    assert summary["tp1_winner_tp3plus_rate_pct"] == 40.0
    assert summary["p2_recommendation"] == "CONTINUE_P3_RUNNER_SHADOW"


def test_summary_holds_when_target_depth_evidence_is_weak() -> None:
    rows = [summary_row(outcome="TP1_FIRST", highest=1) for _ in range(5)]
    rows.extend(summary_row(outcome="STOP_FIRST", highest=0) for _ in range(5))
    summary = MOD.summarize_rows(rows, frame_error_count=0)
    assert summary["tp1_winner_tp2plus_count"] == 0
    assert summary["p2_recommendation"] == "HOLD_TARGET_DEPTH_EVIDENCE_WEAK"


def test_summary_never_advances_when_p1_ranking_leaks_into_target_engine() -> None:
    rows = [summary_row(outcome="TP1_FIRST", highest=3) for _ in range(5)]
    rows.extend(summary_row(outcome="STOP_FIRST", highest=0) for _ in range(5))
    rows[0] = summary_row(outcome="TP1_FIRST", highest=3, p1_used=True)
    summary = MOD.summarize_rows(rows, frame_error_count=0)
    assert summary["p1_field_usage_count"] == 1
    assert summary["p2_recommendation"] == "HOLD"
