from __future__ import annotations

"""Causal A/B/C/D replay for PR #560 Session 4.

Selection and entry rules are frozen before forward-outcome scoring:

A = earliest stored canonical owner plan per requested fixture symbol.
B = 1H HL EARLY_VALIDATED + causal canonical structural plan complete +
    canonical BS S/R room gate + anti-chase clear.
C = B + non-deteriorating 15M/5M Trendline20 geometry.
D = C + TV Swing HiLo20 reference available and comparison telemetry.

D intentionally adds no new price threshold. TV S/R remains a structural
roadmap comparator while canonical BS ATR-zones remain the safety/risk owner.

Research only. No READY/PAPER/Telegram/BE/live-order mutation.
"""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from typing import Any, Iterable, Mapping, Sequence

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.indicators import structural_trade_reference
from screener_v33.support_resistance import extract_support_resistance
from research.mtf_parent_structure_v1 import (
    infer_parent_structure,
    resolve_previous_candidate_against_reference,
)
from research.tv_hhll_5x5_reference_v1 import tv_hhll_reference
from research.tv_trendline_snr_reference_v1 import (
    compare_reference_with_bs_snr,
    snr_swing_hilo20_reference,
    trendline20_close_body_reference,
)

MODEL = "SPOT_V4_MTF_STRUCTURE_ENTRY_ABCD_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
DEFAULT_SYMBOLS = (
    "OPNUSDT",
    "INITUSDT",
    "DIAUSDT",
    "NOMUSDT",
    "SCRUSDT",
    "ENSOUSDT",
)
VARIANTS = ("A", "B", "C", "D")
HORIZONS_H = (1, 4, 8, 24)
PLUS_LEVELS = (4, 8, 10, 20)

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "entry_authority_change": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "strategy_mutation": False,
    "lane_mutation": False,
    "risk_mutation": False,
    "sl_mutation": False,
    "target_mutation": False,
    "exit_mutation": False,
    "canonical_snr_replacement": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "binance_order_change": False,
    "live_order_change": False,
    "selection_uses_outcome": False,
}


@dataclass(frozen=True, slots=True)
class CohortItem:
    symbol: str
    cluster_id: str
    decision_anchor_at: str
    baseline_decision_at: str
    baseline_entry: float
    baseline_invalid: float
    baseline_tp1: float
    lane: str | None
    strategy: str
    signal_id: str | None
    regime: str | None
    row: Mapping[str, Any]
    plan: Mapping[str, Any]


def _ts(value: Any) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    return _ts(value).isoformat()


def _f(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _json_hash(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def select_cohort(
    dataset: Mapping[str, Any],
    *,
    symbols: Sequence[str] = DEFAULT_SYMBOLS,
) -> list[CohortItem]:
    """Earliest plan-bearing row per symbol; no outcome source is consulted."""
    rows = dataset.get("rows")
    if not isinstance(rows, list):
        raise ValueError("dataset rows missing")

    out: list[CohortItem] = []
    for symbol in symbols:
        candidates: list[tuple[str, str, Mapping[str, Any], Mapping[str, Any]]] = []
        for raw in rows:
            if not isinstance(raw, Mapping) or str(raw.get("symbol")) != symbol:
                continue
            for plan in raw.get("owner_plans") or []:
                if not isinstance(plan, Mapping) or not plan.get("decision_at"):
                    continue
                if _f(plan.get("entry_price")) is None or _f(plan.get("invalidation_price")) is None:
                    continue
                targets = plan.get("targets") or []
                if not targets or _f((targets[0] or {}).get("price")) is None:
                    continue
                candidates.append((
                    str(plan["decision_at"]),
                    str(raw.get("cluster_id") or ""),
                    raw,
                    plan,
                ))
        if not candidates:
            continue
        _, cluster_id, row, plan = sorted(candidates, key=lambda item: (item[0], item[1]))[0]
        macro = row.get("macro_context") if isinstance(row.get("macro_context"), Mapping) else {}
        targets = plan.get("targets") or []
        out.append(CohortItem(
            symbol=symbol,
            cluster_id=cluster_id,
            decision_anchor_at=str(row["decision_anchor_at"]),
            baseline_decision_at=str(plan["decision_at"]),
            baseline_entry=float(plan["entry_price"]),
            baseline_invalid=float(plan["invalidation_price"]),
            baseline_tp1=float(targets[0]["price"]),
            lane=str(plan.get("lane")) if plan.get("lane") else None,
            strategy=str(plan.get("owner_strategy_id") or "UNKNOWN"),
            signal_id=str(plan.get("signal_id")) if plan.get("signal_id") else None,
            regime=str(macro.get("macro_regime")) if macro.get("macro_regime") else None,
            row=row,
            plan=plan,
        ))
    return out


def _slice(frame: pd.DataFrame, cutoff: Any) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    data = frame.copy()
    column = "close_time" if "close_time" in data.columns else "open_time"
    data[column] = pd.to_datetime(data[column], utc=True, errors="coerce")
    return data[data[column] <= _ts(cutoff)].reset_index(drop=True)


def _latest_close(frame: pd.DataFrame) -> float | None:
    if frame is None or frame.empty:
        return None
    return _f(frame.iloc[-1].get("close"))


def _anti_chase(frames: Mapping[str, pd.DataFrame], price: float) -> dict[str, Any]:
    f15 = frames.get("15m")
    f5 = frames.get("5m")
    if f15 is None or f5 is None or len(f15) < 16 or len(f5) < 3:
        return {"state": "NOT_AVAILABLE", "blocked": False}

    close15 = pd.to_numeric(f15["close"], errors="coerce")
    close5 = pd.to_numeric(f5["close"], errors="coerce")
    ema13_15 = close15.ewm(span=13, adjust=False).mean()
    ema13_5 = close5.ewm(span=13, adjust=False).mean()
    if pd.isna(ema13_15.iloc[-1]) or pd.isna(ema13_5.iloc[-1]):
        return {"state": "NOT_AVAILABLE", "blocked": False}

    recent_close = close15.tail(6)
    recent_ema = ema13_15.tail(6)
    hold_count = int((recent_close >= recent_ema).sum())
    hold15 = hold_count >= 4
    ema_rising = bool(len(ema13_15) >= 3 and ema13_15.iloc[-1] > ema13_15.iloc[-3])
    accepted_15m = bool(hold15 and ema_rising and close15.iloc[-1] >= ema13_15.iloc[-1])
    override = bool(accepted_15m and hold15 and ema_rising)
    reclaim5 = bool(
        len(close5) >= 2
        and close5.iloc[-2] <= ema13_5.iloc[-2]
        and close5.iloc[-1] > ema13_5.iloc[-1]
    )
    extension = (price / float(ema13_15.iloc[-1]) - 1.0) * 100.0
    chase = bool(extension >= 4.0 and not override and not reclaim5)
    return {
        "state": "CHASE" if chase else "CLEAR",
        "blocked": chase,
        "ema13_extension_15m_pct": round(extension, 6),
        "hold_above_ema13_15m_count_last6": hold_count,
        "ema13_15m_rising": ema_rising,
        "accepted_15m": accepted_15m,
        "anti_chase_override_15m_acceptance": override,
        "reclaim5": reclaim5,
        "source_semantics": "SONAR_FAST_EMA13_CHASE_COMPAT",
    }


def _trendline_health(
    f15: pd.DataFrame,
    f5: pd.DataFrame,
    cutoff: Any,
) -> dict[str, Any]:
    t15 = trendline20_close_body_reference(f15, decision_cutoff=cutoff)
    t5 = trendline20_close_body_reference(f5, decision_cutoff=cutoff)

    def unresolved_lower(payload: Mapping[str, Any]) -> bool:
        return bool(payload.get("lower_break_confirmed")) and not bool(
            payload.get("lower_reclaim_confirmed")
        )

    def positive(payload: Mapping[str, Any]) -> bool:
        states = set(payload.get("states") or [])
        return bool(
            "ABOVE_LOWER_TRENDLINE" in states
            or payload.get("upper_break_confirmed")
            or payload.get("upper_retest_hold")
        )

    adverse = unresolved_lower(t15) or unresolved_lower(t5)
    positive_any = positive(t15) or positive(t5)
    return {
        "pass": bool(not adverse and positive_any),
        "adverse_unresolved_lower_break": adverse,
        "positive_line_evidence": positive_any,
        "trendline_15m": t15,
        "trendline_5m": t5,
    }


def _causal_plan(
    symbol: str,
    frames: Mapping[str, pd.DataFrame],
    *,
    entry: float,
    strategy: str,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    snr = extract_support_resistance(
        {
            "15m": frames.get("15m", pd.DataFrame()),
            "1h": frames.get("1h", pd.DataFrame()),
            "4h": frames.get("4h", pd.DataFrame()),
        },
        entry_reference=entry,
    )
    mode = "CONTINUATION_RECLAIM" if strategy == "CONTINUATION_V4" else "PULLBACK"
    base = symbol[:-4] if symbol.endswith("USDT") else symbol
    plan = structural_trade_reference(
        entry,
        base,
        frames.get("1h", pd.DataFrame()),
        frames.get("4h", pd.DataFrame()),
        frames.get("1d", pd.DataFrame()),
        df_15m=frames.get("15m", pd.DataFrame()),
        mode=mode,
        support_resistance=snr,
    )
    anti = _anti_chase(frames, entry)
    return plan, snr, anti


def _first_touch(
    future: pd.DataFrame,
    *,
    tp1: float,
    stop: float,
    entry_at: Any | None = None,
) -> dict[str, Any]:
    if future.empty:
        return {
            "first_event": "NONE",
            "event_at": None,
            "time_to_tp1_min": None,
            "time_to_sl_min": None,
        }
    time_col = "close_time" if "close_time" in future.columns else "open_time"
    start = _ts(entry_at) if entry_at is not None else _ts(future.iloc[0][time_col])
    tp_at = None
    sl_at = None
    for _, bar in future.iterrows():
        hit_tp = float(bar["high"]) >= tp1
        hit_sl = float(bar["low"]) <= stop
        at = _ts(bar[time_col])
        if hit_tp and tp_at is None:
            tp_at = at
        if hit_sl and sl_at is None:
            sl_at = at
        if tp_at is not None and sl_at is not None:
            break

    if tp_at is not None and sl_at is not None and tp_at == sl_at:
        first = "AMBIGUOUS_SAME_5M_BAR"
        event = tp_at
    elif tp_at is not None and (sl_at is None or tp_at < sl_at):
        first = "TP1"
        event = tp_at
    elif sl_at is not None and (tp_at is None or sl_at < tp_at):
        first = "SL"
        event = sl_at
    else:
        first = "NONE"
        event = None
    return {
        "first_event": first,
        "event_at": _iso(event),
        "time_to_tp1_min": (
            round((tp_at - start).total_seconds() / 60.0, 3)
            if tp_at is not None else None
        ),
        "time_to_sl_min": (
            round((sl_at - start).total_seconds() / 60.0, 3)
            if sl_at is not None else None
        ),
    }


def _outcome(
    frame5: pd.DataFrame,
    *,
    entry_at: Any,
    entry_price: float,
    tp1: float,
    stop: float,
) -> dict[str, Any]:
    time_col = "close_time" if "close_time" in frame5.columns else "open_time"
    entry_ts = _ts(entry_at)
    closed = frame5.copy()
    closed[time_col] = pd.to_datetime(closed[time_col], utc=True, errors="coerce")
    future24 = closed[
        (closed[time_col] > entry_ts)
        & (closed[time_col] <= entry_ts + pd.Timedelta(hours=24))
    ].reset_index(drop=True)

    payload: dict[str, Any] = {}
    for hours in HORIZONS_H:
        horizon = future24[future24[time_col] <= entry_ts + pd.Timedelta(hours=hours)]
        if horizon.empty:
            payload[f"MFE_{hours}h"] = None
            payload[f"MAE_{hours}h"] = None
            continue
        payload[f"MFE_{hours}h"] = round(
            (float(horizon["high"].max()) / entry_price - 1.0) * 100.0, 6
        )
        payload[f"MAE_{hours}h"] = round(
            (float(horizon["low"].min()) / entry_price - 1.0) * 100.0, 6
        )

    max_high = float(future24["high"].max()) if not future24.empty else None
    for level in PLUS_LEVELS:
        payload[f"hit_plus_{level}"] = bool(
            max_high is not None and max_high >= entry_price * (1.0 + level / 100.0)
        )

    touch = _first_touch(
        future24,
        tp1=tp1,
        stop=stop,
        entry_at=entry_ts,
    )
    payload.update(touch)
    payload["TP1_first"] = touch["first_event"] == "TP1"
    payload["SL_first"] = touch["first_event"] == "SL"
    payload["direct_SL"] = touch["first_event"] == "SL"
    return payload


def _false_validation(
    frames: Mapping[str, pd.DataFrame],
    candidate: Mapping[str, Any] | None,
    *,
    entry_at: Any,
) -> dict[str, Any]:
    if not isinstance(candidate, Mapping) or str(candidate.get("candidate_type")) != "HL":
        return {
            "false_early_validation": None,
            "early_validation_invalidated_before_parent_confirmation": None,
            "parent_confirmation_state": "NOT_APPLICABLE",
            "parent_confirmation_at": None,
        }
    horizon = _ts(entry_at) + pd.Timedelta(hours=24)
    reference = tv_hhll_reference(frames["1h"], decision_cutoff=horizon)
    resolution = resolve_previous_candidate_against_reference(candidate, reference)
    confirm_at = resolution.get("candidate_resolution_at")
    end = min(_ts(confirm_at), horizon) if confirm_at else horizon

    f5 = _slice(frames["5m"], end)
    time_col = "close_time" if "close_time" in f5.columns else "open_time"
    start = _ts(entry_at)
    after = f5[f5[time_col] > start]
    level = float(candidate["candidate_price"])
    broken = after[after["close"].astype(float) < level]
    invalidated = not broken.empty
    invalid_at = _iso(broken.iloc[0][time_col]) if invalidated else None
    return {
        "false_early_validation": invalidated,
        "early_validation_invalidated_before_parent_confirmation": invalidated,
        "early_validation_invalidated_at": invalid_at,
        "parent_confirmation_state": resolution.get("candidate_resolution"),
        "parent_confirmation_at": confirm_at,
    }


def _variant_row(
    item: CohortItem,
    variant: str,
    *,
    entry_at: Any,
    entry_price: float,
    stop: float,
    tp1: float,
    plan: Mapping[str, Any],
    snr: Mapping[str, Any] | None,
    anti: Mapping[str, Any] | None,
    parent: Mapping[str, Any] | None,
    trendline: Mapping[str, Any] | None,
    tv_snr: Mapping[str, Any] | None,
    tv_vs_bs: Mapping[str, Any] | None,
    frames: Mapping[str, pd.DataFrame],
) -> dict[str, Any]:
    risk_pct = (entry_price - stop) / entry_price * 100.0 if 0 < stop < entry_price else None
    reward_pct = (tp1 / entry_price - 1.0) * 100.0 if tp1 > entry_price else None
    rr = reward_pct / risk_pct if risk_pct and risk_pct > 0 and reward_pct is not None else None
    baseline_at = _ts(item.baseline_decision_at)
    lead = (baseline_at - _ts(entry_at)).total_seconds() / 60.0
    price_improvement = (item.baseline_entry / entry_price - 1.0) * 100.0
    row = {
        "symbol": item.symbol,
        "cluster_id": item.cluster_id,
        "variant": variant,
        "entry_timestamp": _iso(entry_at),
        "entry_lead_minutes_vs_baseline": round(lead, 3),
        "entry_price": round(entry_price, 12),
        "entry_price_improvement_pct": round(price_improvement, 6),
        "structural_invalidation": round(stop, 12),
        "tp1": round(tp1, 12),
        "structural_risk_pct": round(risk_pct, 6) if risk_pct is not None else None,
        "RR_at_entry": round(rr, 6) if rr is not None else None,
        "nearest_resistance_room_pct": (
            snr.get("nearest_resistance_room_pct") if isinstance(snr, Mapping) else None
        ),
        "inside_active_resistance": (
            bool(snr.get("inside_active_resistance")) if isinstance(snr, Mapping) else None
        ),
        "anti_chase_state": (
            anti.get("state") if isinstance(anti, Mapping) else "BASELINE_NOT_RECOMPUTED"
        ),
        "chase": bool(anti.get("blocked")) if isinstance(anti, Mapping) else False,
        "READY_conversion": True,
        "lane": item.lane,
        "strategy_family": item.strategy,
        "regime": item.regime,
        "parent_state": parent.get("state") if isinstance(parent, Mapping) else None,
        "parent_timeframe": "1h",
        "child_timeframe": "15m",
        "micro_timeframe": "5m",
        "causal_plan": dict(plan),
        "parent_structure": dict(parent) if isinstance(parent, Mapping) else None,
        "trendline": dict(trendline) if isinstance(trendline, Mapping) else None,
        "tv_snr_reference": dict(tv_snr) if isinstance(tv_snr, Mapping) else None,
        "tv_vs_bs_snr": dict(tv_vs_bs) if isinstance(tv_vs_bs, Mapping) else None,
    }
    row.update(_outcome(
        frames["5m"],
        entry_at=entry_at,
        entry_price=entry_price,
        tp1=tp1,
        stop=stop,
    ))
    row.update(_false_validation(
        frames,
        parent.get("candidate") if isinstance(parent, Mapping) else None,
        entry_at=entry_at,
    ))
    if isinstance(parent, Mapping) and isinstance(parent.get("candidate"), Mapping):
        candidate = parent["candidate"]
        eventual = None
        later = tv_hhll_reference(
            frames["1h"], decision_cutoff=_ts(entry_at) + pd.Timedelta(hours=24)
        )
        resolution = resolve_previous_candidate_against_reference(candidate, later)
        point = resolution.get("confirmed_point")
        if isinstance(point, Mapping):
            eventual = _f(point.get("price"))
        row["distance_from_eventual_parent_swing_low_pct"] = (
            round((entry_price / eventual - 1.0) * 100.0, 6)
            if eventual and eventual > 0 else None
        )
    else:
        row["distance_from_eventual_parent_swing_low_pct"] = None
    return row


def _baseline_row(item: CohortItem, frames: Mapping[str, pd.DataFrame]) -> dict[str, Any]:
    cutoff = _ts(item.baseline_decision_at)
    sliced = {tf: _slice(frame, cutoff) for tf, frame in frames.items()}
    entry = item.baseline_entry
    snr = extract_support_resistance(
        {
            "15m": sliced.get("15m", pd.DataFrame()),
            "1h": sliced.get("1h", pd.DataFrame()),
            "4h": sliced.get("4h", pd.DataFrame()),
        },
        entry_reference=entry,
    )
    anti = _anti_chase(sliced, entry)
    plan = {
        "source": "FROZEN_OWNER_PLAN",
        "signal_id": item.signal_id,
        "complete": True,
        "entry_reference": entry,
        "invalid_below": item.baseline_invalid,
        "targets": [{"price": item.baseline_tp1}],
    }
    return _variant_row(
        item,
        "A",
        entry_at=cutoff,
        entry_price=entry,
        stop=item.baseline_invalid,
        tp1=item.baseline_tp1,
        plan=plan,
        snr=snr,
        anti=anti,
        parent=None,
        trendline=None,
        tv_snr=None,
        tv_vs_bs=None,
        frames=frames,
    )


def _candidate_cutoffs(frame5: pd.DataFrame, start: Any, end: Any) -> list[pd.Timestamp]:
    if frame5.empty:
        return []
    column = "close_time" if "close_time" in frame5.columns else "open_time"
    stamps = pd.to_datetime(frame5[column], utc=True, errors="coerce")
    mask = (stamps >= _ts(start)) & (stamps <= _ts(end))
    return [pd.Timestamp(value) for value in stamps[mask].dropna().tolist()]


def _replay_early_variants(
    item: CohortItem,
    frames: Mapping[str, pd.DataFrame],
) -> dict[str, dict[str, Any] | None]:
    found: dict[str, dict[str, Any] | None] = {"B": None, "C": None, "D": None}
    for cutoff in _candidate_cutoffs(
        frames["5m"], item.decision_anchor_at, item.baseline_decision_at
    ):
        sliced = {tf: _slice(frame, cutoff) for tf, frame in frames.items()}
        parent = infer_parent_structure(
            sliced["1h"],
            sliced["15m"],
            sliced["5m"],
            decision_cutoff=cutoff,
            parent_tf="1h",
            child_tf="15m",
            micro_tf="5m",
        )
        candidate = parent.get("candidate")
        if (
            not isinstance(candidate, Mapping)
            or candidate.get("candidate_type") != "HL"
            or not str(parent.get("state", "")).endswith("_EARLY_VALIDATED")
        ):
            continue

        entry = _latest_close(sliced["5m"])
        if entry is None or entry <= 0:
            continue
        plan, snr, anti = _causal_plan(
            item.symbol, sliced, entry=entry, strategy=item.strategy
        )
        canonical_pass = bool(
            plan.get("complete")
            and not plan.get("plan_blockers")
            and snr.get("room_gate_pass", True)
            and not anti.get("blocked", False)
        )
        if not canonical_pass:
            continue

        stop = _f(plan.get("invalid_below"))
        targets = plan.get("targets") or []
        tp1 = _f((targets[0] or {}).get("price")) if targets else None
        if stop is None or tp1 is None or not (0 < stop < entry < tp1):
            continue

        if found["B"] is None:
            found["B"] = _variant_row(
                item, "B", entry_at=cutoff, entry_price=entry, stop=stop, tp1=tp1,
                plan=plan, snr=snr, anti=anti, parent=parent, trendline=None,
                tv_snr=None, tv_vs_bs=None, frames=frames,
            )

        trend = _trendline_health(sliced["15m"], sliced["5m"], cutoff)
        if not trend["pass"]:
            continue

        if found["C"] is None:
            found["C"] = _variant_row(
                item, "C", entry_at=cutoff, entry_price=entry, stop=stop, tp1=tp1,
                plan=plan, snr=snr, anti=anti, parent=parent, trendline=trend,
                tv_snr=None, tv_vs_bs=None, frames=frames,
            )

        tv_snr = snr_swing_hilo20_reference(
            sliced["15m"], decision_cutoff=cutoff
        )
        if not tv_snr.get("available"):
            continue
        comparison = compare_reference_with_bs_snr(
            tv_snr, snr, entry_reference=entry
        )
        if found["D"] is None:
            found["D"] = _variant_row(
                item, "D", entry_at=cutoff, entry_price=entry, stop=stop, tp1=tp1,
                plan=plan, snr=snr, anti=anti, parent=parent, trendline=trend,
                tv_snr=tv_snr, tv_vs_bs=comparison, frames=frames,
            )

        if all(found[variant] is not None for variant in ("B", "C", "D")):
            break
    return found


def _fetch_frames(
    client: BinancePublicClient,
    item: CohortItem,
) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    anchor = _ts(item.decision_anchor_at)
    end = _ts(item.baseline_decision_at) + pd.Timedelta(hours=24)
    start_fast = anchor - pd.Timedelta(days=14)
    start_slow = anchor - pd.Timedelta(days=90)

    frames = {
        "5m": client.get_klines_between_paginated(
            item.symbol, "5m", start_fast, end, max_rows=10_000
        ),
        "15m": client.get_klines_between_paginated(
            item.symbol, "15m", start_fast, end, max_rows=10_000
        ),
        "1h": client.get_klines_between_paginated(
            item.symbol, "1h", start_fast, end, max_rows=10_000
        ),
        "4h": client.get_klines_between(
            item.symbol, "4h", start_slow, end, limit=1000
        ),
        "1d": client.get_klines_between(
            item.symbol, "1d", start_slow, end, limit=1000
        ),
    }
    manifest = {
        "symbol": item.symbol,
        "query_start_fast": _iso(start_fast),
        "query_start_slow": _iso(start_slow),
        "query_end": _iso(end),
        "counts": {tf: int(len(frame)) for tf, frame in frames.items()},
        "frame_sha256": {
            tf: sha256(
                frame.to_json(
                    orient="records",
                    date_format="iso",
                    double_precision=15,
                ).encode("utf-8")
            ).hexdigest()
            for tf, frame in frames.items()
        },
    }
    return frames, manifest


def _anchor_plus10_mover(
    frames: Mapping[str, pd.DataFrame],
    item: CohortItem,
) -> bool:
    f5 = frames["5m"]
    column = "close_time" if "close_time" in f5.columns else "open_time"
    stamps = pd.to_datetime(f5[column], utc=True, errors="coerce")
    anchor = _ts(item.decision_anchor_at)
    before = f5[stamps <= anchor]
    if before.empty:
        return False
    anchor_price = float(before.iloc[-1]["close"])
    future = f5[
        (stamps > anchor)
        & (stamps <= anchor + pd.Timedelta(hours=24))
    ]
    return bool(
        not future.empty and float(future["high"].max()) >= anchor_price * 1.10
    )


def summarize(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    for variant in VARIANTS:
        selected = [row for row in rows if row.get("variant") == variant]
        if not selected:
            summary[variant] = {"entry_count": 0}
            continue
        def med(key: str) -> float | None:
            values = [_f(row.get(key)) for row in selected]
            clean = [value for value in values if value is not None]
            return round(float(median(clean)), 6) if clean else None

        summary[variant] = {
            "entry_count": len(selected),
            "ready_conversion_rate": round(len(selected) / len(DEFAULT_SYMBOLS), 6),
            "median_entry_lead_minutes_vs_baseline": med("entry_lead_minutes_vs_baseline"),
            "median_entry_price_improvement_pct": med("entry_price_improvement_pct"),
            "median_RR_at_entry": med("RR_at_entry"),
            "median_MFE_24h": med("MFE_24h"),
            "median_MAE_24h": med("MAE_24h"),
            "tp1_first_rate": round(
                sum(bool(row.get("TP1_first")) for row in selected) / len(selected), 6
            ),
            "direct_sl_rate": round(
                sum(bool(row.get("direct_SL")) for row in selected) / len(selected), 6
            ),
            "chase_rate": round(
                sum(bool(row.get("chase")) for row in selected) / len(selected), 6
            ),
            "false_early_validation_rate": (
                round(
                    sum(row.get("false_early_validation") is True for row in selected)
                    / sum(row.get("false_early_validation") is not None for row in selected),
                    6,
                )
                if any(row.get("false_early_validation") is not None for row in selected)
                else None
            ),
            "hit_plus_4_rate": round(
                sum(bool(row.get("hit_plus_4")) for row in selected) / len(selected), 6
            ),
            "hit_plus_8_rate": round(
                sum(bool(row.get("hit_plus_8")) for row in selected) / len(selected), 6
            ),
            "hit_plus_10_rate": round(
                sum(bool(row.get("hit_plus_10")) for row in selected) / len(selected), 6
            ),
            "hit_plus_20_rate": round(
                sum(bool(row.get("hit_plus_20")) for row in selected) / len(selected), 6
            ),
        }
    return summary


def run(
    dataset_path: Path,
    *,
    symbols: Sequence[str] = DEFAULT_SYMBOLS,
    client: BinancePublicClient | None = None,
) -> dict[str, Any]:
    dataset = json.loads(dataset_path.read_text())
    cohort = select_cohort(dataset, symbols=symbols)
    public = client or BinancePublicClient()
    rows: list[dict[str, Any]] = []
    manifests: list[dict[str, Any]] = []
    misses: list[dict[str, Any]] = []

    for item in cohort:
        frames, source_manifest = _fetch_frames(public, item)
        manifests.append(source_manifest)
        baseline = _baseline_row(item, frames)
        rows.append(baseline)
        early = _replay_early_variants(item, frames)
        anchor_plus10 = _anchor_plus10_mover(frames, item)
        for variant in ("B", "C", "D"):
            row = early[variant]
            if row is not None:
                rows.append(row)
            misses.append({
                "symbol": item.symbol,
                "variant": variant,
                "anchor_plus10_mover": anchor_plus10,
                "entered": row is not None,
                "missed_plus10_mover": bool(anchor_plus10 and row is None),
            })

    summary = summarize(rows)
    for variant in ("B", "C", "D"):
        variant_miss = [m for m in misses if m["variant"] == variant]
        mover_rows = [m for m in variant_miss if m["anchor_plus10_mover"]]
        entered_movers = sum(bool(m["entered"]) for m in mover_rows)
        summary.setdefault(variant, {})["anchor_plus10_mover_count"] = len(mover_rows)
        summary.setdefault(variant, {})["missed_plus10_mover_count"] = sum(
            bool(m["missed_plus10_mover"]) for m in variant_miss
        )
        summary.setdefault(variant, {})["missed_mover_recall"] = (
            round(entered_movers / len(mover_rows), 6)
            if mover_rows else None
        )

    cohort_payload = [
        {
            "symbol": item.symbol,
            "cluster_id": item.cluster_id,
            "decision_anchor_at": item.decision_anchor_at,
            "baseline_decision_at": item.baseline_decision_at,
            "baseline_entry": item.baseline_entry,
            "baseline_invalid": item.baseline_invalid,
            "baseline_tp1": item.baseline_tp1,
            "lane": item.lane,
            "strategy": item.strategy,
            "signal_id": item.signal_id,
            "regime": item.regime,
        }
        for item in cohort
    ]
    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "safety": dict(SAFETY),
        "selection_contract": {
            "source_dataset": str(dataset_path),
            "selection_rule": (
                "EARLIEST_PLAN_BEARING_ROW_PER_SYMBOL_BY_OWNER_PLAN_DECISION_AT_"
                "TIE_CLUSTER_ID"
            ),
            "symbols": list(symbols),
            "selection_uses_outcome": False,
            "scan_start": "DECISION_ANCHOR_AT",
            "scan_end": "BASELINE_OWNER_PLAN_DECISION_AT",
            "scan_clock": "CLOSED_5M_BAR",
        },
        "variant_contract": {
            "A": "FROZEN_EXISTING_OWNER_PLAN",
            "B": (
                "1H_HL_EARLY_VALIDATED + CAUSAL_STRUCTURAL_PLAN_COMPLETE + "
                "CANONICAL_BS_SNR_GATE + ANTI_CHASE_CLEAR"
            ),
            "C": "B + TRENDLINE20_NON_DETERIORATING_POSITIVE_15M_OR_5M",
            "D": (
                "C + TV_SNR_SWING_HILO20_REFERENCE_AVAILABLE; "
                "NO_NEW_PRICE_THRESHOLD"
            ),
        },
        "cohort": cohort_payload,
        "cohort_sha256": _json_hash(cohort_payload),
        "source_manifests": manifests,
        "rows": rows,
        "summary": summary,
        "missed_mover_rows": misses,
        "fixture_parity": {
            "status": "NOT_CLAIMED_SCREENSHOT_PARITY",
            "reason": (
                "exact causal repo records are used; screenshot timestamps are "
                "not silently inferred from qualitative fixture images"
            ),
        },
    }
    result["result_sha256"] = _json_hash({
        "cohort": cohort_payload,
        "source_manifests": manifests,
        "rows": rows,
        "summary": summary,
        "missed_mover_rows": misses,
    })
    return result


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset",
        default="research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json",
    )
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    result = run(Path(args.dataset))
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "model": result["model"],
        "cohort_sha256": result["cohort_sha256"],
        "result_sha256": result["result_sha256"],
        "summary": result["summary"],
        "output": str(target),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
