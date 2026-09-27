#!/usr/bin/env python3
from __future__ import annotations

"""H3 Historical Universe Reconstruction — Phase A.

Reconstructs what the frozen Phase-A Spot universe could know at each closed
1h timestamp from H2.3 local Parquet only. This is research/evidence plumbing:
it has no READY, PAPER, Telegram, BE, or live-order authority.
"""

import argparse
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Iterable

try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:
    pa = None
    pq = None

MODEL = "SPOT_V4_H3_HISTORICAL_UNIVERSE_V1"
SCHEMA_VERSION = "1.0.0"
UNIVERSE_SCOPE = "PHASE_A_TOP10"  # legacy/default Phase-A scope
FULL_MARKET_PARITY = False
PHASE_B_SCOPE = "PHASE_B_TOTAL40"
PHASE_B_COHORT_MODEL = "SPOT_V4_PHASE_B_40_COHORT_V1"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
DEFAULT_ROOT = Path("/mnt/bottrade-data")
DEFAULT_OUTPUT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_h3_historical_universe_v1")
DEFAULT_COHORT = Path("/home/coin_screener_v4_0_0_rc1_1/app/config/spot_v4_h2_2_anchor_cohort_v1.json")
RANK_WINDOWS = ("1h", "4h", "24h")
MOVER_ACCEL_RANK_DELTA = 10
FRESH_MIN_QUOTE_VOLUME_24H = 500_000.0


def iso_ms(value: int) -> str:
    return datetime.fromtimestamp(value / 1000.0, tz=UTC).isoformat().replace("+00:00", "Z")


def pct_change(old: float | None, new: float | None) -> float | None:
    if old in (None, 0) or new is None:
        return None
    return (float(new) / float(old) - 1.0) * 100.0


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def linear_score(value: float, low: float, high: float, maximum: float) -> float:
    if high <= low:
        return 0.0
    return clamp((value - low) / (high - low), 0.0, 1.0) * maximum


def ema(values: list[float], period: int) -> float | None:
    if not values:
        return None
    alpha = 2.0 / (period + 1.0)
    result = float(values[0])
    for item in values[1:]:
        result = alpha * float(item) + (1.0 - alpha) * result
    return result


def ema_slope(values: list[float], period: int, bars_back: int) -> float:
    if len(values) < period + bars_back + 2:
        return 0.0
    result = pct_change(ema(values[:-bars_back], period), ema(values, period))
    return float(result or 0.0)


def mean(values: Iterable[float]) -> float:
    rows = list(values)
    return sum(rows) / len(rows) if rows else 0.0


def rvol_current_vs_prior(values: list[float], baseline_bars: int = 20) -> float | None:
    if len(values) < baseline_bars + 1:
        return None
    baseline = mean(values[-(baseline_bars + 1):-1])
    return values[-1] / baseline if baseline > 0 else None


def volume_acceleration(values: list[float], recent_n: int, prior_n: int) -> float:
    if len(values) < recent_n + prior_n:
        return 0.0
    recent = mean(values[-recent_n:])
    prior = mean(values[-(recent_n + prior_n):-recent_n])
    return recent / prior if prior > 0 else 0.0


def taker_buy_ratio(quote_volumes: list[float], taker_quote: list[float], n: int) -> float:
    if len(quote_volumes) < n or len(taker_quote) < n:
        return 0.0
    q = sum(quote_volumes[-n:])
    t = sum(taker_quote[-n:])
    return t / q if q > 0 else 0.0


def breakout_state(highs: list[float], closes: list[float], lookback: int) -> str:
    if len(closes) < lookback + 2 or len(highs) < lookback + 2:
        return "UNKNOWN"
    close = closes[-1]
    prior_high = max(highs[-(lookback + 1):-1])
    if close > prior_high:
        return "BOS"
    distance = pct_change(close, prior_high)
    if distance is not None and 0.0 < distance <= 2.0:
        return "NEAR_BOS"
    return "BASE"


def higher_low_state(lows: list[float], window: int = 6) -> bool:
    if len(lows) < window * 2:
        return False
    return min(lows[-window:]) > min(lows[-window * 2:-window])


def freshness_score(ema50_dist: float, ret7: float, change24: float) -> float:
    score = 0.0
    if -12.0 <= ema50_dist <= 5.0:
        score += 9.0
    elif -22.0 <= ema50_dist <= 10.0:
        score += 6.0
    elif -35.0 <= ema50_dist <= 15.0:
        score += 3.0
    if -12.0 <= ret7 <= 10.0:
        score += 7.0
    elif -20.0 <= ret7 <= 20.0:
        score += 4.5
    elif ret7 <= 35.0:
        score += 2.0
    if -8.0 <= change24 <= 6.0:
        score += 4.0
    elif -12.0 <= change24 <= 12.0:
        score += 2.5
    elif change24 <= 18.0:
        score += 1.0
    return min(score, 20.0)


def room_score(room_pct: float) -> float:
    return linear_score(max(0.0, room_pct), 0.0, 20.0, 10.0)


def liquidity_score(quote_volume: float) -> float:
    if quote_volume >= 100_000_000:
        return 5.0
    if quote_volume >= 50_000_000:
        return 4.0
    if quote_volume >= 20_000_000:
        return 3.0
    if quote_volume >= 5_000_000:
        return 2.0
    return 1.0


def btc_regime(ret_1h: float | None, ret_4h: float | None) -> str:
    """Return-only historical analogue of current BTC stress semantics."""
    if ret_1h is None or ret_4h is None:
        return "INSUFFICIENT"
    if ret_1h <= -1.5 or ret_4h <= -3.0:
        return "STRESS"
    if ret_1h <= -0.5 or ret_4h <= -1.5:
        return "WEAK"
    if ret_1h >= 0.5 and ret_4h >= 0.0:
        return "STRONG"
    return "NEUTRAL"


def mover_state(side: str, rank: int, prior_rank: int | None, top_n: int, bootstrap: bool) -> str:
    prefix = "GAINER" if side == "GAINER" else "LOSER"
    if rank > top_n:
        return f"{prefix}_OUTSIDE_TOP_N"
    if prior_rank is None:
        return f"{prefix}_BASELINE" if bootstrap else f"NEW_{prefix}"
    delta = prior_rank - rank
    if delta >= MOVER_ACCEL_RANK_DELTA:
        return f"{prefix}_ACCELERATING"
    if delta <= -MOVER_ACCEL_RANK_DELTA:
        return f"{prefix}_DECELERATING"
    return f"{prefix}_STABLE"


@dataclass
class Series:
    close_time: list[int]
    open_time: list[int]
    open: list[float]
    high: list[float]
    low: list[float]
    close: list[float]
    volume: list[float]
    quote: list[float]
    taker_quote: list[float]

    def end_index(self, as_of_ms: int) -> int:
        return bisect_right(self.close_time, as_of_ms) - 1

    def slice_to(self, as_of_ms: int, count: int | None = None) -> "Series":
        end = self.end_index(as_of_ms)
        if end < 0:
            return Series([], [], [], [], [], [], [], [], [])
        start = 0 if count is None else max(0, end + 1 - count)
        stop = end + 1
        return Series(
            self.close_time[start:stop], self.open_time[start:stop],
            self.open[start:stop], self.high[start:stop], self.low[start:stop],
            self.close[start:stop], self.volume[start:stop], self.quote[start:stop],
            self.taker_quote[start:stop],
        )


def empty_series() -> Series:
    return Series([], [], [], [], [], [], [], [], [])


def _read_parquet_series(root: Path, interval: str, symbol: str) -> Series:
    if pq is None or pa is None:
        raise RuntimeError("PYARROW_REQUIRED")
    directory = root / "market/binance/spot/derived" / interval / symbol
    files = sorted(directory.glob(f"{symbol}-{interval}-*.parquet"))
    if not files:
        return empty_series()
    columns = [
        "open_time_ms", "close_time_ms", "open", "high", "low", "close",
        "volume", "quote_asset_volume", "taker_buy_quote_volume",
    ]
    table = pa.concat_tables([pq.read_table(path, columns=columns) for path in files])
    rows = table.to_pydict()
    order = sorted(range(len(rows["open_time_ms"])), key=lambda i: int(rows["open_time_ms"][i]))

    def vals(name: str, cast=float):
        return [cast(rows[name][i]) for i in order]

    return Series(
        close_time=vals("close_time_ms", int),
        open_time=vals("open_time_ms", int),
        open=vals("open"),
        high=vals("high"),
        low=vals("low"),
        close=vals("close"),
        volume=vals("volume"),
        quote=vals("quote_asset_volume"),
        taker_quote=vals("taker_buy_quote_volume"),
    )


def _load_cohort_contract(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    phase = str(payload.get("phase") or "")
    model = str(payload.get("model") or "")
    symbols = [str(x["symbol"]).upper() for x in payload.get("symbols", [])]
    if "BTCUSDT" not in symbols or len(set(symbols)) != len(symbols):
        raise RuntimeError("COHORT_INVALID")

    if phase == "PHASE_A_TOP10":
        if len(symbols) != 10:
            raise RuntimeError("COHORT_INVALID")
        return {
            "payload": payload,
            "symbols": symbols,
            "universe_scope": "PHASE_A_TOP10",
            "rank_scope": "PHASE_A_ALTS_EXCLUDING_BTC_REFERENCE",
            "fresh_rotation_reconstruction": "CLOSED_BAR_PHASE_A_APPROXIMATION_V1",
            "fresh_rotation_reason": "PHASE_A_HISTORICAL_CLOSED_BAR_RECONSTRUCTION",
            "output_stem": "h3_phase_a",
            "phase_b_40_status": "DEFER_UNTIL_PHASE_A_REPLAY_ANALYSIS",
            "top_n": 10,
        }

    if phase == PHASE_B_SCOPE and model == PHASE_B_COHORT_MODEL:
        if payload.get("status") != "FROZEN" or len(symbols) != 40:
            raise RuntimeError("PHASE_B_COHORT_NOT_FROZEN_40")
        if payload.get("current_pairlist_used") is not False:
            raise RuntimeError("PHASE_B_CURRENT_PAIRLIST_LEAKAGE")
        if payload.get("current_exchangeinfo_used") is not False:
            raise RuntimeError("PHASE_B_CURRENT_EXCHANGEINFO_LEAKAGE")
        return {
            "payload": payload,
            "symbols": symbols,
            "universe_scope": PHASE_B_SCOPE,
            "rank_scope": "PHASE_B_40_ALTS_EXCLUDING_BTC_REFERENCE",
            "fresh_rotation_reconstruction": "CLOSED_BAR_PHASE_B_40_APPROXIMATION_V1",
            "fresh_rotation_reason": "PHASE_B_40_HISTORICAL_CLOSED_BAR_RECONSTRUCTION",
            "output_stem": "h3_phase_b_40",
            "phase_b_40_status": "ACTIVE_FROZEN_40",
            "top_n": 10,
        }

    raise RuntimeError("COHORT_PHASE_MISMATCH")


def _load_cohort(path: Path) -> list[str]:
    """Backward-compatible symbol loader used by existing tests/callers."""
    return list(_load_cohort_contract(path)["symbols"])


def _ret(closes: list[float], bars: int) -> float | None:
    if len(closes) < bars + 1:
        return None
    return pct_change(closes[-(bars + 1)], closes[-1])


def _rank_map(rows: list[dict[str, Any]], field: str, reverse: bool) -> dict[str, int]:
    eligible = [r for r in rows if r.get(field) is not None and r["symbol"] != "BTCUSDT"]
    if reverse:
        eligible.sort(
            key=lambda r: (float(r[field]), float(r.get("quote_volume_24h") or 0.0)),
            reverse=True,
        )
    else:
        eligible.sort(
            key=lambda r: (float(r[field]), -float(r.get("quote_volume_24h") or 0.0))
        )
    return {r["symbol"]: idx for idx, r in enumerate(eligible, 1)}


def _fresh_rotation_candidate(
    symbol: str,
    h1: Series,
    h4: Series,
    d1: Series,
    btc_h4: Series,
    btc_d1: Series,
    change24: float | None,
    quote24: float | None,
    reconstruction_reason: str = "PHASE_A_HISTORICAL_CLOSED_BAR_RECONSTRUCTION",
) -> dict[str, Any]:
    base = {
        "fresh_rotation_eligible": False,
        "fresh_rotation_status": "NOT_QUALIFIED",
        "fresh_rotation_score": None,
        "fresh_rotation_reasons": [],
    }
    if symbol == "BTCUSDT":
        base["fresh_rotation_status"] = "REFERENCE_ASSET_BTC"
        return base
    if change24 is None or quote24 is None:
        base["fresh_rotation_status"] = "INSUFFICIENT_24H"
        return base
    if quote24 < FRESH_MIN_QUOTE_VOLUME_24H:
        base["fresh_rotation_status"] = "LOW_QUOTE_VOLUME"
        return base
    if change24 > 10.0 or change24 < -25.0:
        base["fresh_rotation_status"] = "PREFILTER_REJECT"
        return base
    if (
        len(d1.close) < 55
        or len(h4.close) < 35
        or len(btc_d1.close) < 8
        or len(btc_h4.close) < 7
    ):
        base["fresh_rotation_status"] = "INSUFFICIENT_D1_4H"
        return base

    price = d1.close[-1]
    ema50 = ema(d1.close, 50)
    if ema50 in (None, 0):
        return base
    ema50_dist = pct_change(ema50, price) or 0.0
    ret7 = _ret(d1.close, 7)
    if ret7 is None:
        return base
    prior_30d_high = max(d1.high[-31:-1])
    room = max(0.0, pct_change(price, prior_30d_high) or 0.0)
    if ret7 > 20.0 or ema50_dist > 10.0 or ema50_dist < -35.0:
        base["fresh_rotation_status"] = "D1_4H_REJECT"
        return base

    btc_ret7 = _ret(btc_d1.close, 7)
    coin24_4h = _ret(h4.close, 6)
    btc24_4h = _ret(btc_h4.close, 6)
    if btc_ret7 is None or coin24_4h is None or btc24_4h is None:
        return base
    rs7 = ret7 - btc_ret7
    rs24 = coin24_4h - btc24_4h
    score_rs = (
        linear_score(rs24, -5.0, 10.0, 10.0)
        + linear_score(rs7, -10.0, 20.0, 10.0)
    )

    ema13_4h = ema(h4.close, 13) or 0.0
    ema21_4h = ema(h4.close, 21) or 0.0
    state4 = breakout_state(h4.high, h4.close, 8)
    hl4 = higher_low_state(h4.low)
    score_structure4 = 0.0
    if price > ema13_4h:
        score_structure4 += 4.0
    if ema13_4h > ema21_4h:
        score_structure4 += 4.0
    if ema_slope(h4.close, 13, 4) > 0:
        score_structure4 += 3.0
    if hl4:
        score_structure4 += 3.0
    score_structure4 += 5.0 if state4 == "BOS" else 3.0 if state4 == "NEAR_BOS" else 0.0
    score_structure4 = min(score_structure4, 19.0)
    accel4 = volume_acceleration(h4.quote, 3, 12)
    score_flow4 = linear_score(accel4, 0.8, 2.2, 9.0)

    if len(h1.close) < 40:
        base["fresh_rotation_status"] = "INSUFFICIENT_1H"
        return base

    ema13_1h = ema(h1.close, 13) or 0.0
    ema21_1h = ema(h1.close, 21) or 0.0
    state1 = breakout_state(h1.high, h1.close, 12)
    hl1 = higher_low_state(h1.low)
    score_structure1 = 0.0
    if h1.close[-1] > ema13_1h:
        score_structure1 += 2.0
    if ema13_1h > ema21_1h:
        score_structure1 += 2.0
    if ema_slope(h1.close, 13, 6) > 0:
        score_structure1 += 1.5
    if hl1:
        score_structure1 += 1.5
    score_structure1 += 4.0 if state1 == "BOS" else 2.5 if state1 == "NEAR_BOS" else 0.0
    score_structure = min(25.0, score_structure4 + min(score_structure1, 6.0))

    accel1 = volume_acceleration(h1.quote, 6, 24)
    taker1 = taker_buy_ratio(h1.quote, h1.taker_quote, 6)
    flow_votes = sum(
        (accel1 >= 1.10, accel4 >= 1.05, taker1 >= 0.52, rs24 > 0.0)
    )
    immediate_flow = accel1 >= 1.10 or taker1 >= 0.52
    if flow_votes < 2 or not immediate_flow:
        base["fresh_rotation_status"] = "FLOW_REJECT"
        return base

    score_flow = min(
        20.0,
        score_flow4
        + linear_score(accel1, 0.8, 2.2, 7.0)
        + linear_score(taker1, 0.48, 0.62, 4.0),
    )
    total = min(
        100.0,
        freshness_score(ema50_dist, ret7, change24)
        + score_rs
        + score_structure
        + score_flow
        + room_score(room)
        + liquidity_score(quote24),
    )
    status = (
        "HOT_ROTATION"
        if total >= 78
        else "EARLY_ROTATION"
        if total >= 68
        else "DISCOVERY"
        if total >= 58
        else "LOW_PRIORITY"
    )
    base.update(
        {
            "fresh_rotation_eligible": True,
            "fresh_rotation_status": status,
            "fresh_rotation_score": round(total, 4),
            "fresh_rotation_reasons": [
                reconstruction_reason
            ],
        }
    )
    return base


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def reconstruct(
    root: Path,
    cohort_path: Path,
    output: Path,
    start_ms: int | None = None,
    end_ms: int | None = None,
) -> dict[str, Any]:
    if pa is None or pq is None:
        raise RuntimeError("PYARROW_REQUIRED")

    cohort_contract = _load_cohort_contract(cohort_path)
    cohort_payload = cohort_contract["payload"]
    symbols = list(cohort_contract["symbols"])
    universe_scope = str(cohort_contract["universe_scope"])
    rank_scope = str(cohort_contract["rank_scope"])
    fresh_reconstruction = str(cohort_contract["fresh_rotation_reconstruction"])
    fresh_reason = str(cohort_contract["fresh_rotation_reason"])
    output_stem = str(cohort_contract["output_stem"])
    top_n = int(cohort_contract["top_n"])
    frames: dict[str, dict[str, Series]] = {}
    for symbol in symbols:
        frames[symbol] = {
            tf: _read_parquet_series(root, tf, symbol)
            for tf in ("1h", "4h", "1d")
        }
        if not frames[symbol]["1h"].close_time:
            raise RuntimeError(f"H3_SOURCE_MISSING:{symbol}:1h")

    btc = frames["BTCUSDT"]
    timeline = [
        t
        for t in btc["1h"].close_time
        if (start_ms is None or t >= start_ms)
        and (end_ms is None or t <= end_ms)
    ]
    first_last = {
        s: (
            frames[s]["1h"].close_time[0],
            frames[s]["1h"].close_time[-1],
        )
        for s in symbols
    }
    prior_ranks: dict[str, dict[str, int]] = {
        f"g_{w}": {} for w in RANK_WINDOWS
    } | {
        f"l_{w}": {} for w in RANK_WINDOWS
    }
    output_rows: dict[int, list[dict[str, Any]]] = defaultdict(list)
    snapshots = 0

    for snapshot_ms in timeline:
        btc1 = btc["1h"].slice_to(snapshot_ms, 80)
        btc4 = btc["4h"].slice_to(snapshot_ms, 100)
        btcd = btc["1d"].slice_to(snapshot_ms, 70)
        btc_r1 = _ret(btc1.close, 1)
        btc_r4 = _ret(btc1.close, 4)
        btc_r24 = _ret(btc1.close, 24)
        regime = btc_regime(btc_r1, btc_r4)

        rows: list[dict[str, Any]] = []
        for symbol in symbols:
            full1 = frames[symbol]["1h"]
            first_t, last_t = first_last[symbol]
            existed = first_t <= snapshot_ms <= last_t
            h1 = full1.slice_to(snapshot_ms, 140)
            h4_cutoff = frames[symbol]["4h"].slice_to(snapshot_ms, 100)
            d1_cutoff = frames[symbol]["1d"].slice_to(snapshot_ms, 70)
            market_available = bool(
                h1.close_time and h1.close_time[-1] == snapshot_ms
            )
            r1 = _ret(h1.close, 1) if market_available else None
            r4 = _ret(h1.close, 4) if market_available else None
            r24 = _ret(h1.close, 24) if market_available else None
            quote24 = sum(h1.quote[-24:]) if len(h1.quote) >= 24 else None
            rv = rvol_current_vs_prior(h1.quote, 20) if market_available else None
            row = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "universe_scope": universe_scope,
                "full_market_parity": FULL_MARKET_PARITY,
                "snapshot_at_ms": snapshot_ms,
                "snapshot_at": iso_ms(snapshot_ms),
                "symbol": symbol,
                "symbol_existed": existed,
                "market_data_available": market_available,
                "source_1h_close_time_ms": (
                    h1.close_time[-1] if h1.close_time else None
                ),
                "source_4h_close_time_ms": (
                    h4_cutoff.close_time[-1] if h4_cutoff.close_time else None
                ),
                "source_1d_close_time_ms": (
                    d1_cutoff.close_time[-1] if d1_cutoff.close_time else None
                ),
                "return_1h_pct": r1,
                "return_4h_pct": r4,
                "return_24h_pct": r24,
                "quote_volume_1h": (
                    h1.quote[-1] if market_available else None
                ),
                "quote_volume_24h": quote24,
                "rvol_1h_vs_prior20": rv,
                "btc_return_1h_pct": btc_r1,
                "btc_return_4h_pct": btc_r4,
                "btc_return_24h_pct": btc_r24,
                "btc_regime": regime,
                "btc_regime_model": "H3_RETURN_ONLY_V1",
                "relative_strength_1h_pp": (
                    r1 - btc_r1
                    if r1 is not None and btc_r1 is not None
                    else None
                ),
                "relative_strength_4h_pp": (
                    r4 - btc_r4
                    if r4 is not None and btc_r4 is not None
                    else None
                ),
                "relative_strength_24h_pp": (
                    r24 - btc_r24
                    if r24 is not None and btc_r24 is not None
                    else None
                ),
                "usdt_d_state": "NOT_AVAILABLE",
                "usdt_d_available": False,
                "usdt_d_gate_applied": False,
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
                "ready_mutation": False,
                "paper_mutation": False,
                "telegram_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
            }
            rows.append(row)

        active = [r for r in rows if r["market_data_available"]]
        alts = [r for r in active if r["symbol"] != "BTCUSDT"]

        for window in RANK_WINDOWS:
            field = f"return_{window}_pct"
            g = _rank_map(active, field, True)
            l = _rank_map(active, field, False)
            prev_g = prior_ranks[f"g_{window}"]
            prev_l = prior_ranks[f"l_{window}"]
            for row in rows:
                symbol = row["symbol"]
                gr = g.get(symbol)
                lr = l.get(symbol)
                pgr = prev_g.get(symbol)
                plr = prev_l.get(symbol)
                row[f"gainer_rank_{window}"] = gr
                row[f"loser_rank_{window}"] = lr
                row[f"prior_gainer_rank_{window}"] = pgr
                row[f"prior_loser_rank_{window}"] = plr
                row[f"gainer_rank_delta_{window}"] = (
                    pgr - gr if pgr is not None and gr is not None else None
                )
                row[f"loser_rank_delta_{window}"] = (
                    plr - lr if plr is not None and lr is not None else None
                )
                row[f"gainer_state_{window}"] = (
                    mover_state(
                        "GAINER",
                        gr,
                        pgr,
                        min(20, len(g)),
                        not bool(prev_g),
                    )
                    if gr is not None
                    else "REFERENCE_OR_UNAVAILABLE"
                )
                row[f"loser_state_{window}"] = (
                    mover_state(
                        "LOSER",
                        lr,
                        plr,
                        min(20, len(l)),
                        not bool(prev_l),
                    )
                    if lr is not None
                    else "REFERENCE_OR_UNAVAILABLE"
                )
            prior_ranks[f"g_{window}"] = g
            prior_ranks[f"l_{window}"] = l

        breadth_universe = len(alts)
        for window in RANK_WINDOWS:
            vals = [
                r[f"return_{window}_pct"]
                for r in alts
                if r.get(f"return_{window}_pct") is not None
            ]
            positive = sum(1 for v in vals if float(v) > 0)
            above_btc = sum(
                1
                for r in alts
                if r.get(f"relative_strength_{window}_pp") is not None
                and float(r[f"relative_strength_{window}_pp"]) > 0
            )
            for row in rows:
                row[f"breadth_positive_{window}_count"] = positive
                row[f"breadth_positive_{window}_pct"] = (
                    positive / len(vals) * 100.0 if vals else None
                )
                row[f"breadth_above_btc_{window}_count"] = above_btc
                row[f"breadth_above_btc_{window}_pct"] = (
                    above_btc / len(vals) * 100.0 if vals else None
                )
        for row in rows:
            if universe_scope == "PHASE_A_TOP10":
                row["breadth_phase_a_alt_count"] = breadth_universe
            else:
                row["breadth_universe_alt_count"] = breadth_universe
                row["breadth_phase_b_alt_count"] = breadth_universe

        fresh_rows: list[tuple[str, float]] = []
        for row in rows:
            symbol = row["symbol"]
            h1 = frames[symbol]["1h"].slice_to(snapshot_ms, 140)
            h4 = frames[symbol]["4h"].slice_to(snapshot_ms, 100)
            d1 = frames[symbol]["1d"].slice_to(snapshot_ms, 70)
            fr = _fresh_rotation_candidate(
                symbol,
                h1,
                h4,
                d1,
                btc4,
                btcd,
                row.get("return_24h_pct"),
                row.get("quote_volume_24h"),
                fresh_reason,
            )
            row.update(fr)
            if (
                fr["fresh_rotation_eligible"]
                and fr["fresh_rotation_score"] is not None
            ):
                fresh_rows.append(
                    (symbol, float(fr["fresh_rotation_score"]))
                )
        fresh_rows.sort(key=lambda x: x[1], reverse=True)
        fr_rank = {
            s: i for i, (s, _) in enumerate(fresh_rows, 1)
        }
        for row in rows:
            rank = fr_rank.get(row["symbol"])
            if universe_scope == "PHASE_A_TOP10":
                row["fresh_rotation_rank_phase_a"] = rank
                row["fresh_rotation_top10_phase_a"] = row["symbol"] in fr_rank
            else:
                row["fresh_rotation_rank_universe"] = rank
                row["fresh_rotation_top10_universe"] = rank is not None and rank <= top_n
                row["fresh_rotation_rank_phase_b"] = rank
                row["fresh_rotation_top10_phase_b"] = rank is not None and rank <= top_n
            row["fresh_rotation_reconstruction"] = fresh_reconstruction
            row["fresh_rotation_full_market_parity"] = False
            year = datetime.fromtimestamp(
                snapshot_ms / 1000.0, tz=UTC
            ).year
            output_rows[year].append(row)
        snapshots += 1

    output.mkdir(parents=True, exist_ok=True)
    artifacts: list[dict[str, Any]] = []
    total_rows = 0
    for year, rows in sorted(output_rows.items()):
        path = output / f"{output_stem}_{year}.parquet"
        table = pa.Table.from_pylist(rows)
        pq.write_table(table, path, compression="zstd")
        total_rows += len(rows)
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        artifacts.append(
            {
                "year": year,
                "path": str(path),
                "rows": len(rows),
                "sha256": sha,
                "bytes": path.stat().st_size,
            }
        )

    manifest = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "created_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "status": "PASS" if snapshots else "NO_SNAPSHOTS",
        "phase": universe_scope,
        "symbols": symbols,
        "symbol_count": len(symbols),
        "snapshot_count": snapshots,
        "row_count": total_rows,
        "timeline_start": iso_ms(timeline[0]) if timeline else None,
        "timeline_end": iso_ms(timeline[-1]) if timeline else None,
        "source": "H2_3_DERIVED_PARQUET_ONLY",
        "source_intervals": ["1h", "4h", "1d"],
        "current_pairlist_used": False,
        "usdt_d_policy": "NOT_AVAILABLE_NON_BLOCKING",
        "rank_scope": rank_scope,
        "fresh_rotation_reconstruction": fresh_reconstruction,
        "full_market_parity": False,
        "phase_b_40_status": cohort_contract["phase_b_40_status"],
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "artifacts": artifacts,
    }
    if universe_scope == PHASE_B_SCOPE:
        manifest.update(
            {
                "cohort_model": cohort_payload.get("model"),
                "cohort_status": cohort_payload.get("status"),
                "cohort_symbol_digest_sha256": cohort_payload.get("symbol_digest_sha256"),
                "current_exchangeinfo_used": False,
            }
        )
    _atomic_json(output / "manifest.json", manifest)
    return manifest


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="H3 Historical Universe Reconstruction Phase A"
    )
    p.add_argument("--root", default=str(DEFAULT_ROOT))
    p.add_argument("--cohort", default=str(DEFAULT_COHORT))
    p.add_argument("--output", default=str(DEFAULT_OUTPUT))
    p.add_argument("--start-ms", type=int)
    p.add_argument("--end-ms", type=int)
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    if args.dry_run:
        contract = _load_cohort_contract(Path(args.cohort))
        symbols = list(contract["symbols"])
        print(
            json.dumps(
                {
                    "model": MODEL,
                    "status": "DRY_RUN_PASS",
                    "symbols": symbols,
                    "universe_scope": contract["universe_scope"],
                    "rank_scope": contract["rank_scope"],
                    "fresh_rotation_reconstruction": contract["fresh_rotation_reconstruction"],
                    "root": args.root,
                    "output": args.output,
                    "current_pairlist_used": False,
                    "decision_authority": DECISION_AUTHORITY,
                },
                indent=2,
            )
        )
        return 0
    result = reconstruct(
        Path(args.root),
        Path(args.cohort),
        Path(args.output),
        args.start_ms,
        args.end_ms,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result.get("status") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
