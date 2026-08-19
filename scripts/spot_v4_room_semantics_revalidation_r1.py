#!/usr/bin/env python3
from __future__ import annotations

"""Point-in-time Spot V4 room-semantics and multi-HTF resistance replay.

Research only. The active 4% room policy and canonical S/R timeframes remain
unchanged. The replay recomputes canonical 5m/15m/1h/4h room at each accepted
primary generation, makes OPEN_ROOM vs MISSING_EVIDENCE explicit, and compares
6h/8h/12h/1d/1w resistance as diagnostic overlays.
"""

import argparse
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path
from typing import Any, Mapping, Optional

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import CONFIG
from screener_v33.support_resistance import build_zones_for_frame, recompute_support_resistance

MODEL = "SPOT_V4_ROOM_SEMANTICS_REVALIDATION_R1"
SCHEMA_VERSION = "1.0.0"
SOURCE_MODEL = "SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R2"
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
ACTIVE_ROOM_MIN_PCT = 4.0
PRIMARY = ("TUTUSDT", "REDUSDT", "LAUSDT", "XAIUSDT")
CANONICAL_TIMEFRAMES = ("5m", "15m", "1h", "4h")
COMPARE_TIMEFRAMES = ("6h", "8h", "12h", "1d", "1w")
KLINE_LIMITS = {
    "5m": 320,
    "15m": 320,
    "1h": 320,
    "4h": 320,
    "6h": 320,
    "8h": 320,
    "12h": 320,
    "1d": 365,
    "1w": 156,
}


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    stamp = pd.Timestamp(value)
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def load_r2(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise RuntimeError("R2_REPORT_INVALID_ROOT")
    if payload.get("model") != SOURCE_MODEL:
        raise RuntimeError(f"R2_REPORT_MODEL_MISMATCH:{payload.get('model')}")
    if not amap(payload.get("summary")).get("primary_identity_integrity_pass"):
        raise RuntimeError("R2_PRIMARY_IDENTITY_NOT_VALID")
    return payload


def is_room_blocker(value: Any) -> bool:
    text = str(value or "")
    return text.startswith((
        "ROOM_INVALID_CURRENT_GENERATION",
        "ROOM_PCT_REQUIRED",
        "ROOM_BELOW_MIN:",
        "ROOM_RECOMPUTE_REQUIRED",
        "ROOM_EVIDENCE_GENERATION_MISMATCH",
        "ROOM_EVIDENCE_PREDATES_TRIGGER",
    ))


def non_room_blockers(values: Any) -> list[str]:
    return [str(item) for item in alist(values) if not is_room_blocker(item)]


def _usable_zone_evidence(recomputed: Mapping[str, Any]) -> bool:
    by_tf = amap(recomputed.get("by_timeframe"))
    for payload in by_tf.values():
        if not isinstance(payload, Mapping):
            continue
        if payload.get("available") is True or alist(payload.get("zones")):
            return True
    return False


def classify_room_semantics(
    recomputed: Mapping[str, Any],
    *,
    minimum_room_pct: float = ACTIVE_ROOM_MIN_PCT,
) -> dict[str, Any]:
    """Separate open-room PASS from unavailable room evidence."""
    usable = _usable_zone_evidence(recomputed)
    nearest = amap(recomputed.get("nearest_resistance"))
    room_pct = fnum(recomputed.get("nearest_resistance_room_pct"))
    inside = bool(recomputed.get("inside_active_resistance"))

    if not usable:
        state, passed = "ROOM_EVIDENCE_UNAVAILABLE", False
    elif inside:
        state, passed = "INSIDE_ACTIVE_RESISTANCE", False
    elif not nearest:
        state, passed = "OPEN_ROOM_NO_ACTIVE_RESISTANCE", True
        room_pct = None
    elif room_pct is None:
        state, passed = "ROOM_EVIDENCE_UNAVAILABLE", False
    elif room_pct + 1e-9 >= float(minimum_room_pct):
        state, passed = "NUMERIC_ROOM_PASS", True
    else:
        state, passed = "NUMERIC_ROOM_FAIL", False

    return {
        "room_state": state,
        "room_gate_pass": passed,
        "room_pct": room_pct,
        "minimum_room_pct": float(minimum_room_pct),
        "usable_zone_evidence": usable,
        "inside_active_resistance": inside,
        "nearest_resistance": dict(nearest) if nearest else None,
        "active_zone_count": recomputed.get("active_zone_count"),
        "active_resistance_count": recomputed.get("active_resistance_count"),
    }


def compare_resistance_overlay(
    result: Mapping[str, Any],
    *,
    entry_reference: float,
    timeframe: str,
) -> dict[str, Any]:
    """Find nearest active HTF resistance without making it a production gate."""
    active: list[Mapping[str, Any]] = []
    for raw in alist(result.get("zones")):
        zone = amap(raw)
        if zone.get("state") != "ACTIVE" or zone.get("direction") != "RESISTANCE":
            continue
        top = fnum(zone.get("top"))
        bottom = fnum(zone.get("bottom"))
        if top is None or bottom is None or top <= entry_reference:
            continue
        active.append(zone)

    active.sort(key=lambda z: (max(float(z.get("bottom") or 0.0), entry_reference), -float(z.get("strength_score") or 0.0)))
    nearest = active[0] if active else None
    if nearest is None:
        return {
            "timeframe": timeframe,
            "gate_effect": "NONE",
            "state": "NO_ACTIVE_RESISTANCE",
            "room_pct": None,
            "within_4pct": False,
            "nearest_resistance": None,
            "bar_count": result.get("bar_count"),
        }

    bottom = float(nearest.get("bottom") or 0.0)
    top = float(nearest.get("top") or 0.0)
    inside = bottom <= entry_reference <= top
    boundary = max(entry_reference, bottom)
    room_pct = max(0.0, (boundary / entry_reference - 1.0) * 100.0)
    return {
        "timeframe": timeframe,
        "gate_effect": "NONE",
        "state": "INSIDE_ACTIVE_RESISTANCE" if inside else "ACTIVE_RESISTANCE_ABOVE",
        "room_pct": round(room_pct, 6),
        "within_4pct": bool(room_pct < ACTIVE_ROOM_MIN_PCT),
        "nearest_resistance": dict(nearest),
        "bar_count": result.get("bar_count"),
    }


def _build_tf_result(frame: pd.DataFrame, timeframe: str, *, overlay: bool) -> dict[str, Any]:
    result = build_zones_for_frame(
        frame,
        timeframe=timeframe,
        include_pivots=True,
        include_donchian=(not overlay and timeframe in set(CONFIG.get("SNR_DONCHIAN_TIMEFRAMES", ()))),
    )
    result = dict(result)
    result["bar_count"] = int(len(frame))
    result["closed_candle_only"] = True
    result["overlay_only"] = bool(overlay)
    return result


def _fetch_tf(client: BinancePublicClient, symbol: str, timeframe: str, at: datetime) -> pd.DataFrame:
    return client.get_klines(
        symbol,
        timeframe,
        KLINE_LIMITS[timeframe],
        as_of=pd.Timestamp(at),
    )


def revalidate_generation(
    *,
    client: BinancePublicClient,
    symbol: str,
    generation: Mapping[str, Any],
) -> dict[str, Any]:
    current = amap(generation.get("current"))
    accepted_at = ts(current.get("accepted_at"))
    entry = fnum(current.get("entry_reference"))
    if accepted_at is None or entry is None or entry <= 0:
        return {
            "symbol": symbol,
            "generation_number": generation.get("generation_number"),
            "error": "ACCEPTED_AT_OR_ENTRY_MISSING",
        }

    canonical: dict[str, dict[str, Any]] = {}
    overlays: dict[str, dict[str, Any]] = {}
    fetch_errors: list[dict[str, Any]] = []

    for timeframe in CANONICAL_TIMEFRAMES + COMPARE_TIMEFRAMES:
        try:
            frame = _fetch_tf(client, symbol, timeframe, accepted_at)
            result = _build_tf_result(frame, timeframe, overlay=timeframe in COMPARE_TIMEFRAMES)
        except Exception as exc:
            fetch_errors.append({"timeframe": timeframe, "error": f"{type(exc).__name__}:{exc}"})
            result = {
                "available": False,
                "timeframe": timeframe,
                "zones": [],
                "bar_count": 0,
                "closed_candle_only": True,
                "overlay_only": timeframe in COMPARE_TIMEFRAMES,
            }

        if timeframe in CANONICAL_TIMEFRAMES:
            canonical[timeframe] = result
        else:
            overlays[timeframe] = compare_resistance_overlay(
                result,
                entry_reference=entry,
                timeframe=timeframe,
            )

    recomputed = recompute_support_resistance(canonical, entry_reference=entry)
    fresh = classify_room_semantics(recomputed)
    source_blockers = [str(item) for item in alist(current.get("blockers"))]
    remaining = non_room_blockers(source_blockers)
    source_room_blocked = any(is_room_blocker(item) for item in source_blockers)

    if source_room_blocked and fresh["room_gate_pass"]:
        reconciliation = "SOURCE_ROOM_BLOCK_CLEARED_BY_POINT_IN_TIME_REVALIDATION"
    elif source_room_blocked and not fresh["room_gate_pass"]:
        reconciliation = "SOURCE_ROOM_BLOCK_CONFIRMED"
    elif not source_room_blocked and fresh["room_gate_pass"]:
        reconciliation = "SOURCE_ROOM_PASS_CONFIRMED"
    else:
        reconciliation = "SOURCE_ROOM_PASS_BUT_FRESH_REVALIDATION_FAIL"

    semantics_only_rescue = bool(source_room_blocked and fresh["room_gate_pass"] and not remaining)

    return {
        "symbol": symbol,
        "generation_number": generation.get("generation_number"),
        "trigger_at": generation.get("original_trigger_at"),
        "accepted_at": accepted_at.isoformat(),
        "entry_reference": entry,
        "source_blockers": source_blockers,
        "remaining_non_room_blockers": remaining,
        "source_room": dict(amap(current.get("room"))),
        "fresh_room": fresh,
        "reconciliation": reconciliation,
        "room_semantics_only_rescue": semantics_only_rescue,
        "ordered_tp1_replay": current.get("ordered_tp1_replay"),
        "htf_comparison": overlays,
        "canonical_bar_counts": {tf: canonical[tf].get("bar_count") for tf in CANONICAL_TIMEFRAMES},
        "fetch_errors": fetch_errors,
        "closed_candle_only": True,
        "no_lookahead": True,
    }


def summarize(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    resolved = [row for row in rows if not row.get("error")]
    source_blocked = [row for row in resolved if any(is_room_blocker(item) for item in alist(row.get("source_blockers")))]
    rescues = [row for row in resolved if row.get("room_semantics_only_rescue")]
    state_counts = Counter(str(amap(row.get("fresh_room")).get("room_state")) for row in resolved)
    recon_counts = Counter(str(row.get("reconciliation")) for row in resolved)

    comparison: dict[str, Any] = {}
    for timeframe in COMPARE_TIMEFRAMES:
        near = [row for row in resolved if amap(amap(row.get("htf_comparison")).get(timeframe)).get("within_4pct")]
        available = [row for row in resolved if amap(amap(row.get("htf_comparison")).get(timeframe)).get("bar_count")]
        comparison[timeframe] = {
            "resolved_with_data_count": len(available),
            "resistance_within_4pct_count": len(near),
            "resistance_within_4pct_symbols": sorted({str(row.get("symbol")) for row in near}),
            "gate_effect": "NONE",
        }

    return {
        "generation_count": len(rows),
        "resolved_generation_count": len(resolved),
        "source_room_blocked_generation_count": len(source_blocked),
        "fresh_room_state_counts": dict(state_counts),
        "reconciliation_counts": dict(recon_counts),
        "room_semantics_only_rescue_count": len(rescues),
        "room_semantics_only_rescue_symbols": sorted({str(row.get("symbol")) for row in rescues}),
        "htf_comparison": comparison,
        "fetch_error_count": sum(len(alist(row.get("fetch_errors"))) for row in rows),
    }


def build_report(r2: Mapping[str, Any]) -> dict[str, Any]:
    client = BinancePublicClient()
    source_rows = {
        str(row.get("symbol")): row
        for row in alist(r2.get("symbols"))
        if isinstance(row, Mapping)
    }
    rows: list[dict[str, Any]] = []

    for symbol in PRIMARY:
        source = amap(source_rows.get(symbol))
        if not amap(source.get("identity_integrity")).get("passed"):
            rows.append({"symbol": symbol, "error": "SOURCE_IDENTITY_NOT_VALID"})
            continue
        for generation in alist(source.get("generations")):
            if not isinstance(generation, Mapping):
                continue
            if not amap(generation.get("current")).get("acceptance_found"):
                continue
            rows.append(revalidate_generation(client=client, symbol=symbol, generation=generation))

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_model": SOURCE_MODEL,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "active_room_min_pct": ACTIVE_ROOM_MIN_PCT,
        "methodology": {
            "source_primary_identity_reused_from_r2": True,
            "canonical_room_timeframes": list(CANONICAL_TIMEFRAMES),
            "comparison_timeframes": list(COMPARE_TIMEFRAMES),
            "comparison_timeframes_gate_effect": "NONE",
            "6h_8h_12h_role": "INTERMEDIATE_HTF_RESISTANCE_COMPARISON_ONLY",
            "1d_role": "DAILY_HTF_RESISTANCE_COMPARISON_ONLY",
            "1w_role": "MACRO_RESISTANCE_WARNING_ONLY",
            "open_room_is_numeric_proxy": False,
            "missing_evidence_equals_open_room": False,
            "closed_candle_only": True,
            "no_lookahead": True,
            "room_threshold_changed": False,
            "risk_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
            "canonical_ready_created": False,
        },
        "summary": summarize(rows),
        "rows": rows,
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("THRESHOLD_CHANGE=NO")
    print("ACTIVE_ROOM_MIN_PCT=4.0")
    print(f"RESOLVED_GENERATION_COUNT={summary.get('resolved_generation_count')}")
    print(f"SOURCE_ROOM_BLOCKED_GENERATION_COUNT={summary.get('source_room_blocked_generation_count')}")
    print(f"ROOM_SEMANTICS_ONLY_RESCUE_COUNT={summary.get('room_semantics_only_rescue_count')}")
    print(f"FRESH_ROOM_STATE_COUNTS={json.dumps(summary.get('fresh_room_state_counts'), sort_keys=True)}")
    print(f"RECONCILIATION_COUNTS={json.dumps(summary.get('reconciliation_counts'), sort_keys=True)}")
    for timeframe, detail in amap(summary.get("htf_comparison")).items():
        print("HTF=" + json.dumps({"timeframe": timeframe, **dict(amap(detail))}, sort_keys=True))
    for row in alist(report.get("rows")):
        if not isinstance(row, Mapping):
            continue
        print("GENERATION=" + json.dumps({
            "symbol": row.get("symbol"),
            "generation_number": row.get("generation_number"),
            "accepted_at": row.get("accepted_at"),
            "source_blockers": row.get("source_blockers"),
            "remaining_non_room_blockers": row.get("remaining_non_room_blockers"),
            "fresh_room": row.get("fresh_room"),
            "reconciliation": row.get("reconciliation"),
            "semantics_only_rescue": row.get("room_semantics_only_rescue"),
            "htf_comparison": row.get("htf_comparison"),
            "fetch_errors": row.get("fetch_errors"),
        }, sort_keys=True, default=str))


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Spot V4 room semantics revalidation")
    parser.add_argument("--r2-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    r2 = load_r2(args.r2_report.resolve())
    report = build_report(r2)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
