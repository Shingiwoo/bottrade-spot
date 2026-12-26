#!/usr/bin/env python3
"""Single-strategy 1-year backtest runner (non-production, shared wallet).

Usage:
  python3 backtest.py run --strategy Smarter-SnR-BreakUpper

Reads default params from the Indie strategy file, loads cached Binance Spot
closed candles from ./cache (20 coins), simulates a shared wallet
($1,000 start, $100 per entry, max 1 position/coin, max 10 positions,
0.1% entry + 0.1% exit fees), and writes a 4-block Markdown report to
./reports/bt_<strategy>_1y.md.
"""
import argparse
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timezone

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "cache")
OUT_DIR = os.path.join(BASE_DIR, "reports")
TIMEFRAMES = ["15m", "30m", "45m", "1h"]
TF_LABEL = {"15m": "15M", "30m": "30M", "45m": "45M", "1h": "1H"}
INITIAL_CAPITAL = 1000.0
ALLOC = 100.0
ROUND_TRIP_COST = 0.003  # 0.20% Binance fee + 0.10% slippage round-trip
FEE = ROUND_TRIP_COST / 2.0  # 0.15% per side
MAX_POS = 10


# ---------------------------------------------------------------- utilities

def safe_div(a, b, default=0.0):
    try:
        if b == 0 or not np.isfinite(b):
            return default
        v = a / b
        return v if np.isfinite(v) else default
    except Exception:
        return default


def sma(x, n):
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if n <= 0 or len(x) < n:
        return out
    w = np.lib.stride_tricks.sliding_window_view(x, n)
    out[n - 1:] = np.mean(w, axis=1)
    return out


def ema(x, n):
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if n <= 0 or len(x) < n:
        return out
    alpha = 2.0 / (n + 1.0)
    out[n - 1] = float(np.mean(x[:n]))
    for i in range(n, len(x)):
        out[i] = alpha * x[i] + (1.0 - alpha) * out[i - 1]
    return out


def rma(x, n):
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if n <= 0 or len(x) < n:
        return out
    out[n - 1] = float(np.mean(x[:n]))
    for i in range(n, len(x)):
        out[i] = (out[i - 1] * (n - 1.0) + x[i]) / float(n)
    return out


def rolling_max(x, n):
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if n <= 0 or len(x) < n:
        return out
    w = np.lib.stride_tricks.sliding_window_view(x, n)
    out[n - 1:] = np.max(w, axis=1)
    return out


def rolling_min(x, n):
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    if n <= 0 or len(x) < n:
        return out
    w = np.lib.stride_tricks.sliding_window_view(x, n)
    out[n - 1:] = np.min(w, axis=1)
    return out


def rolling_std(x, n):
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


def true_range(high, low, close):
    n = len(close)
    tr = np.zeros(n, dtype=float)
    if n == 0:
        return tr
    tr[0] = high[0] - low[0]
    for i in range(1, n):
        tr[i] = max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1]))
    return tr


def atr_ind(high, low, close, n=14):
    return rma(true_range(high, low, close), n)


def rsi_ind(close, n=14):
    close = np.asarray(close, dtype=float)
    delta = np.zeros(len(close), dtype=float)
    if len(close) > 1:
        delta[1:] = np.diff(close)
    gain = np.maximum(delta, 0.0)
    loss = np.maximum(-delta, 0.0)
    ag = rma(gain, n)
    al = rma(loss, n)
    out = np.full(len(close), np.nan)
    for i in range(len(close)):
        if not (np.isfinite(ag[i]) and np.isfinite(al[i])):
            continue
        if al[i] == 0:
            out[i] = 100.0 if ag[i] > 0 else 50.0
        else:
            rs = ag[i] / al[i]
            out[i] = 100.0 - 100.0 / (1.0 + rs)
    return out


def bb_ind(close, n=20, mult=2.0):
    mid = sma(close, n)
    sd = rolling_std(close, n)
    return mid - mult * sd, mid, mid + mult * sd


def kc_ind(high, low, close, n=20, mult=1.5):
    mid = ema(close, n)
    a = atr_ind(high, low, close, n)
    return mid - mult * a, mid, mid + mult * a


def supertrend_ind(high, low, close, factor=3.0, length=10):
    n = len(close)
    a = atr_ind(high, low, close, length)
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
        pd = direction[i - 1]
        fu_i = upper[i] if (upper[i] < pu or close[i - 1] > pu) else pu
        fl_i = lower[i] if (lower[i] > pl or close[i - 1] < pl) else pl
        if close[i] > pu:
            d = -1.0
        elif close[i] < pl:
            d = 1.0
        else:
            d = pd
        fu[i] = fu_i
        fl[i] = fl_i
        direction[i] = d
        st[i] = fl[i] if d < 0 else fu[i]
    return st, direction


def adx_ind(high, low, close, n=14):
    m = len(close)
    plus_dm = np.zeros(m, dtype=float)
    minus_dm = np.zeros(m, dtype=float)
    tr = true_range(high, low, close)
    for i in range(1, m):
        up = high[i] - high[i - 1]
        dn = low[i - 1] - low[i]
        if up > dn and up > 0:
            plus_dm[i] = up
        if dn > up and dn > 0:
            minus_dm[i] = dn
    atr_v = rma(tr, n)
    rma_p = rma(plus_dm, n)
    rma_m = rma(minus_dm, n)
    pdi = np.full(m, np.nan)
    mdi = np.full(m, np.nan)
    for i in range(m):
        if np.isfinite(atr_v[i]) and atr_v[i] != 0:
            pdi[i] = 100.0 * rma_p[i] / atr_v[i]
            mdi[i] = 100.0 * rma_m[i] / atr_v[i]
    dx = np.zeros(m, dtype=float)
    for i in range(m):
        if np.isfinite(pdi[i]) and np.isfinite(mdi[i]) and (pdi[i] + mdi[i]) != 0:
            dx[i] = 100.0 * abs(pdi[i] - mdi[i]) / (pdi[i] + mdi[i])
    return rma(dx, n)


def stoch_rsi_ind(rsi, length):
    hh = rolling_max(rsi, length)
    ll = rolling_min(rsi, length)
    out = np.full(len(rsi), np.nan)
    for i in range(len(rsi)):
        if not (np.isfinite(hh[i]) and np.isfinite(ll[i]) and np.isfinite(rsi[i])):
            continue
        den = hh[i] - ll[i]
        out[i] = 50.0 if den == 0 else 100.0 * (rsi[i] - ll[i]) / den
    return out


def load_symbol(symbol, tf):
    path = os.path.join(CACHE_DIR, f"{symbol}_{tf}.npz")
    if not os.path.exists(path):
        return None
    z = np.load(path)
    data = {}
    for k in z.files:
        if k in ("open_time", "close_time", "trades"):
            data[k] = z[k].astype(np.int64)
        else:
            data[k] = z[k].astype(np.float64)
    return data if len(data.get("open_time", [])) > 0 else None


# ---------------------------------------------------------------- strategy logic

class BaseLogic:
    def __init__(self, params):
        self.p = params

    def prepare(self, symbol, data):
        raise NotImplementedError

    def step(self, symbol, i, in_pos, can_enter):
        raise NotImplementedError


class SMCLogic(BaseLogic):
    """SMC confluence family: Confluence, Consistent, Multi-Coin, s3."""

    def __init__(self, params, kind):
        super().__init__(params)
        self.kind = kind
        self.data = {}
        self.state = {}

    def prepare(self, symbol, data):
        p = self.p
        h, l, c, o, v = data["high"], data["low"], data["close"], data["open"], data["volume"]
        ind = dict(data)
        ind["atr"] = atr_ind(h, l, c, 14)
        ind["st"], ind["st_dir"] = supertrend_ind(h, l, c, p.get("st_factor", 3.0), int(p.get("st_len", 10)))
        ind["ef"] = ema(c, int(p.get("ema_f", 9)))
        ind["es"] = ema(c, int(p.get("ema_s", 21)))
        if self.kind == "smc_daytrader":
            ind["em"] = ema(c, int(p.get("ema_macro", 200)))
        ind["bb_lo"], ind["bb_mid"], ind["bb_up"] = bb_ind(c, int(p.get("bb_len", 20)), p.get("bb_mult", 2.0))
        ind["rsi"] = rsi_ind(c, int(p.get("rsi_len", 14)))
        raw_k = stoch_rsi_ind(ind["rsi"], int(p.get("stoch_len", 14)))
        ind["k"] = sma(raw_k, int(p.get("k_smooth", 3)))
        ind["d"] = sma(ind["k"], int(p.get("d_smooth", 3)))
        offset = 5 if self.kind == "smc_daytrader" else 3
        win = 11 if self.kind == "smc_daytrader" else 7
        ind["offset"] = offset
        ind["ph_win"] = rolling_max(h, win)
        ind["pl_win"] = rolling_min(l, win)
        self.data[symbol] = ind
        self.state[symbol] = {
            "sh1": 0.0, "sh2": 0.0, "sl1": 0.0, "sl2": 0.0,
            "fvg_top": 0.0, "fvg_bot": 0.0, "fvg_age": 999, "bos_age": 999,
            "entry_px": 0.0, "stop_px": 0.0, "tp_px": 0.0, "init_risk": 0.0,
            "runner_mode": False, "held": 0, "cool": 0, "flat_bars": 0,
        }

    def _finite(self, ind, i, names):
        for nm in names:
            v = ind[nm]
            if not np.isfinite(v[i]):
                return False
        return True

    def step(self, symbol, i, in_pos, can_enter):
        p = self.p
        ind = self.data[symbol]
        stt = self.state[symbol]
        o, h, l, c = ind["open"], ind["high"], ind["low"], ind["close"]
        offset = ind["offset"]
        win = 2 * offset + 1

        # pivot swings
        if i >= win - 1 and np.isfinite(ind["ph_win"][i]) and np.isfinite(ind["pl_win"][i]):
            if ind["ph_win"][i] == h[i - offset]:
                if self.kind == "smc_s3":
                    stt["sh1"] = h[i - offset]
                else:
                    stt["sh2"] = stt["sh1"]
                    stt["sh1"] = h[i - offset]
            if ind["pl_win"][i] == l[i - offset]:
                stt["sl2"] = stt["sl1"]
                stt["sl1"] = l[i - offset]

        if i >= 1:
            stt["bos_age"] += 1
            if stt["sh1"] > 0.0 and c[i] > stt["sh1"] and c[i - 1] <= stt["sh1"]:
                stt["bos_age"] = 0

        stt["fvg_age"] += 1
        if i >= 2 and l[i] > h[i - 2] and c[i] != 0:
            if (l[i] - h[i - 2]) / c[i] * 100.0 >= p.get("fvg_min_pct", 0.15):
                stt["fvg_top"] = l[i]
                stt["fvg_bot"] = h[i - 2]
                stt["fvg_age"] = 0
        if stt["fvg_age"] > int(p.get("fvg_max_age", 16)):
            stt["fvg_top"] = 0.0
            stt["fvg_bot"] = 0.0

        fvg_retest = False
        if stt["fvg_top"] > 0.0 and stt["fvg_age"] >= 1:
            if l[i] <= stt["fvg_top"] and c[i] > stt["fvg_bot"] and c[i] > o[i]:
                fvg_retest = True
            if c[i] < stt["fvg_bot"]:
                stt["fvg_top"] = 0.0
                stt["fvg_bot"] = 0.0

        names = ["atr", "st", "st_dir", "ef", "es", "bb_lo", "bb_mid", "bb_up", "rsi", "k", "d"]
        if self.kind == "smc_daytrader":
            names.append("em")
        if i < 3 or not self._finite(ind, i, names) or not self._finite(ind, i - 1, ["k", "d", "bb_mid"]):
            return None

        st_dir = ind["st_dir"][i]
        rsi = ind["rsi"][i]
        k_now, d_now = ind["k"][i], ind["d"][i]
        k_prev, d_prev = ind["k"][i - 1], ind["d"][i - 1]
        stoch_cross = k_prev <= d_prev and k_now > d_now and k_prev < p.get("stoch_lvl", 40.0)
        bb_reclaim = c[i - 1] < ind["bb_mid"][i - 1] and c[i] > ind["bb_mid"][i]
        bw = safe_div(ind["bb_up"][i] - ind["bb_lo"][i], ind["bb_mid"][i], 0.0) * 100.0
        pctb = safe_div(c[i] - ind["bb_lo"][i], ind["bb_up"][i] - ind["bb_lo"][i], 0.5)
        ema_pullback = l[i] <= ind["ef"][i] and c[i] > ind["ef"][i] and c[i] > o[i]

        if self.kind == "smc_daytrader":
            trend_ok = st_dir < 0.0 and ind["ef"][i] > ind["es"][i] and c[i] > ind["em"][i]
        else:
            trend_ok = st_dir < 0.0 and ind["ef"][i] > ind["es"][i] and c[i] > ind["es"][i]

        if self.kind == "smc_s3":
            struct_ok = stt["sl2"] > 0.0 and stt["sl1"] > stt["sl2"]
        else:
            struct_ok = (stt["sh2"] > 0.0 and stt["sl2"] > 0.0 and
                         stt["sh1"] > stt["sh2"] and stt["sl1"] > stt["sl2"])
        bos_recent = stt["bos_age"] <= int(p.get("bos_max_age", 6))

        score = 0
        if fvg_retest:
            score += 1
        if stoch_cross:
            score += 1
        if bb_reclaim:
            score += 1
        if self.kind == "smc_s3" and ema_pullback:
            score += 1
        if bos_recent:
            score += 1

        if in_pos:
            stt["held"] += 1
            exit_all = False
            fill = None
            reason = None
            stop = stt["stop_px"]
            # stop trigger
            if l[i] <= stop:
                exit_all = True
                fill = stop if o[i] >= stop else o[i]
                reason = "STOP_LOSS"
            elif stt["runner_mode"]:
                exit_ema = ind["ef"][i] if self.kind in ("smc_daytrader", "smc_s3") else ind["es"][i]
                if c[i] < exit_ema or st_dir > 0.0:
                    exit_all = True
                    fill = c[i]
                    reason = "RUNNER_EXIT"
            elif h[i] >= stt["tp_px"]:
                hold_flag = True
                if self.kind == "smc_confluence":
                    hold_flag = bool(p.get("hold_strong_trend", True))
                strong = hold_flag and rsi >= p.get("rsi_hold_min", 62.0) and c[i] > ind["ef"][i] and c[i] > o[i]
                if strong:
                    stt["runner_mode"] = True
                    if self.kind == "smc_confluence":
                        lock_px = max(stt["entry_px"] * 1.003, ind["es"][i])
                    elif self.kind == "smc_consistent":
                        lock_px = stt["entry_px"] + 1.2 * stt["init_risk"]
                    elif self.kind == "smc_daytrader":
                        lock_px = stt["entry_px"] + 1.5 * stt["init_risk"]
                    else:
                        lock_px = stt["entry_px"] + 1.3 * stt["init_risk"]
                    if lock_px > stt["stop_px"]:
                        stt["stop_px"] = lock_px
                else:
                    exit_all = True
                    tp = stt["tp_px"]
                    fill = o[i] if o[i] > tp else tp
                    reason = "TAKE_PROFIT"
            if not exit_all:
                force_trend = st_dir > 0.0
                if self.kind == "smc_confluence":
                    force_trend = (int(p.get("ctrl_mode", 0)) == 0 and st_dir > 0.0)
                if force_trend or stt["held"] >= int(p.get("max_hold", 48)):
                    exit_all = True
                    fill = c[i]
                    reason = "TREND_EXIT" if force_trend else "MAX_HOLD"
            if exit_all:
                stt["cool"] = int(p.get("cooldown", 0))
                stt["runner_mode"] = False
                stt["held"] = 0
                return ("EXIT", float(fill), reason)
            return None

        # flat
        stt["held"] = 0
        stt["runner_mode"] = False
        stt["flat_bars"] += 1
        if stt["cool"] > 0:
            stt["cool"] -= 1
            return None

        entry = c[i]
        take = False
        stop = entry * (1.0 - p.get("max_sl_pct", 2.5) / 100.0)
        if self.kind == "smc_confluence" and int(p.get("ctrl_mode", 0)) == 1:
            take = stt["flat_bars"] >= int(p.get("ctrl_every", 24))
            stop = entry * (1.0 - p.get("max_sl_pct", 2.5) / 100.0)
        else:
            pctb_lim = 0.85 if self.kind == "smc_daytrader" else (0.92 if self.kind == "smc_s3" else 0.9)
            cond = trend_ok and struct_ok and bw >= p.get("min_bw_pct", 1.0) and pctb < pctb_lim and score >= int(p.get("min_score", 2))
            take = cond
            if take:
                if self.kind == "smc_confluence":
                    stop = max(stt["sl1"], entry * (1.0 - p.get("max_sl_pct", 2.5) / 100.0))
                else:
                    a = ind["atr"][i]
                    atr_mult = p.get("atr_sl_mult", 1.5 if self.kind == "smc_consistent" else (2.0 if self.kind == "smc_daytrader" else 1.8))
                    atr_stop = entry - atr_mult * a
                    buf = 0.3 if self.kind == "smc_daytrader" else 0.25
                    struct_stop = stt["sl1"] - buf * a
                    raw_stop = min(atr_stop, struct_stop)
                    stop = max(raw_stop, entry * (1.0 - p.get("max_sl_pct", 2.5) / 100.0))

        if not take:
            return None
        dist = (entry - stop) / entry * 100.0 if entry else 0.0
        if not (dist >= p.get("min_sl_pct", 0.5) and dist > 0.0):
            return None
        if not can_enter:
            return None
        risk_per_unit = entry - stop
        stt["entry_px"] = entry
        stt["stop_px"] = stop
        stt["init_risk"] = risk_per_unit
        stt["tp_px"] = entry + p.get("rr", 2.0) * risk_per_unit
        stt["runner_mode"] = False
        stt["fvg_top"] = 0.0
        stt["fvg_bot"] = 0.0
        stt["flat_bars"] = 0
        return ("ENTER", float(entry))


class SnRLogic(BaseLogic):
    """Smarter SnR BreakUpper + Supertrend."""

    def __init__(self, params):
        super().__init__(params)
        self.data = {}
        self.state = {}

    def prepare(self, symbol, data):
        p = self.p
        h, l, c, o = data["high"], data["low"], data["close"], data["open"]
        src_h = h if str(p.get("src_tl", "Close Body")) == "Shadow" else c
        src_l = l if str(p.get("src_tl", "Close Body")) == "Shadow" else c
        ind = dict(data)
        ind["src_h"] = src_h
        ind["src_l"] = src_l
        ind["atr"] = atr_ind(h, l, c, 14)
        ind["st"], ind["st_dir"] = supertrend_ind(h, l, c, p.get("st_factor", 3.0), int(p.get("st_len", 10)))
        period_snr = int(p.get("period_snr", 20))
        period_tl = int(p.get("period_tl", 14))
        ind["period_snr"] = period_snr
        ind["period_tl"] = period_tl
        ind["pl_snr_win"] = rolling_min(l, period_snr * 2 + 1)
        ind["ph_tl_win"] = rolling_max(src_h, period_tl * 2 + 1)
        ind["pl_tl_win"] = rolling_min(src_l, period_tl * 2 + 1)
        ind["time"] = data["open_time"].astype(float)
        self.data[symbol] = ind
        self.state[symbol] = {
            "ph_val": 0.0, "ph_val1": 0.0, "ph_time": 0.0, "ph_time1": 0.0,
            "tl_x2": 0.0, "tl_y2": 0.0, "tl_slope": 0.0, "tl_active": False,
            "upper_tl_prev": 0.0, "s1_val": 0.0,
            "entry_px": 0.0, "stop_px": 0.0, "min_tp_px": 0.0,
            "tp4_hit": False, "cool": 0,
        }

    def step(self, symbol, i, in_pos, can_enter):
        p = self.p
        ind = self.data[symbol]
        stt = self.state[symbol]
        h, l, c, o = ind["high"], ind["low"], ind["close"], ind["open"]
        src_h = ind["src_h"]
        period_snr = ind["period_snr"]
        period_tl = ind["period_tl"]

        if i >= period_snr and np.isfinite(ind["pl_snr_win"][i]) and ind["pl_snr_win"][i] == l[i - period_snr]:
            stt["s1_val"] = l[i - period_snr]

        if i >= 2 * period_tl and np.isfinite(ind["ph_tl_win"][i]) and np.isfinite(ind["pl_tl_win"][i]):
            if ind["ph_tl_win"][i] == src_h[i - period_tl]:
                prev_v = stt["ph_val"]
                prev_t = stt["ph_time"]
                curr_v = src_h[i - period_tl]
                curr_t = ind["time"][i - period_tl]
                stt["ph_val1"] = prev_v
                stt["ph_time1"] = prev_t
                stt["ph_val"] = curr_v
                stt["ph_time"] = curr_t
                if prev_v > 0.0 and curr_v < prev_v and curr_t != prev_t:
                    stt["tl_x2"] = curr_t
                    stt["tl_y2"] = curr_v
                    stt["tl_slope"] = safe_div(curr_v - prev_v, curr_t - prev_t, 0.0)
                    stt["tl_active"] = True

        upper_tl_now = 0.0
        if stt["tl_active"]:
            upper_tl_now = stt["tl_y2"] + (ind["time"][i] - stt["tl_x2"]) * stt["tl_slope"]

        break_upper = False
        if stt["tl_active"] and stt["upper_tl_prev"] > 0.0 and upper_tl_now > 0.0 and i >= 1:
            if src_h[i - 1] < stt["upper_tl_prev"] and src_h[i] > upper_tl_now:
                break_upper = True
        stt["upper_tl_prev"] = upper_tl_now

        if not (np.isfinite(ind["atr"][i]) and np.isfinite(ind["st"][i]) and np.isfinite(ind["st_dir"][i])):
            return None
        st_dir = ind["st_dir"][i]
        st_val = ind["st"][i]

        if in_pos:
            if not stt["tp4_hit"] and h[i] >= stt["min_tp_px"]:
                stt["tp4_hit"] = True
                lock_px = stt["entry_px"] * (1.0 + p.get("lock_profit_pct", 3.6) / 100.0)
                if lock_px > stt["stop_px"]:
                    stt["stop_px"] = lock_px
            if stt["tp4_hit"] and st_dir < 0.0 and st_val > stt["stop_px"]:
                stt["stop_px"] = st_val
            exit_all = False
            fill = None
            reason = None
            stop = stt["stop_px"]
            if l[i] <= stop:
                exit_all = True
                fill = stop if o[i] >= stop else o[i]
                reason = "STOP_LOSS"
            elif st_dir > 0.0:
                exit_all = True
                fill = c[i]
                reason = "TREND_EXIT"
            if exit_all:
                stt["cool"] = int(p.get("cooldown", 0))
                stt["tp4_hit"] = False
                return ("EXIT", float(fill), reason)
            return None

        # flat
        stt["tp4_hit"] = False
        if stt["cool"] > 0:
            stt["cool"] -= 1
            return None
        if not (break_upper and st_dir < 0.0):
            return None
        entry = c[i]
        raw_sl = st_val
        if stt["s1_val"] > 0.0 and stt["s1_val"] < entry:
            raw_sl = max(stt["s1_val"] - 0.2 * ind["atr"][i], st_val)
        stop = max(raw_sl, entry * (1.0 - p.get("max_sl_pct", 2.5) / 100.0))
        sl_pct = safe_div(entry - stop, entry, 0.0) * 100.0
        if not (sl_pct >= p.get("min_sl_pct", 0.8) and stop < entry):
            return None
        if not can_enter:
            return None
        stt["entry_px"] = entry
        stt["stop_px"] = stop
        stt["min_tp_px"] = entry * (1.0 + p.get("min_tp_pct", 4.0) / 100.0)
        stt["tp4_hit"] = False
        stt["tl_active"] = False
        return ("ENTER", float(entry))


class VolBreakoutLogic(BaseLogic):
    """Pure Day Trader Volatility Breakout & Ratchet Trail 1H."""

    def __init__(self, params):
        super().__init__(params)
        self.data = {}
        self.state = {}

    def prepare(self, symbol, data):
        p = self.p
        h, l, c, v = data["high"], data["low"], data["close"], data["volume"]
        ind = dict(data)
        ind["atr"] = atr_ind(h, l, c, int(p.get("atr_len", 14)))
        ind["ema50"] = ema(c, int(p.get("ema_trend_len", 50)))
        ind["ema200"] = ema(c, int(p.get("ema_macro_len", 200)))
        ind["adx"] = adx_ind(h, l, c, int(p.get("adx_len", 14)))
        ind["vol_sma"] = sma(v, 20)
        ind["dc_upper"] = rolling_max(h, int(p.get("donchian_len", 20)))
        ind["bb_lo"], ind["bb_mid"], ind["bb_up"] = bb_ind(c, 20, 2.0)
        ind["kc_lo"], ind["kc_mid"], ind["kc_up"] = kc_ind(h, l, c, 20, 1.5)
        self.data[symbol] = ind
        self.state[symbol] = {
            "entry_px": 0.0, "stop_px": 0.0, "init_risk": 0.0,
            "highest": 0.0, "cool": 0,
        }

    def step(self, symbol, i, in_pos, can_enter):
        p = self.p
        ind = self.data[symbol]
        stt = self.state[symbol]
        h, l, c, o, v = ind["high"], ind["low"], ind["close"], ind["open"], ind["volume"]
        if not (np.isfinite(ind["atr"][i]) and np.isfinite(ind["ema50"][i]) and
                np.isfinite(ind["ema200"][i]) and np.isfinite(ind["adx"][i]) and
                np.isfinite(ind["vol_sma"][i]) and np.isfinite(ind["dc_upper"][i]) and i >= 1):
            return None
        # recent squeeze (kept for parity, not used in entry condition in source)
        _ = ((ind["bb_up"][i] < ind["kc_up"][i] and ind["bb_lo"][i] > ind["kc_lo"][i]) or
             (ind["bb_up"][i - 1] < ind["kc_up"][i - 1] and ind["bb_lo"][i - 1] > ind["kc_lo"][i - 1]))

        if in_pos:
            if h[i] > stt["highest"]:
                stt["highest"] = h[i]
            r_unit = stt["init_risk"]
            current_gain_r = safe_div(stt["highest"] - stt["entry_px"], r_unit, 0.0)
            if current_gain_r >= 1.5:
                lock_stop = stt["entry_px"] + 0.8 * r_unit
                if lock_stop > stt["stop_px"]:
                    stt["stop_px"] = lock_stop
            if current_gain_r >= 2.5:
                chand = stt["highest"] - p.get("trail_atr_mult", 1.8) * ind["atr"][i]
                if chand > stt["stop_px"]:
                    stt["stop_px"] = chand
            exit_signal = False
            fill = None
            reason = None
            stop = stt["stop_px"]
            if l[i] <= stop:
                exit_signal = True
                fill = stop if o[i] >= stop else o[i]
                reason = "STOP_LOSS"
            elif c[i] < ind["ema50"][i] and current_gain_r < 1.5:
                exit_signal = True
                fill = c[i]
                reason = "EMA50_EXIT"
            if exit_signal:
                stt["cool"] = int(p.get("cooldown_bars", 3))
                return ("EXIT", float(fill), reason)
            return None

        if stt["cool"] > 0:
            stt["cool"] -= 1
            return None
        trend_aligned = c[i] > ind["ema50"][i] and ind["ema50"][i] > ind["ema200"][i]
        strong_trend = ind["adx"][i] >= p.get("adx_min", 22.0) and ind["adx"][i] > ind["adx"][i - 1]
        breakout_ok = c[i] > ind["dc_upper"][i - 1] and v[i] >= ind["vol_sma"][i] * p.get("vol_mult", 1.3)
        not_overextended = (c[i] - ind["ema50"][i]) <= p.get("max_entry_ext_atr", 1.5) * ind["atr"][i]
        if not (trend_aligned and strong_trend and breakout_ok and not_overextended):
            return None
        entry = c[i]
        risk_dist = p.get("sl_atr_mult", 2.0) * ind["atr"][i]
        stop = entry - risk_dist
        if not (risk_dist > 0.0 and stop > 0.0):
            return None
        if not can_enter:
            return None
        stt["entry_px"] = entry
        stt["stop_px"] = stop
        stt["init_risk"] = risk_dist
        stt["highest"] = h[i]
        return ("ENTER", float(entry))



class MTFLogic(BaseLogic):
    """MTF 3-Tier strategies ported from Indie with strict anti-repainting.

    mode == "trend_v2_file": logic of /root/strategy/MTF-3-Tier-Trend-v2.md
        (pullback + impulse, ratchet +0.8R at +1.5R, EMA21(15m)-0.2ATR trail
        at +2.2R, exit on low<=stop or early_15m == 0).
    mode == "cascade_file": logic of /root/strategy/MTF-3-Tier-Cascade.md
        (Trend-Rider v2 code: ratchet +0.8R at +1.5R, wide trail at +2.5R
        with 2.4*ATR/EMA50(15m), tight EMA21(15m)-0.3ATR at +4.5R, exit on
        low<=stop or broken EMA50 15m).

    Anti-repaint: the 1H and 15m context is read on the CLOSED [1] candle of
    that context relative to the execution bar's decision time. Execution
    bar indicators use the closed execution bar [0].
    """

    def __init__(self, params, mode):
        super().__init__(params)
        self.mode = mode
        try:
            self.meta = json.load(open(os.path.join(CACHE_DIR, "metadata.json")))
        except Exception:
            self.meta = {}
        self.data = {}
        self.state = {}
        self.ctx15_offset = 0  # 0 = closed [1] 15m bar, 1 = one 15m bar earlier
        # ctx15_rule: "closed" = old formula (j15-1); "prev_open" = open_time T-15m;
        #             "fresh" = open_time T+45m (last 15m bar closed at bar T close)
        self.ctx15_rule = "closed"
        # ctx1h_rule: "prev" = open_time T-1h; "cur" = open_time T
        self.ctx1h_rule = "prev"

    def _price_factor(self, symbol):
        tick = None
        for c in self.meta.get("coins", []):
            if c.get("symbol") == symbol:
                tick = c.get("tickSize")
                break
        if not tick:
            return 1e8
        txt = f"{float(tick):.10f}".rstrip("0")
        dec = len(txt.split(".")[1]) if "." in txt else 0
        return float(10 ** dec)

    @staticmethod
    def _ctx_values(ctx, snr_period, price_factor):
        h, l, c = ctx["high"], ctx["low"], ctx["close"]
        out = {"ema21": ema(c, 21), "ema50": ema(c, 50)}
        n = len(c)
        s1 = np.full(n, np.nan)
        if snr_period > 0 and n > 2 * snr_period:
            win = np.lib.stride_tricks.sliding_window_view(l, snr_period)
            wmin = np.min(win, axis=1)  # wmin[j] = min(l[j:j+snr])
            # pivot low at idx confirmed at k = idx + snr
            ks = np.arange(2 * snr_period, n)
            idx = ks - snr_period
            is_piv = (l[idx] < wmin[idx - snr_period]) & (l[idx] < wmin[idx + 1])
            pk = ks[is_piv]
            pv = l[idx[is_piv]]
            if len(pk):
                pv = np.floor(pv * price_factor) / price_factor  # Indie truncate()
                pos = np.searchsorted(pk, np.arange(n), side="right") - 1
                valid = pos >= 0
                s1[valid] = pv[pos[valid]]
        out["s1"] = s1
        return out

    def prepare(self, symbol, data):
        p = self.p
        h, l, c, o, v = data["high"], data["low"], data["close"], data["open"], data["volume"]
        ind = dict(data)
        ind["atr"] = atr_ind(h, l, c, 14)
        ind["ema9"] = ema(c, 9)
        ind["ema21"] = ema(c, 21)
        ind["ema50"] = ema(c, 50)
        ind["rsi"] = rsi_ind(c, 14)
        ind["vol_sma"] = sma(v, 20)
        ind["dc_high20"] = rolling_max(h, 20)

        snr = int(p.get("snr_period", 10))
        pf = self._price_factor(symbol)
        n_exec = len(c)
        # Decision time of execution bar i = boundary right after its close.
        t_dec = ind["close_time"].astype(np.int64) + 1

        ctx15 = load_symbol(symbol, "15m")
        if ctx15 is not None:
            v15 = self._ctx_values(ctx15, snr, pf)
            if self.ctx15_rule in ("prev_open", "fresh", "prev_open_p30"):
                # Exact open_time match relative to execution bar open T.
                offset15 = {"prev_open": -900_000, "fresh": 2_700_000,
                            "prev_open_p30": 1_800_000}[self.ctx15_rule]
                target15 = ind["open_time"] + offset15
                ref15 = np.searchsorted(ctx15["open_time"], target15, side="left")
                inb = ref15 < len(ctx15["open_time"])
                ok = np.zeros(n_exec, dtype=bool)
                ok[inb] = ctx15["open_time"][ref15[inb]] == target15[inb]
                ref15 = np.where(ok, ref15, -1)
                valid = ok
            else:
                # current context bar j = last 15m bar with open < t_dec;
                # CLOSED [1] context bar = j - 1.
                j15 = np.searchsorted(ctx15["open_time"], t_dec, side="left") - 1
                ref15 = j15 - 1 - self.ctx15_offset
                valid = (ref15 >= 0) & (ref15 < len(ctx15["close"]))

            def take(arr):
                out = np.full(n_exec, np.nan)
                if np.any(valid):
                    out[valid] = arr[ref15[valid]]
                return out

            c15 = take(ctx15["close"])
            e21_15 = take(v15["ema21"])
            e50_15 = take(v15["ema50"])
            s1_15 = take(v15["s1"])
            ind["bull_15m"] = np.where((c15 > e21_15) & (e21_15 > e50_15), 1.0, 0.0)
            ind["early_15m"] = np.where(c15 > e21_15, 1.0, 0.0)
            ind["broken_ema50"] = np.where(c15 < e50_15, 1.0, 0.0)
            ind["s1_15"] = s1_15
            ind["ema21_15"] = e21_15
            ind["ema50_15"] = e50_15
        else:
            for k in ("bull_15m", "early_15m", "broken_ema50", "s1_15", "ema21_15", "ema50_15"):
                ind[k] = np.full(n_exec, np.nan)

        ctx1h = load_symbol(symbol, "1h")
        if ctx1h is not None:
            v1h = self._ctx_values(ctx1h, snr, pf)
            # ctx1h_rule: prev -> T-1h (same as old j1h-1), cur -> T
            target1h = ind["open_time"] + (-3_600_000 if self.ctx1h_rule == "prev" else 0)
            ref1h = np.searchsorted(ctx1h["open_time"], target1h, side="left")
            inb1 = ref1h < len(ctx1h["open_time"])
            ok1 = np.zeros(n_exec, dtype=bool)
            ok1[inb1] = ctx1h["open_time"][ref1h[inb1]] == target1h[inb1]
            ref1h = np.where(ok1, ref1h, -1)
            valid1 = ok1
            c1h = np.full(n_exec, np.nan)
            e21_1h = np.full(n_exec, np.nan)
            e50_1h = np.full(n_exec, np.nan)
            if np.any(valid1):
                c1h[valid1] = ctx1h["close"][ref1h[valid1]]
                e21_1h[valid1] = v1h["ema21"][ref1h[valid1]]
                e50_1h[valid1] = v1h["ema50"][ref1h[valid1]]
            bull_1h = np.where(c1h > e21_1h,
                               np.where(c1h > e50_1h, 1.0, 0.5), 0.0)
            ind["bull_1h"] = bull_1h
        else:
            ind["bull_1h"] = np.zeros(n_exec)

        self.data[symbol] = ind
        self.state[symbol] = {
            "entry_px": 0.0, "stop_px": 0.0, "init_risk": 0.0,
            "highest": 0.0, "cool": 0,
        }

    def step(self, symbol, i, in_pos, can_enter):
        p = self.p
        ind = self.data[symbol]
        stt = self.state[symbol]
        o, h, l, c, v = ind["open"], ind["high"], ind["low"], ind["close"], ind["volume"]
        atr, ema9, ema21, ema50 = ind["atr"], ind["ema9"], ind["ema21"], ind["ema50"]
        rsi, vol_sma, dc = ind["rsi"], ind["vol_sma"], ind["dc_high20"]

        if in_pos:
            if h[i] > stt["highest"]:
                stt["highest"] = float(h[i])
            r_unit = stt["init_risk"]
            gain_r = safe_div(stt["highest"] - stt["entry_px"], r_unit, 0.0)
            stop = stt["stop_px"]
            ema21_15 = float(ind["ema21_15"][i])
            ema50_15 = float(ind["ema50_15"][i])
            early15 = float(ind["early_15m"][i])
            broken50 = float(ind["broken_ema50"][i])

            if gain_r >= 1.5:
                lock_sl = stt["entry_px"] + 0.8 * r_unit
                if lock_sl > stop:
                    stop = lock_sl

            if self.mode == "trend_v2_file":
                if gain_r >= 2.2 and np.isfinite(ema21_15):
                    trail_sl = ema21_15 - 0.2 * atr[i]
                    if trail_sl > stop:
                        stop = trail_sl
            else:
                if gain_r >= 2.5:
                    chandelier = stt["highest"] - p.get("trail_atr_mult", 2.4) * atr[i]
                    struct_trail = chandelier
                    if np.isfinite(ema50_15):
                        struct_trail = min(chandelier, ema50_15)
                    if struct_trail > stop:
                        stop = struct_trail
                if gain_r >= 4.5 and np.isfinite(ema21_15):
                    tight = ema21_15 - 0.3 * atr[i]
                    if tight > stop:
                        stop = tight
            stt["stop_px"] = float(stop)

            exit_sig = False
            fill = None
            reason = None
            if np.isfinite(atr[i]) and np.isfinite(stop) and l[i] <= stop:
                fill = stop if o[i] >= stop else o[i]
                reason = "STOP_OR_TRAIL"
                exit_sig = True
            elif self.mode == "trend_v2_file":
                if early15 == 0.0:
                    fill = float(c[i])
                    reason = "CTX15_EARLY_EMA21_BREAK"
                    exit_sig = True
            else:
                if broken50 == 1.0:
                    fill = float(c[i])
                    reason = "CTX15_BROKEN_EMA50"
                    exit_sig = True
            if exit_sig:
                stt["cool"] = int(p.get("cooldown", 2))
                return ("EXIT", float(fill), reason)
            return None

        # flat
        if stt["cool"] > 0:
            stt["cool"] -= 1
            return None
        if i < 2:
            return None
        need = (atr[i], ema9[i], ema21[i], ema21[i - 1], ema50[i], rsi[i],
                vol_sma[i], dc[i - 1], dc[i - 2])
        if not all(np.isfinite(x) for x in need):
            return None

        bull_1h = float(ind["bull_1h"][i])
        bull15 = float(ind["bull_15m"][i])
        early15 = float(ind["early_15m"][i])
        s1_15 = float(ind["s1_15"][i])

        htf_aligned = (bull_1h == 1.0) and (bull15 == 1.0)
        touched_ema = (l[i] <= ema21[i]) or (l[i - 1] <= ema21[i - 1])
        bull_reclaim = (c[i] > ema9[i]) and (c[i] > ema21[i]) and (c[i] > o[i])
        ltf_trend = (ema21[i] > ema50[i]) and (rsi[i] >= 45.0) and (rsi[i] <= 66.0)
        pullback_entry = htf_aligned and ltf_trend and touched_ema and bull_reclaim

        c_range = h[i] - l[i]
        c_body = c[i] - o[i]
        strong_candle = (c_range > 0.0) and (c_body > 0.0) and (safe_div(c_body, c_range, 0.0) >= 0.55)
        vol_spike = v[i] >= (vol_sma[i] * p.get("vol_pump_mult", 2.2))
        breakout_20 = (c[i] > dc[i - 1]) and (c[i - 1] <= dc[i - 2])
        impulse_entry = (bull_1h >= 0.5) and (early15 == 1.0) and breakout_20 and vol_spike and strong_candle

        if not (pullback_entry or impulse_entry):
            return None

        entry = float(c[i])
        atr_stop = entry - p.get("atr_sl_mult", 1.6) * atr[i]
        raw_sl = atr_stop
        if np.isfinite(s1_15) and s1_15 < entry and not impulse_entry:
            raw_sl = max(atr_stop, s1_15 - 0.2 * atr[i])
        stop = max(raw_sl, entry * (1.0 - p.get("max_sl_pct", 2.0) / 100.0))
        risk_dist = entry - stop
        sl_pct = safe_div(risk_dist, entry, 0.0) * 100.0
        if not (sl_pct >= p.get("min_sl_pct", 0.4) and risk_dist > 0.0):
            return None
        if not can_enter:
            return None
        stt["entry_px"] = entry
        stt["stop_px"] = float(stop)
        stt["init_risk"] = float(risk_dist)
        stt["highest"] = float(h[i])
        return ("ENTER", entry)


def make_logic(strategy_path, params):
    stem = os.path.basename(strategy_path).lower()
    if "smarter" in stem or "snr" in stem:
        return SnRLogic(params), "Smarter-SnR-BreakUpper"
    if "volatility" in stem or "breakout" in stem:
        return VolBreakoutLogic(params), "Volatility-Breakout"
    if "confluence" in stem:
        return SMCLogic(params, "smc_confluence"), "Confluence-Scalper"
    if "consistent" in stem:
        return SMCLogic(params, "smc_consistent"), "Consistent-Scalper-45m-1h"
    if "multi-coin" in stem or "day-trader" in stem:
        return SMCLogic(params, "smc_daytrader"), "Multi-Coin-Day-Trader-1H"
    if "s3" in stem or "balanced" in stem:
        return SMCLogic(params, "smc_s3"), "s3-Balanced-Freq"
    if "mtf-3-tier-trend-v2" in stem:
        return MTFLogic(params, "trend_v2_file"), "MTF-3-Tier-Trend-v2"
    if "mtf-3-tier-cascade" in stem:
        return MTFLogic(params, "cascade_file"), "MTF-3-Tier-Cascade"
    raise ValueError(f"Unknown strategy file: {strategy_path}")


# ---------------------------------------------------------------- simulation

def simulate(logic, symbols, tf):
    data_map = {}
    for sym in symbols:
        d = load_symbol(sym, tf)
        if d is not None:
            data_map[sym] = d
            logic.prepare(sym, d)
    if not data_map:
        return None
    events = {}
    for sym, d in data_map.items():
        ot = d["open_time"]
        for i in range(len(ot)):
            events.setdefault(int(ot[i]), []).append((sym, i))
    times = sorted(events.keys())
    positions = {}
    trades = []
    equity_curve = []
    last_price = {}
    bars_held = {}
    cash = INITIAL_CAPITAL
    max_concurrent = 0

    def close_pos(sym, price, ts, reason):
        nonlocal cash
        pos = positions.pop(sym)
        proceeds = pos["qty"] * price
        exit_fee = proceeds * FEE
        cash += proceeds - exit_fee
        pnl = proceeds - exit_fee - pos["entry_cost"]
        trades.append({
            "symbol": sym,
            "tf": tf,
            "entry_time": pos["entry_time"],
            "exit_time": ts,
            "entry_price": pos["entry_price"],
            "exit_price": price,
            "qty": pos["qty"],
            "entry_fee": pos["entry_fee"],
            "exit_fee": exit_fee,
            "fees": pos["entry_fee"] + exit_fee,
            "pnl": pnl,
            "pnl_pct": (pnl / pos["entry_cost"] * 100.0) if pos["entry_cost"] else 0.0,
            "hold_bars": bars_held.get(sym, 0),
            "exit_reason": reason,
        })

    for ts in times:
        for sym, i in events[ts]:
            last_price[sym] = float(data_map[sym]["close"][i])
            in_pos = sym in positions
            if in_pos:
                bars_held[sym] = bars_held.get(sym, 0) + 1
            can_enter = (not in_pos) and len(positions) < MAX_POS and cash >= ALLOC - 1e-9
            sig = logic.step(sym, i, in_pos, can_enter)
            if sig is None:
                continue
            if sig[0] == "ENTER" and (not in_pos) and len(positions) < MAX_POS and cash >= ALLOC - 1e-9:
                price = sig[1]
                notional = ALLOC / (1.0 + FEE)  # total cost including entry fee = $100
                entry_fee = notional * FEE
                cost = notional + entry_fee
                qty = notional / price
                cash -= cost
                positions[sym] = {
                    "qty": qty,
                    "entry_price": price,
                    "entry_cost": cost,
                    "entry_fee": entry_fee,
                    "entry_time": ts,
                }
                bars_held[sym] = 0
                if len(positions) > max_concurrent:
                    max_concurrent = len(positions)
            elif sig[0] == "EXIT" and in_pos:
                close_pos(sym, sig[1], ts, sig[2])
        eq = cash + sum(positions[s]["qty"] * last_price[s] for s in positions)
        equity_curve.append((ts, eq))

    # close remaining at last price
    final_ts = times[-1]
    for sym in list(positions.keys()):
        close_pos(sym, last_price.get(sym, positions[sym]["entry_price"]), final_ts, "END_OF_DATA")
    if equity_curve:
        equity_curve[-1] = (final_ts, cash)
    return {
        "trades": trades,
        "equity_curve": equity_curve,
        "final_equity": cash,
        "max_concurrent": max_concurrent,
        "start_ts": times[0],
        "end_ts": final_ts,
    }


# ---------------------------------------------------------------- stats/report

def compute_metrics(res, tf):
    trades = res["trades"]
    eq = np.array([x[1] for x in res["equity_curve"]], dtype=float)
    ts = [x[0] for x in res["equity_curve"]]
    final_eq = res["final_equity"]
    net_pnl = final_eq - INITIAL_CAPITAL
    total_ret = net_pnl / INITIAL_CAPITAL * 100.0
    n = len(trades)
    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    gp = sum(t["pnl"] for t in wins)
    gl = -sum(t["pnl"] for t in losses)
    pf = gp / gl if gl > 0 else (float("inf") if gp > 0 else 0.0)
    avg_win = gp / len(wins) if wins else 0.0
    avg_loss = -gl / len(losses) if losses else 0.0
    expectancy = net_pnl / n if n else 0.0
    total_fees = sum(t["fees"] for t in trades)
    avg_hold = sum(t["hold_bars"] for t in trades) / n if n else 0.0
    largest_win = max([t["pnl"] for t in trades], default=0.0)
    largest_loss = min([t["pnl"] for t in trades], default=0.0)

    # drawdown
    peak = eq[0] if len(eq) else INITIAL_CAPITAL
    peak_ts = ts[0] if ts else 0
    max_dd = 0.0
    max_dd_usd = 0.0
    dd_peak_ts = peak_ts
    dd_trough_ts = peak_ts
    for k in range(len(eq)):
        if eq[k] > peak:
            peak = eq[k]
            peak_ts = ts[k]
        dd = (peak - eq[k]) / peak * 100.0 if peak > 0 else 0.0
        if dd > max_dd:
            max_dd = dd
            max_dd_usd = peak - eq[k]
            dd_peak_ts = peak_ts
            dd_trough_ts = ts[k]

    # monthly returns
    monthly = {}
    if ts:
        month_last = {}
        for k, t in enumerate(ts):
            dt = datetime.fromtimestamp(t / 1000.0, tz=timezone.utc)
            key = f"{dt.year}-{dt.month:02d}"
            month_last[key] = eq[k]
        prev = INITIAL_CAPITAL
        for key in sorted(month_last.keys()):
            monthly[key] = (month_last[key] / prev - 1.0) * 100.0 if prev else 0.0
            prev = month_last[key]
    pos_months = sum(1 for v in monthly.values() if v > 0)
    neg_months = sum(1 for v in monthly.values() if v < 0)
    best_month = max(monthly.values()) if monthly else 0.0
    worst_month = min(monthly.values()) if monthly else 0.0
    avg_month = sum(monthly.values()) / len(monthly) if monthly else 0.0

    return {
        "tf": tf,
        "final_equity": final_eq,
        "net_pnl": net_pnl,
        "total_return_pct": total_ret,
        "trades": n,
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": (len(wins) / n * 100.0) if n else 0.0,
        "gross_profit": gp,
        "gross_loss": gl,
        "profit_factor": pf,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "expectancy": expectancy,
        "largest_win": largest_win,
        "largest_loss": largest_loss,
        "avg_hold_bars": avg_hold,
        "total_fees": total_fees,
        "max_concurrent": res["max_concurrent"],
        "max_dd_pct": max_dd,
        "max_dd_usd": max_dd_usd,
        "dd_peak_ts": dd_peak_ts,
        "dd_trough_ts": dd_trough_ts,
        "monthly": monthly,
        "pos_months": pos_months,
        "neg_months": neg_months,
        "best_month": best_month,
        "worst_month": worst_month,
        "avg_month": avg_month,
        "start_ts": res["start_ts"],
        "end_ts": res["end_ts"],
    }


def fmt_ts(ms):
    if not ms:
        return "-"
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d %H:%M")


def fmt_ts_short(ms):
    if not ms:
        return "-"
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")


def fmt_money(x):
    return f"${x:,.2f}"


def fmt_pct(x):
    if not math.isfinite(x):
        return "inf"
    return f"{x:.2f}%"


def fmt_num(x, d=2):
    if not math.isfinite(x):
        return "inf"
    return f"{x:,.{d}f}"


def per_coin_stats(trades, symbols):
    out = {}
    for sym in symbols:
        ts = [t for t in trades if t["symbol"] == sym]
        n = len(ts)
        w = sum(1 for t in ts if t["pnl"] > 0)
        out[sym] = {
            "trades": n,
            "wins": w,
            "win_rate": (w / n * 100.0) if n else 0.0,
            "net_pnl": sum(t["pnl"] for t in ts),
            "fees": sum(t["fees"] for t in ts),
            "avg_hold": sum(t["hold_bars"] for t in ts) / n if n else 0.0,
            "best": max([t["pnl"] for t in ts], default=0.0),
            "worst": min([t["pnl"] for t in ts], default=0.0),
        }
    return out


def build_report(strategy_path, strategy_name, params, title, symbols, meta, results_by_tf, metrics_by_tf):
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    start_ms = meta.get("start_ms")
    end_ms = meta.get("end_ms")
    lines = []
    A = lines.append
    A(f"# Backtest Report — {title or strategy_name}")
    A("")
    A(f"- Strategy file: `{strategy_path}`")
    A(f"- Generated: {generated}")
    A(f"- Data cache: `{CACHE_DIR}` — {len(symbols)} coins, 365 days closed candles")
    A(f"- Period: {fmt_ts_short(start_ms)} to {fmt_ts_short(end_ms)} (UTC)")
    A(f"- Coins: {', '.join(symbols)}")
    A(f"- Simulation: Shared wallet ${INITIAL_CAPITAL:,.2f}; fixed ${ALLOC:,.2f} per entry (entry fee included); "
      f"max 1 position/coin; max {MAX_POS} positions; cost 0.30% round-trip (0.20% Binance fee + 0.10% slippage = 0.15% per side); closed candles only.")
    A("- Params (from strategy file): " + ", ".join(f"`{k}={v}`" for k, v in sorted(params.items())))
    A("")
    A("## Blok 1 — Ringkasan Performa")
    A("")
    A("| Timeframe | Final Equity | Net PnL | Total Return | Trades | Win Rate | Profit Factor | Max DD |")
    A("|---|---:|---:|---:|---:|---:|---:|---:|")
    tfs_present = [tf for tf in TIMEFRAMES if tf in metrics_by_tf]
    for tf in tfs_present:
        m = metrics_by_tf[tf]
        A(f"| {TF_LABEL[tf]} | {fmt_money(m['final_equity'])} | {fmt_money(m['net_pnl'])} | "
          f"{fmt_pct(m['total_return_pct'])} | {m['trades']} | {fmt_pct(m['win_rate'])} | "
          f"{fmt_num(m['profit_factor'])} | {fmt_pct(m['max_dd_pct'])} |")
    if tfs_present:
        best = max(tfs_present, key=lambda x: metrics_by_tf[x]["total_return_pct"])
        A("")
        A(f"**Best timeframe by total return:** {TF_LABEL[best]} "
          f"({fmt_pct(metrics_by_tf[best]['total_return_pct'])}, final equity {fmt_money(metrics_by_tf[best]['final_equity'])}).")
    A("")
    A("## Blok 2 — Analisis Transaksi")
    A("")
    A("| TF | Trades | Wins | Losses | Win Rate | Gross Profit | Gross Loss | Profit Factor | Avg Win | Avg Loss | Expectancy | Largest Win | Largest Loss | Avg Hold (bars) | Fees | Max Pos |")
    A("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for tf in tfs_present:
        m = metrics_by_tf[tf]
        A(f"| {TF_LABEL[tf]} | {m['trades']} | {m['wins']} | {m['losses']} | {fmt_pct(m['win_rate'])} | "
          f"{fmt_money(m['gross_profit'])} | {fmt_money(m['gross_loss'])} | {fmt_num(m['profit_factor'])} | "
          f"{fmt_money(m['avg_win'])} | {fmt_money(m['avg_loss'])} | {fmt_money(m['expectancy'])} | "
          f"{fmt_money(m['largest_win'])} | {fmt_money(m['largest_loss'])} | {fmt_num(m['avg_hold_bars'],1)} | "
          f"{fmt_money(m['total_fees'])} | {m['max_concurrent']} |")
    if tfs_present:
        best = max(tfs_present, key=lambda x: metrics_by_tf[x]["total_return_pct"])
        trades = sorted(results_by_tf[best]["trades"], key=lambda t: t["pnl"], reverse=True)
        A("")
        A(f"### Top 5 & Bottom 5 Trades — {TF_LABEL[best]}")
        A("")
        A("| Side | Symbol | Entry Time | Exit Time | Entry | Exit | PnL | PnL % | Hold | Exit Reason |")
        A("|---|---|---|---|---:|---:|---:|---:|---:|---|")
        for label, subset in (("Best", trades[:5]), ("Worst", list(reversed(trades[-5:])))):
            for t in subset:
                A(f"| {label} | {t['symbol']} | {fmt_ts(t['entry_time'])} | {fmt_ts(t['exit_time'])} | "
                  f"{t['entry_price']:.6g} | {t['exit_price']:.6g} | {fmt_money(t['pnl'])} | "
                  f"{fmt_pct(t['pnl_pct'])} | {t['hold_bars']} | {t['exit_reason']} |")
    A("")
    A("## Blok 3 — Risiko, Drawdown & Konsistensi Bulanan")
    A("")
    A("| TF | Final Equity | Total Return | Max DD % | Max DD $ | DD Peak | DD Trough | Positive Months | Negative Months | Best Month | Worst Month | Avg Month |")
    A("|---|---:|---:|---:|---:|---|---|---:|---:|---:|---:|---:|")
    for tf in tfs_present:
        m = metrics_by_tf[tf]
        A(f"| {TF_LABEL[tf]} | {fmt_money(m['final_equity'])} | {fmt_pct(m['total_return_pct'])} | "
          f"{fmt_pct(m['max_dd_pct'])} | {fmt_money(m['max_dd_usd'])} | {fmt_ts_short(m['dd_peak_ts'])} | "
          f"{fmt_ts_short(m['dd_trough_ts'])} | {m['pos_months']} | {m['neg_months']} | "
          f"{fmt_pct(m['best_month'])} | {fmt_pct(m['worst_month'])} | {fmt_pct(m['avg_month'])} |")
    all_months = sorted(set().union(*[set(metrics_by_tf[tf]["monthly"].keys()) for tf in tfs_present])) if tfs_present else []
    if all_months:
        A("")
        A("### Monthly Returns (%)")
        A("")
        A("| Month | " + " | ".join(TF_LABEL[tf] for tf in tfs_present) + " |")
        A("|---|" + "---:|" * len(tfs_present))
        for mo in all_months:
            vals = []
            for tf in tfs_present:
                v = metrics_by_tf[tf]["monthly"].get(mo)
                vals.append(fmt_pct(v) if v is not None else "-")
            A(f"| {mo} | " + " | ".join(vals) + " |")
    A("")
    A("## Blok 4 — Peringkat Timeframe & Rincian 20 Koin")
    A("")
    A("### Peringkat Timeframe")
    A("")
    A("| Rank | Timeframe | Total Return | Final Equity | Trades | Win Rate | Profit Factor | Max DD |")
    A("|---:|---|---:|---:|---:|---:|---:|---:|")
    ranked = sorted(tfs_present, key=lambda x: metrics_by_tf[x]["total_return_pct"], reverse=True)
    for rank, tf in enumerate(ranked, 1):
        m = metrics_by_tf[tf]
        A(f"| {rank} | {TF_LABEL[tf]} | {fmt_pct(m['total_return_pct'])} | {fmt_money(m['final_equity'])} | "
          f"{m['trades']} | {fmt_pct(m['win_rate'])} | {fmt_num(m['profit_factor'])} | {fmt_pct(m['max_dd_pct'])} |")
    for tf in tfs_present:
        pc = per_coin_stats(results_by_tf[tf]["trades"], symbols)
        A("")
        A(f"### Rincian 20 Koin — {TF_LABEL[tf]}")
        A("")
        A("| Symbol | Trades | Wins | Win Rate | Net PnL | Fees | Avg Hold (bars) | Best Trade | Worst Trade |")
        A("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        for sym in sorted(symbols, key=lambda s: pc[s]["net_pnl"], reverse=True):
            s = pc[sym]
            A(f"| {sym} | {s['trades']} | {s['wins']} | {fmt_pct(s['win_rate'])} | {fmt_money(s['net_pnl'])} | "
              f"{fmt_money(s['fees'])} | {fmt_num(s['avg_hold'], 1)} | {fmt_money(s['best'])} | {fmt_money(s['worst'])} |")
    A("")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- main

def parse_strategy_file(path):
    text = open(path, "r", encoding="utf-8").read()
    params = {}
    pat = re.compile(r"@param\.(float|int|bool|str)\('([^']+)',\s*default=([^,\)]+)")
    for m in pat.finditer(text):
        typ, name, raw = m.groups()
        raw = raw.strip()
        try:
            if typ == "float":
                val = float(raw)
            elif typ == "int":
                val = int(float(raw))
            elif typ == "bool":
                val = raw == "True"
            else:
                val = raw.strip().strip("'\"")
        except Exception:
            val = raw
        params[name] = val
    mt = re.search(r"@strategy\('([^']+)'", text)
    title = mt.group(1) if mt else os.path.basename(path)
    return params, title


def main():
    ap = argparse.ArgumentParser(description="Run 20-coin shared-wallet backtest for one strategy file.")
    ap.add_argument("--strategy", required=True, help="Path or name of strategy .md file (resolved from ./strategies/)")
    ap.add_argument("--symbols", default=None, help="Optional comma-separated subset (debug only)")
    ap.add_argument("--timeframes", default=None, help="Optional comma-separated subset (debug only)")
    args = ap.parse_args()

    if not os.path.isfile(args.strategy):
        print(f"FAIL: strategy file not found: {args.strategy}")
        sys.exit(2)
    if not os.path.exists(os.path.join(CACHE_DIR, "metadata.json")):
        print(f"FAIL: cache metadata not found: {CACHE_DIR}/metadata.json")
        sys.exit(2)

    meta = json.load(open(os.path.join(CACHE_DIR, "metadata.json")))
    all_symbols = [c["symbol"] for c in meta["coins"]]
    if args.symbols:
        symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
    else:
        symbols = all_symbols
    tfs = TIMEFRAMES if not args.timeframes else [s.strip() for s in args.timeframes.split(",") if s.strip()]

    params, title = parse_strategy_file(args.strategy)
    logic, strategy_name = make_logic(args.strategy, params)
    results_by_tf = {}
    metrics_by_tf = {}
    for tf in tfs:
        t0 = time.time()
        res = simulate(logic, symbols, tf)
        if res is None:
            continue
        results_by_tf[tf] = res
        metrics_by_tf[tf] = compute_metrics(res, tf)
        print(f"PASS {strategy_name} {TF_LABEL[tf]}: return={metrics_by_tf[tf]['total_return_pct']:.2f}% "
              f"trades={metrics_by_tf[tf]['trades']} maxDD={metrics_by_tf[tf]['max_dd_pct']:.2f}% "
              f"({time.time()-t0:.1f}s)", flush=True)

    if not metrics_by_tf:
        print("FAIL: no results (cache missing files for requested symbols/timeframes)")
        sys.exit(3)

    report = build_report(args.strategy, strategy_name, params, title, symbols, meta, results_by_tf, metrics_by_tf)
    os.makedirs(OUT_DIR, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.strategy))[0]
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem)
    out_path = os.path.join(OUT_DIR, f"bt_{stem}_1y.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"REPORT {out_path}", flush=True)


if __name__ == "__main__":
    main()
