#!/usr/bin/env python3
from __future__ import annotations

"""Paired causal replay primitives for Spot V4 Entry Engine V2 research.

Research-only. This module separates immutable opportunity origin from the
current requalification anchor, then evaluates whether 15m structure plus 5m
corroboration creates an entry window without treating old-origin movement as
current chase.

No function in this file mutates canonical READY, strategy, paper execution,
Telegram routing, or live-order state. Outcome helpers are post-selection
measurement only and MUST NOT feed candidate selection.
"""

from datetime import UTC, datetime
import argparse
import json
import math
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

MODEL = "SPOT_V4_ENTRY_ENGINE_V2_PAIRED_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
READY_MUTATION = False
STRATEGY_MUTATION = False
PAPER_MUTATION = False
TELEGRAM_MUTATION = False
LIVE_ORDER_CHANGE = False
SELECTION_USES_OUTCOME = False

ELIGIBLE_LANES = frozenset({"FAST", "MEDIUM"})
DEFAULT_CHASE_LIMIT_PCT = 2.5
DEFAULT_CORROBORATION_WINDOW_MINUTES = 60.0


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp is not None else None


def pct_move(anchor: Any, value: Any) -> float | None:
    base, current = _float(anchor), _float(value)
    if base is None or current is None or base <= 0:
        return None
    return (current - base) / base * 100.0


def _tf(confirmation: Mapping[str, Any], timeframe: str) -> Mapping[str, Any]:
    frames = confirmation.get("timeframes")
    if not isinstance(frames, Mapping):
        return {}
    row = frames.get(timeframe)
    return row if isinstance(row, Mapping) else {}


def _event(row: Mapping[str, Any], at_field: str, price_field: str, kind: str) -> dict[str, Any] | None:
    at = _ts(row.get(at_field))
    price = _float(row.get(price_field))
    if at is None or price is None:
        return None
    return {"kind": kind, "event_at": _iso(at), "price": price}


def _candidate_events_15m(confirmation: Mapping[str, Any], setup_at: datetime) -> list[dict[str, Any]]:
    row = _tf(confirmation, "15m")
    events = [
        _event(row, "bos_at", "bos_price", "BOS15"),
        _event(row, "ema13_hold4_at", "ema13_hold4_price", "EMA13_HOLD4_15"),
    ]
    return sorted(
        [e for e in events if e is not None and (_ts(e["event_at"]) or setup_at) >= setup_at],
        key=lambda e: _ts(e["event_at"]) or setup_at,
    )


def _candidate_events_5m(confirmation: Mapping[str, Any], setup_at: datetime) -> list[dict[str, Any]]:
    row = _tf(confirmation, "5m")
    events = [
        _event(row, "bos_at", "bos_price", "BOS5"),
        _event(row, "ema13_hold4_at", "ema13_hold4_price", "EMA13_HOLD4_5"),
    ]
    return sorted(
        [e for e in events if e is not None and (_ts(e["event_at"]) or setup_at) >= setup_at],
        key=lambda e: _ts(e["event_at"]) or setup_at,
    )


def first_structure_with_5m_corroboration(
    confirmation: Mapping[str, Any],
    *,
    setup_at: Any,
    window_minutes: float = DEFAULT_CORROBORATION_WINDOW_MINUTES,
) -> dict[str, Any] | None:
    """Return earliest causal 15m event with bounded 5m corroboration.

    5m evidence may precede the 15m event inside the bounded window. In that
    case the candidate cannot open until the 15m event exists. If 5m evidence
    arrives later, the candidate waits for that later 5m event.
    """
    setup = _ts(setup_at)
    if setup is None:
        return None
    events15 = _candidate_events_15m(confirmation, setup)
    events5 = _candidate_events_5m(confirmation, setup)
    width = float(window_minutes) * 60.0
    candidates: list[dict[str, Any]] = []
    for e15 in events15:
        t15 = _ts(e15["event_at"])
        if t15 is None:
            continue
        near = [e for e in events5 if _ts(e["event_at"]) is not None and abs((_ts(e["event_at"]) - t15).total_seconds()) <= width]
        if not near:
            continue
        before = [e for e in near if (_ts(e["event_at"]) or t15) <= t15]
        if before:
            corroboration = max(before, key=lambda e: _ts(e["event_at"]) or t15)
            available_at = t15
            candidate_price = e15["price"]
        else:
            corroboration = min(near, key=lambda e: _ts(e["event_at"]) or t15)
            available_at = _ts(corroboration["event_at"])
            candidate_price = corroboration["price"]
        if available_at is None:
            continue
        candidates.append({
            "structure": e15,
            "corroboration": corroboration,
            "candidate_available_at": _iso(available_at),
            "candidate_price": candidate_price,
            "corroboration_window_minutes": float(window_minutes),
        })
    return min(candidates, key=lambda x: _ts(x["candidate_available_at"]) or setup) if candidates else None


def _pending_reference(plan: Mapping[str, Any]) -> tuple[float | None, float | None]:
    low = _float(plan.get("entry_zone_low") if plan.get("entry_zone_low") is not None else plan.get("entry_reference"))
    high = _float(plan.get("entry_zone_high") if plan.get("entry_zone_high") is not None else plan.get("entry_reference"))
    if low is None or high is None:
        return None, None
    return (min(low, high), max(low, high))


def build_candidate(
    *,
    plan: Mapping[str, Any],
    confirmation: Mapping[str, Any],
    chase_limit_pct: float = DEFAULT_CHASE_LIMIT_PCT,
    corroboration_window_minutes: float = DEFAULT_CORROBORATION_WINDOW_MINUTES,
) -> dict[str, Any]:
    lane = str(plan.get("lane") or plan.get("mode") or "").upper()
    setup_at = _ts(plan.get("setup_detected_at"))
    opportunity_origin_at = _ts(plan.get("first_discovered_at"))
    opportunity_origin_price = _float(plan.get("first_discovery_price"))
    requalification_price = _float(plan.get("setup_detected_price"))

    output: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": READY_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "paper_mutation": PAPER_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "selection_uses_outcome": SELECTION_USES_OUTCOME,
        "symbol": plan.get("symbol"),
        "lane": lane,
        "matrix_cell": plan.get("matrix_cell"),
        "setup_episode_id": plan.get("setup_episode_id"),
        "strategy_candidate_id": plan.get("strategy_candidate_id"),
        "opportunity_origin_at": _iso(opportunity_origin_at),
        "opportunity_origin_price": opportunity_origin_price,
        "requalification_at": _iso(setup_at),
        "requalification_anchor_price": requalification_price,
        "old_local_chase_pct": _float(plan.get("local_chase_pct")),
        "chase_limit_pct": float(chase_limit_pct),
        "structure": None,
        "move_from_origin_at_structure_pct": None,
        "move_from_requalification_at_structure_pct": None,
        "v2_chase_valid": None,
        "entry_route": "OUT_OF_SCOPE" if lane not in ELIGIBLE_LANES else "WAIT_STRUCTURE",
        "planned_zone_low": None,
        "planned_zone_high": None,
        "planned_reference_is_counterfactual": True,
        "planned_reference_source": plan.get("entry_reference_source"),
        "one_hour_context_blocking": False,
        "reasons": [],
    }
    if lane not in ELIGIBLE_LANES:
        return output
    if setup_at is None or requalification_price is None:
        output["entry_route"] = "WAIT_GEOMETRY"
        output["reasons"].append("REQUALIFICATION_ANCHOR_MISSING")
        return output

    structure = first_structure_with_5m_corroboration(
        confirmation,
        setup_at=setup_at,
        window_minutes=corroboration_window_minutes,
    )
    output["structure"] = structure
    if structure is None:
        return output

    candidate_price = _float(structure.get("candidate_price"))
    origin_move = pct_move(opportunity_origin_price, candidate_price)
    requal_move = pct_move(requalification_price, candidate_price)
    output["move_from_origin_at_structure_pct"] = origin_move
    output["move_from_requalification_at_structure_pct"] = requal_move
    output["v2_chase_valid"] = bool(requal_move is not None and requal_move <= float(chase_limit_pct) + 1e-9)

    zone_low, zone_high = _pending_reference(plan)
    output["planned_zone_low"] = zone_low
    output["planned_zone_high"] = zone_high
    old_entry_type = str(plan.get("entry_type") or "").upper()

    if requal_move is None:
        output["entry_route"] = "WAIT_GEOMETRY"
        output["reasons"].append("REQUALIFICATION_CHASE_UNMEASURABLE")
    elif requal_move > float(chase_limit_pct):
        if zone_low is not None and old_entry_type.startswith("PENDING_"):
            output["entry_route"] = "PENDING_RETEST_OR_PULLBACK"
        else:
            output["entry_route"] = "WAIT_NEW_BASE_OR_GEOMETRY"
            output["reasons"].append("REQUALIFICATION_CHASE_EXCEEDED")
    elif old_entry_type.startswith("PENDING_") and zone_low is not None:
        output["entry_route"] = "PENDING_RETEST_OR_PULLBACK"
    elif old_entry_type == "CURRENT_PRICE":
        output["entry_route"] = "CURRENT_PRICE_CANDIDATE"
    elif zone_low is not None:
        output["entry_route"] = "PENDING_RETEST_OR_PULLBACK"
    else:
        output["entry_route"] = "WAIT_GEOMETRY"
        output["reasons"].append("ENTRY_REFERENCE_MISSING")
    return output


def normalize_bar(raw: Mapping[str, Any]) -> dict[str, Any] | None:
    open_at = _ts(raw.get("open_time") or raw.get("open_at"))
    close_at = _ts(raw.get("close_time") or raw.get("close_at"))
    op = _float(raw.get("open")); high = _float(raw.get("high")); low = _float(raw.get("low")); close = _float(raw.get("close"))
    if open_at is None or None in (op, high, low, close):
        return None
    return {"open_time": _iso(open_at), "close_time": _iso(close_at or open_at), "open": op, "high": high, "low": low, "close": close}


def first_touch_after_plan(
    bars: Iterable[Mapping[str, Any]],
    *,
    plan_at: Any,
    zone_low: float,
    zone_high: float,
) -> dict[str, Any] | None:
    """First bar whose OPEN time is at/after plan availability and touches zone."""
    cutoff = _ts(plan_at)
    if cutoff is None:
        raise ValueError("PLAN_AT_INVALID")
    low_zone, high_zone = sorted((float(zone_low), float(zone_high)))
    material = [row for raw in bars if (row := normalize_bar(raw)) is not None]
    material.sort(key=lambda row: row["open_time"])
    for row in material:
        opened = _ts(row["open_time"])
        if opened is None or opened < cutoff:
            continue
        if row["low"] <= high_zone and row["high"] >= low_zone:
            if low_zone == high_zone:
                fill_price = low_zone
            elif low_zone <= row["open"] <= high_zone:
                fill_price = row["open"]
            elif row["open"] > high_zone:
                fill_price = high_zone
            else:
                fill_price = low_zone
            return {"fill_at": row["open_time"], "fill_price": fill_price, "bar": row}
    return None


def replay_outcome(
    bars: Iterable[Mapping[str, Any]],
    *,
    fill_at: Any,
    fill_price: float,
    invalid_below: float | None = None,
    tp1: float | None = None,
) -> dict[str, Any]:
    """Post-fill measurement only. Never feed this output back into selection."""
    start = _ts(fill_at)
    if start is None:
        raise ValueError("FILL_AT_INVALID")
    material = [row for raw in bars if (row := normalize_bar(raw)) is not None and (_ts(row["open_time"]) or start) >= start]
    material.sort(key=lambda row: row["open_time"])
    if not material:
        return {"state": "NO_FORWARD_BARS", "mfe_pct": None, "mae_pct": None, "selection_feedback_forbidden": True}
    max_high = max(row["high"] for row in material)
    min_low = min(row["low"] for row in material)
    terminal = None
    terminal_at = None
    for row in material:
        hit_tp = tp1 is not None and row["high"] >= float(tp1)
        hit_sl = invalid_below is not None and row["low"] <= float(invalid_below)
        if hit_tp and hit_sl:
            terminal = "AMBIGUOUS_SAME_BAR"; terminal_at = row["open_time"]; break
        if hit_tp:
            terminal = "TP1_FIRST"; terminal_at = row["open_time"]; break
        if hit_sl:
            terminal = "STOP_FIRST"; terminal_at = row["open_time"]; break
    return {
        "state": terminal or "WINDOW_OPEN",
        "terminal_at": terminal_at,
        "mfe_pct": pct_move(fill_price, max_high),
        "mae_pct": pct_move(fill_price, min_low),
        "selection_feedback_forbidden": True,
    }


def summarize(candidates: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    routes: dict[str, int] = {}
    origin_moves: list[float] = []
    requal_moves: list[float] = []
    old_chase_blocked = new_chase_blocked = 0
    for row in candidates:
        route = str(row.get("entry_route") or "UNKNOWN")
        routes[route] = routes.get(route, 0) + 1
        old = _float(row.get("old_local_chase_pct")); new = _float(row.get("move_from_requalification_at_structure_pct")); limit = _float(row.get("chase_limit_pct")) or DEFAULT_CHASE_LIMIT_PCT
        origin = _float(row.get("move_from_origin_at_structure_pct"))
        if origin is not None: origin_moves.append(origin)
        if new is not None: requal_moves.append(new)
        if old is not None and old > limit: old_chase_blocked += 1
        if new is not None and new > limit: new_chase_blocked += 1
    def dist(values: list[float]) -> dict[str, Any]:
        if not values: return {"n": 0, "median": None, "p90": None}
        ordered = sorted(values)
        def percentile(q: float) -> float:
            pos=(len(ordered)-1)*q; lo=int(math.floor(pos)); hi=int(math.ceil(pos))
            if lo == hi: return ordered[lo]
            frac=pos-lo; return ordered[lo]*(1-frac)+ordered[hi]*frac
        return {"n": len(ordered), "median": round(percentile(.5), 6), "p90": round(percentile(.9), 6)}
    return {
        "candidate_count": len(candidates),
        "route_counts": dict(sorted(routes.items())),
        "move_from_origin_pct": dist(origin_moves),
        "move_from_requalification_pct": dist(requal_moves),
        "old_origin_chase_blocked_count": old_chase_blocked,
        "v2_requalification_chase_blocked_count": new_chase_blocked,
        "mutation_contract": {"ready_mutation": False, "strategy_mutation": False, "paper_mutation": False, "telegram_mutation": False, "live_order_change": False},
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", action="append", default=[])
    parser.add_argument("--confirmation", action="append", default=[])
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    plans: dict[str, Mapping[str, Any]] = {}
    for name in args.plan:
        row = json.loads(Path(name).read_text(encoding="utf-8")); key=row.get("strategy_candidate_id")
        if key: plans[str(key)] = row
    candidates = []
    for name in args.confirmation:
        row = json.loads(Path(name).read_text(encoding="utf-8")); key=row.get("strategy_candidate_id"); plan=plans.get(str(key))
        confirmation = row.get("confirmation") if isinstance(row.get("confirmation"), Mapping) else row
        if plan: candidates.append(build_candidate(plan=plan, confirmation=confirmation))
    payload = {"model": MODEL, "schema_version": SCHEMA_VERSION, "summary": summarize(candidates), "candidates": candidates}
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if args.output:
        out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
