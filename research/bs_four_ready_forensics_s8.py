from __future__ import annotations

"""S8 audit-only conditional first-hit tool for frozen BS READY plans.

No exchange order inference, no candidate recomputation from future outcomes,
no canonical policy updates. Market klines are supplied to this pure function.
"""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from typing import Any, Mapping, Sequence

MODEL = "BS_FOUR_READY_S8_FROZEN_FORENSIC_V1"
SCOPE = "HISTORICAL_DESCRIPTIVE_ONLY"
SAFETY = {
    "ready_mutation": False, "paper_mutation": False,
    "telegram_mutation": False, "be_mutation": False,
    "live_order_change": False, "stop_widening": False,
    "automatic_challenger_selection": False, "selection_uses_future_outcome": False,
}
KNOWN_SIGNALS = {
    "GMXUSDT": "BSP-47384c0a662558797f5c88c8",
    "GTCUSDT": "BSP-d300b5f8c744c2858d2b5b99",
    "AMPUSDT": "BSP-a5d12c5d728e2790c3c5620d",
    "EDUUSDT": "BSP-a8463610be2db89b46e48f7b",
}
INTERVAL_MS = {"1m": 60_000, "5m": 300_000}


def _time(raw: Any) -> datetime:
    if not isinstance(raw, str):
        raise ValueError("EXPLICIT_AWARE_READY_TIME_REQUIRED")
    try:
        t = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("INVALID_READY_TIME") from exc
    if t.tzinfo is None:
        raise ValueError("AWARE_READY_TIME_REQUIRED")
    return t.astimezone(timezone.utc)


def _dec(raw: Any) -> Decimal:
    try:
        out = Decimal(str(raw))
    except (ValueError, TypeError, InvalidOperation) as exc:
        raise ValueError("INVALID_PRICE") from exc
    if not out.is_finite() or out <= 0:
        raise ValueError("INVALID_PRICE")
    return out


def frozen_levels(record: Mapping[str, Any]) -> dict[str, Any]:
    """Reject unproven/modified plans before computing any conditional path."""
    if not isinstance(record, Mapping):
        raise ValueError("READY_RECORD_REQUIRED")
    symbol = record.get("symbol")
    if symbol not in KNOWN_SIGNALS or record.get("signal_id") != KNOWN_SIGNALS[symbol]:
        raise ValueError("UNKNOWN_OR_CROSS_WIRED_IMMUTABLE_SIGNAL")
    if record.get("immutable") is not True or record.get("canonical_ready") is not True:
        raise ValueError("FROZEN_CANONICAL_READY_REQUIRED")
    if record.get("lane") != "FAST" or record.get("plan_status") != "CANONICAL_READY":
        raise ValueError("ORIGINAL_FAST_READY_ONLY")
    if not record.get("plan_hash") or not record.get("generation_id") or not record.get("opportunity_id"):
        raise ValueError("MISSING_EXACT_READY_IDENTITY")
    plan = record.get("plan")
    if not isinstance(plan, Mapping):
        raise ValueError("ORIGINAL_PLAN_REQUIRED")
    if any(plan.get(k) != record[k] for k in ("signal_id", "generation_id", "opportunity_id")):
        raise ValueError("FROZEN_PLAN_IDENTITY_MISMATCH")
    if plan.get("immutable") is not True:
        raise ValueError("ORIGINAL_PLAN_MUST_BE_IMMUTABLE")
    if plan.get("entry_plan", {}).get("execution_mode") != "NORMAL_RETEST":
        raise ValueError("ORIGINAL_ENTRY_MODE_MISMATCH")
    ready = _time(record.get("ready_at"))
    if _time(record.get("decision_at")) > ready:
        raise ValueError("READY_DECISION_CLOCK_MISMATCH")
    entry = _dec(plan["entry_plan"]["entry_reference"])
    stop_selected = plan["invalidation"]["selected"]
    stop = _dec(stop_selected["anchor"]["price"])
    if stop_selected.get("stop_widening") != "FORBIDDEN":
        raise ValueError("IMMUTABLE_STOP_WIDENING_FORBIDDEN")
    if stop_selected.get("scope") != "EXECUTION":
        raise ValueError("STOP_SCOPE_REQUIRED_EXECUTION")
    targets = plan.get("targets")
    if not isinstance(targets, list) or not targets or targets[0].get("level") != 1:
        raise ValueError("TP1_PLAN_TARGET_REQUIRED")
    tp1 = _dec(targets[0]["price"])
    if not 0 < stop < entry < tp1:
        raise ValueError("INVALID_LONG_PLAN_GEOMETRY")
    return {
        "symbol": symbol, "signal_id": record["signal_id"],
        "generation_id": record["generation_id"],
        "opportunity_id": record["opportunity_id"],
        "plan_hash": record["plan_hash"],
        "ready_at": ready.isoformat(),
        "entry": str(entry), "sl": str(stop), "tp1": str(tp1),
        "method": "NORMAL_RETEST",
        "stop_scope": "EXECUTION",
        "stop_tf": stop_selected.get("timeframe"),
        "anchor_label": stop_selected.get("anchor", {}).get("label"),
        "stop_provenance": stop_selected.get("provenance"),
        "stop_equal_generation_anchor": (
            stop == _dec(plan["invalidation"]["generation_candidate"]["anchor"]["price"])
        ),
        "risk_pct": round(float((entry-stop)/entry*100), 7),
        "tp1_return_pct": round(float((tp1-entry)/entry*100), 7),
        "tp1_rr": round(float((tp1-entry)/(entry-stop)), 7),
    }


def conditional_first_hit(
    record: Mapping[str, Any], klines: Sequence[Sequence[Any]],
    *, interval: str, horizon_end_ms: int,
) -> dict[str, Any]:
    """Only complete, strictly post-READY candles; no fill assumptions.

    Binance Spot kline structure:
    [open_ms, open, high, low, close, volume, close_ms, ...]
    OHLC bar touches two barriers => AMBIGUOUS_BOTH_SAME_CANDLE.
    """
    p = frozen_levels(record)
    if interval not in INTERVAL_MS:
        raise ValueError("SUPPORTED_INTERVALS_1M_5M_ONLY")
    step = INTERVAL_MS[interval]
    t0 = _time(record["ready_at"])
    ready_ms = int(t0.timestamp()*1000)
    if isinstance(horizon_end_ms, bool) or not isinstance(horizon_end_ms, int) or horizon_end_ms <= ready_ms:
        raise ValueError("INVALID_HORIZON_END")
    if not klines:
        return {
            **p, "interval": interval, "status": "DATA_MISSING_NOT_NO_HIT",
            "first_hit_at": None, "horizon_high": None, "horizon_low": None,
            "candle_count": 0, "fill_verified": False, "fees_slippage_verified": False,
        }
    sl, tp1, entry = (_dec(p[k]) for k in ("sl", "tp1", "entry"))
    first = None
    status = "NEITHER_WITHIN_OBSERVED_HORIZON"
    max_hi, min_lo = Decimal("-Infinity"), Decimal("Infinity")
    pre_max, pre_min = Decimal("-Infinity"), Decimal("Infinity")
    previous_open = None
    for bar in klines:
        if not isinstance(bar, (list, tuple)) or len(bar) < 7:
            raise ValueError("KLINE_TUPLE_REQUIRED")
        o, c = int(bar[0]), int(bar[6])
        if o <= ready_ms or c <= o or c > horizon_end_ms:
            raise ValueError("FORWARD_KLINE_TIME_OUTSIDE_READINESS")
        if previous_open is not None and o != previous_open+step:
            raise ValueError("FORWARD_KLINE_GAP_OR_DUPLICATE")
        previous_open = o
        op, hi, lo, cl = (_dec(bar[i]) for i in (1,2,3,4))
        if not lo <= min(op, cl) <= max(op, cl) <= hi:
            raise ValueError("INVALID_FORWARD_OHLC")
        max_hi=max(max_hi,hi); min_lo=min(min_lo,lo)
        if first is None:
            pre_max=max(pre_max,hi); pre_min=min(pre_min,lo)
            s=lo<=sl; t=hi>=tp1
            if s or t:
                first=o
                status=("AMBIGUOUS_BOTH_SAME_CANDLE" if s and t
                        else "SL_FIRST" if s else "TP1_FIRST")
    return {
        **p, "interval": interval, "status": status,
        "first_hit_at": datetime.fromtimestamp(first/1000,timezone.utc).isoformat() if first else None,
        "candle_count": len(klines),
        "horizon_high": str(max_hi), "horizon_low": str(min_lo),
        "max_favorable_excursion_pct_horizon": round(float((max_hi-entry)/entry*100),6),
        "max_adverse_excursion_pct_horizon": round(float((min_lo-entry)/entry*100),6),
        "high_until_first_hit": str(pre_max), "low_until_first_hit": str(pre_min),
        "fill_verified": False,
        "fees_slippage_verified": False,
        "pnl_verified": False,
        "evidence_grain": "COMPLETE_POST_READY_PUBLIC_SPOT_CANDLES_ONLY",
        "same_candle_order": "UNKNOWN_UNLESS_ONLY_ONE_LEVEL_TOUCHED",
    }


def validate_public_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Basic audit of persisted hashes/ids and 1m-vs-5m summary; NOT raw re-fetch."""
    if receipt.get("artifact_class") != "PUBLIC_BINANCE_SPOT_IMMUTABLE_PLAN_CONDITIONAL_PRICE_PATH_RECEIPT":
        raise ValueError("UNRECOGNIZED_MARKET_RECEIPT")
    rows = receipt.get("signals")
    if not isinstance(rows,list) or len(rows)!=4 or {r.get("symbol") for r in rows}!=set(KNOWN_SIGNALS):
        raise ValueError("EXACT_FOUR_SIGNAL_COHORT_REQUIRED")
    if len({r.get("generation_id") for r in rows})!=4 or len({r.get("opportunity_id") for r in rows})!=4:
        raise ValueError("FOUR_DISTINCT_SOURCE_GENERATIONS_REQUIRED")
    for row in rows:
        if row.get("signal_id")!=KNOWN_SIGNALS[row["symbol"]] or row.get("immutable") is not True:
            raise ValueError("INVALID_IMMUTABLE_SIGNAL_PAIR")
        if not row.get("plan_hash"):
            raise ValueError("PLAN_HASH_REQUIRED")
        ready = _time(row.get("ready_at"))
        ready_ms = int(ready.timestamp()*1000)
        if row.get("ready_at_unix_ms") != ready_ms:
            raise ValueError("READY_UNIX_TIMESTAMP_MISMATCH")
        if row.get("stop_widening") != "FORBIDDEN":
            raise ValueError("FROZEN_STOP_WIDENING_MISMATCH")
        if _dec(row.get("selected_sl")) >= _dec(row.get("entry_reference")) or (
            _dec(row.get("entry_reference")) >= _dec(row.get("tp1"))
        ):
            raise ValueError("RECEIPT_LEVELS_INVALID")
        before = row.get("asof_closed_market",{})
        for tf in ("1h","15m","5m"):
            window = before.get(tf,{})
            if not window.get("closed_ohlc_sha256") or len(window["closed_ohlc_sha256"])!=64:
                raise ValueError("ASOF_SOURCE_DIGEST_REQUIRED")
            if _time(window.get("last_close_utc")) > ready:
                raise ValueError("ASOF_MARKET_CANDLE_AFTER_READY")
        for tf in ("1m","5m"):
            bars=row.get("forward_prices",{}).get(tf,{})
            if bars.get("returned_closed_bars",0)<=0:
                raise ValueError("PUBLIC_BARS_UNAVAILABLE")
            if len(bars.get("public_kline_array_sha256",""))!=64:
                raise ValueError("KLINE_CHECKSUM_REQUIRED")
            if bars.get("status") not in {"SL_FIRST","TP1_FIRST",
                                          "AMBIGUOUS_BOTH_SAME_CANDLE","NEITHER_IN_HORIZON"}:
                raise ValueError("FIRST_HIT_STATE_UNKNOWN")
            if _time(bars.get("first_bar_open_utc")) <= ready:
                raise ValueError("FORWARD_CANDLE_OPEN_NOT_AFTER_READY")
            if bars["status"] in ("SL_FIRST","TP1_FIRST","AMBIGUOUS_BOTH_SAME_CANDLE"):
                if _time(bars.get("first_hit_open_utc")) <= ready:
                    raise ValueError("FIRST_HIT_MUST_FOLLOW_READY")
        hits=row["forward_prices"]
        if (hits["1m"]["status"] not in ("AMBIGUOUS_BOTH_SAME_CANDLE","NEITHER_IN_HORIZON")
            and hits["5m"]["status"] not in ("AMBIGUOUS_BOTH_SAME_CANDLE","NEITHER_IN_HORIZON")):
            if hits["1m"]["status"] != hits["5m"]["status"]:
                raise ValueError("CROSS_INTERVAL_FIRST_HIT_DISAGREES")
            min_start=int(_time(hits["1m"]["first_hit_open_utc"]).timestamp()*1000)
            five_start=int(_time(hits["5m"]["first_hit_open_utc"]).timestamp()*1000)
            if not five_start <= min_start < five_start+INTERVAL_MS["5m"]:
                raise ValueError("FIRST_HIT_OUTSIDE_5M_CANDLE_WINDOW")
    return {
        "model": MODEL, "authority": SCOPE, "safety": dict(SAFETY),
        "cohort_verified":True,"row_count":len(rows),
        "rechecks_original_plan_hash_in_registry": False,
        "recomputes_bars_from_receipt_only": False,
        "fill_verified": False,
    }
