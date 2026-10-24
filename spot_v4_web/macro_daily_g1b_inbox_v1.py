"""G1B-safe Macro Daily 07 WIB publication from *offline* reviewed kline packets.

This module must never query Binance REST/WebSocket or any other network.
It consumes an incoming separately-approved G1B provider packet, verifies
all four BTCUSDT intervals as closed at 07 WIB, and delegates immutable
publication to the existing Macro Daily V1 rules.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .macro_daily import INTERVALS, _cutoff, _digest, publish_today

MODEL = "SPOT_V4_MACRO_DAILY_G1B_OFFLINE_INBOX_V1"
SOURCE_ID = "BINANCE_FIRST_PARTY_PLUGIN"
STEPS_MS = {"1d": 86400000, "4h": 14400000, "1h": 3600000, "15m": 900000}
MAX_PACKET = 160000
NONE = {"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}

class SourceError(ValueError):
    pass


def read_packet(path: Path, *, now: datetime) -> tuple[dict[str,Any], str]:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_PACKET:
        raise SourceError("SOURCE_PACKET_MISSING_OR_UNSAFE")
    content = path.read_bytes()
    packet_sha = hashlib.sha256(content).hexdigest()
    try:
        obj = json.loads(content)
    except (TypeError,ValueError):
        raise SourceError("INVALID_SOURCE_JSON")
    if not isinstance(obj,dict) or obj.get("provider") != SOURCE_ID:
        raise SourceError("UNAPPROVED_SOURCE_PROVENANCE")
    if obj.get("asset") != "BTCUSDT":
        raise SourceError("SYMBOL_NOT_BTCUSDT")
    if obj.get("cutoff_utc") != _cutoff(now).isoformat().replace("+00:00","Z"):
        raise SourceError("SOURCE_CUTOFF_NOT_TODAY")
    close_ms = int(_cutoff(now).timestamp()*1000)-1
    if obj.get("close_ms") != close_ms:
        raise SourceError("SOURCE_CUTOFF_MS_MISMATCH")
    series = obj.get("series")
    if not isinstance(series,dict) or set(series)!=set(INTERVALS):
        raise SourceError("FOUR_TIMEFRAMES_REQUIRED")
    for interval, length in INTERVALS.items():
        bars = series[interval]
        if not isinstance(bars,list) or len(bars)!=length:
            raise SourceError("CANDLE_COUNT_INCOMPLETE:"+interval)
        last = None
        for bar in bars:
            if not isinstance(bar,list) or len(bar)<7:
                raise SourceError("MALFORMED_KLINE:"+interval)
            try:
                open_ms = int(bar[0]); end_ms = int(bar[6])
                op,hi,lo,cl = (float(bar[i]) for i in (1,2,3,4))
            except (TypeError,ValueError,IndexError):
                raise SourceError("BAD_KLINE_VALUES:"+interval)
            step=STEPS_MS[interval]
            if end_ms!=open_ms+step-1 or end_ms>close_ms:
                raise SourceError("OPEN_CLOSE_ALIGNMENT:"+interval)
            if last is not None and open_ms-last!=step:
                raise SourceError("CANDLE_GAP_OR_DUPLICATE:"+interval)
            if not all(math.isfinite(v) for v in (op,hi,lo,cl)) or min(op,hi,lo,cl)<=0:
                raise SourceError("INVALID_POSITIVE_OHLC:"+interval)
            if hi<max(op,cl) or lo>min(op,cl):
                raise SourceError("BAD_HIGH_LOW:"+interval)
            last=open_ms
        if int(bars[-1][6])!=close_ms:
            raise SourceError("LATEST_CANDLE_NOT_CLOSED:"+interval)
    return obj,packet_sha


def make_offline_fetch(obj: dict[str,Any]):
    series=obj["series"]
    def fetch(url: str):
        parsed=urlparse(url)
        query=parse_qs(parsed.query)
        if parsed.scheme!="https" or parsed.hostname!="api.binance.com" or parsed.path!="/api/v3/klines":
            raise SourceError("UNEXPECTED_HISTORICAL_SOURCE_URL")
        interval=(query.get("interval") or [None])[0]
        if interval not in INTERVALS or query.get("symbol")!=["BTCUSDT"]:
            raise SourceError("INVALID_BINANCE_SYMBOL_OR_INTERVAL")
        if query.get("endTime") != [str(obj["close_ms"])]:
            raise SourceError("BINANCE_CUTOFF_MISMATCH")
        if query.get("limit") != [str(INTERVALS[interval])]:
            raise SourceError("SOURCE_LIMIT_MISMATCH")
        # No HTTP: URL is solely a validation identifier for the existing
        # Macro Daily V1 source interface.
        return url,series[interval]
    return fetch


def consume(root: Path|str, *, now:datetime|None=None, inbox:Path|None=None) -> dict[str,Any]:
    moment=now or datetime.now(UTC)
    if moment.utcoffset() is None:
        raise SourceError("TIMEZONE_REQUIRED")
    if moment.astimezone(UTC)<_cutoff(moment):
        return {"status":"BEFORE_DAILY_CUTOFF","decision_authority":"NONE"}
    home=Path(root)/"spot_v4_weekly_macro_context_v1"
    day=_cutoff(moment).astimezone(UTC).date().isoformat()
    daily=home/"daily_scenarios"/(day+".json")
    source=inbox or (home/"daily_source_inbox"/(day+".json"))
    # Existing daily snapshots are immutable; never overwrite or repair silently.
    if daily.is_file():
        if daily.is_symlink() or daily.stat().st_size>120000:
            raise SourceError("EXISTING_DAILY_SNAPSHOT_UNSAFE")
        saved=json.loads(daily.read_text(encoding="utf8"))
        if saved.get("schema")!="SPOT_V4_MACRO_DAILY_SNAPSHOT_V1" or saved.get("content_hash")!=_digest(saved):
            raise SourceError("EXISTING_DAILY_SNAPSHOT_INVALID")
        return {"status":"ALREADY_PUBLISHED","day":day,
                "capture_timing":saved.get("capture_timing"),
                "content_hash":saved["content_hash"],"decision_authority":"NONE"}
    if not source.is_file():
        return {"status":"WAIT_APPROVED_SOURCE_PACKET","day":day,"decision_authority":"NONE"}
    # Safe path and provider content; unavailable/mismatched packets fail closed.
    packet,sha=read_packet(source,now=moment)
    result=publish_today(home.parent,now=moment,fetch=make_offline_fetch(packet))
    return {**result,"source":"G1B_OFFLINE_INBOX_NO_NETWORK",
            "source_sha256":sha,"decision_authority":"NONE",
            "ready_effect":"NONE","execution_effect":"NONE"}
