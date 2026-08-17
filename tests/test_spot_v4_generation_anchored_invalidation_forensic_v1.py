from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_generation_anchored_invalidation_forensic_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_generation_anchored_invalidation_forensic_v1_test_dep", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def test_ordered_replay_dependency_is_loaded_directly() -> None:
    assert MOD.V3.__name__ == "spot_continuation_rearm_v3_dep_generation_anchored_invalidation_v1"
    assert callable(MOD.V3.ordered_replay)


def test_sndk_like_stop_is_compressed_above_breakout() -> None:
    result = MOD.invalidation_position(
        baseline_invalid=1409.6219555106,
        breakout_level=1406.75,
        higher_low=1387.95,
        support_invalid=1383.3127247228,
    )
    assert result["state"] == MOD.COMPRESSED_ABOVE_BREAKOUT
    assert result["compressed"] is True
    assert result["baseline_below_breakout"] is False


def test_robo_like_stop_is_already_generation_anchored() -> None:
    result = MOD.invalidation_position(
        baseline_invalid=0.0142120831,
        breakout_level=0.01448,
        higher_low=0.01427,
        support_invalid=0.0142129047,
    )
    assert result["state"] == MOD.STRUCTURAL_STOP_ALREADY_ANCHORED
    assert result["compressed"] is False
    assert result["baseline_below_breakout"] is True
    assert result["baseline_below_higher_low"] is True


def test_latest_reference_generation_uses_timestamp_not_outcome() -> None:
    ready = "2026-08-13T14:39:59.999000+00:00"
    row = {
        "baseline": {"ready_at": ready},
        "structural_generations": [
            {
                "generation_ordinal": 1,
                "trigger_at": "2026-08-13T10:54:59.999000+00:00",
                "maturity": {"higher_low_confirmed_before_trigger": True},
            },
            {
                "generation_ordinal": 2,
                "trigger_at": "2026-08-13T14:34:59.999000+00:00",
                "maturity": {"higher_low_confirmed_before_trigger": True},
            },
            {
                "generation_ordinal": 3,
                "trigger_at": "2026-08-13T14:44:59.999000+00:00",
                "maturity": {"higher_low_confirmed_before_trigger": True},
            },
        ],
    }
    chosen = MOD.latest_reference_generation(row)
    assert chosen is not None
    assert chosen["generation_ordinal"] == 2


def test_support_geometry_selection_is_latest_point_in_time_and_outcome_free() -> None:
    generation = {
        "fast_candidates": {
            "A": {
                "candidate_at": "2026-08-13T14:20:00+00:00",
                "qualified": True,
                "plan": {
                    "invalid_below": 1380.0,
                    "support_maturity_pass": True,
                    "smc_direction_pass": True,
                    "canonical_outcome": "STOP_FIRST",
                },
            },
            "B": {
                "candidate_at": "2026-08-13T14:37:00+00:00",
                "qualified": False,
                "plan": {
                    "invalid_below": 1383.0,
                    "support_maturity_pass": True,
                    "smc_direction_pass": True,
                    "canonical_outcome": "NO_REPLAY",
                },
            },
        }
    }
    chosen = MOD.select_latest_support_geometry(
        generation,
        ready_at="2026-08-13T14:39:59+00:00",
        entry=1417.69,
    )
    assert chosen is not None
    assert chosen["policy"] == "B"
    assert chosen["invalid_below"] == 1383.0
    assert chosen["selection_uses_outcome"] is False


def test_support_geometry_requires_mature_support() -> None:
    generation = {
        "fast_candidates": {
            "A": {
                "candidate_at": "2026-08-13T14:37:00+00:00",
                "plan": {
                    "invalid_below": 1383.0,
                    "support_maturity_pass": False,
                    "smc_direction_pass": True,
                },
            }
        }
    }
    assert MOD.select_latest_support_geometry(
        generation,
        ready_at="2026-08-13T14:39:59+00:00",
        entry=1417.69,
    ) is None


def test_anchored_plan_never_tightens_baseline_stop() -> None:
    plan = MOD.build_anchored_plan(
        baseline={
            "entry_reference": 100.0,
            "invalid_below": 95.0,
            "canonical_tp1": 110.0,
            "entry_zone": [99.7, 100.3],
        },
        support_geometry={"invalid_below": 97.0},
        risk_cap_pct=6.0,
        entry_zone_pct=0.30,
    )
    assert plan["invalid_below"] == 95.0
    assert plan["original_invalid_below"] == 95.0


def test_anchored_plan_uses_deeper_same_generation_support_when_within_cap() -> None:
    plan = MOD.build_anchored_plan(
        baseline={
            "entry_reference": 1417.69,
            "invalid_below": 1409.6219555106,
            "canonical_tp1": 1474.3976,
        },
        support_geometry={"invalid_below": 1383.3127247228},
        risk_cap_pct=4.0,
        entry_zone_pct=0.30,
    )
    assert plan["state"] == "COUNTERFACTUAL_READY"
    assert plan["invalid_below"] == 1383.3127247228
    assert plan["risk_pct"] < 4.0
    assert plan["tp1"] == 1474.3976
    assert plan["selection_uses_outcome"] is False


def test_anchored_plan_fails_closed_when_existing_conservative_risk_cap_exceeded() -> None:
    plan = MOD.build_anchored_plan(
        baseline={
            "entry_reference": 100.0,
            "invalid_below": 99.0,
            "canonical_tp1": 110.0,
        },
        support_geometry={"invalid_below": 90.0},
        risk_cap_pct=4.0,
        entry_zone_pct=0.30,
    )
    assert plan["state"] == "COUNTERFACTUAL_NOT_READY"
    assert "CONSERVATIVE_EXISTING_RISK_CAP_EXCEEDED" in plan["failures"]


def test_post_stop_generation_requires_hl_confirmed_before_trigger() -> None:
    stop = datetime(2026, 8, 14, 2, 0, tzinfo=UTC)
    end = stop + timedelta(hours=6)
    detections = [
        {
            "trigger_at": (stop + timedelta(hours=1)).isoformat(),
            "breakout_level": 1.1,
            "higher_low": {
                "higher_low": True,
                "price": 1.0,
                "confirmed_at": (stop + timedelta(minutes=30)).isoformat(),
            },
        },
        {
            "trigger_at": (stop + timedelta(hours=2)).isoformat(),
            "breakout_level": 1.2,
            "higher_low": {
                "higher_low": True,
                "price": 1.05,
                "confirmed_at": (stop + timedelta(hours=3)).isoformat(),
            },
        },
    ]
    rows = MOD.mature_post_stop_generations(detections, stop_at=stop, observed_until=end)
    assert len(rows) == 1
    assert rows[0]["breakout_level"] == 1.1


def test_lifecycle_confirms_tight_execution_only_after_anchored_tp1_first() -> None:
    assert MOD.classify_lifecycle(
        baseline_outcome="STOP_FIRST",
        compressed=True,
        anchored_replay_state="TP1_FIRST",
        original_tp1_hit_after_stop=True,
        post_stop_generation_count=0,
    ) == MOD.TIGHT_EXECUTION_REPAIR_CONFIRMED


def test_lifecycle_separates_valid_structural_stop_then_rearm() -> None:
    assert MOD.classify_lifecycle(
        baseline_outcome="STOP_FIRST",
        compressed=False,
        anchored_replay_state=None,
        original_tp1_hit_after_stop=True,
        post_stop_generation_count=1,
    ) == MOD.VALID_STRUCTURAL_STOP_THEN_REARM


def test_lifecycle_does_not_call_open_signal_failure() -> None:
    assert MOD.classify_lifecycle(
        baseline_outcome="WINDOW_OPEN",
        compressed=False,
        anchored_replay_state=None,
        original_tp1_hit_after_stop=False,
        post_stop_generation_count=0,
    ) == MOD.OPEN_OR_UNRESOLVED_NO_DECISION


def test_research_contract_has_no_runtime_execution_effect() -> None:
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.STRATEGY_CHANGE == "NO"
    assert MOD.COHORT_RESET == "NO"
    assert MOD.LIVE_ORDER_CHANGE == "NO"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"