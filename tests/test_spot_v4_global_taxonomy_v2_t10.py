from __future__ import annotations

import hashlib
import json

import pytest

from screener_v33.spot_v4.global_taxonomy_v2_t10 import (
    build_t10_exhaustive_gate,
    evaluate_exhaustive_maintenance,
)


def _sha(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def _artifacts():
    version = "GLOBAL_TAXONOMY_V2_TEST"
    t1 = {
        "counts": {"active_universe": 2},
        "registry": [
            {"symbol": "AAAUSDT", "active_at_snapshot": True},
            {"symbol": "BBBUSDT", "active_at_snapshot": True},
        ],
    }
    t45_registry = [
        {
            "symbol": "AAAUSDT",
            "active_at_snapshot": True,
            "canonical": True,
            "resolution_status": "CLASSIFIED_ROTATION_ELIGIBLE",
        },
        {
            "symbol": "BBBUSDT",
            "active_at_snapshot": True,
            "canonical": True,
            "resolution_status": "EXPLICITLY_EXCLUDED",
        },
    ]
    t45 = {
        "taxonomy_version": version,
        "snapshot_at": "2026-10-05T23:59:59.999Z",
        "counts": {
            "active_universe": 2,
            "classified": 1,
            "explicitly_excluded": 1,
            "resolved": 2,
            "pending_canonical_review": 0,
        },
        "coverage": {
            "universe_resolution_coverage_pct": 100.0,
            "taxonomy_classification_coverage_pct": 100.0,
        },
        "canonical_gaps": [],
        "registry": t45_registry,
        "exhaustive": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    taxonomy = {
        "model": "TEST_PRIMARY",
        "schema_version": "1.0.0",
        "taxonomy_version": version,
        "membership_policy": "PRIMARY_ONLY",
        "secondary_membership_effect": "CONTEXT_ONLY_NO_BREADTH_DENOMINATOR",
        "coverage_complete": True,
        "exhaustive": False,
        "excluded_symbols": ["BBBUSDT"],
        "active_anchor_only_symbols": [],
        "external_anchor_symbols": ["BTCUSDT"],
        "sectors": {
            "DEFI": {"label": "DeFi", "symbols": ["AAAUSDT"]},
            "BTC_CORE": {"label": "Bitcoin", "symbols": []},
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    taxonomy_hash = _sha(taxonomy)
    t6 = {
        "taxonomy_version": version,
        "taxonomy_exhaustive": False,
        "primary_breadth_taxonomy": taxonomy,
        "primary_breadth_taxonomy_sha256": taxonomy_hash,
        "counts": {
            "active_universe": 2,
            "rotation_eligible_primary_members": 1,
            "explicitly_excluded": 1,
        },
        "audits": {
            "primary_member_count_equals_rotation_eligible": True,
            "primary_member_sum_equals_unique_members": True,
            "primary_double_count_count": 0,
            "secondary_used_in_breadth_denominator": False,
            "excluded_overlap_primary": [],
            "active_anchor_overlap_primary": [],
            "external_anchor_overlap_primary": [],
            "other_bucket_present": False,
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    audited = [
        {**row, "taxonomy_confidence": "HIGH", "confidence_status": "T7_AUDITED"}
        for row in t45_registry
    ]
    t7 = {
        "taxonomy_version": version,
        "t7_status": "PASS",
        "taxonomy_exhaustive": False,
        "counts": {
            "active_universe": 2,
            "audited_active_rows": 2,
            "provenance_failures": 0,
        },
        "metrics": {
            "confidence_coverage_pct": 100.0,
            "provenance_completeness_pct": 100.0,
        },
        "gates": {
            "all_active_rows_audited": True,
            "provenance_complete": True,
            "high_plus_medium_threshold_pass": True,
            "low_threshold_pass": True,
            "external_anchor_audit_pass": True,
        },
        "audited_registry": audited,
        "audited_anchor_registry": [
            {
                "symbol": "BTCUSDT",
                "taxonomy_confidence": "HIGH",
                "confidence_status": "T7_AUDITED",
            }
        ],
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    t8 = {
        "t8_status": "PASS",
        "history_manifest_audit_pass": True,
        "taxonomy_frozen_single_version": True,
        "historical_market_no_lookahead_all": True,
        "future_outcome_read_any": False,
        "historical_unclassified_max": 0,
        "all_daily_audits_pass": True,
        "taxonomy_exhaustive": False,
        "taxonomy_hashes": [taxonomy_hash],
        "sector_replay_sha256": "REPLAY123",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    t9 = {
        "taxonomy_version": version,
        "t9_status": "PASS",
        "negative_controls_all_pass": True,
        "negative_control_count": 2,
        "negative_control_pass_count": 2,
        "controls": {
            "a": {"pass": True},
            "b": {"pass": True},
        },
        "taxonomy_exhaustive": False,
        "taxonomy_sha256": taxonomy_hash,
        "source_t8_replay_sha256": "REPLAY123",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    return t1, t45, t6, t7, t8, t9


def test_t10_promotes_only_after_all_gates_pass():
    t1, t45, t6, t7, t8, t9 = _artifacts()
    out = build_t10_exhaustive_gate(
        t1=t1, t45=t45, t6=t6, t7=t7, t8=t8, t9=t9
    )
    assert out["t10_status"] == "PASS"
    assert out["taxonomy_exhaustive"] is True
    assert all(out["gates"].values())
    assert out["counts"]["resolved"] == 2
    assert out["counts"]["pending"] == 0
    assert out["primary_breadth_taxonomy"]["exhaustive"] is True
    assert out["source_pre_t10_taxonomy_sha256"] != out["final_exhaustive_taxonomy_sha256"]
    assert all(row["taxonomy_confidence"] == "HIGH" for row in out["final_registry"])
    assert out["decision_authority"] == "NONE"
    assert out["execution_effect"] == "NONE"


def test_t10_rejects_failed_t9():
    t1, t45, t6, t7, t8, t9 = _artifacts()
    t9["t9_status"] = "FAIL"
    t9["negative_controls_all_pass"] = False
    with pytest.raises(ValueError, match="t9_negative_controls_pass"):
        build_t10_exhaustive_gate(
            t1=t1, t45=t45, t6=t6, t7=t7, t8=t8, t9=t9
        )


def test_t10_rejects_t8_taxonomy_hash_mismatch():
    t1, t45, t6, t7, t8, t9 = _artifacts()
    t8["taxonomy_hashes"] = ["wrong"]
    with pytest.raises(ValueError, match="t8_historical_replay_pass"):
        build_t10_exhaustive_gate(
            t1=t1, t45=t45, t6=t6, t7=t7, t8=t8, t9=t9
        )


def test_t10_rejects_authority_boundary_change():
    t1, t45, t6, t7, t8, t9 = _artifacts()
    t9["execution_effect"] = "READY"
    with pytest.raises(ValueError, match="authority_boundary_intact"):
        build_t10_exhaustive_gate(
            t1=t1, t45=t45, t6=t6, t7=t7, t8=t8, t9=t9
        )


def test_new_listing_invalidates_exhaustive_until_reviewed():
    t1, t45, t6, t7, t8, t9 = _artifacts()
    final = build_t10_exhaustive_gate(
        t1=t1, t45=t45, t6=t6, t7=t7, t8=t8, t9=t9
    )
    current = {
        "counts": {"active_universe": 3},
        "registry": [
            {"symbol": "AAAUSDT", "active_at_snapshot": True},
            {"symbol": "BBBUSDT", "active_at_snapshot": True},
            {"symbol": "NEWUSDT", "active_at_snapshot": True},
        ],
    }
    state = evaluate_exhaustive_maintenance(final_t10=final, current_t1=current)
    assert state["taxonomy_exhaustive"] is False
    assert state["status"] == "PENDING_CLASSIFICATION"
    assert state["pending_active_symbols"] == ["NEWUSDT"]

    state_same = evaluate_exhaustive_maintenance(final_t10=final, current_t1=t1)
    assert state_same["taxonomy_exhaustive"] is True
    assert state_same["pending_active_count"] == 0
