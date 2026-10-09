from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from statistics import median
from typing import Any, Mapping

import pandas as pd

from screener_v33.support_resistance import extract_support_resistance
from screener_v33.spot_v4.major_mover_precursor_v1 import (
    is_major_mover_candidate,
    state_rank as major_mover_state_rank,
)

MODEL = "SPOT_V4_SONAR_FAST_QUALIFICATION_V1"
SCHEMA_VERSION = "1.5.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

STATUSES = (
    "EARLY_ENTRY_VALID",
    "BREAKOUT_CONFIRMATION",
    "WAIT_RETEST",
    "WAIT_PULLBACK",
    "WAIT_RECLAIM",
    "REACCEL_WATCH",
    "SECOND_LEG_ARMED",
    "CHASE",
    "INVALID",
)

MAX_SYMBOLS_PER_CYCLE = 6
PENDING_READY_SLOTS = 2
WAIT_RETEST_REQUALIFICATION_SLOTS = 1
WAIT_RETEST_REQUALIFICATION_AFTER_SECONDS = 120
STRENGTH_HOT_SLOTS = 2
FAIRNESS_SLOTS = 1


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_iso(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc)


def _iso(value: datetime | None = None) -> str:
    stamp = value or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc).isoformat()


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def classify_fast_resistance_authority(
    snr: Mapping[str, Any],
    *,
    breakout_5m: bool,
    breakout_15m: bool,
    breakout_1h: bool,
    accepted_15m: bool,
    execution_5m_pass: bool,
    rs_strong: bool,
    flow_pass: bool,
    chase: bool,
    failed_reclaim: bool,
) -> dict[str, Any]:
    """Classify S/R authority for FAST without weakening global S/R policy.

    A just-created resistance pivot with no causal touch/retest history is not
    allowed to hard-block a live breakout when structure + RS + immediate flow
    already confirm ignition. Mature/retested resistance remains a hard block.
    """
    inside = bool(snr.get("inside_active_resistance"))
    nearest = _map(snr.get("nearest_resistance"))
    if not inside:
        return {
            "state": "NO_ACTIVE_RESISTANCE",
            "gate_pass": True,
            "fresh_breakout_zone": False,
            "breakout_evidence": False,
            "hard_block": False,
        }

    duration_bars = int(nearest.get("duration_bars") or 0)
    touch_episodes = int(nearest.get("touch_episodes") or 0)
    accepted_retest = nearest.get("accepted_retest") is True
    last_touch_at = nearest.get("last_touch_at")
    fresh_zone = bool(
        duration_bars <= 1
        and touch_episodes == 0
        and not accepted_retest
        and not last_touch_at
    )
    breakout_evidence = bool(
        (breakout_5m or breakout_15m or breakout_1h)
        and accepted_15m
        and execution_5m_pass
        and rs_strong
        and flow_pass
        and not chase
        and not failed_reclaim
    )

    if fresh_zone and breakout_evidence:
        state = "BREAKOUT_ACCEPTED"
        gate_pass = True
        hard_block = False
    elif fresh_zone:
        state = "SOFT_BLOCK_FRESH_ZONE"
        gate_pass = False
        hard_block = False
    else:
        state = "HARD_BLOCK_MATURE_RESISTANCE"
        gate_pass = False
        hard_block = True

    return {
        "state": state,
        "gate_pass": gate_pass,
        "fresh_breakout_zone": fresh_zone,
        "breakout_evidence": breakout_evidence,
        "hard_block": hard_block,
        "zone_timeframe": nearest.get("timeframe"),
        "zone_method": nearest.get("method"),
        "duration_bars": duration_bars,
        "touch_episodes": touch_episodes,
        "accepted_retest": accepted_retest,
        "strength_score": _float(nearest.get("strength_score")),
    }


def _series(frame: pd.DataFrame, column: str) -> list[float]:
    if frame is None or frame.empty or column not in frame.columns:
        return []
    return [float(value) for value in frame[column].tolist()]


def _ema_series(values: list[float], period: int) -> list[float]:
    if not values:
        return []
    alpha = 2.0 / (period + 1.0)
    out: list[float] = []
    current = float(values[0])
    for raw in values:
        current = alpha * float(raw) + (1.0 - alpha) * current
        out.append(current)
    return out


def _return_pct(values: list[float], bars_back: int = 1) -> float | None:
    if len(values) <= bars_back:
        return None
    start = float(values[-1 - bars_back])
    end = float(values[-1])
    if start <= 0:
        return None
    return (end / start - 1.0) * 100.0


def _ratio_to_median(values: list[float], lookback: int = 20) -> float | None:
    if len(values) < 4:
        return None
    prior = [float(x) for x in values[-(lookback + 1):-1] if float(x) > 0]
    if len(prior) < 3:
        return None
    base = float(median(prior))
    if base <= 0:
        return None
    return float(values[-1]) / base


def _taker_ratio(frame: pd.DataFrame, bars: int = 3) -> float | None:
    if (
        frame is None
        or frame.empty
        or "taker_buy_quote" not in frame.columns
        or "quote_volume" not in frame.columns
    ):
        return None
    tail = frame.tail(max(1, bars))
    total = float(tail["quote_volume"].astype(float).sum())
    taker = float(tail["taker_buy_quote"].astype(float).sum())
    if total <= 0:
        return None
    return taker / total


def _hold_above(closes: list[float], ema_values: list[float], *, need: int, window: int) -> bool:
    if len(closes) < window or len(ema_values) < window:
        return False
    pairs = list(zip(closes[-window:], ema_values[-window:]))
    return sum(float(close) >= float(ema) for close, ema in pairs) >= need


def _micro_higher_low(lows: list[float]) -> bool:
    if len(lows) < 6:
        return False
    recent = min(lows[-2:])
    prior = min(lows[-6:-2])
    return recent > prior


def _frame_ok(frame: pd.DataFrame, minimum: int) -> bool:
    return isinstance(frame, pd.DataFrame) and len(frame) >= minimum


def _status_rank(value: Any) -> int:
    return {
        "NORMAL": 0,
        "WATCH": 1,
        "BUILDING": 2,
        "ARMED": 3,
        "IGNITION": 4,
    }.get(str(value or "NORMAL"), 0)


def _candidate_priority(
    symbol: str,
    sonar: Mapping[str, Any],
    micro: Mapping[str, Any],
    precursor: Mapping[str, Any],
    fast_strength: Mapping[str, Any],
    prior_context: Mapping[str, Any] | None,
) -> tuple[Any, ...]:
    active15 = int(sonar.get("active_pulse_15m") or 0)
    active60 = int(sonar.get("active_pulse_60m") or 0)
    sonar_rank = _status_rank(sonar.get("sonar_state"))
    micro_state = str(micro.get("micro_state") or "")
    micro_rank = 2 if micro_state == "EARLY_ARMED" else 1 if micro_state == "BUILDING" else 0
    score = int(sonar.get("attention_score") or 0)
    precursor_rank = major_mover_state_rank(precursor.get("state"))
    rank_delta = int(micro.get("rank_delta_1m") or 0)
    strength = _map(fast_strength.get("current_strength"))
    strength_reasons = {
        str(reason) for reason in (fast_strength.get("reason_codes") or [])
    }
    fast_active = 1 if fast_strength.get("active") is True else 0
    fast_evidence_rank = (
        (4 if "MAJOR_MOVER_PRECURSOR_ACTIVE" in strength_reasons else 0)
        + (3 if "MICRO_EARLY_ARMED" in strength_reasons else 0)
        + (2 if "MARKET_MOVER_TOP10_STRENGTH" in strength_reasons else 0)
        + (1 if "SONAR_CURRENT_STRENGTH_ACTIVE" in strength_reasons else 0)
    )
    mover_ranks = [
        int(value)
        for value in (
            strength.get("gainer_rank_1h"),
            strength.get("gainer_rank_4h"),
        )
        if value not in (None, "")
    ]
    mover_rank_priority = (
        max(0, 1000 - min(mover_ranks))
        if mover_ranks
        else 0
    )
    last = _parse_iso(_map(prior_context).get("last_qualified_at"))
    last_ts = last.timestamp() if last else 0.0
    return (
        fast_active,
        fast_evidence_rank,
        mover_rank_priority,
        active15,
        precursor_rank,
        max(sonar_rank, micro_rank + 1),
        active60,
        score,
        rank_delta,
        -last_ts,
        symbol,
    )


def select_candidates(
    sonar_payload: Mapping[str, Any],
    micro_payload: Mapping[str, Any],
    *,
    precursor_payload: Mapping[str, Any] | None = None,
    fast_strength_payload: Mapping[str, Any] | None = None,
    pending_decision_payload: Mapping[str, Any] | None = None,
    prior_state: Mapping[str, Any] | None = None,
    max_symbols: int = MAX_SYMBOLS_PER_CYCLE,
    evaluated_at: datetime | None = None,
) -> list[dict[str, Any]]:
    sonar_by_symbol = {
        str(_map(row).get("symbol") or "").upper(): _map(row)
        for row in (sonar_payload.get("rows") or [])
        if str(_map(row).get("symbol") or "")
    }
    micro_by_symbol = {
        str(_map(row).get("symbol") or "").upper(): _map(row)
        for row in (micro_payload.get("rows") or [])
        if str(_map(row).get("symbol") or "")
    }
    precursor_by_symbol = {
        str(_map(row).get("symbol") or "").upper(): _map(row)
        for row in (_map(precursor_payload).get("rows") or [])
        if str(_map(row).get("symbol") or "")
    }
    fast_strength_by_symbol = {
        str(_map(row).get("symbol") or "").upper(): _map(row)
        for row in (_map(fast_strength_payload).get("rows") or [])
        if str(_map(row).get("symbol") or "") and _map(row).get("active") is True
    }
    state_contexts = _map(_map(prior_state).get("contexts"))
    stamp = evaluated_at or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    stamp = stamp.astimezone(timezone.utc)
    pending_by_symbol: dict[str, Mapping[str, Any]] = {}
    for raw in (_map(pending_decision_payload).get("rows") or []):
        row = _map(raw)
        symbol = str(row.get("symbol") or "").upper()
        if not symbol or str(row.get("state") or "") != "FAST_READY_PENDING_DECISION":
            continue
        strength = fast_strength_by_symbol.get(symbol)
        if not strength:
            continue
        current_episode = str(_map(strength).get("episode_id") or "")
        pending_episode = str(row.get("fast_strength_episode_id") or "")
        if current_episode and pending_episode == current_episode:
            pending_by_symbol[symbol] = row

    symbols: set[str] = set()
    for symbol, row in sonar_by_symbol.items():
        if symbol == "BTCUSDT":
            continue
        if (
            _status_rank(row.get("sonar_state")) >= _status_rank("BUILDING")
            or int(row.get("active_pulse_15m") or 0) > 0
            or int(row.get("active_pulse_60m") or 0) > 0
            or bool(row.get("pulse_qualified"))
        ):
            symbols.add(symbol)
    for symbol, row in micro_by_symbol.items():
        if symbol != "BTCUSDT" and str(row.get("micro_state") or "") in {"BUILDING", "EARLY_ARMED"}:
            symbols.add(symbol)
    for symbol, row in precursor_by_symbol.items():
        if symbol != "BTCUSDT" and is_major_mover_candidate(row.get("state")):
            symbols.add(symbol)
    for symbol in fast_strength_by_symbol:
        if symbol != "BTCUSDT":
            symbols.add(symbol)

    candidates: list[dict[str, Any]] = []
    for symbol in symbols:
        sonar = sonar_by_symbol.get(symbol, {})
        micro = micro_by_symbol.get(symbol, {})
        precursor = precursor_by_symbol.get(symbol, {})
        fast_strength = fast_strength_by_symbol.get(symbol, {})
        prior_context = _map(state_contexts.get(symbol))
        last_qualified_at = _parse_iso(prior_context.get("last_qualified_at"))
        requalification_age_seconds = (
            max(0.0, (stamp - last_qualified_at).total_seconds())
            if last_qualified_at is not None
            else None
        )
        wait_retest_requalification = {}
        if (
            fast_strength
            and str(prior_context.get("qualification_status") or "") == "WAIT_RETEST"
            and requalification_age_seconds is not None
            and requalification_age_seconds
            >= WAIT_RETEST_REQUALIFICATION_AFTER_SECONDS
        ):
            wait_retest_requalification = {
                "state": "WAIT_RETEST_REQUALIFICATION_DUE",
                "last_qualified_at": prior_context.get("last_qualified_at"),
                "age_seconds": round(requalification_age_seconds, 6),
                "current_fast_strength_episode_id": fast_strength.get("episode_id"),
                "selection_priority_only": True,
                "changes_admission": False,
            }
        candidates.append(
            {
                "symbol": symbol,
                "sonar": dict(sonar),
                "micro": dict(micro),
                "major_mover_precursor": dict(precursor),
                "fast_strength": dict(fast_strength),
                "pending_decision": dict(pending_by_symbol.get(symbol) or {}),
                "wait_retest_requalification": wait_retest_requalification,
                "priority": _candidate_priority(
                    symbol,
                    sonar,
                    micro,
                    precursor,
                    fast_strength,
                    prior_context,
                ),
            }
        )

    candidates.sort(key=lambda row: row["priority"], reverse=True)
    max_symbols = max(1, int(max_symbols))
    fairness_slots = min(FAIRNESS_SLOTS, max(0, max_symbols - 1))
    pre_fair_target = max_symbols - fairness_slots

    pending = [row for row in candidates if row.get("pending_decision")]
    pending.sort(
        key=lambda row: (
            _parse_iso(_map(row.get("pending_decision")).get("ready_decision_at"))
            or datetime.min.replace(tzinfo=timezone.utc),
            row["symbol"],
        )
    )
    selected = pending[: min(PENDING_READY_SLOTS, pre_fair_target)]
    selected_symbols = {row["symbol"] for row in selected}

    requalification = [
        row
        for row in candidates
        if row["symbol"] not in selected_symbols
        and row.get("wait_retest_requalification")
    ]
    requalification.sort(
        key=lambda row: (
            _parse_iso(
                _map(row.get("wait_retest_requalification")).get(
                    "last_qualified_at"
                )
            )
            or datetime.min.replace(tzinfo=timezone.utc),
            row["symbol"],
        )
    )
    for row in requalification[:WAIT_RETEST_REQUALIFICATION_SLOTS]:
        if len(selected) >= pre_fair_target:
            break
        selected.append(row)
        selected_symbols.add(row["symbol"])

    hot_remaining = [
        row for row in candidates
        if row["symbol"] not in selected_symbols
    ]
    hot_remaining.sort(key=lambda row: row["priority"], reverse=True)
    for row in hot_remaining:
        if len(selected) >= pre_fair_target:
            break
        selected.append(row)
        selected_symbols.add(row["symbol"])

    remaining = [row for row in candidates if row["symbol"] not in selected_symbols]
    remaining.sort(
        key=lambda row: (
            _parse_iso(_map(state_contexts.get(row["symbol"])).get("last_qualified_at"))
            or datetime.min.replace(tzinfo=timezone.utc),
            tuple(-x if isinstance(x, (int, float)) else x for x in row["priority"][:-1]),
            row["symbol"],
        )
    )
    for row in remaining:
        if len(selected) >= max_symbols:
            break
        selected.append(row)

    return selected[:max_symbols]


def qualify_candidate(
    *,
    symbol: str,
    frames: Mapping[str, pd.DataFrame],
    btc_frames: Mapping[str, pd.DataFrame],
    sonar_row: Mapping[str, Any] | None = None,
    micro_row: Mapping[str, Any] | None = None,
    threshold_observation: Mapping[str, Any] | None = None,
    major_mover_row: Mapping[str, Any] | None = None,
    fast_strength_row: Mapping[str, Any] | None = None,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    sonar = _map(sonar_row)
    micro = _map(micro_row)
    threshold = _map(threshold_observation)
    major_mover = _map(major_mover_row)
    fast_strength = _map(fast_strength_row)
    fast_strength_current = _map(fast_strength.get("current_strength"))
    fast_strength_context = {
        "active": fast_strength.get("active") is True,
        "episode_id": fast_strength.get("episode_id"),
        "episode_seq": fast_strength.get("episode_seq"),
        "episode_started_at": fast_strength.get("episode_started_at"),
        "observed_at": fast_strength.get("observed_at"),
        "ingress_path": fast_strength_current.get("ingress_path"),
        "reason_codes": list(fast_strength.get("reason_codes") or []),
    }
    stamp = observed_at or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)

    required = {"4h": 55, "1h": 35, "15m": 40, "5m": 50}
    missing = [tf for tf, minimum in required.items() if not _frame_ok(frames.get(tf), minimum)]
    btc_missing = [tf for tf in ("1h", "15m", "5m") if not _frame_ok(btc_frames.get(tf), 8)]
    if missing or btc_missing:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "symbol": symbol,
            "evaluated_at": _iso(stamp),
            "qualification_status": "INVALID",
            "reason_codes": ["INSUFFICIENT_CLOSED_CANDLE_DATA"],
            "fast_strength_context": fast_strength_context,
            "missing_timeframes": missing,
            "btc_missing_timeframes": btc_missing,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }

    h4 = frames["4h"]
    h1 = frames["1h"]
    m15 = frames["15m"]
    m5 = frames["5m"]
    b1 = btc_frames["1h"]
    b15 = btc_frames["15m"]
    b5 = btc_frames["5m"]

    close4 = _series(h4, "close")
    close1 = _series(h1, "close")
    close15 = _series(m15, "close")
    close5 = _series(m5, "close")
    high1 = _series(h1, "high")
    high15 = _series(m15, "high")
    high5 = _series(m5, "high")
    low15 = _series(m15, "low")
    low5 = _series(m5, "low")

    price = close5[-1]
    ema13_1 = _ema_series(close1, 13)
    ema21_1 = _ema_series(close1, 21)
    ema13_15 = _ema_series(close15, 13)
    ema13_5 = _ema_series(close5, 13)

    structure_1h_pass = bool(
        close1[-1] > ema21_1[-1]
        and ema13_1[-1] >= ema21_1[-1]
        and ema13_1[-1] > ema13_1[-3]
    )
    hold15 = _hold_above(close15, ema13_15, need=4, window=6)
    ema13_15_rising = ema13_15[-1] > ema13_15[-3]
    structure_15m_pass = bool(hold15 and ema13_15_rising)
    hold5 = _hold_above(close5, ema13_5, need=3, window=4)
    reclaim5 = bool(close5[-2] <= ema13_5[-2] and close5[-1] > ema13_5[-1])
    break5 = bool(close5[-1] > max(high5[-7:-1]))
    micro_hl5 = _micro_higher_low(low5)
    execution_5m_pass = bool(close5[-1] > ema13_5[-1] and (hold5 or reclaim5 or break5) and micro_hl5)

    prior_high_1h = max(high1[-7:-1])
    breakout_1h = bool(close1[-1] > prior_high_1h)
    prior_high_15m = max(high15[-9:-1])
    breakout_15m = bool(close15[-1] > prior_high_15m)
    recent_high_1h = max(high1[-12:])
    high_offset = high1[-12:].index(recent_high_1h)
    bars_since_high = 11 - high_offset
    drawdown_from_high = (price / recent_high_1h - 1.0) * 100.0

    qv5 = _series(m5, "quote_volume")
    qv15 = _series(m15, "quote_volume")
    volume_ratio_5m = _ratio_to_median(qv5)
    volume_ratio_15m = _ratio_to_median(qv15)
    taker_ratio_5m = _taker_ratio(m5, 3)
    taker_ratio_15m = _taker_ratio(m15, 2)
    flow_pass = bool(
        (
            (volume_ratio_5m is not None and volume_ratio_5m >= 1.2)
            or (volume_ratio_15m is not None and volume_ratio_15m >= 1.1)
        )
        and (
            (taker_ratio_5m is not None and taker_ratio_5m >= 0.52)
            or (taker_ratio_15m is not None and taker_ratio_15m >= 0.52)
        )
    )

    btc1 = _return_pct(_series(b1, "close"), 1)
    btc15 = _return_pct(_series(b15, "close"), 1)
    btc5 = _return_pct(_series(b5, "close"), 1)
    coin1 = _return_pct(close1, 1)
    coin15 = _return_pct(close15, 1)
    coin4h = _return_pct(close1, 4)
    btc4h = _return_pct(_series(b1, "close"), 4)
    rs_1h = None if coin1 is None or btc1 is None else coin1 - btc1
    rs_15m = None if coin15 is None or btc15 is None else coin15 - btc15
    rs_4h = None if coin4h is None or btc4h is None else coin4h - btc4h

    coin1_prev = _return_pct(close1[:-1], 1)
    btc1_prev = _return_pct(_series(b1, "close")[:-1], 1)
    coin15_prev = _return_pct(close15[:-1], 1)
    btc15_prev = _return_pct(_series(b15, "close")[:-1], 1)
    rs_1h_prev = (
        None if coin1_prev is None or btc1_prev is None else coin1_prev - btc1_prev
    )
    rs_15m_prev = (
        None if coin15_prev is None or btc15_prev is None else coin15_prev - btc15_prev
    )
    rs_slope_1h = (
        None if rs_1h is None or rs_1h_prev is None else rs_1h - rs_1h_prev
    )
    rs_slope_15m = (
        None if rs_15m is None or rs_15m_prev is None else rs_15m - rs_15m_prev
    )
    rs_strong = bool((rs_1h or 0.0) > 0.0 and (rs_15m or 0.0) >= -0.1 and (rs_4h or 0.0) > 0.0)
    rs_weak = bool((rs_1h or 0.0) < 0.0 and (rs_15m or 0.0) < 0.0)

    if (btc1 or 0.0) <= -1.5 and (btc15 or 0.0) <= -0.5:
        btc_context = "FAIL"
    elif (btc1 or 0.0) < 0.0 or (btc15 or 0.0) < 0.0:
        btc_context = "MIXED"
    else:
        btc_context = "PASS"

    snr = extract_support_resistance(
        {"4h": h4, "1h": h1, "15m": m15},
        entry_reference=price,
    )
    inside_resistance = bool(snr.get("inside_active_resistance"))
    raw_structural_invalid = _float(snr.get("structural_invalid"))
    structural_invalidation_broken = bool(
        raw_structural_invalid is not None
        and raw_structural_invalid > 0
        and price <= raw_structural_invalid
    )
    structural_invalid = raw_structural_invalid
    if structural_invalid is None or structural_invalid <= 0 or structural_invalid >= price:
        structural_invalid = min(low15[-6:])
    risk_pct = (
        (price - structural_invalid) / price * 100.0
        if structural_invalid is not None and 0 < structural_invalid < price
        else None
    )
    tp1_floor_pct = 4.0
    target_edge_pct = max(tp1_floor_pct, (risk_pct or 0.0) * 2.0)
    room_pct = _float(snr.get("nearest_resistance_room_pct"))

    ema13_extension_15m = (price / ema13_15[-1] - 1.0) * 100.0
    ema50_d1_distance = _float(threshold.get("ema50_d1_distance_pct"))
    change24 = _float(threshold.get("change_24h_pct"))
    if change24 is None:
        change24 = _float(_map(sonar.get("features")).get("change_24h_pct"))

    accepted_15m = bool(structure_15m_pass and close15[-1] >= ema13_15[-1])
    anti_chase_override = bool(accepted_15m and hold15 and ema13_15_rising)
    chase = bool(
        ema13_extension_15m >= 4.0
        and not anti_chase_override
        and not reclaim5
    )
    moderately_extended = bool(
        ema13_extension_15m >= 2.5
        or (ema50_d1_distance is not None and ema50_d1_distance >= 15.0)
        or (change24 is not None and change24 >= 15.0)
    )
    activity = str(sonar.get("activity_state") or "")
    motion_lane = str(sonar.get("motion_lane") or "")
    recovery_lane = bool(
        activity in {"REACCELERATION", "SECOND_LEG"}
        or motion_lane in {"REACCEL", "SECOND_LEG"}
    )
    failed_reclaim = bool(drawdown_from_high <= -4.5 and close15[-1] < ema13_15[-1])
    deep_pullback = bool(drawdown_from_high <= -8.0)
    current_structure_failure = bool(
        not structure_1h_pass and not structure_15m_pass
    )
    current_rs_failure = bool(rs_weak)
    current_flow_failure = bool(not flow_pass)
    current_reclaim_failure = bool(failed_reclaim)
    current_multifactor_failure = bool(
        current_structure_failure
        and current_rs_failure
        and current_flow_failure
    )

    # Old-high drawdown is terminal only for the stricter FRESH/default path.
    # REACCEL/SECOND_LEG must be judged on the current base/reclaim/RS/flow
    # state so a valid post-expansion reset can requalify instead of becoming
    # INVALID solely because the first leg was >8% above current price.
    terminal_invalid = bool(
        structural_invalidation_broken
        or (
            recovery_lane
            and current_multifactor_failure
            and current_reclaim_failure
        )
        or (
            not recovery_lane
            and (deep_pullback or current_multifactor_failure)
        )
    )

    resistance_authority = classify_fast_resistance_authority(
        snr,
        breakout_5m=bool(break5),
        breakout_15m=bool(breakout_15m),
        breakout_1h=bool(breakout_1h),
        accepted_15m=accepted_15m,
        execution_5m_pass=execution_5m_pass,
        rs_strong=rs_strong,
        flow_pass=flow_pass,
        chase=chase,
        failed_reclaim=failed_reclaim,
    )
    resistance_gate_pass = resistance_authority.get("gate_pass") is True
    target_feasibility = "STRUCTURALLY_FEASIBLE"
    if resistance_authority.get("hard_block") is True:
        target_feasibility = "BLOCKED_MATURE_ACTIVE_RESISTANCE"
    elif resistance_authority.get("state") == "BREAKOUT_ACCEPTED":
        target_feasibility = "BREAKOUT_ACCEPTED_FRESH_RESISTANCE"
    elif not inside_resistance and room_pct is not None and room_pct < target_edge_pct:
        target_feasibility = "FINITE_ROOM_BELOW_TARGET_OBSERVATIONAL"

    micro_state = str(micro.get("micro_state") or _map(sonar.get("features")).get("micro_state") or "")
    breakout_confirmed = bool((breakout_1h or breakout_15m or break5) and accepted_15m and execution_5m_pass)
    direct_ready = bool(
        structure_1h_pass
        and accepted_15m
        and execution_5m_pass
        and rs_strong
        and flow_pass
        and btc_context != "FAIL"
        and resistance_gate_pass
        and (risk_pct is None or risk_pct <= 5.0)
    )

    reasons: list[str] = []
    if deep_pullback:
        reasons.append("DEEP_PULLBACK_FROM_PRIOR_EXPANSION")
    if current_structure_failure:
        reasons.append("CURRENT_STRUCTURE_FAILURE")
    if current_rs_failure:
        reasons.append("CURRENT_RS_FAILURE")
    if current_flow_failure:
        reasons.append("CURRENT_FLOW_FAILURE")
    if current_reclaim_failure:
        reasons.append("CURRENT_RECLAIM_FAILURE")
    if structural_invalidation_broken:
        reasons.append("STRUCTURAL_INVALIDATION_BROKEN")

    status: str
    if terminal_invalid:
        status = "INVALID"
        reasons.append(
            "CURRENT_TERMINAL_FAILURE"
            if current_multifactor_failure or structural_invalidation_broken
            else "FRESH_DEEP_PULLBACK_INVALID"
        )
    elif failed_reclaim:
        status = "WAIT_RECLAIM"
        reasons.append("FAILED_RECLAIM")
    elif chase:
        status = "CHASE"
        reasons.append("EMA13_EXTENSION_WITHOUT_ACCEPTANCE_OVERRIDE")
    elif resistance_authority.get("hard_block") is True:
        status = "WAIT_RECLAIM"
        reasons.append("MATURE_ACTIVE_RESISTANCE_HARD_BLOCK")
    elif activity == "SECOND_LEG" and direct_ready:
        status = "SECOND_LEG_ARMED"
        reasons.append("SECOND_LEG_WITH_ACCEPTED_STRUCTURE")
        if resistance_authority.get("state") == "BREAKOUT_ACCEPTED":
            reasons.append("FRESH_RESISTANCE_BREAKOUT_ACCEPTED")
    elif breakout_confirmed and direct_ready:
        status = "BREAKOUT_CONFIRMATION"
        reasons.append("BREAKOUT_ACCEPTED_WITH_FLOW_RS")
        if resistance_authority.get("state") == "BREAKOUT_ACCEPTED":
            reasons.append("FRESH_RESISTANCE_BREAKOUT_ACCEPTED")
    elif micro_state == "EARLY_ARMED" and direct_ready:
        status = "EARLY_ENTRY_VALID"
        reasons.append("MICRO_EARLY_ARMED_AND_FAST_GATES_PASS")
        if resistance_authority.get("state") == "BREAKOUT_ACCEPTED":
            reasons.append("FRESH_RESISTANCE_BREAKOUT_ACCEPTED")
    elif inside_resistance and not resistance_gate_pass:
        status = "WAIT_RECLAIM"
        reasons.append("FRESH_RESISTANCE_BREAKOUT_NOT_CONFIRMED")
    elif activity == "REACCELERATION" or motion_lane == "REACCEL":
        status = "REACCEL_WATCH"
        reasons.append("REACCELERATION_CONTEXT_REQUIRES_FULL_CONFIRMATION")
    elif moderately_extended and not execution_5m_pass:
        status = "WAIT_PULLBACK"
        reasons.append("EXTENSION_WITHOUT_5M_ACCEPTANCE")
    elif not accepted_15m:
        status = "WAIT_RECLAIM"
        reasons.append("15M_EMA13_ACCEPTANCE_MISSING")
    elif not execution_5m_pass or not flow_pass or not rs_strong:
        status = "WAIT_RETEST"
        if not execution_5m_pass:
            reasons.append("5M_EXECUTION_NOT_CONFIRMED")
        if not flow_pass:
            reasons.append("IMMEDIATE_FLOW_NOT_CONFIRMED")
        if not rs_strong:
            reasons.append("RS_NOT_STRONG")
    else:
        status = "WAIT_RETEST"
        reasons.append("FAST_GATES_INCOMPLETE")

    if btc_context == "FAIL":
        reasons.append("BTC_INTRADAY_CONTEXT_FAIL")
    if risk_pct is not None and risk_pct > 5.0:
        reasons.append("FAST_STRUCTURAL_RISK_GT_5PCT")
    if target_feasibility == "FINITE_ROOM_BELOW_TARGET_OBSERVATIONAL":
        reasons.append("FINITE_ROOM_BELOW_TARGET_OBSERVATIONAL_ONLY")
    if ema50_d1_distance is not None and ema50_d1_distance >= 15.0:
        reasons.append("EMA50_D1_EXTENSION_CONTEXT")
    if change24 is not None and change24 >= 15.0:
        reasons.append("CHANGE24_EXTENSION_CONTEXT")

    if status not in STATUSES:
        raise AssertionError(status)

    if failed_reclaim:
        stage = "POST_EXPANSION_RETEST"
    elif status == "CHASE":
        stage = "VERTICAL_CHASE"
    elif activity == "REACCELERATION":
        stage = "RE_ACCELERATION_READY" if direct_ready else "REACCELERATION_WATCH"
    elif breakout_confirmed:
        stage = "ACCELERATION"
    elif structure_1h_pass and structure_15m_pass:
        stage = "HEALTHY_CONTINUATION"
    else:
        stage = "EARLY_EXPANSION_OR_BASE"

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": symbol,
        "evaluated_at": _iso(stamp),
        "qualification_status": status,
        "reason_codes": sorted(set(reasons)),
        "fast_strength_context": fast_strength_context,
        "candidate_stage": stage,
        "decision_snapshot": {
            # BinancePublicClient.get_klines() returns CLOSED bars only.
            # Preserve the real 5M bar finality for informational rechecks.
            "verified_closed_5m_at": (
                m5["close_time"].iloc[-1].isoformat()
                if "close_time" in m5.columns and pd.notna(m5["close_time"].iloc[-1])
                else None
            ),
            "verified_closed_5m_source": "BINANCE_KLINES_CLOSED_ONLY",
            "price_at_decision": price,
            "recent_expansion_high": recent_high_1h,
            "bars_1h_since_high": bars_since_high,
            "drawdown_from_high_pct": round(drawdown_from_high, 6),
            "deep_pullback_from_prior_expansion": deep_pullback,
            "recovery_lane": recovery_lane,
            "current_structure_failure": current_structure_failure,
            "current_rs_failure": current_rs_failure,
            "current_flow_failure": current_flow_failure,
            "current_reclaim_failure": current_reclaim_failure,
            "structural_invalidation_broken": structural_invalidation_broken,
            "breakout_1h": breakout_1h,
            "breakout_15m": breakout_15m,
            "breakout_5m": break5,
            "reclaim_5m": reclaim5,
            "ema13_15m_acceptance": accepted_15m,
            "ema13_15m_hold_4_of_6": hold15,
            "ema13_15m_rising": ema13_15_rising,
            "ema13_15m_extension_pct": round(ema13_extension_15m, 6),
            "micro_higher_low_5m": micro_hl5,
        },
        "setup_1h": {
            "pass": structure_1h_pass,
            "close": close1[-1],
            "ema13": ema13_1[-1],
            "ema21": ema21_1[-1],
        },
        "structure_15m": {
            "pass": structure_15m_pass,
            "accepted": accepted_15m,
            "hold_4_of_6": hold15,
            "ema13_rising": ema13_15_rising,
        },
        "execution_5m": {
            "pass": execution_5m_pass,
            "hold_3_of_4": hold5,
            "reclaim": reclaim5,
            "breakout": break5,
            "micro_higher_low": micro_hl5,
        },
        "relative_strength": {
            "rs_15m_vs_btc_pp": rs_15m,
            "rs_1h_vs_btc_pp": rs_1h,
            "rs_4h_vs_btc_pp": rs_4h,
            "rs_15m_prev_vs_btc_pp": rs_15m_prev,
            "rs_1h_prev_vs_btc_pp": rs_1h_prev,
            "rs_slope_15m_pp": rs_slope_15m,
            "rs_slope_1h_pp": rs_slope_1h,
            "verdict": "STRONG" if rs_strong else "WEAK" if rs_weak else "NEUTRAL",
        },
        "flow": {
            "volume_ratio_5m": volume_ratio_5m,
            "volume_ratio_15m": volume_ratio_15m,
            "taker_buy_ratio_5m_3bar": taker_ratio_5m,
            "taker_buy_ratio_15m_2bar": taker_ratio_15m,
            "pass": flow_pass,
        },
        "extension": {
            "ema13_15m_extension_pct": round(ema13_extension_15m, 6),
            "ema50_d1_distance_pct": ema50_d1_distance,
            "change_24h_pct": change24,
            "anti_chase_override_15m_acceptance": anti_chase_override,
            "chase": chase,
        },
        "support_resistance": {
            "inside_active_resistance": inside_resistance,
            "nearest_resistance_room_pct": room_pct,
            "nearest_support": snr.get("nearest_support"),
            "nearest_resistance": snr.get("nearest_resistance"),
            "fast_resistance_authority": dict(resistance_authority),
            "fast_resistance_gate_pass": resistance_gate_pass,
        },
        "target_feasibility": {
            "status": target_feasibility,
            "structural_invalidation": structural_invalid,
            "structural_risk_pct": risk_pct,
            "tp1_floor_pct": tp1_floor_pct,
            "target_edge_pct": target_edge_pct,
            "room_distance_hard_gate": False,
        },
        "btc_context": {
            "scope": "BTC_INTRADAY_FAST_CONTEXT_ONLY",
            "verdict": btc_context,
            "btc_return_5m_pct": btc5,
            "btc_return_15m_pct": btc15,
            "btc_return_1h_pct": btc1,
            "full_market_regime_deferred_to_phase7": True,
        },
        "sonar_context": {
            "sonar_state": sonar.get("sonar_state"),
            "activity_state": sonar.get("activity_state"),
            "motion_lane": sonar.get("motion_lane"),
            "attention_score": sonar.get("attention_score"),
            "source_class": sonar.get("source_class"),
            "micro_state": micro_state,
            "major_mover_state": major_mover.get("state"),
        },
        "major_mover_precursor": dict(major_mover),
        "major_mover_non_blocking": True,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "changes_admission": False,
        "changes_score": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def build_snapshot(
    results: list[Mapping[str, Any]],
    *,
    evaluated_at: datetime | None = None,
    fetch_telemetry: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    stamp = evaluated_at or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    rows = [dict(row) for row in results]
    rows.sort(
        key=lambda row: (
            {
                "EARLY_ENTRY_VALID": 0,
                "BREAKOUT_CONFIRMATION": 1,
                "SECOND_LEG_ARMED": 2,
                "REACCEL_WATCH": 3,
                "WAIT_RETEST": 4,
                "WAIT_PULLBACK": 5,
                "WAIT_RECLAIM": 6,
                "CHASE": 7,
                "INVALID": 8,
            }.get(str(row.get("qualification_status") or "INVALID"), 9),
            -int(_map(row.get("sonar_context")).get("attention_score") or 0),
            str(row.get("symbol") or ""),
        )
    )
    counts = Counter(str(row.get("qualification_status") or "UNKNOWN") for row in rows)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(stamp),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "changes_admission": False,
        "changes_score": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "policy": {
            "scope": "SONAR_AND_MICRO_DETECTED_ONLY",
            "max_symbols_per_cycle": MAX_SYMBOLS_PER_CYCLE,
            "pending_ready_slots": PENDING_READY_SLOTS,
            "wait_retest_requalification_slots": WAIT_RETEST_REQUALIFICATION_SLOTS,
            "wait_retest_requalification_after_seconds": WAIT_RETEST_REQUALIFICATION_AFTER_SECONDS,
            "hot_slots": STRENGTH_HOT_SLOTS,
            "fairness_slots": FAIRNESS_SLOTS,
            "unused_pending_capacity_returns_to_hot": True,
            "unused_requalification_capacity_returns_to_hot": True,
            "timeframes": ["4h", "1h", "15m", "5m"],
            "btc_context": "INTRADAY_ONLY_FULL_MARKET_REGIME_DEFER_PHASE7",
            "room_distance_hard_gate": False,
            "ema13_acceptance_is_anti_chase_input": True,
            "automatic_promotion": False,
            "major_mover_precursor_non_blocking": True,
            "major_mover_required_for_normal_ready": False,
            "missing_major_mover_context_policy": "FAIL_OPEN",
            "normal_10_20_30pct_path_preserved": True,
        },
        "counts": {
            "qualified_this_cycle": len(rows),
            "statuses": dict(sorted(counts.items())),
        },
        "fetch_telemetry": dict(fetch_telemetry or {}),
        "rows": rows,
    }
