"""Example notification data for TOWNSUSDT, 07:00 CET -> now, dated 2026-12-23.

Three views, joined for one notification:

1. takeprofit (Charting.com) chart view
   SMC default rules re-implemented here (swing pivot left 50 / right 10 bars,
   confirmed by close) because this host has no Charting API key. Values are
   recomputed, not read from the platform. Ticker on the platform:
   TOWNS/USDT, exchange BINANCE (CXBNCE).
2. bottrade-spot Market Movers live  -> /api/v2/market-movers/live
3. bottrade-spot SonarV2 history     -> /api/v2/sonar/{symbol}
   plus resistance break             -> /api/v2/resistance-break/{symbol}

Candles come from Binance Spot REST (same market as the platform spot pair).
"""
from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone

SYMBOL = "TOWNSUSDT"
WEB = "http://127.0.0.1:8877"
KLINES = "https://api.binance.com/api/v3/klines"
SMC_SWING_LEFT = 50
SMC_SWING_RIGHT = 10
WINDOW_START_UTC = datetime(2026, 12, 23, 6, 0, tzinfo=timezone.utc)  # 07:00 CET


def iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


def klines(interval: str, limit: int) -> list[dict]:
    url = f"{KLINES}?symbol={SYMBOL}&interval={interval}&limit={limit}"
    rows = json.load(urllib.request.urlopen(url, timeout=20))
    return [
        {
            "t": int(r[0]),
            "open": float(r[1]),
            "high": float(r[2]),
            "low": float(r[3]),
            "close": float(r[4]),
            "volume": float(r[5]),
            "quote_volume": float(r[7]),
        }
        for r in rows
    ]


def get(path: str) -> dict:
    return json.load(urllib.request.urlopen(f"{WEB}{path}", timeout=25))


def smc_pivots(candles: list[dict]) -> list[dict]:
    out = []
    left, right = SMC_SWING_LEFT, SMC_SWING_RIGHT
    for i in range(left, len(candles) - right):
        hi, lo = candles[i]["high"], candles[i]["low"]
        if all(hi > candles[j]["high"] for j in range(i - left, i)) and all(
            hi > candles[j]["high"] for j in range(i + 1, i + right + 1)
        ):
            out.append({"t": candles[i]["t"], "price": hi, "kind": "HIGH"})
        if all(lo < candles[j]["low"] for j in range(i - left, i)) and all(
            lo < candles[j]["low"] for j in range(i + 1, i + right + 1)
        ):
            out.append({"t": candles[i]["t"], "price": lo, "kind": "LOW"})
    return out


def period_extremes(daily: list[dict], period: str) -> tuple[float, float]:
    groups: dict = {}
    for c in daily:
        d = datetime.fromtimestamp(c["t"] / 1000, tz=timezone.utc)
        if period == "day":
            key = (d.year, d.month, d.day)
        elif period == "week":
            iso_w = d.isocalendar()
            key = (iso_w[0], iso_w[1])
        else:
            key = (d.year, d.month)
        g = groups.setdefault(key, [c["high"], c["low"]])
        g[0] = max(g[0], c["high"])
        g[1] = min(g[1], c["low"])
    keys = sorted(groups)[:-1]
    return tuple(groups[keys[-1]])


def takeprofit_view(data: dict) -> dict:
    price = data["1h"][-1]["close"]
    per_tf = {}
    for tf in ("15m", "1h", "4h"):
        cand = data[tf]
        piv = smc_pivots(cand)
        highs = [p for p in piv if p["kind"] == "HIGH"]
        lows = [p for p in piv if p["kind"] == "LOW"]
        bsl = min((p["price"] for p in highs if p["price"] > price), default=None)
        ssl = max((p["price"] for p in lows if p["price"] < price), default=None)
        per_tf[tf] = {
            "pivot_count": len(piv),
            "liq_bsl": round(bsl, 8) if bsl else None,
            "liq_bsl_dist_pct": round((bsl / price - 1) * 100, 2) if bsl else None,
            "liq_ssl": round(ssl, 8) if ssl else None,
            "liq_ssl_dist_pct": round((ssl / price - 1) * 100, 2) if ssl else None,
        }
    pdh, pdl = period_extremes(data["1d"], "day")
    pwh, pwl = period_extremes(data["1d"], "week")
    pmh, pml = period_extremes(data["1d"], "month")
    return {
        "platform": "charting.com",
        "platform_ticker": "TOWNS/USDT (BINANCE, CXBNCE)",
        "indicator": "smart_money_concepts (SMC v2), preset Standard",
        "note": "SMC values recomputed from documented rules; no Charting API key on this host",
        "price": price,
        "levels": per_tf,
        "key_levels": {
            "pdh": pdh, "pdl": pdl,
            "pwh": pwh, "pwl": pwl,
            "pmh": pmh, "pml": pml,
        },
    }


def window_view(five_min: list[dict]) -> dict:
    start_ms = int(WINDOW_START_UTC.timestamp() * 1000)
    win = [c for c in five_min if c["t"] >= start_ms]
    open_px = win[0]["open"]
    close_px = win[-1]["close"]
    return {
        "window_start_utc": WINDOW_START_UTC.isoformat(),
        "bars_5m": len(win),
        "open": open_px,
        "high": max(c["high"] for c in win),
        "low": min(c["low"] for c in win),
        "close": close_px,
        "change_pct": round((close_px / open_px - 1) * 100, 2),
        "quote_volume_usdt": round(sum(c["quote_volume"] for c in win)),
    }


def main() -> None:
    data = {
        "15m": klines("15m", 1000),
        "1h": klines("1h", 1000),
        "4h": klines("4h", 500),
        "1d": klines("1d", 400),
        "5m": klines("5m", 400),
    }
    movers = get("/api/v2/market-movers/live")
    mover_row = next(
        (r for r in movers["market_movers"]["gainers"] if r["symbol"] == SYMBOL), None
    )
    sonar = get(f"/api/v2/sonar/{SYMBOL}")
    break_ = get(f"/api/v2/resistance-break/{SYMBOL}")

    start_iso = WINDOW_START_UTC.isoformat()
    sonar_window = [
        {
            "pulse_at": r.get("pulse_at"),
            "opportunity_id": r.get("opportunity_id"),
            "pulse_sequence": r.get("pulse_sequence"),
            "state": r.get("anchor_sonar_state"),
            "score": r.get("anchor_attention_score"),
            "anchor_price": r.get("anchor_price"),
            "return_pct_at_eval": r.get("current_return_pct"),
            "status": r.get("status"),
            "evidence": r.get("evidence_flags"),
        }
        for r in sonar["forward"]["rows"]
        if (r.get("pulse_at") or "") >= start_iso
    ]

    out = {
        "symbol": SYMBOL,
        "captured_at_utc": datetime.now(tz=timezone.utc).isoformat(),
        "window_5m": window_view(data["5m"]),
        "takeprofit": takeprofit_view(data),
        "bottrade_market_movers": {
            "source_evaluated_at": movers.get("source_evaluated_at"),
            "captured_at_utc": movers["market_movers"]["captured_at_utc"],
            "eligible_count": movers["market_movers"]["eligible_count"],
            "top5_gainers": [
                {
                    "rank": i,
                    "symbol": g["symbol"],
                    "price": g["price"],
                    "change_1h_pct": g["change_1h_pct"],
                    "change_4h_pct": g["change_4h_pct"],
                    "change_24h_pct": g["change_24h_pct"],
                }
                for i, g in enumerate(movers["market_movers"]["gainers"][:5], 1)
            ],
            "towns_row": mover_row,
        },
        "bottrade_sonar_v2": {
            "source_evaluated_at": sonar.get("source_evaluated_at"),
            "peak": sonar.get("peak"),
            "in_current_top": sonar["peak"].get("current_top8"),
            "pulses_in_window": sonar_window,
        },
        "bottrade_resistance_break": {
            "indicator": break_.get("indicator"),
            "intervals": [
                {
                    "interval": i["interval"],
                    "state": i["state"],
                    "resistance_price": i["resistance_price"],
                    "touch_count": i["resistance_touch_count"],
                    "close_price": i["close_price"],
                    "break_pct": i["break_pct"],
                }
                for i in break_["intervals"]
            ],
        },
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
