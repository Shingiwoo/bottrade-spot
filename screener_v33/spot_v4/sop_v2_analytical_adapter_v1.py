from __future__ import annotations

"""S1 SOP V2 Analytical Adapter V1.

Adds frozen A3/F2 PRECALIBRATION evidence to an already-built
SOP_ANALYSIS_DATA_PACKET_V2. The adapter is deliberately non-decisional:
it does not alter section verdicts/status, does not create an entry/READY state,
does not read A2 outcomes, and does not mutate canonical BS/PAPER/BE state.
"""

from copy import deepcopy
import hashlib
import json
from typing import Any, Mapping, Sequence

MODEL = "SOP_V2_ANALYTICAL_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
BASE_PACKET_MODEL = "SOP_ANALYSIS_DATA_PACKET_V2"
BASE_PACKET_SCHEMAS = {"2.1.0", "2.2.0"}
A3_MODEL = "SPOT_V4_EXPECTED_MOVE_RESEARCH_V1"
A3_MODE = "PRECALIBRATION"

TARGET_SECTIONS = (
    "candidate_stage_inputs",
    "magnitude_inputs",
    "target_inputs",
    "hyper_pump_inputs",
    "invalidation_inputs",
)


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _canonical_hash(value: Mapping[str, Any]) -> str:
    raw = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _packet_hash(packet: Mapping[str, Any]) -> str:
    value = deepcopy(dict(packet))
    provenance = dict(_mapping(value.get("provenance")))
    provenance.pop("packet_sha256", None)
    value["provenance"] = provenance
    return _canonical_hash(value)


def _validate_base_packet(packet: Mapping[str, Any]) -> None:
    if packet.get("packet_version") != BASE_PACKET_MODEL:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_PACKET_VERSION_INVALID")
    if packet.get("schema_version") not in BASE_PACKET_SCHEMAS:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_PACKET_SCHEMA_INVALID")
    authority = _mapping(packet.get("authority"))
    if authority.get("read_only") is not True or authority.get("data_only") is not True:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_PACKET_READ_ONLY_INVALID")
    if authority.get("decision_authority") != "NONE":
        raise ValueError("SOP_ANALYTICAL_ADAPTER_PACKET_AUTHORITY_INVALID")
    if authority.get("execution_effect") != "NONE":
        raise ValueError("SOP_ANALYTICAL_ADAPTER_PACKET_EXECUTION_INVALID")
    for section in TARGET_SECTIONS:
        if not isinstance(packet.get(section), Mapping):
            raise ValueError(f"SOP_ANALYTICAL_ADAPTER_SECTION_INVALID:{section}")


def _validate_a3_summary(summary: Mapping[str, Any]) -> None:
    if summary.get("model") != A3_MODEL:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_MODEL_INVALID")
    if summary.get("mode") != A3_MODE:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_MODE_INVALID")
    if summary.get("decision_authority") != "NONE":
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_AUTHORITY_INVALID")
    if summary.get("future_data_read") is not False:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_FUTURE_READ_INVALID")
    if summary.get("outcome_source_read") is not False:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_OUTCOME_READ_INVALID")


def _validate_a3_row(row: Mapping[str, Any]) -> None:
    if row.get("model") != A3_MODEL:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_ROW_MODEL_INVALID")
    if row.get("mode") != A3_MODE:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_ROW_MODE_INVALID")
    authority = _mapping(row.get("authority"))
    provenance = _mapping(row.get("provenance"))
    if authority.get("decision_authority") != "NONE":
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_ROW_AUTHORITY_INVALID")
    if provenance.get("future_data_read") is not False:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_ROW_FUTURE_READ_INVALID")
    if provenance.get("outcome_source_read") is not False:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_ROW_OUTCOME_READ_INVALID")
    if provenance.get("paper_lifecycle_read") is not False:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_ROW_PAPER_READ_INVALID")
    identity = _mapping(row.get("identity"))
    if not identity.get("signal_id") or not identity.get("symbol"):
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_ROW_IDENTITY_INVALID")


def _latest_for_symbol(
    rows: Sequence[Mapping[str, Any]],
    symbol: str,
) -> Mapping[str, Any] | None:
    wanted = symbol.upper()
    candidates: list[Mapping[str, Any]] = []
    for row in rows:
        _validate_a3_row(row)
        identity = _mapping(row.get("identity"))
        if str(identity.get("symbol") or "").upper() == wanted:
            candidates.append(row)
    if not candidates:
        return None
    candidates.sort(
        key=lambda row: (
            str(_mapping(row.get("provenance")).get("decision_at") or ""),
            str(_mapping(row.get("identity")).get("signal_id") or ""),
        ),
        reverse=True,
    )
    return candidates[0]


def _common_evidence(row: Mapping[str, Any]) -> dict[str, Any]:
    identity = _mapping(row.get("identity"))
    provenance = _mapping(row.get("provenance"))
    continuation = _mapping(row.get("continuation_capacity"))
    return {
        "adapter_model": MODEL,
        "adapter_schema_version": SCHEMA_VERSION,
        "status": "AVAILABLE",
        "source_model": A3_MODEL,
        "source_mode": A3_MODE,
        "role": "RESEARCH_EVIDENCE_ONLY",
        "selection_policy": "LATEST_EXACT_SYMBOL_MATCH_BY_DECISION_AT",
        "signal_id": identity.get("signal_id"),
        "opportunity_id": identity.get("opportunity_id"),
        "generation_id": identity.get("generation_id"),
        "plan_hash": identity.get("plan_hash"),
        "lane": row.get("lane"),
        "expected_window": row.get("expected_window"),
        "evidence_quality": row.get("evidence_quality"),
        "continuation_state": continuation.get("state"),
        "continuation_calibrated": continuation.get("calibrated"),
        "decision_at": provenance.get("decision_at"),
        "feature_cutoff_at": provenance.get("feature_cutoff_at"),
        "expected_move_sha256": row.get("expected_move_sha256"),
        "future_data_read": False,
        "outcome_source_read": False,
        "paper_lifecycle_read": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "reasoning_required": True,
    }


def _unavailable_evidence(symbol: str) -> dict[str, Any]:
    return {
        "adapter_model": MODEL,
        "adapter_schema_version": SCHEMA_VERSION,
        "status": "UNAVAILABLE",
        "source_model": A3_MODEL,
        "source_mode": A3_MODE,
        "role": "RESEARCH_EVIDENCE_ONLY",
        "symbol": symbol,
        "reason": "NO_EXACT_SYMBOL_MATCH_IN_FROZEN_A3_PRECALIBRATION",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "reasoning_required": True,
    }


def _enrich_section(
    packet: dict[str, Any],
    section: str,
    evidence: Mapping[str, Any],
) -> None:
    original = dict(_mapping(packet.get(section)))
    if "analytical_research" in original:
        raise ValueError(f"SOP_ANALYTICAL_ADAPTER_ALREADY_APPLIED:{section}")
    original["analytical_research"] = deepcopy(dict(evidence))
    packet[section] = original


def apply_adapter(
    *,
    packet: Mapping[str, Any],
    a3_rows: Sequence[Mapping[str, Any]],
    a3_summary: Mapping[str, Any],
    a3_dataset_sha256: str,
) -> dict[str, Any]:
    _validate_base_packet(packet)
    _validate_a3_summary(a3_summary)

    wanted = str(packet.get("symbol") or "").upper().strip()
    if not wanted:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_SYMBOL_REQUIRED")

    expected_rows = a3_summary.get("output_row_count")
    if isinstance(expected_rows, int) and expected_rows != len(a3_rows):
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_ROW_COUNT_MISMATCH")
    if a3_summary.get("dataset_sha256") not in (None, a3_dataset_sha256):
        raise ValueError("SOP_ANALYTICAL_ADAPTER_A3_DATASET_HASH_MISMATCH")

    selected = _latest_for_symbol(a3_rows, wanted)
    result = deepcopy(dict(packet))

    if selected is None:
        common = _unavailable_evidence(wanted)
        for section in TARGET_SECTIONS:
            _enrich_section(result, section, common)
        selected_hash = None
        selected_signal_id = None
        matched = False
    else:
        common = _common_evidence(selected)
        selected_hash = selected.get("expected_move_sha256")
        selected_signal_id = _mapping(selected.get("identity")).get("signal_id")
        matched = True

        candidate = {
            **common,
            "final_stage": None,
            "stage_override_allowed": False,
            "note": "A3 continuation evidence is not final SOP stage classification.",
        }
        _enrich_section(result, "candidate_stage_inputs", candidate)

        capacity = _mapping(selected.get("capacity_evidence"))
        magnitude = {
            **common,
            "minimum_edge_pct": selected.get("minimum_edge_pct"),
            "base_case_pct": selected.get("base_case_pct"),
            "primary_case_pct": selected.get("primary_case_pct"),
            "stretch_case_pct": selected.get("stretch_case_pct"),
            "magnitude_candidates": deepcopy(list(selected.get("magnitude_candidates") or [])),
            "d1_historical_extreme_context_pct": capacity.get("d1_historical_extreme_context_pct"),
            "final_magnitude_bucket": None,
            "magnitude_override_allowed": False,
            "historically_calibrated": False,
            "note": "Expected-move cases are PRECALIBRATION hypotheses, not probabilities or canonical targets.",
        }
        _enrich_section(result, "magnitude_inputs", magnitude)

        targets = {
            **common,
            "minimum_edge_pct": selected.get("minimum_edge_pct"),
            "base_case_pct": selected.get("base_case_pct"),
            "primary_case_pct": selected.get("primary_case_pct"),
            "stretch_case_pct": selected.get("stretch_case_pct"),
            "structural_target_evidence": deepcopy(list(selected.get("structural_target_evidence") or [])),
            "canonical_tp_override_allowed": False,
            "these_are_not_tp_levels": True,
            "note": "A3 cases can inform SOP reasoning but cannot replace canonical target construction.",
        }
        _enrich_section(result, "target_inputs", targets)

        magnitude_candidates = [str(x) for x in (selected.get("magnitude_candidates") or [])]
        hyper = {
            **common,
            "magnitude_candidates": magnitude_candidates,
            "contains_hyper_candidate": any(x in {"HYPER", "LSK_CLASS"} for x in magnitude_candidates),
            "final_hyper_phase": None,
            "final_hyper_status": None,
            "hyper_override_allowed": False,
            "note": "A3 magnitude candidates do not establish OI reservoir, squeeze phase, or final hyper status.",
        }
        _enrich_section(result, "hyper_pump_inputs", hyper)

        invalidation = {
            **common,
            "a3_invalidation_evidence": "NOT_PROVIDED_BY_A3_PRECALIBRATION",
            "selected_invalidation": None,
            "invalidation_override_allowed": False,
            "note": "Use live SOP structural invalidation evidence; A3 must not invent an invalidation level.",
        }
        _enrich_section(result, "invalidation_inputs", invalidation)

    provenance = dict(_mapping(result.get("provenance")))
    provenance["analytical_adapter"] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_model": A3_MODEL,
        "source_mode": A3_MODE,
        "source_a3_dataset_sha256": a3_dataset_sha256,
        "selected_symbol": wanted,
        "exact_symbol_match": matched,
        "selected_signal_id": selected_signal_id,
        "selected_expected_move_sha256": selected_hash,
        "target_sections": list(TARGET_SECTIONS),
        "a2_outcome_read": False,
        "same_cohort_retuning": False,
        "changes_section_status": False,
        "changes_verdict": False,
        "changes_entry": False,
        "changes_canonical_ready": False,
        "changes_paper": False,
        "changes_be": False,
        "changes_live_order": False,
        "decision_feedback_allowed": False,
    }
    result["provenance"] = provenance
    result["provenance"]["packet_sha256"] = _packet_hash(result)
    return result


def validate_adapted_packet(packet: Mapping[str, Any]) -> None:
    _validate_base_packet(packet)
    provenance = _mapping(packet.get("provenance"))
    adapter = _mapping(provenance.get("analytical_adapter"))
    if adapter.get("model") != MODEL:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_PROVENANCE_MISSING")
    if adapter.get("a2_outcome_read") is not False:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_OUTCOME_BOUNDARY_INVALID")
    if adapter.get("decision_feedback_allowed") is not False:
        raise ValueError("SOP_ANALYTICAL_ADAPTER_FEEDBACK_BOUNDARY_INVALID")
    if provenance.get("packet_sha256") != _packet_hash(packet):
        raise ValueError("SOP_ANALYTICAL_ADAPTER_PACKET_HASH_INVALID")
    for section in TARGET_SECTIONS:
        research = _mapping(_mapping(packet.get(section)).get("analytical_research"))
        if research.get("adapter_model") != MODEL:
            raise ValueError(f"SOP_ANALYTICAL_ADAPTER_SECTION_EVIDENCE_MISSING:{section}")
        if research.get("decision_authority") != "NONE":
            raise ValueError(f"SOP_ANALYTICAL_ADAPTER_SECTION_AUTHORITY_INVALID:{section}")
        if research.get("execution_effect") != "NONE":
            raise ValueError(f"SOP_ANALYTICAL_ADAPTER_SECTION_EXECUTION_INVALID:{section}")


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "TARGET_SECTIONS",
    "apply_adapter",
    "validate_adapted_packet",
]
