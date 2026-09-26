#!/usr/bin/env python3
from __future__ import annotations

"""Bounded monthly-chunk full-window audit for Spot V4 Phase-B research.

The acceptance requirement remains exact full-window coverage. Execution is
incremental: each invocation processes only a bounded number of period tasks
and persists per-symbol/per-period evidence for deterministic resume.
"""

from datetime import date, timedelta
import json
import os
from pathlib import Path
import statistics
from typing import Any, Callable
from urllib.error import HTTPError

MODEL = "SPOT_V4_PHASE_B_40_MONTHLY_CHUNK_AUDIT_V1"
SCHEMA_VERSION = "1.0.0"


def month_periods(start: date, end: date) -> tuple[str, ...]:
    out: list[str] = []
    cur = date(start.year, start.month, 1)
    while True:
        if cur.year == end.year and cur.month == end.month:
            if end.day == _last_day(cur.year, cur.month):
                out.append(cur.strftime("%Y-%m"))
            else:
                out.append(cur.strftime("%Y-%m") + "-partial")
            break
        out.append(cur.strftime("%Y-%m"))
        cur = date(cur.year + 1, 1, 1) if cur.month == 12 else date(cur.year, cur.month + 1, 1)
    return tuple(out)


def _last_day(year: int, month: int) -> int:
    nxt = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return (nxt - timedelta(days=1)).day


def expected_dates(period: str, start: date, end: date) -> tuple[date, ...]:
    partial = period.endswith("-partial")
    ym = period[:7]
    year, month = (int(x) for x in ym.split("-"))
    first = max(start, date(year, month, 1))
    last = min(end, date(year, month, _last_day(year, month)))
    if first > last:
        return ()
    if not partial and last.day != _last_day(year, month) and last == end:
        raise RuntimeError(f"NONPARTIAL_PERIOD_CROSSES_PARTIAL_END:{period}")
    return tuple(first + timedelta(days=i) for i in range((last - first).days + 1))


def loader_periods(period: str, dates: tuple[date, ...]) -> tuple[str, ...]:
    if period.endswith("-partial"):
        return tuple(d.isoformat() for d in dates)
    return (period,)


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def audit_one_period(
    symbol: str,
    period: str,
    *,
    start: date,
    end: date,
    loader: Callable[[str, tuple[str, ...]], dict[date, float]],
) -> dict[str, Any]:
    dates = expected_dates(period, start, end)
    values = loader(symbol, loader_periods(period, dates))
    missing = [d.isoformat() for d in dates if d not in values]
    extras = [d.isoformat() for d in values if d not in set(dates)]
    rows = [
        {"date": d.isoformat(), "quote_volume_usdt": float(values[d])}
        for d in dates
        if d in values
    ]
    status = "PASS" if not missing and not extras and len(rows) == len(dates) else "INCOMPLETE"
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": symbol,
        "period": period,
        "status": status,
        "expected_days": len(dates),
        "observed_days": len(rows),
        "missing_days": missing[:20],
        "extra_days": extras[:20],
        "daily": rows,
    }


def read_period_cache(cache_root: Path, symbol: str, period: str) -> dict[str, Any] | None:
    path = cache_root / symbol / f"{period}.json"
    if not path.exists():
        return None
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError(f"PERIOD_CACHE_INVALID:{path}")
    return value


def write_period_cache(cache_root: Path, symbol: str, period: str, value: dict[str, Any]) -> None:
    atomic_json(cache_root / symbol / f"{period}.json", value)


def summarize_symbol(
    cache_root: Path,
    symbol: str,
    periods: tuple[str, ...],
    *,
    start: date,
    end: date,
) -> dict[str, Any] | None:
    rows: list[dict[str, Any]] = []
    for period in periods:
        item = read_period_cache(cache_root, symbol, period)
        if item is None:
            return None
        if item.get("structural_absence"):
            return {
                "symbol": symbol,
                "status": "INCOMPLETE",
                "expected_days": (end - start).days + 1,
                "observed_days": 0,
                "structural_absence_period": period,
                "missing_days": [period],
            }
        if item.get("status") != "PASS":
            return {
                "symbol": symbol,
                "status": "INCOMPLETE",
                "expected_days": (end - start).days + 1,
                "observed_days": sum(int(x.get("observed_days") or 0) for x in rows) + int(item.get("observed_days") or 0),
                "incomplete_period": period,
                "missing_days": list(item.get("missing_days") or [])[:20],
            }
        rows.append(item)

    by_day: dict[str, float] = {}
    duplicate_days: list[str] = []
    for item in rows:
        for row in item.get("daily") or []:
            day = str(row["date"])
            if day in by_day:
                duplicate_days.append(day)
            by_day[day] = float(row["quote_volume_usdt"])

    expected = tuple(start + timedelta(days=i) for i in range((end - start).days + 1))
    missing = [d.isoformat() for d in expected if d.isoformat() not in by_day]
    if missing or duplicate_days or len(by_day) != len(expected):
        return {
            "symbol": symbol,
            "status": "INCOMPLETE",
            "expected_days": len(expected),
            "observed_days": len(by_day),
            "missing_days": missing[:20],
            "duplicate_days": duplicate_days[:20],
        }

    values = [by_day[d.isoformat()] for d in expected]
    return {
        "symbol": symbol,
        "status": "PASS",
        "expected_days": len(expected),
        "observed_days": len(values),
        "period_count": len(periods),
        "median_daily_quote_volume_usdt": statistics.median(values),
    }


def run_bounded_audit(
    symbols: list[str],
    *,
    cache_root: Path,
    start: date,
    end: date,
    max_period_tasks: int,
    loader: Callable[[str, tuple[str, ...]], dict[date, float]],
    guard: Callable[[], dict[str, Any]],
) -> dict[str, Any]:
    if max_period_tasks < 1:
        raise ValueError("MAX_PERIOD_TASKS_MUST_BE_POSITIVE")

    periods = month_periods(start, end)
    initial_guard = guard()
    if initial_guard.get("reasons"):
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "SKIP_RESOURCE_GUARD",
            "processed_period_tasks": 0,
            "resource_guard": initial_guard,
        }

    processed = 0
    structural_absence = 0
    transient_errors: list[dict[str, Any]] = []

    for symbol in symbols:
        summary = summarize_symbol(cache_root, symbol, periods, start=start, end=end)
        if summary is not None:
            continue
        for period in periods:
            if read_period_cache(cache_root, symbol, period) is not None:
                continue
            current_guard = guard()
            if current_guard.get("reasons"):
                return _progress_payload(
                    symbols, cache_root, periods, start, end,
                    status="DEFER_RESOURCE_GUARD",
                    processed=processed,
                    structural_absence=structural_absence,
                    transient_errors=transient_errors,
                    resource_guard=current_guard,
                )
            if processed >= max_period_tasks:
                return _progress_payload(
                    symbols, cache_root, periods, start, end,
                    status="IN_PROGRESS_BOUNDED",
                    processed=processed,
                    structural_absence=structural_absence,
                    transient_errors=transient_errors,
                    resource_guard=current_guard,
                )
            try:
                item = audit_one_period(symbol, period, start=start, end=end, loader=loader)
                write_period_cache(cache_root, symbol, period, item)
            except Exception as exc:
                is_structural = isinstance(exc, HTTPError) and exc.code == 404
                error = {
                    "model": MODEL,
                    "schema_version": SCHEMA_VERSION,
                    "symbol": symbol,
                    "period": period,
                    "status": "STRUCTURAL_ABSENCE" if is_structural else "TRANSIENT_SOURCE_ERROR",
                    "structural_absence": is_structural,
                    "error": f"{type(exc).__name__}:{str(exc)[:300]}",
                }
                if is_structural:
                    write_period_cache(cache_root, symbol, period, error)
                    structural_absence += 1
                else:
                    transient_errors.append(error)
                    return _progress_payload(
                        symbols, cache_root, periods, start, end,
                        status="DEFER_TRANSIENT_SOURCE_ERROR",
                        processed=processed,
                        structural_absence=structural_absence,
                        transient_errors=transient_errors,
                        resource_guard=current_guard,
                    )
            processed += 1

    return _progress_payload(
        symbols, cache_root, periods, start, end,
        status="COMPLETE",
        processed=processed,
        structural_absence=structural_absence,
        transient_errors=transient_errors,
        resource_guard=guard(),
    )


def _progress_payload(
    symbols: list[str],
    cache_root: Path,
    periods: tuple[str, ...],
    start: date,
    end: date,
    *,
    status: str,
    processed: int,
    structural_absence: int,
    transient_errors: list[dict[str, Any]],
    resource_guard: dict[str, Any],
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    completed_symbols = 0
    cached_period_tasks = 0
    for symbol in symbols:
        for period in periods:
            if read_period_cache(cache_root, symbol, period) is not None:
                cached_period_tasks += 1
        summary = summarize_symbol(cache_root, symbol, periods, start=start, end=end)
        if summary is not None:
            results.append(summary)
            completed_symbols += 1

    total_period_tasks = len(symbols) * len(periods)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "period_count_per_symbol": len(periods),
        "total_period_tasks": total_period_tasks,
        "cached_period_tasks": cached_period_tasks,
        "remaining_period_tasks": max(0, total_period_tasks - cached_period_tasks),
        "processed_period_tasks_this_run": processed,
        "completed_symbol_count": completed_symbols,
        "symbol_results": results,
        "structural_absence_count_this_run": structural_absence,
        "transient_error_count": len(transient_errors),
        "transient_errors": transient_errors[:20],
        "resource_guard": resource_guard,
    }
