from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any, Mapping

from scripts import spot_v4_rise_profile_shadow_v2 as v2run
from screener_v33.spot_v4.rise_profile_shadow import realized_outcome_profile
from screener_v33.spot_v4.rise_profile_shadow_v2 import CORE_COMPLETENESS_FIELDS
from screener_v33.spot_v4.rise_profile_shadow_v3 import (
    DECISION_CLASSES,
    EXECUTION_EFFECT,
    MODEL,
    PROFILE_ENTRY_MODEL,
    SCHEMA_VERSION,
    classify_decision_profile_v3,
    profile_contract_v3,
)
from screener_v33.spot_v4.strategy_matrix_shadow import extract_facts

MACRO_ONLY_CORE_FIELDS = {"rs_1h_vs_btc_pp", "rs_4h_vs_btc_pp"}


def _missing_core(facts: Mapping[str, Any]) -> list[str]:
    return [field for field in CORE_COMPLETENESS_FIELDS if facts.get(field) is None]


def _macro_event_time_causal(macro_row: Mapping[str, Any] | None, detection_at: datetime) -> bool:
    if not isinstance(macro_row, Mapping):
        return False
    if macro_row.get("context_complete") is not True:
        return False
    rs = macro_row.get("relative_strength")
    btc = macro_row.get("btc")
    usdt = macro_row.get("usdt_d")
    if not isinstance(rs, Mapping) or rs.get("relative_strength_complete") is not True:
        return False
    if not isinstance(btc, Mapping) or btc.get("btc_context_complete") is not True:
        return False

    timestamps = [
        rs.get("coin_closed_bar_cutoff_at"),
        btc.get("btc_closed_bar_cutoff_at"),
    ]
    if isinstance(usdt, Mapping) and usdt.get("usdt_d_sample_at"):
        timestamps.append(usdt.get("usdt_d_sample_at"))

    for raw in timestamps:
        parsed = v2run._parse_timestamp(raw)
        if parsed is None or parsed > detection_at:
            return False
    return True


def _locked_cutover(output_root: Path, now: datetime) -> datetime:
    path = output_root / "activation_manifest.json"
    existing = v2run._load(path, {})
    if isinstance(existing, Mapping) and existing.get("cutover_at"):
        parsed = v2run._parse_timestamp(existing.get("cutover_at"))
        if parsed is None:
            raise RuntimeError("RISE_PROFILE_V3_ACTIVATION_MANIFEST_INVALID")
        return parsed
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "cutover_at": v2run._utc_iso(now),
        "forward_only_registration": True,
        "historical_backfill": False,
        "profile_assignment_uses_outcome": False,
        "execution_effect": EXECUTION_EFFECT,
        "v1_shadow_mutation": False,
        "v2_shadow_mutation": False,
        "context_lag_recovery": True,
    }
    v2run._atomic_json(path, payload)
    return now


def _group_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grouped = {name: [] for name in DECISION_CLASSES}
    for row in rows:
        name = str(row.get("decision_profile", {}).get("primary_profile") or "NO_EDGE_UNCLASSIFIED")
        grouped.setdefault(name, []).append(row)
    return {name: v2run._class_stats(grouped.get(name, [])) for name in DECISION_CLASSES}


def _pending_path(output_root: Path, detection_id: str) -> Path:
    return output_root / "context_pending" / f"{detection_id}.json"


def _record_pending(
    *, output_root: Path, detection_id: str, symbol: Any, detection_at: Any,
    now: datetime, reason: str, missing_fields: list[str],
) -> dict[str, Any]:
    path = _pending_path(output_root, detection_id)
    existing = v2run._load(path, {})
    if isinstance(existing, Mapping) and existing.get("detection_id"):
        return dict(existing)
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "detection_id": detection_id,
        "symbol": symbol,
        "detection_at": detection_at,
        "first_pending_at": v2run._utc_iso(now),
        "reason": reason,
        "missing_fields": sorted(missing_fields),
        "resolved_at": None,
        "resolution": None,
        "profile_assignment_uses_outcome": False,
    }
    v2run._atomic_json(path, payload)
    return payload


def _resolve_pending(output_root: Path, detection_id: str, now: datetime, resolution: str) -> bool:
    path = _pending_path(output_root, detection_id)
    existing = v2run._load(path, {})
    if not isinstance(existing, Mapping) or not existing.get("detection_id"):
        return False
    if existing.get("resolved_at"):
        return False
    payload = dict(existing)
    payload["resolved_at"] = v2run._utc_iso(now)
    payload["resolution"] = resolution
    v2run._atomic_json(path, payload)
    return True


def _pending_summary(output_root: Path) -> tuple[int, int, int]:
    unresolved = recovered = timed_out = 0
    root = output_root / "context_pending"
    if not root.exists():
        return 0, 0, 0
    for item in root.glob("*.json"):
        row = v2run._load(item, {})
        if not isinstance(row, Mapping):
            continue
        resolution = row.get("resolution")
        if not row.get("resolved_at"):
            unresolved += 1
        elif resolution == "CAUSAL_MACRO_RECOVERED":
            recovered += 1
        elif resolution == "CONTEXT_WAIT_TIMEOUT":
            timed_out += 1
    return unresolved, recovered, timed_out


def _freeze(
    *, output_root: Path, detection_id: str, facts: Mapping[str, Any], decision: Mapping[str, Any],
    cutover: datetime, now: datetime, context_status: str,
) -> tuple[dict[str, Any], bool]:
    path = output_root / "registrations" / f"{detection_id}.json"
    existing = v2run._load(path, {})
    if isinstance(existing, Mapping) and existing.get("detection_id"):
        return dict(existing), False
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "detection_id": detection_id,
        "symbol": facts.get("symbol"),
        "detection_at": facts.get("detection_at"),
        "cutover_at": v2run._utc_iso(cutover),
        "frozen_at": v2run._utc_iso(now),
        "context_status": context_status,
        "decision_profile": dict(decision),
        "facts_at_detection": dict(facts),
        "profile_assignment_uses_outcome": False,
        "outcome_fields_frozen": False,
        "execution_effect": EXECUTION_EFFECT,
    }
    v2run._atomic_json(path, payload)
    return payload, True


def run(
    *, early_root: Path, macro_root: Path, output_root: Path,
    observed_at: datetime | None = None, active_max_age_min: float = 180.0,
    context_wait_max_min: float = 12.0,
) -> dict[str, Any]:
    now = observed_at or datetime.now(UTC)
    output_root.mkdir(parents=True, exist_ok=True)
    cutover = _locked_cutover(output_root, now)
    early = v2run._records(early_root / "registrations")
    current = v2run._records(early_root / "current")
    macro = v2run._records(macro_root / "registrations")

    historical: list[dict[str, Any]] = []
    forward: list[dict[str, Any]] = []
    active: list[dict[str, Any]] = []
    class_counts = Counter()
    subtype_counts = Counter()
    v2_no_edge_reclassified = Counter()
    macro_causal_join_count = 0
    macro_noncausal_rejected_count = 0
    frozen_new = 0
    pending_this_cycle: list[dict[str, Any]] = []
    recovered_this_cycle = 0
    timeout_this_cycle = 0

    for detection_id, registration in early.items():
        detection_at = v2run._parse_timestamp(
            registration.get("detection_executable_fill_at") or registration.get("first_discovered_at")
        )
        raw_macro = macro.get(detection_id)
        causal_macro = None
        if detection_at is not None and _macro_event_time_causal(raw_macro, detection_at):
            causal_macro = raw_macro
            macro_causal_join_count += 1
        elif raw_macro is not None:
            macro_noncausal_rejected_count += 1

        facts = extract_facts(registration, causal_macro)
        decision = classify_decision_profile_v3(facts)
        primary = str(decision.get("primary_profile") or "NO_EDGE_UNCLASSIFIED")
        class_counts[primary] += 1
        subtype_counts[str(decision.get("profile_subtype") or "UNKNOWN")] += 1
        if decision.get("v3_reclassified_from_v2_no_edge"):
            v2_no_edge_reclassified[primary] += 1

        realized = realized_outcome_profile(v2run._current_outcome(current.get(detection_id, {})))
        historical.append({
            "detection_id": detection_id,
            "symbol": facts.get("symbol"),
            "detection_at": facts.get("detection_at"),
            "decision_profile": decision,
            "realized": realized,
        })

        if detection_at is None or detection_at < cutover:
            continue

        existing = v2run._load(output_root / "registrations" / f"{detection_id}.json", {})
        if isinstance(existing, Mapping) and existing.get("detection_id"):
            frozen = dict(existing)
        else:
            local_facts = extract_facts(registration, None)
            missing_local = _missing_core(local_facts)
            recoverable_context_gap = bool(missing_local) and set(missing_local).issubset(MACRO_ONLY_CORE_FIELDS)
            age_min = max(0.0, (now - detection_at).total_seconds() / 60.0)

            if causal_macro is None and recoverable_context_gap and age_min < context_wait_max_min:
                pending = _record_pending(
                    output_root=output_root,
                    detection_id=detection_id,
                    symbol=local_facts.get("symbol"),
                    detection_at=local_facts.get("detection_at"),
                    now=now,
                    reason="WAIT_CAUSAL_MACRO_CONTEXT",
                    missing_fields=missing_local,
                )
                pending_this_cycle.append({
                    "detection_id": detection_id,
                    "symbol": local_facts.get("symbol"),
                    "age_min": round(age_min, 6),
                    "missing_fields": missing_local,
                    "first_pending_at": pending.get("first_pending_at"),
                })
                continue

            if causal_macro is not None:
                if _resolve_pending(output_root, detection_id, now, "CAUSAL_MACRO_RECOVERED"):
                    recovered_this_cycle += 1
                context_status = "CAUSAL_MACRO_AVAILABLE"
            elif recoverable_context_gap:
                if _resolve_pending(output_root, detection_id, now, "CONTEXT_WAIT_TIMEOUT"):
                    timeout_this_cycle += 1
                context_status = "CONTEXT_WAIT_TIMEOUT"
            else:
                context_status = "NONRECOVERABLE_LOCAL_DATA_INCOMPLETE" if missing_local else "NO_MACRO_REQUIRED"

            facts = extract_facts(registration, causal_macro)
            decision = classify_decision_profile_v3(facts)
            frozen, was_new = _freeze(
                output_root=output_root,
                detection_id=detection_id,
                facts=facts,
                decision=decision,
                cutover=cutover,
                now=now,
                context_status=context_status,
            )
            if was_new:
                frozen_new += 1

        frozen_decision = frozen.get("decision_profile")
        frozen_decision = dict(frozen_decision) if isinstance(frozen_decision, Mapping) else decision
        forward_row = {
            "detection_id": detection_id,
            "symbol": facts.get("symbol"),
            "detection_at": facts.get("detection_at"),
            "decision_profile": frozen_decision,
            "realized": realized,
        }
        forward.append(forward_row)

        age = realized.get("age_min")
        if (
            not realized.get("terminal")
            and age is not None
            and float(age) <= active_max_age_min
            and frozen_decision.get("primary_profile") not in {"NO_EDGE_UNCLASSIFIED", "DATA_INCOMPLETE"}
        ):
            active.append({
                "detection_id": detection_id,
                "symbol": facts.get("symbol"),
                "detection_at": facts.get("detection_at"),
                "age_min": age,
                "primary_profile": frozen_decision.get("primary_profile"),
                "profile_subtype": frozen_decision.get("profile_subtype"),
                "profile_confidence": frozen_decision.get("profile_confidence"),
                "entry_model": frozen_decision.get("entry_model"),
                "v2_primary_profile": frozen_decision.get("v2_primary_profile"),
                "selection_uses_outcome": False,
            })

    active.sort(key=lambda x: str(x.get("detection_at") or ""), reverse=True)
    unresolved_total, recovered_total, timed_out_total = _pending_summary(output_root)
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "observed_at": v2run._utc_iso(now),
        "activation_cutover_at": v2run._utc_iso(cutover),
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "v1_shadow_mutation": False,
        "v2_shadow_mutation": False,
        "profile_assignment_uses_outcome": False,
        "outcome_selection_feedback": "FORBIDDEN",
        "historical_backfill": False,
        "forward_registration_is_immutable": True,
        "context_wait_max_min": context_wait_max_min,
        "source_contract": {
            "early_entry": "POINT_IN_TIME_REGISTRATION",
            "macro_context": "EXACT_DETECTION_ID_JOIN_EVENT_TIME_CAUSAL_ONLY",
            "context_lag": "BOUNDED_PENDING_BEFORE_DATA_INCOMPLETE_FREEZE",
            "outcome": "POST_SELECTION_EVALUATION_ONLY",
            "market_fetch": "NO",
        },
        "profile_contract": profile_contract_v3(),
        "profile_entry_mapping": dict(PROFILE_ENTRY_MODEL),
        "source_counts": {
            "buy_all_registrations": len(early),
            "current_outcome_rows": len(current),
            "macro_causal_join_count": macro_causal_join_count,
            "macro_noncausal_rejected_count": macro_noncausal_rejected_count,
            "historical_descriptive_rows": len(historical),
            "forward_frozen_rows": len(forward),
            "forward_new_frozen_this_cycle": frozen_new,
            "context_pending_this_cycle": len(pending_this_cycle),
            "context_recovered_this_cycle": recovered_this_cycle,
            "context_timeout_this_cycle": timeout_this_cycle,
            "context_pending_unresolved_total": unresolved_total,
            "context_recovered_total": recovered_total,
            "context_timeout_total": timed_out_total,
        },
        "historical_decision_class_counts": dict(sorted(class_counts.items())),
        "historical_profile_subtype_counts": dict(sorted(subtype_counts.items())),
        "historical_v2_no_edge_reclassified_counts": dict(sorted(v2_no_edge_reclassified.items())),
        "historical_class_evaluation": _group_stats(historical),
        "forward_class_evaluation": _group_stats(forward),
        "context_pending": pending_this_cycle[:30],
        "active_forward_profiles": active[:30],
        "active_forward_profile_count": len(active),
    }
    v2run._atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--early-root", type=Path)
    parser.add_argument("--macro-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--active-max-age-min", type=float, default=180.0)
    parser.add_argument("--context-wait-max-min", type=float, default=12.0)
    args = parser.parse_args()
    research = args.app_root / "research"
    summary = run(
        early_root=args.early_root or research / "spot_v4_early_entry_shadow_v1",
        macro_root=args.macro_root or research / "spot_v4_macro_context_v1",
        output_root=args.output_root or research / "spot_v4_rise_profile_shadow_v3",
        active_max_age_min=args.active_max_age_min,
        context_wait_max_min=args.context_wait_max_min,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
