"""Python port of Tradoor's three-drives pattern scan (closed bars only).

Source of truth (VPS 217.216.109.127, read on 1 Jan 2027):
  - /srv/apps/tradoor/bins/server/src/drives.rs   (rules, found, levels, outcome)
  - /srv/apps/tradoor/crates/core/src/indicators/{momentum,pivots,volatility,series}.rs

Tradoor scans three pushes to one rising line (bearish) or three lower lows
along a falling line (bullish), waits for Stochastic RSI to turn, and scores
the pattern 0-100. Only closed bars are read and every series is causal, so
the result at bar `last` never uses a later bar.

The bullish search runs on the mirrored bars (highs and lows swapped, every
price negated), which turns RSI and Stochastic RSI into 100 - themselves, so
one search serves both sides.

This module is pure Python (no pandas / numpy required) and does not fetch
market data. Callers pass a list of candle mappings with keys:
  open_time (ms), open, high, low, close, volume
  optional: quote_volume, taker_buy (taker buy base volume, Binance only)
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any, Iterable, Mapping, Sequence

# ---- rules (drives.rs constants) -------------------------------------------
PIVOT_LEFT = 5
PIVOT_RIGHT = 2
MIN_GAP = 6
MAX_SPAN = 240
PULLBACK_ATR = 2.0
RETRACE = 0.382
CLEAR_ATR = 0.5
LINE_ATR = 0.5
ALIGN_ATR = 1.0
FIT_ATR = 0.6
DRIVE_RSI = 75.0
ENTRY_RSI = 65.0
BREAK_ATR = 1.0
WAIT_BARS = 12
KEEP_BARS = 12
OVERBOUGHT = 80.0
LOOK_BACK = 16

# ---- live plan (FibAtr) -----------------------------------------------------
FIB_TAKES = (0.382, 0.618, 1.0)
STOP_ATR = 1.5
OUTCOME_BARS = 24
TAKE_SHARES = (0.5, 0.25, 0.25)

H4_RULES = {"retrace": RETRACE, "beside": False}
LONGER_RULES = {"retrace": 0.30, "beside": True}


@dataclass(frozen=True)
class Pivot:
    index: int
    value: float
    confirmed_at: int


@dataclass(frozen=True)
class Point:
    index: int
    at: int
    price: float


@dataclass(frozen=True)
class Push:
    usd: float
    share: float


@dataclass
class Found:
    side: str
    drives: list[Point]
    turn: Point | None
    divergence: bool
    score: int
    extreme: float
    pullback: float
    atr: float
    delta_divergence: bool | None = None
    delta_against: bool | None = None
    pushes: list[Push] | None = None
    fit: float = 0.0


@dataclass(frozen=True)
class Shape:
    a: int
    b: int
    z: int
    fit: float
    pullback: float
    atr: float


@dataclass
class Levels:
    tp: tuple[float, float, float]
    sl: float


@dataclass
class Outcome:
    result: str
    bars: int = 0
    ret: float = 0.0
    best: float = 0.0
    worst: float = 0.0


@dataclass
class Candle:
    open_time: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_volume: float | None = None
    taker_buy: float | None = None


def _candles(rows: Iterable[Mapping[str, Any]]) -> list[Candle]:
    out: list[Candle] = []
    for row in rows:
        out.append(
            Candle(
                open_time=int(row["open_time"]),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row.get("volume") or 0.0),
                quote_volume=(
                    float(row["quote_volume"])
                    if row.get("quote_volume") not in (None, "")
                    else None
                ),
                taker_buy=(
                    float(row["taker_buy"])
                    if row.get("taker_buy") not in (None, "")
                    else None
                ),
            )
        )
    return out


# ---- indicators (crates/core/src/indicators) -------------------------------
def _sma(src: Sequence[float | None], length: int) -> list[float | None]:
    out: list[float | None] = [None] * len(src)
    total = 0.0
    run = 0
    since_resync = 0
    for i, v in enumerate(src):
        if v is None:
            total = 0.0
            run = 0
            since_resync = 0
            continue
        total += v
        run += 1
        if run > length:
            total -= src[i - length] or 0.0
            run = length
        if run < length:
            continue
        since_resync += 1
        if since_resync >= length:
            total = sum(x for x in src[i + 1 - length : i + 1] if x is not None)
            since_resync = 0
        out[i] = total / float(length)
    return out


def _exp_smooth(
    src: Sequence[float | None], length: int, alpha: float
) -> list[float | None]:
    out: list[float | None] = [None] * len(src)
    prev: float | None = None
    total = 0.0
    run = 0
    for i, v in enumerate(src):
        if v is None:
            prev = None
            total = 0.0
            run = 0
            continue
        if prev is None:
            total += v
            run += 1
            if run == length:
                seed = total / float(length)
                prev = seed
                out[i] = seed
        else:
            nxt = alpha * v + (1.0 - alpha) * prev
            prev = nxt
            out[i] = nxt
    return out


def _ema(src: Sequence[float | None], length: int) -> list[float | None]:
    return _exp_smooth(src, length, 2.0 / (length + 1.0))


def _rma(src: Sequence[float | None], length: int) -> list[float | None]:
    return _exp_smooth(src, length, 1.0 / float(length))


def _rolling_extreme(
    src: Sequence[float | None], length: int, want_max: bool
) -> list[float | None]:
    out: list[float | None] = [None] * len(src)
    run = 0
    for i, v in enumerate(src):
        if v is None:
            run = 0
            continue
        run = min(run + 1, length)
        if run < length:
            continue
        window = [x for x in src[i + 1 - length : i + 1] if x is not None]
        out[i] = max(window) if want_max else min(window)
    return out


def _rsi(src: Sequence[float | None], length: int) -> list[float | None]:
    diff: list[float | None] = [None] * len(src)
    for i in range(1, len(src)):
        if src[i] is not None and src[i - 1] is not None:
            diff[i] = src[i] - src[i - 1]  # type: ignore[operator]
    gains: list[float | None] = [None if d is None else max(d, 0.0) for d in diff]
    losses: list[float | None] = [None if d is None else max(-d, 0.0) for d in diff]
    avg_gain = _rma(gains, length)
    avg_loss = _rma(losses, length)
    out: list[float | None] = [None] * len(src)
    for i in range(len(src)):
        g, l = avg_gain[i], avg_loss[i]
        if g is None or l is None:
            continue
        if l == 0.0:
            out[i] = 100.0
        elif g == 0.0:
            out[i] = 0.0
        else:
            out[i] = 100.0 - 100.0 / (1.0 + g / l)
    return out


def _stoch_rsi(
    src: Sequence[float | None],
    rsi_len: int = 14,
    stoch_len: int = 14,
    smooth_k: int = 3,
    smooth_d: int = 3,
) -> tuple[list[float | None], list[float | None], list[float | None]]:
    r = _rsi(src, rsi_len)
    hi = _rolling_extreme(r, stoch_len, True)
    lo = _rolling_extreme(r, stoch_len, False)
    raw: list[float | None] = [None] * len(src)
    for i in range(len(src)):
        v, h, l = r[i], hi[i], lo[i]
        if v is not None and h is not None and l is not None and h != l:
            raw[i] = 100.0 * (v - l) / (h - l)
    k = [None if v is None else min(100.0, max(0.0, v)) for v in _sma(raw, smooth_k)]
    d = [None if v is None else min(100.0, max(0.0, v)) for v in _sma(k, smooth_d)]
    return raw, k, d


def _atr(series: Sequence[Candle], length: int = 14) -> list[float | None]:
    tr: list[float | None] = []
    for i, k in enumerate(series):
        if i == 0:
            tr.append(k.high - k.low)
        else:
            prev = series[i - 1].close
            tr.append(max(k.high - k.low, abs(k.high - prev), abs(k.low - prev)))
    return _rma(tr, length)


def _pivot_highs(
    src: Sequence[float | None], left: int, right: int
) -> list[Pivot]:
    out: list[Pivot] = []
    n = len(src)
    if n <= right:
        return out
    for i in range(left, n - right):
        center = src[i]
        if center is None:
            continue
        ok = True
        for j in range(i - left, i + right + 1):
            if j == i:
                continue
            v = src[j]
            if v is None or v >= center:
                ok = False
                break
        if ok:
            out.append(Pivot(index=i, value=center, confirmed_at=i + right))
    return out


def _mirror(k: Candle) -> Candle:
    return Candle(
        open_time=k.open_time,
        open=-k.open,
        high=-k.low,
        low=-k.high,
        close=-k.close,
        volume=k.volume,
        quote_volume=k.quote_volume,
        taker_buy=k.taker_buy,
    )


def _rules_of(rules: str | Mapping[str, Any] | None) -> dict[str, Any]:
    if isinstance(rules, Mapping):
        return {"retrace": float(rules.get("retrace", RETRACE)),
                "beside": bool(rules.get("beside", False))}
    if str(rules or "").lower() in ("1d", "1w", "longer"):
        return LONGER_RULES
    return H4_RULES


class Prepared:
    """Bars (mirrored for the bullish side) and what every search reads."""

    def __init__(
        self,
        candles: Sequence[Candle],
        taker: Sequence[float] | None = None,
        side: str = "bear",
        rules: str | Mapping[str, Any] | None = None,
    ) -> None:
        if len(candles) < 60:
            raise ValueError("at least 60 bars are needed")
        self.side = side
        self.sign = -1.0 if side == "bull" else 1.0
        self.rules = _rules_of(rules)
        raw = list(candles)
        self.delta: list[float] | None = None
        if taker is not None and len(taker) == len(raw):
            self.delta = [
                self.sign * (2.0 * float(bought) - k.volume)
                for bought, k in zip(taker, raw)
            ]
        self.c: list[Candle] = (
            [_mirror(k) for k in raw] if side == "bull" else raw
        )
        high: list[float | None] = [k.high for k in self.c]
        close: list[float | None] = [k.close for k in self.c]
        _, self.k, self.d = _stoch_rsi(close, 14, 14, 3, 3)
        self.pivots = _pivot_highs(high, PIVOT_LEFT, PIVOT_RIGHT)
        self.atr = _atr(self.c, 14)
        self.rsi = _rsi(close, 14)
        self._shapes: dict[int, Shape | None] = {}

    # ------------------------------------------------------------------ util
    def atr_at(self, i: int) -> float | None:
        v = self.atr[i]
        if v is None or not (v > 0.0):
            return None
        return v

    def _push_start(self, from_: int, to: int) -> int:
        c = self.c
        if from_ >= to:
            return to
        low_i = min(range(from_, to), key=lambda i: c[i].low)
        return low_i + 1

    def _push(self, from_: int, to: int) -> Push | None:
        if self.delta is None:
            return None
        delta = self.delta
        net = usd = volume = 0.0
        for k, d in zip(self.c[from_ : to + 1], delta[from_ : to + 1]):
            if (
                k.quote_volume is not None
                and k.quote_volume > 0.0
                and k.volume > 0.0
            ):
                price = k.quote_volume / k.volume
            else:
                price = abs(k.high + k.low + k.close) / 3.0
            net += d
            usd += d * price
            volume += k.volume
        if volume <= 0.0:
            return None
        return Push(usd=self.sign * usd, share=self.sign * net / volume)

    # ------------------------------------------------------------- geometry
    def shape(self, zi: int) -> Shape | None:
        if zi in self._shapes:
            return self._shapes[zi]
        shape = self._shape(zi)
        self._shapes[zi] = shape
        return shape

    def _shape(self, zi: int) -> Shape | None:
        c = self.c
        third = self.pivots[zi]
        z = third.index
        atr_z = self.atr_at(z)
        if atr_z is None:
            return None
        rz = self.rsi[z]
        if rz is not None and rz > DRIVE_RSI:
            return None
        best: Shape | None = None
        start = max(0, zi - LOOK_BACK)
        earlier = self.pivots[start:zi]
        for bi, b in enumerate(earlier):
            if b.index + MIN_GAP > z or b.value >= third.value:
                continue
            atr_b = self.atr_at(b.index)
            if atr_b is None:
                continue
            for a in earlier[:bi]:
                if (
                    a.index + MIN_GAP > b.index
                    or z - a.index > MAX_SPAN
                    or a.value >= b.value
                ):
                    continue
                if (
                    b.value - a.value < CLEAR_ATR * atr_b
                    or third.value - b.value < CLEAR_ATR * atr_z
                ):
                    continue
                lo = max(0, a.index - (b.index - a.index))
                before = c[lo : a.index]
                if any(k.high >= a.value for k in before):
                    continue

                def line(i: int, _a=a, _b=b) -> float:
                    return _a.value + (_b.value - _a.value) * (i - _a.index) / (
                        _b.index - _a.index
                    )

                off = (third.value - line(z)) / atr_z
                if abs(off) > FIT_ATR:
                    continue

                def near(i: int, _a=a, _b=b, _z=z) -> bool:
                    return (
                        i == _a.index + 1
                        or i + 1 == _b.index
                        or i == _b.index + 1
                        or i + 1 == _z
                    )

                def beside(i: int, _b=b) -> bool:
                    return i == _b.index or (
                        bool(self.rules["beside"]) and near(i)
                    )

                broke = False
                for i in range(a.index + 1, z):
                    if beside(i):
                        continue
                    atr_i = self.atr_at(i)
                    if c[i].high > line(i) + LINE_ATR * (
                        atr_i if atr_i is not None else atr_z
                    ):
                        broke = True
                        break
                if broke:
                    continue

                def low_between(from_: int, to: int) -> float:
                    vals = [c[t].low for t in range(from_ + 1, to)]
                    return min(vals) if vals else math.inf

                low_before = (
                    min(k.low for k in before) if before else math.inf
                )
                low_ab = low_between(a.index, b.index)
                low_bz = low_between(b.index, z)
                if a.value - low_ab < max(
                    PULLBACK_ATR * atr_b,
                    float(self.rules["retrace"]) * (a.value - low_before),
                ):
                    continue
                if b.value - low_bz < max(
                    PULLBACK_ATR * atr_z,
                    float(self.rules["retrace"]) * (b.value - low_ab),
                ):
                    continue
                fit = 1.0 - abs(off) / ALIGN_ATR
                if best is None or fit > best.fit:
                    best = Shape(
                        a=a.index, b=b.index, z=z, fit=fit,
                        pullback=low_bz, atr=atr_z,
                    )
        return best

    def _turn_down(self, last: int, from_: int) -> int | None:
        k, d = self.k, self.d
        start = max(from_, 3)
        for t in range(start, last + 1):
            k0, d0, k1, d1 = k[t - 1], d[t - 1], k[t], d[t]
            if None in (k0, d0, k1, d1):
                continue
            if k0 >= d0 and k1 < d1:  # type: ignore[operator]
                if any(
                    v is not None and v >= OVERBOUGHT
                    for v in k[t - 3 : t]
                ):
                    return t
        return None

    # ---------------------------------------------------------------- judge
    def judge(self, shape: Shape, last: int):
        c = self.c
        a, b, z, fit, pullback, atr_z = (
            shape.a, shape.b, shape.z, shape.fit, shape.pullback, shape.atr
        )
        top = c[z].high
        if any(c[i].close > top for i in range(z + 1, last + 1)):
            return None, "outdone"

        def line(i: int) -> float:
            return c[a].high + (c[b].high - c[a].high) * (i - a) / (b - a)

        for i in range(z + 1, last + 1):
            atr_i = self.atr_at(i)
            if c[i].close > line(i) + BREAK_ATR * (
                atr_i if atr_i is not None else atr_z
            ):
                return None, "broken"
        turn = self._turn_down(last, z)
        first_take = top - FIB_TAKES[0] * (top - pullback)
        if turn is not None:
            entered = min(last, max(turn, z + PIVOT_RIGHT))
        else:
            entered = last
        if any(c[i].low <= first_take for i in range(z + 1, entered + 1)):
            return None, "played"
        if turn is not None and last - turn > KEEP_BARS:
            return None, "lapsed"
        if turn is None and last - z > WAIT_BARS:
            return None, "waited"
        if turn is not None:
            r_entry = self.rsi[entered]
            if r_entry is not None and r_entry > ENTRY_RSI:
                return None, "hot"

        ra = self.rsi[a] if self.rsi[a] is not None else 50.0
        rb = self.rsi[b] if self.rsi[b] is not None else 50.0
        rz = self.rsi[z] if self.rsi[z] is not None else 50.0
        divergence = rz < rb
        gap1 = float(b - a)
        gap2 = float(z - b)

        def volume_at(i: int) -> float:
            lo = max(0, i - 2)
            hi = min(last, i + 2)
            return sum(c[t].volume for t in range(lo, hi + 1))

        score = 30.0 * fit + 15.0 * min(gap1, gap2) / max(gap1, gap2)
        if divergence:
            score += 15.0
            if rb < ra:
                score += 10.0
        if volume_at(z) < volume_at(b):
            score += 15.0
        if turn is not None:
            score += 15.0
        score_i = int(math.floor(score + 0.5))
        score_i = max(0, min(100, score_i))

        second = third = first = None
        if self.delta is not None:
            second = self._push(self._push_start(a + 1, b), b)
            third = self._push(self._push_start(b + 1, z), z)
            if second is not None:
                first = self._push(
                    self._push_start(max(0, a - (b - a)), a), a
                )
        delta_divergence = None
        if second is not None and third is not None:
            delta_divergence = (
                self.sign * third.share < self.sign * second.share
            )
        delta_against = (
            None if self.delta is None else bool(self.delta[z] < 0.0)
        )
        pushes = None
        if first is not None and second is not None and third is not None:
            pushes = [first, second, third]

        def point(i: int, price: float) -> Point:
            return Point(index=i, at=c[i].open_time, price=self.sign * price)

        found = Found(
            side=self.side,
            drives=[point(a, c[a].high), point(b, c[b].high), point(z, top)],
            turn=None if turn is None else point(turn, c[turn].close),
            divergence=divergence,
            score=score_i,
            extreme=self.sign * top,
            pullback=self.sign * pullback,
            atr=atr_z,
            delta_divergence=delta_divergence,
            delta_against=delta_against,
            pushes=pushes,
            fit=fit,
        )
        return found, None

    def at(self, last: int = -1) -> Found | None:
        if last < 0:
            last = len(self.c) - 1
        horizon = max(0, last - (WAIT_BARS + KEEP_BARS + PIVOT_RIGHT))
        for zi, p in enumerate(self.pivots):
            if p.index < horizon or p.confirmed_at > last:
                continue
            shape = self.shape(zi)
            if shape is None:
                continue
            found, _ended = self.judge(shape, last)
            if found is not None:
                return found
        return None

    def ended(self, third_at: int, last: int = -1) -> str | None:
        if last < 0:
            last = len(self.c) - 1
        for zi, p in enumerate(self.pivots):
            if self.c[p.index].open_time == third_at:
                shape = self.shape(zi)
                if shape is None:
                    return None
                _found, ended = self.judge(shape, last)
                return ended
        return None


# ---- public helpers --------------------------------------------------------
def find(
    candles: Sequence[Candle | Mapping[str, Any]],
    *,
    side: str = "bull",
    rules: str | Mapping[str, Any] | None = None,
    taker: Sequence[float] | None = None,
) -> Found | None:
    """The standing pattern on `side` whose third drive is newest, or None."""
    bars = _candles(candles) if candles and isinstance(candles[0], Mapping) else list(candles)  # type: ignore[arg-type]
    try:
        prepared = Prepared(bars, taker, side, rules)
    except ValueError:
        return None
    return prepared.at(len(bars) - 1)


def history(
    candles: Sequence[Candle | Mapping[str, Any]],
    *,
    side: str = "bull",
    rules: str | Mapping[str, Any] | None = None,
    taker: Sequence[float] | None = None,
) -> list[tuple[int, Found]]:
    """Every pattern the bars held, first seen turned (Tradoor replay style)."""
    bars = _candles(candles) if candles and isinstance(candles[0], Mapping) else list(candles)  # type: ignore[arg-type]
    try:
        prepared = Prepared(bars, taker, side, rules)
    except ValueError:
        return []
    out: list[tuple[int, Found]] = []
    seen: set[int] = set()
    for at in range(len(bars)):
        found = prepared.at(at)
        if found is not None and found.turn is not None:
            key = found.drives[2].index
            if key not in seen:
                seen.add(key)
                out.append((at, found))
    return out


def levels(
    side: str, entry: float, extreme: float, pullback: float, atr: float
) -> Levels:
    """Tradoor live plan `FibAtr`: TPs at 38.2/61.8/100% of the third leg."""
    direction = -1.0 if side == "bear" else 1.0
    leg = abs(extreme - pullback)
    tp = tuple(extreme + direction * r * leg for r in FIB_TAKES)
    return Levels(
        tp=(tp[0], tp[1], tp[2]),
        sl=extreme - direction * STOP_ATR * atr,
    )


def play(
    side: str,
    entry: float,
    lv: Levels,
    after: Sequence[Candle | Mapping[str, Any]],
    *,
    from_touch: bool = False,
    outcome_bars: int = OUTCOME_BARS,
) -> Outcome:
    """Tradoor outcome over the bars after entry (partial TPs, BE after TP1)."""
    bars = (
        _candles(after)
        if after and isinstance(after[0], Mapping)
        else list(after)  # type: ignore[arg-type]
    )
    bear = side == "bear"

    def pct(p: float) -> float:
        return ((entry - p) / entry * 100.0) if bear else ((p - entry) / entry * 100.0)

    out = Outcome(result="open")
    taken, banked, stop = 0, 0.0, lv.sl
    while taken < 3 and ((bear and entry <= lv.tp[taken]) or (not bear and entry >= lv.tp[taken])):
        taken += 1
        stop = entry
    passed = taken

    def closed(t: int) -> str:
        if t > passed:
            return ("tp1", "tp2", "tp3")[t - 1]
        if passed > 0:
            return "expired"
        return "stop"

    for i, k in enumerate(bars[:outcome_bars]):
        with_, against = (k.low, k.high) if bear else (k.high, k.low)
        out.bars = i + 1
        out.worst = min(out.worst, pct(against))
        if (bear and against >= stop) or (not bear and against <= stop):
            out.ret = banked + sum(TAKE_SHARES[taken:]) * pct(stop)
            out.result = closed(taken)
            return out
        if from_touch and i == 0:
            continue
        out.best = max(out.best, pct(with_))
        while taken < 3 and ((bear and with_ <= lv.tp[taken]) or (not bear and with_ >= lv.tp[taken])):
            banked += TAKE_SHARES[taken] * pct(lv.tp[taken])
            taken += 1
            stop = entry
        if taken == 3:
            out.result, out.ret = closed(taken), banked
            return out
    if out.bars >= outcome_bars:
        out.ret = banked + sum(TAKE_SHARES[taken:]) * pct(bars[outcome_bars - 1].close)
        out.result = closed(taken) if taken > passed else "expired"
    return out
