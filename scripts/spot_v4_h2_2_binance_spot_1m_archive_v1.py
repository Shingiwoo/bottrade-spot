#!/usr/bin/env python3
from __future__ import annotations

"""H2.2 Binance Spot 1m historical archive downloader.

Source of truth is the public data.binance.vision S3 archive, not the current
exchangeInfo symbol list. Raw ZIPs are preserved byte-for-byte; normalization
belongs to H2.3.
"""

import argparse
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, timedelta
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import time
from typing import Any, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import zipfile

MODEL = "SPOT_V4_H2_2_BINANCE_SPOT_1M_ARCHIVE_DOWNLOADER_V1"
SCHEMA_VERSION = "1.0.0"
S3_LIST_BASE = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DATA_BASE = "https://data.binance.vision/"
MONTHLY_PREFIX = "data/spot/monthly/klines"
DAILY_PREFIX = "data/spot/daily/klines"
INTERVAL = "1m"
DEFAULT_ROOT = Path("/mnt/bottrade-data")
DEFAULT_START = date(2024, 1, 1)
MIN_FREE_GIB_DEFAULT = 120.0
USER_AGENT = "bottrade-spot-h2-2-archive/1.0"
SYMBOL_RE = re.compile(r"^[A-Z0-9]+USDT$")
MONTHLY_RE = re.compile(r"^(?P<symbol>[A-Z0-9]+)-1m-(?P<ym>\d{4}-\d{2})\.zip$")
DAILY_RE = re.compile(r"^(?P<symbol>[A-Z0-9]+)-1m-(?P<ymd>\d{4}-\d{2}-\d{2})\.zip$")


@dataclass(frozen=True)
class ArchiveItem:
    symbol: str
    cadence: str
    period: str
    year: int
    key: str
    checksum_key: str
    filename: str

    def local_relpath(self) -> Path:
        return Path("market/binance/spot/raw/klines/1m") / str(self.year) / self.symbol / self.cadence / self.filename


def _iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _append_jsonl(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(value, sort_keys=True, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def _http_bytes(url: str, *, timeout: float, retries: int, headers: dict[str, str] | None = None) -> bytes:
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
            with urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last = exc
            if isinstance(exc, HTTPError) and exc.code == 404:
                raise
            if attempt + 1 >= retries:
                break
            time.sleep(min(8.0, 0.75 * (2 ** attempt)))
    raise RuntimeError(f"HTTP_RETRY_EXHAUSTED:{url}:{type(last).__name__}:{last}")


def _list_s3(
    *,
    prefix: str,
    delimiter: str | None = None,
    timeout: float = 15.0,
    retries: int = 4,
) -> tuple[list[str], list[str]]:
    keys: list[str] = []
    common: list[str] = []
    marker: str | None = None
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    while True:
        params: dict[str, Any] = {"prefix": prefix, "max-keys": 1000}
        if delimiter:
            params["delimiter"] = delimiter
        if marker:
            params["marker"] = marker
        url = S3_LIST_BASE + "?" + urlencode(params)
        root = ET.fromstring(_http_bytes(url, timeout=timeout, retries=retries))
        keys.extend(x.text or "" for x in root.findall("s3:Contents/s3:Key", ns))
        common.extend(x.text or "" for x in root.findall("s3:CommonPrefixes/s3:Prefix", ns))
        truncated = (root.findtext("s3:IsTruncated", default="false", namespaces=ns) or "false").lower() == "true"
        if not truncated:
            break
        next_marker = root.findtext("s3:NextMarker", default="", namespaces=ns)
        if next_marker:
            marker = next_marker
        elif keys:
            marker = keys[-1]
        elif common:
            marker = common[-1]
        else:
            raise RuntimeError(f"S3_LIST_TRUNCATED_WITHOUT_MARKER:{prefix}")
    return keys, common


def discover_usdt_symbols(*, timeout: float = 15.0, retries: int = 4) -> list[str]:
    symbols: set[str] = set()
    for cadence in ("monthly", "daily"):
        prefix = f"data/spot/{cadence}/klines/"
        _keys, common = _list_s3(prefix=prefix, delimiter="/", timeout=timeout, retries=retries)
        for value in common:
            tail = value.rstrip("/").split("/")[-1].upper()
            if SYMBOL_RE.fullmatch(tail):
                symbols.add(tail)
    return sorted(symbols)


def _parse_month(period: str) -> tuple[date, date]:
    first = date.fromisoformat(period + "-01")
    if first.month == 12:
        nxt = date(first.year + 1, 1, 1)
    else:
        nxt = date(first.year, first.month + 1, 1)
    return first, nxt - timedelta(days=1)


def _archive_items_for_symbol(
    symbol: str,
    *,
    start: date,
    end: date,
    timeout: float,
    retries: int,
) -> list[ArchiveItem]:
    monthly_keys, _ = _list_s3(
        prefix=f"{MONTHLY_PREFIX}/{symbol}/{INTERVAL}/",
        timeout=timeout,
        retries=retries,
    )
    daily_keys, _ = _list_s3(
        prefix=f"{DAILY_PREFIX}/{symbol}/{INTERVAL}/",
        timeout=timeout,
        retries=retries,
    )

    monthly: dict[str, ArchiveItem] = {}
    monthly_periods: set[str] = set()
    for key in monthly_keys:
        if not key.endswith(".zip"):
            continue
        filename = key.rsplit("/", 1)[-1]
        match = MONTHLY_RE.fullmatch(filename)
        if not match or match.group("symbol") != symbol:
            continue
        period = match.group("ym")
        first, last = _parse_month(period)
        if last < start or first > end:
            continue
        # Use a monthly archive only if the requested date range covers the
        # complete month. Partial boundary months are filled from daily files.
        if start <= first and last <= end:
            item = ArchiveItem(symbol, "monthly", period, first.year, key, key + ".CHECKSUM", filename)
            monthly[period] = item
            monthly_periods.add(period)

    daily: list[ArchiveItem] = []
    for key in daily_keys:
        if not key.endswith(".zip"):
            continue
        filename = key.rsplit("/", 1)[-1]
        match = DAILY_RE.fullmatch(filename)
        if not match or match.group("symbol") != symbol:
            continue
        day = date.fromisoformat(match.group("ymd"))
        if day < start or day > end:
            continue
        ym = day.strftime("%Y-%m")
        if ym in monthly_periods:
            continue
        daily.append(ArchiveItem(symbol, "daily", day.isoformat(), day.year, key, key + ".CHECKSUM", filename))

    return sorted([*monthly.values(), *daily], key=lambda x: (x.period, x.cadence, x.filename))


def build_plan(
    *,
    symbols: Iterable[str],
    start: date,
    end: date,
    timeout: float,
    retries: int,
) -> list[ArchiveItem]:
    out: list[ArchiveItem] = []
    for symbol in sorted(set(x.upper() for x in symbols)):
        if not SYMBOL_RE.fullmatch(symbol):
            raise ValueError(f"SYMBOL_NOT_USDT_SPOT_FORMAT:{symbol}")
        out.extend(_archive_items_for_symbol(symbol, start=start, end=end, timeout=timeout, retries=retries))
    return sorted(out, key=lambda x: (x.symbol, x.period, x.cadence, x.filename))


def _parse_checksum(raw: bytes, filename: str) -> str:
    text = raw.decode("utf-8", "replace").strip()
    if not text:
        raise RuntimeError(f"CHECKSUM_EMPTY:{filename}")
    first = text.splitlines()[0].strip()
    parts = first.split()
    if not parts or not re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]):
        raise RuntimeError(f"CHECKSUM_INVALID:{filename}:{first[:160]}")
    if len(parts) > 1:
        referenced = parts[-1].lstrip("*")
        if Path(referenced).name != filename:
            raise RuntimeError(f"CHECKSUM_FILENAME_MISMATCH:{filename}:{referenced}")
    return parts[0].lower()


def _free_bytes(path: Path) -> int:
    probe = path
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    return shutil.disk_usage(probe).free


def _download_resumable(
    url: str,
    part_path: Path,
    *,
    timeout: float,
    retries: int,
) -> int:
    part_path.parent.mkdir(parents=True, exist_ok=True)
    last: Exception | None = None
    for attempt in range(retries):
        existing = part_path.stat().st_size if part_path.exists() else 0
        headers = {"User-Agent": USER_AGENT}
        if existing:
            headers["Range"] = f"bytes={existing}-"
        try:
            req = Request(url, headers=headers)
            with urlopen(req, timeout=timeout) as resp:
                status = getattr(resp, "status", resp.getcode())
                mode = "ab" if existing and status == 206 else "wb"
                if existing and status != 206:
                    existing = 0
                with part_path.open(mode) as fh:
                    while True:
                        chunk = resp.read(1024 * 1024)
                        if not chunk:
                            break
                        fh.write(chunk)
            return part_path.stat().st_size
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last = exc
            if isinstance(exc, HTTPError) and exc.code == 404:
                raise
            if attempt + 1 >= retries:
                break
            time.sleep(min(8.0, 0.75 * (2 ** attempt)))
    raise RuntimeError(f"DOWNLOAD_RETRY_EXHAUSTED:{url}:{type(last).__name__}:{last}")


def _verify_zip(path: Path) -> None:
    try:
        with zipfile.ZipFile(path, "r") as zf:
            names = [x for x in zf.namelist() if not x.endswith("/")]
            if not names:
                raise RuntimeError(f"ZIP_EMPTY:{path.name}")
            bad = zf.testzip()
            if bad is not None:
                raise RuntimeError(f"ZIP_CRC_FAIL:{path.name}:{bad}")
    except zipfile.BadZipFile as exc:
        raise RuntimeError(f"ZIP_INVALID:{path.name}:{exc}") from exc


def _download_one(
    item: ArchiveItem,
    *,
    root: Path,
    min_free_bytes: int,
    timeout: float,
    retries: int,
) -> dict[str, Any]:
    started = _iso_now()
    dest = root / item.local_relpath()
    checksum_dest = dest.with_name(dest.name + ".CHECKSUM")
    part = dest.with_name(dest.name + ".part")

    checksum_raw = _http_bytes(DATA_BASE + item.checksum_key, timeout=timeout, retries=retries)
    expected = _parse_checksum(checksum_raw, item.filename)

    if dest.is_file():
        actual = _sha256_file(dest)
        if actual == expected:
            checksum_dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = checksum_dest.with_name(checksum_dest.name + ".tmp")
            tmp.write_bytes(checksum_raw)
            os.replace(tmp, checksum_dest)
            return {
                "status": "SKIP_VALID",
                "symbol": item.symbol,
                "cadence": item.cadence,
                "period": item.period,
                "key": item.key,
                "local_path": str(dest),
                "expected_sha256": expected,
                "actual_sha256": actual,
                "bytes": dest.stat().st_size,
                "started_at": started,
                "finished_at": _iso_now(),
            }
        quarantine = dest.with_name(dest.name + f".invalid.{actual[:12]}")
        os.replace(dest, quarantine)

    free = _free_bytes(root)
    if free < min_free_bytes:
        raise RuntimeError(f"DISK_GUARD:{free}<{min_free_bytes}")

    bytes_written = _download_resumable(
        DATA_BASE + item.key,
        part,
        timeout=timeout,
        retries=retries,
    )
    actual = _sha256_file(part)
    if actual != expected:
        raise RuntimeError(f"SHA256_MISMATCH:{item.filename}:{actual}:{expected}")
    _verify_zip(part)
    dest.parent.mkdir(parents=True, exist_ok=True)
    os.replace(part, dest)
    tmp = checksum_dest.with_name(checksum_dest.name + ".tmp")
    tmp.write_bytes(checksum_raw)
    os.replace(tmp, checksum_dest)
    return {
        "status": "DOWNLOADED",
        "symbol": item.symbol,
        "cadence": item.cadence,
        "period": item.period,
        "key": item.key,
        "local_path": str(dest),
        "expected_sha256": expected,
        "actual_sha256": actual,
        "bytes": bytes_written,
        "started_at": started,
        "finished_at": _iso_now(),
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    p.add_argument("--start", type=date.fromisoformat, default=DEFAULT_START)
    p.add_argument("--end", type=date.fromisoformat, default=None)
    p.add_argument("--symbols", nargs="*")
    p.add_argument("--discover-only", action="store_true")
    p.add_argument("--plan-only", action="store_true")
    p.add_argument("--max-files", type=int, default=0)
    p.add_argument("--min-free-gib", type=float, default=MIN_FREE_GIB_DEFAULT)
    p.add_argument("--timeout", type=float, default=20.0)
    p.add_argument("--retries", type=int, default=4)
    p.add_argument("--source-git-sha", default=None)
    args = p.parse_args()

    today = datetime.now(UTC).date()
    end = args.end or (today - timedelta(days=1))
    if end >= today:
        end = today - timedelta(days=1)
    if args.start > end:
        raise SystemExit("INVALID_DATE_RANGE")
    if args.retries < 1:
        raise SystemExit("RETRIES_MUST_BE_POSITIVE")

    state = args.root / "market/binance/spot/manifests/h2_2_archive_v1"
    state.mkdir(parents=True, exist_ok=True)
    lock_path = state / "downloader.lock"
    lock = lock_path.open("a+")
    try:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(json.dumps({"model": MODEL, "status": "SKIP_LOCKED", "at": _iso_now()}))
        return 0

    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + f"-{os.getpid()}"
    events_path = state / "events.jsonl"
    summary_path = state / "latest_summary.json"
    plan_path = state / f"plan-{run_id}.json"

    try:
        symbols = sorted(set(x.upper() for x in (args.symbols or discover_usdt_symbols(timeout=args.timeout, retries=args.retries))))
        if args.discover_only:
            result = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "run_id": run_id,
                "status": "DISCOVERY_ONLY",
                "symbol_count": len(symbols),
                "symbols": symbols,
                "source_policy": "ARCHIVE_DRIVEN_NOT_CURRENT_EXCHANGEINFO",
            }
            _atomic_json(summary_path, result)
            print(json.dumps(result, sort_keys=True))
            return 0

        plan = build_plan(
            symbols=symbols,
            start=args.start,
            end=end,
            timeout=args.timeout,
            retries=args.retries,
        )
        plan_payload = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "run_id": run_id,
            "source_git_sha": args.source_git_sha,
            "source_policy": "BINANCE_PUBLIC_DATA_ARCHIVE_S3_LISTING",
            "selection_policy": "MONTHLY_FOR_FULL_MONTH_ELSE_DAILY_FALLBACK",
            "start": args.start.isoformat(),
            "end": end.isoformat(),
            "symbol_count": len(symbols),
            "file_count": len(plan),
            "batch_max_new_or_error_files": args.max_files if args.max_files > 0 else None,
            "timestamp_semantics": {
                "through_2024_12_31": "MILLISECONDS",
                "from_2025_01_01": "MICROSECONDS",
                "normalization_phase": "H2.3",
            },
            "items": [asdict(x) | {"local_relpath": str(x.local_relpath())} for x in plan],
        }
        _atomic_json(plan_path, plan_payload)
        if args.plan_only:
            result = {
                **{k: v for k, v in plan_payload.items() if k != "items"},
                "status": "PLAN_ONLY",
                "plan_path": str(plan_path),
            }
            _atomic_json(summary_path, result)
            print(json.dumps(result, sort_keys=True))
            return 0

        counts = {"DOWNLOADED": 0, "SKIP_VALID": 0, "ERROR": 0}
        bytes_downloaded = 0
        errors: list[dict[str, Any]] = []
        visited_files = 0
        work_attempted_files = 0
        min_free_bytes = int(args.min_free_gib * (1024 ** 3))
        for item in plan:
            if args.max_files > 0 and work_attempted_files >= args.max_files:
                break
            visited_files += 1
            try:
                event = _download_one(
                    item,
                    root=args.root,
                    min_free_bytes=min_free_bytes,
                    timeout=args.timeout,
                    retries=args.retries,
                )
                counts[event["status"]] += 1
                if event["status"] == "DOWNLOADED":
                    bytes_downloaded += int(event["bytes"])
                    work_attempted_files += 1
            except Exception as exc:
                event = {
                    "status": "ERROR",
                    "symbol": item.symbol,
                    "cadence": item.cadence,
                    "period": item.period,
                    "key": item.key,
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:1200],
                    "finished_at": _iso_now(),
                }
                counts["ERROR"] += 1
                work_attempted_files += 1
                errors.append(event)
            _append_jsonl(events_path, {"run_id": run_id, **event})

        summary = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "run_id": run_id,
            "status": "PASS" if not errors else "PARTIAL_ERROR",
            "source_git_sha": args.source_git_sha,
            "source_policy": "BINANCE_PUBLIC_DATA_ARCHIVE_S3_LISTING",
            "selection_policy": "MONTHLY_FOR_FULL_MONTH_ELSE_DAILY_FALLBACK",
            "start": args.start.isoformat(),
            "end": end.isoformat(),
            "symbol_count": len(symbols),
            "planned_files": len(plan),
            "visited_files": visited_files,
            "work_attempted_files": work_attempted_files,
            "batch_max_new_or_error_files": args.max_files if args.max_files > 0 else None,
            "counts": counts,
            "bytes_downloaded": bytes_downloaded,
            "errors": errors[:100],
            "plan_path": str(plan_path),
            "events_path": str(events_path),
            "root": str(args.root),
            "min_free_gib": args.min_free_gib,
            "free_bytes_after": _free_bytes(args.root),
            "timestamp_semantics": plan_payload["timestamp_semantics"],
            "raw_data_immutable": True,
            "normalization_deferred_to": "H2.3",
            "decision_authority": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
            "finished_at": _iso_now(),
        }
        _atomic_json(summary_path, summary)
        print(json.dumps(summary, sort_keys=True))
        return 0 if not errors else 2
    finally:
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        lock.close()


if __name__ == "__main__":
    raise SystemExit(main())
