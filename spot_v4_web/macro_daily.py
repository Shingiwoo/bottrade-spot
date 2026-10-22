"""Read-only daily BTC macro scenario, separate from immutable weekly M1/M2/M7.

The 07:00 WIB snapshot is based on Binance Spot candles CLOSED no later than
the 07:00 cutoff. It must never pretend a later capture was published at 07.
After the release, M2 is displayed as evidence; only original verified M7 can
change scenario, never a fabricated post-event revision.
"""
from __future__ import annotations

from .g1b_spot_rest_sender_telemetry_v1 import observed_public_urlopen

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from .macro_roadmap import build_macro_roadmap

MODEL = "SPOT_V4_MACRO_DAILY_SNAPSHOT_V1"
WIB = ZoneInfo("Asia/Jakarta")
NONE = {"decision_authority": "NONE", "ready_effect": "NONE",
        "execution_effect": "NONE", "presentation_only": True}
BINANCE_HOST = "api.binance.com"
INTERVALS = {"1d": 3, "4h": 8, "1h": 12, "15m": 12}


def _iso(point: datetime) -> str:
    return point.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _cutoff(now: datetime) -> datetime:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("UTC_OR_TIMEZONE_REQUIRED")
    local = now.astimezone(WIB)
    return local.replace(hour=7, minute=0, second=0, microsecond=0).astimezone(UTC)


def _digest(obj: Mapping[str, Any]) -> str:
    payload = dict(obj)
    payload.pop("content_hash", None)
    return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def _http_get(url: str, timeout: float = 8) -> tuple[str, Any]:
    req = Request(url, headers={"User-Agent": "bottrade-spot-macro-daily-readonly/1.0"})
    with observed_public_urlopen(req, timeout=timeout, opener=urlopen) as response:
        parsed = urlparse(response.geturl())
        if parsed.scheme != "https" or parsed.hostname != BINANCE_HOST or response.status != 200:
            raise ValueError("BINANCE_UNTRUSTED_SOURCE")
        return response.geturl(), json.load(response)


def _closed_btc_candles(cutoff: datetime, fetch: Callable[[str], tuple[str, Any]]) -> dict[str, Any]:
    end_ms = int(cutoff.timestamp() * 1000) - 1
    output: dict[str, Any] = {}
    for interval, count in INTERVALS.items():
        url = ("https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval="
               + interval + "&endTime=" + str(end_ms) + "&limit=" + str(count))
        final, rows = fetch(url)
        parsed = urlparse(final)
        if (parsed.scheme != "https" or parsed.hostname != BINANCE_HOST
                or parsed.path != "/api/v3/klines"):
            raise ValueError("BINANCE_REDIRECT_NOT_OFFICIAL")
        if not isinstance(rows, list) or len(rows) < 2:
            raise ValueError("BINANCE_CLOSED_CANDLES_INCOMPLETE:" + interval)
        last = rows[-1]
        if not isinstance(last, list) or len(last) < 7:
            raise ValueError("BINANCE_KLINE_MALFORMED")
        if int(last[6]) != end_ms or int(last[0]) >= end_ms:
            raise ValueError("BINANCE_KLINE_NOT_CUTOFF_CLOSED:" + interval)
        for row in rows:
            if int(row[6]) > end_ms:
                raise ValueError("FUTURE_KLINE_LEAK")
        close, high, low, opening = (float(last[x]) for x in (4, 2, 3, 1))
        if min(opening, close, high, low) <= 0 or low > min(close, opening) or high < max(close, opening):
            raise ValueError("BINANCE_OHLC_INVALID")
        output[interval] = {"open": opening, "high": high, "low": low, "close": close,
                            "open_ms": int(last[0]), "close_ms": int(last[6]),
                            "source": "BINANCE_SPOT_CLOSED_KLINES"}
    return output


def build_snapshot(roadmap: Mapping[str, Any], *, now: datetime,
                   fetch: Callable[[str], tuple[str, Any]] = _http_get) -> dict[str, Any]:
    cutoff = _cutoff(now)
    if now.astimezone(UTC) < cutoff:
        raise ValueError("BEFORE_07_WIB")
    base = roadmap.get("baseline")
    if not isinstance(base, Mapping) or roadmap.get("status") not in {"PARTIAL", "AVAILABLE"}:
        raise ValueError("VALID_WEEKLY_BASELINE_REQUIRED")
    if any(roadmap.get(k) != v for k, v in NONE.items()):
        raise ValueError("TRADING_AUTHORITY_FORBIDDEN")
    close = _closed_btc_candles(cutoff, fetch)
    day = close["1d"]
    # These levels are recent closed D1 boundaries, NOT refreshed weekly M1.
    above, below, mark = day["high"], day["low"], day["close"]
    events = []
    for row in roadmap.get("events") or []:
        release = row.get("release_time_wib")
        try:
            stamp = datetime.fromisoformat(str(release).replace("Z", "+00:00")).astimezone(UTC)
        except (TypeError, ValueError):
            continue
        if cutoff <= stamp < cutoff + timedelta(days=1):
            events.append({"event_id": row.get("event_id"), "event_name": row.get("event_name"),
                           "release_time_wib": release, "status": "WAIT_OFFICIAL"})
    daily = {
        "base": (f"BTC D1 terakhir close {mark:,.2f}; pantau rentang {below:,.2f}–{above:,.2f}. "
                 "Tunggu konfirmasi 1H/15M dan hasil rilis macro; arah belum dipastikan."),
        "bull": (f"1H close di atas {above:,.2f} → retest bertahan → cek spot flow dan "
                 "DXY/yield sebelum menilai kelanjutan bullish."),
        "bear": (f"1H close di bawah {below:,.2f} → retest gagal → risiko penurunan; "
                 "cek spot flow dan DXY/yield sebelum konfirmasi."),
    }
    result = {
        "schema": MODEL, "schema_version": "1.0.0",
        "session": "DAILY_07_WIB", "date_wib": cutoff.astimezone(WIB).date().isoformat(),
        "cutoff_utc": _iso(cutoff), "captured_at_utc": _iso(now),
        "capture_timing": "ON_TIME" if now.astimezone(UTC) - cutoff <= timedelta(minutes=10) else "LATE_RECONSTRUCTION_FROM_CLOSED_CANDLES",
        "baseline_id": base.get("baseline_id"), "week_id": base.get("week_id"),
        "source_snapshot": close,
        "source_complete": False, "source_limitations": ["DXY_UNAVAILABLE", "US2Y_US10Y_UNAVAILABLE",
                                                         "OI_FUNDING_TAKER_UNAVAILABLE",
                                                         "MACRO_CONSENSUS_PARTIAL"],
        "status": "PARTIAL_SOURCE", "confidence": "LOW",
        "base": daily["base"], "bull": daily["bull"], "bear": daily["bear"],
        "bull_trigger": above, "bear_trigger": below,
        "last_closed_btc": mark, "scheduled_events": events,
        "note": "Batas candle D1 tertutup; kondisi DXY/yields/flow belum diverifikasi untuk pukul 07.00.",
        **NONE,
    }
    result["content_hash"] = _digest(result)
    return result


def _snapshot_path(research_root: Path | str, day: str) -> Path:
    return Path(research_root) / "spot_v4_weekly_macro_context_v1" / "daily_scenarios" / (day + ".json")


def publish_today(research_root: Path | str, *, now: datetime | None = None,
                  fetch: Callable[[str], tuple[str, Any]] = _http_get) -> dict[str, Any]:
    moment = now or datetime.now(UTC)
    day = _cutoff(moment).astimezone(WIB).date().isoformat()
    path = _snapshot_path(research_root, day)
    # Existing file is immutable, do not call network and do not silently repair corruption.
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved.get("content_hash") != _digest(saved) or saved.get("schema") != MODEL:
            raise ValueError("DAILY_IMMUTABLE_FILE_INVALID")
        return {"status": "ALREADY_PUBLISHED", "date_wib": day, "content_hash": saved["content_hash"]}
    roadmap = build_macro_roadmap(research_root, now=moment)
    new = build_snapshot(roadmap, now=moment, fetch=fetch)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Atomic hard-link publication: no consumer ever sees a half-written JSON.
    temp = path.with_name(f".{day}.{os.getpid()}.tmp")
    try:
        with temp.open("x", encoding="utf-8") as handle:
            json.dump(new, handle, sort_keys=True, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temp, path)  # fails atomically if another process won
        except FileExistsError:
            return publish_today(research_root, now=moment, fetch=fetch)
    finally:
        temp.unlink(missing_ok=True)
    return {"status": "PUBLISHED_FROZEN", "date_wib": day,
            "content_hash": new["content_hash"], "capture_timing": new["capture_timing"]}


def daily_today_view(research_root: Path | str, roadmap: Mapping[str, Any], *,
                     now: datetime | None = None) -> dict[str, Any]:
    moment = now or datetime.now(UTC)
    pending = {"status": "NOT_PUBLISHED", "session": "DAILY_07_WIB",
               "date_wib": moment.astimezone(WIB).date().isoformat(),
               "snapshot": None, "post_release": {"status": "NO_NEW_OFFICIAL_EVENT", "events": []}, **NONE}
    if roadmap.get("baseline") is None:
        return pending
    if moment.astimezone(UTC) < _cutoff(moment):
        return pending
    path = _snapshot_path(research_root, pending["date_wib"])
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 120_000:
        return pending
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {**pending, "status": "INVALID_SNAPSHOT"}
    b = roadmap["baseline"]
    if (snapshot.get("schema") != MODEL or snapshot.get("date_wib") != pending["date_wib"]
            or snapshot.get("baseline_id") != b.get("baseline_id")
            or snapshot.get("week_id") != b.get("week_id")
            or snapshot.get("cutoff_utc") != _iso(_cutoff(moment))
            or snapshot.get("content_hash") != _digest(snapshot)
            or any(snapshot.get(k) != v for k, v in NONE.items())):
        return {**pending, "status": "INVALID_SNAPSHOT"}
    upcoming = [e for e in (roadmap.get("events") or []) if
                e.get("event_id") in {x.get("event_id") for x in snapshot.get("scheduled_events") or []}]
    after = []
    for row in upcoming:
        corr = row.get("correction") or {}
        try:
            received = datetime.fromisoformat(str(corr.get("observed_at")).replace("Z", "+00:00")).astimezone(UTC)
        except (ValueError, TypeError):
            continue
        if corr.get("actual_verified") is True and received >= _cutoff(moment) and received <= moment.astimezone(UTC):
            after.append({"event_id": row.get("event_id"), "event_name": row.get("event_name"),
                          "actual": corr.get("actual"), "forecast_assessment": (corr.get("forecast_assessment") or {}).get("status"),
                          "observed_at": corr.get("observed_at"), "status": "OFFICIAL_VERIFIED"})
    revision = roadmap.get("revision")
    try:
        rev_at = datetime.fromisoformat(str((revision or {}).get("generated_at")).replace("Z", "+00:00")).astimezone(UTC)
    except (ValueError, TypeError):
        rev_at = None
    has_revision = bool(revision and rev_at and rev_at >= _cutoff(moment) and rev_at <= moment.astimezone(UTC))
    post = {"status": "M7_REVISION_PUBLISHED" if has_revision else "WAIT_MARKET_REACTION" if after else
            "NO_NEW_OFFICIAL_EVENT", "events": after,
            "revision_status": revision.get("path_status") if has_revision else None,
            "revision_id": revision.get("revision_id") if has_revision else None,
            "note": "M2 actual resmi bukan revisi jalur. Perlu M3 reaksi pasar dan M7 terverifikasi."}
    return {**pending, "status": "PUBLISHED", "snapshot": snapshot,
            "post_release": post}
