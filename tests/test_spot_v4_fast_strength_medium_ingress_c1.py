"""C1 exact-generation ingress arbitration: FAST-only vs trusted multi-source.

Synthetic fixtures only. Historical STRK provenance is used as a source-layout
example, not as a fabricated replay of historical strategy matches.
"""
from copy import deepcopy
from unittest.mock import patch

from screener_v33.spot_v4.final_qualification_evidence_v1 import (
    _evidence_for_row,
    _freeze_verified_identity,
    classify_evidence_changes,
)

AS_OF = "2026-10-09T17:28:44Z"


def _entry(*sources):
    return {
        "opportunity_id": "UO-1150c024d5b0be438919",
        "generation_id": "UG-14a6ae929d7b37b376e7",
        "entry_policy_id": "EP-TEST-EXACT",
        "market_context_id": "MC-ba484d078a9aaa140564",
        "symbol": "STRKUSDT", "side": "LONG",
        "sources": list(sources),
        "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
    }


def _market():
    return {
        "opportunity_id": "UO-1150c024d5b0be438919",
        "market_context_id": "MC-ba484d078a9aaa140564",
        "market_data_as_of": AS_OF,
        "context_complete": True,
        "causal_boundary_verified": True,
    }


def _replay(sources, matches, *, compatibility=True, market=None, source_class=None, matrix_payload=None, extra_entry=None):
    # Frozen, already-closed candle facts and S2 HTF pass are supplied by
    # deterministic mocks, not by querying later spot candles.
    frame = {"status": "PASS", "complete": True, "causal_boundary_verified": True}
    entry = _entry(*sources)
    if source_class is not None:
        entry["source_class"] = source_class
    if extra_entry is not None:
        entry.update(extra_entry)
    with (
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1._facts_from_closed_frames",
            return_value=({"symbol": "STRKUSDT", "ema15_hold": 5}, {
                "status": "PASS", "closed_bar_cutoff_5m": "2026-10-09T17:24:59Z",
                "closed_bar_cutoff_15m": "2026-10-09T17:14:59Z",
                "market_data_as_of": AS_OF,
            }),
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.build_native_htf_structure",
            return_value=frame,
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.build_native_htf_invalidation_candidates",
            return_value=[],
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_matrix",
            return_value=(matrix_payload if matrix_payload is not None else {
                key: {"matched": True} for key in matches
            }),
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_lane_native_compatibility",
            return_value={
                "compatible": compatibility,
                "status": "PASS" if compatibility else "WAIT_HTF",
                "reason_codes": [] if compatibility else ["HTF_NOT_COMPATIBLE"],
            },
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1._context_compatible",
            return_value=(True, []),
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1._room_pct",
            return_value=(8.0, {"policy": "RESEARCH_ONLY"}),
        ),
    ):
        return _evidence_for_row(entry, market=market or _market(), client=object())


def test_c1_strk_mixed_source_can_reach_medium_pullback():
    row = _replay(["FAST_STRENGTH", "PURE_BS"], ["MEDIUM_PULLBACK"])
    assert row["lane_ingress_scope"] == "MULTI_SOURCE_FULL_MATRIX"
    assert row["candidate_lane"] == "MEDIUM"
    assert row["lane"] == "MEDIUM"
    assert row["strategy_id"] == "PULLBACK"
    assert row["causal_identity_verified"] is True
    assert row["evidence_status"] == "IDENTITY_EVIDENCE_VERIFIED"
    assert row["market_context_id"] == "MC-ba484d078a9aaa140564"
    assert row["future_source_read"] is False
    assert row["outcome_source_read"] is False
    assert row["ready_mutation"] is False


def test_c1_fast_strength_only_does_not_gain_medium_from_mock_matrix():
    row = _replay(["FAST_STRENGTH"], ["MEDIUM_PULLBACK", "SWING_MOMENTUM"])
    assert row["lane_ingress_scope"] == "FAST_STRENGTH_ONLY_FAST_CELLS"
    assert row["matched_cells"] == []
    assert row["lane"] is None
    assert row["evidence_status"] == "WAIT_STRATEGY_PROFILE"


def test_c1_untrusted_co_source_does_not_bypass_fast_only():
    row = _replay(["FAST_STRENGTH", "UNKNOWN_SOURCE"], ["MEDIUM_PULLBACK"])
    assert row["lane_ingress_scope"] == "FAST_STRENGTH_ONLY_FAST_CELLS"
    assert row["candidate_lane"] is None
    assert row["matched_cells"] == []


def test_c1_fresh_rotation_is_independently_valid_multi_source():
    row = _replay(["FAST_STRENGTH", "FRESH_ROTATION"], ["MEDIUM_PULLBACK"])
    assert row["lane_ingress_scope"] == "MULTI_SOURCE_FULL_MATRIX"
    assert row["lane"] == "MEDIUM"


def test_c1_mixed_source_keeps_frozen_fast_priority():
    row = _replay(["PURE_BS", "FAST_STRENGTH"], ["FAST_MOMENTUM", "MEDIUM_MOMENTUM"])
    assert row["lane_ingress_scope"] == "MULTI_SOURCE_FULL_MATRIX"
    assert row["candidate_lane"] == "FAST"
    assert row["primary_cell"] == "FAST_MOMENTUM"
    assert row["lane"] == "FAST"


def test_c1_medium_htf_negative_stays_wait_even_with_pure_bs():
    row = _replay(["FAST_STRENGTH", "PURE_BS"], ["MEDIUM_PULLBACK"], compatibility=False)
    assert row["candidate_lane"] == "MEDIUM"
    assert row["lane"] is None
    assert row["evidence_status"] == "WAIT_LANE_STRUCTURE"
    assert row["causal_identity_verified"] is False


def test_c1_market_context_mismatch_stays_wait_without_symbol_only_join():
    market = _market()
    market["market_context_id"] = "MC-OTHER"
    row = _replay(["FAST_STRENGTH", "PURE_BS"], ["MEDIUM_PULLBACK"], market=market)
    assert row["lane"] is None
    assert row["causal_identity_verified"] is False
    assert row["evidence_status"] == "WAIT_MARKET_CONTEXT"


def test_c1_first_exact_generation_identity_scope_is_immutable():
    first = _replay(["FAST_STRENGTH", "PURE_BS"], ["MEDIUM_PULLBACK"])
    current = _replay(["FAST_STRENGTH"], ["FAST_MOMENTUM"])
    assert first["generation_id"] == current["generation_id"]
    frozen = _freeze_verified_identity(current, first)
    assert frozen["lane"] == "MEDIUM"
    assert frozen["lane_ingress_scope"] == "MULTI_SOURCE_FULL_MATRIX"
    assert frozen["matched_cells"] == ["MEDIUM_PULLBACK"]
    assert frozen["identity_frozen"] is True
    assert frozen["ready_mutation"] is False


def test_c1_fresh_generation_does_not_inherit_prior_medium_thesis():
    first = _replay(["FAST_STRENGTH", "PURE_BS"], ["MEDIUM_PULLBACK"])
    current = _replay(["FAST_STRENGTH"], ["FAST_MOMENTUM"])
    current["generation_id"] = "UG-NEW"
    frozen = _freeze_verified_identity(current, first)
    assert frozen["causal_identity_verified"] is False
    assert frozen["evidence_status"] == "WAIT_INTEGRITY"
    assert "FROZEN_IDENTITY_BINDING_MISMATCH" in frozen["reason_codes"]


def test_c1_conflicting_family_wait_preserved_for_multi_source():
    row = _replay(["PURE_BS", "FAST_STRENGTH"], ["FAST_MOMENTUM", "MEDIUM_PULLBACK"])
    assert row["lane_ingress_scope"] == "MULTI_SOURCE_FULL_MATRIX"
    assert row["candidate_lane"] is None
    assert row["lane"] is None
    assert row["evidence_status"] == "WAIT_STRATEGY_PROFILE"
    assert "INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES" in row["reason_codes"]


def test_c1_exact_ingress_event_contains_asof_lane_and_cutoff_provenance():
    row = _replay(["FAST_STRENGTH", "PURE_BS"], ["MEDIUM_PULLBACK"])
    event = classify_evidence_changes(
        None, {"evaluated_at": "2026-10-09T17:28:46Z", "contexts": [row]}
    )[0]
    assert event["generation_id"] == "UG-14a6ae929d7b37b376e7"
    assert event["market_context_id"] == "MC-ba484d078a9aaa140564"
    assert event["entry_policy_id"] == "EP-TEST-EXACT"
    assert event["lane_ingress_scope"] == "MULTI_SOURCE_FULL_MATRIX"
    assert event["lane"] == "MEDIUM"
    assert event["matched_cells"] == ["MEDIUM_PULLBACK"]
    assert event["feature_closed_bar_cutoff_5m"] == "2026-10-09T17:24:59Z"
    assert event["feature_closed_bar_cutoff_15m"] == "2026-10-09T17:14:59Z"
    assert event["feature_closed_bar_cutoff_15m"] < row["evidence_as_of"]
    assert event["ready_mutation"] is False


def test_c1_ingress_change_is_an_event_only_if_unfrozen():
    earlier = _replay(["FAST_STRENGTH"], ["FAST_MOMENTUM"])
    later = _replay(["FAST_STRENGTH", "PURE_BS"], ["FAST_MOMENTUM"])
    prior = {"contexts": [earlier]}
    now = {"evaluated_at": "2026-10-09T17:28:47Z", "contexts": [later]}
    emitted = classify_evidence_changes(prior, now)
    assert len(emitted) == 1
    assert emitted[0]["lane_ingress_scope"] == "MULTI_SOURCE_FULL_MATRIX"
    frozen = _freeze_verified_identity(later, earlier)
    assert frozen["lane_ingress_scope"] == "FAST_STRENGTH_ONLY_FAST_CELLS"
    assert classify_evidence_changes(prior, {"contexts": [frozen]}) == []


def test_c1_contradictory_fast_only_source_class_fail_closed():
    row = _replay(["FAST_STRENGTH", "PURE_BS"], ["MEDIUM_PULLBACK"], source_class="FAST_STRENGTH_ONLY")
    assert row["lane_ingress_scope"] == "FAST_STRENGTH_ONLY_FAST_CELLS"
    assert row["lane"] is None
    assert row["evidence_status"] == "WAIT_STRATEGY_PROFILE"



def test_c3_mixed_source_asof_trace_captures_unmatched_medium_without_promoting_it():
    matrix = {
        "FAST_BREAKOUT": {"matched": True, "state": "MATCH", "reasons": []},
        "MEDIUM_PULLBACK": {
            "matched": False, "state": "NO_MATCH",
            "reasons": ["FAIL:rs_4h_vs_btc_pp:>=:2.0"],
        },
        "MEDIUM_TREND_FOLLOWING": {
            "matched": False, "state": "NO_MATCH",
            "reasons": ["FAIL:ema15_hold:>=:8"],
        },
        "SWING_PULLBACK": {
            "matched": False, "state": "NO_MATCH",
            "reasons": ["FAIL:rs_4h_vs_btc_pp:>=:3.0"],
        },
    }
    row = _replay(["FAST_STRENGTH", "PURE_BS"], ["FAST_BREAKOUT"], matrix_payload=matrix)
    trace = row["lane_conversion_diagnostics"]
    assert row["lane"] == "FAST"
    assert row["primary_cell"] == "FAST_BREAKOUT"
    assert trace["source_ingress_scope"] == "MULTI_SOURCE_FULL_MATRIX"
    assert trace["all_matched_cells_before_ingress"] == ["FAST_BREAKOUT"]
    assert trace["matched_cells_after_ingress"] == ["FAST_BREAKOUT"]
    assert trace["suppressed_by_fast_only_ingress"] == []
    assert trace["reviewable_unmatched_reasons"]["MEDIUM_PULLBACK"] == [
        "FAIL:rs_4h_vs_btc_pp:>=:2.0"
    ]
    assert trace["reviewable_unmatched_reasons"]["MEDIUM_TREND_FOLLOWING"] == [
        "FAIL:ema15_hold:>=:8"
    ]
    assert trace["evidence_as_of"] == AS_OF
    assert trace["outcome_source_read"] is False
    assert trace["canonical_owner_mutation"] is False
    assert trace["ready_mutation"] is False


def test_c3_fast_only_trace_retains_suppressed_medium_without_promoting():
    row = _replay(["FAST_STRENGTH"], ["FAST_MOMENTUM", "MEDIUM_PULLBACK"])
    assert row["lane"] == "FAST"
    trace = row["lane_conversion_diagnostics"]
    assert trace["all_matched_cells_before_ingress"] == ["FAST_MOMENTUM", "MEDIUM_PULLBACK"]
    assert trace["matched_cells_after_ingress"] == ["FAST_MOMENTUM"]
    assert trace["suppressed_by_fast_only_ingress"] == ["MEDIUM_PULLBACK"]
    assert trace["source_ingress_scope"] == "FAST_STRENGTH_ONLY_FAST_CELLS"


def test_c3_reversal_never_becomes_reviewable_or_eligible():
    row = _replay(
        ["FAST_STRENGTH", "PURE_BS"],
        ["MEDIUM_REVERSAL_EXHAUSTION"],
    )
    assert row["lane"] is None
    assert row["matched_cells"] == ["MEDIUM_REVERSAL_EXHAUSTION"]
    assert row["evidence_status"] == "WAIT_STRATEGY_PROFILE"
    assert row["lane_conversion_diagnostics"]["under_specified_reversal_matches"] == [
        "MEDIUM_REVERSAL_EXHAUSTION"
    ]


def test_c3_trace_frozen_asof_per_generation_and_unchanged_by_future_outcome():
    first = _replay(["FAST_STRENGTH", "PURE_BS"], ["MEDIUM_PULLBACK"])
    newer = _replay(
        ["FAST_STRENGTH", "PURE_BS"],
        ["FAST_BREAKOUT"],
        extra_entry={"future_tp1_first": True, "future_7d_pnl": 200},
    )
    assert newer["lane"] == "FAST"
    frozen = _freeze_verified_identity(newer, first)
    assert frozen["lane"] == "MEDIUM"
    assert frozen["lane_conversion_diagnostics"] == first["lane_conversion_diagnostics"]
    assert "future_tp1_first" not in str(frozen["lane_conversion_diagnostics"])
    assert "future_7d_pnl" not in str(frozen["lane_conversion_diagnostics"])
    assert frozen["ready_mutation"] is False


def test_c3_first_asof_event_keeps_matrix_failures_without_duplicate_journal():
    row = _replay(["FAST_STRENGTH", "PURE_BS"], ["FAST_BREAKOUT"], matrix_payload={
        "FAST_BREAKOUT": {"matched": True},
        "MEDIUM_PULLBACK": {"matched": False, "reasons": ["FAIL:rs_4h_vs_btc_pp:>=:2.0"]},
    })
    state = {"evaluated_at": "2026-10-09T17:28:46Z", "contexts": [row]}
    events = classify_evidence_changes(None, state)
    assert len(events) == 1
    assert events[0]["lane_conversion_diagnostics"]["reviewable_unmatched_reasons"]["MEDIUM_PULLBACK"]
    assert events[0]["feature_closed_bar_cutoff_5m"] == "2026-10-09T17:24:59Z"
    assert events[0]["feature_closed_bar_cutoff_15m"] == "2026-10-09T17:14:59Z"
    assert classify_evidence_changes(state, state) == []


def test_p3_pre_arbitration_keeps_all_lane_hypotheses_before_global_owner():
    row = _replay(
        ["PURE_BS", "FAST_STRENGTH"],
        ["FAST_MOMENTUM", "MEDIUM_MOMENTUM", "SWING_MOMENTUM"],
    )
    diag = row["lane_conversion_diagnostics"]["pre_arbitration_lane_native_diagnostics"]
    assert diag["evaluated_before_global_arbitration"] is True
    assert diag["single_canonical_owner_preserved"] is True
    assert diag["decision_authority"] == "NONE"
    assert diag["ready_mutation"] is False
    assert row["candidate_lane"] == "FAST"
    assert row["lane"] == "FAST"

    assert diag["lanes"]["FAST"]["matched_cells"] == ["FAST_MOMENTUM"]
    assert diag["lanes"]["FAST"]["verdict"] == "MATRIX_HYPOTHESIS_VALID_NATIVE_GATE_NOT_REQUIRED"
    assert diag["lanes"]["MEDIUM"]["matched_cells"] == ["MEDIUM_MOMENTUM"]
    assert diag["lanes"]["MEDIUM"]["verdict"] == "NATIVE_COMPATIBLE"
    assert diag["lanes"]["SWING"]["matched_cells"] == ["SWING_MOMENTUM"]
    assert diag["lanes"]["SWING"]["verdict"] == "NATIVE_COMPATIBLE"
    assert diag["lanes"]["SWING"]["complete_swing_contract"] is False
    assert diag["lanes"]["SWING"]["weekly_bias_evaluated_here"] is False
    assert diag["lanes"]["SWING"]["entry_trigger_4h_evaluated_here"] is False


def test_p3_global_family_conflict_does_not_erase_lane_local_fast_diagnostic():
    row = _replay(
        ["PURE_BS", "FAST_STRENGTH"],
        ["FAST_MOMENTUM", "MEDIUM_PULLBACK"],
    )
    assert row["candidate_lane"] is None
    assert row["evidence_status"] == "WAIT_STRATEGY_PROFILE"
    diag = row["lane_conversion_diagnostics"]["pre_arbitration_lane_native_diagnostics"]
    assert diag["lanes"]["FAST"]["matched"] is True
    assert diag["lanes"]["FAST"]["lane_local_primary_cell"] == "FAST_MOMENTUM"
    assert diag["lanes"]["MEDIUM"]["matched"] is True
    assert diag["lanes"]["MEDIUM"]["lane_local_primary_cell"] == "MEDIUM_PULLBACK"
    assert diag["canonical_owner_mutation"] is False


def test_p3_fast_strength_only_ingress_still_suppresses_nonfast_before_diagnostic():
    row = _replay(
        ["FAST_STRENGTH"],
        ["FAST_MOMENTUM", "MEDIUM_MOMENTUM", "SWING_MOMENTUM"],
    )
    diag = row["lane_conversion_diagnostics"]["pre_arbitration_lane_native_diagnostics"]
    assert row["lane_ingress_scope"] == "FAST_STRENGTH_ONLY_FAST_CELLS"
    assert diag["lanes"]["FAST"]["matched"] is True
    assert diag["lanes"]["MEDIUM"]["verdict"] == "NOT_MATCHED"
    assert diag["lanes"]["SWING"]["verdict"] == "NOT_MATCHED"
    assert set(row["lane_conversion_diagnostics"]["suppressed_by_fast_only_ingress"]) == {
        "MEDIUM_MOMENTUM", "SWING_MOMENTUM"
    }


def test_p3_event_carries_pre_arbitration_lane_diagnostics_without_authority():
    row = _replay(
        ["PURE_BS", "FAST_STRENGTH"],
        ["FAST_MOMENTUM", "MEDIUM_MOMENTUM", "SWING_MOMENTUM"],
    )
    event = classify_evidence_changes(
        None, {"evaluated_at": "2026-10-09T17:28:46Z", "contexts": [row]}
    )[0]
    diag = event["lane_conversion_diagnostics"]["pre_arbitration_lane_native_diagnostics"]
    assert diag["decision_authority"] == "NONE"
    assert diag["execution_effect"] == "NONE"
    assert diag["paper_mutation"] is False
    assert diag["be_mutation"] is False
    assert diag["live_order_change"] is False
