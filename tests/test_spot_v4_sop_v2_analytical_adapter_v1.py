from __future__ import annotations

from copy import deepcopy
import hashlib
import json

import pytest

from screener_v33.spot_v4.sop_analysis_data_packet_v2 import SECTION_ORDER, build_packet
from screener_v33.spot_v4.sop_v2_analytical_adapter_v1 import (
    MODEL,
    TARGET_SECTIONS,
    apply_adapter,
    validate_adapted_packet,
)


def live_fixture():
    payload = {key: {"status": "COMPLETE", "fixture": key} for key in SECTION_ORDER}
    payload["technical_smc"] = {
        "status": "COMPLETE",
        "required_order": ["D1", "12H", "8H", "6H", "4H", "1H", "15M", "5M"],
        "timeframes": {"1H": {"status": "COMPLETE"}},
    }
    payload["candidate_stage_inputs"].update({"final_stage": None})
    payload["magnitude_inputs"].update({"bucket": None})
    payload["target_inputs"].update({"tp1": None, "tp2": None, "tp3": None})
    payload["hyper_pump_inputs"].update({"phase": None, "hyper_status": None})
    payload["invalidation_inputs"].update({"selected_invalidation": None})
    return payload


def packet_fixture(symbol="TESTUSDT"):
    return build_packet(
        symbol=symbol,
        live_data=live_fixture(),
        web_snapshot=None,
        generated_at="2026-09-25T09:00:00Z",
        generated_at_wib="2026-09-25T16:00:00+07:00",
    )


def row(signal_id, decision_at, symbol="TESTUSDT", future=False, outcome=False):
    base = {
        "model": "SPOT_V4_EXPECTED_MOVE_RESEARCH_V1",
        "schema_version": "1.0.0",
        "mode": "PRECALIBRATION",
        "identity": {
            "signal_id": signal_id,
            "opportunity_id": "UO-" + signal_id,
            "generation_id": "UG-" + signal_id,
            "plan_hash": "p-" + signal_id,
            "symbol": symbol,
        },
        "lane": "FAST",
        "expected_window": "0-6H",
        "minimum_edge_pct": 4.0,
        "base_case_pct": 8.0,
        "primary_case_pct": 12.0,
        "stretch_case_pct": 20.0,
        "magnitude_candidates": ["NORMAL", "STRONG"],
        "structural_target_evidence": [
            {"source": "24h", "price": 108.0, "room_pct": 8.0, "above_current": True}
        ],
        "continuation_capacity": {
            "state": "POSITIVE",
            "calibrated": False,
        },
        "evidence_quality": "MEDIUM",
        "capacity_evidence": {
            "d1_historical_extreme_context_pct": 55.0,
        },
        "historical_calibration": {
            "status": "NOT_AVAILABLE_PRECALIBRATION",
        },
        "provenance": {
            "feature_snapshot_sha256": "f" * 64,
            "feature_cutoff_at": "2026-09-25T08:59:59Z",
            "decision_at": decision_at,
            "future_data_read": future,
            "outcome_source_read": outcome,
            "paper_lifecycle_read": False,
            "current_market_read": False,
        },
        "authority": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "research_only": True,
        },
    }
    value = deepcopy(base)
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    value["expected_move_sha256"] = hashlib.sha256(raw).hexdigest()
    return value


def summary(rows):
    raw = "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode()
    return {
        "model": "SPOT_V4_EXPECTED_MOVE_RESEARCH_V1",
        "schema_version": "1.0.0",
        "mode": "PRECALIBRATION",
        "output_row_count": len(rows),
        "dataset_sha256": hashlib.sha256(raw).hexdigest(),
        "future_data_read": False,
        "outcome_source_read": False,
        "paper_lifecycle_read": False,
        "decision_authority": "NONE",
    }, hashlib.sha256(raw).hexdigest()


def test_adapter_enriches_only_five_sections_and_preserves_verdict_fields():
    packet = packet_fixture()
    rows = [row("BSP-OLD", "2026-09-25T07:00:00Z"), row("BSP-NEW", "2026-09-25T08:00:00Z")]
    meta, digest = summary(rows)
    before = deepcopy(packet)
    adapted = apply_adapter(packet=packet, a3_rows=rows, a3_summary=meta, a3_dataset_sha256=digest)
    validate_adapted_packet(adapted)

    for section in TARGET_SECTIONS:
        assert adapted[section]["analytical_research"]["adapter_model"] == MODEL
        assert adapted[section]["analytical_research"]["signal_id"] == "BSP-NEW"
        original_without_research = {k: v for k, v in adapted[section].items() if k != "analytical_research"}
        assert original_without_research == before[section]

    untouched = set(SECTION_ORDER) - set(TARGET_SECTIONS)
    for section in untouched:
        assert adapted[section] == before[section]

    assert adapted["candidate_stage_inputs"]["final_stage"] is None
    assert adapted["magnitude_inputs"]["bucket"] is None
    assert adapted["target_inputs"]["tp1"] is None
    assert adapted["hyper_pump_inputs"]["hyper_status"] is None
    assert adapted["invalidation_inputs"]["selected_invalidation"] is None
    assert adapted["sonar_context"] == before["sonar_context"]
    assert adapted["sonar_transition"] == before["sonar_transition"]


def test_target_and_magnitude_research_cannot_override_canonical_semantics():
    rows = [row("BSP-1", "2026-09-25T08:00:00Z")]
    meta, digest = summary(rows)
    adapted = apply_adapter(
        packet=packet_fixture(),
        a3_rows=rows,
        a3_summary=meta,
        a3_dataset_sha256=digest,
    )
    magnitude = adapted["magnitude_inputs"]["analytical_research"]
    target = adapted["target_inputs"]["analytical_research"]
    invalidation = adapted["invalidation_inputs"]["analytical_research"]

    assert magnitude["historically_calibrated"] is False
    assert magnitude["final_magnitude_bucket"] is None
    assert magnitude["magnitude_override_allowed"] is False
    assert target["these_are_not_tp_levels"] is True
    assert target["canonical_tp_override_allowed"] is False
    assert invalidation["a3_invalidation_evidence"] == "NOT_PROVIDED_BY_A3_PRECALIBRATION"
    assert invalidation["invalidation_override_allowed"] is False


def test_no_symbol_match_is_explicit_unavailable_and_never_fabricated():
    rows = [row("BSP-OTHER", "2026-09-25T08:00:00Z", symbol="OTHERUSDT")]
    meta, digest = summary(rows)
    adapted = apply_adapter(
        packet=packet_fixture(),
        a3_rows=rows,
        a3_summary=meta,
        a3_dataset_sha256=digest,
    )
    validate_adapted_packet(adapted)
    for section in TARGET_SECTIONS:
        research = adapted[section]["analytical_research"]
        assert research["status"] == "UNAVAILABLE"
        assert research["reason"] == "NO_EXACT_SYMBOL_MATCH_IN_FROZEN_A3_PRECALIBRATION"
    assert adapted["provenance"]["analytical_adapter"]["exact_symbol_match"] is False


@pytest.mark.parametrize(
    "future,outcome,error",
    [
        (True, False, "SOP_ANALYTICAL_ADAPTER_A3_ROW_FUTURE_READ_INVALID"),
        (False, True, "SOP_ANALYTICAL_ADAPTER_A3_ROW_OUTCOME_READ_INVALID"),
    ],
)
def test_contaminated_a3_prediction_fails_closed(future, outcome, error):
    rows = [row("BSP-1", "2026-09-25T08:00:00Z", future=future, outcome=outcome)]
    meta, digest = summary(rows)
    with pytest.raises(ValueError, match=error):
        apply_adapter(
            packet=packet_fixture(),
            a3_rows=rows,
            a3_summary=meta,
            a3_dataset_sha256=digest,
        )


def test_a3_dataset_hash_mismatch_fails_closed():
    rows = [row("BSP-1", "2026-09-25T08:00:00Z")]
    meta, digest = summary(rows)
    with pytest.raises(ValueError, match="SOP_ANALYTICAL_ADAPTER_A3_DATASET_HASH_MISMATCH"):
        apply_adapter(
            packet=packet_fixture(),
            a3_rows=rows,
            a3_summary=meta,
            a3_dataset_sha256="0" * 64,
        )


def test_adapted_packet_hash_is_self_consistent_and_outcome_free():
    rows = [row("BSP-1", "2026-09-25T08:00:00Z")]
    meta, digest = summary(rows)
    adapted = apply_adapter(
        packet=packet_fixture(),
        a3_rows=rows,
        a3_summary=meta,
        a3_dataset_sha256=digest,
    )
    validate_adapted_packet(adapted)
    provenance = adapted["provenance"]["analytical_adapter"]
    assert provenance["a2_outcome_read"] is False
    assert provenance["same_cohort_retuning"] is False
    assert provenance["decision_feedback_allowed"] is False
    assert len(adapted["provenance"]["packet_sha256"]) == 64
