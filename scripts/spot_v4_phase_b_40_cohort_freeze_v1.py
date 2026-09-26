#!/usr/bin/env python3
from __future__ import annotations

"""Freeze the Phase-B total-40 historical cohort from Binance public archives.

Important invariants:
- no current exchangeInfo / current pairlist;
- archive-driven historical symbol discovery only;
- Phase-A frozen 10 symbols are preserved;
- 30 additions require full 2024-01-01..2026-09-24 daily coverage;
- ranking uses median daily quote volume over the complete window;
- stable/fiat/leveraged-token bases are excluded before ranking.

This script is RESEARCH_ONLY and has no trading authority.
"""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, date, datetime, timedelta
import hashlib
import io
import json
from pathlib import Path
import re
import statistics
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
import zipfile

MODEL = "SPOT_V4_PHASE_B_40_COHORT_FREEZE_V1"
SCHEMA_VERSION = "1.0.0"
S3_LIST_BASE = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DATA_BASE = "https://data.binance.vision/"
USER_AGENT = "bottrade-spot-phase-b-40-freeze/1.0"
START = date(2024, 1, 1)
END = date(2026, 9, 24)
EXPECTED_DAYS = (END - START).days + 1
PHASE_A = (
    "BTCUSDT",
    "ETHUSDT",
    "SOLUSDT",
    "XRPUSDT",
    "BNBUSDT",
    "DOGEUSDT",
    "PEPEUSDT",
    "ADAUSDT",
    "TRXUSDT",
    "AVAXUSDT",
)
STABLE_FIAT_BASES = frozenset(
    {
        "BUSD", "USDC", "TUSD", "USDP", "DAI", "FDUSD", "USDS", "USDSB",
        "UST", "USTC", "PAX", "GUSD", "VAI", "EUR", "AEUR", "EURI", "TRY",
        "BRL", "GBP", "AUD", "RUB", "UAH", "NGN", "BIDR", "IDRT", "ZAR",
        "RON", "PLN", "CZK", "JPY", "USD1", "BFUSD", "RLUSD",
    }
)
EXPLICIT_BLOCK_BASES = frozenset({"BTCST"})
LEVERAGED_BASE_RE = re.compile(r".*(?:UP|DOWN|BULL|BEAR)$")
USDT_SYMBOL_RE = re.compile(r"^[A-Z0-9]+USDT$")
MONTH_RE = re.compile(r"^(?P<symbol>[A-Z0-9]+)-1d-(?P<period>\d{4}-\d{2})\.zip$")
DAY_RE = re.compile(r"^(?P<symbol>[A-Z0-9]+)-1d-(?P<period>\d{4}-\d{2}-\d{2})\.zip$")
S3_NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def http_bytes(url: str, timeout: float) -> bytes:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read()


def list_s3(prefix: str, *, delimiter: str | None = None, timeout: float = 20.0) -> tuple[list[str], list[str]]:
    keys: list[str] = []
    common: list[str] = []
    marker: str | None = None
    while True:
        params: dict[str, Any] = {"prefix": prefix, "max-keys": 1000}
        if delimiter:
            params["delimiter"] = delimiter
        if marker:
            params["marker"] = marker
        root = ET.fromstring(http_bytes(S3_LIST_BASE + "?" + urlencode(params), timeout))
        keys.extend(x.text or "" for x in root.findall("s3:Contents/s3:Key", S3_NS))
        common.extend(x.text or "" for x in root.findall("s3:CommonPrefixes/s3:Prefix", S3_NS))
        truncated = (root.findtext("s3:IsTruncated", default="false", namespaces=S3_NS) or "false").lower() == "true"
        if not truncated:
            return keys, common
        marker = root.findtext("s3:NextMarker", default="", namespaces=S3_NS) or (
            keys[-1] if keys else common[-1]
        )


def discover_archive_usdt_symbols(timeout: float) -> list[str]:
    symbols: set[str] = set()
    for cadence in ("monthly", "daily"):
        _keys, common = list_s3(f"data/spot/{cadence}/klines/", delimiter="/", timeout=timeout)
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
    if LEVERAGED_BASE_RE.fullmatch(base):
        return False
    return True


def required_months() -> list[str]:
    out: list[str] = []
    cur = date(2024, 1, 1)
    last = date(2026, 8, 1)
    while cur <= last:
        out.append(cur.strftime("%Y-%m"))
        cur = date(cur.year + 1, 1, 1) if cur.month == 12 else date(cur.year, cur.month + 1, 1)
    return out


def required_days() -> list[str]:
    return [date(2026, 9, day).isoformat() for day in range(1, 25)]


REQ_MONTHS = tuple(required_months())
REQ_DAYS = tuple(required_days())


def inspect_archive_coverage(symbol: str, timeout: float) -> dict[str, Any]:
    monthly_keys, _ = list_s3(f"data/spot/monthly/klines/{symbol}/1d/", timeout=timeout)
    daily_keys, _ = list_s3(f"data/spot/daily/klines/{symbol}/1d/", timeout=timeout)
    months: set[str] = set()
    days: set[str] = set()
    for key in monthly_keys:
        match = MONTH_RE.fullmatch(key.rsplit("/", 1)[-1])
        if match and match.group("symbol") == symbol:
            months.add(match.group("period"))
    for key in daily_keys:
        match = DAY_RE.fullmatch(key.rsplit("/", 1)[-1])
        if match and match.group("symbol") == symbol:
            days.add(match.group("period"))
    missing_months = [x for x in REQ_MONTHS if x not in months]
    missing_days = [x for x in REQ_DAYS if x not in days]
    return {
        "symbol": symbol,
        "archive_coverage_complete": not missing_months and not missing_days,
        "missing_months": missing_months,
        "missing_days": missing_days,
    }


def normalize_epoch_ms(value: int) -> int:
    if value >= 100_000_000_000_000:
        return value // 1000
    if value >= 100_000_000_000:
        return value
    raise ValueError(f"UNSUPPORTED_TIMESTAMP:{value}")


def zip_csv_rows(url: str, timeout: float) -> list[list[str]]:
    raw = http_bytes(url, timeout)
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        names = [name for name in zf.namelist() if not name.endswith("/")]
        if len(names) != 1:
            raise RuntimeError(f"ZIP_MEMBER_COUNT:{url}:{len(names)}")
        with zf.open(names[0]) as raw_member:
            text = io.TextIOWrapper(raw_member, encoding="utf-8", newline="")
            return [row for row in csv.reader(text) if row]


def load_daily_quote_volume(symbol: str, timeout: float) -> dict[str, Any]:
    by_day: dict[date, float] = {}
    for period in REQ_MONTHS:
        url = f"{DATA_BASE}data/spot/monthly/klines/{symbol}/1d/{symbol}-1d-{period}.zip"
        rows = zip_csv_rows(url, timeout)
        for row in rows:
            if len(row) < 8:
                raise RuntimeError(f"SHORT_ROW:{symbol}:{period}:{len(row)}")
            day = datetime.fromtimestamp(normalize_epoch_ms(int(row[0])) / 1000, tz=UTC).date()
            if START <= day <= END:
                by_day[day] = float(row[7])
    for period in REQ_DAYS:
        url = f"{DATA_BASE}data/spot/daily/klines/{symbol}/1d/{symbol}-1d-{period}.zip"
        rows = zip_csv_rows(url, timeout)
        for row in rows:
            if len(row) < 8:
                raise RuntimeError(f"SHORT_ROW:{symbol}:{period}:{len(row)}")
            day = datetime.fromtimestamp(normalize_epoch_ms(int(row[0])) / 1000, tz=UTC).date()
            if START <= day <= END:
                by_day[day] = float(row[7])

    missing: list[str] = []
    cur = START
    while cur <= END:
        if cur not in by_day:
            missing.append(cur.isoformat())
        cur += timedelta(days=1)
    if missing:
        return {
            "symbol": symbol,
            "status": "MISSING_DAILY_ROWS",
            "observed_days": len(by_day),
            "expected_days": EXPECTED_DAYS,
            "missing_days": missing[:20],
        }

    values = [by_day[START + timedelta(days=i)] for i in range(EXPECTED_DAYS)]
    return {
        "symbol": symbol,
        "status": "PASS",
        "observed_days": len(values),
        "expected_days": EXPECTED_DAYS,
        "median_daily_quote_volume_usdt": statistics.median(values),
    }


def symbol_digest(symbols: list[str]) -> str:
    payload = ("\n".join(symbols) + "\n").encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--coverage-workers", type=int, default=24)
    parser.add_argument("--volume-workers", type=int, default=12)
    args = parser.parse_args()

    started = iso_now()
    discovered = [s for s in discover_archive_usdt_symbols(args.timeout) if symbol_allowed(s)]

    coverage_complete: list[str] = []
    coverage_errors: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=args.coverage_workers) as pool:
        futures = {pool.submit(inspect_archive_coverage, s, args.timeout): s for s in discovered}
        for future in as_completed(futures):
            symbol = futures[future]
            try:
                result = future.result()
                if result["archive_coverage_complete"]:
                    coverage_complete.append(symbol)
            except Exception as exc:
                coverage_errors.append(
                    {"symbol": symbol, "error": f"{type(exc).__name__}:{str(exc)[:400]}"}
                )

    ranked: list[dict[str, Any]] = []
    row_errors: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=args.volume_workers) as pool:
        futures = {pool.submit(load_daily_quote_volume, s, args.timeout): s for s in sorted(coverage_complete)}
        for future in as_completed(futures):
            symbol = futures[future]
            try:
                result = future.result()
                if result["status"] == "PASS":
                    ranked.append(result)
                else:
                    row_errors.append(result)
            except Exception as exc:
                row_errors.append(
                    {"symbol": symbol, "status": "ERROR", "error": f"{type(exc).__name__}:{str(exc)[:400]}"}
                )

    ranked.sort(key=lambda row: (-float(row["median_daily_quote_volume_usdt"]), row["symbol"]))
    ranked_by_symbol = {row["symbol"]: row for row in ranked}

    missing_phase_a = [s for s in PHASE_A if s not in ranked_by_symbol]
    if missing_phase_a:
        raise SystemExit("PHASE_A_CONTINUITY_REPRODUCTION_FAIL:" + ",".join(missing_phase_a))

    additions = [row for row in ranked if row["symbol"] not in PHASE_A][:30]
    if len(additions) != 30:
        raise SystemExit(f"INSUFFICIENT_PHASE_B_ADDITIONS:{len(additions)}")

    final_rows: list[dict[str, Any]] = []
    for symbol in PHASE_A:
        final_rows.append(
            {
                "phase_b_rank": len(final_rows) + 1,
                "membership": "PHASE_A_FROZEN",
                **ranked_by_symbol[symbol],
            }
        )
    for row in additions:
        final_rows.append(
            {
                "phase_b_rank": len(final_rows) + 1,
                "membership": "PHASE_B_ADDITION",
                "global_liquidity_rank_among_eligible": ranked.index(row) + 1,
                **row,
            }
        )

    symbols = [row["symbol"] for row in final_rows]
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_PHASE_B_40_COHORT_FROZEN",
        "created_at": iso_now(),
        "started_at": started,
        "source_policy": "BINANCE_PUBLIC_ARCHIVE_ONLY",
        "current_pairlist_used": False,
        "historical_exchangeinfo_used": False,
        "archive_symbol_discovery": "S3_PREFIX_LISTING",
        "selection_policy": "PHASE_A_FROZEN_10_PLUS_TOP30_HISTORICAL_MEDIAN_DAILY_QUOTE_VOLUME",
        "audit_window": {
            "start": START.isoformat(),
            "end": END.isoformat(),
            "days": EXPECTED_DAYS,
        },
        "eligibility": [
            "BINANCE_PUBLIC_ARCHIVE_USDT_SYMBOL",
            "FULL_1D_ARCHIVE_COVERAGE_2024_01_01_THROUGH_2026_09_24",
            "ALL_998_DAILY_ROWS_PRESENT",
            "EXCLUDE_STABLECOIN_FIAT_BASES",
            "EXCLUDE_LEVERAGED_TOKEN_BASES",
        ],
        "phase_a_preserved": list(PHASE_A),
        "archive_usdt_allowed_discovered": len(discovered),
        "full_window_archive_eligible": len(ranked),
        "coverage_error_count": len(coverage_errors),
        "row_error_count": len(row_errors),
        "target_total": 40,
        "phase_a_count": 10,
        "phase_b_addition_count": 30,
        "symbol_digest_sha256": symbol_digest(symbols),
        "symbols": final_rows,
        "global_liquidity_top50_for_audit": [
            {"global_rank": i + 1, **row} for i, row in enumerate(ranked[:50])
        ],
        "coverage_errors": coverage_errors[:50],
        "row_errors": row_errors[:50],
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
    print(json.dumps({k: payload[k] for k in (
        "model", "status", "created_at", "archive_usdt_allowed_discovered",
        "full_window_archive_eligible", "coverage_error_count", "row_error_count",
        "target_total", "symbol_digest_sha256"
    )}, sort_keys=True))
    print("SYMBOLS=" + ",".join(symbols))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
