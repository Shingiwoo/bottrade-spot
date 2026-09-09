#!/usr/bin/env python3
from __future__ import annotations

"""Requalification-aware counterfactual for Spot V4 Early Entry V1.

V1 measures several distances from an immutable historical checkpoint. That is
useful provenance, but it can incorrectly remain an execution blocker after a
fresh structure has formed. V2 keeps the checkpoint immutable and creates a new
requalification anchor only when contemporaneous structure qualifies.

Research-only: no READY, strategy, paper, Telegram, or live-order mutation.
"""

import argparse
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_EARLY_ENTRY_REQUALIFICATION_SHADOW_V2"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
SELECTION_USES_OUTCOME = False
CHASING_LIMIT_PCT = 2.5
INVALIDATION_LIMIT_PCT = -3.0
PREV_1H_PROXIMITY_MIN_PCT = -2.5


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def pct(price: Any, reference: Any) -> float | None:
    p, r = _float(price), _float(reference)
    if p is None or r is None or r <= 0:
        return None
    return (p / r - 1.0) * 100.0


def reconstruct_level(reference_price: Any, reference_vs_level_pct: Any) -> float | None:
    reference, move = _float(reference_price), _float(reference_vs_level_pct)
    if reference is None or reference <= 0 or move is None:
        return None
    denominator = 1.0 + move / 100.0
    return reference / denominator if denominator > 0 else None


def evaluate_registration(registration: Mapping[str, Any]) -> dict[str, Any]:
    features = registration.get("features_at_detection")
    features = features if isinstance(features, Mapping) else {}
    lanes = registration.get("lanes")
    lanes = lanes if isinstance(lanes, Mapping) else {}
    v1 = lanes.get("FILTERED_EARLY_ENTRY")
    v1 = v1 if isinstance(v1, Mapping) else {}

    checkpoint = _float(registration.get("checkpoint_price"))
    detection = _float(registration.get("detection_executable_fill_price"))
    observer = _float(registration.get("observer_market_price")) or detection
    previous_1h_high = reconstruct_level(checkpoint, features.get("cp_vs_prev1h_high_pct"))
    ema13_5m = reconstruct_level(checkpoint, features.get("cp_dist_ema13_5m_pct"))

    checkpoint_to_detection = pct(detection, checkpoint)
    current_from_requalification = pct(observer, detection)
    current_vs_prev1h = pct(observer, previous_1h_high)
    current_vs_ema13 = pct(observer, ema13_5m)

    structural_reasons: list[str] = []
    if not bool(features.get("complete")):
        structural_reasons.append("FEATURES_INCOMPLETE")
    if current_vs_prev1h is None or current_vs_prev1h < PREV_1H_PROXIMITY_MIN_PCT:
        structural_reasons.append("CURRENT_TOO_FAR_BELOW_PREV_1H_HIGH")
    if int(features.get("ema13_hold_5m_closed") or 0) < 1:
        structural_reasons.append("EMA13_5M_HOLD_REQUIRED")
    if not bool(features.get("higher_low_5m_proxy")):
        structural_reasons.append("HIGHER_LOW_5M_REQUIRED")

    requalified = not structural_reasons and detection is not None and detection > 0
    execution_reasons: list[str] = []
    if requalified:
        if current_from_requalification is None:
            execution_reasons.append("REQUALIFICATION_CHASE_UNMEASURABLE")
        elif current_from_requalification > CHASING_LIMIT_PCT:
            execution_reasons.append("REQUALIFICATION_ENTRY_ZONE_CONSUMED")
        elif current_from_requalification < INVALIDATION_LIMIT_PCT:
            execution_reasons.append("REQUALIFICATION_INVALIDATED")
    else:
        execution_reasons.append("REQUALIFICATION_STRUCTURE_NOT_CONFIRMED")

    eligible = requalified and not execution_reasons
    old_origin_consumed = bool(checkpoint_to_detection is not None and checkpoint_to_detection > CHASING_LIMIT_PCT)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "selection_uses_outcome": SELECTION_USES_OUTCOME,
        "ready_mutation": False,
        "strategy_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "symbol": registration.get("symbol"),
        "detection_id": registration.get("detection_id"),
        "opportunity_origin": {
            "at": registration.get("checkpoint_at") or registration.get("first_discovered_at"),
            "price": checkpoint,
            "move_to_requalification_pct": checkpoint_to_detection,
            "zone_consumed_vs_origin": old_origin_consumed,
            "role": "IMMUTABLE_PROVENANCE_NOT_CURRENT_CHASE_GATE",
        },
        "requalification": {
            "at": registration.get("detection_executable_fill_at"),
            "anchor_price": detection,
            "observer_at": registration.get("observer_registered_at"),
            "observer_price": observer,
            "current_move_from_anchor_pct": current_from_requalification,
            "current_vs_prev1h_high_pct": current_vs_prev1h,
            "current_vs_ema13_5m_pct": current_vs_ema13,
            "previous_1h_high": previous_1h_high,
            "ema13_5m": ema13_5m,
            "ema13_hold_5m_closed": int(features.get("ema13_hold_5m_closed") or 0),
            "higher_low_5m_proxy": bool(features.get("higher_low_5m_proxy")),
            "structure_confirmed": requalified,
            "structural_reasons": structural_reasons,
        },
        "v1": {
            "eligible": bool(v1.get("eligible")),
            "blockers": list(v1.get("blockers") or []),
        },
        "v2": {
            "eligible": eligible,
            "execution_reasons": execution_reasons,
            "anchor_reset_allowed": requalified,
        },
    }


def summarize(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    v1_pass = sum(bool((r.get("v1") or {}).get("eligible")) for r in rows)
    v2_pass = sum(bool((r.get("v2") or {}).get("eligible")) for r in rows)
    rescued = sum(not bool((r.get("v1") or {}).get("eligible")) and bool((r.get("v2") or {}).get("eligible")) for r in rows)
    regressed = sum(bool((r.get("v1") or {}).get("eligible")) and not bool((r.get("v2") or {}).get("eligible")) for r in rows)
    old_consumed = sum(bool((r.get("opportunity_origin") or {}).get("zone_consumed_vs_origin")) for r in rows)
    confirmed = sum(bool((r.get("requalification") or {}).get("structure_confirmed")) for r in rows)
    return {
        "registration_count": len(rows),
        "v1_eligible_count": v1_pass,
        "v2_requalification_eligible_count": v2_pass,
        "v1_fail_v2_rescue_count": rescued,
        "v1_pass_v2_fail_count": regressed,
        "old_origin_zone_consumed_count": old_consumed,
        "requalification_structure_confirmed_count": confirmed,
        "mutation_contract": {
            "ready_mutation": False,
            "strategy_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    rows: list[dict[str, Any]] = []
    for path in sorted(Path(args.input_dir).glob("DET-*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        rows.append(evaluate_registration(raw))
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "summary": summarize(rows),
        "rows": rows,
    }
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
