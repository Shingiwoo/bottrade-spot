from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "research" / "spot_v4_continuation_character_profile_v3_score.py"
spec = importlib.util.spec_from_file_location("continuation_profile_v3_score", SCRIPT)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def stats(routed, decisive, tp1, stop, rate):
    return {
        "routed": routed,
        "decisive": decisive,
        "tp1_first": tp1,
        "stop_first": stop,
        "other": routed - decisive,
        "state_counts": {},
        "tp1_first_rate_pct_decisive": rate,
        "median_mfe_pct": None,
        "median_mae_pct": None,
    }


def acceptance():
    return {
        "minimum_routed_each_window": 10,
        "minimum_decisive_each_window": 8,
        "minimum_tp1_first_rate_pct_each_window": 65.0,
        "minimum_tp1_rate_uplift_pp_each_window": 10.0,
        "pass_effect": "P3_RESEARCH_CANDIDATE_AVAILABLE_ONLY",
    }


def test_acceptance_requires_both_windows():
    got = MOD.evaluate_acceptance(
        development=stats(12, 12, 9, 3, 75.0),
        holdout=stats(20, 20, 14, 6, 70.0),
        development_baseline=stats(24, 24, 13, 11, 54.166667),
        holdout_baseline=stats(50, 50, 28, 22, 56.0),
        acceptance=acceptance(),
    )
    assert got["passed"] is True

    bad = MOD.evaluate_acceptance(
        development=stats(12, 12, 9, 3, 75.0),
        holdout=stats(20, 20, 12, 8, 60.0),
        development_baseline=stats(24, 24, 13, 11, 54.166667),
        holdout_baseline=stats(50, 50, 28, 22, 56.0),
        acceptance=acceptance(),
    )
    assert bad["passed"] is False


def test_uplift_gate_is_independent_from_absolute_rate_gate():
    got = MOD.evaluate_acceptance(
        development=stats(12, 12, 9, 3, 75.0),
        holdout=stats(20, 20, 14, 6, 70.0),
        development_baseline=stats(24, 24, 16, 8, 66.666667),
        holdout_baseline=stats(50, 50, 31, 19, 62.0),
        acceptance=acceptance(),
    )
    assert got["development"]["gates"]["tp1_rate_gate"] is True
    assert got["development"]["gates"]["uplift_gate"] is False
    assert got["holdout"]["gates"]["tp1_rate_gate"] is True
    assert got["holdout"]["gates"]["uplift_gate"] is False
    assert got["passed"] is False


def test_scorer_pins_preregister_and_v32_files():
    assert MOD.PREREG_COMMIT == "fd61d180c9f2d725b7bb6dea3717571475d392bf"
    assert len(MOD.EXPECTED_PREREG_FILE_SHA) == 64
    assert len(MOD.EXPECTED_V32_FILE_SHA) == 64


def test_safety_never_promotes_runtime():
    assert MOD.SAFETY["authority"] == "RESEARCH_ONLY"
    assert MOD.SAFETY["profile_identity_recomputed_after_outcome"] is False
    assert MOD.SAFETY["runtime_mutation"] is False
    assert MOD.SAFETY["ready_mutation"] is False
    assert MOD.SAFETY["profile_blocker_promoted"] is False


def test_frozen_score_fixture_reproduces_no_profile_pass():
    import json

    prereg = ROOT / "research" / "fixtures" / "spot_v4_continuation_character_profile_v3_preregister.json"
    v32 = ROOT / "research" / "fixtures" / "spot_v4_p2_v3_2_owner_aware_outcome_failure_decomposition_v1.json"
    frozen = ROOT / "research" / "fixtures" / "spot_v4_continuation_character_profile_v3_score.json"

    got = MOD.score(prereg, v32, observed_at="2026-09-20T03:40:00Z")
    expected = json.loads(frozen.read_text())

    assert got["dataset_sha256"] == (
        "013bbaa47ccad31dcdcd79f3e03822e3968e8af070f34464b142c53ab2e83fd5"
    )
    assert got["dataset_sha256"] == expected["dataset_sha256"]
    assert got["summary"]["passed_profile_count"] == 0
    assert got["summary"]["p3_research_candidate_available"] is False
    assert got["summary"]["p3_implementation_allowed"] is False

    dev = got["summary"]["baseline"]["DEVELOPMENT"]
    hold = got["summary"]["baseline"]["HOLDOUT"]
    assert dev["tp1_first"] == 5 and dev["stop_first"] == 19
    assert hold["tp1_first"] == 10 and hold["stop_first"] == 42

    candidate = got["acceptance_results"]["HTF_SETUP_THEN_LTF_REACCEL"]
    assert candidate["passed"] is False
    assert candidate["development"]["profile_stats"]["tp1_first_rate_pct_decisive"] == 25.0
    assert candidate["development"]["tp1_rate_uplift_pp"] == 4.166667
    assert candidate["holdout"]["profile_stats"]["tp1_first_rate_pct_decisive"] == 26.923077
    assert candidate["holdout"]["tp1_rate_uplift_pp"] == 7.692308


def test_score_fixture_file_hash_is_frozen():
    import hashlib

    frozen = ROOT / "research" / "fixtures" / "spot_v4_continuation_character_profile_v3_score.json"
    assert hashlib.sha256(frozen.read_bytes()).hexdigest() == (
        "b3bd65f2f2911b6ed320604fcaec640f25a3d354dd5a1e6e85a58b0c67dcefb5"
    )
