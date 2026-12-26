"""Shared Indie-faithful MTF 3-Tier plugin logic.

Ported 1:1 from /root/strategy/MTF-3-Tier-Trend-v2.md and
/root/strategy/MTF-3-Tier-Cascade.md (the Cascade file contains the
"Trend-Rider v2 (Wide Trail + Impulse)" code). Context bars are read on the
CLOSED [1] candle relative to the execution bar decision time (0% repaint).
Execution indicators use the CLOSED execution bar [0].
"""
from __future__ import annotations

import math
from typing import Any, Mapping

import numpy as np

from base_strategy import BaseStrategy, EntrySignal, ExitSignal
from indicators import (
    atr,
    ema,
    pivot_low_series,
    rolling_max,
    rsi,
    safe_div,
    sma,
)

EXEC_TIMEFRAME_NEEDED = ("15m", "1h")

# Verified TakeProfit parity execution model (see backtest/reports/parity_robust_mtf_cascade.md):
# - contexts: 15m bar open T-15m, 1H bar open T-1h (last closed context at bar T open)
# - fill at open of bar T (same-bar open) for entries and exits
# - TakeProfit Var state resets each bar -> no stop/trailing/cooldown
# - exit only on context break
PARITY_MODE = True


def _arr(frame, column: str) -> np.ndarray:
    return np.asarray(frame[column].to_numpy(), dtype=float)


def _open_ms(frame) -> np.ndarray:
    return (frame["open_time"].astype("int64") // 1_000_000).to_numpy(dtype=np.int64)


def _close_ms(frame) -> np.ndarray:
    return (frame["close_time"].astype("int64") // 1_000_000).to_numpy(dtype=np.int64)


class MTFStrategyBase(BaseStrategy):
    MODE = "trend_v2_file"
    DEFAULT_PARAMS: dict[str, Any] = {
        "snr_period": 10,
        "vol_pump_mult": 2.2,
        "atr_sl_mult": 1.6,
        "max_sl_pct": 2.0,
        "min_sl_pct": 0.4,
        "cooldown": 2,
    }

    def __init__(self, strategy_id: str, config: Mapping[str, Any]):
        super().__init__(strategy_id, config)
        self.params = {**self.DEFAULT_PARAMS, **dict(config.get("params") or {})}
        self.timeframe = str(config["timeframe"])

    # ------------------------------------------------------------------ data
    def prepare_symbol(
        self,
        symbol: str,
        frames: Mapping[str, Any],
        tick_size: float | None,
    ) -> dict[str, Any]:
        exec_frame = frames[self.timeframe]
        if exec_frame is None or len(exec_frame) == 0:
            return {}
        h = _arr(exec_frame, "high")
        l = _arr(exec_frame, "low")
        c = _arr(exec_frame, "close")
        o = _arr(exec_frame, "open")
        v = _arr(exec_frame, "volume")
        bundle: dict[str, Any] = {
            "symbol": symbol,
            "timeframe": self.timeframe,
            "tick_size": float(tick_size) if tick_size else None,
            "exec": {
                "open_time_ms": _open_ms(exec_frame),
                "close_time_ms": _close_ms(exec_frame),
                "open": o,
                "high": h,
                "low": l,
                "close": c,
                "volume": v,
                "atr": atr(h, l, c, 14),
                "ema9": ema(c, 9),
                "ema21": ema(c, 21),
                "ema50": ema(c, 50),
                "rsi": rsi(c, 14),
                "vol_sma": sma(v, 20),
                "dc_high20": rolling_max(h, 20),
            },
            "ctx": {},
        }
        snr = int(self.params.get("snr_period", 10))
        for tf in ("15m", "1h"):
            frame = frames.get(tf)
            if frame is None or len(frame) == 0:
                bundle["ctx"][tf] = None
                continue
            close = _arr(frame, "close")
            low = _arr(frame, "low")
            entry: dict[str, Any] = {
                "open_time_ms": _open_ms(frame),
                "close": close,
                "ema21": ema(close, 21),
                "ema50": ema(close, 50),
            }
            if tf == "15m":
                entry["s1"] = pivot_low_series(low, snr, bundle["tick_size"])
            bundle["ctx"][tf] = entry
        return bundle

    def _bar_context(self, bundle: Mapping[str, Any], i: int) -> dict[str, Any]:
        ex = bundle["exec"]
        decision_ms = int(ex["close_time_ms"][i]) + 1
        ctx: dict[str, Any] = {
            "bar_index": i,
            "open_time_ms": int(ex["open_time_ms"][i]),
            "close_time_ms": int(ex["close_time_ms"][i]),
            "open": float(ex["open"][i]),
            "high": float(ex["high"][i]),
            "low": float(ex["low"][i]),
            "close": float(ex["close"][i]),
            "volume": float(ex["volume"][i]),
            "atr": float(ex["atr"][i]),
            "ema9": float(ex["ema9"][i]),
            "ema21": float(ex["ema21"][i]),
            "ema21_prev": float(ex["ema21"][i - 1]) if i >= 1 else float("nan"),
            "ema50": float(ex["ema50"][i]),
            "rsi": float(ex["rsi"][i]),
            "vol_sma": float(ex["vol_sma"][i]),
            "dc_high_prev": float(ex["dc_high20"][i - 1]) if i >= 1 else float("nan"),
            "dc_high_prev2": float(ex["dc_high20"][i - 2]) if i >= 2 else float("nan"),
        }
        # CLOSED [1] context bar relative to the decision boundary.
        for tf in ("15m", "1h"):
            entry = (bundle.get("ctx") or {}).get(tf)
            if not entry:
                ctx[tf] = None
                if tf == "15m":
                    ctx.update({
                        "bull_15m": None,
                        "early_15m": None,
                        "broken_ema50": None,
                        "s1_15": float("nan"),
                        "ema21_15": float("nan"),
                        "ema50_15": float("nan"),
                    })
                else:
                    ctx["bull_1h"] = None
                continue
            if PARITY_MODE:
                # Last closed context bar at execution bar open T:
                # 15m = open T-15m, 1H = open T-1h.
                ref = int(np.searchsorted(
                    entry["open_time_ms"], int(ex["open_time_ms"][i]), side="left"
                )) - 1
            else:
                j = int(np.searchsorted(entry["open_time_ms"], decision_ms, side="left")) - 1
                ref = j - 1
            if ref < 0 or ref >= len(entry["close"]):
                if tf == "15m":
                    ctx.update({
                        "bull_15m": None,
                        "early_15m": None,
                        "broken_ema50": None,
                        "s1_15": float("nan"),
                        "ema21_15": float("nan"),
                        "ema50_15": float("nan"),
                    })
                else:
                    ctx["bull_1h"] = None
                continue
            c_ctx = float(entry["close"][ref])
            e21 = float(entry["ema21"][ref])
            e50 = float(entry["ema50"][ref])
            if tf == "15m":
                if not (math.isfinite(c_ctx) and math.isfinite(e21) and math.isfinite(e50)):
                    ctx.update({
                        "bull_15m": None,
                        "early_15m": None,
                        "broken_ema50": None,
                        "s1_15": float("nan"),
                        "ema21_15": float("nan"),
                        "ema50_15": float("nan"),
                    })
                else:
                    ctx["bull_15m"] = 1.0 if (c_ctx > e21 and e21 > e50) else 0.0
                    ctx["early_15m"] = 1.0 if c_ctx > e21 else 0.0
                    ctx["broken_ema50"] = 1.0 if c_ctx < e50 else 0.0
                    ctx["s1_15"] = float(entry["s1"][ref])
                    ctx["ema21_15"] = e21
                    ctx["ema50_15"] = e50
            else:
                if not (math.isfinite(c_ctx) and math.isfinite(e21) and math.isfinite(e50)):
                    ctx["bull_1h"] = None
                elif c_ctx > e21 and c_ctx > e50:
                    ctx["bull_1h"] = 1.0
                elif c_ctx > e21:
                    ctx["bull_1h"] = 0.5
                else:
                    ctx["bull_1h"] = 0.0
        return ctx

    # ----------------------------------------------------------------- entry
    def evaluate_entry(
        self,
        symbol: str,
        bundle: Mapping[str, Any],
        state: dict[str, Any],
    ) -> EntrySignal | None:
        if not bundle:
            return None
        p = self.params
        sym_state = state.setdefault(symbol, {})
        if not PARITY_MODE:
            cool = int(sym_state.get("cooldown") or 0)
            if cool > 0:
                sym_state["cooldown"] = cool - 1
                return None
        ex = bundle["exec"]
        i = int(bundle["next_bar_index"])
        if i < 2:
            return None
        c = self._bar_context(bundle, i)
        needed = (
            c["atr"], c["ema9"], c["ema21"], c["ema21_prev"], c["ema50"],
            c["rsi"], c["vol_sma"], c["dc_high_prev"], c["dc_high_prev2"],
        )
        if not all(math.isfinite(x) for x in needed):
            return None
        if c["bull_1h"] is None or c["bull_15m"] is None or c["early_15m"] is None:
            return None
        bull_1h = float(c["bull_1h"])
        bull_15 = float(c["bull_15m"])
        early_15 = float(c["early_15m"])
        s1_15 = float(c["s1_15"])
        o, h, l, cl = c["open"], c["high"], c["low"], c["close"]
        ema9, ema21, ema21_prev, ema50 = c["ema9"], c["ema21"], c["ema21_prev"], c["ema50"]
        rsi_v, vol_sma = c["rsi"], c["vol_sma"]
        dc1, dc2 = c["dc_high_prev"], c["dc_high_prev2"]

        # JALUR A: Trend Pullback
        htf_aligned = (bull_1h == 1.0) and (bull_15 == 1.0)
        touched_ema = (l <= ema21) or (self._prev_low(ex, i) <= ema21_prev)
        bull_reclaim = (cl > ema9) and (cl > ema21) and (cl > o)
        ltf_trend = (ema21 > ema50) and (45.0 <= rsi_v <= 66.0)
        pullback_entry = htf_aligned and ltf_trend and touched_ema and bull_reclaim

        # JALUR B: Impulse Volume Breakout
        c_range = h - l
        c_body = cl - o
        strong_candle = (c_range > 0.0) and (c_body > 0.0) and (
            safe_div(c_body, c_range, 0.0) >= 0.55
        )
        vol_spike = c["volume"] >= (vol_sma * float(p["vol_pump_mult"]))
        breakout_20 = (cl > dc1) and (self._prev_close(ex, i) <= dc2)
        impulse_entry = (
            (bull_1h >= 0.5)
            and (early_15 == 1.0)
            and breakout_20
            and vol_spike
            and strong_candle
        )

        if not (pullback_entry or impulse_entry):
            return None

        entry = cl
        atr_stop = entry - float(p["atr_sl_mult"]) * c["atr"]
        raw_sl = atr_stop
        if math.isfinite(s1_15) and s1_15 < entry and not impulse_entry:
            raw_sl = max(atr_stop, s1_15 - 0.2 * c["atr"])
        stop = max(raw_sl, entry * (1.0 - float(p["max_sl_pct"]) / 100.0))
        risk_dist = entry - stop
        sl_pct = safe_div(risk_dist, entry, 0.0) * 100.0
        if not (sl_pct >= float(p["min_sl_pct"]) and risk_dist > 0.0):
            return None
        reason = []
        if pullback_entry:
            reason.append("PULLBACK")
        if impulse_entry:
            reason.append("IMPULSE_BREAKOUT")
        # Parity fills at the open of bar T (sizing/stop still reference close T).
        fill = float(c["open"]) if PARITY_MODE else float(entry)
        return EntrySignal(
            entry_price=fill,
            stop_price=float(stop),
            risk_pct=float(sl_pct),
            reason="+".join(reason),
        )

    @staticmethod
    def _prev_low(ex: Mapping[str, Any], i: int) -> float:
        return float(ex["low"][i - 1]) if i >= 1 else float("nan")

    @staticmethod
    def _prev_close(ex: Mapping[str, Any], i: int) -> float:
        return float(ex["close"][i - 1]) if i >= 1 else float("nan")

    # ------------------------------------------------------------------ exit
    def evaluate_exit(
        self,
        symbol: str,
        position: dict[str, Any],
        bundle: Mapping[str, Any],
        state: dict[str, Any],
    ) -> ExitSignal | None:
        p = self.params
        ex = bundle["exec"]
        i = int(bundle["next_bar_index"])
        c = self._bar_context(bundle, i)
        if PARITY_MODE:
            # TakeProfit parity: Var state resets each bar -> stop/trailing/cooldown
            # inactive. Exit only on context break, filled at open of bar T.
            reason = None
            if self.MODE == "trend_v2_file":
                if c["early_15m"] is not None and c["early_15m"] == 0.0:
                    reason = "CTX15_EARLY_EMA21_BREAK"
            else:
                if c["broken_ema50"] is not None and c["broken_ema50"] == 1.0:
                    reason = "CTX15_BROKEN_EMA50"
            if reason is None:
                return None
            fill = float(c["open"])
            if not math.isfinite(fill) or fill <= 0:
                return None
            return ExitSignal(exit_price=fill, reason=reason)
        entry_px = float(position["entry_price"])
        stop = float(position["stop_price"])
        r_unit = float(position["init_risk"])
        highest = max(float(position.get("highest_price") or 0.0), c["high"])
        position["highest_price"] = highest
        gain_r = safe_div(highest - entry_px, r_unit, 0.0)

        if gain_r >= 1.5:
            lock_sl = entry_px + 0.8 * r_unit
            if lock_sl > stop:
                stop = lock_sl

        if self.MODE == "trend_v2_file":
            if gain_r >= 2.2 and math.isfinite(c["ema21_15"]):
                trail_sl = c["ema21_15"] - 0.2 * c["atr"]
                if trail_sl > stop:
                    stop = trail_sl
        else:
            if gain_r >= 2.5:
                chandelier = highest - float(p.get("trail_atr_mult", 2.4)) * c["atr"]
                struct_trail = chandelier
                if math.isfinite(c["ema50_15"]):
                    struct_trail = min(chandelier, c["ema50_15"])
                if struct_trail > stop:
                    stop = struct_trail
            if gain_r >= 4.5 and math.isfinite(c["ema21_15"]):
                tight = c["ema21_15"] - 0.3 * c["atr"]
                if tight > stop:
                    stop = tight

        position["stop_price"] = float(stop)

        reason = None
        fill = None
        if math.isfinite(c["atr"]) and math.isfinite(stop) and c["low"] <= stop:
            fill = stop if c["open"] >= stop else c["open"]
            reason = "STOP_OR_TRAIL"
        elif self.MODE == "trend_v2_file":
            if c["early_15m"] is not None and c["early_15m"] == 0.0:
                fill = c["close"]
                reason = "CTX15_EARLY_EMA21_BREAK"
        else:
            if c["broken_ema50"] is not None and c["broken_ema50"] == 1.0:
                fill = c["close"]
                reason = "CTX15_BROKEN_EMA50"

        if reason is None:
            return None
        if fill is None or not math.isfinite(fill) or fill <= 0:
            return None
        state.setdefault(symbol, {})["cooldown"] = int(p.get("cooldown", 2))
        return ExitSignal(exit_price=float(fill), reason=reason)
