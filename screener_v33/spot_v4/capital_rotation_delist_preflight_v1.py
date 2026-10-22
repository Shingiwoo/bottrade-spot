"""Binance Spot delisting pre-download gate for Capital Rotation research.

Exact-pair policy: BTCUSDT is unrelated to BTCUSDC. No historical deletion.
The private key is header-only, read-only; do not touch BE or trading endpoints.
"""
from __future__ import annotations

from datetime import UTC, datetime
import json
import os
import re
from typing import Any, Mapping
from urllib.request import Request, urlopen

MODEL = "SPOT_V4_CR_SPOT_DELIST_PRE_DOWNLOAD_V1"
EXCHANGE_URL = "https://api.binance.com/api/v3/exchangeInfo"
DELIST_URL = "https://api.binance.com/sapi/v1/spot/delist-schedule"
API_KEY_ENV = "BINANCE_DELIST_READ_ONLY_API_KEY"
_SYMBOL = re.compile(r"^[A-Z0-9]+USDT$")


class DelistingPreflightError(RuntimeError):
    """Fail closed when authoritative eligibility is not verified."""


def _download_json(url: str, *, api_key: str | None = None, timeout: float = 12.0) -> Any:
    headers = {"Accept": "application/json", "User-Agent": "bottrade-spot-cr-delist/1"}
    if api_key is not None:
        headers["X-MBX-APIKEY"] = api_key
    req = Request(url, headers=headers)
    with urlopen(req, timeout=timeout) as response:
        return json.load(response)


def parse_exchange_info(data: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(data, dict) or not isinstance(data.get("symbols"), list):
        raise DelistingPreflightError("SPOT_EXCHANGE_INFO_SCHEMA_INVALID")
    result = {}
    for row in data["symbols"]:
        if not isinstance(row, dict):
            raise DelistingPreflightError("SPOT_EXCHANGE_INFO_SYMBOL_INVALID")
        symbol = str(row.get("symbol") or "").upper()
        if not symbol or symbol in result:
            raise DelistingPreflightError("SPOT_EXCHANGE_INFO_DUPLICATE_OR_MISSING_SYMBOL")
        result[symbol] = row
    if not result:
        raise DelistingPreflightError("SPOT_EXCHANGE_INFO_EMPTY")
    return result


def parse_delist_schedule(data: Any, *, now_ms: int) -> dict[str, int]:
    if not isinstance(data, list):
        raise DelistingPreflightError("SPOT_DELIST_SCHEDULE_SCHEMA_INVALID")
    result: dict[str, int] = {}
    for row in data:
        if not isinstance(row, dict):
            raise DelistingPreflightError("SPOT_DELIST_SCHEDULE_ENTRY_INVALID")
        timestamp = row.get("delistTime")
        symbols = row.get("symbols")
        if type(timestamp) is not int or timestamp < 1_000_000_000_000 or not isinstance(symbols, list):
            raise DelistingPreflightError("SPOT_DELIST_SCHEDULE_FIELDS_INVALID")
        for value in symbols:
            if not isinstance(value, str) or not re.fullmatch(r"[A-Z0-9]{2,32}", value):
                raise DelistingPreflightError("SPOT_DELIST_SCHEDULE_SYMBOL_INVALID")
            # An already expired symbol would be absent/non-TRADING on exchangeInfo.
            # Still protect against a lagged exchangeInfo snapshot.
            result[value] = min(timestamp, result.get(value, timestamp))
    return result


def classify_symbols(
    requested: list[str],
    exchange_data: Any,
    schedule_data: Any,
    *,
    now: datetime,
) -> dict[str, Any]:
    if now.tzinfo is None:
        raise ValueError("NOW_MUST_HAVE_TIMEZONE")
    market = parse_exchange_info(exchange_data)
    now_ms = int(now.astimezone(UTC).timestamp() * 1000)
    upcoming = parse_delist_schedule(schedule_data, now_ms=now_ms)
    accepted: list[str] = []
    skipped: list[dict[str, Any]] = []
    for original in requested:
        symbol = str(original).upper()
        if not _SYMBOL.fullmatch(symbol):
            raise DelistingPreflightError("SYMBOL_NOT_USDT_SPOT:" + symbol)
        entry = market.get(symbol)
        if not entry:
            skipped.append({"symbol": symbol, "status": "SKIP_NOT_LISTED_SPOT"})
        elif symbol in upcoming:
            delist_ms = upcoming[symbol]
            skipped.append({"symbol": symbol, "status": "SKIP_SCHEDULED_DELIST",
                            "delist_at_utc": datetime.fromtimestamp(delist_ms / 1000, UTC).isoformat()})
        elif entry.get("status") != "TRADING" or entry.get("quoteAsset") != "USDT" or entry.get("isSpotTradingAllowed") is False:
            skipped.append({"symbol": symbol, "status": "SKIP_NOT_TRADING_SPOT",
                            "exchange_status": str(entry.get("status") or "UNKNOWN")})
        else:
            accepted.append(symbol)
    return {
        "model": MODEL, "checked_at_utc": now.astimezone(UTC).isoformat(),
        "status": "PASS", "requested_count": len(requested),
        "accepted": accepted, "skipped": skipped,
        "schedule_count": len(upcoming),
        "exchange_info_source": EXCHANGE_URL, "delist_schedule_source": DELIST_URL,
        "history_deletion": "NONE",
    }


def fetch_and_classify(
    requested: list[str],
    *,
    now: datetime | None = None,
    api_key: str | None = None,
    timeout: float = 12,
) -> dict[str, Any]:
    value = api_key if api_key is not None else os.environ.get(API_KEY_ENV, "")
    value = value.strip()
    if not value:
        raise DelistingPreflightError("HOLD_DELIST_SCHEDULE_READONLY_KEY_MISSING")
    try:
        market = _download_json(EXCHANGE_URL, timeout=timeout)
        schedule = _download_json(DELIST_URL, api_key=value, timeout=timeout)
    except (OSError, ValueError, TimeoutError) as exc:
        raise DelistingPreflightError("HOLD_DELIST_SOURCE_UNAVAILABLE:" + type(exc).__name__) from None
    return classify_symbols(requested, market, schedule, now=now or datetime.now(UTC))
