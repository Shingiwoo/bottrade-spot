#!/usr/bin/env python3
from __future__ import annotations

"""Prospective forward runner for Counter-BTC Expansion overlay V1.

The runner follows the established Spot V4 shadow contract:
- activation watermark locked on first run;
- no historical backfill;
- exact detection_id joins;
- event-time-safe Macro Context;
- immutable, outcome-free forward registrations;
- existing Rise Profile/Strategy Matrix provenance preserved;
- RESEARCH/SIMULATE only; no canonical READY or execution mutation.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping

from research.spot_v4_btc_down_exception_shadow_v1 import (
    EXECUTION_MODE_ELIGIBILITY,
    MARKET_OVERLAY,
    MODEL,
    SIGNAL_ELIGIBILITY,
    SIGNAL_PLANE,
    classify_candidate,
)

SCHEMA_VERSION = "1.0.0"
DEFAULT_CONTEXT_WAIT_MIN = 12.0
OUTCOME_KEYS = {
    "mfe_pct", "mae_pct", "terminal", "terminal_at", "terminal_reason",
    "highest_tp_hit", "up_hits", "down_hits", "forward_max_pct",
    "current_return_pct", "max_price", "min_price", "realized",
}


def _load(path: Path, default: Any = None) -> Any:
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _records(root: Path) -> dict[str, dict[str, Any]]:
    if not root.exists():
        return {}
    rows: dict[str, dict[str, Any]] = {}
    for path in sorted(root.glob("*.json")):
        row = _load(path, {})
        if not isinstance(row, Mapping):
            continue
        detection_id = str(row.get("detection_id") or path.stem)
        rows[detection_id] = dict(row)
    return rows


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _f(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def _eligible(registration: Mapping[str, Any]) -> bool:
    lanes = registration.get("lanes")
    if not isinstance(lanes, Mapping):
        return False
    lane = lanes.get("FILTERED_EARLY_ENTRY")
    return isinstance(lane, Mapping) and lane.get("eligible") is True


def _detection_at(registration: Mapping[str, Any]) -> datetime | None:
    return _ts(registration.get("detection_executable_fill_at") or registration.get("first_discovered_at"))


def _macro_event_time_causal(macro: Mapping[str, Any] | None, detection_at: datetime) -> bool:
    if not isinstance(macro, Mapping) or macro.get("context_complete") is not True:
        return False
    rs = macro.get("relative_strength")
    btc = macro.get("btc")
    usdt = macro.get("usdt_d")
    if not isinstance(rs, Mapping) or rs.get("relative_strength_complete") is not True:
        return False
    if not isinstance(btc, Mapping) or btc.get("btc_context_complete") is not True:
        return False
    stamps = [rs.get("coin_closed_bar_cutoff_at"), btc.get("btc_closed_bar_cutoff_at")]
    if isinstance(usdt, Mapping) and usdt.get("usdt_d_sample_at"):
        stamps.append(usdt.get("usdt_d_sample_at"))
    for raw in stamps:
        parsed = _ts(raw)
        if parsed is None or parsed > detection_at:
            return False
    return True


def _facts(early: Mapping[str, Any], macro: Mapping[str, Any]) -> dict[str, Any]:
    feat = early.get("features_at_detection")
    feat = feat if isinstance(feat, Mapping) else {}
    btc = macro.get("btc")
    btc = btc if isinstance(btc, Mapping) else {}
    rs = macro.get("relative_strength")
    rs = rs if isinstance(rs, Mapping) else {}
    usdt = macro.get("usdt_d")
    usdt = usdt if isinstance(usdt, Mapping) else {}
    return {
        "symbol": early.get("symbol") or macro.get("symbol"),
        "detection_id": early.get("detection_id"),
        "btc_ret_15m_pct": _f(btc.get("btc_ret_15m_pct")),
        "btc_ret_1h_pct": _f(btc.get("btc_ret_1h_pct")),
        "btc_stress_state": btc.get("btc_stress_state"),
        "coin_ret_1h_pct": _f(rs.get("coin_ret_1h_pct")),
        "rs_15m_vs_btc_pp": _f(rs.get("coin_vs_btc_15m_pct_points")),
        "rs_1h_vs_btc_pp": _f(rs.get("coin_vs_btc_1h_pct_points")),
        "rs_4h_vs_btc_pp": _f(rs.get("coin_vs_btc_4h_pct_points")),
        "usdt_d_delta_1h_pp": _f(usdt.get("usdt_d_delta_1h_pct_points")),
        "move_from_checkpoint_pct": _f(early.get("detection_fill_move_from_checkpoint_pct")),
        "distance_prev_1h_high_pct": _f(feat.get("cp_vs_prev1h_high_pct")),
    }


def _outcome_free(value: Any) -> bool:
    if isinstance(value, Mapping):
        for key, item in value.items():
            if str(key).lower() in OUTCOME_KEYS:
                return False
            if not _outcome_free(item):
                return False
    elif isinstance(value, list):
        return all(_outcome_free(item) for item in value)
    return True


def _locked_activation(output_root: Path, now: datetime, source_sha: str) -> dict[str, Any]:
    path = output_root / "activation_manifest.json"
    existing = _load(path, {})
    if isinstance(existing, Mapping) and existing.get("cutover_at"):
        if str(existing.get("source_sha")) != source_sha:
            raise RuntimeError("COUNTER_BTC_SOURCE_SHA_DRIFT")
        if _ts(existing.get("cutover_at")) is None:
            raise RuntimeError("COUNTER_BTC_ACTIVATION_MANIFEST_INVALID")
        return dict(existing)
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_sha": source_sha,
        "cutover_at": _iso(now),
        "forward_only_registration": True,
        "historical_backfill": False,
        "forward_registration_immutable": True,
        "outcome_used_for_selection": False,
        "signal_plane": SIGNAL_PLANE,
        "execution_mode_eligibility": list(EXECUTION_MODE_ELIGIBILITY),
        "canonical_execution_eligible": False,
        "execution_effect": "NONE",
        "primary_profile_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "market_fetch": "NO",
    }
    _atomic_json(path, payload)
    return payload


def run(
    *,
    early_root: Path,
    macro_root: Path,
    rise_root: Path,
    output_root: Path,
    source_sha: str,
    observed_at: datetime | None = None,
    context_wait_max_min: float = DEFAULT_CONTEXT_WAIT_MIN,
) -> dict[str, Any]:
    now = observed_at or datetime.now(UTC)
    manifest = _locked_activation(output_root, now, source_sha)
    cutover = _ts(manifest["cutover_at"])
    assert cutover is not None

    early = _records(early_root / "registrations")
    macro = _records(macro_root / "registrations")
    rise = _records(rise_root / "registrations")
    existing = _records(output_root / "registrations")

    counts = Counter()
    states = Counter()
    subtypes = Counter()
    new_frozen = 0
    pending: list[dict[str, Any]] = []

    for detection_id, early_row in early.items():
        if not _eligible(early_row):
            continue
        counts["eligible_total"] += 1
        detected = _detection_at(early_row)
        if detected is None:
            counts["invalid_detection_time"] += 1
            continue
        if detected < cutover:
            counts["pre_cutover_skipped"] += 1
            continue
        counts["post_cutover_eligible"] += 1

        if detection_id in existing:
            frozen = existing[detection_id]
            decision = frozen.get("overlay_decision") or {}
            states[str(decision.get("state") or "UNKNOWN")] += 1
            if decision.get("counter_btc_subtype"):
                subtypes[str(decision["counter_btc_subtype"])] += 1
            counts["forward_frozen_total"] += 1
            continue

        raw_macro = macro.get(detection_id)
        causal_macro = raw_macro if _macro_event_time_causal(raw_macro, detected) else None
        rise_row = rise.get(detection_id)
        age_min = max(0.0, (now - detected).total_seconds() / 60.0)
        missing = []
        if causal_macro is None:
            missing.append("CAUSAL_MACRO_CONTEXT")
        if not isinstance(rise_row, Mapping):
            missing.append("RISE_PROFILE_REGISTRATION")
        if missing:
            if age_min < context_wait_max_min:
                pending.append({"detection_id": detection_id, "symbol": early_row.get("symbol"), "age_min": round(age_min, 6), "missing": missing})
                counts["context_pending"] += 1
                continue
            counts["context_timeout_unfrozen"] += 1
            continue

        facts = _facts(early_row, causal_macro)
        decision = classify_candidate(facts)
        rise_decision = rise_row.get("decision_profile")
        rise_decision = dict(rise_decision) if isinstance(rise_decision, Mapping) else {}
        source_primary_profile = rise_decision.get("primary_profile")
        source_strategy_cells = list(rise_decision.get("matched_strategy_cells") or [])

        overlay_decision = {
            "market_overlay": decision.market_overlay,
            "counter_btc_subtype": decision.subtype,
            "action": decision.action,
            "reason": decision.reason,
            "state": decision.state,
            "outcome_used_for_selection": False,
            "primary_profile_mutation": False,
            "strategy_mutation": False,
        }
        payload = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "source_sha": source_sha,
            "detection_id": detection_id,
            "symbol": facts.get("symbol"),
            "detection_at": _iso(detected),
            "cutover_at": manifest["cutover_at"],
            "frozen_at": _iso(now),
            "signal_plane": SIGNAL_PLANE,
            "signal_eligibility": SIGNAL_ELIGIBILITY,
            "execution_mode_eligibility": list(EXECUTION_MODE_ELIGIBILITY),
            "canonical_execution_eligible": False,
            "execution_effect": "NONE",
            "market_overlay": MARKET_OVERLAY if decision.market_overlay else None,
            "overlay_decision": overlay_decision,
            "source_rise_profile": {
                "model": rise_row.get("model"),
                "schema_version": rise_row.get("schema_version"),
                "primary_profile": source_primary_profile,
                "profile_subtype": rise_decision.get("profile_subtype"),
                "entry_model": rise_decision.get("entry_model"),
            },
            "source_strategy_matrix": {
                "matched_strategy_cells": source_strategy_cells,
                "provenance": "PRESERVED_FROM_RISE_PROFILE_DECISION",
            },
            "facts_at_detection": facts,
            "exact_detection_id_join": True,
            "macro_event_time_causal": True,
            "forward_registration_immutable": True,
            "historical_backfill": False,
            "outcome_fields_frozen": False,
            "outcome_used_for_selection": False,
            "primary_profile_mutation": False,
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
            "market_fetch": "NO",
        }
        if not _outcome_free(payload):
            raise RuntimeError("COUNTER_BTC_OUTCOME_LEAK_BLOCKED")
        _atomic_json(output_root / "registrations" / f"{detection_id}.json", payload)
        new_frozen += 1
        counts["forward_frozen_total"] += 1
        states[decision.state] += 1
        if decision.subtype:
            subtypes[decision.subtype] += 1

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_sha": source_sha,
        "observed_at": _iso(now),
        "activation_cutover_at": manifest["cutover_at"],
        "forward_new_frozen_this_cycle": new_frozen,
        "counts": dict(sorted(counts.items())),
        "state_counts": dict(sorted(states.items())),
        "subtype_counts": dict(sorted(subtypes.items())),
        "context_pending": pending[:50],
        "historical_backfill": False,
        "forward_registration_is_immutable": True,
        "outcome_selection_feedback": "FORBIDDEN",
        "signal_plane": SIGNAL_PLANE,
        "execution_mode_eligibility": list(EXECUTION_MODE_ELIGIBILITY),
        "canonical_execution_eligible": False,
        "execution_effect": "NONE",
        "market_fetch": "NO",
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--research-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    parser.add_argument("--early-root", type=Path)
    parser.add_argument("--macro-root", type=Path)
    parser.add_argument("--rise-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--context-wait-max-min", type=float, default=DEFAULT_CONTEXT_WAIT_MIN)
    args = parser.parse_args()
    root = args.research_root
    summary = run(
        early_root=args.early_root or root / "spot_v4_early_entry_shadow_v1",
        macro_root=args.macro_root or root / "spot_v4_macro_context_v1",
        rise_root=args.rise_root or root / "spot_v4_rise_profile_shadow_v3",
        output_root=args.output_root or root / "spot_v4_counter_btc_expansion_overlay_v1",
        source_sha=args.source_sha,
        context_wait_max_min=args.context_wait_max_min,
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
