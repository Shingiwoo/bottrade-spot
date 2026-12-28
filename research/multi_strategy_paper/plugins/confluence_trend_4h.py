"""CONFLUENCE_TREND_4H plugin.

Realistic next-open version of the SMC Confluence strategy on 4H candles.

Differences vs the legacy CONFLUENCE_SCALPER_1H plugin:
- Execution TF is 4H (the backtest shows 4H is the only TF with a stable edge).
- Regime filter: only trade while close > EMA(100).
- Signal on CLOSED bar i; entry fills at OPEN of bar i+1 (no same-bar close fill).
- Stop fill: intrabar at stop, or open on a gap. Entry-bar stop is handled on the
  next bar (if the entry bar low touched the stop, the trade exits at the stop).
- Take-profit / runner / trend exit / max hold follow the same SMC rules.
- Close-based exits (runner, Supertrend flip, max hold) fill at the OPEN of the
  next bar.

All backtest numbers use fee 0.10% + slippage 0.05% per side (see
/mnt/spot/research/backtest/research_confluence_v2.py, plugin-mirror mode).
"""
from __future__ import annotations

import math
from typing import Any, Mapping

import numpy as np

from base_strategy import BaseStrategy, EntrySignal, ExitSignal
from indicators import atr, ema, rolling_max, rma, rsi, safe_div, sma


def _rolling_min(x, n: int):
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if n <= 0 or len(x) < n:
        return out
    w = np.lib.stride_tricks.sliding_window_view(x, n)
    out[n - 1:] = np.min(w, axis=1)
    return out


def _rolling_std(x, n: int):
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if n <= 0 or len(x) < n:
        return out
    c1 = np.cumsum(np.insert(x, 0, 0.0))
    c2 = np.cumsum(np.insert(x * x, 0, 0.0))
    s1 = c1[n:] - c1[:-n]
    s2 = c2[n:] - c2[:-n]
    mean = s1 / n
    var = s2 / n - mean * mean
    out[n - 1:] = np.sqrt(np.maximum(var, 0.0))
    return out


def _bb(close, n: int = 20, mult: float = 2.0):
    mid = sma(close, n)
    sd = _rolling_std(close, n)
    return mid - mult * sd, mid, mid + mult * sd


def _supertrend(high, low, close, factor: float = 3.0, length: int = 10):
    n = len(close)
    a = atr(high, low, close, length)
    hl2 = (high + low) / 2.0
    upper = hl2 + factor * a
    lower = hl2 - factor * a
    st = np.full(n, np.nan)
    direction = np.zeros(n, dtype=float)
    fu = np.full(n, np.nan)
    fl = np.full(n, np.nan)
    started = False
    for i in range(n):
        if not (np.isfinite(a[i]) and np.isfinite(upper[i]) and np.isfinite(lower[i])):
            continue
        if not started:
            fu[i] = upper[i]
            fl[i] = lower[i]
            direction[i] = -1.0 if close[i] >= hl2[i] else 1.0
            st[i] = fl[i] if direction[i] < 0 else fu[i]
            started = True
            continue
        pu = fu[i - 1]
        pl = fl[i - 1]
        pd_ = direction[i - 1]
        fu_i = upper[i] if (upper[i] < pu or close[i - 1] > pu) else pu
        fl_i = lower[i] if (lower[i] > pl or close[i - 1] < pl) else pl
        if close[i] > pu:
            d = -1.0
        elif close[i] < pl:
            d = 1.0
        else:
            d = pd_
        fu[i] = fu_i
        fl[i] = fl_i
        direction[i] = d
        st[i] = fl[i] if d < 0 else fu[i]
    return st, direction


def _stoch_rsi(rsi_values, length: int):
    hh = rolling_max(rsi_values, length)
    ll = _rolling_min(rsi_values, length)
    out = np.full(len(rsi_values), np.nan)
    for i in range(len(rsi_values)):
        if not (np.isfinite(hh[i]) and np.isfinite(ll[i]) and np.isfinite(rsi_values[i])):
            continue
        den = hh[i] - ll[i]
        out[i] = 50.0 if den == 0 else 100.0 * (rsi_values[i] - ll[i]) / den
    return out


class ConfluenceTrend4H(BaseStrategy):
    STRATEGY_ID = "CONFLUENCE_SCALPER_4H"
    REQUIRED_TIMEFRAMES: tuple[str, ...] = ()
    DEFAULT_PARAMS: dict[str, Any] = {
        "st_factor": 3.0,
        "st_len": 10,
        "ema_f": 9,
        "ema_s": 21,
        "ema_reg": 100,
        "bb_len": 20,
        "bb_mult": 2.0,
        "min_bw_pct": 1.0,
        "rsi_len": 14,
        "stoch_len": 14,
        "k_smooth": 3,
        "d_smooth": 3,
        "stoch_lvl": 40.0,
        "fvg_min_pct": 0.15,
        "fvg_max_age": 16,
        "bos_max_age": 6,
        "min_score": 2,
        "pctb_max": 0.8,
        "rr": 2.0,
        "hold_strong_trend": True,
        "rsi_hold_min": 62.0,
        "max_sl_pct": 1.2,
        "min_sl_pct": 0.5,
        "max_hold": 64,
        "cooldown": 4,
        "runner_lock_pct": 0.3,
    }

    def __init__(self, strategy_id: str, config: Mapping[str, Any]):
        super().__init__(strategy_id, config)
        self.params = {**self.DEFAULT_PARAMS, **dict(config.get("params") or {})}
        self.timeframe = str(config["timeframe"])
        tf_ms = {"15m": 900_000, "30m": 1_800_000, "45m": 2_700_000,
                 "1h": 3_600_000, "2h": 7_200_000, "4h": 14_400_000}
        self.tf_ms = tf_ms[self.timeframe]

    # ------------------------------------------------------------------ data
    def prepare_symbol(
        self,
        symbol: str,
        frames: Mapping[str, Any],
        tick_size: float | None,
    ) -> dict[str, Any]:
        frame = frames.get(self.timeframe)
        if frame is None or len(frame) == 0:
            return {}
        p = self.params
        o = np.asarray(frame["open"].to_numpy(), dtype=float)
        h = np.asarray(frame["high"].to_numpy(), dtype=float)
        l = np.asarray(frame["low"].to_numpy(), dtype=float)
        c = np.asarray(frame["close"].to_numpy(), dtype=float)
        n = len(c)
        st, st_dir = _supertrend(h, l, c, float(p["st_factor"]), int(p["st_len"]))
        bb_lo, bb_mid, bb_up = _bb(c, int(p["bb_len"]), float(p["bb_mult"]))
        rsi_values = rsi(c, int(p["rsi_len"]))
        raw_k = _stoch_rsi(rsi_values, int(p["stoch_len"]))
        k = sma(raw_k, int(p["k_smooth"]))
        d = sma(k, int(p["d_smooth"]))
        ef = ema(c, int(p["ema_f"]))
        es = ema(c, int(p["ema_s"]))
        em = ema(c, int(p["ema_reg"])) if int(p.get("ema_reg", 0)) > 0 else np.zeros(n)
        ph_win = rolling_max(h, 7)
        pl_win = _rolling_min(l, 7)

        ent = np.zeros(n, dtype=bool)
        ent_stop = np.zeros(n)
        sh1 = sh2 = sl1 = sl2 = 0.0
        fvg_top = fvg_bot = 0.0
        fvg_age = 999
        bos_age = 999
        names = ("ef", "es", "bb_lo", "bb_mid", "bb_up", "rsi", "k", "d")
        for i in range(n):
            if i >= 6 and np.isfinite(ph_win[i]) and np.isfinite(pl_win[i]):
                if ph_win[i] == h[i - 3]:
                    sh2, sh1 = sh1, float(h[i - 3])
                if pl_win[i] == l[i - 3]:
                    sl2, sl1 = sl1, float(l[i - 3])
            if i >= 1:
                bos_age += 1
                if sh1 > 0.0 and c[i] > sh1 and c[i - 1] <= sh1:
                    bos_age = 0
            fvg_age += 1
            if i >= 2 and l[i] > h[i - 2] and c[i] != 0:
                if (l[i] - h[i - 2]) / c[i] * 100.0 >= float(p["fvg_min_pct"]):
                    fvg_top, fvg_bot = float(l[i]), float(h[i - 2])
                    fvg_age = 0
            if fvg_age > int(p["fvg_max_age"]):
                fvg_top = fvg_bot = 0.0
            fvg_retest = False
            if fvg_top > 0.0 and fvg_age >= 1:
                if l[i] <= fvg_top and c[i] > fvg_bot and c[i] > o[i]:
                    fvg_retest = True
                if c[i] < fvg_bot:
                    fvg_top = fvg_bot = 0.0
            if i < 3 or not all(np.isfinite(arr[i]) for arr in (ef, es, bb_lo, bb_mid, bb_up, rsi_values, k, d)):
                continue
            if not all(np.isfinite(arr[i - 1]) for arr in (k, d, bb_mid, st_dir)):
                continue
            if int(p.get("ema_reg", 0)) > 0 and not np.isfinite(em[i]):
                continue
            st_dir_i = float(st_dir[i])
            k_now, d_now = float(k[i]), float(d[i])
            k_prev, d_prev = float(k[i - 1]), float(d[i - 1])
            stoch_cross = k_prev <= d_prev and k_now > d_now and k_prev < float(p["stoch_lvl"])
            bb_reclaim = c[i - 1] < bb_mid[i - 1] and c[i] > bb_mid[i]
            bw = safe_div(bb_up[i] - bb_lo[i], bb_mid[i], 0.0) * 100.0
            pctb = safe_div(c[i] - bb_lo[i], bb_up[i] - bb_lo[i], 0.5)
            trend_ok = st_dir_i < 0.0 and ef[i] > es[i] and c[i] > es[i]
            if int(p.get("ema_reg", 0)) > 0:
                trend_ok = trend_ok and c[i] > em[i]
            struct_ok = sh2 > 0.0 and sl2 > 0.0 and sh1 > sh2 and sl1 > sl2
            bos_recent = bos_age <= int(p["bos_max_age"])
            score = 0
            if fvg_retest:
                score += 1
            if stoch_cross:
                score += 1
            if bb_reclaim:
                score += 1
            if bos_recent:
                score += 1
            cond = (
                trend_ok and struct_ok
                and bw >= float(p["min_bw_pct"])
                and pctb < float(p["pctb_max"])
                and score >= int(p["min_score"])
            )
            if not cond:
                continue
            stop = max(sl1, c[i] * (1.0 - float(p["max_sl_pct"]) / 100.0))
            dist = (c[i] - stop) / c[i] * 100.0 if c[i] else 0.0
            if not (dist >= float(p["min_sl_pct"]) and dist > 0.0):
                continue
            ent[i] = True
            ent_stop[i] = stop
        return {
            "symbol": symbol,
            "timeframe": self.timeframe,
            "tick_size": float(tick_size) if tick_size else None,
            "ent": ent,
            "ent_stop": ent_stop,
            "exec": {
                "open_time_ms": (frame["open_time"].astype("int64") // 1_000_000).to_numpy(dtype=np.int64),
                "close_time_ms": (frame["close_time"].astype("int64") // 1_000_000).to_numpy(dtype=np.int64),
                "open": o,
                "high": h,
                "low": l,
                "close": c,
                "st_dir": st_dir,
                "ef": ef,
                "es": es,
                "rsi": rsi_values,
            },
        }

    # ----------------------------------------------------------------- state
    @staticmethod
    def _sym_state(state: dict[str, Any], symbol: str) -> dict[str, Any]:
        sym = state.setdefault(symbol, {})
        defaults = {
            "cool": 0, "held": 0, "stop": 0.0, "tp": 0.0, "runner": False,
            "pending_entry": None, "pending_exit": None,
            "entry_bar_open_time": None, "entry_bar_low": None,
        }
        for key, value in defaults.items():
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
        i = int(bundle.get("next_bar_index", -1))
        if i < 0:
            return None
        ex = bundle["exec"]
        ot = ex["open_time_ms"]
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
                    sym["entry_bar_open_time"] = int(ot[i])
                    sym["entry_bar_low"] = float(ex["low"][i])
                    sym["stop"] = stop
                    sym["tp"] = entry + float(p["rr"]) * (entry - stop)
                    sym["runner"] = False
                    sym["held"] = 0
                    return EntrySignal(
                        entry_price=entry,
                        stop_price=stop,
                        risk_pct=float(dist),
                        reason="CONFLUENCE_TREND_4H",
                    )
            return None

        # 2. Flat bar: cooldown, then look for a new signal on the closed bar.
        if int(sym.get("cool") or 0) > 0:
            sym["cool"] = int(sym["cool"]) - 1
            return None
        if not bool(bundle["ent"][i]):
            return None
        stop_sig = float(bundle["ent_stop"][i])
        if not (math.isfinite(stop_sig) and stop_sig > 0.0):
            return None
        sym["pending_entry"] = {
            "signal_bar_open_time": int(ot[i]),
            "stop": stop_sig,
        }
        return None

    # ------------------------------------------------------------------ exit
    def evaluate_exit(
        self,
        symbol: str,
        position: dict[str, Any],
        bundle: Mapping[str, Any],
        state: dict[str, Any],
    ) -> ExitSignal | None:
        if not bundle:
            return None
        p = self.params
        i = int(bundle.get("next_bar_index", -1))
        if i < 0:
            return None
        ex = bundle["exec"]
        ot = ex["open_time_ms"]
        o, h, l, c = ex["open"], ex["high"], ex["low"], ex["close"]
        sym = self._sym_state(state, symbol)

        # 1. Execute a pending exit (close-based signal from the previous bar) at this open.
        px = sym.get("pending_exit")
        if isinstance(px, Mapping):
            sym["pending_exit"] = None
            if int(px.get("signal_bar_open_time", -1)) == int(ot[i]) - self.tf_ms:
                self._reset_after_exit(sym)
                return ExitSignal(exit_price=float(o[i]), reason=str(px["reason"]))

        # 2. Rehydrate defensive defaults if the plugin state has no entry info.
        stop = float(sym.get("stop") or position.get("stop_price") or 0.0)
        tp = float(sym.get("tp") or 0.0)
        entry_px = float(position.get("entry_price") or 0.0)
        if tp <= 0.0 and entry_px > 0.0 and stop > 0.0:
            tp = entry_px + float(p["rr"]) * (entry_px - stop)
            sym["tp"] = tp
        if not math.isfinite(stop) or stop <= 0.0:
            return None

        # 3. Entry bar close: stop may have been hit inside the entry bar.
        entry_bar_t = sym.get("entry_bar_open_time")
        if entry_bar_t is not None and int(ot[i]) == int(entry_bar_t) + self.tf_ms:
            low_entry = sym.get("entry_bar_low")
            sym["entry_bar_open_time"] = None
            if low_entry is not None and float(low_entry) <= stop:
                self._reset_after_exit(sym)
                return ExitSignal(exit_price=stop, reason="STOP_LOSS")

        # 4. Pending exit from this bar (filled at next open).
        runner = bool(sym.get("runner"))

        # Stop loss: gap at open, or intrabar at stop price.
        if float(o[i]) <= stop:
            self._reset_after_exit(sym)
            return ExitSignal(exit_price=float(o[i]), reason="STOP_LOSS")
        if float(l[i]) <= stop:
            self._reset_after_exit(sym)
            return ExitSignal(exit_price=stop, reason="STOP_LOSS")

        # First take-profit touch: strong trend -> runner with locked stop.
        if (not runner) and float(h[i]) >= tp:
            strong = (
                bool(p["hold_strong_trend"])
                and float(ex["rsi"][i]) >= float(p["rsi_hold_min"])
                and float(c[i]) > float(ex["ef"][i])
                and float(c[i]) > float(o[i])
            )
            if strong:
                sym["runner"] = True
                runner = True
                lock = max(
                    entry_px * (1.0 + float(p["runner_lock_pct"]) / 100.0),
                    float(ex["es"][i]),
                )
                if lock > stop:
                    sym["stop"] = lock
                    position["stop_price"] = lock
            else:
                self._reset_after_exit(sym)
                return ExitSignal(exit_price=tp, reason="TAKE_PROFIT")

        # Close-based exits are queued and filled at the next open.
        held = int(sym.get("held") or 0) + 1
        sym["held"] = held
        if runner and (float(c[i]) < float(ex["es"][i]) or float(ex["st_dir"][i]) > 0.0):
            sym["pending_exit"] = {"signal_bar_open_time": int(ot[i]), "reason": "RUNNER_EXIT"}
        elif float(ex["st_dir"][i]) > 0.0:
            sym["pending_exit"] = {"signal_bar_open_time": int(ot[i]), "reason": "TREND_EXIT"}
        elif held >= int(p["max_hold"]):
            sym["pending_exit"] = {"signal_bar_open_time": int(ot[i]), "reason": "MAX_HOLD"}
        return None

    def _reset_after_exit(self, sym: dict[str, Any]) -> None:
        sym["cool"] = int(self.params["cooldown"])
        sym["runner"] = False
        sym["held"] = 0
        sym["pending_exit"] = None
        sym["entry_bar_open_time"] = None


PLUGIN = ConfluenceTrend4H
