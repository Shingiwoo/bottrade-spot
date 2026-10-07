from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_GLOBAL_TAXONOMY_V2_T45_CANONICAL"
SCHEMA_VERSION = "2.1.0"


def _sha256_json(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _active_t1_index(t1: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in (t1.get("registry") or [])
        if isinstance(row, Mapping) and bool(row.get("active_at_snapshot"))
    }


def _review_index(t3: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in (t3.get("accepted_reviews") or [])
        if isinstance(row, Mapping)
    }



def _canonical_legacy_review_index(
    rows: Iterable[Mapping[str, Any]],
    *,
    registry: Mapping[str, Mapping[str, Any]],
    t3_reviews: Mapping[str, Mapping[str, Any]],
    allowed: set[str],
) -> dict[str, Mapping[str, Any]]:
    out: dict[str, Mapping[str, Any]] = {}
    required = (
        "symbol", "decision_id", "reviewer_id", "reviewed_at", "review_basis",
        "primary_sector", "source_url", "source_type", "claim_basis",
    )
    for idx, raw in enumerate(rows):
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper()
        if any(row.get(key) in (None, "") for key in required):
            raise ValueError(f"LEGACY_CANONICAL_REVIEW_MISSING_FIELD:{idx}:{symbol}")
        if symbol in out:
            raise ValueError(f"LEGACY_CANONICAL_REVIEW_DUPLICATE:{symbol}")
        if symbol not in registry:
            raise ValueError(f"LEGACY_CANONICAL_REVIEW_NOT_IN_T1:{symbol}")
        if symbol in t3_reviews:
            raise ValueError(f"LEGACY_CANONICAL_REVIEW_OVERLAPS_T3:{symbol}")
        t1_row = registry[symbol]
        if str(t1_row.get("review_status") or "") != "LEGACY_CARRIED_FORWARD":
            raise ValueError(f"LEGACY_CANONICAL_REVIEW_NOT_LEGACY:{symbol}")
        primary = str(row.get("primary_sector") or "")
        secondary = sorted(set(row.get("secondary_sectors") or []))
        _validate_sectors(primary, secondary, allowed)
        evidence = {
            "symbol": symbol,
            "source_url": str(row["source_url"]),
            "source_type": str(row["source_type"]),
            "claim_basis": str(row["claim_basis"]),
            "primary_sector": primary,
            "secondary_sectors": secondary,
        }
        out[symbol] = {
            "symbol": symbol,
            "decision_id": str(row["decision_id"]),
            "reviewer_id": str(row["reviewer_id"]),
            "reviewed_at": str(row["reviewed_at"]),
            "review_basis": str(row["review_basis"]),
            "disposition": "REVIEWED_CLASSIFICATION",
            "selected_primary_sector": primary,
            "selected_secondary_sectors": secondary,
            "selected_exclusion_reason": None,
            "source_evidence_sha256": [_sha256_json(evidence)],
            "source_layer": "T45_LEGACY_CANONICAL_REVIEW",
            "source_url": str(row["source_url"]),
            "source_type": str(row["source_type"]),
            "claim_basis": str(row["claim_basis"]),
        }
    return out

def _validate_sectors(primary: str | None, secondary: list[str], allowed: set[str]) -> None:
    if primary is None:
        raise ValueError("CANONICAL_PRIMARY_REQUIRED")
    if primary == "OTHER" or "OTHER" in secondary:
        raise ValueError("OTHER_SECTOR_PROHIBITED")
    if primary not in allowed:
        raise ValueError(f"UNKNOWN_CANONICAL_PRIMARY:{primary}")
    unknown = sorted(set(secondary) - allowed)
    if unknown:
        raise ValueError(f"UNKNOWN_CANONICAL_SECONDARY:{unknown}")
    if primary in secondary:
        raise ValueError("PRIMARY_DUPLICATED_IN_SECONDARY")


def build_t45_canonical_registry(
    *,
    t1: Mapping[str, Any],
    t3: Mapping[str, Any],
    sector_framework: Mapping[str, Any],
    anchor_policy: Mapping[str, Any],
    legacy_review_rows: Iterable[Mapping[str, Any]] = (),
    generated_at: str | None = None,
) -> dict[str, Any]:
    generated_at = generated_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    registry = _active_t1_index(t1)
    reviews = _review_index(t3)
    allowed = set((sector_framework.get("sectors") or {}).keys())
    if "OTHER" in allowed:
        raise ValueError("OTHER_SECTOR_PROHIBITED")

    legacy_reviews = _canonical_legacy_review_index(
        legacy_review_rows,
        registry=registry,
        t3_reviews=reviews,
        allowed=allowed,
    )
    canonical_reviews = dict(reviews)
    canonical_reviews.update(legacy_reviews)

    rejected_reviews = int((t3.get("counts") or {}).get("review_rows_rejected") or 0)
    unreviewed = int((t3.get("counts") or {}).get("unreviewed_proposals") or 0)
    if rejected_reviews or unreviewed:
        raise ValueError("T3_NOT_CLOSED")

    overrides = {
        str(k).upper(): v
        for k, v in (anchor_policy.get("active_symbol_overrides") or {}).items()
        if isinstance(v, Mapping)
    }
    external_anchors = {
        str(k).upper(): v
        for k, v in (anchor_policy.get("external_anchors") or {}).items()
        if isinstance(v, Mapping)
    }

    rows: list[dict[str, Any]] = []
    unresolved: list[dict[str, Any]] = []
    classified = 0
    excluded = 0

    for symbol in sorted(registry):
        t1_row = registry[symbol]
        review = canonical_reviews.get(symbol)

        if review is None:
            unresolved.append({
                "symbol": symbol,
                "reason": "NO_CANONICAL_REVIEW",
                "t1_resolution_status": t1_row.get("resolution_status"),
                "legacy_primary_sector": t1_row.get("primary_sector"),
                "legacy_review_status": t1_row.get("review_status"),
            })
            rows.append({
                "symbol": symbol,
                "active_at_snapshot": True,
                "resolution_status": "PENDING_CANONICAL_REVIEW",
                "eligible_for_rotation": None,
                "primary_sector": None,
                "secondary_sectors": [],
                "taxonomy_confidence": None,
                "confidence_status": "PENDING_T7_AUDIT",
                "taxonomy_source": None,
                "taxonomy_version": str(anchor_policy.get("taxonomy_version") or "GLOBAL_TAXONOMY_V2_CANONICAL"),
                "valid_from": t1.get("snapshot_at"),
                "exclusion_reason": None,
                "review_status": "CANONICAL_REVIEW_REQUIRED",
                "canonical": False,
                "role": None,
                "rotation_scoring": None,
                "rs_benchmark": False,
                "provenance": {
                    "source_layer": "T1_LEGACY_UNREVIEWED",
                    "legacy_primary_sector": t1_row.get("primary_sector"),
                    "legacy_taxonomy_source": t1_row.get("taxonomy_source"),
                    "legacy_provenance": t1_row.get("provenance"),
                },
            })
            continue

        disposition = str(review.get("disposition") or "")
        if disposition == "REVIEWED_CLASSIFICATION":
            primary = review.get("selected_primary_sector")
            secondary = sorted(set(review.get("selected_secondary_sectors") or []))
            source_layer = str(review.get("source_layer") or "T3_REVIEW")
            role = "ROTATION_MEMBER"
            eligible = True
            rotation_scoring = "YES"
            rs_benchmark = False
            review_status = (
                "T4_CANONICAL_LEGACY_REVIEWED"
                if source_layer == "T45_LEGACY_CANONICAL_REVIEW"
                else "T4_CANONICAL_REVIEWED"
            )

            override = overrides.get(symbol)
            override_provenance = None
            if override:
                override_provenance = {
                    "review_selected_primary_sector": primary,
                    "review_selected_secondary_sectors": secondary,
                    "policy_source": anchor_policy.get("source_policy"),
                }
                primary = override.get("primary_sector")
                secondary = sorted(set(override.get("secondary_sectors") or []))
                role = override.get("role")
                eligible = bool(override.get("eligible_for_rotation"))
                rotation_scoring = override.get("rotation_scoring")
                rs_benchmark = bool(override.get("rs_benchmark"))
                review_status = str(override.get("review_status") or "T4_CANONICAL_POLICY_OVERRIDE")

            _validate_sectors(str(primary) if primary is not None else None, secondary, allowed)
            classified += 1
            rows.append({
                "symbol": symbol,
                "active_at_snapshot": True,
                "resolution_status": "CLASSIFIED_ANCHOR" if role and "ANCHOR" in str(role) else "CLASSIFIED_ROTATION_ELIGIBLE",
                "eligible_for_rotation": eligible,
                "primary_sector": str(primary),
                "secondary_sectors": secondary,
                "taxonomy_confidence": None,
                "confidence_status": "PENDING_T7_AUDIT",
                "taxonomy_source": (
                    f"T45_LEGACY:{review.get('decision_id')}"
                    if source_layer == "T45_LEGACY_CANONICAL_REVIEW"
                    else f"T3:{review.get('decision_id')}"
                ),
                "taxonomy_version": str(anchor_policy.get("taxonomy_version") or "GLOBAL_TAXONOMY_V2_CANONICAL"),
                "valid_from": t1.get("snapshot_at"),
                "exclusion_reason": None,
                "review_status": review_status,
                "canonical": True,
                "role": role,
                "rotation_scoring": rotation_scoring,
                "rs_benchmark": rs_benchmark,
                "provenance": {
                    "source_layer": source_layer,
                    "decision_id": review.get("decision_id"),
                    "reviewer_id": review.get("reviewer_id"),
                    "reviewed_at": review.get("reviewed_at"),
                    "source_evidence_sha256": list(review.get("source_evidence_sha256") or []),
                    "source_url": review.get("source_url"),
                    "source_type": review.get("source_type"),
                    "claim_basis": review.get("claim_basis"),
                    "policy_override": override_provenance,
                },
            })
        elif disposition == "REVIEWED_EXCLUSION":
            reason = review.get("selected_exclusion_reason")
            if not reason:
                raise ValueError(f"CANONICAL_EXCLUSION_REASON_REQUIRED:{symbol}")
            excluded += 1
            rows.append({
                "symbol": symbol,
                "active_at_snapshot": True,
                "resolution_status": "EXPLICITLY_EXCLUDED",
                "eligible_for_rotation": False,
                "primary_sector": None,
                "secondary_sectors": [],
                "taxonomy_confidence": None,
                "confidence_status": "PENDING_T7_AUDIT",
                "taxonomy_source": f"T3:{review.get('decision_id')}",
                "taxonomy_version": str(anchor_policy.get("taxonomy_version") or "GLOBAL_TAXONOMY_V2_CANONICAL"),
                "valid_from": t1.get("snapshot_at"),
                "exclusion_reason": str(reason),
                "review_status": "T5_CANONICAL_REVIEWED",
                "canonical": True,
                "role": "EXCLUDED",
                "rotation_scoring": "NO",
                "rs_benchmark": False,
                "provenance": {
                    "source_layer": "T3_REVIEW",
                    "decision_id": review.get("decision_id"),
                    "reviewer_id": review.get("reviewer_id"),
                    "reviewed_at": review.get("reviewed_at"),
                    "source_evidence_sha256": list(review.get("source_evidence_sha256") or []),
                },
            })
        else:
            unresolved.append({"symbol": symbol, "reason": f"NON_CANONICAL_T3_DISPOSITION:{disposition}"})
            rows.append({
                "symbol": symbol,
                "active_at_snapshot": True,
                "resolution_status": "PENDING_CANONICAL_REVIEW",
                "eligible_for_rotation": None,
                "primary_sector": None,
                "secondary_sectors": [],
                "taxonomy_confidence": None,
                "confidence_status": "PENDING_T7_AUDIT",
                "taxonomy_source": None,
                "taxonomy_version": str(anchor_policy.get("taxonomy_version") or "GLOBAL_TAXONOMY_V2_CANONICAL"),
                "valid_from": t1.get("snapshot_at"),
                "exclusion_reason": None,
                "review_status": "CANONICAL_REVIEW_REQUIRED",
                "canonical": False,
                "role": None,
                "rotation_scoring": None,
                "rs_benchmark": False,
                "provenance": {"source_layer": "T3_REVIEW", "decision_id": review.get("decision_id")},
            })

    anchor_rows: list[dict[str, Any]] = []
    for symbol in sorted(external_anchors):
        spec = external_anchors[symbol]
        primary = spec.get("primary_sector")
        secondary = sorted(set(spec.get("secondary_sectors") or []))
        _validate_sectors(str(primary) if primary is not None else None, secondary, allowed)
        anchor_rows.append({
            "symbol": symbol,
            "external_anchor": True,
            "resolution_status": "CLASSIFIED_ANCHOR",
            "eligible_for_rotation": bool(spec.get("eligible_for_rotation")),
            "primary_sector": str(primary),
            "secondary_sectors": secondary,
            "taxonomy_confidence": None,
            "confidence_status": "PENDING_T7_AUDIT",
            "taxonomy_source": str(anchor_policy.get("source_policy") or "CANONICAL_ANCHOR_POLICY"),
            "taxonomy_version": str(anchor_policy.get("taxonomy_version") or "GLOBAL_TAXONOMY_V2_CANONICAL"),
            "valid_from": t1.get("snapshot_at"),
            "exclusion_reason": None,
            "review_status": str(spec.get("review_status") or "CANONICAL_POLICY_ANCHOR"),
            "canonical": True,
            "role": spec.get("role"),
            "rotation_scoring": spec.get("rotation_scoring"),
            "rs_benchmark": bool(spec.get("rs_benchmark")),
            "provenance": {"source_layer": "CANONICAL_ANCHOR_POLICY", "source_policy": anchor_policy.get("source_policy")},
        })

    active = len(registry)
    resolved = classified + excluded
    pending = len(unresolved)
    resolution_pct = (resolved / active * 100.0) if active else 0.0
    classification_pct = None
    classification_status = "PENDING_ELIGIBILITY_RESOLUTION"
    if pending == 0:
        eligible_universe = classified
        classification_pct = (classified / eligible_universe * 100.0) if eligible_universe else 100.0
        classification_status = "RESOLVED"

    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "taxonomy_version": anchor_policy.get("taxonomy_version"),
        "generated_at": generated_at,
        "snapshot_at": t1.get("snapshot_at"),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "source_preview": True,
        "runtime_mutation": False,
        "canonical_registry": True,
        "exhaustive": False,
        "anti_other_bucket_rule": True,
        "counts": {
            "active_universe": active,
            "classified": classified,
            "explicitly_excluded": excluded,
            "pending_canonical_review": pending,
            "resolved": resolved,
            "external_anchors": len(anchor_rows),
            "t3_reviewed_inputs": len(reviews),
            "legacy_canonical_reviewed_inputs": len(legacy_reviews),
            "canonical_reviewed_inputs": len(canonical_reviews),
        },
        "coverage": {
            "universe_resolution_coverage_pct": resolution_pct,
            "taxonomy_classification_coverage_pct": classification_pct,
            "taxonomy_classification_coverage_status": classification_status,
            "confidence_distribution": {
                "HIGH": 0,
                "MEDIUM": 0,
                "LOW": 0,
                "UNASSESSED": resolved + len(anchor_rows),
                "REVIEW_REQUIRED": pending,
            },
        },
        "canonical_gaps": unresolved,
        "anchor_registry": anchor_rows,
        "registry": rows,
    }
    payload["registry_sha256"] = _sha256_json(rows)
    payload["anchor_registry_sha256"] = _sha256_json(anchor_rows)
    return payload


def write_t45_outputs(payload: Mapping[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "latest.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with (output_dir / "registry.jsonl").open("w", encoding="utf-8") as fh:
        for row in payload.get("registry") or []:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    with (output_dir / "anchors.jsonl").open("w", encoding="utf-8") as fh:
        for row in payload.get("anchor_registry") or []:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
