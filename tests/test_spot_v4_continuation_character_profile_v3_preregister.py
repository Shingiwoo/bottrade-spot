from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "research" / "spot_v4_continuation_character_profile_v3_preregister.py"
V31 = ROOT / "research" / "fixtures" / "spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json"

spec = importlib.util.spec_from_file_location("continuation_profile_v3_prereg", SCRIPT)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_v31_only_preregistration_contract():
    result = MOD.build_preregistration(V31, observed_at="2026-09-20T03:30:00Z")
    assert result["outcome_source_read"] is False
    assert result["selection_uses_outcome"] is False
    assert result["feature_recomputed_after_outcome"] is False
    assert result["scope"]["generation_count"] == 163
    assert result["scope"]["full_plan_integrity_pass_count"] == 139
    assert result["scope"]["structure_provenance_available_count"] == 116
    assert result["scope"]["eligible_profile_row_count"] == 77
    assert result["chronological_split"]["development_count"] == 24
    assert result["chronological_split"]["holdout_count"] == 53


def test_only_htf_then_ltf_has_preregistered_sample_for_acceptance():
    result = MOD.build_preregistration(V31, observed_at="2026-09-20T03:30:00Z")
    assert result["profiles_eligible_for_outcome_acceptance_scoring"] == [
        MOD.PROFILE_HTF_SETUP_THEN_LTF_REACCEL
    ]
    p = result["profile_summary_pre_outcome"]
    assert p[MOD.PROFILE_HTF_SETUP_THEN_LTF_REACCEL] == {
        "development_routed": 12,
        "holdout_routed": 26,
        "total_routed": 38,
        "pre_outcome_sample_gate": True,
    }
    assert p[MOD.PROFILE_LTF_LEADS_HTF_CONFIRMATION]["development_routed"] == 4
    assert p[MOD.PROFILE_LTF_LEADS_HTF_CONFIRMATION]["holdout_routed"] == 8


def test_acceptance_is_frozen_before_outcome():
    assert MOD.ACCEPTANCE == {
        "baseline": "SAME_WINDOW_ALL_ELIGIBLE_STRUCTURED_CONTINUATION",
        "minimum_routed_each_window": 10,
        "minimum_decisive_each_window": 8,
        "minimum_tp1_first_rate_pct_each_window": 65.0,
        "minimum_tp1_rate_uplift_pp_each_window": 10.0,
        "pass_effect": "P3_RESEARCH_CANDIDATE_AVAILABLE_ONLY",
        "canonical_promotion_allowed": False,
        "runtime_mutation_allowed": False,
        "profile_blocker_promotion_allowed": False,
    }


def test_preregistered_rows_do_not_contain_outcome_fields():
    result = MOD.build_preregistration(V31, observed_at="2026-09-20T03:30:00Z")
    forbidden = {
        "mfe_pct", "mae_pct", "highest_tp_hit", "invalid_at", "first_hit_at",
        "exact_plan_outcome", "lifecycle", "research_class", "outcome",
    }

    def walk(value):
        if isinstance(value, dict):
            for key, child in value.items():
                assert key not in forbidden
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(result["rows"])


def test_classifier_uses_event_order_not_outcome():
    plan = {
        "structure_provenance": {
            "structure_provenance_complete": True,
            "native_forward_observability": True,
            "historical_reconstruction": False,
            "selection_uses_outcome": False,
            "entry_trigger_type": "CLOSED_5M_BREAKOUT",
            "entry_trigger_tf": "5m",
            "channels": [
                {
                    "channel": "internal_execution",
                    "fresh_bullish_choch_then_bos": True,
                    "bullish_bos_after_choch": {"event_at": "2026-09-20T01:10:00Z"},
                },
                {
                    "channel": "setup_structure",
                    "fresh_bullish_choch_then_bos": True,
                    "bullish_bos_after_choch": {"event_at": "2026-09-20T01:00:00Z"},
                },
            ],
        }
    }
    got = MOD.classify_character(plan)
    assert got["profile"] == MOD.PROFILE_HTF_SETUP_THEN_LTF_REACCEL
    assert got["structure_order"] == "SETUP_15M_THEN_INTERNAL_5M"


def test_v31_fixture_hash_is_pinned():
    import hashlib

    assert hashlib.sha256(V31.read_bytes()).hexdigest() == MOD.EXPECTED_V31_FIXTURE_SHA
    data = json.loads(V31.read_text())
    assert data["dataset_sha256"] == MOD.EXPECTED_V31_DATASET_SHA
