from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import statistics
from typing import Any, Iterable, Mapping

from screener_v33.spot_v4.rise_profile_shadow import (
    EXECUTION_EFFECT,
    MODEL,
    PROFILES,
    PROFILE_ENTRY_MODEL,
    SCHEMA_VERSION,
    bucket_counts,
    classify_decision_profile,
    profile_contract,
    realized_outcome_profile,
)
from screener_v33.spot_v4.strategy_matrix_shadow import extract_facts


def _load(path: Path, default: Any = None) -> Any:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {} if default is None else default
    return value


def _records(path: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return result
    for item in path.glob("*.json"):
        row = _load(item, {})
        if not isinstance(row, Mapping):
            continue
        detection_id = str(row.get("detection_id") or item.stem)
        if detection_id:
            result[detection_id] = dict(row)
    return result


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _median(values: Iterable[Any]) -> float | None:
    clean = [value for raw in values if (value := _float(raw)) is not None]
    return round(float(statistics.median(clean)), 6) if clean else None


def _parse_timestamp(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _utc_iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _locked_cutover(output_root: Path, now: datetime) -> datetime:
    path = output_root / "activation_manifest.json"
    existing = _load(path, {})
    if isinstance(existing, Mapping) and existing.get("cutover_at"):
        parsed = _parse_timestamp(existing.get("cutover_at"))
        if parsed is None:
            raise RuntimeError("RISE_PROFILE_ACTIVATION_MANIFEST_INVALID")
        return parsed
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "cutover_at": _utc_iso(now),
        "forward_only_registration": True,
        "historical_backfill": False,
        "profile_assignment_uses_outcome": False,
        "execution_effect": EXECUTION_EFFECT,
    }
    _atomic_json(path, payload)
    return now


def _current_outcome(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "mfe_pct": _float(row.get("mfe_pct")),
        "mae_pct": _float(row.get("mae_pct")),
        "terminal": bool(row.get("terminal")),
        "age_min": _float(row.get("age_min")),
        "current_return_pct": _float(row.get("current_return_pct")),
    }


def _hit_rate(rows: list[Mapping[str, Any]], field: str) -> dict[str, Any]:
    eligible = [row for row in rows if row.get("mfe_pct") is not None]
    hit = sum(1 for row in eligible if bool(row.get(field)))
    n = len(eligible)
    return {
        "hit": hit,
        "n": n,
        "pct": round(hit / n * 100.0, 6) if n else None,
    }


def _profile_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    outcomes = [row["realized"] for row in rows if isinstance(row.get("realized"), Mapping)]
    dominance = Counter(str(row.get("excursion_dominance") or "UNKNOWN") for row in outcomes)
    return {
        "n": len(rows),
        "terminal": sum(1 for row in outcomes if row.get("terminal")),
        "median_mfe_pct": _median(row.get("mfe_pct") for row in outcomes),
        "median_mae_pct": _median(row.get("mae_pct") for row in outcomes),
        "realized_bucket_counts": bucket_counts(outcomes),
        "excursion_dominance": dict(sorted(dominance.items())),
        "hit_rates": {
            "plus_2": _hit_rate(outcomes, "hit_2"),
            "plus_4": _hit_rate(outcomes, "hit_4"),
            "plus_8": _hit_rate(outcomes, "hit_8"),
            "plus_20": _hit_rate(outcomes, "hit_20"),
            "plus_50": _hit_rate(outcomes, "hit_50"),
        },
        "selection_uses_outcome": False,
    }


def _group_profile_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grouped = {profile: [] for profile in PROFILES}
    for row in rows:
        profile = str(row.get("decision_profile", {}).get("primary_profile") or "NO_EDGE_UNCLASSIFIED")
        grouped.setdefault(profile, []).append(row)
    return {profile: _profile_stats(grouped.get(profile, [])) for profile in PROFILES}


def _freeze_forward_registration(
    *,
    output_root: Path,
    detection_id: str,
    symbol: str,
    detection_at: Any,
    facts: Mapping[str, Any],
    decision: Mapping[str, Any],
    macro_regime: Any,
    cutover_at: datetime,
    observed_at: datetime,
) -> dict[str, Any]:
    path = output_root / "registrations" / f"{detection_id}.json"
    existing = _load(path, {})
    if isinstance(existing, Mapping) and existing.get("detection_id"):
        return dict(existing)
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "detection_id": detection_id,
        "symbol": symbol,
        "detection_at": detection_at,
        "cutover_at": _utc_iso(cutover_at),
        "frozen_at": _utc_iso(observed_at),
        "decision_profile": dict(decision),
        "facts_at_detection": dict(facts),
        "macro_regime": macro_regime,
        "profile_assignment_uses_outcome": False,
        "outcome_fields_frozen": False,
        "execution_effect": EXECUTION_EFFECT,
    }
    _atomic_json(path, payload)
    return payload


def run(
    *,
    early_root: Path,
    macro_root: Path,
    output_root: Path,
    observed_at: datetime | None = None,
    active_max_age_min: float = 180.0,
) -> dict[str, Any]:
    now = observed_at or datetime.now(UTC)
    output_root.mkdir(parents=True, exist_ok=True)
    cutover = _locked_cutover(output_root, now)

    early = _records(early_root / "registrations")
    current = _records(early_root / "current")
    macro = _records(macro_root / "registrations")

    historical_rows: list[dict[str, Any]] = []
    forward_rows: list[dict[str, Any]] = []
    active_forward: list[dict[str, Any]] = []
    profile_candidate_counts = Counter()
    macro_join_count = 0
    pending_macro_forward_count = 0
    frozen_new_count = 0

    for detection_id, registration in early.items():
        macro_row = macro.get(detection_id)
        if macro_row:
            macro_join_count += 1
        facts = extract_facts(registration, macro_row)
        decision = classify_decision_profile(facts)
        for candidate in decision.get("candidate_profiles") or []:
            if isinstance(candidate, Mapping) and candidate.get("profile"):
                profile_candidate_counts[str(candidate["profile"])] += 1

        outcome_raw = _current_outcome(current.get(detection_id, {}))
        realized = realized_outcome_profile(outcome_raw)
        row = {
            "detection_id": detection_id,
            "symbol": facts.get("symbol"),
            "detection_at": facts.get("detection_at"),
            "decision_profile": decision,
            "realized": realized,
        }
        historical_rows.append(row)

        detection_at = _parse_timestamp(facts.get("detection_at"))
        is_forward = bool(detection_at is not None and detection_at >= cutover)
        if not is_forward:
            continue
        if macro_row is None:
            pending_macro_forward_count += 1
            continue

        path = output_root / "registrations" / f"{detection_id}.json"
        existed = path.is_file()
        frozen = _freeze_forward_registration(
            output_root=output_root,
            detection_id=detection_id,
            symbol=str(facts.get("symbol") or ""),
            detection_at=facts.get("detection_at"),
            facts=facts,
            decision=decision,
            macro_regime=facts.get("macro_regime"),
            cutover_at=cutover,
            observed_at=now,
        )
        if not existed:
            frozen_new_count += 1
        frozen_decision = frozen.get("decision_profile")
        frozen_decision = dict(frozen_decision) if isinstance(frozen_decision, Mapping) else decision
        forward_row = {
            "detection_id": detection_id,
            "symbol": facts.get("symbol"),
            "detection_at": facts.get("detection_at"),
            "decision_profile": frozen_decision,
            "realized": realized,
        }
        forward_rows.append(forward_row)

        age = realized.get("age_min")
        if (
            not realized.get("terminal")
            and age is not None
            and float(age) <= active_max_age_min
            and frozen_decision.get("primary_profile") != "NO_EDGE_UNCLASSIFIED"
        ):
            active_forward.append({
                "detection_id": detection_id,
                "symbol": facts.get("symbol"),
                "detection_at": facts.get("detection_at"),
                "age_min": age,
                "primary_profile": frozen_decision.get("primary_profile"),
                "profile_confidence": frozen_decision.get("profile_confidence"),
                "entry_model": frozen_decision.get("entry_model"),
                "matched_strategy_cells": frozen_decision.get("matched_strategy_cells"),
                "overlays": frozen_decision.get("overlays"),
                "selection_uses_outcome": False,
            })

    active_forward.sort(key=lambda item: str(item.get("detection_at") or ""), reverse=True)
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "observed_at": _utc_iso(now),
        "activation_cutover_at": _utc_iso(cutover),
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "profile_assignment_uses_outcome": False,
        "outcome_selection_feedback": "FORBIDDEN",
        "historical_backfill": False,
        "historical_descriptive_evaluation": True,
        "forward_registration_is_immutable": True,
        "source_contract": {
            "early_entry": "POINT_IN_TIME_REGISTRATION",
            "macro_context": "EXACT_DETECTION_ID_JOIN_REQUIRED_FOR_FORWARD_FREEZE",
            "strategy_matrix": "REUSED_POINT_IN_TIME_CLASSIFIER",
            "outcome": "POST_SELECTION_EVALUATION_ONLY",
            "market_fetch": "NO",
        },
        "profile_contract": profile_contract(),
        "profile_entry_mapping": dict(PROFILE_ENTRY_MODEL),
        "source_counts": {
            "buy_all_registrations": len(early),
            "current_outcome_rows": len(current),
            "macro_join_count": macro_join_count,
            "historical_descriptive_rows": len(historical_rows),
            "forward_frozen_rows": len(forward_rows),
            "forward_new_frozen_this_cycle": frozen_new_count,
            "pending_macro_forward_count": pending_macro_forward_count,
        },
        "candidate_profile_match_counts": dict(sorted(profile_candidate_counts.items())),
        "historical_profile_evaluation": _group_profile_stats(historical_rows),
        "forward_profile_evaluation": _group_profile_stats(forward_rows),
        "active_forward_profiles": active_forward[:30],
        "active_forward_profile_count": len(active_forward),
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--early-root", type=Path)
    parser.add_argument("--macro-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--active-max-age-min", type=float, default=180.0)
    args = parser.parse_args()
    research = args.app_root / "research"
    early_root = args.early_root or research / "spot_v4_early_entry_shadow_v1"
    macro_root = args.macro_root or research / "spot_v4_macro_context_v1"
    output_root = args.output_root or research / "spot_v4_rise_profile_shadow_v1"
    summary = run(
        early_root=early_root,
        macro_root=macro_root,
        output_root=output_root,
        active_max_age_min=args.active_max_age_min,
    )
    print("MODEL=" + str(summary["model"]))
    print("EXECUTION_EFFECT=" + str(summary["execution_effect"]))
    print("BUY_ALL_REGISTRATIONS=" + str(summary["source_counts"]["buy_all_registrations"]))
    print("FORWARD_FROZEN_ROWS=" + str(summary["source_counts"]["forward_frozen_rows"]))
    print("FORWARD_NEW_FROZEN_THIS_CYCLE=" + str(summary["source_counts"]["forward_new_frozen_this_cycle"]))
    print("ACTIVE_FORWARD_PROFILE_COUNT=" + str(summary["active_forward_profile_count"]))
    print("PROFILE_ASSIGNMENT_USES_OUTCOME=NO")
    print("READY_MUTATION=NO")
    print("PAPER_MUTATION=NO")
    print("TELEGRAM_MUTATION=NO")
    print("LIVE_ORDER_CHANGE=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
