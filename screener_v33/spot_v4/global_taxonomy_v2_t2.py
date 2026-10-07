from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_GLOBAL_TAXONOMY_V2_T2_PROPOSALS"
SCHEMA_VERSION = "2.0.0"


def _sha256_json(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _active_registry(t1: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in (t1.get("registry") or [])
        if isinstance(row, Mapping) and bool(row.get("active_at_snapshot"))
    }


def build_t2_proposals(
    *,
    t1: Mapping[str, Any],
    sector_framework: Mapping[str, Any],
    evidence_rows: Iterable[Mapping[str, Any]],
    generated_at: str | None = None,
) -> dict[str, Any]:
    generated_at = generated_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    registry = _active_registry(t1)
    allowed_sectors = set((sector_framework.get("sectors") or {}).keys())
    if "OTHER" in allowed_sectors:
        raise ValueError("OTHER_SECTOR_PROHIBITED")

    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)

    required = ("symbol", "source_id", "source_url", "source_type", "retrieved_at", "claim_type", "claim_basis")
    for idx, raw in enumerate(evidence_rows):
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper()
        reason = None
        if any(row.get(key) in (None, "") for key in required):
            reason = "MISSING_REQUIRED_EVIDENCE_FIELD"
        elif symbol not in registry:
            reason = "SYMBOL_NOT_IN_ACTIVE_T1_UNIVERSE"
        elif row.get("claim_type") not in ("SECTOR_MEMBERSHIP", "EXCLUSION"):
            reason = "UNSUPPORTED_CLAIM_TYPE"
        elif row.get("claim_type") == "SECTOR_MEMBERSHIP":
            primary = row.get("primary_sector_claim")
            secondary = list(row.get("secondary_sector_claims") or [])
            if primary == "OTHER" or "OTHER" in secondary:
                reason = "OTHER_SECTOR_PROHIBITED"
            elif primary not in allowed_sectors:
                reason = "UNKNOWN_PRIMARY_SECTOR"
            elif any(sec not in allowed_sectors for sec in secondary):
                reason = "UNKNOWN_SECONDARY_SECTOR"
            elif primary in secondary:
                reason = "PRIMARY_DUPLICATED_IN_SECONDARY"
        elif not row.get("exclusion_reason_claim"):
            reason = "MISSING_EXCLUSION_REASON"

        if reason:
            rejected.append({"index": idx, "symbol": symbol or None, "reason": reason})
            continue

        normalized = {
            "symbol": symbol,
            "source_id": str(row["source_id"]),
            "source_url": str(row["source_url"]),
            "source_type": str(row["source_type"]),
            "source_timestamp": row.get("source_timestamp"),
            "retrieved_at": str(row["retrieved_at"]),
            "source_hash": row.get("source_hash"),
            "claim_type": str(row["claim_type"]),
            "claim_basis": str(row["claim_basis"]),
            "primary_sector_claim": row.get("primary_sector_claim"),
            "secondary_sector_claims": sorted(set(row.get("secondary_sector_claims") or [])),
            "exclusion_reason_claim": row.get("exclusion_reason_claim"),
        }
        normalized["evidence_sha256"] = _sha256_json(normalized)
        accepted.append(normalized)
        grouped[symbol].append(normalized)

    proposals: list[dict[str, Any]] = []
    ambiguous = 0
    for symbol in sorted(grouped):
        rows = grouped[symbol]
        primary_claims = sorted({r["primary_sector_claim"] for r in rows if r["claim_type"] == "SECTOR_MEMBERSHIP"})
        secondary_claims = sorted({
            sec
            for r in rows if r["claim_type"] == "SECTOR_MEMBERSHIP"
            for sec in r["secondary_sector_claims"]
            if sec not in primary_claims
        })
        exclusions = sorted({r["exclusion_reason_claim"] for r in rows if r["claim_type"] == "EXCLUSION"})
        conflict = bool(exclusions and primary_claims) or len(primary_claims) > 1
        if conflict:
            ambiguous += 1
            review_status = "AMBIGUOUS_REVIEW_REQUIRED"
            proposal_type = "AMBIGUOUS"
            proposed_primary = None
        elif primary_claims:
            review_status = "PROPOSED"
            proposal_type = "CLASSIFICATION"
            proposed_primary = primary_claims[0]
        else:
            review_status = "PROPOSED"
            proposal_type = "EXCLUSION"
            proposed_primary = None

        proposals.append({
            "symbol": symbol,
            "proposal_type": proposal_type,
            "proposed_primary_sector": proposed_primary,
            "proposed_secondary_sectors": secondary_claims,
            "proposed_exclusion_reasons": exclusions,
            "taxonomy_confidence": None,
            "review_status": review_status,
            "canonical_write": False,
            "evidence_count": len(rows),
            "evidence_sha256": sorted(r["evidence_sha256"] for r in rows),
        })

    active = len(registry)
    with_evidence = len(grouped)
    pending_symbols = {
        symbol for symbol, row in registry.items()
        if row.get("resolution_status") == "PENDING_CLASSIFICATION"
    }
    pending_with_proposal = sum(1 for p in proposals if p["symbol"] in pending_symbols)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": generated_at,
        "snapshot_at": t1.get("snapshot_at"),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "proposal_only": True,
        "canonical_registry_mutation": False,
        "anti_other_bucket_rule": True,
        "counts": {
            "active_universe": active,
            "evidence_rows_accepted": len(accepted),
            "evidence_rows_rejected": len(rejected),
            "symbols_with_evidence": with_evidence,
            "proposals": len(proposals),
            "ambiguous_proposals": ambiguous,
            "pending_symbols_with_proposal": pending_with_proposal,
        },
        "coverage": {
            "proposal_evidence_coverage_pct": (with_evidence / active * 100.0) if active else 0.0,
            "canonical_universe_resolution_coverage_pct": (t1.get("coverage") or {}).get("universe_resolution_coverage_pct"),
            "canonical_taxonomy_classification_coverage_pct": (t1.get("coverage") or {}).get("taxonomy_classification_coverage_pct"),
        },
        "accepted_evidence": accepted,
        "rejected_evidence": rejected,
        "proposals": proposals,
    }


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def write_t2_outputs(payload: Mapping[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "latest.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for name, key in (("proposals.jsonl", "proposals"), ("accepted_evidence.jsonl", "accepted_evidence"), ("rejected_evidence.jsonl", "rejected_evidence")):
        with (output_dir / name).open("w", encoding="utf-8") as fh:
            for row in payload.get(key) or []:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
