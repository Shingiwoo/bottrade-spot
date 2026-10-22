#!/usr/bin/env python3
"""Capital Rotation rolling data monitor (read-only; no writers, network or pruning).

The historical writer is deliberately NOT invoked here. Only the separately
authorized operator may refresh the canonical normalized partitions.
"""
from __future__ import annotations

import argparse
import csv
from datetime import UTC, date, datetime, timedelta
import gzip
import json
import os
from pathlib import Path
import re
import shutil
from typing import Any

MODEL = "SPOT_V4_CAPITAL_ROTATION_ROLLING_HEALTH_V1"
INTERVAL_SECONDS = {"1h": 3600, "1d": 86400}
DEFAULT_ROOT = Path("/mnt/bottrade-data")
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_ANCHORS = ("BTCUSDT", "ETHUSDT")


def last_closed_open_ms(now: datetime, interval: str) -> int:
    if now.tzinfo is None:
        raise ValueError("NOW_MUST_HAVE_TIMEZONE")
    current = now.astimezone(UTC)
    if interval == "1h":
        boundary = current.replace(minute=0, second=0, microsecond=0)
    elif interval == "1d":
        boundary = current.replace(hour=0, minute=0, second=0, microsecond=0)
    else:
        raise ValueError("INTERVAL_UNSUPPORTED")
    return int((boundary - timedelta(seconds=INTERVAL_SECONDS[interval])).timestamp() * 1000)


def iso_ms(milliseconds: int | None) -> str | None:
    if milliseconds is None:
        return None
    return datetime.fromtimestamp(milliseconds / 1000, UTC).isoformat().replace("+00:00", "Z")


def safe_manifest(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def plan_windows(start_ms: int | None, end_ms: int, interval: str, *, max_days: int = 4, max_windows: int = 6) -> dict[str, Any]:
    step = INTERVAL_SECONDS[interval] * 1000
    if max_days < 1 or max_windows < 1:
        raise ValueError("WINDOW_BOUNDS_INVALID")
    if start_ms is None:
        return {"windows": [], "remaining_bars": None, "reason": "NO_CHECKPOINT_NEEDS_SOURCE_REVIEW"}
    cursor = int(start_ms) + step
    if cursor > end_ms:
        return {"windows": [], "remaining_bars": 0, "reason": "CURRENT"}
    chunks = []
    while cursor <= end_ms and len(chunks) < max_windows:
        last = min(end_ms, cursor + (max_days * 86400 * 1000 // step - 1) * step)
        chunks.append({
            "from_utc": iso_ms(cursor),
            "through_utc": iso_ms(last),
            "bars": 1 + (last - cursor) // step,
        })
        cursor = last + step
    return {
        "windows": chunks,
        "remaining_bars": max(0, 1 + (end_ms - cursor) // step),
        "reason": "AUTHORIZE_EXISTING_GUARDED_WRITER" if chunks else "CURRENT",
    }


def rolling_coverage(data_root: Path, symbol: str, interval: str, now: datetime, days: int) -> dict[str, Any]:
    step = INTERVAL_SECONDS[interval] * 1000
    target = last_closed_open_ms(now, interval)
    start = target - (days * 86400 * 1000 - step)
    expected = (target - start) // step + 1
    path = data_root / "market/binance/spot/capital_rotation_v1/normalized" / interval / symbol
    observed = set()
    outside = 0
    duplicate = 0
    invalid = 0
    if path.is_dir():
        for f in sorted(path.glob(f"{symbol}-{interval}-????-??.csv.gz")):
            # Parse all months to avoid assuming older partitions are unnecessary.
            try:
                with gzip.open(f, "rt", encoding="utf-8", newline="") as stream:
                    for row in csv.DictReader(stream):
                        t = int(row["open_time_ms"])
                        if start <= t <= target:
                            # A correct open time alone is insufficient to
                            # prove a complete, closed canonical candle.
                            try:
                                close_time = int(row["close_time_ms"])
                            except (ValueError, TypeError, KeyError):
                                invalid += 1
                                continue
                            if close_time != t + step - 1:
                                invalid += 1
                            elif (t - start) % step != 0:
                                invalid += 1
                            elif t in observed:
                                duplicate += 1
                            else:
                                observed.add(t)
                        else:
                            outside += 1
            except (OSError, ValueError, KeyError, EOFError):
                invalid += 1
    first_missing = next((t for t in range(start, target + step, step) if t not in observed), None)
    last_observed = max(observed) if observed else None
    return {
        "latest_normalized_open_utc": iso_ms(last_observed),
        "first_missing_open_utc": iso_ms(first_missing),
        "window_days": days,
        "expected_closed_bars": expected,
        "observed_unique_bars": len(observed),
        "missing_bars": int(expected - len(observed)),
        "coverage_pct": round(100 * len(observed) / expected, 2),
        "duplicate_bars": duplicate,
        "invalid_partitions_or_bars": invalid,
        "outside_window_ignored": outside,
        "window_start_utc": iso_ms(start),
        "last_expected_closed_utc": iso_ms(target),
    }


def anchor_recovery_gate(
    checkpoint: int | None, observed: dict[str, Any],
    target: int, interval: str
) -> dict[str, Any]:
    """Never authorize a tail replay from a stale/unverified watermark."""
    previous = observed.get("latest_normalized_open_utc")
    archive_latest = int(datetime.fromisoformat(previous.replace("Z", "+00:00")).timestamp() * 1000) if previous else None
    duplicate = int(observed.get("duplicate_bars") or 0)
    invalid = int(observed.get("invalid_partitions_or_bars") or 0)
    if checkpoint is None:
        return {"status": "HOLD_NO_CHECKPOINT", "windows": [], "reason": "NO_CHECKPOINT_NEEDS_SOURCE_REVIEW"}
    if checkpoint > target:
        return {"status": "HOLD_OPEN_OR_FUTURE_CHECKPOINT", "windows": [], "reason": "CHECKPOINT_AFTER_LATEST_CLOSED"}
    if archive_latest is None:
        return {"status": "HOLD_NO_VALID_NORMALIZED_CANDLES", "windows": [], "reason": "NO_VALID_CANDLES_IN_ACTIVE_WINDOW"}
    if checkpoint != archive_latest:
        return {"status": "HOLD_MANIFEST_ARCHIVE_MISMATCH", "windows": [], "reason": "CHECKPOINT_AND_NORMALIZED_DATA_DIVERGE"}
    if duplicate or invalid:
        return {"status": "HOLD_NORMALIZED_DATA_QUALITY", "windows": [], "reason": "INVALID_OR_DUPLICATE_CANDLES"}
    first_missing = observed.get("first_missing_open_utc")
    if first_missing:
        first_missing_ms = int(datetime.fromisoformat(
            first_missing.replace("Z", "+00:00")
        ).timestamp() * 1000)
        # A missing bar at/before the verified latest candle is an INTERNAL
        # hole, even if there are additional unfilled bars in the tail.
        if first_missing_ms <= archive_latest:
            return {"status": "HOLD_INTERNAL_GAPS", "windows": [],
                    "reason": "INTERNAL_MISSING_CANDLES_REQUIRE_CAUSAL_REPLAY"}
    elif observed.get("missing_bars", 0):
        return {"status": "HOLD_COVERAGE_INCONSISTENT", "windows": [],
                "reason": "MISSING_BARS_WITHOUT_MISSING_TIMESTAMP"}
    if observed.get("missing_bars", 0) and checkpoint == target:
        return {"status": "HOLD_INTERNAL_GAPS", "windows": [], "reason": "INTERNAL_MISSING_CANDLES_REQUIRE_CAUSAL_REPLAY"}
    if checkpoint < target:
        proposal = plan_windows(checkpoint, target, interval)
        return {"status": "TAIL_GAP_PREVIEW", **proposal}
    return {"status": "CURRENT", "windows": [], "remaining_bars": 0, "reason": "CURRENT"}


def source_failure_review(
    failures: Any, checkpoint: int | None, coverage: dict[str, Any],
    interval: str,
) -> dict[str, int]:
    """Only demote proven historical 1H archive 404s with complete actual bars.

    A previous, unavailable Binance daily ZIP is not a current data gap when
    the normalized closed-hour archive independently proves all preceding bars.
    Unknown/new source failures ALWAYS remain unresolved and block a tranche.
    """
    if not isinstance(failures, list):
        return {"covered": 0, "unresolved": 1}
    if not failures:
        return {"covered": 0, "unresolved": 0}
    valid_tail = False
    checkpoint_day = None
    window_start_day = None
    if checkpoint is not None and interval == "1h":
        expected_first = iso_ms(checkpoint + 3_600_000)
        start_stamp = coverage.get("window_start_utc")
        if isinstance(start_stamp, str):
            try:
                window_start_day = datetime.fromisoformat(
                    start_stamp.replace("Z", "+00:00")
                ).date()
            except ValueError:
                pass
        valid_tail = (
            window_start_day is not None
            and coverage.get("latest_normalized_open_utc") == iso_ms(checkpoint)
            and coverage.get("first_missing_open_utc") == expected_first
            and int(coverage.get("duplicate_bars") or 0) == 0
            and int(coverage.get("invalid_partitions_or_bars") or 0) == 0
        )
        checkpoint_day = datetime.fromtimestamp(checkpoint / 1000, UTC).date()
    covered = 0
    for item in failures:
        if not isinstance(item, dict) or not valid_tail:
            continue
        matched = re.fullmatch(r"daily:(\d{4}-\d{2}-\d{2})",
                               str(item.get("source_key") or ""))
        if (item.get("status") != "NOT_AVAILABLE"
                or type(item.get("http_status")) is not int
                or item["http_status"] != 404 or not matched):
            continue
        try:
            missing_archive_day = date.fromisoformat(matched.group(1))
        except ValueError:
            continue
        if window_start_day <= missing_archive_day < checkpoint_day:
            covered += 1
    return {"covered": covered, "unresolved": len(failures) - covered}


def storage_snapshot(data_root: Path, runtime_root: Path = DEFAULT_RUNTIME_ROOT) -> dict[str, Any]:
    base = data_root / "market/binance/spot/capital_rotation_v1"
    sizes: dict[str, int] = {}
    for name in ("normalized", "manifests", "memory", "replay", "control"):
        current = base / name
        total = 0
        if current.exists():
            for folder, dirs, files in os.walk(current, followlinks=False):
                for filename in files:
                    f = Path(folder) / filename
                    try:
                        if not f.is_symlink():
                            total += f.stat().st_size
                    except OSError:
                        continue
        sizes[name] = total
    available = shutil.disk_usage(data_root).free
    # The 3+ GiB active event log lives outside the OHLCV storage tree.
    # Inventory it, but never rename/truncate an open append-only event file.
    event_path = runtime_root / "research/spot_v4_capital_rotation_v1/events.jsonl"
    try:
        event_bytes = event_path.stat().st_size if event_path.is_file() and not event_path.is_symlink() else None
    except OSError:
        event_bytes = None
    return {
        "free_gib": round(available / 2**30, 3),
        "warn_below_gib": 130,
        "critical_below_gib": 120,
        "status": "CRITICAL" if available < 120 * 2**30 else "WARN" if available < 130 * 2**30 else "OK",
        "bytes_by_component": sizes,
        "active_events_jsonl_bytes": event_bytes,
        "active_events_large": event_bytes >= 2 * 2**30 if event_bytes is not None else None,
        "active_event_retention": "PRESERVE_UNTIL_READER_COMPATIBLE_ARCHIVE_AND_WRITER_LOCK",
        "archive_policy": "PRESERVE_COMPRESSED_KLINES_AND_MANIFESTS",
        "prune_mode": "DISABLED_NO_UNVERIFIED_DELETIONS",
    }


def build_report(data_root: Path, now: datetime, *, days: int = 120, anchors: tuple[str, ...] = DEFAULT_ANCHORS, runtime_root: Path = DEFAULT_RUNTIME_ROOT) -> dict[str, Any]:
    if days < 120:
        raise ValueError("ACTIVE_DAYS_MUST_BE_AT_LEAST_120")
    now = now.astimezone(UTC)
    base = data_root / "market/binance/spot/capital_rotation_v1"
    if not base.is_dir():
        raise FileNotFoundError(f"CAPITAL_ROTATION_DATA_ROOT_MISSING:{base}")
    readings: dict[str, Any] = {}
    anchor_details: dict[str, Any] = {}
    for interval in ("1h", "1d"):
        manifest_dir = base / "manifests" / interval
        target = last_closed_open_ms(now, interval)
        counts = {"total_manifests": 0, "with_checkpoint": 0, "up_to_date": 0, "missing_since_checkpoint": 0, "source_failures": 0, "no_checkpoint": 0}
        failures: list[str] = []
        for p in sorted(manifest_dir.glob("*.json")) if manifest_dir.is_dir() else []:
            data = safe_manifest(p)
            counts["total_manifests"] += 1
            last = data.get("last_open_time_ms")
            if not isinstance(last, int):
                counts["no_checkpoint"] += 1
                continue
            counts["with_checkpoint"] += 1
            if last >= target:
                counts["up_to_date"] += 1
            else:
                counts["missing_since_checkpoint"] += 1
            nfail = len(data.get("source_failures") or [])
            counts["source_failures"] += nfail
            if nfail and len(failures) < 5:
                failures.append(p.stem)
        readings[interval] = {"expected_last_closed_utc": iso_ms(target), "counts": counts, "failure_examples": failures}
        for symbol in anchors:
            manifest = safe_manifest(manifest_dir / f"{symbol}.json")
            last = manifest.get("last_open_time_ms")
            last = last if isinstance(last, int) else None
            bars_behind = max(0, (target - last) // (INTERVAL_SECONDS[interval] * 1000)) if last is not None else None
            coverage = rolling_coverage(data_root, symbol, interval, now, days)
            gate = anchor_recovery_gate(last, coverage, target, interval)
            failure_review = source_failure_review(
                manifest.get("source_failures", []), last, coverage, interval
            )
            if failure_review["unresolved"]:
                gate = {"status": "HOLD_SOURCE_FAILURES", "windows": [],
                        "reason": "UNRESOLVED_SOURCE_FAILURES_REQUIRE_REVIEW"}
            anchor_details.setdefault(symbol, {})[interval] = {
                "manifest_last_utc": iso_ms(last),
                "missing_since_checkpoint": bars_behind,
                "source_failures": len(manifest.get("source_failures") or []),
                "source_failure_review": failure_review,
                "recovery_status": gate["status"],
                "catch_up_preview": {k: v for k, v in gate.items() if k != "status"},
                "rolling_coverage": coverage,
            }
    storage = storage_snapshot(data_root, runtime_root=runtime_root)
    anchors_current = all(
        anchor_details[s][interval]["missing_since_checkpoint"] == 0
        and anchor_details[s][interval]["rolling_coverage"]["missing_bars"] == 0
        and anchor_details[s][interval]["rolling_coverage"]["duplicate_bars"] == 0
        and anchor_details[s][interval]["rolling_coverage"]["invalid_partitions_or_bars"] == 0
        and anchor_details[s][interval]["recovery_status"] == "CURRENT"
        and anchor_details[s][interval]["source_failure_review"]["unresolved"] == 0
        for s in anchors for interval in ("1h", "1d")
    )
    return {
        "model": MODEL,
        "as_of_utc": now.isoformat().replace("+00:00", "Z"),
        "mode": "READ_ONLY_MONITOR_NO_MARKET_WRITES",
        "decision_authority": "NONE",
        "active_history_days": days,
        "readings": readings,
        "anchors": anchor_details,
        "storage": storage,
        "health": "FRESH" if anchors_current else "STALE",
        "writer": "NOT_INVOKED_SECURITY_POLICY_RESPECTED",
        "recommendation": "AUTHORIZE_CANONICAL_GUARDED_BACKFILL_AND_THEN_ENABLE_SEPARATE_UPDATER",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--data-root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--active-days", type=int, default=120)
    parser.add_argument("--anchors", nargs="+", default=list(DEFAULT_ANCHORS))
    parser.add_argument("--now-utc", help="Deterministic time for test/replay, e.g. 2026-10-22T00:00:00+00:00")
    args = parser.parse_args()
    now = datetime.fromisoformat(args.now_utc.replace("Z", "+00:00")) if args.now_utc else datetime.now(UTC)
    report = build_report(args.data_root, now, days=args.active_days, anchors=tuple(args.anchors), runtime_root=args.runtime_root)
    print(json.dumps(report, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
