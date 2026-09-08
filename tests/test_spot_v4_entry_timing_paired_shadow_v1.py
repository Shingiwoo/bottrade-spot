from copy import deepcopy

from screener_v33.spot_v4.entry_timing_paired_shadow_v1 import build_entry_timing_pair


def _provenance():
    return {
        "model": "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1",
        "decision_at": "2026-09-08T10:30:00Z",
        "entry_trigger_tf": "5m",
        "entry_trigger_type": "CLOSED_5M_BREAKOUT",
        "secondary_configured_tf": "15m",
        "secondary_confirmation_tf": "15m",
        "secondary_confirmation_type": "EMA13_15M_ACCEPTANCE",
        "secondary_confirmation_at": "2026-09-08T10:25:00Z",
        "secondary_confirmation_price": 104.0,
        "provenance_sha256": "fixture-provenance",
        "channels": [
            {
                "timeframe": "15m",
                "bullish_choch": {
                    "event_id": "15m-choch",
                    "event_at": "2026-09-08T10:00:00Z",
                    "price": 100.0,
                    "kind": "CHOCH",
                },
                "bullish_bos_after_choch": {
                    "event_id": "15m-bos",
                    "event_at": "2026-09-08T10:15:00Z",
                    "price": 101.0,
                    "kind": "BOS",
                },
            },
            {
                "timeframe": "5m",
                "bullish_choch": {
                    "event_id": "5m-choch",
                    "event_at": "2026-09-08T10:16:00Z",
                    "price": 101.2,
                    "kind": "CHOCH",
                },
                "bullish_bos_after_choch": {
                    "event_id": "5m-bos",
                    "event_at": "2026-09-08T10:20:00Z",
                    "price": 102.0,
                    "kind": "BOS",
                },
            },
        ],
    }


def _build(lane="FAST", provenance=None, context_1h=None):
    return build_entry_timing_pair(
        lane=lane,
        decision_at="2026-09-08T10:30:00Z",
        structure_provenance=provenance or _provenance(),
        factual_entry_at="2026-09-08T10:25:00Z",
        factual_entry_price=104.0,
        factual_trigger_at="2026-09-08T10:21:00Z",
        factual_trigger_price=102.5,
        factual_ready_at="2026-09-08T10:25:00Z",
        factual_fill_at="2026-09-08T10:26:00Z",
        factual_fill_price=104.2,
        context_1h=context_1h,
        identity={"detection_id": "DET-1", "generation_id": "GEN-1"},
    )


def test_fast_and_medium_are_eligible_and_swing_is_excluded():
    assert _build("FAST")["eligible"] is True
    assert _build("MEDIUM")["eligible"] is True
    swing = _build("SWING")
    assert swing["eligible"] is False
    assert swing["alternative"]["state"] == "OUT_OF_SCOPE"
    assert swing["exclusion_reason"] == "LANE_OUT_OF_SCOPE"


def test_15m_structure_owns_alternative_and_5m_refines_execution():
    row = _build()
    assert row["alternative"]["state"] == "ENTRY_WINDOW_OPEN"
    assert row["alternative"]["15m_structure"]["structure_valid_at"] == "2026-09-08T10:15:00Z"
    assert row["alternative"]["candidate_entry_at"] == "2026-09-08T10:16:00Z"
    assert row["alternative"]["candidate_entry_source"] == "STRUCTURE_PROVENANCE_5M"
    assert row["comparison"]["alternative_is_earlier"] is True
    assert row["comparison"]["entry_improvement_pct_long"] > 0


def test_future_15m_bos_is_rejected():
    provenance = _provenance()
    provenance["channels"][0]["bullish_bos_after_choch"]["event_at"] = "2026-09-08T10:31:00Z"
    row = _build(provenance=provenance)
    assert row["alternative"]["state"] == "EVIDENCE_MISSING"
    assert "MISSING_CAUSAL_15M_BOS" in row["alternative"]["reasons"]


def test_5m_event_before_15m_structure_cannot_refine():
    provenance = _provenance()
    provenance["channels"][1]["bullish_choch"]["event_at"] = "2026-09-08T10:10:00Z"
    provenance["channels"][1]["bullish_bos_after_choch"]["event_at"] = "2026-09-08T10:14:00Z"
    row = build_entry_timing_pair(
        lane="FAST",
        decision_at="2026-09-08T10:30:00Z",
        structure_provenance=provenance,
    )
    assert row["alternative"]["state"] == "EVIDENCE_MISSING"
    assert "MISSING_CAUSAL_5M_REFINEMENT_AFTER_15M_STRUCTURE" in row["alternative"]["reasons"]


def test_explicit_factual_5m_trigger_can_refine_without_inference():
    provenance = _provenance()
    provenance["channels"][1]["bullish_choch"]["event_at"] = "2026-09-08T10:10:00Z"
    provenance["channels"][1]["bullish_bos_after_choch"]["event_at"] = "2026-09-08T10:14:00Z"
    row = _build(provenance=provenance)
    assert row["alternative"]["candidate_entry_at"] == "2026-09-08T10:21:00Z"
    assert row["alternative"]["candidate_entry_source"] == "FACTUAL_PRODUCTION_5M_TRIGGER"


def test_missing_1h_context_never_blocks_alternative():
    no_context = _build(context_1h=None)
    with_context = _build(context_1h={"trend": "UP", "observed_at": "2026-09-08T10:00:00Z"})
    assert no_context["alternative"]["state"] == "ENTRY_WINDOW_OPEN"
    assert no_context["alternative"]["context_1h"]["blocking"] is False
    assert with_context["alternative"]["state"] == "ENTRY_WINDOW_OPEN"
    assert with_context["alternative"]["context_1h"]["blocking"] is False


def test_output_is_deterministic_and_inputs_are_not_mutated():
    provenance = _provenance()
    before = deepcopy(provenance)
    first = _build(provenance=provenance)
    second = _build(provenance=provenance)
    assert first == second
    assert first["shadow_sha256"] == second["shadow_sha256"]
    assert provenance == before


def test_safety_contract_is_observation_only():
    row = _build()
    assert row["execution_effect"] == "NONE"
    assert row["production_mutation"] is False
    assert row["strategy_mutation"] is False
    assert row["ready_mutation"] is False
    assert row["paper_execution_mutation"] is False
    assert row["telegram_mutation"] is False
    assert row["live_order_change"] is False
    assert row["selection_uses_outcome"] is False
