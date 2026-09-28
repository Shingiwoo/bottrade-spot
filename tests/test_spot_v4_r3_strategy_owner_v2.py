from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_r3_strategy_owner_v2.py"
spec = importlib.util.spec_from_file_location("r3_owner", P)
assert spec and spec.loader
M = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = M
spec.loader.exec_module(M)


def c(cell, at="2026-09-28T10:00:00Z"):
    lane, strategy = M._split_cell(cell)
    return {
        "cell": cell,
        "lane": lane,
        "strategy": strategy,
        "origin_first_seen_at": at,
        "origin_valid_until": "2026-09-28T16:00:00Z",
        "pattern_completeness": M.PATTERN_COMPLETE,
        "full_match": True,
        "pattern_match": True,
        "selection_overlay_pass": True,
    }


def test_exact_lane_is_mandatory_no_cross_lane_fallback():
    out = M.select_owner([c("SWING_BREAKOUT")], canonical_lane="FAST")
    assert out["status"] == "WAIT_EXACT_LANE_ORIGIN"
    assert out["origin_primary_strategy"] is None


def test_fast_simultaneous_breakout_pullback_uses_rule_specificity_tiebreak():
    out = M.select_owner(
        [c("FAST_BREAKOUT"), c("FAST_PULLBACK")],
        canonical_lane="FAST",
    )
    assert out["owner_cell"] == "FAST_PULLBACK"
    assert out["origin_primary_strategy"] == "PULLBACK"


def test_chronology_precedes_rule_specificity():
    out = M.select_owner(
        [
            c("FAST_BREAKOUT", "2026-09-28T09:00:00Z"),
            c("FAST_PULLBACK", "2026-09-28T10:00:00Z"),
        ],
        canonical_lane="FAST",
    )
    assert out["owner_cell"] == "FAST_BREAKOUT"


def test_momentum_semantics_do_not_suppress_complete_family():
    out = M.select_owner(
        [
            c("MEDIUM_MOMENTUM", "2026-09-28T09:00:00Z"),
            c("MEDIUM_BREAKOUT", "2026-09-28T10:00:00Z"),
        ],
        canonical_lane="MEDIUM",
    )
    assert out["owner_cell"] == "MEDIUM_BREAKOUT"
    assert out["promotion_semantics_eligible"] is True


def test_momentum_alone_can_be_research_owner_but_promotion_blocked():
    out = M.select_owner([c("FAST_MOMENTUM")], canonical_lane="FAST")
    assert out["origin_primary_strategy"] == "MOMENTUM"
    assert out["status"] == "OWNER_RESOLVED_MOMENTUM_SEMANTICS_BLOCKED"
    assert out["promotion_semantics_eligible"] is False
    assert out["momentum_semantics_status"] == M.MOMENTUM_STATUS


def test_incomplete_overlay_is_not_owner_candidate():
    bad = c("FAST_BREAKOUT")
    bad["selection_overlay_pass"] = False
    out = M.select_owner([bad], canonical_lane="FAST")
    assert out["status"] == "WAIT_COMPLETE_ORIGIN_EVIDENCE"


def _phase_b_fixture(future_mfe=99.0):
    full = [
        {
            "cell": "FAST_BREAKOUT",
            "lane": "FAST",
            "strategy": "BREAKOUT",
            "symbol": "AAAUSDT",
            "snapshot_at": "2026-09-28T09:00:00Z",
            "lineage_valid_until": "2026-09-28T15:00:00Z",
            "pattern_completeness": M.PATTERN_COMPLETE,
            "future_mfe_pct": future_mfe,
        },
        {
            "cell": "FAST_PULLBACK",
            "lane": "FAST",
            "strategy": "PULLBACK",
            "symbol": "AAAUSDT",
            "snapshot_at": "2026-09-28T10:00:00Z",
            "lineage_valid_until": "2026-09-28T15:00:00Z",
            "pattern_completeness": M.PATTERN_COMPLETE,
            "future_mfe_pct": -future_mfe,
        },
    ]
    h6 = [
        {
            "signal_id": "HCA-1",
            "symbol": "AAAUSDT",
            "ready_at": "2026-09-28T11:00:00Z",
            "entry_state_lane": "FAST",
            "entry_state_strategy": "PULLBACK",
            "origin_strategy_matches": ["FAST_BREAKOUT", "FAST_PULLBACK"],
        }
    ]
    return full, h6


def test_phase_b_owner_is_invariant_to_future_mfe_mutation():
    full_a, h6 = _phase_b_fixture(99.0)
    full_b, _ = _phase_b_fixture(-12345.0)
    a = M.phase_b_replay(full_a, h6)
    b = M.phase_b_replay(full_b, h6)
    assert a["rows"][0]["owner_cell"] == "FAST_BREAKOUT"
    assert b["rows"][0]["owner_cell"] == "FAST_BREAKOUT"
    assert a["summary"]["future_mfe_used"] is False
    assert b["summary"]["future_mfe_used"] is False


def test_forward_owner_requires_r2_exact_ready_lineage():
    origins = [{
        "origin_event_id": "O1",
        "origin_strategy_matches": ["FAST_BREAKOUT"],
        "origin_strategy_evidence": [c("FAST_BREAKOUT")],
    }]
    ready = {
        "signals": [{
            "signal_id": "BSP-1",
            "plan": {"lane": "FAST"},
        }]
    }
    rows = M.forward_owner_rows(
        origins=origins,
        r2_lineage=[{
            "origin_event_id": "O1",
            "signal_id": "BSP-1",
            "status": "WAIT_EXACT_READY",
        }],
        ready_state=ready,
    )
    assert rows == []


def test_forward_owner_exact_ready_emits_sidecar_only():
    origins = [{
        "origin_event_id": "O1",
        "origin_strategy_matches": ["FAST_BREAKOUT"],
        "origin_strategy_evidence": [c("FAST_BREAKOUT")],
    }]
    ready = {
        "signals": [{
            "signal_id": "BSP-1",
            "plan": {"lane": "FAST"},
        }]
    }
    rows = M.forward_owner_rows(
        origins=origins,
        r2_lineage=[{
            "origin_event_id": "O1",
            "signal_id": "BSP-1",
            "status": "READY_EXACT_LINEAGE",
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "generation_instance_id": "GI-1",
            "market_context_id": "MC-1",
            "entry_plan_id": "EP-1",
        }],
        ready_state=ready,
    )
    assert len(rows) == 1
    row = rows[0]
    assert row["origin_primary_strategy"] == "BREAKOUT"
    assert row["decision_authority"] == "NONE"
    assert row["ready_mutation"] is False
    assert row["outcome_source_read"] is False


def test_no_mutation_authority():
    assert M.DECISION_AUTHORITY == "NONE"
    assert M.EXECUTION_EFFECT == "NONE"
    assert all(v is False for v in M.MUTATION_CONTRACT.values())
