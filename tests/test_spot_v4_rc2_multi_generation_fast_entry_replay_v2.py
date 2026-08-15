from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_rc2_multi_generation_fast_entry_replay_v2.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_rc2_multi_generation_fast_entry_replay_v2_test_dep", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _generation(trigger: datetime, *, confirmed_offset_min: int = -5, breakout: float = 100.0):
    return {
        "trigger_at": trigger.isoformat(),
        "breakout_level": breakout,
        "higher_low": {
            "higher_low": True,
            "price": breakout - 2.0,
            "confirmed_at": (trigger + timedelta(minutes=confirmed_offset_min)).isoformat(),
        },
    }


def _candidate(*, policy: str, at: datetime, outcome: str, qualified: bool = True):
    return {
        "policy": policy,
        "candidate_found": True,
        "qualified": qualified,
        "candidate_at": at.isoformat(),
        "plan": {
            "canonical_outcome": outcome,
            "entry_reference": 100.0,
        },
    }


def test_mature_generations_returns_all_chronological_generations() -> None:
    ready = datetime(2026, 8, 15, 2, 0, tzinfo=UTC)
    detections = [
        _generation(ready - timedelta(minutes=20), breakout=102.0),
        _generation(ready - timedelta(minutes=80), breakout=100.0),
        _generation(ready - timedelta(minutes=45), breakout=101.0),
    ]
    rows = MOD.mature_structural_generations_before(detections, ready_at=ready, max_age_hours=4)
    assert [row["breakout_level"] for row in rows] == [100.0, 101.0, 102.0]


def test_mature_generations_excludes_future_and_stale_rows() -> None:
    ready = datetime(2026, 8, 15, 2, 0, tzinfo=UTC)
    detections = [
        _generation(ready - timedelta(hours=5), breakout=99.0),
        _generation(ready - timedelta(minutes=30), breakout=100.0),
        _generation(ready + timedelta(minutes=5), breakout=101.0),
    ]
    rows = MOD.mature_structural_generations_before(detections, ready_at=ready, max_age_hours=4)
    assert len(rows) == 1
    assert rows[0]["breakout_level"] == 100.0


def test_mature_generations_requires_confirmed_higher_low_before_trigger() -> None:
    ready = datetime(2026, 8, 15, 2, 0, tzinfo=UTC)
    trigger = ready - timedelta(minutes=30)
    bad = _generation(trigger, confirmed_offset_min=5)
    missing = {"trigger_at": trigger.isoformat(), "breakout_level": 101.0, "higher_low": {}}
    good = _generation(trigger + timedelta(minutes=10), confirmed_offset_min=-5, breakout=102.0)
    rows = MOD.mature_structural_generations_before([bad, missing, good], ready_at=ready, max_age_hours=4)
    assert len(rows) == 1
    assert rows[0]["breakout_level"] == 102.0


def test_pre_entry_generation_gate_passes_when_hl_is_known() -> None:
    trigger = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    generation = _generation(trigger, confirmed_offset_min=-5)
    candidate = _candidate(
        policy="P",
        at=trigger + timedelta(minutes=4),
        outcome="TP1_FIRST",
    )
    result = MOD.apply_pre_entry_generation_gate(candidate, generation=generation)
    assert result["pre_entry_generation_gate"]["passed"] is True
    assert result["qualified"] is True


def test_pre_entry_generation_gate_rejects_candidate_before_hl_confirmation() -> None:
    trigger = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    generation = {
        "trigger_at": trigger.isoformat(),
        "higher_low": {
            "higher_low": True,
            "price": 99.0,
            "confirmed_at": (trigger + timedelta(minutes=5)).isoformat(),
        },
    }
    candidate = _candidate(
        policy="P",
        at=trigger + timedelta(minutes=2),
        outcome="TP1_FIRST",
    )
    result = MOD.apply_pre_entry_generation_gate(candidate, generation=generation)
    assert result["pre_entry_generation_gate"]["passed"] is False
    assert result["qualified"] is False
    assert result["qualification_rejected_by_v2"] is True


def test_annotate_candidate_computes_entry_improvement() -> None:
    trigger = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    generation = _generation(trigger)
    candidate = _candidate(policy="P", at=trigger + timedelta(minutes=5), outcome="TP1_FIRST")
    candidate["plan"]["entry_reference"] = 98.0
    result = MOD.annotate_candidate(
        candidate,
        generation=generation,
        generation_ordinal=2,
        baseline_entry=100.0,
    )
    assert result["generation_ordinal"] == 2
    assert result["entry_improvement_vs_rc1_pct"] > 2.0
    assert result["selection_uses_outcome"] is False


def test_choose_earliest_qualified_across_generations_ignores_outcome() -> None:
    start = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    early = _candidate(policy="EARLY", at=start, outcome="STOP_FIRST")
    early["generation_ordinal"] = 1
    later = _candidate(policy="LATE", at=start + timedelta(minutes=10), outcome="TP1_FIRST")
    later["generation_ordinal"] = 2
    chosen = MOD.choose_earliest_qualified([later, early])
    assert chosen is not None
    assert chosen["policy"] == "EARLY"
    assert chosen["multi_generation_selection_rule"].endswith("NO_OUTCOME_SELECTION")


def test_choose_earliest_qualified_skips_unqualified_generation() -> None:
    start = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    early = _candidate(policy="EARLY", at=start, outcome="TP1_FIRST", qualified=False)
    early["generation_ordinal"] = 1
    later = _candidate(policy="LATE", at=start + timedelta(minutes=5), outcome="TP1_FIRST")
    later["generation_ordinal"] = 2
    chosen = MOD.choose_earliest_qualified([early, later])
    assert chosen is not None
    assert chosen["policy"] == "LATE"


def test_choose_policy_candidate_searches_all_generation_rows() -> None:
    start = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    first = _candidate(policy="P", at=start, outcome="TP1_FIRST", qualified=False)
    first["generation_ordinal"] = 1
    second = _candidate(policy="P", at=start + timedelta(minutes=5), outcome="TP1_FIRST")
    second["generation_ordinal"] = 2
    rows = [
        {"fast_candidates": {"P": first}},
        {"fast_candidates": {"P": second}},
    ]
    chosen = MOD.choose_policy_candidate(rows, "P")
    assert chosen is not None
    assert chosen["generation_ordinal"] == 2


def test_summary_rejects_policy_if_rc1_winner_becomes_stop() -> None:
    start = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    selected = _candidate(policy="P", at=start, outcome="STOP_FIRST")
    selected["generation_ordinal"] = 1
    rows = [
        {
            "baseline": {"canonical_outcome": "TP1_FIRST"},
            "v1_classification": MOD.KEEP_RC1_WINNER_PATH,
            "structural_generations": [
                {"fast_candidates": {"P": selected}}
            ],
            "selected_fast_by_policy": {"P": selected},
        }
    ]
    summary = MOD.summarize_policy(rows, "P")
    assert summary["winner_regression_stop_count"] == 1
    assert summary["research_verdict"] == "REJECT_FAST_POLICY_WINNER_REGRESSION"


def test_summary_marks_repair_conversion_promising_without_winner_regression() -> None:
    start = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    repair = _candidate(policy="P", at=start, outcome="TP1_FIRST")
    repair["generation_ordinal"] = 1
    rows = [
        {
            "baseline": {"canonical_outcome": "STOP_FIRST"},
            "v1_classification": MOD.REPAIR_LATE_OR_TIGHT_EXECUTION,
            "structural_generations": [
                {"fast_candidates": {"P": repair}}
            ],
            "selected_fast_by_policy": {"P": repair},
        }
    ]
    summary = MOD.summarize_policy(rows, "P")
    assert summary["repair_converted_to_tp1_count"] == 1
    assert summary["winner_regression_stop_count"] == 0
    assert summary["research_verdict"] == "PROMISING_MULTI_GENERATION_REPAIR_WITHOUT_WINNER_STOP_REGRESSION"


def test_combined_summary_uses_combined_selected_candidate() -> None:
    start = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    repair = _candidate(policy="FAST_1M_HOLD4_W15", at=start, outcome="TP1_FIRST")
    repair["generation_ordinal"] = 1
    rows = [
        {
            "baseline": {"canonical_outcome": "STOP_FIRST"},
            "v1_classification": MOD.REPAIR_LATE_OR_TIGHT_EXECUTION,
            "structural_generations": [
                {"fast_candidates": {"FAST_1M_HOLD4_W15": repair}}
            ],
            "combined_fast_candidate": repair,
        }
    ]
    summary = MOD.summarize_policy(rows, MOD.COMBINED_POLICY)
    assert summary["repair_converted_to_tp1_count"] == 1


def test_v2_is_explicitly_non_production() -> None:
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.STRATEGY_CHANGE == "NO"
    assert MOD.COHORT_RESET == "NO"
    assert MOD.LIVE_ORDER_CHANGE == "NO"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"
