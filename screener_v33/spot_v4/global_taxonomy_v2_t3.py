from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_GLOBAL_TAXONOMY_V2_T3_REVIEW"
SCHEMA_VERSION = "2.0.0"
ALLOWED_ACTIONS = {
    "ACCEPT_PROPOSAL",
    "SELECT_PRIMARY",
    "ACCEPT_EXCLUSION",
    "REJECT_PROPOSAL",
    "NEED_MORE_EVIDENCE",
}


def _proposal_index(t2: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in (t2.get("proposals") or [])
        if isinstance(row, Mapping)
    }


def _evidence_index(t2: Mapping[str, Any]) -> dict[str, dict[str, set[str]]]:
    out: dict[str, dict[str, set[str]]] = defaultdict(
        lambda: {"sectors": set(), "exclusions": set()}
    )
    for row in t2.get("accepted_evidence") or []:
        if not isinstance(row, Mapping):
            continue
        symbol = str(row.get("symbol") or "").upper()
        if not symbol:
            continue
        if row.get("claim_type") == "SECTOR_MEMBERSHIP":
            primary = row.get("primary_sector_claim")
            if primary:
                out[symbol]["sectors"].add(str(primary))
            for sec in row.get("secondary_sector_claims") or []:
                out[symbol]["sectors"].add(str(sec))
        elif row.get("claim_type") == "EXCLUSION":
            reason = row.get("exclusion_reason_claim")
            if reason:
                out[symbol]["exclusions"].add(str(reason))
    return out


def build_t3_reviews(
    *,
    t2: Mapping[str, Any],
    review_rows: Iterable[Mapping[str, Any]],
    generated_at: str | None = None,
) -> dict[str, Any]:
    generated_at = generated_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    proposals = _proposal_index(t2)
    evidence = _evidence_index(t2)

    accepted_reviews: list[dict[str, Any]] = []
    rejected_reviews: list[dict[str, Any]] = []
    seen_symbols: set[str] = set()

    required = ("symbol", "decision_id", "reviewer_id", "reviewed_at", "action", "review_basis")
    for idx, raw in enumerate(review_rows):
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper()
        action = str(row.get("action") or "")
        reason = None

        if any(row.get(key) in (None, "") for key in required):
            reason = "MISSING_REQUIRED_REVIEW_FIELD"
        elif symbol in seen_symbols:
            reason = "DUPLICATE_REVIEW_DECISION"
        elif symbol not in proposals:
            reason = "NO_T2_PROPOSAL_FOR_SYMBOL"
        elif action not in ALLOWED_ACTIONS:
            reason = "UNSUPPORTED_REVIEW_ACTION"
        else:
            proposal = proposals[symbol]
            ev = evidence.get(symbol, {"sectors": set(), "exclusions": set()})
            selected_primary = row.get("selected_primary_sector")
            selected_secondary = sorted(set(row.get("selected_secondary_sectors") or []))
            selected_exclusion = row.get("selected_exclusion_reason")

            if action == "ACCEPT_PROPOSAL":
                if proposal.get("proposal_type") == "AMBIGUOUS":
                    reason = "AMBIGUOUS_PROPOSAL_REQUIRES_EXPLICIT_SELECTION"
            elif action == "SELECT_PRIMARY":
                if not selected_primary:
                    reason = "SELECT_PRIMARY_REQUIRES_PRIMARY"
                elif selected_primary not in ev["sectors"]:
                    reason = "SELECTED_PRIMARY_NOT_EVIDENCED"
                elif any(sec not in ev["sectors"] for sec in selected_secondary):
                    reason = "SELECTED_SECONDARY_NOT_EVIDENCED"
                elif selected_primary in selected_secondary:
                    reason = "PRIMARY_DUPLICATED_IN_SECONDARY"
            elif action == "ACCEPT_EXCLUSION":
                if not selected_exclusion:
                    if len(ev["exclusions"]) == 1:
                        selected_exclusion = next(iter(ev["exclusions"]))
                        row["selected_exclusion_reason"] = selected_exclusion
                    else:
                        reason = "ACCEPT_EXCLUSION_REQUIRES_EXPLICIT_REASON"
                if reason is None and selected_exclusion not in ev["exclusions"]:
                    reason = "SELECTED_EXCLUSION_NOT_EVIDENCED"
            elif action in {"REJECT_PROPOSAL", "NEED_MORE_EVIDENCE"}:
                if selected_primary or selected_secondary or selected_exclusion:
                    reason = "NON_SELECTION_ACTION_CANNOT_SET_SELECTIONS"

        if reason:
            rejected_reviews.append({"index": idx, "symbol": symbol or None, "reason": reason})
            continue

        seen_symbols.add(symbol)
        proposal = proposals[symbol]
        selected_primary = row.get("selected_primary_sector")
        selected_secondary = sorted(set(row.get("selected_secondary_sectors") or []))
        selected_exclusion = row.get("selected_exclusion_reason")

        if action == "ACCEPT_PROPOSAL":
            if proposal.get("proposal_type") == "CLASSIFICATION":
                selected_primary = proposal.get("proposed_primary_sector")
                selected_secondary = list(proposal.get("proposed_secondary_sectors") or [])
                disposition = "REVIEWED_CLASSIFICATION"
            elif proposal.get("proposal_type") == "EXCLUSION":
                reasons = list(proposal.get("proposed_exclusion_reasons") or [])
                selected_exclusion = reasons[0] if len(reasons) == 1 else None
                disposition = "REVIEWED_EXCLUSION"
            else:
                disposition = "REVIEWED"
        elif action == "SELECT_PRIMARY":
            disposition = "REVIEWED_CLASSIFICATION"
        elif action == "ACCEPT_EXCLUSION":
            disposition = "REVIEWED_EXCLUSION"
        elif action == "REJECT_PROPOSAL":
            disposition = "REVIEWED_REJECTED"
        else:
            disposition = "REVIEW_PENDING_MORE_EVIDENCE"

        accepted_reviews.append({
            "symbol": symbol,
            "decision_id": str(row["decision_id"]),
            "reviewer_id": str(row["reviewer_id"]),
            "reviewed_at": str(row["reviewed_at"]),
            "action": action,
            "review_basis": str(row["review_basis"]),
            "disposition": disposition,
            "selected_primary_sector": selected_primary,
            "selected_secondary_sectors": selected_secondary,
            "selected_exclusion_reason": selected_exclusion,
            "taxonomy_confidence": None,
            "canonical_write": False,
            "source_proposal_type": proposal.get("proposal_type"),
            "source_evidence_sha256": list(proposal.get("evidence_sha256") or []),
        })

    total_proposals = len(proposals)
    reviewed_symbols = {row["symbol"] for row in accepted_reviews}
    unresolved = total_proposals - len(reviewed_symbols)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": generated_at,
        "snapshot_at": t2.get("snapshot_at"),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "review_only": True,
        "canonical_registry_mutation": False,
        "counts": {
            "t2_proposals": total_proposals,
            "review_rows_accepted": len(accepted_reviews),
            "review_rows_rejected": len(rejected_reviews),
            "reviewed_symbols": len(reviewed_symbols),
            "unreviewed_proposals": unresolved,
        },
        "coverage": {
            "proposal_review_coverage_pct": (
                len(reviewed_symbols) / total_proposals * 100.0
                if total_proposals else 0.0
            ),
            "canonical_universe_resolution_coverage_pct": (
                t2.get("coverage") or {}
            ).get("canonical_universe_resolution_coverage_pct"),
            "canonical_taxonomy_classification_coverage_pct": (
                t2.get("coverage") or {}
            ).get("canonical_taxonomy_classification_coverage_pct"),
        },
        "source_gap": "NO_T2_PROPOSALS_TO_REVIEW" if total_proposals == 0 else None,
        "accepted_reviews": accepted_reviews,
        "rejected_reviews": rejected_reviews,
    }


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_t3_outputs(payload: Mapping[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "latest.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    for name, key in (
        ("accepted_reviews.jsonl", "accepted_reviews"),
        ("rejected_reviews.jsonl", "rejected_reviews"),
    ):
        with (output_dir / name).open("w", encoding="utf-8") as fh:
            for row in payload.get(key) or []:
                fh.write(json.dumps(row, sort_keys=True) + "\n")
