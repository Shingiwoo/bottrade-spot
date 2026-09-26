#!/usr/bin/env python3
from __future__ import annotations

"""Freeze the Phase-B total-40 historical cohort from Binance public archives.

Governance invariants:
- NEVER use current exchangeInfo/current pairlist for membership.
- Discover candidates from Binance public archive prefixes.
- Preserve the already-frozen Phase-A 10 exactly.
- Select 30 additions by historical liquidity with full-window verification.
- Require 998 daily observations from 2024-01-01 through 2026-09-24.
- Exclude stable/fiat and leveraged-token bases deterministically.

The expensive full-window audit is bounded by an archive-only prefilter:
several 1d archive months distributed over 2024-2026 are sampled for every
archive-discovered candidate; the top-N sample-liquidity candidates are then
recomputed over all 998 days. This is a cohort-design rule, not a trading rule.

RESEARCH_ONLY. No READY/PAPER/Telegram/BE/live authority.
"""

import argparse
import importlib.util
import csv
import fcntl
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, date, datetime, timedelta
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import re
import statistics
import sys
import time
from typing import Any, Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import zipfile

_MONTHLY_AUDIT_PATH = Path(__file__).with_name("spot_v4_phase_b_40_monthly_chunk_audit_v1.py")
_MONTHLY_AUDIT_SPEC = importlib.util.spec_from_file_location(
    "spot_v4_phase_b_40_monthly_chunk_audit_v1",
    _MONTHLY_AUDIT_PATH,
)
if _MONTHLY_AUDIT_SPEC is None or _MONTHLY_AUDIT_SPEC.loader is None:
    raise RuntimeError(f"MONTHLY_AUDIT_IMPORT_SPEC_FAIL:{_MONTHLY_AUDIT_PATH}")
monthly_audit = importlib.util.module_from_spec(_MONTHLY_AUDIT_SPEC)
sys.modules[_MONTHLY_AUDIT_SPEC.name] = monthly_audit
_MONTHLY_AUDIT_SPEC.loader.exec_module(monthly_audit)

MODEL = "SPOT_V4_PHASE_B_40_COHORT_FREEZE_V1"
SCHEMA_VERSION = "1.2.0"
S3_LIST_BASE = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DATA_BASE = "https://data.binance.vision/"
USER_AGENT = "bottrade-spot-phase-b-40-freeze/1.2"
START = date(2024, 1, 1)
END = date(2026, 9, 24)
EXPECTED_DAYS = (END - START).days + 1
PREFILTER_MONTHS = ("2024-01", "2024-07", "2025-01", "2025-07", "2026-01", "2026-08")
PREFILTER_DAY = "2026-09-24"

PHASE_A = (
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT",
    "DOGEUSDT", "PEPEUSDT", "ADAUSDT", "TRXUSDT", "AVAXUSDT",
)

STABLE_FIAT_BASES = frozenset({
    "BUSD", "USDC", "TUSD", "USDP", "DAI", "FDUSD", "USDS", "USDSB",
    "UST", "USTC", "PAX", "GUSD", "VAI", "EUR", "AEUR", "EURI", "TRY",
    "BRL", "GBP", "AUD", "RUB", "UAH", "NGN", "BIDR", "IDRT", "ZAR",
    "RON", "PLN", "CZK", "JPY", "USD1", "BFUSD", "RLUSD",
})
EXPLICIT_BLOCK_BASES = frozenset({"BTCST"})
LEVERAGED_BASE_RE = re.compile(r".*(?:UP|DOWN|BULL|BEAR)$")
USDT_SYMBOL_RE = re.compile(r"^[A-Z0-9]+USDT$")
S3_NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def http_bytes(url: str, *, timeout: float, retries: int) -> bytes:
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last = exc
            if isinstance(exc, HTTPError) and exc.code == 404:
                raise
            if attempt + 1 < retries:
                time.sleep(min(2.0, 0.25 * (2 ** attempt)))
    raise RuntimeError(f"HTTP_RETRY_EXHAUSTED:{url}:{type(last).__name__}:{last}")


def list_s3(prefix: str, *, delimiter: str | None, timeout: float, retries: int) -> tuple[list[str], list[str]]:
    keys: list[str] = []
    common: list[str] = []
    marker: str | None = None
    while True:
        params: dict[str, Any] = {"prefix": prefix, "max-keys": 1000}
        if delimiter:
            params["delimiter"] = delimiter
        if marker:
            params["marker"] = marker
        root = ET.fromstring(http_bytes(S3_LIST_BASE + "?" + urlencode(params), timeout=timeout, retries=retries))
        keys.extend(x.text or "" for x in root.findall("s3:Contents/s3:Key", S3_NS))
        common.extend(x.text or "" for x in root.findall("s3:CommonPrefixes/s3:Prefix", S3_NS))
        truncated = (root.findtext("s3:IsTruncated", default="false", namespaces=S3_NS) or "false").lower() == "true"
        if not truncated:
            return keys, common
        marker = root.findtext("s3:NextMarker", default="", namespaces=S3_NS) or (
            keys[-1] if keys else common[-1]
        )


def discover_archive_usdt_symbols(timeout: float, retries: int) -> list[str]:
    symbols: set[str] = set()
    for cadence in ("monthly", "daily"):
        _keys, common = list_s3(
            f"data/spot/{cadence}/klines/",
            delimiter="/",
            timeout=timeout,
            retries=retries,
        )
        for value in common:
            symbol = value.rstrip("/").split("/")[-1].upper()
            if USDT_SYMBOL_RE.fullmatch(symbol):
                symbols.add(symbol)
    return sorted(symbols)


def base_asset(symbol: str) -> str:
    if not symbol.endswith("USDT"):
        raise ValueError(f"NOT_USDT_SYMBOL:{symbol}")
    return symbol[:-4]


def symbol_allowed(symbol: str) -> bool:
    base = base_asset(symbol)
    if base in STABLE_FIAT_BASES or base in EXPLICIT_BLOCK_BASES:
        return False
    return LEVERAGED_BASE_RE.fullmatch(base) is None


def required_months() -> tuple[str, ...]:
    out: list[str] = []
    cur = date(2024, 1, 1)
    last = date(2026, 8, 1)
    while cur <= last:
        out.append(cur.strftime("%Y-%m"))
        cur = date(cur.year + 1, 1, 1) if cur.month == 12 else date(cur.year, cur.month + 1, 1)
    return tuple(out)


REQ_MONTHS = required_months()
REQ_DAYS = tuple(date(2026, 9, d).isoformat() for d in range(1, 25))


def normalize_epoch_ms(value: int) -> int:
    if value >= 100_000_000_000_000:
        return value // 1000
    if value >= 100_000_000_000:
        return value
    raise ValueError(f"UNSUPPORTED_TIMESTAMP:{value}")


def zip_csv_rows(url: str, *, timeout: float, retries: int) -> list[list[str]]:
    raw = http_bytes(url, timeout=timeout, retries=retries)
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        names = [name for name in zf.namelist() if not name.endswith("/")]
        if len(names) != 1:
            raise RuntimeError(f"ZIP_MEMBER_COUNT:{url}:{len(names)}")
        with zf.open(names[0]) as member:
            text = io.TextIOWrapper(member, encoding="utf-8", newline="")
            return [row for row in csv.reader(text) if row]


def archive_url(symbol: str, period: str) -> str:
    if len(period) == 7:
        cadence = "monthly"
    elif len(period) == 10:
        cadence = "daily"
    else:
        raise ValueError(f"PERIOD_INVALID:{period}")
    return f"{DATA_BASE}data/spot/{cadence}/klines/{symbol}/1d/{symbol}-1d-{period}.zip"


def daily_quote_volumes(symbol: str, periods: Iterable[str], *, timeout: float, retries: int) -> dict[date, float]:
    out: dict[date, float] = {}
    for period in periods:
        rows = zip_csv_rows(archive_url(symbol, period), timeout=timeout, retries=retries)
        for row in rows:
            if len(row) < 8:
                raise RuntimeError(f"SHORT_ROW:{symbol}:{period}:{len(row)}")
            day = datetime.fromtimestamp(normalize_epoch_ms(int(row[0])) / 1000, tz=UTC).date()
            if START <= day <= END:
                out[day] = float(row[7])
    return out


def sample_liquidity(symbol: str, *, timeout: float, retries: int) -> dict[str, Any]:
    periods = (*PREFILTER_MONTHS, PREFILTER_DAY)
    values = daily_quote_volumes(symbol, periods, timeout=timeout, retries=retries)
    if not values:
        raise RuntimeError(f"SAMPLE_EMPTY:{symbol}")
    return {
        "symbol": symbol,
        "sample_days": len(values),
        "sample_median_daily_quote_volume_usdt": statistics.median(values.values()),
    }


def full_window_liquidity(symbol: str, *, timeout: float, retries: int) -> dict[str, Any]:
    values = daily_quote_volumes(symbol, (*REQ_MONTHS, *REQ_DAYS), timeout=timeout, retries=retries)
    missing: list[str] = []
    cur = START
    while cur <= END:
        if cur not in values:
            missing.append(cur.isoformat())
        cur += timedelta(days=1)
    if missing or len(values) != EXPECTED_DAYS:
        return {
            "symbol": symbol,
            "status": "INCOMPLETE",
            "observed_days": len(values),
            "expected_days": EXPECTED_DAYS,
            "missing_days": missing[:20],
        }
    return {
        "symbol": symbol,
        "status": "PASS",
        "observed_days": len(values),
        "expected_days": EXPECTED_DAYS,
        "median_daily_quote_volume_usdt": statistics.median(values.values()),
    }


def symbols_digest(symbols: list[str]) -> str:
    return hashlib.sha256(("\n".join(symbols) + "\n").encode("utf-8")).hexdigest()


def available_memory_bytes() -> int:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except OSError:
        return 0
    return 0


def resource_guard(root: Path, *, max_load1: float, min_available_memory_gib: float, min_free_gib: float) -> dict[str, Any]:
    usage = shutil.disk_usage(root)
    load1 = os.getloadavg()[0]
    available = available_memory_bytes()
    reasons: list[str] = []
    if load1 > max_load1:
        reasons.append("LOAD1_GUARD")
    if available and available < int(min_available_memory_gib * 1024**3):
        reasons.append("MEMORY_GUARD")
    if usage.free < int(min_free_gib * 1024**3):
        reasons.append("MIN_FREE_GUARD")
    return {
        "load1": load1,
        "max_load1": max_load1,
        "mem_available_bytes": available,
        "min_available_memory_gib": min_available_memory_gib,
        "free_bytes": usage.free,
        "min_free_gib": min_free_gib,
        "reasons": reasons,
    }


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def acquire_run_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return None
    return handle


def cached_parallel_stage(
    symbols: list[str],
    *,
    stage: str,
    worker_fn,
    cache_dir: Path,
    workers: int,
    chunk_size: int,
    guard_root: Path,
    max_load1: float,
    min_available_memory_gib: float,
    min_free_gib: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any], bool]:
    values: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    last_guard = resource_guard(
        guard_root,
        max_load1=max_load1,
        min_available_memory_gib=min_available_memory_gib,
        min_free_gib=min_free_gib,
    )
    if last_guard["reasons"]:
        return values, errors, last_guard, False

    stage_dir = cache_dir / stage
    stage_dir.mkdir(parents=True, exist_ok=True)

    for offset in range(0, len(symbols), max(1, chunk_size)):
        last_guard = resource_guard(
            guard_root,
            max_load1=max_load1,
            min_available_memory_gib=min_available_memory_gib,
            min_free_gib=min_free_gib,
        )
        if last_guard["reasons"]:
            return values, errors, last_guard, False

        chunk = symbols[offset : offset + max(1, chunk_size)]
        pending: list[str] = []
        for symbol in chunk:
            cache_path = stage_dir / f"{symbol}.json"
            if cache_path.exists():
                cached = json.loads(cache_path.read_text(encoding="utf-8"))
                if cached.get("ok"):
                    values.append(dict(cached["value"]))
                    continue
                cached_error = dict(cached.get("error") or {})
                error_text = str(cached_error.get("error") or "")
                structural = bool(cached_error.get("structural_absence")) or "HTTPError:HTTP Error 404" in error_text
                if structural:
                    cached_error["structural_absence"] = True
                    errors.append(cached_error)
                    continue
            pending.append(symbol)

        if not pending:
            continue

        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(worker_fn, symbol): symbol for symbol in pending}
            for future in as_completed(futures):
                symbol = futures[future]
                cache_path = stage_dir / f"{symbol}.json"
                try:
                    value = future.result()
                    atomic_json(cache_path, {"ok": True, "value": value})
                    values.append(dict(value))
                except Exception as exc:
                    structural = isinstance(exc, HTTPError) and exc.code == 404
                    error = {
                        "symbol": symbol,
                        "error": f"{type(exc).__name__}:{str(exc)[:300]}",
                        "structural_absence": structural,
                    }
                    if structural:
                        atomic_json(cache_path, {"ok": False, "error": error})
                    errors.append(error)

    last_guard = resource_guard(
        guard_root,
        max_load1=max_load1,
        min_available_memory_gib=min_available_memory_gib,
        min_free_gib=min_free_gib,
    )
    return values, errors, last_guard, not last_guard["reasons"]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--timeout", type=float, default=15.0)
    p.add_argument("--retries", type=int, default=3)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--chunk-size", type=int, default=20)
    p.add_argument("--prefilter-limit", type=int, default=120)
    p.add_argument("--audit-periods-per-cycle", type=int, default=3)
    p.add_argument("--cache-dir", type=Path, default=None)
    p.add_argument("--lock-file", type=Path, default=None)
    p.add_argument("--guard-root", type=Path, default=Path("/mnt/bottrade-data"))
    p.add_argument("--max-load1", type=float, default=1.5)
    p.add_argument("--min-available-memory-gib", type=float, default=3.0)
    p.add_argument("--min-free-gib", type=float, default=120.0)
    args = p.parse_args()

    if args.prefilter_limit < 60:
        raise SystemExit("PREFILTER_LIMIT_TOO_SMALL")
    if args.workers < 1 or args.chunk_size < 1:
        raise SystemExit("WORKERS_AND_CHUNK_SIZE_MUST_BE_POSITIVE")
    if args.audit_periods_per_cycle < 1:
        raise SystemExit("AUDIT_PERIODS_PER_CYCLE_MUST_BE_POSITIVE")
    cache_dir = args.cache_dir or args.output.with_suffix(".cache")
    lock_path = args.lock_file or (cache_dir.parent / "phase_b_40_cohort_freeze_v1.lock")
    run_lock = acquire_run_lock(lock_path)
    if run_lock is None:
        print(json.dumps({
            "model": MODEL,
            "status": "SKIP_LOCKED",
            "lock_file": str(lock_path),
        }, sort_keys=True))
        return 0
    started_at = iso_now()
    guard_before = resource_guard(
        args.guard_root,
        max_load1=args.max_load1,
        min_available_memory_gib=args.min_available_memory_gib,
        min_free_gib=args.min_free_gib,
    )
    if guard_before["reasons"]:
        print(json.dumps({"model": MODEL, "status": "SKIP_RESOURCE_GUARD", "resource_guard": guard_before}, sort_keys=True))
        return 0

    discovered_all = discover_archive_usdt_symbols(args.timeout, args.retries)
    discovered = [s for s in discovered_all if symbol_allowed(s)]

    sampled, sample_errors, guard_after_prefilter, sample_complete = cached_parallel_stage(
        discovered,
        stage="sample",
        worker_fn=lambda s: sample_liquidity(s, timeout=args.timeout, retries=args.retries),
        cache_dir=cache_dir,
        workers=args.workers,
        chunk_size=args.chunk_size,
        guard_root=args.guard_root,
        max_load1=args.max_load1,
        min_available_memory_gib=args.min_available_memory_gib,
        min_free_gib=args.min_free_gib,
    )
    sampled.sort(key=lambda x: (-float(x["sample_median_daily_quote_volume_usdt"]), x["symbol"]))
    sample_transient_errors = [x for x in sample_errors if not x.get("structural_absence")]
    if sample_transient_errors:
        print(json.dumps({
            "model": MODEL,
            "status": "DEFER_TRANSIENT_SOURCE_ERROR_DURING_PREFILTER",
            "sample_pass_count": len(sampled),
            "sample_structural_absence_count": len(sample_errors) - len(sample_transient_errors),
            "sample_transient_error_count": len(sample_transient_errors),
            "transient_errors": sample_transient_errors[:20],
            "cache_dir": str(cache_dir),
        }, sort_keys=True))
        return 0
    if not sample_complete:
        print(json.dumps({
            "model": MODEL,
            "status": "DEFER_RESOURCE_GUARD_DURING_PREFILTER",
            "sample_pass_count": len(sampled),
            "sample_error_count": len(sample_errors),
        "sample_structural_absence_count": sum(1 for x in sample_errors if x.get("structural_absence")),
        "sample_transient_error_count": sum(1 for x in sample_errors if not x.get("structural_absence")),
            "cache_dir": str(cache_dir),
            "resource_guard": guard_after_prefilter,
        }, sort_keys=True))
        return 0
    prefilter = [x["symbol"] for x in sampled[: args.prefilter_limit]]
    for symbol in PHASE_A:
        if symbol not in prefilter:
            prefilter.append(symbol)

    monthly_state = monthly_audit.run_bounded_audit(
        prefilter,
        cache_root=cache_dir / "full_monthly",
        start=START,
        end=END,
        max_period_tasks=args.audit_periods_per_cycle,
        loader=lambda symbol, periods: daily_quote_volumes(
            symbol, periods, timeout=args.timeout, retries=args.retries
        ),
        guard=lambda: resource_guard(
            args.guard_root,
            max_load1=args.max_load1,
            min_available_memory_gib=args.min_available_memory_gib,
            min_free_gib=args.min_free_gib,
        ),
    )
    monthly_status = str(monthly_state.get("status") or "")
    if monthly_status in {
        "SKIP_RESOURCE_GUARD",
        "DEFER_RESOURCE_GUARD",
        "IN_PROGRESS_BOUNDED",
        "DEFER_TRANSIENT_SOURCE_ERROR",
    }:
        print(json.dumps({
            "model": MODEL,
            "status": "DEFER_MONTHLY_CHUNK_FULL_AUDIT",
            "monthly_audit": monthly_state,
            "cache_dir": str(cache_dir),
        }, sort_keys=True))
        return 0
    if monthly_status != "COMPLETE":
        raise SystemExit(f"MONTHLY_AUDIT_STATUS_INVALID:{monthly_status}")

    full_values = list(monthly_state.get("symbol_results") or [])
    audited = [x for x in full_values if x.get("status") == "PASS"]
    full_errors = [x for x in full_values if x.get("status") != "PASS"]
    guard_after_full = dict(monthly_state.get("resource_guard") or {})

    audited.sort(key=lambda x: (-float(x["median_daily_quote_volume_usdt"]), x["symbol"]))
    by_symbol = {x["symbol"]: x for x in audited}
    missing_phase_a = [s for s in PHASE_A if s not in by_symbol]
    if missing_phase_a:
        raise SystemExit("PHASE_A_REPRODUCTION_FAIL:" + ",".join(missing_phase_a))

    additions = [x for x in audited if x["symbol"] not in PHASE_A][:30]
    if len(additions) != 30:
        raise SystemExit(f"INSUFFICIENT_ADDITIONS:{len(additions)}")

    selected: list[dict[str, Any]] = []
    for symbol in PHASE_A:
        selected.append({
            "phase_b_rank": len(selected) + 1,
            "membership": "PHASE_A_FROZEN",
            **by_symbol[symbol],
        })
    for row in additions:
        selected.append({
            "phase_b_rank": len(selected) + 1,
            "membership": "PHASE_B_ADDITION",
            "full_audit_liquidity_rank": audited.index(row) + 1,
            **row,
        })

    symbols = [x["symbol"] for x in selected]
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_PHASE_B_40_COHORT_FROZEN",
        "created_at": iso_now(),
        "started_at": started_at,
        "source_policy": "BINANCE_PUBLIC_ARCHIVE_ONLY",
        "current_pairlist_used": False,
        "current_exchangeinfo_used": False,
        "archive_symbol_discovery": "S3_PREFIX_LISTING",
        "selection_policy": "PHASE_A_FROZEN_10_PLUS_ARCHIVE_LIQUIDITY_TWO_STAGE_TOP30",
        "prefilter_policy": {
            "periods": [*PREFILTER_MONTHS, PREFILTER_DAY],
            "metric": "MEDIAN_DAILY_QUOTE_VOLUME_USDT",
            "limit": args.prefilter_limit,
        },
        "full_audit_policy": {
            "start": START.isoformat(),
            "end": END.isoformat(),
            "days": EXPECTED_DAYS,
            "metric": "MEDIAN_DAILY_QUOTE_VOLUME_USDT",
            "require_every_daily_row": True,
            "execution_mode": "MONTHLY_CHUNKED_RESUMABLE",
            "atomic_period_count": len(monthly_audit.month_periods(START, END)),
            "max_period_tasks_per_cycle": args.audit_periods_per_cycle,
            "final_metric_policy": "CONCATENATE_ALL_DAILY_VALUES_THEN_GLOBAL_MEDIAN",
        },
        "phase_a_preserved": list(PHASE_A),
        "target_total": 40,
        "phase_a_count": 10,
        "phase_b_addition_count": 30,
        "archive_usdt_discovered_all": len(discovered_all),
        "archive_usdt_after_static_asset_exclusions": len(discovered),
        "sample_pass_count": len(sampled),
        "sample_error_count": len(sample_errors),
        "full_window_pass_count": len(audited),
        "full_window_error_count": len(full_errors),
        "monthly_audit_state": monthly_state,
        "resource_guard_before": guard_before,
        "resource_guard_after_prefilter": guard_after_prefilter,
        "resource_guard_after_full_audit": guard_after_full,
        "cache_dir": str(cache_dir),
        "workers": args.workers,
        "chunk_size": args.chunk_size,
        "symbol_digest_sha256": symbols_digest(symbols),
        "symbols": selected,
        "full_audit_top60": [{"rank": i + 1, **row} for i, row in enumerate(audited[:60])],
        "sample_errors": sample_errors[:80],
        "full_window_errors": full_errors[:80],
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(json.dumps({
        "model": MODEL,
        "status": payload["status"],
        "created_at": payload["created_at"],
        "archive_usdt_discovered_all": len(discovered_all),
        "sample_pass_count": len(sampled),
        "full_window_pass_count": len(audited),
        "symbol_digest_sha256": payload["symbol_digest_sha256"],
    }, sort_keys=True))
    print("SYMBOLS=" + ",".join(symbols))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
