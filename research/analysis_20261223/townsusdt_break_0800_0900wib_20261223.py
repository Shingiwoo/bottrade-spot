"""TOWNSUSDT: break-up resistances per TF around 08:00-09:00 WIB (01:00-02:00 UTC).

- Candles: Binance Spot REST.
- Resistance rows: production rule build_presentation_overlays (same as the
  /api/v2/resistance-break endpoint) recomputed at each bar, so the level never
  sees the bar that breaks it.
- SonarV2 pulses: /api/v2/sonar/TOWNSUSDT filtered to the same window.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "spot_v4_web"
sys.path.insert(0, str(ROOT.parent))

from spot_v4_web.chart_overlays import build_presentation_overlays  # noqa: E402

SYMBOL = "TOWNSUSDT"
WEB = "http://127.0.0.1:8877"
KLINES = "https://api.binance.com/api/v3/klines"
WIB = timezone(timedelta(hours=7))
W_START = datetime(2026, 12, 23, 1, 0, tzinfo=timezone.utc)  # 08:00 WIB
W_END = datetime(2026, 12, 23, 2, 0, tzinfo=timezone.utc)    # 09:00 WIB
SCAN_FROM = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


def wib(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=WIB).strftime("%d %b %H:%M WIB")


def klines(interval: str, limit: int) -> list[dict]:
    url = f"{KLINES}?symbol={SYMBOL}&interval={interval}&limit={limit}"
    raw = json.load(urllib.request.urlopen(url, timeout=25))
    return [
        {
            "open_time_ms": int(r[0]),
            "close_time_ms": int(r[6]),
            "open": float(r[1]),
            "high": float(r[2]),
            "low": float(r[3]),
            "close": float(r[4]),
            "volume": float(r[5]),
            "quote_volume": float(r[7]),
        }
        for r in raw
    ]


def aggregate(candles: list[dict], hours: int) -> list[dict]:
    size = hours * 3_600_000
    buckets: dict[int, dict] = {}
    counts: dict[int, int] = {}
    for row in candles:
        key = row["open_time_ms"] // size
        cur = buckets.get(key)
        if cur is None:
            buckets[key] = {
                "open_time_ms": key * size,
                "close_time_ms": key * size + size - 1,
                "open": row["open"],
                "high": row["high"],
                "low": row["low"],
                "close": row["close"],
                "volume": row["volume"],
                "quote_volume": row["quote_volume"],
            }
            counts[key] = 1
            continue
        cur["high"] = max(cur["high"], row["high"])
        cur["low"] = min(cur["low"], row["low"])
        cur["close"] = row["close"]
        cur["volume"] += row["volume"]
        cur["quote_volume"] += row["quote_volume"]
        counts[key] += 1
    order = sorted(buckets)
    out = [buckets[k] for k in order]
    if out and counts[order[-1]] < hours:
        out = out[:-1]
    return out


def resistances(candles: list[dict]) -> list[dict]:
    overlays = build_presentation_overlays(candles)
    return [
        level for level in (overlays.get("snr_levels") or [])
        if level.get("side") == "RESISTANCE" and level.get("price")
    ]


def break_events(candles: list[dict], tf: str) -> list[dict]:
    events = []
    for i in range(1, len(candles)):
        ts = datetime.fromtimestamp(candles[i]["open_time_ms"] / 1000, tz=timezone.utc)
        if ts < SCAN_FROM:
            continue
        hist = candles[:i]
        rows = resistances(hist)
        if not rows:
            continue
        prev_close = candles[i - 1]["close"]
        close = candles[i]["close"]
        crossed = sorted(
            (
                {"price": round(float(r["price"]), 8),
                 "touch_count": r.get("touch_count")}
                for r in rows
                if prev_close <= float(r["price"]) < close
            ),
            key=lambda r: r["price"],
        )
        if crossed:
            events.append({
                "tf": tf,
                "bar_open_wib": wib(candles[i]["open_time_ms"]),
                "bar_open_utc": ts.isoformat(),
                "open": candles[i]["open"],
                "close": close,
                "high": candles[i]["high"],
                "prev_close": prev_close,
                "crossed_resistances": crossed,
                "in_0800_0900_wib": W_START <= ts < W_END,
            })
    return events


def levels_before(candles: list[dict], at_utc: datetime) -> list[dict]:
    cutoff = int(at_utc.timestamp() * 1000)
    hist = [c for c in candles if c["close_time_ms"] < cutoff]
    return [
        {"price": round(float(r["price"]), 8), "touch_count": r.get("touch_count")}
        for r in sorted(resistances(hist), key=lambda r: float(r["price"]))
    ]


def sonar_window() -> dict:
    data = json.load(urllib.request.urlopen(f"{WEB}/api/v2/sonar/{SYMBOL}", timeout=30))
    start = W_START.isoformat()
    end = W_END.isoformat()
    rows = []
    for r in data["forward"]["rows"]:
        p = r.get("pulse_at") or ""
        if start <= p < end:
            rows.append({
                "pulse_at_wib": datetime.fromisoformat(p).astimezone(WIB).strftime("%H:%M:%S WIB"),
                "pulse_id": r.get("pulse_id"),
                "opportunity_id": r.get("opportunity_id"),
                "pulse_sequence": r.get("pulse_sequence"),
                "state": r.get("anchor_sonar_state"),
                "score": r.get("anchor_attention_score"),
                "anchor_price": r.get("anchor_price"),
                "last_price": r.get("last_price"),
                "status": r.get("status"),
                "evidence": r.get("evidence_flags"),
            })
    first = min((r.get("pulse_at") for r in data["forward"]["rows"]), default=None)
    return {
        "source_evaluated_at": data.get("source_evaluated_at"),
        "earliest_pulse_at": first,
        "pulses_in_0800_0900_wib": rows,
        "total_forward_rows": len(data["forward"]["rows"]),
    }


def main() -> None:
    c15 = klines("15m", 1000)
    c1h = klines("1h", 1000)
    c4h = klines("4h", 500)
    c1d = klines("1d", 400)
    tfs = {
        "15m": c15,
        "1h": c1h,
        "4h": c4h,
        "6h": aggregate(c1h, 6),
        "8h": aggregate(c1h, 8),
        "1d": c1d,
    }
    out = {
        "symbol": SYMBOL,
        "now_wib": datetime.now(tz=WIB).isoformat(),
        "window_wib": "08:00-09:00 WIB = 01:00-02:00 UTC",
        "levels_before_window": {},
        "break_events_last_24h": {},
        "sonar_v2": sonar_window(),
        "last_price": c15[-1]["close"],
    }
    for tf, candles in tfs.items():
        out["levels_before_window"][tf] = levels_before(candles, W_START)
        out["break_events_last_24h"][tf] = break_events(candles, tf)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
