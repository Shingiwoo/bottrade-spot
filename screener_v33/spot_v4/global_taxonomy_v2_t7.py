from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_GLOBAL_TAXONOMY_V2_T7_CONFIDENCE_PROVENANCE"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

HIGH_SOURCE_TYPES = {
    "OFFICIAL_PROJECT_DOCUMENTATION",
    "OFFICIAL_PROJECT_WHITEPAPER",
    "OFFICIAL_PROJECT_REPOSITORY",
    "OFFICIAL_PROJECT_SUPPORT",
}
MEDIUM_SOURCE_TYPES = {
    "OFFICIAL_PROJECT_WEBSITE",
    "OFFICIAL_EXCHANGE_ANNOUNCEMENT",
    "OFFICIAL_EXCHANGE_RESEARCH",
    "OFFICIAL_ECOSYSTEM_BLOG",
}
LOW_SOURCE_TYPES = {
    "OFFICIAL_PROJECT_SOCIAL",
}


def _sha256_json(value: Any) -> str:
    raw=json.dumps(value,sort_keys=True,separators=(",",":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _confidence_for_source_type(source_type: str) -> str:
    if source_type in HIGH_SOURCE_TYPES:
        return "HIGH"
    if source_type in MEDIUM_SOURCE_TYPES:
        return "MEDIUM"
    if source_type in LOW_SOURCE_TYPES:
        return "LOW"
    raise ValueError(f"UNSUPPORTED_CONFIDENCE_SOURCE_TYPE:{source_type}")


def _min_confidence(grades: Iterable[str]) -> str:
    order={"HIGH":3,"MEDIUM":2,"LOW":1}
    items=list(grades)
    if not items:
        raise ValueError("CONFIDENCE_REQUIRES_EVIDENCE")
    return min(items,key=lambda x:order[x])


def _index_unique(rows: Iterable[Mapping[str, Any]], key: str, label: str) -> dict[str, Mapping[str, Any]]:
    out={}
    for raw in rows:
        row=dict(raw)
        value=str(row.get(key) or "")
        if not value:
            raise ValueError(f"{label}_MISSING_{key.upper()}")
        if value in out:
            raise ValueError(f"{label}_DUPLICATE_{key.upper()}:{value}")
        out[value]=row
    return out


def _validate_evidence_row(row: Mapping[str, Any]) -> None:
    required=("symbol","source_id","source_url","source_type","retrieved_at","claim_type","claim_basis","evidence_sha256")
    missing=[key for key in required if row.get(key) in (None,"")]
    if missing:
        raise ValueError(f"EVIDENCE_PROVENANCE_INCOMPLETE:{row.get('symbol')}:{','.join(missing)}")
    url=str(row.get("source_url") or "")
    if not (url.startswith("https://") or url.startswith("http://")):
        raise ValueError(f"EVIDENCE_SOURCE_URL_INVALID:{row.get('symbol')}")
    body={k:v for k,v in row.items() if k!="evidence_sha256"}
    expected=_sha256_json(body)
    if expected != row.get("evidence_sha256"):
        raise ValueError(f"EVIDENCE_HASH_MISMATCH:{row.get('symbol')}")


def build_t7_confidence_provenance_audit(
    *,
    canonical: Mapping[str, Any],
    t2: Mapping[str, Any],
    t3: Mapping[str, Any],
    legacy_review_rows: Iterable[Mapping[str, Any]],
    anchor_policy: Mapping[str, Any],
) -> dict[str, Any]:
    counts=canonical.get("counts") if isinstance(canonical.get("counts"),Mapping) else {}
    active=int(counts.get("active_universe") or 0)
    resolved=int(counts.get("resolved") or 0)
    pending=int(counts.get("pending_canonical_review") or 0)
    if active <= 0 or resolved != active or pending != 0:
        raise ValueError("T45_CANONICAL_NOT_FULLY_RESOLVED")
    coverage=canonical.get("coverage") if isinstance(canonical.get("coverage"),Mapping) else {}
    if float(coverage.get("universe_resolution_coverage_pct") or 0.0) != 100.0:
        raise ValueError("T45_UNIVERSE_RESOLUTION_NOT_100")
    if canonical.get("canonical_gaps"):
        raise ValueError("T45_CANONICAL_GAPS_NOT_ZERO")

    evidence_rows=[
        row for row in (t2.get("accepted_evidence") or [])
        if isinstance(row,Mapping)
    ]
    if int((t2.get("counts") or {}).get("evidence_rows_rejected") or 0) != 0:
        raise ValueError("T2_REJECTED_EVIDENCE_NOT_ZERO")
    for row in evidence_rows:
        _validate_evidence_row(row)
    evidence_by_hash=_index_unique(evidence_rows,"evidence_sha256","EVIDENCE")

    reviews=[
        row for row in (t3.get("accepted_reviews") or [])
        if isinstance(row,Mapping)
    ]
    if int((t3.get("counts") or {}).get("review_rows_rejected") or 0) != 0:
        raise ValueError("T3_REJECTED_REVIEW_NOT_ZERO")
    if int((t3.get("counts") or {}).get("unreviewed_proposals") or 0) != 0:
        raise ValueError("T3_UNREVIEWED_NOT_ZERO")
    review_by_decision=_index_unique(reviews,"decision_id","T3_REVIEW")

    legacy_rows=[dict(row) for row in legacy_review_rows]
    legacy_by_decision=_index_unique(legacy_rows,"decision_id","LEGACY_REVIEW")

    canonical_rows=[
        row for row in (canonical.get("registry") or [])
        if isinstance(row,Mapping) and bool(row.get("active_at_snapshot"))
    ]
    if len(canonical_rows) != active:
        raise ValueError(f"T45_ACTIVE_ROW_COUNT_MISMATCH:{len(canonical_rows)}:{active}")

    audited=[]
    provenance_failures=[]
    confidence_counts={"HIGH":0,"MEDIUM":0,"LOW":0}

    for row in canonical_rows:
        symbol=str(row.get("symbol") or "").upper()
        required=("resolution_status","taxonomy_version","valid_from","review_status","provenance")
        missing=[key for key in required if row.get(key) in (None,"")]
        if not symbol or missing or row.get("canonical") is not True:
            provenance_failures.append({
                "symbol":symbol or None,
                "reason":"CANONICAL_ROW_INCOMPLETE",
                "missing":missing,
            })
            continue
        status=str(row.get("resolution_status") or "")
        if status=="EXPLICITLY_EXCLUDED":
            if not row.get("exclusion_reason") or row.get("eligible_for_rotation") is not False:
                provenance_failures.append({"symbol":symbol,"reason":"EXCLUSION_SHAPE_INVALID"})
                continue
        else:
            if not row.get("primary_sector"):
                provenance_failures.append({"symbol":symbol,"reason":"PRIMARY_SECTOR_MISSING"})
                continue

        provenance=row.get("provenance") if isinstance(row.get("provenance"),Mapping) else {}
        source_layer=str(provenance.get("source_layer") or "")
        evidence_refs=[]
        source_types=[]
        source_urls=[]
        source_ids=[]
        decision_id=str(provenance.get("decision_id") or "")
        review_basis=None
        reviewer_id=None
        reviewed_at=None
        policy_override=provenance.get("policy_override")

        if source_layer=="T3_REVIEW":
            review=review_by_decision.get(decision_id)
            if review is None:
                provenance_failures.append({"symbol":symbol,"reason":"T3_DECISION_NOT_FOUND","decision_id":decision_id})
                continue
            if str(review.get("symbol") or "").upper()!=symbol:
                provenance_failures.append({"symbol":symbol,"reason":"T3_DECISION_SYMBOL_MISMATCH","decision_id":decision_id})
                continue
            reviewer_id=review.get("reviewer_id")
            reviewed_at=review.get("reviewed_at")
            review_basis=review.get("review_basis")
            hashes=list(review.get("source_evidence_sha256") or [])
            canonical_hashes=list(provenance.get("source_evidence_sha256") or [])
            if sorted(hashes)!=sorted(canonical_hashes):
                provenance_failures.append({"symbol":symbol,"reason":"CANONICAL_T3_EVIDENCE_HASH_MISMATCH"})
                continue
            if not hashes:
                provenance_failures.append({"symbol":symbol,"reason":"T3_REVIEW_HAS_NO_EVIDENCE"})
                continue
            missing_hashes=[h for h in hashes if h not in evidence_by_hash]
            if missing_hashes:
                provenance_failures.append({"symbol":symbol,"reason":"T3_EVIDENCE_HASH_UNRESOLVED","hashes":missing_hashes})
                continue
            evs=[evidence_by_hash[h] for h in hashes]
            if any(str(ev.get("symbol") or "").upper()!=symbol for ev in evs):
                provenance_failures.append({"symbol":symbol,"reason":"T3_EVIDENCE_SYMBOL_MISMATCH"})
                continue
            evidence_refs=hashes
            source_types=[str(ev["source_type"]) for ev in evs]
            source_urls=[str(ev["source_url"]) for ev in evs]
            source_ids=[str(ev["source_id"]) for ev in evs]
            if any(x in (None,"") for x in (reviewer_id,reviewed_at,review_basis)):
                provenance_failures.append({"symbol":symbol,"reason":"T3_REVIEW_PROVENANCE_INCOMPLETE"})
                continue
            if policy_override is not None:
                if not isinstance(policy_override,Mapping) or not policy_override.get("policy_source"):
                    provenance_failures.append({"symbol":symbol,"reason":"POLICY_OVERRIDE_PROVENANCE_INCOMPLETE"})
                    continue

        elif source_layer=="T45_LEGACY_CANONICAL_REVIEW":
            review=legacy_by_decision.get(decision_id)
            if review is None:
                provenance_failures.append({"symbol":symbol,"reason":"LEGACY_DECISION_NOT_FOUND","decision_id":decision_id})
                continue
            if str(review.get("symbol") or "").upper()!=symbol:
                provenance_failures.append({"symbol":symbol,"reason":"LEGACY_DECISION_SYMBOL_MISMATCH"})
                continue
            required_legacy=("source_url","source_type","claim_basis","reviewer_id","reviewed_at","review_basis")
            if any(review.get(k) in (None,"") for k in required_legacy):
                provenance_failures.append({"symbol":symbol,"reason":"LEGACY_REVIEW_PROVENANCE_INCOMPLETE"})
                continue
            ev={
                "symbol":symbol,
                "source_url":str(review["source_url"]),
                "source_type":str(review["source_type"]),
                "claim_basis":str(review["claim_basis"]),
                "primary_sector":str(review["primary_sector"]),
                "secondary_sectors":sorted(set(review.get("secondary_sectors") or [])),
            }
            expected_hash=_sha256_json(ev)
            canonical_hashes=list(provenance.get("source_evidence_sha256") or [])
            if canonical_hashes != [expected_hash]:
                provenance_failures.append({"symbol":symbol,"reason":"LEGACY_EVIDENCE_HASH_MISMATCH"})
                continue
            evidence_refs=[expected_hash]
            source_types=[str(review["source_type"])]
            source_urls=[str(review["source_url"])]
            source_ids=[decision_id]
            reviewer_id=review["reviewer_id"]
            reviewed_at=review["reviewed_at"]
            review_basis=review["review_basis"]

        else:
            provenance_failures.append({"symbol":symbol,"reason":f"UNSUPPORTED_CANONICAL_SOURCE_LAYER:{source_layer}"})
            continue

        grades=[_confidence_for_source_type(source_type) for source_type in source_types]
        confidence=_min_confidence(grades)
        confidence_counts[confidence]+=1
        audited_row=dict(row)
        audited_row["taxonomy_confidence"]=confidence
        audited_row["confidence_status"]="T7_AUDITED"
        audited_row["confidence_basis"]={
            "method":"MIN_SOURCE_AUTHORITY_GRADE",
            "source_types":sorted(set(source_types)),
            "source_urls":sorted(set(source_urls)),
            "source_ids":sorted(set(source_ids)),
            "evidence_sha256":sorted(evidence_refs),
            "decision_id":decision_id,
            "reviewer_id":reviewer_id,
            "reviewed_at":reviewed_at,
            "review_basis":review_basis,
            "policy_override_audited":policy_override is not None,
        }
        audited.append(audited_row)

    anchors=[]
    policy_anchors=anchor_policy.get("external_anchors") if isinstance(anchor_policy.get("external_anchors"),Mapping) else {}
    for row in canonical.get("anchor_registry") or []:
        if not isinstance(row,Mapping):
            continue
        symbol=str(row.get("symbol") or "").upper()
        policy=policy_anchors.get(symbol) if isinstance(policy_anchors,Mapping) else None
        if not isinstance(policy,Mapping):
            provenance_failures.append({"symbol":symbol,"reason":"ANCHOR_POLICY_NOT_FOUND"})
            continue
        checks=(
            row.get("primary_sector")==policy.get("primary_sector"),
            row.get("rotation_scoring")==policy.get("rotation_scoring"),
            bool(row.get("rs_benchmark"))==bool(policy.get("rs_benchmark")),
            row.get("role")==policy.get("role"),
        )
        if not all(checks):
            provenance_failures.append({"symbol":symbol,"reason":"ANCHOR_POLICY_MISMATCH"})
            continue
        anchor=dict(row)
        anchor["taxonomy_confidence"]="HIGH"
        anchor["confidence_status"]="T7_AUDITED"
        anchor["confidence_basis"]={
            "method":"CANONICAL_PROJECT_POLICY",
            "policy_source":anchor_policy.get("source_policy"),
            "policy_sha256":_sha256_json(anchor_policy),
        }
        anchors.append(anchor)

    graded=len(audited)
    high_medium=confidence_counts["HIGH"]+confidence_counts["MEDIUM"]
    high_medium_pct=(high_medium/graded*100.0) if graded else 0.0
    low_pct=(confidence_counts["LOW"]/graded*100.0) if graded else 0.0
    provenance_complete=(graded==active and not provenance_failures)
    threshold_pass=(high_medium_pct>=95.0 and low_pct<=5.0)
    t7_pass=provenance_complete and threshold_pass and len(anchors)==len(canonical.get("anchor_registry") or [])

    return {
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "taxonomy_version":canonical.get("taxonomy_version"),
        "snapshot_at":canonical.get("snapshot_at"),
        "decision_authority":DECISION_AUTHORITY,
        "execution_effect":EXECUTION_EFFECT,
        "runtime_mutation":False,
        "taxonomy_exhaustive":False,
        "t7_status":"PASS" if t7_pass else "FAIL",
        "confidence_policy":{
            "HIGH":sorted(HIGH_SOURCE_TYPES),
            "MEDIUM":sorted(MEDIUM_SOURCE_TYPES),
            "LOW":sorted(LOW_SOURCE_TYPES),
            "aggregation":"MIN_SOURCE_AUTHORITY_GRADE",
            "high_plus_medium_min_pct":95.0,
            "low_max_pct":5.0,
        },
        "counts":{
            "active_universe":active,
            "audited_active_rows":graded,
            "high":confidence_counts["HIGH"],
            "medium":confidence_counts["MEDIUM"],
            "low":confidence_counts["LOW"],
            "high_plus_medium":high_medium,
            "external_anchors_audited":len(anchors),
            "provenance_failures":len(provenance_failures),
        },
        "metrics":{
            "confidence_coverage_pct":(graded/active*100.0) if active else 0.0,
            "high_plus_medium_pct":high_medium_pct,
            "low_pct":low_pct,
            "provenance_completeness_pct":(graded/active*100.0) if active else 0.0,
        },
        "gates":{
            "all_active_rows_audited":graded==active,
            "provenance_complete":provenance_complete,
            "high_plus_medium_threshold_pass":high_medium_pct>=95.0,
            "low_threshold_pass":low_pct<=5.0,
            "external_anchor_audit_pass":len(anchors)==len(canonical.get("anchor_registry") or []),
        },
        "audited_registry":audited,
        "audited_anchor_registry":anchors,
        "provenance_failures":provenance_failures,
    }
