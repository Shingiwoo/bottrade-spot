from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_r4_1_target_depth_profile_evidence_v1.py"
SPEC = importlib.util.spec_from_file_location("r41", P)
assert SPEC and SPEC.loader
M = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = M
SPEC.loader.exec_module(M)


def fixture(*, decision="2026-09-28T10:00:30Z", profile_strategy="BREAKOUT", profile_evidence="2026-09-28T09:59:00Z"):
    plan = {
        "signal_id": "BSP-1",
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "symbol": "AAAUSDT",
        "side": "LONG",
        "lane": "FAST",
        "decision_at": decision,
        "entry_plan": {"entry_policy_id": "EP-1", "entry_reference": 100.0},
        "invalidation": {"structural_price": 95.0},
        "market_context": {"market_context_id": "MC-1"},
        "targets": [
            {"level": 1, "price": 104.0, "return_pct": 4.0, "rr": 2.0, "kind": "A", "source": "CANON"},
            {"level": 2, "price": 108.0, "return_pct": 8.0, "rr": 3.0, "kind": "B", "source": "CANON"},
            {"level": 3, "price": 112.0, "return_pct": 12.0, "rr": 4.0, "kind": "C", "source": "CANON"},
        ],
        "research_annotations": {
            "strategy_profile": {
                "status": "AVAILABLE_EXACT_IDENTITY",
                "profile_id": "FAST_EXPLOSIVE",
                "strategy_id": profile_strategy,
                "lane": "FAST",
                "evidence_as_of": profile_evidence,
                "used_for_decision": False,
                "source_evidence_status": "IDENTITY_EVIDENCE_VERIFIED",
                "source_reason_codes": ["EXACT_IDENTITY"],
            }
        },
    }
    plan_hash = M.digest(plan)
    ready = {
        "signal_id": "BSP-1",
        "canonical_ready": True,
        "immutable": True,
        "plan": plan,
        "plan_hash": plan_hash,
    }
    r4 = {
        "model": "SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1",
        "schema_version": "1.0.0",
        "status": "EXACT_PLAN_FROZEN",
        "signal_id": "BSP-1",
        "signal_plan_hash": plan_hash,
        "signal_plan_fingerprint_verified": True,
        "promotion_cohort_eligible": True,
        "origin_event_id": "O-1",
        "origin_primary_strategy": "BREAKOUT",
        "owner_cell": "FAST_BREAKOUT",
        "owner_lane": "FAST",
        "canonical_lane": "FAST",
        "promotion_semantics_eligible": True,
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "generation_instance_id": "GI-1",
        "market_context_id": "MC-1",
        "entry_plan_id": "EP-1",
        "entry_reference": 100.0,
        "structural_stop": 95.0,
        "legacy_paper_outcome_read": False,
        "outcome_feedback_to_strategy": False,
    }
    r4["registration_sha256"] = M.digest(r4)
    return r4, ready


def reg(*, activation="2026-09-28T09:00:00Z", **kwargs):
    r4, ready = fixture(**kwargs)
    return M.freeze_registration(
        r4=r4,
        ready=ready,
        activated_at=M.parse_dt(activation),
        registered_at=M.parse_dt("2026-09-28T10:01:00Z"),
    )


def bar(minute, high, low, close=100.0):
    base = int(datetime(2026, 9, 28, 10, minute, tzinfo=UTC).timestamp() * 1000)
    return {"open_ms": base, "close_ms": base + 59_999, "high": high, "low": low, "close": close}


def test_freeze_exact_targets_and_r5_eligibility():
    row = reg()
    assert row["r5_cohort_eligible"] is True
    assert row["target_count"] == 3
    assert [x["label"] for x in row["targets"]] == ["TP1", "TP2", "TP3"]
    assert row["profile"]["profile_evaluation_eligible"] is True
    assert row["network_fetch_by_r4_1"] is False


def test_pre_r41_is_validation_only():
    row = reg(activation="2026-09-28T10:01:00Z")
    assert row["r5_cohort_eligible"] is False


def test_profile_strategy_mismatch_is_saved_but_not_eligible():
    row = reg(profile_strategy="PULLBACK")
    assert row["profile"]["profile_id"] == "FAST_EXPLOSIVE"
    assert row["profile"]["profile_evaluation_eligible"] is False
    assert "PROFILE_STRATEGY_MISALIGNED_WITH_R3_OWNER" in row["profile"]["profile_evaluation_reason_codes"]


def test_postdecision_profile_evidence_not_eligible():
    row = reg(profile_evidence="2026-09-28T10:01:00Z")
    assert row["profile"]["profile_evaluation_eligible"] is False
    assert "PROFILE_EVIDENCE_NOT_CAUSAL_PRE_DECISION" in row["profile"]["profile_evaluation_reason_codes"]


def test_lane_cap_fails_closed():
    r4, ready = fixture()
    ready["plan"]["targets"].append({"level": 4, "price": 116.0})
    ready["plan_hash"] = M.digest(ready["plan"])
    r4["signal_plan_hash"] = ready["plan_hash"]
    r4.pop("registration_sha256")
    r4["registration_sha256"] = M.digest(r4)
    try:
        M.freeze_registration(
            r4=r4,
            ready=ready,
            activated_at=M.parse_dt("2026-09-28T09:00:00Z"),
            registered_at=M.parse_dt("2026-09-28T10:01:00Z"),
        )
    except RuntimeError as exc:
        assert str(exc) == "TARGET_LADDER_EXCEEDS_LANE_CAP"
    else:
        raise AssertionError("expected lane cap failure")


def test_tp3_leader_from_single_bar_without_stop():
    row = reg()
    state = M.advance_depth(row, None, [bar(1, 113.0, 99.0)])
    assert state["first_edge_outcome"] == "TP1_FIRST"
    assert state["highest_tp_hit"] == 3
    assert state["target_leader"] == "TP3"
    assert state["depth_terminal_reason"] == "ALL_DEFINED_TARGETS_HIT"
    assert [x["hit"] for x in state["target_hits"]] == [True, True, True]


def test_stop_first_has_no_target_leader():
    row = reg()
    state = M.advance_depth(row, None, [bar(1, 103.0, 94.0)])
    assert state["first_edge_outcome"] == "STOP_FIRST"
    assert state["highest_tp_hit"] == 0
    assert state["target_leader"] is None
    assert state["depth_terminal_reason"] == "STOP_BEFORE_TP1"


def test_same_bar_tp1_stop_is_ambiguous_and_does_not_credit_tp():
    row = reg()
    state = M.advance_depth(row, None, [bar(1, 105.0, 94.0)])
    assert state["first_edge_outcome"] == "AMBIGUOUS"
    assert state["highest_tp_hit"] == 0
    assert state["depth_ambiguous"] is True


def test_tp1_then_stop_preserves_tp1_as_leader():
    row = reg()
    first = M.advance_depth(row, None, [bar(1, 105.0, 99.0)])
    assert first["highest_tp_hit"] == 1
    second = M.advance_depth(row, first, [bar(2, 106.0, 94.0)])
    assert second["first_edge_outcome"] == "TP1_FIRST"
    assert second["highest_tp_hit"] == 1
    assert second["target_leader"] == "TP1"
    assert second["later_invalidation_at"] is not None
    assert second["depth_terminal_reason"] == "STRUCTURAL_STOP_AFTER_TP"


def test_tp1_then_tp2_and_stop_same_bar_is_depth_ambiguous_without_credit_tp2():
    row = reg()
    first = M.advance_depth(row, None, [bar(1, 105.0, 99.0)])
    second = M.advance_depth(row, first, [bar(2, 109.0, 94.0)])
    assert second["highest_tp_hit"] == 1
    assert second["target_leader"] == "TP1"
    assert second["depth_ambiguous"] is True
    assert second["depth_terminal_reason"] == "NEW_TARGET_AND_STOP_SAME_CLOSED_1M_ORDER_UNKNOWN"


def test_incremental_processing_does_not_duplicate_hit_times():
    row = reg()
    first = M.advance_depth(row, None, [bar(1, 105.0, 99.0)])
    hit_at = first["target_hits"][0]["hit_at"]
    second = M.advance_depth(row, first, [bar(2, 107.0, 99.0)])
    assert second["target_hits"][0]["hit_at"] == hit_at
    assert second["processed_bar_count_total"] == 2


def test_eligible_new_bars_excludes_decision_candle():
    row = reg()
    cached = [
        bar(0, 120.0, 90.0),
        bar(1, 103.0, 99.0),
        bar(2, 104.0, 99.0),
    ]
    rows, gap = M.eligible_new_bars(row, cached, {})
    assert gap is None
    assert [x["open_ms"] for x in rows] == [cached[1]["open_ms"], cached[2]["open_ms"]]


def test_cache_gap_fails_closed():
    row = reg()
    cached = [bar(2, 104.0, 99.0)]
    rows, gap = M.eligible_new_bars(row, cached, {})
    assert rows == []
    assert gap == "A2_CACHE_START_GAP"


def test_a2_join_requires_exact_plan_identity():
    row = reg()
    a2 = {
        "identity": {
            "signal_id": "BSP-1",
            "plan_hash": row["signal_plan_hash"],
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
        }
    }
    exact, status = M.validate_a2_row(row, a2)
    assert exact is not None
    assert status == "A2_EXACT_IDENTITY_PASS"
    a2["identity"]["plan_hash"] = "wrong"
    exact, status = M.validate_a2_row(row, a2)
    assert exact is None
    assert status == "A2_PLAN_HASH_MISMATCH"


def test_evaluation_row_contains_strategy_profile_target_depth_and_horizons():
    row = reg()
    depth = M.advance_depth(row, None, [bar(1, 109.0, 99.0)])
    a2 = {
        "identity": {
            "signal_id": "BSP-1",
            "plan_hash": row["signal_plan_hash"],
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
        },
        "row_sha256": "A2SHA",
        "horizons": {"1h": {"state": "MATURE_COMPLETE"}, "7d": {"state": "PARTIAL", "data_complete": False}},
        "thresholds": {"plus_4pct": {"status": "HIT"}},
    }
    out = M.build_evaluation_row(
        row,
        depth,
        r4_terminal={},
        r4_current={"outcome_state": "TP1_FIRST"},
        a2_row=a2,
        observed_at=M.parse_dt("2026-09-28T10:03:00Z"),
    )
    assert out["strategy"]["owner_cell"] == "FAST_BREAKOUT"
    assert out["profile"]["profile_id"] == "FAST_EXPLOSIVE"
    assert out["target_depth"]["target_leader"] == "TP2"
    assert out["multi_horizon"]["a2_status"] == "A2_EXACT_IDENTITY_PASS"
    assert out["single_evidence_path"] is True


def test_mutation_and_network_boundaries_are_zero():
    assert M.DECISION_AUTHORITY == "NONE"
    assert M.EXECUTION_EFFECT == "NONE"
    assert all(v is False for v in M.MUTATION_CONTRACT.values())


def test_r4_terminal_ahead_of_a2_cache_is_source_lag_not_failure():
    row = reg()
    depth = M.advance_depth(row, None, [bar(1, 103.0, 99.0)])
    out = M.build_evaluation_row(
        row,
        depth,
        r4_terminal={
            "outcome_state": "STOP_FIRST",
            "event_at": "2026-09-28T10:10:59.999Z",
            "evaluated_through": "2026-09-28T10:10:59.999Z",
        },
        r4_current={},
        a2_row=None,
        observed_at=M.parse_dt("2026-09-28T10:11:00Z"),
    )
    assert out["first_edge"]["r4_parity"] == "WAIT_A2_SOURCE_LAG"


def test_true_parity_mismatch_after_both_cover_event_is_failure():
    row = reg()
    depth = M.new_depth_state(row)
    depth.update({
        "first_edge_outcome": "TP1_FIRST",
        "first_edge_event_at": "2026-09-28T10:05:59.999Z",
        "evaluated_through": "2026-09-28T10:10:59.999Z",
    })
    out = M.build_evaluation_row(
        row,
        depth,
        r4_terminal={
            "outcome_state": "STOP_FIRST",
            "event_at": "2026-09-28T10:06:59.999Z",
            "evaluated_through": "2026-09-28T10:10:59.999Z",
        },
        r4_current={},
        a2_row=None,
        observed_at=M.parse_dt("2026-09-28T10:11:00Z"),
    )
    assert out["first_edge"]["r4_parity"] == "FAIL"
