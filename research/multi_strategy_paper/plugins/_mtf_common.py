"""Shared MTF 3-Tier plugin logic (realistic next-open / T+1 execution).

Ported from /root/strategy/MTF-3-Tier-Trend-v2.md and
/root/strategy/MTF-3-Tier-Cascade.md.

Execution model (T+1, no look-ahead):
- Signal uses the CLOSED execution bar i and the last closed 15m/1h context bars.
- Entry fills at the OPEN of bar i+1 (pending entry kept in plugin state).
- Stop loss and trailing stop are active. Trailing changes made from bar i data
  apply from bar i+1 onward.
- Context-break exits (close-based) fill at the OPEN of the next bar.
- Cooldown counts execution bars after an exit.
- Entry-bar stop is checked on the bar after entry (bar low vs stop).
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

TF_MS = {"15m": 900_000, "30m": 1_800_000, "45m": 2_700_000, "1h": 3_600_000, "4h": 14_400_000}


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
        # Optional filters (defaults keep the original strategy rules).
        "exit_ctx": "",        # "" -> mode default (trend_v2: 15m_ema21, cascade: 15m_ema50)
        "entry_filter": "both",  # both | pullback | impulse
        "regime_ema": 0,       # >0: require exec close > EMA(N) of exec TF
    }

    def __init__(self, strategy_id: str, config: Mapping[str, Any]):
        super().__init__(strategy_id, config)
        self.params = {**self.DEFAULT_PARAMS, **dict(config.get("params") or {})}
        self.timeframe = str(config["timeframe"])
        self.tf_ms = TF_MS[self.timeframe]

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
                "ema_reg": ema(c, int(self.params.get("regime_ema", 0)))
                if int(self.params.get("regime_ema", 0)) > 0 else np.zeros(len(c)),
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
            "ema_reg": float(ex["ema_reg"][i]),
            "rsi": float(ex["rsi"][i]),
            "vol_sma": float(ex["vol_sma"][i]),
            "dc_high_prev": float(ex["dc_high20"][i - 1]) if i >= 1 else float("nan"),
            "dc_high_prev2": float(ex["dc_high20"][i - 2]) if i >= 2 else float("nan"),
        }
        # last CLOSED context bar at the close of execution bar i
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
            ref = int(np.searchsorted(entry["open_time_ms"], decision_ms, side="left")) - 1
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
                ctx["close_1h"] = c_ctx
                ctx["ema21_1h"] = e21
                ctx["ema50_1h"] = e50
                if not (math.isfinite(c_ctx) and math.isfinite(e21) and math.isfinite(e50)):
                    ctx["bull_1h"] = None
                elif c_ctx > e21 and c_ctx > e50:
                    ctx["bull_1h"] = 1.0
                elif c_ctx > e21:
                    ctx["bull_1h"] = 0.5
                else:
                    ctx["bull_1h"] = 0.0
        return ctx

    # ----------------------------------------------------------------- state
    def _sym_state(self, state: dict[str, Any], symbol: str) -> dict[str, Any]:
        sym = state.setdefault(symbol, {})
        for key, value in (
            ("cooldown", 0),
            ("pending_entry", None),
            ("pending_exit", None),
            ("entry_bar_open_time", None),
            ("entry_bar_low", None),
        ):
            if key not in sym:
                sym[key] = value
        return sym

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
        ex = bundle["exec"]
        ot = ex["open_time_ms"]
        i = int(bundle.get("next_bar_index", -1))
        if i < 0:
            return None
        sym = self._sym_state(state, symbol)

        # 1. Execute a pending entry (signal from the previous closed bar) at this open.
        pe = sym.get("pending_entry")
        if isinstance(pe, Mapping):
            sym["pending_entry"] = None
            if int(pe.get("signal_bar_open_time", -1)) == int(ot[i]) - self.tf_ms:
                entry = float(ex["open"][i])
                stop = float(pe["stop"])
                if math.isfinite(entry) and entry > 0.0 and entry > stop:
                    dist = (entry - stop) / entry * 100.0
                    if dist >= float(p["min_sl_pct"]):
                        sym["entry_bar_open_time"] = int(ot[i])
                        sym["entry_bar_low"] = float(ex["low"][i])
                        return EntrySignal(
                            entry_price=entry,
                            stop_price=stop,
                            risk_pct=float(dist),
                            reason=str(pe["reason"]),
                        )
            return None

        # 2. Flat bar: cooldown, then look for a new signal on the closed bar.
        cool = int(sym.get("cooldown") or 0)
        if cool > 0:
            sym["cooldown"] = cool - 1
            return None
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

        entry_filter = str(p.get("entry_filter") or "both")
        if entry_filter == "pullback":
            impulse_entry = False
        elif entry_filter == "impulse":
            pullback_entry = False
        if not (pullback_entry or impulse_entry):
            return None
        regime_len = int(p.get("regime_ema", 0) or 0)
        if regime_len > 0:
            if not (math.isfinite(c["ema_reg"]) and cl > c["ema_reg"]):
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
        # Signal on the closed bar; entry fills at the next bar open.
        sym["pending_entry"] = {
            "signal_bar_open_time": int(ot[i]),
            "stop": float(stop),
            "reason": "+".join(reason),
        }
        return None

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
        ot = ex["open_time_ms"]
        o, h, l, c = ex["open"], ex["high"], ex["low"], ex["close"]
        i = int(bundle.get("next_bar_index", -1))
        if i < 0:
            return None
        sym = self._sym_state(state, symbol)

        # 1. Execute a pending exit (close-based signal from the previous bar) at this open.
        px = sym.get("pending_exit")
        if isinstance(px, Mapping):
            sym["pending_exit"] = None
            if int(px.get("signal_bar_open_time", -1)) == int(ot[i]) - self.tf_ms:
                self._after_exit(sym)
                return ExitSignal(exit_price=float(o[i]), reason=str(px["reason"]))

        stop = float(position.get("stop_price") or 0.0)
        if not (math.isfinite(stop) and stop > 0.0):
            return None

        # 2. Entry-bar stop: the entry bar low was already closed last cycle.
        entry_bar_t = sym.get("entry_bar_open_time")
        if entry_bar_t is not None and int(ot[i]) == int(entry_bar_t) + self.tf_ms:
            low_entry = sym.get("entry_bar_low")
            sym["entry_bar_open_time"] = None
            if low_entry is not None and float(low_entry) <= stop:
                self._after_exit(sym)
                return ExitSignal(exit_price=stop, reason="STOP_OR_TRAIL")

        # 3. Active stop for this bar: gap at open, or intrabar at stop price.
        if float(o[i]) <= stop:
            self._after_exit(sym)
            return ExitSignal(exit_price=float(o[i]), reason="STOP_OR_TRAIL")
        if float(l[i]) <= stop:
            self._after_exit(sym)
            return ExitSignal(exit_price=stop, reason="STOP_OR_TRAIL")

        # 4. Trail update from this bar for the next bar (never checked on this bar).
        ctx = self._bar_context(bundle, i)
        entry_px = float(position["entry_price"])
        r_unit = float(position["init_risk"])
        highest = max(float(position.get("highest_price") or 0.0), ctx["high"])
        position["highest_price"] = highest
        gain_r = safe_div(highest - entry_px, r_unit, 0.0)

        if gain_r >= 1.5:
            lock_sl = entry_px + 0.8 * r_unit
            if lock_sl > stop:
                stop = lock_sl

        if self.MODE == "trend_v2_file":
            if gain_r >= 2.2 and math.isfinite(ctx["ema21_15"]):
                trail_sl = ctx["ema21_15"] - 0.2 * ctx["atr"]
                if trail_sl > stop:
                    stop = trail_sl
        else:
            if gain_r >= 2.5:
                chandelier = highest - float(p.get("trail_atr_mult", 2.4)) * ctx["atr"]
                struct_trail = chandelier
                if math.isfinite(ctx["ema50_15"]):
                    struct_trail = min(chandelier, ctx["ema50_15"])
                if struct_trail > stop:
                    stop = struct_trail
            if gain_r >= 4.5 and math.isfinite(ctx["ema21_15"]):
                tight = ctx["ema21_15"] - 0.3 * ctx["atr"]
                if tight > stop:
                    stop = tight

        position["stop_price"] = float(stop)

        # 5. Close-based context break -> queued, filled at the next open.
        exit_ctx = str(p.get("exit_ctx") or ("15m_ema21" if self.MODE == "trend_v2_file" else "15m_ema50"))
        reason = None
        if exit_ctx == "15m_ema21":
            if ctx["early_15m"] is not None and ctx["early_15m"] == 0.0:
                reason = "CTX15_EMA21_BREAK"
        elif exit_ctx == "15m_ema50":
            if ctx["broken_ema50"] is not None and ctx["broken_ema50"] == 1.0:
                reason = "CTX15_EMA50_BREAK"
        elif exit_ctx == "1h_ema21":
            if ctx["bull_1h"] is not None and ctx["bull_1h"] == 0.0:
                reason = "CTX1H_EMA21_BREAK"
        elif exit_ctx == "1h_ema50":
            if (ctx["bull_1h"] is not None and math.isfinite(ctx.get("close_1h", float("nan")))
                    and math.isfinite(ctx.get("ema50_1h", float("nan")))
                    and ctx["close_1h"] < ctx["ema50_1h"]):
                reason = "CTX1H_EMA50_BREAK"
        if reason is not None:
            sym["pending_exit"] = {
                "signal_bar_open_time": int(ot[i]),
                "reason": reason,
            }
        return None

    def _after_exit(self, sym: dict[str, Any]) -> None:
        sym["cooldown"] = int(self.params.get("cooldown", 2))
        sym["pending_exit"] = None
        sym["entry_bar_open_time"] = None
