from __future__ import annotations

"""Research-only, closed-candle S/R Swing HiLo20 and Close Body TL20.

Reference: user's Library smc-snr.md, Pine v6 Smarter SnR.
The f_AA/f_offset/fVwSeries synthetic construction, plateau ties and
mintick string truncation have NOT been certified against TV exported events.
This is intentionally *not* the existing BS ATR-zone S/R owner.
"""

from decimal import Decimal, InvalidOperation
from math import isfinite
from typing import Any, Mapping

import pandas as pd

MODEL = "BS_TV_SNR20_TL20_S5_OBSERVATIONAL"
SOURCE = "PINE6_SMARTER_SNR_SWING_HILO20_TL20_CLOSE_BODY"
DEFAULT_PERIOD = 20
SAFETY = {
    "authority": "RESEARCH_ONLY",
    "ready_mutation": False, "paper_mutation": False,
    "telegram_mutation": False, "be_mutation": False,
    "live_order_change": False, "canonical_snr_replacement": False,
    "selection_uses_outcome": False,
}


def _timestamp(v: Any) -> pd.Timestamp:
    t = pd.Timestamp(v)
    if pd.isna(t) or t.tzinfo is None:
        raise ValueError("UTC_AWARE_TIME_REQUIRED")
    return t.tz_convert("UTC")


def _closed(data: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    required = {"open_time", "close_time", "open", "high", "low", "close",
                "source_version", "generation_id"}
    if not isinstance(data, pd.DataFrame) or not required <= set(data.columns):
        raise ValueError("CLOSED_OHLCV_WITH_EXPLICIT_TIMES_REQUIRED")
    df = data.copy()
    df["close_time"] = pd.to_datetime(df["close_time"], utc=True, errors="coerce")
    if df["close_time"].isna().any():
        raise ValueError("BAD_CLOSE_TIME")
    df = df.loc[df["close_time"] <= cutoff].copy()
    df["open_time"] = pd.to_datetime(df["open_time"], utc=True, errors="coerce")
    for k in ("open", "high", "low", "close"):
        df[k] = pd.to_numeric(df[k], errors="coerce")
    if df[list(required)].isna().any().any():
        raise ValueError("BAD_CLOSED_BAR")
    if (df["source_version"].astype(str).str.len() == 0).any():
        raise ValueError("CANDLE_SOURCE_VERSION_REQUIRED")
    if (df["close_time"].duplicated().any() or
            not df["close_time"].is_monotonic_increasing or
            not df["open_time"].is_monotonic_increasing):
        raise ValueError("UNSORTED_OR_DUPLICATE_TIMES")
    if (df["open_time"] >= df["close_time"]).any():
        raise ValueError("BAD_BAR_DURATION")
    if (df["high"] < df[["open", "low", "close"]].max(axis=1)).any() or (
        df["low"] > df[["open", "high", "close"]].min(axis=1)
    ).any():
        raise ValueError("INVALID_OHLC")
    if "is_closed" in df.columns:
        flags = df["is_closed"].eq(True).tolist()
        first_open = next((i for i, f in enumerate(flags) if not f), len(flags))
        if any(flags[first_open:]):
            raise ValueError("INTERIOR_UNCLOSED_BAR")
        df = df.iloc[:first_open]
    return df.reset_index(drop=True)


def _tick_decimals(tick: Any) -> int:
    try:
        d = Decimal(str(tick))
        if d <= 0 or not d.is_finite():
            raise ValueError("TICK_SIZE_REQUIRED")
        # For non-power-of-ten increments this merely mirrors decimal places,
        # NOT exchange order quantisation or Pine tick-string formatting.
        return max(0, -d.normalize().as_tuple().exponent)
    except (InvalidOperation, TypeError) as e:
        raise ValueError("TICK_SIZE_REQUIRED") from e


def _trunc(value: float, places: int) -> float:
    # Pine truncate(number) := int(number * 10^dec) / 10^dec.
    return int(value * (10 ** places)) / (10 ** places)


def _raw_pivots(df: pd.DataFrame, period: int, src: str) -> tuple[list[dict], list[dict], list[dict]]:
    events: list[dict] = []
    ambiguous: list[dict] = []
    for i in range(period, len(df) - period):
        confirmation = i + period
        window = df.iloc[i-period:confirmation+1]
        for kind, column in (("HIGH", "high" if src == "WICK" else "close"),
                             ("LOW", "low" if src == "WICK" else "close")):
            price = float(df.iloc[i][column])
            vals = window[column].tolist()
            extreme = max(vals) if kind == "HIGH" else min(vals)
            if price != extreme:
                continue
            if vals.count(extreme) > 1:
                ambiguous.append({
                    "kind": kind, "origin_index": i,
                    "confirmed_index": confirmation,
                    "reason": "EQUAL_PIVOT_TIE_PINE_RUNTIME_NOT_CERTIFIED",
                })
                continue
            events.append({
                "kind": kind, "origin_index": i, "confirmed_index": confirmation,
                "price": price,
                "pivot_time": df.iloc[i]["open_time"].isoformat(),
                "available_at": df.iloc[confirmation]["close_time"].isoformat(),
                "source": src,
                "synthetic": False,
            })
    events.sort(key=lambda p: (p["confirmed_index"], 0 if p["kind"] == "HIGH" else 1))
    high = [p for p in events if p["kind"] == "HIGH"]
    low = [p for p in events if p["kind"] == "LOW"]
    return high, low, ambiguous


def _synthetic_between(df: pd.DataFrame, prev: dict, curr: dict) -> dict | None:
    if prev["kind"] != curr["kind"]:
        return None
    # Approximation of the source hA/lA -> highest_1/lowest_1
    # when consecutive confirmed raw pivots have same direction.
    start, stop = prev["origin_index"] + 1, curr["origin_index"] + 1
    if start >= stop:
        return None
    other = "HIGH" if curr["kind"] == "LOW" else "LOW"
    column = "high" if other == "HIGH" else "low"
    segment = df.iloc[start:stop]
    j = int(segment[column].idxmax() if other == "HIGH"
            else segment[column].idxmin())
    return {
        "kind": other, "origin_index": j,
        "confirmed_index": curr["confirmed_index"],
        "price": float(df.iloc[j][column]),
        "pivot_time": df.iloc[j]["open_time"].isoformat(),
        "available_at": curr["available_at"],
        "source": "PINE_HA_LA_INTERVENING_APPROXIMATION",
        "synthetic": True,
    }


def _fixed_chain(df: pd.DataFrame, raw_high: list[dict], raw_low: list[dict]) -> list[dict]:
    raw = sorted([*raw_high, *raw_low],
                 key=lambda p: (p["confirmed_index"], 0 if p["kind"] == "HIGH" else 1))
    prev = None
    out: list[dict] = []
    for p in raw:
        if prev is not None and prev["kind"] == p["kind"]:
            between = _synthetic_between(df, prev, p)
            if between:
                out.append(between)
        out.append(p)
        prev = p
    return out


def _level(p: dict, label: str, close: float, decimals: int) -> dict:
    raw = p["price"]
    rendered = _trunc(raw, decimals)
    # Script level naming is event recency, NOT nearest support/resistance.
    relative_role = ("BELOW_LAST_CLOSE" if rendered < close else
                     "ABOVE_LAST_CLOSE" if rendered > close else "AT_LAST_CLOSE")
    return {
        **p, "label_as_script": label,
        "raw_price": raw, "price": rendered,
        "level_vs_last_close_pct": round((rendered / close - 1)*100, 8),
        "price_relation": relative_role,
        "active_role": "REFERENCE_ONLY_ROLE_UNVERIFIED",
    }


def _at_line(a: dict, b: dict, now: pd.Timestamp) -> tuple[float, float]:
    t1 = _timestamp(a["pivot_time"])
    t2 = _timestamp(b["pivot_time"])
    if t2 <= t1:
        raise ValueError("NONPOSITIVE_TRENDLINE_ANCHOR_DURATION")
    # slope is actual source price per millisecond.
    slope = (b["price"] - a["price"]) / ((t2 - t1).total_seconds() * 1000)
    val = b["price"] + ((now - t2).total_seconds() * 1000) * slope
    return float(val), float(slope)


def _lines(df: pd.DataFrame, hi: list[dict], lo: list[dict]) -> dict[str, Any]:
    by_high: dict[int, list[dict]] = {}
    by_low: dict[int, list[dict]] = {}
    for p in hi:
        by_high.setdefault(p["confirmed_index"], []).append(p)
    for p in lo:
        by_low.setdefault(p["confirmed_index"], []).append(p)

    seen_h: list[dict] = []
    seen_l: list[dict] = []
    pair_h = None
    pair_l = None
    gen_h = 0
    gen_l = 0
    series_h = []
    series_l = []
    breaks: list[dict] = []

    for i, row in df.iterrows():
        for p in by_high.get(i, []):
            seen_h.append(p)
            if len(seen_h) > 1 and seen_h[-1]["price"] < seen_h[-2]["price"]:
                pair_h = (seen_h[-2], seen_h[-1])
                gen_h += 1
        for p in by_low.get(i, []):
            seen_l.append(p)
            if len(seen_l) > 1 and seen_l[-1]["price"] > seen_l[-2]["price"]:
                pair_l = (seen_l[-2], seen_l[-1])
                gen_l += 1
        now = row["open_time"]
        uh, us = _at_line(*pair_h, now) if pair_h is not None else (None, None)
        ll, ls = _at_line(*pair_l, now) if pair_l is not None else (None, None)
        series_h.append((uh, gen_h if pair_h else None, us))
        series_l.append((ll, gen_l if pair_l else None, ls))

        if i == 0:
            continue
        previous_close = float(df.iloc[i-1]["close"])
        close = float(row["close"])
        old_u, old_ug, _ = series_h[i-1]
        old_l, old_lg, _ = series_l[i-1]
        if (uh is not None and old_u is not None and gen_h == old_ug
                and previous_close < old_u and close > uh):
            breaks.append({
                "event": "BREAK_UPPER", "generation": gen_h, "bar_index": i,
                "available_at": row["close_time"].isoformat(),
                "source": "PINE_BREAKUPPER_CLOSE_BODY",
            })
        if (ll is not None and old_l is not None and gen_l == old_lg
                and previous_close > old_l and close < ll):
            breaks.append({
                "event": "BREAK_LOWER", "generation": gen_l, "bar_index": i,
                "available_at": row["close_time"].isoformat(),
                "source": "PINE_BREAKLOWER_CLOSE_BODY",
            })

    def line_payload(pair: tuple[dict, dict] | None, series: list[tuple], generation: int) -> dict | None:
        if pair is None:
            return None
        value, _, slope = series[-1]
        source_age = len(df) - 1 - pair[1]["confirmed_index"]
        return {
            "anchor_1": pair[0], "anchor_2": pair[1],
            "generation": generation, "price_now": value,
            "slope_price_per_millisecond": slope,
            "slope_unit": "PRICE_PER_MILLISECOND",
            "latest_anchor_age_closed_bars": source_age,
            "available_at": pair[1]["available_at"],
        }

    upper = line_payload(pair_h, series_h, gen_h)
    lower = line_payload(pair_l, series_l, gen_l)
    if upper and lower and upper["price_now"] <= lower["price_now"]:
        geometry = "CROSSED_OR_EQUAL_REFERENCE_ONLY"
    elif upper and lower:
        geometry = "UPPER_ABOVE_LOWER_REFERENCE_ONLY"
    else:
        geometry = "INCOMPLETE_ANCHORS_REFERENCE_ONLY"
    return {
        "source": "PINE_TRENDLINE20_CLOSE_BODY",
        "upper": upper, "lower": lower, "geometry": geometry,
        "current_family_break_events": [
            e for e in breaks
            if (e["event"] == "BREAK_UPPER" and upper and e["generation"] == upper["generation"])
            or (e["event"] == "BREAK_LOWER" and lower and e["generation"] == lower["generation"])
        ],
        "all_break_events": breaks,
        "line_authority": "REFERENCE_ONLY",
    }


def _bs_compare(levels: dict, bs: Mapping[str, Any] | None, cutoff: pd.Timestamp,
                generation: str, price: float) -> dict:
    if bs is None:
        return {"status": "BS_ATR_ZONE_UNAVAILABLE", "source": "NONE",
                "bs_owner_preserved": True}
    if (bs.get("generation_id") != generation or
            not bs.get("source_version") or
            "observed_at" not in bs):
        raise ValueError("BS_ATR_ZONE_PROVENANCE_MISMATCH")
    if _timestamp(bs["observed_at"]) > cutoff:
        raise ValueError("FUTURE_BS_ATR_ZONE_EVIDENCE")
    out = {"status": "OBSERVATIONAL_ONLY",
           "source": bs["source_version"],
           "bs_owner_preserved": True,
           "bs_nearest_support": bs.get("nearest_support"),
           "bs_nearest_resistance": bs.get("nearest_resistance"),
           "reference_S1": levels.get("S1"),
           "reference_R1": levels.get("R1")}
    # No fabrication of price from incomplete or non-numeric ATR zone.
    for name, field in (("S1", "support"), ("R1", "resistance")):
        p = levels.get(name)
        zone = bs.get("nearest_" + field)
        if not p or not isinstance(zone, Mapping):
            out[name + "_vs_BS_distance_pct"] = None
            continue
        try:
            boundary = float(zone["top" if field == "support" else "bottom"])
        except (KeyError, ValueError, TypeError):
            out[name + "_vs_BS_distance_pct"] = None
            continue
        if not isfinite(boundary):
            out[name + "_vs_BS_distance_pct"] = None
            continue
        out[name + "_vs_BS_distance_pct"] = round((p["price"] - boundary) / price * 100, 8)
    return out


def compare_snr_tl20(
    frame: pd.DataFrame, *, decision_cutoff: Any,
    generation_id: str, tick_size: str,
    bs_atr_zone: Mapping[str, Any] | None = None,
    period: int = DEFAULT_PERIOD,
) -> dict:
    """No owner promotion. All references use only T0-closed klines."""
    if period != 20:
        raise ValueError("S5_ONLY_PINE_DEFAULT_PERIOD_20")
    if not isinstance(generation_id, str) or not generation_id:
        raise ValueError("EXACT_GENERATION_REQUIRED")
    cutoff = _timestamp(decision_cutoff)
    decimals = _tick_decimals(tick_size)
    data = _closed(frame, cutoff)
    if not data["generation_id"].eq(generation_id).all():
        raise ValueError("CANDLE_GENERATION_MISMATCH")
    if data.empty:
        return {"model": MODEL, "authority": "RESEARCH_ONLY", "safety": dict(SAFETY),
                "available": False, "levels": {}, "trendlines": {},
                "reason": "NO_CLOSED_BARS"}
    latest = float(data.iloc[-1]["close"])
    if latest <= 0 or not isfinite(latest):
        raise ValueError("INVALID_LAST_CLOSE")

    raw_h, raw_l, wick_ambiguities = _raw_pivots(data, period, "WICK")
    fixed = _fixed_chain(data, raw_h, raw_l)
    supports = [e for e in fixed if e["kind"] == "LOW"]
    resistances = [e for e in fixed if e["kind"] == "HIGH"]
    levels: dict[str, dict] = {}
    for tag, events in (("S", supports), ("R", resistances)):
        for n, event in enumerate(reversed(events[-3:]), 1):
            levels[f"{tag}{n}"] = _level(event, f"{tag}{n}", latest, decimals)

    close_h, close_l, body_ambiguities = _raw_pivots(data, period, "BODY")
    trendlines = _lines(data, close_h, close_l)
    return {
        "model": MODEL, "reference": SOURCE, "authority": "RESEARCH_ONLY",
        "safety": dict(SAFETY), "generation_id": generation_id,
        "decision_cutoff": cutoff.isoformat(),
        "observed_at": data.iloc[-1]["close_time"].isoformat(),
        "closed_bar_count": len(data), "last_close": latest, "period": period,
        "input_source_versions": sorted(data["source_version"].unique().tolist()),
        "levels": levels,
        "swing_hilo20": {
            "raw_pivots": sorted([*raw_h, *raw_l], key=lambda p: p["confirmed_index"]),
            "fixed_pivots": fixed,
            "synthetic_fix_count": sum(e["synthetic"] for e in fixed),
            "levels_most_recent_first_not_nearest": True,
            "ambiguous_plateaus": wick_ambiguities,
            "price_truncation_decimals": decimals,
            "status": "PARTIAL_PINE_SOURCE_SEMANTICS_NOT_TV_EXPORT_PARITY",
        },
        "trendlines": {**trendlines, "ambiguous_plateaus": body_ambiguities},
        "comparison": _bs_compare(levels, bs_atr_zone, cutoff, generation_id, latest),
        "parity_limitations": [
            "PINE_TA_PIVOT_TIES_NOT_TV_EXPORT_CERTIFIED",
            "PINE_FA_AA_OFFSET_FVWSERIES_NOT_EXACT_EVENT_PARITY",
            "PINE_MINTICK_STRING_FORMAT_NOT_CERTIFIED",
            "TRENDLINE_BREAK_AND_RETEST_NEED_INDEPENDENT_EXPORT",
        ],
        "recovery": "REFERENCE_ONLY_NO_READY_OR_ATR_ZONE_REPLACEMENT",
    }
