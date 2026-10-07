from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from typing import Any, Mapping

MODEL = "SPOT_V4_GLOBAL_TAXONOMY_V2_T6_BREADTH"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"


def _sha256_json(value: Any) -> str:
    raw=json.dumps(value,sort_keys=True,separators=(",",":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _symbol(value: Any) -> str:
    return str(value or "").strip().upper()


def build_t6_primary_breadth_taxonomy(
    *,
    canonical: Mapping[str, Any],
    sector_framework: Mapping[str, Any],
) -> dict[str, Any]:
    counts=canonical.get("counts") if isinstance(canonical.get("counts"),Mapping) else {}
    coverage=canonical.get("coverage") if isinstance(canonical.get("coverage"),Mapping) else {}
    active=int(counts.get("active_universe") or 0)
    resolved=int(counts.get("resolved") or 0)
    pending=int(counts.get("pending_canonical_review") or 0)
    if active <= 0 or resolved != active or pending != 0:
        raise ValueError("T45_CANONICAL_NOT_FULLY_RESOLVED")
    if float(coverage.get("universe_resolution_coverage_pct") or 0.0) != 100.0:
        raise ValueError("T45_UNIVERSE_RESOLUTION_NOT_100")
    if canonical.get("canonical_gaps"):
        raise ValueError("T45_CANONICAL_GAPS_NOT_ZERO")

    framework=sector_framework.get("sectors") if isinstance(sector_framework.get("sectors"),Mapping) else {}
    allowed=set(str(x) for x in framework)
    if not allowed or "OTHER" in allowed:
        raise ValueError("INVALID_SECTOR_FRAMEWORK")

    sectors={}
    for sector_id in sorted(allowed):
        raw_label=framework.get(sector_id)
        if isinstance(raw_label, Mapping):
            label=str(raw_label.get("label") or sector_id)
        elif raw_label not in (None, ""):
            label=str(raw_label)
        else:
            label=sector_id
        sectors[sector_id]={"label":label,"symbols":[]}
    secondary_context: dict[str,list[str]]=defaultdict(list)
    excluded: list[str]=[]
    active_anchor_only: list[str]=[]
    primary_assignments: list[str]=[]

    rows=[
        row for row in (canonical.get("registry") or [])
        if isinstance(row,Mapping) and bool(row.get("active_at_snapshot"))
    ]
    if len(rows) != active:
        raise ValueError(f"T45_ACTIVE_ROW_COUNT_MISMATCH:{len(rows)}:{active}")

    for row in rows:
        symbol=_symbol(row.get("symbol"))
        status=str(row.get("resolution_status") or "")
        canonical_flag=bool(row.get("canonical"))
        eligible=row.get("eligible_for_rotation")
        scoring=str(row.get("rotation_scoring") or "")
        primary=row.get("primary_sector")
        secondary=sorted(set(str(x) for x in (row.get("secondary_sectors") or [])))

        if not symbol or not canonical_flag:
            raise ValueError(f"NON_CANONICAL_ACTIVE_ROW:{symbol}")

        if status=="EXPLICITLY_EXCLUDED":
            if eligible is not False or primary is not None or secondary:
                raise ValueError(f"INVALID_EXCLUSION_SHAPE:{symbol}")
            excluded.append(symbol)
            continue

        if primary is None or str(primary) not in allowed:
            raise ValueError(f"INVALID_PRIMARY_SECTOR:{symbol}:{primary}")
        if str(primary)=="OTHER" or "OTHER" in secondary:
            raise ValueError(f"OTHER_SECTOR_PROHIBITED:{symbol}")
        unknown=sorted(set(secondary)-allowed)
        if unknown:
            raise ValueError(f"UNKNOWN_SECONDARY_SECTOR:{symbol}:{unknown}")
        if str(primary) in secondary:
            raise ValueError(f"PRIMARY_DUPLICATED_IN_SECONDARY:{symbol}")

        if eligible is True and scoring=="YES":
            sectors[str(primary)]["symbols"].append(symbol)
            primary_assignments.append(symbol)
            for sector_id in secondary:
                secondary_context[sector_id].append(symbol)
            continue

        if scoring=="ANCHOR_ONLY":
            active_anchor_only.append(symbol)
            continue

        raise ValueError(f"NON_BREADTH_CLASSIFIED_ROW:{symbol}:{eligible}:{scoring}")

    external_anchor_symbols: list[str]=[]
    for row in canonical.get("anchor_registry") or []:
        if not isinstance(row,Mapping):
            continue
        symbol=_symbol(row.get("symbol"))
        if not symbol:
            continue
        if str(row.get("rotation_scoring") or "")!="ANCHOR_ONLY":
            raise ValueError(f"EXTERNAL_ANCHOR_NOT_ANCHOR_ONLY:{symbol}")
        external_anchor_symbols.append(symbol)

    for sector in sectors.values():
        sector["symbols"]=sorted(set(sector["symbols"]))
    secondary_payload={
        sector_id:sorted(set(symbols))
        for sector_id,symbols in sorted(secondary_context.items())
    }

    unique_primary=set(primary_assignments)
    if len(primary_assignments)!=len(unique_primary):
        raise ValueError("PRIMARY_BREADTH_DOUBLE_COUNT")
    excluded_set=set(excluded)
    if unique_primary & excluded_set:
        raise ValueError("EXCLUDED_SYMBOL_IN_PRIMARY_BREADTH")
    if unique_primary & set(active_anchor_only):
        raise ValueError("ANCHOR_ONLY_IN_PRIMARY_BREADTH")
    if unique_primary & set(external_anchor_symbols):
        raise ValueError("EXTERNAL_ANCHOR_IN_PRIMARY_BREADTH")

    expected_eligible=active-len(excluded_set)-len(set(active_anchor_only))
    if len(unique_primary)!=expected_eligible:
        raise ValueError(
            f"PRIMARY_BREADTH_DENOMINATOR_MISMATCH:{len(unique_primary)}:{expected_eligible}"
        )
    sector_sum=sum(len(row["symbols"]) for row in sectors.values())
    if sector_sum!=len(unique_primary):
        raise ValueError(f"SECTOR_MEMBER_SUM_MISMATCH:{sector_sum}:{len(unique_primary)}")

    primary_taxonomy={
        "model":"SPOT_V4_GLOBAL_TAXONOMY_V2_PRIMARY_BREADTH_TAXONOMY",
        "schema_version":"1.0.0",
        "taxonomy_version":canonical.get("taxonomy_version"),
        "taxonomy_mode":"CANONICAL_PRIMARY_ONLY",
        "status":"T6_SOURCE_VALIDATED_PREVIEW",
        "source_document":"GLOBAL_TAXONOMY_V2_T45_CANONICAL",
        "source_policy":"PRIMARY_ONLY_BREADTH_SECONDARY_CONTEXT_ONLY",
        "exhaustive":False,
        "coverage_complete":True,
        "decision_authority":DECISION_AUTHORITY,
        "execution_effect":EXECUTION_EFFECT,
        "membership_policy":"PRIMARY_ONLY",
        "secondary_membership_effect":"CONTEXT_ONLY_NO_BREADTH_DENOMINATOR",
        "excluded_symbols":sorted(excluded_set),
        "active_anchor_only_symbols":sorted(set(active_anchor_only)),
        "external_anchor_symbols":sorted(set(external_anchor_symbols)),
        "sectors":sectors,
    }

    return {
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "taxonomy_version":canonical.get("taxonomy_version"),
        "snapshot_at":canonical.get("snapshot_at"),
        "decision_authority":DECISION_AUTHORITY,
        "execution_effect":EXECUTION_EFFECT,
        "runtime_mutation":False,
        "taxonomy_exhaustive":False,
        "breadth_policy":"PRIMARY_ONLY",
        "secondary_membership_effect":"CONTEXT_ONLY",
        "leader_density_denominator_policy":"PRIMARY_ONLY",
        "counts":{
            "active_universe":active,
            "rotation_eligible_primary_members":len(unique_primary),
            "explicitly_excluded":len(excluded_set),
            "active_anchor_only":len(set(active_anchor_only)),
            "external_anchor_only":len(set(external_anchor_symbols)),
            "primary_assignment_count":len(primary_assignments),
            "unique_primary_members":len(unique_primary),
            "secondary_context_assignments":sum(len(x) for x in secondary_payload.values()),
            "sectors":len(sectors),
            "sectors_with_primary_members":sum(bool(x["symbols"]) for x in sectors.values()),
        },
        "audits":{
            "primary_member_sum_equals_unique_members":sector_sum==len(unique_primary),
            "primary_member_count_equals_rotation_eligible":len(unique_primary)==expected_eligible,
            "primary_double_count_count":len(primary_assignments)-len(unique_primary),
            "excluded_overlap_primary":sorted(unique_primary & excluded_set),
            "active_anchor_overlap_primary":sorted(unique_primary & set(active_anchor_only)),
            "external_anchor_overlap_primary":sorted(unique_primary & set(external_anchor_symbols)),
            "secondary_used_in_breadth_denominator":False,
            "other_bucket_present":False,
        },
        "secondary_context":secondary_payload,
        "primary_breadth_taxonomy":primary_taxonomy,
        "primary_breadth_taxonomy_sha256":_sha256_json(primary_taxonomy),
    }
