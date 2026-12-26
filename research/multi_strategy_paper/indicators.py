"""Indicator helpers matching the Indie series semantics used by the strategy files.

Closed-bar only: inputs come from BinancePublicClient.get_klines() frames which
already drop every candle not closed by as_of.
"""
from __future__ import annotations

import math

import numpy as np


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


def atr(high, low, close, n=14):
    high = np.asarray(high, dtype=float)
    low = np.asarray(low, dtype=float)
    close = np.asarray(close, dtype=float)
    tr = np.full(len(close), np.nan)
    if len(close) == 0:
        return tr
    tr[0] = high[0] - low[0]
    for i in range(1, len(close)):
        tr[i] = max(
            high[i] - low[i],
            abs(high[i] - close[i - 1]),
            abs(low[i] - close[i - 1]),
        )
    return rma(tr, n)


def rsi(close, n=14):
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
            out[i] = 100.0 - 100.0 / (1.0 + ag[i] / al[i])
    return out


def price_factor_from_tick(tick_size: float | None) -> float:
    """10^price_precision, matching Indie self.info.price_precision."""
    if not tick_size or tick_size <= 0 or not math.isfinite(tick_size):
        return 1e8
    txt = f"{float(tick_size):.10f}".rstrip("0")
    decimals = len(txt.split(".")[1]) if "." in txt else 0
    return float(10 ** decimals)


def truncate_tick(value: float, tick_size: float) -> float:
    """Indie truncate() at the instrument price precision (tick-aligned floor)."""
    if value is None or not math.isfinite(value):
        return float("nan")
    factor = price_factor_from_tick(tick_size)
    return math.floor(value * factor) / factor


def pivot_low_series(low, snr_period: int, tick_size: float | None):
    """Indie PivotHighLow(low, snr, snr) main output, held forward like Var.

    A pivot low at index idx is confirmed at index idx + snr when it is strictly
    lower than the snr lows before and the snr lows after it.
    """
    low = np.asarray(low, dtype=float)
    n = len(low)
    s1 = np.full(n, np.nan)
    snr = int(snr_period)
    if snr <= 0 or n <= 2 * snr:
        return s1
    win = np.lib.stride_tricks.sliding_window_view(low, snr)
    wmin = np.min(win, axis=1)
    ks = np.arange(2 * snr, n)
    idx = ks - snr
    is_pivot = (low[idx] < wmin[idx - snr]) & (low[idx] < wmin[idx + 1])
    pk = ks[is_pivot]
    pv = low[idx[is_pivot]]
    if len(pk):
        factor = price_factor_from_tick(tick_size)
        pv = np.floor(pv * factor) / factor
        pos = np.searchsorted(pk, np.arange(n), side="right") - 1
        valid = pos >= 0
        s1[valid] = pv[pos[valid]]
    return s1


def safe_div(a: float, b: float, default: float = 0.0) -> float:
    try:
        if b == 0 or not math.isfinite(b):
            return default
        value = a / b
        return value if math.isfinite(value) else default
    except Exception:
        return default
