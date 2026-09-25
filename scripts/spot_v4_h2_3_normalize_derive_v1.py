#!/usr/bin/env python3
from __future__ import annotations

"""H2.3 normalize Binance Spot raw 1m archives and derive shared timeframes.

Raw ZIPs remain immutable. Canonical normalized timestamps are epoch
milliseconds UTC. Binance Spot archives from 2025-01-01 onward use
microseconds; open/close times are deterministically floor-divided by 1000.
"""

import argparse
import csv
from dataclasses import dataclass
from datetime import UTC, datetime
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any, Iterable, Iterator
import zipfile

try:
    import pyarrow as pa
    import pyarrow.parquet as pq
except ImportError:  # unit tests for pure functions still work on system python
    pa = None
    pq = None

MODEL = "SPOT_V4_H2_3_NORMALIZE_DERIVE_V1"
SCHEMA_VERSION = "1.0.0"
DEFAULT_ROOT = Path("/mnt/bottrade-data")
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_COHORT = DEFAULT_RUNTIME_ROOT / "app/config/spot_v4_h2_2_anchor_cohort_v1.json"
DEFAULT_START_MS = 1704067200000  # 2024-01-01T00:00:00Z
DEFAULT_END_MS = 1790294399999    # 2026-09-24T23:59:59.999Z
MIN_FREE_GIB_DEFAULT = 120.0
DATASET_BUDGET_GIB_DEFAULT = 60.0
MAX_LOAD1_DEFAULT = 1.5
MIN_AVAILABLE_MEMORY_GIB_DEFAULT = 3.0
CRITICAL_SERVICES = (
    "spot-v4-a2-incremental-refresh-v1.service",
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
)
MINUTE_MS = 60_000
DAY_MS = 86_400_000
MONDAY_EPOCH_DAY = 4  # 1970-01-05
INTERVALS = {
    "5m": 5,
    "15m": 15,
    "1h": 60,
    "4h": 240,
    "1d": 1440,
    "W1": 10080,
}
ARCHIVE_RE = re.compile(r"^(?P<symbol>[A-Z0-9]+)-1m-(?P<period>\d{4}-\d{2}(?:-\d{2})?)\.zip$")


@dataclass
class Candle:
    open_time_ms: int
    close_time_ms: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_asset_volume: float
    trade_count: int
    taker_buy_base_volume: float
    taker_buy_quote_volume: float
    ignore: float


@dataclass
class Agg:
    bucket_start_ms: int
    first_open_time_ms: int
    last_open_time_ms: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    quote_asset_volume: float
    trade_count: int
    taker_buy_base_volume: float
    taker_buy_quote_volume: float
    count: int
    contiguous: bool


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def normalize_epoch_ms(value: int) -> tuple[int, str]:
    if value >= 100_000_000_000_000:
        return value // 1000, "MICROSECONDS"
    if value >= 100_000_000_000:
        return value, "MILLISECONDS"
    raise ValueError(f"TIMESTAMP_UNIT_UNSUPPORTED:{value}")


def bucket_start_ms(open_time_ms: int, interval: str) -> int:
    if interval == "W1":
        day = open_time_ms // DAY_MS
        monday = ((day - MONDAY_EPOCH_DAY) // 7) * 7 + MONDAY_EPOCH_DAY
        return monday * DAY_MS
    minutes = INTERVALS[interval]
    width = minutes * MINUTE_MS
    return (open_time_ms // width) * width


def expected_source_bars(interval: str) -> int:
    return INTERVALS[interval]


def parse_raw_row(fields: list[str]) -> tuple[Candle, str]:
    if len(fields) != 12:
        raise ValueError(f"RAW_COLUMN_COUNT:{len(fields)}")
    open_raw = int(fields[0])
    close_raw = int(fields[6])
    open_ms, u1 = normalize_epoch_ms(open_raw)
    close_ms, u2 = normalize_epoch_ms(close_raw)
    if u1 != u2:
        raise ValueError(f"TIMESTAMP_UNIT_MISMATCH:{u1}:{u2}")
    if open_ms % MINUTE_MS != 0:
        raise ValueError(f"OPEN_TIME_NOT_1M_ALIGNED:{open_ms}")
    return Candle(
        open_time_ms=open_ms,
        close_time_ms=close_ms,
        open=float(fields[1]),
        high=float(fields[2]),
        low=float(fields[3]),
        close=float(fields[4]),
        volume=float(fields[5]),
        quote_asset_volume=float(fields[7]),
        trade_count=int(fields[8]),
        taker_buy_base_volume=float(fields[9]),
        taker_buy_quote_volume=float(fields[10]),
        ignore=float(fields[11]),
    ), u1


def start_agg(c: Candle, interval: str) -> Agg:
    b = bucket_start_ms(c.open_time_ms, interval)
    return Agg(
        bucket_start_ms=b,
        first_open_time_ms=c.open_time_ms,
        last_open_time_ms=c.open_time_ms,
        open=c.open,
        high=c.high,
        low=c.low,
        close=c.close,
        volume=c.volume,
        quote_asset_volume=c.quote_asset_volume,
        trade_count=c.trade_count,
        taker_buy_base_volume=c.taker_buy_base_volume,
        taker_buy_quote_volume=c.taker_buy_quote_volume,
        count=1,
        contiguous=True,
    )


def add_agg(a: Agg, c: Candle) -> None:
    if c.open_time_ms != a.last_open_time_ms + MINUTE_MS:
        a.contiguous = False
    a.last_open_time_ms = c.open_time_ms
    a.high = max(a.high, c.high)
    a.low = min(a.low, c.low)
    a.close = c.close
    a.volume += c.volume
    a.quote_asset_volume += c.quote_asset_volume
    a.trade_count += c.trade_count
    a.taker_buy_base_volume += c.taker_buy_base_volume
    a.taker_buy_quote_volume += c.taker_buy_quote_volume
    a.count += 1


def finalize_agg(a: Agg, interval: str) -> dict[str, Any] | None:
    expected = expected_source_bars(interval)
    if not (
        a.contiguous
        and a.count == expected
        and a.first_open_time_ms == a.bucket_start_ms
        and a.last_open_time_ms == a.bucket_start_ms + (expected - 1) * MINUTE_MS
    ):
        return None
    width_ms = expected * MINUTE_MS
    return {
        "open_time_ms": a.bucket_start_ms,
        "close_time_ms": a.bucket_start_ms + width_ms - 1,
        "open": a.open,
        "high": a.high,
        "low": a.low,
        "close": a.close,
        "volume": a.volume,
        "quote_asset_volume": a.quote_asset_volume,
        "trade_count": a.trade_count,
        "taker_buy_base_volume": a.taker_buy_base_volume,
        "taker_buy_quote_volume": a.taker_buy_quote_volume,
        "ignore": 0.0,
        "source_bar_count": a.count,
        "is_complete": True,
    }


def verify_raw_zip(path: Path) -> dict[str, Any]:
    checksum = Path(str(path) + ".CHECKSUM")
    if not checksum.exists():
        raise RuntimeError(f"CHECKSUM_MISSING:{path}")
    parts = checksum.read_text(encoding="utf-8").strip().split()
    if not parts or len(parts[0]) != 64:
        raise RuntimeError(f"CHECKSUM_INVALID:{checksum}")
    actual = sha256_file(path)
    if actual.lower() != parts[0].lower():
        raise RuntimeError(f"CHECKSUM_MISMATCH:{path}")
    with zipfile.ZipFile(path) as zf:
        bad = zf.testzip()
        if bad:
            raise RuntimeError(f"ZIP_CRC_FAIL:{path}:{bad}")
    return {"path": str(path), "sha256": actual, "byte_size": path.stat().st_size}


def raw_archives_for_symbol(root: Path, symbol: str) -> list[Path]:
    base = root / "market/binance/spot/raw/klines/1m"
    out: list[tuple[str, Path]] = []
    for path in base.glob(f"*/{symbol}/*/*.zip"):
        m = ARCHIVE_RE.fullmatch(path.name)
        if m and m.group("symbol") == symbol:
            out.append((m.group("period"), path))
    return [p for _period, p in sorted(out, key=lambda x: (x[0], str(x[1])))]


def iter_archive_rows(path: Path) -> Iterator[tuple[Candle, str]]:
    with zipfile.ZipFile(path) as zf:
        names = [x for x in zf.namelist() if not x.endswith("/")]
        if len(names) != 1:
            raise RuntimeError(f"ZIP_MEMBER_COUNT:{path}:{len(names)}")
        with zf.open(names[0]) as raw:
            text = io.TextIOWrapper(raw, encoding="utf-8", newline="")
            for fields in csv.reader(text):
                if fields:
                    yield parse_raw_row(fields)




def expected_source_timestamp_unit(month: str) -> str:
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        raise ValueError(f"MONTH_KEY_INVALID:{month}")
    return "MILLISECONDS" if month < "2025-01" else "MICROSECONDS"

def month_key(open_time_ms: int) -> str:
    return datetime.fromtimestamp(open_time_ms / 1000, tz=UTC).strftime("%Y-%m")


def require_pyarrow() -> None:
    if pa is None or pq is None:
        raise RuntimeError("PYARROW_REQUIRED:use isolated H2.3 environment")


def parquet_schema(*, derived: bool):
    require_pyarrow()
    fields = [
        pa.field("symbol", pa.string()),
        pa.field("open_time_ms", pa.int64()),
        pa.field("close_time_ms", pa.int64()),
        pa.field("open", pa.float64()),
        pa.field("high", pa.float64()),
        pa.field("low", pa.float64()),
        pa.field("close", pa.float64()),
        pa.field("volume", pa.float64()),
        pa.field("quote_asset_volume", pa.float64()),
        pa.field("trade_count", pa.int64()),
        pa.field("taker_buy_base_volume", pa.float64()),
        pa.field("taker_buy_quote_volume", pa.float64()),
        pa.field("ignore", pa.float64()),
    ]
    if derived:
        fields += [pa.field("source_bar_count", pa.int32()), pa.field("is_complete", pa.bool_())]
    return pa.schema(fields)


def write_rows(path: Path, symbol: str, rows: list[dict[str, Any]], *, derived: bool) -> dict[str, Any]:
    require_pyarrow()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [{"symbol": symbol, **r} for r in rows]
    table = pa.Table.from_pylist(payload, schema=parquet_schema(derived=derived))
    tmp = path.with_name(path.name + ".tmp")
    pq.write_table(table, tmp, compression="zstd", write_statistics=True, row_group_size=65_536)
    os.replace(tmp, path)
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "byte_size": path.stat().st_size,
        "row_count": len(rows),
    }


def normalized_rows_from_month(
    source_paths: list[Path],
    *,
    start_ms: int,
    end_ms: int,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows: list[dict[str, Any]] = []
    units = {"MILLISECONDS": 0, "MICROSECONDS": 0}
    previous: int | None = None
    for path in source_paths:
        for c, unit in iter_archive_rows(path):
            if c.open_time_ms < start_ms or c.open_time_ms > end_ms:
                continue
            if previous is not None and c.open_time_ms <= previous:
                raise RuntimeError(f"NON_MONOTONIC_OR_DUPLICATE:{path}:{c.open_time_ms}:{previous}")
            previous = c.open_time_ms
            units[unit] += 1
            rows.append({
                "open_time_ms": c.open_time_ms,
                "close_time_ms": c.close_time_ms,
                "open": c.open,
                "high": c.high,
                "low": c.low,
                "close": c.close,
                "volume": c.volume,
                "quote_asset_volume": c.quote_asset_volume,
                "trade_count": c.trade_count,
                "taker_buy_base_volume": c.taker_buy_base_volume,
                "taker_buy_quote_volume": c.taker_buy_quote_volume,
                "ignore": c.ignore,
            })
    return rows, units


def load_normalized_rows(path: Path) -> Iterator[Candle]:
    require_pyarrow()
    pf = pq.ParquetFile(path)
    cols = [
        "open_time_ms","close_time_ms","open","high","low","close","volume",
        "quote_asset_volume","trade_count","taker_buy_base_volume",
        "taker_buy_quote_volume","ignore",
    ]
    for batch in pf.iter_batches(batch_size=65_536, columns=cols):
        d = batch.to_pydict()
        for i in range(batch.num_rows):
            yield Candle(
                open_time_ms=d["open_time_ms"][i],
                close_time_ms=d["close_time_ms"][i],
                open=d["open"][i],
                high=d["high"][i],
                low=d["low"][i],
                close=d["close"][i],
                volume=d["volume"][i],
                quote_asset_volume=d["quote_asset_volume"][i],
                trade_count=d["trade_count"][i],
                taker_buy_base_volume=d["taker_buy_base_volume"][i],
                taker_buy_quote_volume=d["taker_buy_quote_volume"][i],
                ignore=d["ignore"][i],
            )


class DerivedWriter:
    def __init__(self, root: Path, symbol: str, interval: str):
        self.root = root
        self.symbol = symbol
        self.interval = interval
        self.current_month: str | None = None
        self.rows: list[dict[str, Any]] = []
        self.files: list[dict[str, Any]] = []

    def add(self, row: dict[str, Any]) -> None:
        month = month_key(int(row["open_time_ms"]))
        if self.current_month is not None and month != self.current_month:
            self.flush()
        self.current_month = month
        self.rows.append(row)

    def flush(self) -> None:
        if not self.rows or self.current_month is None:
            return
        path = self.root / "market/binance/spot/derived" / self.interval / self.symbol / f"{self.symbol}-{self.interval}-{self.current_month}.parquet"
        self.files.append(write_rows(path, self.symbol, self.rows, derived=True))
        self.rows = []


def derive_symbol(root: Path, symbol: str, normalized_files: list[Path]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    states: dict[str, Agg | None] = {k: None for k in INTERVALS}
    writers = {k: DerivedWriter(root, symbol, k) for k in INTERVALS}
    stats = {k: {"complete_rows": 0, "incomplete_buckets_skipped": 0} for k in INTERVALS}
    previous_1m: int | None = None
    missing_1m_bars = 0

    for path in normalized_files:
        for c in load_normalized_rows(path):
            if previous_1m is not None:
                delta = c.open_time_ms - previous_1m
                if delta > MINUTE_MS:
                    missing_1m_bars += max(0, delta // MINUTE_MS - 1)
                elif delta <= 0:
                    raise RuntimeError(f"NORMALIZED_NON_MONOTONIC:{symbol}:{c.open_time_ms}:{previous_1m}")
            previous_1m = c.open_time_ms
            for interval in INTERVALS:
                b = bucket_start_ms(c.open_time_ms, interval)
                state = states[interval]
                if state is None:
                    states[interval] = start_agg(c, interval)
                    continue
                if state.bucket_start_ms != b:
                    row = finalize_agg(state, interval)
                    if row is None:
                        stats[interval]["incomplete_buckets_skipped"] += 1
                    else:
                        writers[interval].add(row)
                        stats[interval]["complete_rows"] += 1
                    states[interval] = start_agg(c, interval)
                else:
                    add_agg(state, c)

    for interval, state in states.items():
        if state is not None:
            row = finalize_agg(state, interval)
            if row is None:
                stats[interval]["incomplete_buckets_skipped"] += 1
            else:
                writers[interval].add(row)
                stats[interval]["complete_rows"] += 1
        writers[interval].flush()

    files: list[dict[str, Any]] = []
    for writer in writers.values():
        files.extend(writer.files)
    return {"missing_1m_bars": missing_1m_bars, "intervals": stats}, files


def available_memory_bytes() -> int:
    for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    return 0


def active_critical_services() -> list[str]:
    active: list[str] = []
    for service in CRITICAL_SERVICES:
        proc = subprocess.run(
            ["systemctl", "is-active", "--quiet", service],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            active.append(service)
    return active


def disk_guard(
    root: Path,
    min_free_gib: float,
    budget_gib: float,
    max_load1: float,
    min_available_memory_gib: float,
) -> dict[str, Any]:
    usage = shutil.disk_usage(root)
    scope = root / "market/binance/spot"
    total = 0
    for base, _dirs, files in os.walk(scope):
        for name in files:
            try:
                total += (Path(base) / name).stat().st_size
            except FileNotFoundError:
                pass
    load1 = os.getloadavg()[0]
    mem_available = available_memory_bytes()
    reasons: list[str] = []
    if usage.free < int(min_free_gib * 1024**3):
        reasons.append("MIN_FREE_GUARD")
    if total > int(budget_gib * 1024**3):
        reasons.append("SPOT_DATASET_BUDGET_GUARD")
    if load1 > max_load1:
        reasons.append("LOAD1_GUARD")
    if mem_available and mem_available < int(min_available_memory_gib * 1024**3):
        reasons.append("MEMORY_GUARD")
    return {
        "free_bytes": usage.free,
        "dataset_bytes": total,
        "dataset_scope": str(scope),
        "budget_gib": budget_gib,
        "load1": load1,
        "max_load1": max_load1,
        "mem_available_bytes": mem_available,
        "min_available_memory_gib": min_available_memory_gib,
        "reasons": reasons,
    }


def process_symbol(
    root: Path,
    symbol: str,
    *,
    start_ms: int,
    end_ms: int,
    source_git_sha: str,
    overwrite: bool,
) -> dict[str, Any]:
    require_pyarrow()
    archives = raw_archives_for_symbol(root, symbol)
    if not archives:
        raise RuntimeError(f"RAW_ARCHIVE_NOT_FOUND:{symbol}")
    source_info = [verify_raw_zip(p) for p in archives]

    grouped: dict[str, list[Path]] = {}
    for p in archives:
        m = ARCHIVE_RE.fullmatch(p.name)
        assert m is not None
        grouped.setdefault(m.group("period")[:7], []).append(p)

    normalized_files: list[Path] = []
    normalized_meta: list[dict[str, Any]] = []
    total_rows = 0
    units = {"MILLISECONDS": 0, "MICROSECONDS": 0}
    first_open: int | None = None
    last_open: int | None = None

    for month in sorted(grouped):
        out = root / "market/binance/spot/normalized/parquet" / symbol / f"{symbol}-1m-{month}.parquet"
        expected_unit = expected_source_timestamp_unit(month)
        if out.exists() and not overwrite:
            normalized_files.append(out)
            pf = pq.ParquetFile(out)
            partition_rows = pf.metadata.num_rows
            total_rows += partition_rows
            units[expected_unit] += partition_rows
            normalized_meta.append({"path": str(out), "sha256": sha256_file(out), "byte_size": out.stat().st_size, "row_count": partition_rows, "reused": True})
            continue
        rows, month_units = normalized_rows_from_month(grouped[month], start_ms=start_ms, end_ms=end_ms)
        if not rows:
            continue
        unexpected = sum(v for k, v in month_units.items() if k != expected_unit)
        if unexpected:
            raise RuntimeError(f"SOURCE_TIMESTAMP_UNIT_UNEXPECTED:{symbol}:{month}:{month_units}")
        partition_rows = len(rows)
        units[expected_unit] += partition_rows
        meta = write_rows(out, symbol, rows, derived=False)
        normalized_meta.append(meta)
        normalized_files.append(out)
        total_rows += partition_rows

    normalized_files = sorted(normalized_files)
    if not normalized_files:
        raise RuntimeError(f"NORMALIZED_EMPTY:{symbol}")

    # Canonical first/last are always re-read from persisted normalized output
    # so fresh/reused/mixed partition paths have identical provenance.
    first_table = pq.read_table(normalized_files[0], columns=["open_time_ms"])
    last_table = pq.read_table(normalized_files[-1], columns=["open_time_ms"])
    first_open = int(first_table.column(0)[0].as_py())
    last_open = int(last_table.column(0)[-1].as_py())

    derived_stats, derived_files = derive_symbol(root, symbol, normalized_files)

    manifest = {
        "manifest_id": f"H2_3_{symbol}_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}",
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "provider": "BINANCE",
        "product": "SPOT",
        "symbol": symbol,
        "interval": "1m+derived",
        "period_start": datetime.fromtimestamp(start_ms / 1000, tz=UTC).isoformat(),
        "period_end": datetime.fromtimestamp(end_ms / 1000, tz=UTC).isoformat(),
        "source_url": "https://data.binance.vision/",
        "source_file": [x["path"] for x in source_info],
        "source_sha256": [x["sha256"] for x in source_info],
        "source_checksum_verified": True,
        "downloaded_at": None,
        "byte_size": sum(x["byte_size"] for x in source_info),
        "row_count": total_rows,
        "first_open_time": first_open,
        "last_open_time": last_open,
        "causal_usage": "REPLAY_FEATURE_SOURCE",
        "provenance": {
            "source_git_sha": source_git_sha,
            "raw_immutable": True,
            "canonical_timestamp_unit": "MILLISECONDS_UTC",
            "source_timestamp_boundary": "2024_MS_2025_PLUS_US_NORMALIZED_BY_FLOOR_DIV_1000",
            "aggregation_source": "NORMALIZED_1M_ONLY",
            "weekly_anchor": "MONDAY_00_00_UTC",
            "partial_bucket_policy": "DROP_AND_COUNT",
            "parquet_compression": "ZSTD",
            "pyarrow_version": pa.__version__,
        },
        "timestamp_unit_row_counts": units,
        "normalized_files": normalized_meta,
        "derived_files": derived_files,
        "derived_stats": derived_stats,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "status": "PASS",
        "created_at": iso_now(),
    }
    manifest_path = root / "market/binance/spot/manifests/h2_3_normalize_derive_v1" / f"{symbol}.json"
    atomic_json(manifest_path, manifest)
    return manifest


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    p.add_argument("--cohort", type=Path, default=DEFAULT_COHORT)
    p.add_argument("--symbols", nargs="*")
    p.add_argument("--max-symbols", type=int, default=1)
    p.add_argument("--source-git-sha", required=True)
    p.add_argument("--start-ms", type=int, default=DEFAULT_START_MS)
    p.add_argument("--end-ms", type=int, default=DEFAULT_END_MS)
    p.add_argument("--min-free-gib", type=float, default=MIN_FREE_GIB_DEFAULT)
    p.add_argument("--dataset-budget-gib", type=float, default=DATASET_BUDGET_GIB_DEFAULT)
    p.add_argument("--max-load1", type=float, default=MAX_LOAD1_DEFAULT)
    p.add_argument("--min-available-memory-gib", type=float, default=MIN_AVAILABLE_MEMORY_GIB_DEFAULT)
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    cohort = json.loads(args.cohort.read_text(encoding="utf-8"))
    cohort_symbols = [str(x["symbol"]) for x in cohort["symbols"]]
    requested = args.symbols or cohort_symbols
    unknown = [s for s in requested if s not in cohort_symbols]
    if unknown:
        raise SystemExit(f"SYMBOL_NOT_IN_FROZEN_COHORT:{','.join(unknown)}")
    selected = requested[: max(0, args.max_symbols)]

    guard = disk_guard(
        args.root, args.min_free_gib, args.dataset_budget_gib,
        args.max_load1, args.min_available_memory_gib,
    )
    active_critical = active_critical_services()
    if active_critical:
        print(json.dumps({"model": MODEL, "status": "SKIP_CRITICAL_WORKLOAD", "active_critical_services": active_critical}))
        return 0
    if guard["reasons"]:
        print(json.dumps({"model": MODEL, "status": "SKIP_RESOURCE_GUARD", "resource_guard": guard}))
        return 0

    if args.dry_run:
        result = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "DRY_RUN",
            "selected_symbols": selected,
            "cohort_count": len(cohort_symbols),
            "resource_guard": guard,
            "active_critical_services": active_critical,
            "pyarrow_available": pa is not None,
            "intervals": list(INTERVALS),
            "decision_authority": "NONE",
        }
        print(json.dumps(result, sort_keys=True))
        return 0

    lock_path = args.root / "market/binance/spot/manifests/h2_3_normalize_derive_v1/normalizer.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock = lock_path.open("a+")
    try:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(json.dumps({"model": MODEL, "status": "SKIP_LOCKED"}))
        return 0

    try:
        outputs = []
        for symbol in selected:
            outputs.append(process_symbol(
                args.root,
                symbol,
                start_ms=args.start_ms,
                end_ms=args.end_ms,
                source_git_sha=args.source_git_sha,
                overwrite=args.overwrite,
            ))
        result = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "PASS",
            "selected_symbols": selected,
            "processed_count": len(outputs),
            "row_counts": {x["symbol"]: x["row_count"] for x in outputs},
            "derived_stats": {x["symbol"]: x["derived_stats"] for x in outputs},
            "resource_guard_before": guard,
            "decision_authority": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
        print(json.dumps(result, sort_keys=True))
        return 0
    finally:
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        lock.close()


if __name__ == "__main__":
    raise SystemExit(main())
