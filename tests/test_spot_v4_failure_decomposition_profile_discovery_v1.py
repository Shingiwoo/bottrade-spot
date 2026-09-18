from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "p1",
    ROOT / "research/spot_v4_failure_decomposition_profile_discovery_v1.py",
)
MOD = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MOD)


def signal(strategy="CONTINUATION_V4", tp=0, policy=None):
    return {
        "strategy_id": strategy,
        "highest_tp_hit": tp,
        "provenance": {"execution_policy_id": policy} if policy else {},
    }


def base(outcome="STOP_FIRST", recovered=False):
    return {
        "baseline_outcome": outcome,
        "old_tp1_reached_after_decision": recovered,
    }


def test_current_contract_scope():
    assert MOD._is_current_contract(signal("CONTINUATION_V4")) is True
    assert (
        MOD._is_current_contract(
            signal("MACRO_SCALP_V1", policy="MACRO_SCALP_QUALIFICATION_INVALIDATION_V2")
        )
        is True
    )
    assert MOD._is_current_contract(signal("MACRO_SCALP_V1", policy="LEGACY")) is False


def test_good_control_can_carry_management_hypothesis():
    row = MOD._classify(
        signal=signal(tp=1),
        baseline=base("TP1_FIRST", True),
        v4=None,
        rearm=None,
        compressed=None,
        impulse=None,
    )
    assert row["research_class"] == "GOOD"
    assert "MANAGEMENT_PROFILE_CANDIDATE" in row["secondary_hypotheses"]


def test_rearm_repair_is_strong_entry_geometry_evidence():
    row = MOD._classify(
        signal=signal(),
        baseline=base("STOP_FIRST", True),
        v4={"successor_outcome": "TP1_FIRST", "successor_archetype": "SWEEP_CHOCH_BOS"},
        rearm={"selected": {"ordered_replay": {"state": "TP1_FIRST"}}},
        compressed={"position": {"compressed": True}},
        impulse={"phase": "ACTIVE_CONTINUATION"},
    )
    assert row["research_class"] == "ENTRY_GEOMETRY_DEFECT"
    assert row["confidence"] == "STRONG"
    assert row["candidate_profile"] == "FRESH_GENERATION_REPAIR"


def test_v4_only_repair_remains_candidate():
    row = MOD._classify(
        signal=signal(),
        baseline=base("STOP_FIRST", True),
        v4={"successor_outcome": "TP1_FIRST", "successor_archetype": "CONFIRMED_HL_BOS_CONTINUATION"},
        rearm=None,
        compressed={"position": {"compressed": False}},
        impulse={"phase": "NO_RECENT_IMPULSE"},
    )
    assert row["research_class"] == "ENTRY_GEOMETRY_DEFECT"
    assert row["confidence"] == "CANDIDATE"


def test_initial_impulse_failure_is_alt_profile_hypothesis_not_blocker():
    row = MOD._classify(
        signal=signal(),
        baseline=base("STOP_FIRST", False),
        v4={"successor_outcome": "NO_TRADE"},
        rearm=None,
        compressed=None,
        impulse={"phase": "INITIAL_IMPULSE"},
    )
    assert row["research_class"] == "ALT_PROFILE"
    assert row["confidence"] == "HYPOTHESIS"
    assert row["candidate_profile"] == "INITIAL_IMPULSE_ALT_PROFILE_CANDIDATE"


def test_insufficient_failure_stays_unresolved():
    row = MOD._classify(
        signal=signal(),
        baseline=base("STOP_FIRST", False),
        v4={"successor_outcome": "NO_TRADE"},
        rearm=None,
        compressed={"position": {"compressed": True}},
        impulse={"phase": "ACTIVE_CONTINUATION"},
    )
    assert row["research_class"] == "UNRESOLVED"
    assert row["confidence"] == "UNRESOLVED"
    assert "COMPRESSED_STOP_EVIDENCE" in row["secondary_hypotheses"]


def test_compressed_stop_never_promotes_blocker_by_itself():
    row = MOD._classify(
        signal=signal(),
        baseline=base("STOP_FIRST", False),
        v4=None,
        rearm=None,
        compressed={"position": {"compressed": True}},
        impulse={"phase": "NO_RECENT_IMPULSE"},
    )
    assert row["research_class"] != "PROFILE_BLOCKER"
