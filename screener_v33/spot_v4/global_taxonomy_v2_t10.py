from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping

MODEL = "SPOT_V4_GLOBAL_TAXONOMY_V2_T10_EXHAUSTIVE_GATE"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"


def _copy(value: Any) -> Any:
    return json.loads(json.dumps(value))


def _sha256_json(value: Any) -> str:
    raw = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _active_symbols_from_t1(t1: Mapping[str, Any]) -> set[str]:
    counts = t1.get("counts") if isinstance(t1.get("counts"), Mapping) else {}
    expected = int(counts.get("active_universe") or 0)
    rows = [
        row for row in (t1.get("registry") or [])
        if isinstance(row, Mapping) and bool(row.get("active_at_snapshot"))
    ]
    symbols = {
        str(row.get("symbol") or "").strip().upper()
        for row in rows
        if str(row.get("symbol") or "").strip()
    }
    if expected <= 0 or len(rows) != expected or len(symbols) != expected:
        raise ValueError("T1_ACTIVE_UNIVERSE_NOT_DETERMINISTIC")
    return symbols


def _registry_symbols(rows: Any) -> set[str]:
    return {
        str(row.get("symbol") or "").strip().upper()
        for row in (rows or [])
        if isinstance(row, Mapping) and str(row.get("symbol") or "").strip()
    }


def build_t10_exhaustive_gate(
    *,
    t1: Mapping[str, Any],
    t45: Mapping[str, Any],
    t6: Mapping[str, Any],
    t7: Mapping[str, Any],
    t8: Mapping[str, Any],
    t9: Mapping[str, Any],
) -> dict[str, Any]:
    gates: dict[str, bool] = {}

    active_symbols = _active_symbols_from_t1(t1)
    active_count = len(active_symbols)
    gates["t1_active_universe_deterministic"] = active_count > 0

    t45_counts = t45.get("counts") if isinstance(t45.get("counts"), Mapping) else {}
    t45_coverage = t45.get("coverage") if isinstance(t45.get("coverage"), Mapping) else {}
    t45_registry = [
        row for row in (t45.get("registry") or [])
        if isinstance(row, Mapping) and bool(row.get("active_at_snapshot"))
    ]
    t45_symbols = _registry_symbols(t45_registry)
    classified = int(t45_counts.get("classified") or 0)
    excluded = int(t45_counts.get("explicitly_excluded") or 0)
    resolved = int(t45_counts.get("resolved") or 0)
    pending = int(t45_counts.get("pending_canonical_review") or 0)
    gates["t45_active_matches_t1"] = (
        int(t45_counts.get("active_universe") or 0) == active_count
        and t45_symbols == active_symbols
    )
    gates["t45_resolved_all_active"] = (
        resolved == active_count
        and classified + excluded == active_count
        and pending == 0
        and not (t45.get("canonical_gaps") or [])
        and float(t45_coverage.get("universe_resolution_coverage_pct") or 0.0) == 100.0
        and float(t45_coverage.get("taxonomy_classification_coverage_pct") or 0.0) == 100.0
    )
    gates["t45_pre_t10_exhaustive_false"] = t45.get("exhaustive") is False

    t6_counts = t6.get("counts") if isinstance(t6.get("counts"), Mapping) else {}
    t6_audits = t6.get("audits") if isinstance(t6.get("audits"), Mapping) else {}
    primary_taxonomy = t6.get("primary_breadth_taxonomy")
    if not isinstance(primary_taxonomy, Mapping):
        raise ValueError("T6_PRIMARY_BREADTH_TAXONOMY_REQUIRED")
    primary_taxonomy = _copy(primary_taxonomy)
    source_taxonomy_sha256 = str(t6.get("primary_breadth_taxonomy_sha256") or "")
    if not source_taxonomy_sha256 or source_taxonomy_sha256 != _sha256_json(primary_taxonomy):
        raise ValueError("T6_PRIMARY_TAXONOMY_HASH_MISMATCH")

    gates["t6_primary_membership_complete"] = (
        int(t6_counts.get("active_universe") or 0) == active_count
        and int(t6_counts.get("rotation_eligible_primary_members") or 0) == classified
        and int(t6_counts.get("explicitly_excluded") or 0) == excluded
        and bool(t6_audits.get("primary_member_count_equals_rotation_eligible"))
        and bool(t6_audits.get("primary_member_sum_equals_unique_members"))
    )
    gates["t6_no_double_count"] = (
        int(t6_audits.get("primary_double_count_count") or 0) == 0
        and not bool(t6_audits.get("secondary_used_in_breadth_denominator"))
        and not (t6_audits.get("excluded_overlap_primary") or [])
        and not (t6_audits.get("active_anchor_overlap_primary") or [])
        and not (t6_audits.get("external_anchor_overlap_primary") or [])
        and not bool(t6_audits.get("other_bucket_present"))
    )
    gates["t6_pre_t10_exhaustive_false"] = (
        t6.get("taxonomy_exhaustive") is False
        and primary_taxonomy.get("exhaustive") is False
    )

    t7_counts = t7.get("counts") if isinstance(t7.get("counts"), Mapping) else {}
    t7_metrics = t7.get("metrics") if isinstance(t7.get("metrics"), Mapping) else {}
    t7_gates = t7.get("gates") if isinstance(t7.get("gates"), Mapping) else {}
    audited_registry = [
        _copy(row) for row in (t7.get("audited_registry") or [])
        if isinstance(row, Mapping)
    ]
    audited_symbols = _registry_symbols(audited_registry)
    gates["t7_confidence_provenance_pass"] = (
        str(t7.get("t7_status") or "") == "PASS"
        and int(t7_counts.get("active_universe") or 0) == active_count
        and int(t7_counts.get("audited_active_rows") or 0) == active_count
        and int(t7_counts.get("provenance_failures") or 0) == 0
        and audited_symbols == active_symbols
        and float(t7_metrics.get("confidence_coverage_pct") or 0.0) == 100.0
        and float(t7_metrics.get("provenance_completeness_pct") or 0.0) == 100.0
        and all(bool(value) for value in t7_gates.values())
    )
    gates["t7_pre_t10_exhaustive_false"] = t7.get("taxonomy_exhaustive") is False

    t8_hashes = [str(value) for value in (t8.get("taxonomy_hashes") or [])]
    gates["t8_historical_replay_pass"] = (
        str(t8.get("t8_status") or "") == "PASS"
        and bool(t8.get("history_manifest_audit_pass"))
        and bool(t8.get("taxonomy_frozen_single_version"))
        and bool(t8.get("historical_market_no_lookahead_all"))
        and not bool(t8.get("future_outcome_read_any"))
        and int(t8.get("historical_unclassified_max") or 0) == 0
        and bool(t8.get("all_daily_audits_pass"))
        and t8.get("taxonomy_exhaustive") is False
        and t8_hashes == [source_taxonomy_sha256]
    )

    t9_controls = t9.get("controls") if isinstance(t9.get("controls"), Mapping) else {}
    gates["t9_negative_controls_pass"] = (
        str(t9.get("t9_status") or "") == "PASS"
        and bool(t9.get("negative_controls_all_pass"))
        and int(t9.get("negative_control_count") or 0) > 0
        and int(t9.get("negative_control_pass_count") or 0)
        == int(t9.get("negative_control_count") or 0)
        and all(
            isinstance(row, Mapping) and bool(row.get("pass"))
            for row in t9_controls.values()
        )
        and t9.get("taxonomy_exhaustive") is False
        and str(t9.get("taxonomy_sha256") or "") == source_taxonomy_sha256
        and str(t9.get("source_t8_replay_sha256") or "")
        == str(t8.get("sector_replay_sha256") or "")
    )

    taxonomy_versions = {
        str(value)
        for value in (
            t45.get("taxonomy_version"),
            t6.get("taxonomy_version"),
            t7.get("taxonomy_version"),
            t9.get("taxonomy_version"),
        )
        if str(value or "").strip()
    }
    gates["taxonomy_version_single"] = len(taxonomy_versions) == 1
    taxonomy_version = next(iter(taxonomy_versions)) if len(taxonomy_versions) == 1 else None

    gates["authority_boundary_intact"] = all(
        str(payload.get("decision_authority") or "") == DECISION_AUTHORITY
        and str(payload.get("execution_effect") or "") == EXECUTION_EFFECT
        for payload in (t45, t6, t7, t8, t9)
    )

    if not all(gates.values()):
        failed = sorted(name for name, passed in gates.items() if not passed)
        raise ValueError("T10_GATE_FAILED:" + ",".join(failed))

    final_taxonomy = _copy(primary_taxonomy)
    final_taxonomy["exhaustive"] = True
    final_taxonomy["status"] = "T10_FINAL_EXHAUSTIVE_PASS"
    final_taxonomy["coverage_complete"] = True
    final_taxonomy["decision_authority"] = DECISION_AUTHORITY
    final_taxonomy["execution_effect"] = EXECUTION_EFFECT
    final_taxonomy["source_pre_t10_sha256"] = source_taxonomy_sha256
    final_taxonomy_sha256 = _sha256_json(final_taxonomy)

    audited_anchor_registry = [
        _copy(row) for row in (t7.get("audited_anchor_registry") or [])
        if isinstance(row, Mapping)
    ]

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "taxonomy_version": taxonomy_version,
        "snapshot_at": t45.get("snapshot_at"),
        "t10_status": "PASS",
        "taxonomy_exhaustive": True,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "runtime_mutation": False,
        "source_pre_t10_taxonomy_sha256": source_taxonomy_sha256,
        "final_exhaustive_taxonomy_sha256": final_taxonomy_sha256,
        "counts": {
            "active_universe": active_count,
            "classified": classified,
            "explicitly_excluded": excluded,
            "resolved": resolved,
            "pending": pending,
            "audited_active_rows": len(audited_registry),
            "external_anchors": len(audited_anchor_registry),
            "negative_controls": int(t9.get("negative_control_count") or 0),
            "negative_controls_passed": int(t9.get("negative_control_pass_count") or 0),
        },
        "gates": gates,
        "final_registry": audited_registry,
        "final_anchor_registry": audited_anchor_registry,
        "primary_breadth_taxonomy": final_taxonomy,
        "maintenance_policy": {
            "new_active_symbol_default_state": "PENDING_CLASSIFICATION",
            "pending_symbol_breadth_effect": "NONE",
            "exhaustive_invalidated_when_pending_active_symbols_gt_zero": True,
            "required_resolution": "CANONICAL_PRIMARY_OR_EXPLICIT_EXCLUSION",
        },
        "source_artifacts": {
            "t8_sector_replay_sha256": t8.get("sector_replay_sha256"),
            "t9_taxonomy_sha256": t9.get("taxonomy_sha256"),
        },
    }


def evaluate_exhaustive_maintenance(
    *,
    final_t10: Mapping[str, Any],
    current_t1: Mapping[str, Any],
) -> dict[str, Any]:
    if str(final_t10.get("t10_status") or "") != "PASS":
        raise ValueError("T10_FINAL_ARTIFACT_NOT_PASS")
    if final_t10.get("taxonomy_exhaustive") is not True:
        raise ValueError("T10_FINAL_ARTIFACT_NOT_EXHAUSTIVE")

    current = _active_symbols_from_t1(current_t1)
    resolved = _registry_symbols(final_t10.get("final_registry"))
    pending = sorted(current - resolved)

    return {
        "model": "SPOT_V4_GLOBAL_TAXONOMY_V2_EXHAUSTIVE_MAINTENANCE",
        "schema_version": SCHEMA_VERSION,
        "current_active_universe": len(current),
        "resolved_current_active": len(current & resolved),
        "pending_active_symbols": pending,
        "pending_active_count": len(pending),
        "taxonomy_exhaustive": len(pending) == 0,
        "status": "PASS" if not pending else "PENDING_CLASSIFICATION",
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
