"""CONFLUENCE_SCALPER_1H plugin.

100% port of /root/strategy/Confluence-Scalper.md (SMC Confluence Scalper
15m Full Exit Momentum), evaluated only on CLOSED candles. Defaults are the
exact @param defaults from the strategy file:

  min_score=2, struct_ok sh1>sh2 and sl1>sl2, max_sl_pct=1.2,
  min_sl_pct=0.5, rr=2.0, rsi_hold_min=62.0, stoch_lvl=40.0,
  fvg_min_pct=0.15, fvg_max_age=16, bos_max_age=6, max_hold=64,
  cooldown=4, ctrl_mode=0, ctrl_every=24, hold_strong_trend=True.

Exit is always 100% full exit. Entry and exit prices/fills match the verified
backtest implementation SMCLogic("smc_confluence") in /tmp/run_bt_single.py.
"""
from __future__ import annotations

import math
from typing import Any, Mapping

import numpy as np

from base_strategy import BaseStrategy, EntrySignal, ExitSignal
from indicators import (
    ema,
    rolling_max,
    rma,
    rsi,
    safe_div,
    sma,
)


def _rolling_min(x, n: int):
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if n <= 0 or len(x) < n:
        return out
    w = np.lib.stride_tricks.sliding_window_view(x, n)
    out[n - 1:] = np.min(w, axis=1)
    return out


# --------------------------------------------------------------- indicators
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


def _true_range(high, low, close):
    n = len(close)
    tr = np.zeros(n, dtype=float)
    if n == 0:
        return tr
    tr[0] = high[0] - low[0]
    for i in range(1, n):
        tr[i] = max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1]))
    return tr


def _atr(high, low, close, n: int = 14):
    return rma(_true_range(high, low, close), n)


def _bb(close, n: int = 20, mult: float = 2.0):
    mid = sma(close, n)
    sd = _rolling_std(close, n)
    return mid - mult * sd, mid, mid + mult * sd


def _supertrend(high, low, close, factor: float = 3.0, length: int = 10):
    n = len(close)
    a = _atr(high, low, close, length)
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


class ConfluenceScalper1H(BaseStrategy):
    STRATEGY_ID = "CONFLUENCE_SCALPER_1H"
    REQUIRED_TIMEFRAMES: tuple[str, ...] = ()
    DEFAULT_PARAMS: dict[str, Any] = {
        "st_factor": 3.0,
        "st_len": 10,
        "ema_f": 9,
        "ema_s": 21,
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
        "rr": 2.0,
        "hold_strong_trend": True,
        "rsi_hold_min": 62.0,
        "max_sl_pct": 1.2,
        "min_sl_pct": 0.5,
        "max_hold": 64,
        "cooldown": 4,
        "ctrl_mode": 0,
        "ctrl_every": 24,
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
        frame = frames.get(self.timeframe)
        if frame is None or len(frame) == 0:
            return {}
        p = self.params
        o = np.asarray(frame["open"].to_numpy(), dtype=float)
        h = np.asarray(frame["high"].to_numpy(), dtype=float)
        l = np.asarray(frame["low"].to_numpy(), dtype=float)
        c = np.asarray(frame["close"].to_numpy(), dtype=float)
        st, st_dir = _supertrend(h, l, c, float(p["st_factor"]), int(p["st_len"]))
        bb_lo, bb_mid, bb_up = _bb(c, int(p["bb_len"]), float(p["bb_mult"]))
        rsi_values = rsi(c, int(p["rsi_len"]))
        raw_k = _stoch_rsi(rsi_values, int(p["stoch_len"]))
        k = sma(raw_k, int(p["k_smooth"]))
        d = sma(k, int(p["d_smooth"]))
        return {
            "symbol": symbol,
            "timeframe": self.timeframe,
            "tick_size": float(tick_size) if tick_size else None,
            "exec": {
                "open_time_ms": (frame["open_time"].astype("int64") // 1_000_000).to_numpy(dtype=np.int64),
                "close_time_ms": (frame["close_time"].astype("int64") // 1_000_000).to_numpy(dtype=np.int64),
                "open": o,
                "high": h,
                "low": l,
                "close": c,
                "atr": _atr(h, l, c, 14),
                "st": st,
                "st_dir": st_dir,
                "ef": ema(c, int(p["ema_f"])),
                "es": ema(c, int(p["ema_s"])),
                "bb_lo": bb_lo,
                "bb_mid": bb_mid,
                "bb_up": bb_up,
                "rsi": rsi_values,
                "k": k,
                "d": d,
                "ph_win": rolling_max(h, 7),
                "pl_win": _rolling_min(l, 7),
            },
        }

    # ----------------------------------------------------------------- state
    @staticmethod
    def _sym_state(state: dict[str, Any], symbol: str) -> dict[str, Any]:
        sym = state.setdefault(symbol, {})
        defaults = {
            "sh1": 0.0, "sh2": 0.0, "sl1": 0.0, "sl2": 0.0,
            "fvg_top": 0.0, "fvg_bot": 0.0, "fvg_age": 999, "bos_age": 999,
            "entry_px": 0.0, "stop_px": 0.0, "tp_px": 0.0,
            "runner_mode": False, "held": 0, "cool": 0, "flat_bars": 0,
        }
        for key, value in defaults.items():
            if key not in sym:
                sym[key] = value
        return sym

    def _advance_and_context(
        self,
        symbol: str,
        bundle: Mapping[str, Any],
        state: dict[str, Any],
        i: int,
    ) -> dict[str, Any] | None:
        """Apply per-closed-bar pivot/FVG/BOS state updates and compute signals."""
        p = self.params
        sym = self._sym_state(state, symbol)
        ex = bundle["exec"]
        o, h, l, c = ex["open"], ex["high"], ex["low"], ex["close"]
        ph_win, pl_win = ex["ph_win"], ex["pl_win"]

        # Pivot swings (Highest/Lowest window 7, shift 3 bars).
        if i >= 6 and np.isfinite(ph_win[i]) and np.isfinite(pl_win[i]):
            if ph_win[i] == h[i - 3]:
                sym["sh2"] = sym["sh1"]
                sym["sh1"] = float(h[i - 3])
            if pl_win[i] == l[i - 3]:
                sym["sl2"] = sym["sl1"]
                sym["sl1"] = float(l[i - 3])

        if i >= 1:
            sym["bos_age"] = int(sym["bos_age"]) + 1
            if sym["sh1"] > 0.0 and c[i] > sym["sh1"] and c[i - 1] <= sym["sh1"]:
                sym["bos_age"] = 0

        sym["fvg_age"] = int(sym["fvg_age"]) + 1
        if i >= 2 and l[i] > h[i - 2] and c[i] != 0:
            if (l[i] - h[i - 2]) / c[i] * 100.0 >= float(p["fvg_min_pct"]):
                sym["fvg_top"] = float(l[i])
                sym["fvg_bot"] = float(h[i - 2])
                sym["fvg_age"] = 0
        if int(sym["fvg_age"]) > int(p["fvg_max_age"]):
            sym["fvg_top"] = 0.0
            sym["fvg_bot"] = 0.0

        fvg_retest = False
        if sym["fvg_top"] > 0.0 and int(sym["fvg_age"]) >= 1:
            if l[i] <= sym["fvg_top"] and c[i] > sym["fvg_bot"] and c[i] > o[i]:
                fvg_retest = True
            if c[i] < sym["fvg_bot"]:
                sym["fvg_top"] = 0.0
                sym["fvg_bot"] = 0.0

        names = ("atr", "st", "st_dir", "ef", "es", "bb_lo", "bb_mid", "bb_up", "rsi", "k", "d")
        if i < 3 or not all(np.isfinite(ex[nm][i]) for nm in names):
            return None
        if not all(np.isfinite(ex[nm][i - 1]) for nm in ("k", "d", "bb_mid")):
            return None

        st_dir = float(ex["st_dir"][i])
        rsi_v = float(ex["rsi"][i])
        k_now, d_now = float(ex["k"][i]), float(ex["d"][i])
        k_prev, d_prev = float(ex["k"][i - 1]), float(ex["d"][i - 1])
        stoch_cross = k_prev <= d_prev and k_now > d_now and k_prev < float(p["stoch_lvl"])
        bb_reclaim = c[i - 1] < ex["bb_mid"][i - 1] and c[i] > ex["bb_mid"][i]
        bw = safe_div(ex["bb_up"][i] - ex["bb_lo"][i], ex["bb_mid"][i], 0.0) * 100.0
        pctb = safe_div(c[i] - ex["bb_lo"][i], ex["bb_up"][i] - ex["bb_lo"][i], 0.5)
        trend_ok = st_dir < 0.0 and ex["ef"][i] > ex["es"][i] and c[i] > ex["es"][i]
        struct_ok = (
            sym["sh2"] > 0.0 and sym["sl2"] > 0.0
            and sym["sh1"] > sym["sh2"] and sym["sl1"] > sym["sl2"]
        )
        bos_recent = int(sym["bos_age"]) <= int(p["bos_max_age"])
        score = 0
        if fvg_retest:
            score += 1
        if stoch_cross:
            score += 1
        if bb_reclaim:
            score += 1
        if bos_recent:
            score += 1
        return {
            "i": i, "open": float(o[i]), "high": float(h[i]), "low": float(l[i]), "close": float(c[i]),
            "st_dir": st_dir, "rsi": rsi_v, "ef": float(ex["ef"][i]), "es": float(ex["es"][i]),
            "bw": bw, "pctb": pctb, "trend_ok": bool(trend_ok), "struct_ok": bool(struct_ok),
            "score": score, "fvg_retest": fvg_retest, "stoch_cross": stoch_cross,
            "bb_reclaim": bb_reclaim, "bos_recent": bos_recent,
        }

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
        sym = self._sym_state(state, symbol)
        # A pending entry from the previous bar was not accepted by the engine.
        sym.pop("pending_entry", None)
        ctx = self._advance_and_context(symbol, bundle, state, i)
        if ctx is None:
            return None

        sym["held"] = 0
        sym["runner_mode"] = False
        sym["flat_bars"] = int(sym["flat_bars"]) + 1
        if int(sym["cool"]) > 0:
            sym["cool"] = int(sym["cool"]) - 1
            return None

        entry = ctx["close"]
        take = False
        stop = entry * (1.0 - float(p["max_sl_pct"]) / 100.0)
        if int(p["ctrl_mode"]) == 1:
            take = int(sym["flat_bars"]) >= int(p["ctrl_every"])
            stop = entry * (1.0 - float(p["max_sl_pct"]) / 100.0)
        else:
            cond = (
                ctx["trend_ok"] and ctx["struct_ok"]
                and ctx["bw"] >= float(p["min_bw_pct"])
                and ctx["pctb"] < 0.9
                and ctx["score"] >= int(p["min_score"])
            )
            take = cond
            if take:
                stop = max(float(sym["sl1"]), entry * (1.0 - float(p["max_sl_pct"]) / 100.0))
        if not take:
            return None
        dist = (entry - stop) / entry * 100.0 if entry else 0.0
        if not (dist >= float(p["min_sl_pct"]) and dist > 0.0):
            return None
        risk_per_unit = entry - stop
        # Defer state commit until the engine confirms the position exists, so
        # a capacity rejection behaves exactly like can_enter=False in backtest.
        sym["pending_entry"] = {
            "entry_px": float(entry),
            "stop_px": float(stop),
            "tp_px": float(entry + float(p["rr"]) * risk_per_unit),
        }
        return EntrySignal(
            entry_price=float(entry),
            stop_price=float(stop),
            risk_pct=float(dist),
            reason="CONFLUENCE",
        )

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
        sym = self._sym_state(state, symbol)
        pending = sym.pop("pending_entry", None)
        if isinstance(pending, Mapping):
            # Entry accepted: commit the original entry-bar state transitions.
            sym["entry_px"] = float(pending["entry_px"])
            sym["stop_px"] = float(pending["stop_px"])
            sym["tp_px"] = float(pending["tp_px"])
            sym["runner_mode"] = False
            sym["fvg_top"] = 0.0
            sym["fvg_bot"] = 0.0
            sym["flat_bars"] = 0
            sym["held"] = 0
            position["stop_price"] = sym["stop_px"]
        elif sym["entry_px"] <= 0.0:
            # Defensive fallback after an engine restart with an open position.
            entry_px = float(position.get("entry_price") or 0.0)
            stop_px = float(position.get("stop_price") or 0.0)
            init_risk = float(position.get("init_risk") or max(entry_px - stop_px, 0.0))
            sym["entry_px"] = entry_px
            sym["stop_px"] = stop_px
            sym["tp_px"] = entry_px + float(p["rr"]) * init_risk
            sym["held"] = int(position.get("held") or 0)

        ctx = self._advance_and_context(symbol, bundle, state, i)
        if ctx is None:
            return None

        sym["held"] = int(sym["held"]) + 1
        held = int(sym["held"])
        entry_px = float(sym["entry_px"])
        o, h, l, c = ctx["open"], ctx["high"], ctx["low"], ctx["close"]
        stop_px = float(sym["stop_px"])
        tp_px = float(sym["tp_px"])
        runner_mode = bool(sym["runner_mode"])
        exit_all = False
        fill = None
        reason = None

        # 1. Primary stop loss.
        if l <= stop_px:
            exit_all = True
            fill = stop_px if o >= stop_px else o
            reason = "STOP_LOSS"
        # 2. Runner mode after TP was touched without closing.
        elif runner_mode:
            if c < ctx["es"] or ctx["st_dir"] > 0.0:
                exit_all = True
                fill = c
                reason = "RUNNER_EXIT"
        # 3. First TP touch.
        elif h >= tp_px:
            hold_flag = bool(p["hold_strong_trend"])
            strong = (
                hold_flag
                and ctx["rsi"] >= float(p["rsi_hold_min"])
                and c > ctx["ef"]
                and c > o
            )
            if strong:
                sym["runner_mode"] = True
                lock_px = max(entry_px * 1.003, ctx["es"])
                if lock_px > stop_px:
                    sym["stop_px"] = lock_px
                    position["stop_price"] = lock_px
                    stop_px = lock_px
            else:
                exit_all = True
                fill = o if o > tp_px else tp_px
                reason = "TAKE_PROFIT"

        # 4. Mandatory trend reversal / max hold exit.
        if not exit_all:
            force_trend = int(p["ctrl_mode"]) == 0 and ctx["st_dir"] > 0.0
            if force_trend or held >= int(p["max_hold"]):
                exit_all = True
                fill = c
                reason = "TREND_EXIT" if force_trend else "MAX_HOLD"

        if exit_all:
            sym["cool"] = int(p["cooldown"])
            sym["runner_mode"] = False
            sym["held"] = 0
            sym["pending_entry"] = None
            if fill is None or not math.isfinite(fill) or fill <= 0.0:
                return None
            return ExitSignal(exit_price=float(fill), reason=reason)
        return None


PLUGIN = ConfluenceScalper1H
