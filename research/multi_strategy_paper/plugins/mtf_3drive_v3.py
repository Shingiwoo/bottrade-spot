"""MTF_3DRIVE_V3 - spot long-only three-drives reversal (Tradoor port).

Port of Tradoor's three-drives signal (see `tradoor_drives.py`, ported from
`/srv/apps/tradoor/bins/server/src/drives.rs`, VERSION 10) for the
bottrade-spot paper multi-strategy engine.

Rules on 4h closed bars (the bullish side only; spot is long-only):
- Pattern: three lower lows (L1 > L2 > L3) along a falling line, with real
  pullbacks between them, RSI(14) at L3 <= 75, Stochastic RSI turning up out
  of oversold on the bar the scan sees. See `tradoor_drives.find`.
- Entry: open of the bar after the bar whose close the scan reads, only if
  the pattern score is >= `min_score` (Tradoor tells Telegram at 70) and the
  BTC regime gate is open.
- BTC regime gate (risk-on): BTCUSDT 1h close > EMA(200) and EMA(50) > EMA(200).
  When closed: no new entries, the strategy stays in cash.
- Exit (simple single fill; the paper engine has no partial exit):
  - stop: 1.5 x ATR(14) below the third drive low (Tradoor `FibAtr` stop);
  - take-profit: TP1 = third drive low + 0.382 x leg (the Tradoor Plan C
    first take-profit, where its stop moves to entry);
  - time cap: 24 bars (4 days at 4h), exit at close.
  Stop is checked before the take-profit inside the same bar (conservative,
  same convention as Tradoor's `play`).

No partial scale-out: the runner closes 100% at one price. See
`Laporan/RANCANGAN_MTF_V3_20261231.md` option 2.
"""
from __future__ import annotations

import math
from typing import Any, Mapping

import numpy as np

from base_strategy import BaseStrategy, EntrySignal, ExitSignal
from indicators import ema
from plugins import tradoor_drives as td

TF_MS = {"15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}


class MTF3DriveV3(BaseStrategy):
    STRATEGY_ID = "MTF_3DRIVE_V3"
    REQUIRED_TIMEFRAMES: tuple[str, ...] = ()
    # BTC regime frame comes from the runner under frames["__regime__"].
    REGIME_SYMBOL = "BTCUSDT"
    REGIME_KLINE_LIMIT = {"1h": 400}
    # 4h needs 500 bars (Tradoor BARS=500); other plugins keep the runner default.
    KLINE_LIMIT = {"4h": 500}

    DEFAULT_PARAMS: dict[str, Any] = {
        "min_score": 70,
        "max_hold_bars": td.OUTCOME_BARS,
        "tp_fib": 0.382,
        "min_sl_pct": 0.5,
        "max_sl_pct": 10.0,
        "regime_timeframe": "1h",
        "regime_ema_fast": 50,
        "regime_ema_slow": 200,
        "use_taker": True,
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
        frame = frames.get(self.timeframe)
        if frame is None or len(frame) == 0:
            return {}
        open_ms = (frame["open_time"].astype("int64") // 1_000_000).to_numpy(dtype=np.int64)
        close_ms = (frame["close_time"].astype("int64") // 1_000_000).to_numpy(dtype=np.int64)
        o = np.asarray(frame["open"].to_numpy(), dtype=float)
        h = np.asarray(frame["high"].to_numpy(), dtype=float)
        l = np.asarray(frame["low"].to_numpy(), dtype=float)
        c = np.asarray(frame["close"].to_numpy(), dtype=float)
        v = np.asarray(frame["volume"].to_numpy(), dtype=float)
        candles = [
            {
                "open_time": int(open_ms[k]),
                "open": float(o[k]),
                "high": float(h[k]),
                "low": float(l[k]),
                "close": float(c[k]),
                "volume": float(v[k]),
            }
            for k in range(len(c))
        ]
        taker = None
        if bool(self.params.get("use_taker", True)) and "taker_buy_base" in frame.columns:
            taker = [float(x) for x in frame["taker_buy_base"].to_numpy(dtype=float)]
        regime_ok = self._regime_ok(frames.get("__regime__") or {})
        return {
            "symbol": symbol,
            "timeframe": self.timeframe,
            "tick_size": float(tick_size) if tick_size else None,
            "exec": {
                "open_time_ms": open_ms,
                "close_time_ms": close_ms,
                "open": o,
                "high": h,
                "low": l,
                "close": c,
                "volume": v,
            },
            "candles": candles,
            "taker": taker,
            "regime_ok": regime_ok,
        }

    def _regime_ok(self, regime: Mapping[str, Any]) -> bool:
        tf = str(self.params.get("regime_timeframe") or "1h")
        frame = regime.get(tf)
        if frame is None or len(frame) == 0:
            return False
        close = np.asarray(frame["close"].to_numpy(), dtype=float)
        fast_n = int(self.params.get("regime_ema_fast") or 50)
        slow_n = int(self.params.get("regime_ema_slow") or 200)
        if len(close) < slow_n:
            return False
        fast = ema(close, fast_n)
        slow = ema(close, slow_n)
        last_c, last_f, last_s = float(close[-1]), float(fast[-1]), float(slow[-1])
        if not (math.isfinite(last_c) and math.isfinite(last_f) and math.isfinite(last_s)):
            return False
        return last_c > last_s and last_f > last_s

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

        # 1. Fill a pending signal from the previous closed bar at this open.
        pe = sym.get("pending_entry")
        if isinstance(pe, Mapping):
            sym["pending_entry"] = None
            if int(pe.get("signal_bar_open_time", -1)) == int(ot[i]) - self.tf_ms:
                entry = float(ex["open"][i])
                stop = float(pe["stop"])
                if math.isfinite(entry) and entry > 0.0 and entry > stop:
                    dist = (entry - stop) / entry * 100.0
                    if float(p["min_sl_pct"]) <= dist <= float(p["max_sl_pct"]):
                        sym["tp1"] = float(pe["tp1"])
                        sym["extreme"] = float(pe["extreme"])
                        sym["atr"] = float(pe["atr"])
                        sym["third_at"] = int(pe["third_at"])
                        sym["entry_bar_low"] = float(ex["low"][i])
                        return EntrySignal(
                            entry_price=entry,
                            stop_price=stop,
                            risk_pct=float(dist),
                            reason=str(pe["reason"]),
                        )
            return None

        # 2. Look for a freshly turned bullish three-drives pattern on the closed bar.
        candles = bundle["candles"][: i + 1]
        taker = bundle["taker"][: i + 1] if bundle.get("taker") is not None else None
        rules = "4h" if self.timeframe == "4h" else "longer"
        found = td.find(candles, side="bull", rules=rules, taker=taker)
        if found is None or found.turn is None:
            return None
        third_at = int(found.drives[2].at)
        if third_at in sym["acted_third_at"]:
            return None
        # First scan that sees the pattern turned: act on it or drop it, never later.
        sym["acted_third_at"] = (sym["acted_third_at"] + [third_at])[-20:]
        if not bool(bundle.get("regime_ok")):
            return None
        if int(found.score) < int(p["min_score"]):
            return None
        entry_ref = float(ex["close"][i])
        lv = td.levels("bull", entry_ref, found.extreme, found.pullback, found.atr)
        stop = float(lv.sl)
        leg = abs(float(found.extreme) - float(found.pullback))
        tp1 = float(found.extreme) + float(p.get("tp_fib", 0.382)) * leg
        if not (stop > 0.0 and stop < entry_ref and tp1 > entry_ref):
            return None
        dist = (entry_ref - stop) / entry_ref * 100.0
        if not (float(p["min_sl_pct"]) <= dist <= float(p["max_sl_pct"])):
            return None
        reason = f"3DRIVE_BULL score={found.score} div={int(found.divergence)}"
        if found.delta_divergence is not None:
            reason += f" ddiv={int(bool(found.delta_divergence))}"
        sym["pending_entry"] = {
            "signal_bar_open_time": int(ot[i]),
            "stop": stop,
            "tp1": tp1,
            "extreme": float(found.extreme),
            "atr": float(found.atr),
            "third_at": third_at,
            "reason": reason,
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
        ex = bundle["exec"]
        ot = ex["open_time_ms"]
        i = int(bundle.get("next_bar_index", -1))
        if i < 0:
            return None
        sym = self._sym_state(state, symbol)
        stop = float(position.get("stop_price") or 0.0)
        tp1 = sym.get("tp1")
        if not (math.isfinite(stop) and stop > 0.0):
            return None
        entry_bar_t = int(position.get("entry_bar_open_time") or 0)

        # Entry-bar low: the bar that filled the entry is already closed.
        if int(ot[i]) == entry_bar_t + self.tf_ms:
            low_entry = sym.get("entry_bar_low")
            if low_entry is not None and float(low_entry) <= stop:
                return ExitSignal(exit_price=stop, reason="STOP_3DRIVE")

        # Stop first (gap at open, then intrabar), then the take-profit.
        if float(ex["open"][i]) <= stop:
            return ExitSignal(exit_price=float(ex["open"][i]), reason="STOP_3DRIVE_GAP")
        if float(ex["low"][i]) <= stop:
            return ExitSignal(exit_price=stop, reason="STOP_3DRIVE")
        if tp1 is not None and math.isfinite(float(tp1)) and float(ex["high"][i]) >= float(tp1):
            return ExitSignal(exit_price=float(tp1), reason="TP1_3DRIVE")

        held = (int(ot[i]) - entry_bar_t) // self.tf_ms + 1
        if held >= int(self.params.get("max_hold_bars") or td.OUTCOME_BARS):
            return ExitSignal(exit_price=float(ex["close"][i]), reason="TIME_3DRIVE")
        return None

    # ----------------------------------------------------------------- state
    def _sym_state(self, state: dict[str, Any], symbol: str) -> dict[str, Any]:
        sym = state.setdefault(symbol, {})
        sym.setdefault("pending_entry", None)
        sym.setdefault("acted_third_at", [])
        return sym


class MTF3DriveV3_15M(MTF3DriveV3):
    """15m variant: same pattern rules, TF-scaled time, cost and target."""

    STRATEGY_ID = "MTF_3DRIVE_V3_15M"
    KLINE_LIMIT = {"15m": 500}
    REGIME_KLINE_LIMIT = {"1h": 400}
    DEFAULT_PARAMS = {
        **MTF3DriveV3.DEFAULT_PARAMS,
        "tp_fib": 0.618,
        "max_hold_bars": 384,  # 4 days at 15m
        "min_sl_pct": 0.8,  # 2x round-trip cost (0.4%)
        "regime_timeframe": "1h",
    }


class MTF3DriveV3_1H(MTF3DriveV3):
    """1h variant: same pattern rules, TF-scaled time, cost and target."""

    STRATEGY_ID = "MTF_3DRIVE_V3_1H"
    KLINE_LIMIT = {"1h": 500}
    REGIME_KLINE_LIMIT = {"1h": 400}
    DEFAULT_PARAMS = {
        **MTF3DriveV3.DEFAULT_PARAMS,
        "tp_fib": 0.618,
        "max_hold_bars": 96,  # 4 days at 1h
        "min_sl_pct": 0.8,  # 2x round-trip cost (0.4%)
        "regime_timeframe": "1h",
    }
