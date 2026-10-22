from __future__ import annotations

"""Historical Binance Spot store for Capital Rotation V1.

This module is research/shadow infrastructure only.  It downloads Binance-owned
public data, normalizes it into deterministic gzip CSV partitions, and records
source provenance.  It has no READY/PAPER/Telegram/BE/live-order authority.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import time
from typing import Any, Iterable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import zipfile

from screener_v33.config import is_excluded_spot_symbol

MODEL = "SPOT_V4_CAPITAL_ROTATION_HISTORY_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

SELF_DOWNLOAD_START = date(2025, 9, 1)
PRIMARY_REPLAY_START = date(2026, 1, 1)
FULL_UNIVERSE_INTERVALS = ("1h", "1d")
TARGETED_INTERVALS = ("5m", "15m")
INTERVALS = TARGETED_INTERVALS + FULL_UNIVERSE_INTERVALS
S3_LIST_BASE = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DATA_BASE = "https://data.binance.vision/"
REST_BASE = "https://api.binance.com"
USER_AGENT = "bottrade-spot-capital-rotation-history/1.0"
S3_NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
USDT_SYMBOL_RE = re.compile(r"^[A-Z0-9]+USDT$")
LEVERAGED_BASE_RE = re.compile(r".*(?:UP|DOWN|BULL|BEAR)$")

KLINE_FIELDS = (
    "open_time_ms",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time_ms",
    "quote_asset_volume",
    "trades",
    "taker_buy_base_volume",
    "taker_buy_quote_volume",
)

_INTERVAL_MS = {
    "5m": 5 * 60 * 1000,
    "15m": 15 * 60 * 1000,
    "1h": 60 * 60 * 1000,
    "1d": 24 * 60 * 60 * 1000,
}


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def normalize_epoch_ms(value: int) -> int:
    """Normalize Binance archive millisecond/microsecond epochs to milliseconds."""
    raw = int(value)
    if raw >= 100_000_000_000_000:
        return raw // 1000
    if raw >= 100_000_000_000:
        return raw
    raise ValueError(f"UNSUPPORTED_TIMESTAMP:{value}")


def base_asset(symbol: str) -> str:
    value = str(symbol or "").strip().upper()
    if not value.endswith("USDT"):
        raise ValueError(f"NOT_USDT_SYMBOL:{symbol}")
    return value[:-4]


def rotation_symbol_allowed(symbol: str) -> bool:
    value = str(symbol or "").strip().upper()
    if not USDT_SYMBOL_RE.fullmatch(value):
        return False
    if is_excluded_spot_symbol(value):
        return False
    return LEVERAGED_BASE_RE.fullmatch(base_asset(value)) is None


def _http_bytes(url: str, *, timeout: float = 30.0, retries: int = 3) -> bytes:
    last: Exception | None = None
    for attempt in range(max(1, retries)):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=timeout) as response:
                return response.read()
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last = exc
            if isinstance(exc, HTTPError) and exc.code == 404:
                raise
            if attempt + 1 < max(1, retries):
                time.sleep(min(2.0, 0.25 * (2**attempt)))
    raise RuntimeError(f"HTTP_RETRY_EXHAUSTED:{url}:{type(last).__name__}:{last}")


def list_s3(
    prefix: str,
    *,
    delimiter: str | None = None,
    timeout: float = 30.0,
    retries: int = 3,
) -> tuple[list[str], list[str]]:
    keys: list[str] = []
    common: list[str] = []
    marker: str | None = None
    while True:
        params: dict[str, Any] = {"prefix": prefix, "max-keys": 1000}
        if delimiter:
            params["delimiter"] = delimiter
        if marker:
            params["marker"] = marker
        raw = _http_bytes(
            S3_LIST_BASE + "?" + urlencode(params),
            timeout=timeout,
            retries=retries,
        )
        root = ET.fromstring(raw)
        keys.extend(
            node.text or ""
            for node in root.findall("s3:Contents/s3:Key", S3_NS)
        )
        common.extend(
            node.text or ""
            for node in root.findall("s3:CommonPrefixes/s3:Prefix", S3_NS)
        )
        truncated = (
            root.findtext("s3:IsTruncated", default="false", namespaces=S3_NS)
            or "false"
        ).lower() == "true"
        if not truncated:
            return keys, common
        marker = (
            root.findtext("s3:NextMarker", default="", namespaces=S3_NS)
            or (keys[-1] if keys else common[-1])
        )


def discover_archive_usdt_symbols(
    *,
    timeout: float = 30.0,
    retries: int = 3,
) -> list[str]:
    """Discover symbols from Binance archive prefixes, avoiding survivorship-only exchangeInfo."""
    symbols: set[str] = set()
    for cadence in ("monthly", "daily"):
        _keys, prefixes = list_s3(
            f"data/spot/{cadence}/klines/",
            delimiter="/",
            timeout=timeout,
            retries=retries,
        )
        for item in prefixes:
            symbol = item.rstrip("/").split("/")[-1].upper()
            if rotation_symbol_allowed(symbol):
                symbols.add(symbol)
    return sorted(symbols)


def month_key(day: date) -> str:
    return day.strftime("%Y-%m")


def iter_months(start: date, end: date) -> Iterable[date]:
    cur = date(start.year, start.month, 1)
    stop = date(end.year, end.month, 1)
    while cur <= stop:
        yield cur
        cur = date(cur.year + 1, 1, 1) if cur.month == 12 else date(cur.year, cur.month + 1, 1)


@dataclass(frozen=True)
class ArchivePeriod:
    cadence: str
    period: str


def archive_period_plan(start: date, end: date) -> tuple[ArchivePeriod, ...]:
    """Use monthly archives for closed months and daily archives for end month."""
    if end < start:
        raise ValueError("END_BEFORE_START")
    out: list[ArchivePeriod] = []
    end_month = date(end.year, end.month, 1)
    for month in iter_months(start, end):
        if month < end_month:
            out.append(ArchivePeriod("monthly", month.strftime("%Y-%m")))
    cur = max(start, end_month)
    while cur <= end:
        out.append(ArchivePeriod("daily", cur.isoformat()))
        cur += timedelta(days=1)
    return tuple(out)


def archive_url(symbol: str, interval: str, period: ArchivePeriod) -> str:
    symbol = symbol.upper()
    if interval not in INTERVALS:
        raise ValueError(f"INTERVAL_UNSUPPORTED:{interval}")
    return (
        f"{DATA_BASE}data/spot/{period.cadence}/klines/"
        f"{symbol}/{interval}/{symbol}-{interval}-{period.period}.zip"
    )


def _row_from_csv(raw: list[str]) -> dict[str, Any]:
    if len(raw) < 11:
        raise ValueError(f"KLINE_ROW_TOO_SHORT:{len(raw)}")
    return {
        "open_time_ms": normalize_epoch_ms(int(raw[0])),
        "open": float(raw[1]),
        "high": float(raw[2]),
        "low": float(raw[3]),
        "close": float(raw[4]),
        "volume": float(raw[5]),
        "close_time_ms": normalize_epoch_ms(int(raw[6])),
        "quote_asset_volume": float(raw[7]),
        "trades": int(raw[8]),
        "taker_buy_base_volume": float(raw[9]),
        "taker_buy_quote_volume": float(raw[10]),
    }


def parse_archive_zip(raw_zip: bytes) -> list[dict[str, Any]]:
    with zipfile.ZipFile(io.BytesIO(raw_zip)) as archive:
        names = [name for name in archive.namelist() if not name.endswith("/")]
        if len(names) != 1:
            raise ValueError(f"ARCHIVE_MEMBER_COUNT:{len(names)}")
        with archive.open(names[0]) as fh:
            text = io.TextIOWrapper(fh, encoding="utf-8", newline="")
            rows = [_row_from_csv(row) for row in csv.reader(text) if row]
    return normalize_rows(rows)


def normalize_rows(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Sort and de-duplicate on open_time; later evidence wins deterministically."""
    mapping: dict[int, dict[str, Any]] = {}
    for source in rows:
        row = dict(source)
        open_ms = normalize_epoch_ms(int(row["open_time_ms"]))
        close_ms = normalize_epoch_ms(int(row["close_time_ms"]))
        if close_ms < open_ms:
            raise ValueError(f"KLINE_TIME_INVERTED:{open_ms}:{close_ms}")
        row["open_time_ms"] = open_ms
        row["close_time_ms"] = close_ms
        for key in ("open", "high", "low", "close", "volume", "quote_asset_volume",
                    "taker_buy_base_volume", "taker_buy_quote_volume"):
            row[key] = float(row[key])
        row["trades"] = int(row["trades"])
        if row["high"] < row["low"]:
            raise ValueError(f"KLINE_HIGH_LT_LOW:{open_ms}")
        mapping[open_ms] = row
    return [mapping[key] for key in sorted(mapping)]


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def partition_path(root: Path, symbol: str, interval: str, month: str) -> Path:
    return (
        root
        / "market"
        / "binance"
        / "spot"
        / "capital_rotation_v1"
        / "normalized"
        / interval
        / symbol
        / f"{symbol}-{interval}-{month}.csv.gz"
    )


def manifest_path(root: Path, symbol: str, interval: str) -> Path:
    return (
        root
        / "market"
        / "binance"
        / "spot"
        / "capital_rotation_v1"
        / "manifests"
        / interval
        / f"{symbol}.json"
    )


def read_partition(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        return normalize_rows(reader)


def write_partition_atomic(path: Path, rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    normalized = normalize_rows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temp.open("wb") as raw_fh:
        with gzip.GzipFile(filename="", fileobj=raw_fh, mode="wb", compresslevel=6, mtime=0) as gz_fh:
            with io.TextIOWrapper(gz_fh, encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(KLINE_FIELDS))
                writer.writeheader()
                for row in normalized:
                    writer.writerow({field: row[field] for field in KLINE_FIELDS})
    os.replace(temp, path)
    raw = path.read_bytes()
    return {
        "rows": len(normalized),
        "first_open_time_ms": normalized[0]["open_time_ms"] if normalized else None,
        "last_open_time_ms": normalized[-1]["open_time_ms"] if normalized else None,
        "sha256": sha256_bytes(raw),
        "bytes": len(raw),
    }


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return dict(value) if isinstance(value, Mapping) else {}


def _month_from_rows(rows: list[dict[str, Any]]) -> str:
    if not rows:
        raise ValueError("EMPTY_ROWS")
    return datetime.fromtimestamp(rows[0]["open_time_ms"] / 1000, tz=UTC).strftime("%Y-%m")


def _filter_range(rows: Iterable[Mapping[str, Any]], start: date, end: date) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        stamp = datetime.fromtimestamp(int(row["open_time_ms"]) / 1000, tz=UTC).date()
        if start <= stamp <= end:
            out.append(dict(row))
    return normalize_rows(out)


def _fetch_rest_json(
    path: str,
    params: Mapping[str, Any],
    *,
    timeout: float,
    retries: int,
) -> Any:
    url = REST_BASE + path + "?" + urlencode(params)
    return json.loads(_http_bytes(url, timeout=timeout, retries=retries))


def fetch_rest_tail(
    symbol: str,
    interval: str,
    *,
    start_ms: int,
    end_ms: int,
    timeout: float = 30.0,
    retries: int = 3,
) -> list[dict[str, Any]]:
    if interval not in INTERVALS:
        raise ValueError(f"INTERVAL_UNSUPPORTED:{interval}")
    out: list[dict[str, Any]] = []
    cursor = int(start_ms)
    step = _INTERVAL_MS[interval]
    while cursor <= end_ms:
        payload = _fetch_rest_json(
            "/api/v3/klines",
            {
                "symbol": symbol,
                "interval": interval,
                "startTime": cursor,
                "endTime": end_ms,
                "limit": 1000,
            },
            timeout=timeout,
            retries=retries,
        )
        if not isinstance(payload, list) or not payload:
            break
        page = [_row_from_csv([str(x) for x in row]) for row in payload]
        # Validate Binance responses against the requested closed-bar window
        # rather than trusting pagination to enforce startTime/endTime.
        previous_open = cursor - step
        for row in page:
            bar_open = int(row["open_time_ms"])
            bar_close = int(row["close_time_ms"])
            if not cursor <= bar_open <= end_ms:
                raise ValueError("REST_TAIL_CANDLE_OUTSIDE_REQUESTED_WINDOW")
            if bar_open % step or bar_close != bar_open + step - 1:
                raise ValueError("REST_TAIL_NONCANONICAL_CLOSED_CANDLE")
            if bar_open <= previous_open:
                raise ValueError("REST_TAIL_NONMONOTONIC_PAGE")
            previous_open = bar_open
        out.extend(page)
        last = page[-1]["open_time_ms"]
        next_cursor = last + step
        if next_cursor <= cursor:
            break
        cursor = next_cursor
        if len(page) < 1000:
            break
    return normalize_rows(out)


def latest_closed_open_ms(interval: str, now: datetime | None = None) -> int:
    stamp = (now or datetime.now(UTC)).astimezone(UTC)
    if interval in {"5m", "15m"}:
        minutes = 5 if interval == "5m" else 15
        minute = (stamp.minute // minutes) * minutes
        current = stamp.replace(minute=minute, second=0, microsecond=0)
        return int((current - timedelta(minutes=minutes)).timestamp() * 1000)
    if interval == "1h":
        current = stamp.replace(minute=0, second=0, microsecond=0)
        return int((current - timedelta(hours=1)).timestamp() * 1000)
    if interval == "1d":
        current = stamp.replace(hour=0, minute=0, second=0, microsecond=0)
        return int((current - timedelta(days=1)).timestamp() * 1000)
    raise ValueError(f"INTERVAL_UNSUPPORTED:{interval}")


def backfill_symbol_interval(
    root: Path,
    *,
    symbol: str,
    interval: str,
    start: date,
    archive_end: date,
    rest_tail: bool = True,
    rest_tail_max_days: int = 7,
    timeout: float = 30.0,
    retries: int = 3,
    force: bool = False,
    now: datetime | None = None,
    source_git_sha: str | None = None,
) -> dict[str, Any]:
    symbol = symbol.upper()
    if not rotation_symbol_allowed(symbol):
        raise ValueError(f"SYMBOL_NOT_ELIGIBLE:{symbol}")
    if interval not in INTERVALS:
        raise ValueError(f"INTERVAL_UNSUPPORTED:{interval}")
    if start < SELF_DOWNLOAD_START:
        raise ValueError(f"START_BEFORE_CANONICAL_WINDOW:{start}")
    # Default remains 7 days. An explicitly approved, delisting-preflighted
    # caller may opt into a bounded extended recovery (no global unlock).
    if not isinstance(rest_tail_max_days, int) or not 1 <= rest_tail_max_days <= 30:
        raise ValueError("REST_TAIL_MAX_DAYS_MUST_BE_1_TO_30")

    mpath = manifest_path(root, symbol, interval)
    manifest = _load_json(mpath)
    sources = list(manifest.get("sources") or [])
    completed = {
        str(item.get("source_key"))
        for item in sources
        if isinstance(item, Mapping) and item.get("status") == "PASS"
    }

    changed_months: set[str] = set()
    archive_rows = 0
    skipped_sources = 0
    source_failures: list[dict[str, Any]] = []

    for period in archive_period_plan(start, archive_end):
        source_key = f"{period.cadence}:{period.period}"
        url = archive_url(symbol, interval, period)
        if source_key in completed and not force:
            skipped_sources += 1
            continue
        try:
            raw = _http_bytes(url, timeout=timeout, retries=retries)
            rows = _filter_range(parse_archive_zip(raw), start, archive_end)
        except HTTPError as exc:
            if exc.code == 404:
                source_failures.append({
                    "source_key": source_key,
                    "url": url,
                    "status": "NOT_AVAILABLE",
                    "http_status": 404,
                })
                continue
            raise
        if not rows:
            source_failures.append({
                "source_key": source_key,
                "url": url,
                "status": "EMPTY",
            })
            continue

        month = _month_from_rows(rows)
        target = partition_path(root, symbol, interval, month)
        merged = normalize_rows([*read_partition(target), *rows])
        stats = write_partition_atomic(target, merged)
        changed_months.add(month)
        archive_rows += len(rows)
        entry = {
            "source_key": source_key,
            "source_id": "BINANCE_PUBLIC_ARCHIVE",
            "history_mode": "CANONICAL_SELF_DOWNLOADED",
            "url": url,
            "retrieved_at": iso_now(),
            "source_sha256": sha256_bytes(raw),
            "source_rows": len(rows),
            "normalized_partition": str(target),
            "normalized_partition_sha256": stats["sha256"],
            "status": "PASS",
        }
        sources = [
            item for item in sources
            if not (isinstance(item, Mapping) and item.get("source_key") == source_key)
        ]
        sources.append(entry)

    rest_rows = 0
    rest_tail_state = "DISABLED" if not rest_tail else "PENDING"
    if rest_tail:
        existing_last: int | None = None
        for month in iter_months(start, archive_end):
            target = partition_path(root, symbol, interval, month.strftime("%Y-%m"))
            rows = read_partition(target)
            if rows:
                candidate = int(rows[-1]["open_time_ms"])
                existing_last = candidate if existing_last is None else max(existing_last, candidate)

        closed_ms = latest_closed_open_ms(interval, now)
        start_ms = (
            existing_last + _INTERVAL_MS[interval]
            if existing_last is not None
            else int(datetime.combine(start, datetime.min.time(), tzinfo=UTC).timestamp() * 1000)
        )
        recent_tail = (
            existing_last is not None
            and 0 <= closed_ms - existing_last <= rest_tail_max_days * 24 * 60 * 60 * 1000
        )
        if existing_last is None:
            rest_tail_state = "SKIPPED_NO_ARCHIVE_HISTORY"
        elif not recent_tail:
            rest_tail_state = "SKIPPED_HISTORICAL_INACTIVE"
        elif start_ms <= closed_ms:
            rest_tail_state = "FETCHED"
            rows = fetch_rest_tail(
                symbol,
                interval,
                start_ms=start_ms,
                end_ms=closed_ms,
                timeout=timeout,
                retries=retries,
            )
            rest_rows = len(rows)
            by_month: dict[str, list[dict[str, Any]]] = {}
            for row in rows:
                month = datetime.fromtimestamp(row["open_time_ms"] / 1000, tz=UTC).strftime("%Y-%m")
                by_month.setdefault(month, []).append(row)
            for month, month_rows in by_month.items():
                target = partition_path(root, symbol, interval, month)
                merged = normalize_rows([*read_partition(target), *month_rows])
                write_partition_atomic(target, merged)
                changed_months.add(month)
            if rows:
                sources.append({
                    "source_key": f"rest-tail:{rows[0]['open_time_ms']}:{rows[-1]['open_time_ms']}",
                    "source_id": "BINANCE_SPOT_REST",
                    "history_mode": "CANONICAL_SELF_DOWNLOADED",
                    "url": f"{REST_BASE}/api/v3/klines",
                    "retrieved_at": iso_now(),
                    "source_rows": len(rows),
                    "first_open_time_ms": rows[0]["open_time_ms"],
                    "last_open_time_ms": rows[-1]["open_time_ms"],
                    "status": "PASS",
                })

    all_rows = 0
    first_ms: int | None = None
    last_ms: int | None = None
    partition_records: list[dict[str, Any]] = []
    data_base = root / "market/binance/spot/capital_rotation_v1/normalized" / interval / symbol
    for path in sorted(data_base.glob(f"{symbol}-{interval}-*.csv.gz")) if data_base.is_dir() else []:
        rows = read_partition(path)
        if not rows:
            continue
        stats = {
            "path": str(path),
            "rows": len(rows),
            "first_open_time_ms": rows[0]["open_time_ms"],
            "last_open_time_ms": rows[-1]["open_time_ms"],
            "sha256": sha256_bytes(path.read_bytes()),
        }
        partition_records.append(stats)
        all_rows += len(rows)
        first_ms = stats["first_open_time_ms"] if first_ms is None else min(first_ms, stats["first_open_time_ms"])
        last_ms = stats["last_open_time_ms"] if last_ms is None else max(last_ms, stats["last_open_time_ms"])

    manifest = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": symbol,
        "interval": interval,
        "self_download_start": SELF_DOWNLOAD_START.isoformat(),
        "primary_replay_start": PRIMARY_REPLAY_START.isoformat(),
        "requested_start": start.isoformat(),
        "archive_end": archive_end.isoformat(),
        "updated_at": iso_now(),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "history_mode": "CANONICAL_SELF_DOWNLOADED",
        "source_git_sha": source_git_sha,
        "rest_tail_state": rest_tail_state,
        "rest_tail_max_days": rest_tail_max_days,
        "rows": all_rows,
        "first_open_time_ms": first_ms,
        "last_open_time_ms": last_ms,
        "sources": sorted(
            sources,
            key=lambda item: str(item.get("source_key") or ""),
        ),
        "source_failures": source_failures,
        "partitions": partition_records,
    }
    _atomic_json(mpath, manifest)
    return {
        "symbol": symbol,
        "interval": interval,
        "manifest": str(mpath),
        "rows_total": all_rows,
        "archive_rows_ingested": archive_rows,
        "rest_rows_ingested": rest_rows,
        "rest_tail_state": rest_tail_state,
        "source_git_sha": source_git_sha,
        "sources_skipped": skipped_sources,
        "source_failures": len(source_failures),
        "changed_months": sorted(changed_months),
        "first_open_time_ms": first_ms,
        "last_open_time_ms": last_ms,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
