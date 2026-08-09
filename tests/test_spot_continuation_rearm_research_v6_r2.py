from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v6_r2.py"
spec = importlib.util.spec_from_file_location("spot_continuation_rearm_research_v6_r2_tested", SCRIPT)
assert spec is not None and spec.loader is not None
r2 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = r2
spec.loader.exec_module(r2)


def _candidate(source: str, risk: float, *, priority: int, selected: bool = False):
    row = {
        "source": source,
        "timeframe": "5m",
        "support_price": 0.1,
        "invalid_below": 0.099,
        "risk_pct": risk,
        "priority": priority,
        "acceptance_pass": True,
        "maturity_pass": True,
        "within_mode_risk_cap": True,
    }
    return row


def test_support_risk_diagnostics_reports_lower_risk_alternative_without_reselecting():
    selected = _candidate("ACCEPTED_ROLE_REVERSAL_SUPPORT", 3.75, priority=100)
    alternative = _candidate("CONFIRMED_HIGHER_LOW_5M", 1.95, priority=70)
    generation = {
        "execution_support": {
            "selected": selected,
            "candidates": [selected, alternative],
        }
    }
    diag = r2.support_risk_diagnostics(generation)
    assert diag["selected_risk_pct"] == 3.75
    assert diag["minimum_eligible_risk_pct"] == 1.95
    assert diag["selected_is_minimum_risk"] is False
    assert diag["outcome_used_for_selection"] is False


def test_annotate_report_marks_legacy_cap_truncation():
    generations = [
        {
            "generation_number": index,
            "trigger_at": f"2026-08-06T{index % 24:02d}:00:00+00:00",
            "strategy_ready_executable_shadow": False,
            "execution_support": {"selected": None, "candidates": []},
        }
        for index in range(1, 15)
    ]
    report = {
        "parameters": {},
        "input_summary": {},
        "generation_audit": {
            "rows": [{"symbol": "TUTUSDT", "generations": generations}],
        },
        "safety": {},
    }
    annotated = r2.annotate_report(report, requested_generation_cap=12)
    row = annotated["generation_audit"]["rows"][0]
    assert row["r2_generation_coverage"]["legacy_cap_would_have_truncated"] is True
    assert annotated["generation_audit"]["r2_generation_coverage"]["lineage_count_where_legacy_cap_would_truncate"] == 1
    assert annotated["input_summary"]["complete_high_mover_cohort"] is False


def test_post_stop_rearm_finds_later_ready_generation():
    report = {
        "parameters": {},
        "input_summary": {},
        "generation_audit": {
            "rows": [
                {
                    "symbol": "TUTUSDT",
                    "generations": [
                        {
                            "generation_number": 3,
                            "rearm_generation_id": "GEN3",
                            "trigger_at": "2026-08-06T04:30:00+00:00",
                            "strategy_ready_executable_shadow": True,
                            "ordered_tp1_replay": {
                                "state": "STOP_FIRST",
                                "event_at": "2026-08-06T05:00:00+00:00",
                            },
                            "execution_support": {"selected": None, "candidates": []},
                        },
                        {
                            "generation_number": 17,
                            "rearm_generation_id": "GEN17",
                            "trigger_at": "2026-08-07T12:00:00+00:00",
                            "entry_reference": 0.05,
                            "strategy_ready_executable_shadow": True,
                            "ordered_tp1_replay": {
                                "state": "TP1_FIRST",
                                "event_at": "2026-08-07T13:00:00+00:00",
                            },
                            "execution_support": {"selected": None, "candidates": []},
                        },
                    ],
                }
            ],
        },
        "safety": {},
    }
    annotated = r2.annotate_report(report, requested_generation_cap=12)
    post = annotated["generation_audit"]["rows"][0]["post_stop_rearm_audit"]
    assert post["stop_first_ready_count"] == 1
    assert post["later_ready_after_stop_count"] == 1
    assert post["pairs"][0]["later_ready_generation_number"] == 17
    assert post["pairs"][0]["later_ready_outcome"] == "TP1_FIRST"


def test_post_stop_rearm_does_not_count_ready_before_stop_event():
    report = {
        "parameters": {},
        "input_summary": {},
        "generation_audit": {
            "rows": [
                {
                    "symbol": "TUTUSDT",
                    "generations": [
                        {
                            "generation_number": 3,
                            "rearm_generation_id": "GEN3",
                            "trigger_at": "2026-08-06T04:30:00+00:00",
                            "strategy_ready_executable_shadow": True,
                            "ordered_tp1_replay": {
                                "state": "STOP_FIRST",
                                "event_at": "2026-08-06T06:00:00+00:00",
                            },
                            "execution_support": {"selected": None, "candidates": []},
                        },
                        {
                            "generation_number": 4,
                            "rearm_generation_id": "GEN4",
                            "trigger_at": "2026-08-06T05:00:00+00:00",
                            "strategy_ready_executable_shadow": True,
                            "ordered_tp1_replay": {"state": "STOP_FIRST"},
                            "execution_support": {"selected": None, "candidates": []},
                        },
                    ],
                }
            ],
        },
        "safety": {},
    }
    annotated = r2.annotate_report(report, requested_generation_cap=12)
    post = annotated["generation_audit"]["rows"][0]["post_stop_rearm_audit"]
    assert post["pairs"][0]["later_ready_found"] is False
