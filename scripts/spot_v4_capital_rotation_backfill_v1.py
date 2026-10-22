#!/usr/bin/env python3
from __future__ import annotations

"""Backfill Binance Spot 1H/1D history for Capital Rotation V1.

The command is resumable and idempotent through per-symbol manifests.
It is research/shadow-only and never mutates READY/PAPER/Telegram/BE/live.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, date, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.capital_rotation_delist_preflight_v1 import (
    DelistingPreflightError,
    fetch_and_classify,
)

from screener_v33.spot_v4.capital_rotation_history_v1 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    FULL_UNIVERSE_INTERVALS,
    INTERVALS,
    MODEL,
    TARGETED_INTERVALS,
    PRIMARY_REPLAY_START,
    SCHEMA_VERSION,
    SELF_DOWNLOAD_START,
    backfill_symbol_interval,
    discover_archive_usdt_symbols,
    rotation_symbol_allowed,
)

DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
DEFAULT_STATE_REL = Path("market/binance/spot/capital_rotation_v1/control")


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def digest(values: Iterable[str]) -> str:
    rows = sorted({str(v).strip().upper() for v in values if str(v).strip()})
    return hashlib.sha256(("\n".join(rows) + "\n").encode()).hexdigest()


def default_archive_end() -> date:
    return datetime.now(UTC).date() - timedelta(days=1)


def git_head(path: Path = ROOT) -> str | None:
    try:
        value = subprocess.check_output(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=5,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return value or None


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--state-root", type=Path)
    p.add_argument("--start", type=parse_date, default=SELF_DOWNLOAD_START)
    p.add_argument("--archive-end", type=parse_date, default=default_archive_end())
    p.add_argument("--intervals", default=",".join(FULL_UNIVERSE_INTERVALS))
    p.add_argument("--symbols", nargs="*")
    p.add_argument("--symbol-file", type=Path)
    p.add_argument("--max-symbols", type=int, default=0)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--timeout", type=float, default=30.0)
    p.add_argument("--retries", type=int, default=3)
    p.add_argument("--no-rest-tail", action="store_true")
    p.add_argument("--rest-tail-max-days", type=int, default=7,
                   help="Default 7. Opt-in 8-30 only for explicit symbols, one worker, valid delist preflight.")
    p.add_argument("--force", action="store_true")
    p.add_argument("--source-git-sha")
    p.add_argument("--dry-run", action="store_true")
    return p


def load_symbols(args: argparse.Namespace) -> tuple[list[str], str]:
    if args.symbols:
        source = "CLI"
        symbols = [str(x).strip().upper() for x in args.symbols]
    elif args.symbol_file:
        source = "FILE"
        symbols = [
            line.strip().upper()
            for line in args.symbol_file.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
    else:
        source = "BINANCE_ARCHIVE_PREFIX_DISCOVERY"
        symbols = discover_archive_usdt_symbols(
            timeout=args.timeout,
            retries=args.retries,
        )
    symbols = sorted({symbol for symbol in symbols if rotation_symbol_allowed(symbol)})
    if args.max_symbols > 0:
        symbols = symbols[: args.max_symbols]
    return symbols, source


def main() -> int:
    args = parser().parse_args()
    if args.start < SELF_DOWNLOAD_START:
        raise SystemExit(f"START_BEFORE_CANONICAL_WINDOW:{args.start}")
    if args.archive_end < args.start:
        raise SystemExit("ARCHIVE_END_BEFORE_START")
    if args.workers < 1 or args.workers > 32:
        raise SystemExit("WORKERS_MUST_BE_1_TO_32")
    if not 1 <= args.rest_tail_max_days <= 30:
        raise SystemExit("REST_TAIL_MAX_DAYS_MUST_BE_1_TO_30")
    if args.rest_tail_max_days > 7 and (
        not args.symbols or len(args.symbols) > 10
        or len(set(args.symbols)) != len(args.symbols)
        or args.max_symbols != 0 or args.workers != 1
        or args.no_rest_tail or args.force
    ):
        raise SystemExit("EXTENDED_TAIL_REQUIRES_EXPLICIT_SYMBOLS_ONE_WORKER_NO_FORCE")

    intervals = tuple(
        part.strip()
        for part in str(args.intervals).split(",")
        if part.strip()
    )
    bad = [item for item in intervals if item not in INTERVALS]
    if bad or not intervals:
        raise SystemExit(f"INTERVALS_INVALID:{bad or intervals}")
    if any(item in TARGETED_INTERVALS for item in intervals) and not (
        args.symbols or args.symbol_file
    ):
        raise SystemExit(
            "TARGETED_MICRO_INTERVALS_REQUIRE_EXPLICIT_SYMBOLS_OR_SYMBOL_FILE"
        )

    state_root = args.state_root or (args.data_root / DEFAULT_STATE_REL)
    symbols, symbol_source = load_symbols(args)
    # All external eligibility checks run BEFORE state-root creation, any
    # candle download, normalized partition writes or manifest updates.
    # --dry-run remains strictly network-free and file-free.
    if not args.dry_run:
        try:
            preflight = fetch_and_classify(symbols, timeout=min(args.timeout, 15.0))
        except DelistingPreflightError as exc:
            raise SystemExit(str(exc)) from None
        skipped_symbols = preflight["skipped"]
        symbols = preflight["accepted"]
        print(
            f"SPOT_DELIST_PREFLIGHT=PASS accepted={len(symbols)} "
            f"skipped={len(skipped_symbols)}"
        )
        for skipped in skipped_symbols:
            print(f"SKIP_SYMBOL={skipped['symbol']} REASON={skipped['status']}")
        if not symbols:
            raise SystemExit("NO_ELIGIBLE_SPOT_USDT_SYMBOLS")
    source_git_sha = str(args.source_git_sha or git_head() or "").strip() or None

    universe = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": iso_now(),
        "symbol_source": symbol_source,
        "source_git_sha": source_git_sha,
        "symbols": symbols,
        "symbol_count": len(symbols),
        "symbols_sha256": digest(symbols),
        "start": args.start.isoformat(),
        "archive_end": args.archive_end.isoformat(),
        "intervals": list(intervals),
        "self_download_start": SELF_DOWNLOAD_START.isoformat(),
        "primary_replay_start": PRIMARY_REPLAY_START.isoformat(),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
    # Dry-run must not create or overwrite any evidence, including universe.json.
    # Keep all existing write semantics when an actual backfill is requested.
    if not args.dry_run:
        atomic_json(state_root / "universe.json", universe)

    print(f"MODEL={MODEL}")
    print(f"SCHEMA_VERSION={SCHEMA_VERSION}")
    print(f"SYMBOL_SOURCE={symbol_source}")
    print(f"SOURCE_GIT_SHA={source_git_sha or 'UNKNOWN'}")
    print(f"SYMBOLS={len(symbols)}")
    print(f"INTERVALS={','.join(intervals)}")
    print(f"START={args.start}")
    print(f"ARCHIVE_END={args.archive_end}")
    print(f"REST_TAIL={'NO' if args.no_rest_tail else 'YES'}")
    print(f"REST_TAIL_MAX_DAYS={args.rest_tail_max_days}")
    print(f"DECISION_AUTHORITY={DECISION_AUTHORITY}")
    print(f"EXECUTION_EFFECT={EXECUTION_EFFECT}")

    if args.dry_run:
        print("DRY_RUN=YES")
        print("UNIVERSE_MANIFEST=NOT_WRITTEN_DRY_RUN")
        print(f"UNIVERSE_MANIFEST_WOULD_BE={state_root / 'universe.json'}")
        return 0

    started_at = iso_now()
    tasks = [(symbol, interval) for symbol in symbols for interval in intervals]
    results: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    def run_one(symbol: str, interval: str) -> dict[str, Any]:
        return backfill_symbol_interval(
            args.data_root,
            symbol=symbol,
            interval=interval,
            start=args.start,
            archive_end=args.archive_end,
            rest_tail=not args.no_rest_tail,
            rest_tail_max_days=args.rest_tail_max_days,
            timeout=args.timeout,
            retries=args.retries,
            force=args.force,
            source_git_sha=source_git_sha,
        )

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending = {
            pool.submit(run_one, symbol, interval): (symbol, interval)
            for symbol, interval in tasks
        }
        for future in as_completed(pending):
            symbol, interval = pending[future]
            try:
                row = future.result()
                results.append(row)
                print(
                    f"PASS {symbol} {interval} rows={row['rows_total']} "
                    f"archive={row['archive_rows_ingested']} rest={row['rest_rows_ingested']} "
                    f"failures={row['source_failures']}"
                )
            except Exception as exc:  # noqa: BLE001 - batch must continue and report
                failure = {
                    "symbol": symbol,
                    "interval": interval,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                }
                failures.append(failure)
                print(f"FAIL {symbol} {interval} {type(exc).__name__}:{exc}")

    ended_at = iso_now()
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "started_at": started_at,
        "ended_at": ended_at,
        "start": args.start.isoformat(),
        "archive_end": args.archive_end.isoformat(),
        "symbol_source": symbol_source,
        "source_git_sha": source_git_sha,
        "symbols": len(symbols),
        "intervals": list(intervals),
        "tasks_total": len(tasks),
        "tasks_pass": len(results),
        "tasks_fail": len(failures),
        "rows_total": sum(int(row.get("rows_total") or 0) for row in results),
        "archive_rows_ingested": sum(
            int(row.get("archive_rows_ingested") or 0) for row in results
        ),
        "rest_rows_ingested": sum(
            int(row.get("rest_rows_ingested") or 0) for row in results
        ),
        "source_failures": sum(
            int(row.get("source_failures") or 0) for row in results
        ),
        "failures": sorted(failures, key=lambda x: (x["symbol"], x["interval"])),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "status": "PASS" if not failures else "PARTIAL",
    }
    atomic_json(state_root / "latest_summary.json", summary)

    print(f"TASKS_PASS={len(results)}")
    print(f"TASKS_FAIL={len(failures)}")
    print(f"ROWS_TOTAL={summary['rows_total']}")
    print(f"SUMMARY={state_root / 'latest_summary.json'}")
    return 0 if not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
