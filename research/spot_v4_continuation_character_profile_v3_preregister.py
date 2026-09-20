#!/usr/bin/env python3
from __future__ import annotations

"""Pre-register Continuation character profiles from the frozen V3.1 causal dataset.

This stage MUST NOT read V3.2 outcomes.  It freezes:
- eligible Continuation rows;
- mutually exclusive causal character paths;
- chronological development/holdout split;
- acceptance thresholds for the later outcome-scoring stage.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_CONTINUATION_CHARACTER_PROFILE_DISCOVERY_V3_PREREGISTER"
SCHEMA_VERSION = "1.0.0"

EXPECTED_V31_DATASET_SHA = (
    "21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee"
)
EXPECTED_V31_FIXTURE_SHA = (
    "064c3f6b8e0d6292a2392988424eb828401fb5f1a9a693b4440ddc6437f631b8"
)
STRATEGY_ID = "CONTINUATION_V4"
STRATEGY_VERSION = "4.0.0-rc1-paper"
CUTOFF = "2026-09-16T00:00:00Z"

PROFILE_HTF_SETUP_THEN_LTF_REACCEL = "HTF_SETUP_THEN_LTF_REACCEL"
PROFILE_LTF_LEADS_HTF_CONFIRMATION = "LTF_LEADS_HTF_CONFIRMATION"
PROFILE_SYNCHRONIZED_DUAL_BOS = "SYNCHRONIZED_DUAL_BOS"
PROFILE_HTF_SETUP_WITHOUT_FRESH_LTF_BOS = "HTF_SETUP_WITHOUT_FRESH_LTF_BOS"
PROFILE_LTF_BOS_WITHOUT_FRESH_HTF_SETUP = "LTF_BOS_WITHOUT_FRESH_HTF_SETUP"
PROFILE_STRUCTURE_PRESENT_NO_FRESH_SEQUENCE = "STRUCTURE_PRESENT_NO_FRESH_SEQUENCE"

PROFILES = (
    PROFILE_HTF_SETUP_THEN_LTF_REACCEL,
    PROFILE_LTF_LEADS_HTF_CONFIRMATION,
    PROFILE_SYNCHRONIZED_DUAL_BOS,
    PROFILE_HTF_SETUP_WITHOUT_FRESH_LTF_BOS,
    PROFILE_LTF_BOS_WITHOUT_FRESH_HTF_SETUP,
    PROFILE_STRUCTURE_PRESENT_NO_FRESH_SEQUENCE,
)

ACCEPTANCE = {
    "baseline": "SAME_WINDOW_ALL_ELIGIBLE_STRUCTURED_CONTINUATION",
    "minimum_routed_each_window": 10,
    "minimum_decisive_each_window": 8,
    "minimum_tp1_first_rate_pct_each_window": 65.0,
    "minimum_tp1_rate_uplift_pp_each_window": 10.0,
    "pass_effect": "P3_RESEARCH_CANDIDATE_AVAILABLE_ONLY",
    "canonical_promotion_allowed": False,
    "runtime_mutation_allowed": False,
    "profile_blocker_promotion_allowed": False,
}

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "outcome_source_read": False,
    "selection_uses_outcome": False,
    "feature_recomputed_after_outcome": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "runtime_mutation": False,
}


def _json_canonical(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def _semantic_sha(value: Any) -> str:
    return hashlib.sha256(_json_canonical(value).encode("utf-8")).hexdigest()


def _parse_ts(value: Any) -> datetime:
    if not value:
        raise ValueError("TIMESTAMP_REQUIRED")
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _owner_plan(row: Mapping[str, Any]) -> Mapping[str, Any]:
    plans = row.get("owner_plans")
    if not isinstance(plans, list) or len(plans) != 1 or not isinstance(plans[0], Mapping):
        raise ValueError("CONTINUATION_OWNER_PLAN_CARDINALITY_INVALID")
    return plans[0]


def _channel(plan: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    structure = plan.get("structure_provenance")
    if not isinstance(structure, Mapping):
        return {}
    channels = structure.get("channels")
    if not isinstance(channels, list):
        return {}
    for item in channels:
        if isinstance(item, Mapping) and str(item.get("channel") or "") == name:
            return item
    return {}


def _bos_event_at(channel: Mapping[str, Any]) -> str | None:
    event = channel.get("bullish_bos_after_choch")
    if not isinstance(event, Mapping):
        return None
    value = event.get("event_at")
    return str(value) if value else None


def classify_character(plan: Mapping[str, Any]) -> dict[str, Any]:
    structure = plan.get("structure_provenance")
    if not isinstance(structure, Mapping):
        raise ValueError("STRUCTURE_PROVENANCE_REQUIRED_FOR_PROFILE")

    internal = _channel(plan, "internal_execution")
    setup = _channel(plan, "setup_structure")
    internal_fresh = bool(internal.get("fresh_bullish_choch_then_bos"))
    setup_fresh = bool(setup.get("fresh_bullish_choch_then_bos"))
    internal_bos_at = _bos_event_at(internal)
    setup_bos_at = _bos_event_at(setup)

    if internal_fresh and setup_fresh and internal_bos_at and setup_bos_at:
        i_at = _parse_ts(internal_bos_at)
        s_at = _parse_ts(setup_bos_at)
        if s_at < i_at:
            profile = PROFILE_HTF_SETUP_THEN_LTF_REACCEL
            order = "SETUP_15M_THEN_INTERNAL_5M"
        elif i_at < s_at:
            profile = PROFILE_LTF_LEADS_HTF_CONFIRMATION
            order = "INTERNAL_5M_THEN_SETUP_15M"
        else:
            profile = PROFILE_SYNCHRONIZED_DUAL_BOS
            order = "SYNCHRONIZED_5M_15M"
    elif setup_fresh:
        profile = PROFILE_HTF_SETUP_WITHOUT_FRESH_LTF_BOS
        order = "SETUP_15M_ONLY"
    elif internal_fresh:
        profile = PROFILE_LTF_BOS_WITHOUT_FRESH_HTF_SETUP
        order = "INTERNAL_5M_ONLY"
    else:
        profile = PROFILE_STRUCTURE_PRESENT_NO_FRESH_SEQUENCE
        order = "NO_FRESH_DUAL_SEQUENCE"

    return {
        "profile": profile,
        "structure_order": order,
        "internal_fresh_bullish_choch_then_bos": internal_fresh,
        "setup_fresh_bullish_choch_then_bos": setup_fresh,
        "internal_bos_at": internal_bos_at,
        "setup_bos_at": setup_bos_at,
        "entry_trigger_type": structure.get("entry_trigger_type"),
        "entry_trigger_tf": structure.get("entry_trigger_tf"),
        "waited_for_secondary_confirmation": structure.get(
            "waited_for_secondary_confirmation"
        ),
        "first_bos_tf": structure.get("first_bos_tf"),
        "structure_provenance_complete": bool(
            structure.get("structure_provenance_complete")
        ),
        "native_forward_observability": bool(
            structure.get("native_forward_observability")
        ),
    }


def _eligible(row: Mapping[str, Any]) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if str(row.get("cluster_type") or "") != "GENERATION":
        reasons.append("NOT_GENERATION")
        return False, reasons
    plan = _owner_plan(row)
    if str(plan.get("owner_strategy_id") or "") != STRATEGY_ID:
        reasons.append("WRONG_STRATEGY")
    if str(plan.get("owner_strategy_version") or "") != STRATEGY_VERSION:
        reasons.append("WRONG_STRATEGY_VERSION")
    geometry = plan.get("plan_geometry")
    if not isinstance(geometry, Mapping) or not bool(
        geometry.get("full_plan_integrity_pass")
    ):
        reasons.append("FULL_PLAN_INTEGRITY_NOT_PASS")
    structure = plan.get("structure_provenance")
    if not isinstance(structure, Mapping):
        reasons.append("STRUCTURE_PROVENANCE_NOT_AVAILABLE")
    else:
        if not bool(structure.get("structure_provenance_complete")):
            reasons.append("STRUCTURE_PROVENANCE_INCOMPLETE")
        if bool(structure.get("historical_reconstruction")):
            reasons.append("HISTORICAL_RECONSTRUCTION_FORBIDDEN")
        if bool(structure.get("selection_uses_outcome")):
            reasons.append("STRUCTURE_SELECTION_USES_OUTCOME")
    temporal = row.get("temporal_integrity")
    if not isinstance(temporal, Mapping) or str(temporal.get("status") or "") != "PASS":
        reasons.append("TEMPORAL_INTEGRITY_NOT_PASS")
    return not reasons, reasons


def build_preregistration(v31_path: Path, *, observed_at: str | None = None) -> dict[str, Any]:
    raw_bytes = v31_path.read_bytes()
    file_sha = hashlib.sha256(raw_bytes).hexdigest()
    if file_sha != EXPECTED_V31_FIXTURE_SHA:
        raise ValueError(f"V31_FIXTURE_SHA_DRIFT:{file_sha}")
    v31 = json.loads(raw_bytes)
    if v31.get("dataset_sha256") != EXPECTED_V31_DATASET_SHA:
        raise ValueError("V31_DATASET_SHA_DRIFT")
    if v31.get("outcome_source_read") is not False:
        raise ValueError("V31_OUTCOME_BOUNDARY_INVALID")

    generation_rows = [
        row for row in v31.get("rows", [])
        if isinstance(row, Mapping) and row.get("cluster_type") == "GENERATION"
    ]
    if len(generation_rows) != 163:
        raise ValueError(f"CONTINUATION_DENOMINATOR_CHANGED:{len(generation_rows)}")

    cutoff = _parse_ts(CUTOFF)
    eligible_rows: list[dict[str, Any]] = []
    exclusions = Counter()
    full_plan_pass = 0
    structure_available = 0

    for row in generation_rows:
        plan = _owner_plan(row)
        geometry = plan.get("plan_geometry")
        if isinstance(geometry, Mapping) and bool(geometry.get("full_plan_integrity_pass")):
            full_plan_pass += 1
        if isinstance(plan.get("structure_provenance"), Mapping):
            structure_available += 1

        ok, reasons = _eligible(row)
        if not ok:
            for reason in reasons:
                exclusions[reason] += 1
            continue

        causal = classify_character(plan)
        decision_at = str(row.get("decision_anchor_at") or plan.get("decision_at") or "")
        window = "DEVELOPMENT" if _parse_ts(decision_at) < cutoff else "HOLDOUT"
        geometry = plan["plan_geometry"]
        eligible_rows.append(
            {
                "generation_id": row.get("generation_id"),
                "signal_id": plan.get("signal_id"),
                "symbol": row.get("symbol"),
                "decision_at": decision_at,
                "window": window,
                "profile": causal["profile"],
                "causal_character": causal,
                "lane": plan.get("lane"),
                "entry_type": plan.get("entry_type"),
                "risk_pct": geometry.get("risk_pct_computed"),
                "tp1_distance_pct": geometry.get("tp1_distance_pct"),
                "full_plan_integrity_pass": True,
                "temporal_integrity_status": (row.get("temporal_integrity") or {}).get(
                    "status"
                ),
            }
        )

    eligible_rows.sort(key=lambda item: (item["decision_at"], str(item["generation_id"])))
    counts = Counter((row["profile"], row["window"]) for row in eligible_rows)
    profile_summary: dict[str, Any] = {}
    for name in PROFILES:
        dev = counts[(name, "DEVELOPMENT")]
        holdout = counts[(name, "HOLDOUT")]
        profile_summary[name] = {
            "development_routed": dev,
            "holdout_routed": holdout,
            "total_routed": dev + holdout,
            "pre_outcome_sample_gate": (
                dev >= ACCEPTANCE["minimum_routed_each_window"]
                and holdout >= ACCEPTANCE["minimum_routed_each_window"]
            ),
        }

    scored_profiles = [
        name
        for name, summary in profile_summary.items()
        if summary["pre_outcome_sample_gate"]
    ]

    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at
        or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_v31": {
            "path": str(v31_path),
            "dataset_sha256": EXPECTED_V31_DATASET_SHA,
            "file_sha256": file_sha,
        },
        "scope": {
            "strategy_id": STRATEGY_ID,
            "strategy_version": STRATEGY_VERSION,
            "generation_count": len(generation_rows),
            "full_plan_integrity_pass_count": full_plan_pass,
            "structure_provenance_available_count": structure_available,
            "eligible_profile_row_count": len(eligible_rows),
            "eligibility": [
                "GENERATION cluster",
                f"{STRATEGY_ID}@{STRATEGY_VERSION}",
                "full_plan_integrity_pass == true",
                "native structure_provenance present and complete",
                "historical_reconstruction == false",
                "selection_uses_outcome == false",
                "temporal_integrity.status == PASS",
            ],
        },
        "chronological_split": {
            "cutoff": CUTOFF,
            "development_rule": f"decision_at < {CUTOFF}",
            "holdout_rule": f"decision_at >= {CUTOFF}",
            "development_count": sum(
                row["window"] == "DEVELOPMENT" for row in eligible_rows
            ),
            "holdout_count": sum(row["window"] == "HOLDOUT" for row in eligible_rows),
        },
        "profile_definitions": {
            PROFILE_HTF_SETUP_THEN_LTF_REACCEL: (
                "fresh 15M setup CHoCH->BOS exists before fresh 5M internal "
                "CHoCH->BOS; represents HTF setup ownership followed by LTF re-acceleration"
            ),
            PROFILE_LTF_LEADS_HTF_CONFIRMATION: (
                "fresh 5M internal CHoCH->BOS exists before fresh 15M setup "
                "CHoCH->BOS; represents LTF lead followed by HTF confirmation"
            ),
            PROFILE_SYNCHRONIZED_DUAL_BOS: (
                "fresh 5M and 15M BOS timestamps are equal"
            ),
            PROFILE_HTF_SETUP_WITHOUT_FRESH_LTF_BOS: (
                "fresh 15M setup sequence is present but no fresh 5M internal BOS sequence"
            ),
            PROFILE_LTF_BOS_WITHOUT_FRESH_HTF_SETUP: (
                "fresh 5M internal sequence is present but no fresh 15M setup BOS sequence"
            ),
            PROFILE_STRUCTURE_PRESENT_NO_FRESH_SEQUENCE: (
                "native structure provenance exists but neither channel has a fresh bullish CHoCH->BOS sequence"
            ),
        },
        "profile_summary_pre_outcome": profile_summary,
        "profiles_eligible_for_outcome_acceptance_scoring": scored_profiles,
        "acceptance": ACCEPTANCE,
        "exclusion_counts": dict(sorted(exclusions.items())),
        "rows": eligible_rows,
        **SAFETY,
    }
    if len(eligible_rows) != 77:
        raise ValueError(f"ELIGIBLE_DENOMINATOR_CHANGED:{len(eligible_rows)}")
    if result["chronological_split"]["development_count"] != 24:
        raise ValueError("DEVELOPMENT_DENOMINATOR_CHANGED")
    if result["chronological_split"]["holdout_count"] != 53:
        raise ValueError("HOLDOUT_DENOMINATOR_CHANGED")
    if scored_profiles != [PROFILE_HTF_SETUP_THEN_LTF_REACCEL]:
        raise ValueError(f"PREREGISTERED_SCORING_SCOPE_CHANGED:{scored_profiles}")
    result["dataset_sha256"] = _semantic_sha(
        {key: value for key, value in result.items() if key != "dataset_sha256"}
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--v31", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-at")
    args = parser.parse_args()
    result = build_preregistration(args.v31, observed_at=args.observed_at)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "model": result["model"],
                "dataset_sha256": result["dataset_sha256"],
                "scope": result["scope"],
                "chronological_split": result["chronological_split"],
                "profile_summary_pre_outcome": result[
                    "profile_summary_pre_outcome"
                ],
                "profiles_eligible_for_outcome_acceptance_scoring": result[
                    "profiles_eligible_for_outcome_acceptance_scoring"
                ],
            },
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
