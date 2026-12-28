"""Compare bottrade-spot SNR levels vs takeprofit Smart Money Concepts (SMC)
reference levels for BTCUSDT on 15m / 1h / 4h / 6h / 8h / 1d.

bottrade-spot side: real function  spot_v4_web.chart_overlays.build_presentation_overlays
takeprofit side  : SMC documented rules re-implemented here (no Charting API key
                   available on this host, so the SMC output values are recomputed,
                   not read from the platform).
"""
from __future__ import annotations

import json
import sys
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, "/root/wt-main")
from spot_v4_web.chart_overlays import build_presentation_overlays  # noqa: E402

KLINES = "https://api.binance.com/api/v3/klines"
SMC_SWING_LEFT = 50
SMC_SWING_RIGHT = 10


def klines(symbol: str, interval: str, limit: int) -> list[dict]:
    url = f"{KLINES}?symbol={symbol}&interval={interval}&limit={limit}"
    rows = json.load(urllib.request.urlopen(url, timeout=15))
    return [
        {
            "open_time_ms": int(r[0]),
            "open": float(r[1]),
            "high": float(r[2]),
            "low": float(r[3]),
            "close": float(r[4]),
            "volume": float(r[5]),
        }
        for r in rows
    ]


def aggregate(candles: list[dict], hours: int) -> list[dict]:
    span = hours * 3600 * 1000
    out: list[dict] = []
    for row in candles:
        bucket = row["open_time_ms"] - (row["open_time_ms"] % span)
        if out and out[-1]["open_time_ms"] == bucket:
            cur = out[-1]
            cur["high"] = max(cur["high"], row["high"])
            cur["low"] = min(cur["low"], row["low"])
            cur["close"] = row["close"]
            cur["volume"] += row["volume"]
        else:
            out.append(
                {
                    "open_time_ms": bucket,
                    "open": row["open"],
                    "high": row["high"],
                    "low": row["low"],
                    "close": row["close"],
                    "volume": row["volume"],
                }
            )
    return out


def smc_swing_pivots(candles: list[dict]) -> list[dict]:
    """SMC default: swing pivot = extreme over 50 bars left / 10 bars right."""
    pivots = []
    left, right = SMC_SWING_LEFT, SMC_SWING_RIGHT
    for idx in range(left, len(candles) - right):
        hi = candles[idx]["high"]
        lo = candles[idx]["low"]
        if all(hi > candles[j]["high"] for j in range(idx - left, idx)) and all(
            hi > candles[j]["high"] for j in range(idx + 1, idx + right + 1)
        ):
            pivots.append({"index": idx, "price": hi, "kind": "HIGH"})
        if all(lo < candles[j]["low"] for j in range(idx - left, idx)) and all(
            lo < candles[j]["low"] for j in range(idx + 1, idx + right + 1)
        ):
            pivots.append({"index": idx, "price": lo, "kind": "LOW"})
    return pivots


def prev_period_extreme(candles: list[dict], period: str) -> tuple[float, float]:
    """PDH/PDL, PWH/PWL, PMH/PML from completed periods of the given candles."""

    def key(ms: int) -> tuple:
        d = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
        if period == "day":
            return (d.year, d.month, d.day)
        if period == "week":
            iso = d.isocalendar()
            return (iso[0], iso[1])
        return (d.year, d.month)

    if len(candles) < 2:
        return (float("nan"), float("nan"))
    last_key = key(candles[-1]["open_time_ms"])
    prev = [c for c in candles if key(c["open_time_ms"]) != last_key]
    if not prev:
        return (float("nan"), float("nan"))
    prev_key = key(prev[-1]["open_time_ms"])
    group = [c for c in prev if key(c["open_time_ms"]) == prev_key]
    return (max(c["high"] for c in group), min(c["low"] for c in group))


def main() -> None:
    symbol = "BTCUSDT"
    h1 = klines(symbol, "1h", 1000)
    data = {
        "15m": klines(symbol, "15m", 400),
        "1h": h1,
        "4h": klines(symbol, "4h", 400),
        "6h": aggregate(h1, 6),
        "8h": aggregate(h1, 8),
        "1d": klines(symbol, "1d", 400),
    }
    daily = data["1d"]
    pdh, pdl = prev_period_extreme(daily, "day")
    pwh, pwl = prev_period_extreme(daily, "week")
    pmh, pml = prev_period_extreme(daily, "month")

    key_levels = {
        "PDH": pdh, "PDL": pdl,
        "PWH": pwh, "PWL": pwl,
        "PMH": pmh, "PML": pml,
    }

    lines = []
    for tf in ["15m", "1h", "4h", "6h", "8h", "1d"]:
        candles = data[tf]
        price = candles[-1]["close"]
        overlays = build_presentation_overlays(candles)
        snr = overlays["snr_levels"]
        res = [r for r in snr if r["side"] == "RESISTANCE"]
        sup = [r for r in snr if r["side"] == "SUPPORT"]
        pivots = smc_swing_pivots(candles)
        highs = [p for p in pivots if p["kind"] == "HIGH"]
        lows = [p for p in pivots if p["kind"] == "LOW"]
        bsl = min((p["price"] for p in highs if p["price"] > price), default=None)
        ssl = max((p["price"] for p in lows if p["price"] < price), default=None)
        rng_top = highs[-1]["price"] if highs else None
        rng_bottom = lows[-1]["price"] if lows else None

        lines.append(
            {
                "tf": tf,
                "candle_count": len(candles),
                "price": price,
                "bottrade_resistance": [
                    {"price": round(r["price"], 2), "touches": r["touch_count"],
                     "dist_pct": round((r["price"] / price - 1) * 100, 3)}
                    for r in res
                ],
                "bottrade_support": [
                    {"price": round(r["price"], 2), "touches": r["touch_count"],
                     "dist_pct": round((r["price"] / price - 1) * 100, 3)}
                    for r in sup
                ],
                "smc_swing_high_last": round(rng_top, 2) if rng_top else None,
                "smc_swing_low_last": round(rng_bottom, 2) if rng_bottom else None,
                "smc_liq_bsl": round(bsl, 2) if bsl else None,
                "smc_liq_ssl": round(ssl, 2) if ssl else None,
                "smc_swing_pivot_count": len(pivots),
                "smc_tolerance_abs": overlays["method"]["snr_tolerance_abs"],
            }
        )

    print(json.dumps({"symbol": symbol, "key_levels": key_levels, "rows": lines}, indent=2))


if __name__ == "__main__":
    main()
