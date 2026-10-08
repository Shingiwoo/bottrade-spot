#!/usr/bin/env python3
from __future__ import annotations

"""DQ1B bounded D1 resume gate; preview by default, NO automatic execution.

One explicit <=10-symbol batch. Uses the canonical existing backfill producer
ONLY when the operator gives explicit write acknowledgement. Never touches
LIVE, READY, PAPER, Telegram, or BE. Never starts a systemd timer.
"""
import argparse
import csv
from datetime import UTC, date, datetime, timedelta
import gzip
import json
import math
from pathlib import Path
import re
import subprocess
import sys

MODEL = "SPOT_V4_CAPITAL_ROTATION_DQ1B_BOUNDED_D1_RESUME_V1"
MAX_SYMBOLS = 10
MAX_MISSING_DAYS = 4
DAY_MS = 86_400_000
DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
SYMBOL_RE = re.compile(r"^[A-Z0-9]+USDT$")


def _day_from_cutoff(cutoff: int) -> date:
    # For canonical UTC 1D bars, close is exactly 23:59:59.999 UTC.
    if (cutoff + 1) % DAY_MS != 0:
        raise ValueError("NON_CANONICAL_D1_CLOSE_TIME")
    return datetime.fromtimestamp(cutoff / 1000, UTC).date()


def _read_current_daily_cutoffs(root: Path, symbol: str, now: datetime) -> set[int]:
    month_keys = {
        now.strftime("%Y-%m"),
        (now - timedelta(days=MAX_MISSING_DAYS + 9)).strftime("%Y-%m"),
    }
    folder = root / "market/binance/spot/capital_rotation_v1/normalized/1d" / symbol
    timestamps: set[int] = set()
    for month in sorted(month_keys):
        path = folder / f"{symbol}-1d-{month}.csv.gz"
        if not path.is_file():
            continue
        with gzip.open(path, "rt", newline="") as stream:
            for raw in csv.DictReader(stream):
                cutoff = int(raw["close_time_ms"])
                close = float(raw["close"])
                if not math.isfinite(close) or close <= 0:
                    continue
                if cutoff <= int(now.timestamp() * 1000):
                    _day_from_cutoff(cutoff)
                    timestamps.add(cutoff)
    return timestamps


def build_plan(
    data_root: Path, symbols: list[str], evaluated_at: datetime,
    *, expected_last_date: date,
) -> dict:
    if evaluated_at.tzinfo is None:
        raise ValueError("TIMEZONE_AWARE_UTC_REQUIRED")
    now = evaluated_at.astimezone(UTC)
    if not 1 <= len(symbols) <= MAX_SYMBOLS or len(set(symbols)) != len(symbols):
        raise ValueError("SYMBOL_BATCH_MUST_BE_UNIQUE_1_TO_10")
    if any(SYMBOL_RE.fullmatch(s) is None for s in symbols):
        raise ValueError("SYMBOL_NAME_INVALID")
    target_date = now.date() - timedelta(days=1)
    if expected_last_date >= target_date:
        raise ValueError("EXPECTED_LAST_DATE_NOT_OLDER_THAN_TARGET")
    planned = []
    for symbol in symbols:
        item = {"symbol": symbol, "last_cutoff_date": None,
                "missing_closed_days": None, "has_8_closed_d1": False,
                "status": "BLOCKED_NO_ARCHIVE"}
        try:
            timestamps = _read_current_daily_cutoffs(data_root, symbol, now)
            if timestamps:
                last = max(timestamps)
                last_day = _day_from_cutoff(last)
                gap = (target_date - last_day).days
                contiguous = all(last - n * DAY_MS in timestamps for n in range(8))
                item.update(last_cutoff_date=last_day.isoformat(),
                            missing_closed_days=gap, has_8_closed_d1=contiguous)
                if last_day != expected_last_date:
                    item["status"] = "BLOCKED_CUTOFF_MISMATCH"
                elif gap <= 0:
                    item["status"] = "NO_RECOVERY_NEEDED"
                elif gap > MAX_MISSING_DAYS:
                    item["status"] = "BLOCKED_OVER_BATCH_DAY_LIMIT"
                elif not contiguous:
                    item["status"] = "BLOCKED_INCOMPLETE_EXISTING_D1_HISTORY"
                else:
                    item["status"] = "ELIGIBLE_FOR_EXPLICIT_OPERATOR_RUN"
        except (OSError, ValueError, KeyError, csv.Error, EOFError) as exc:
            item["status"] = "BLOCKED_ARCHIVE_READ_ERROR"
            item["error_type"] = type(exc).__name__
        planned.append(item)
    executable = bool(planned) and all(
        row["status"] == "ELIGIBLE_FOR_EXPLICIT_OPERATOR_RUN" for row in planned
    )
    return {
        "model": MODEL,
        "source_kind": "EXISTING_CANONICAL_D1_ARCHIVE",
        "evaluated_at_utc": now.isoformat(),
        "target_last_closed_date": target_date.isoformat(),
        "required_existing_cutoff_date": expected_last_date.isoformat(),
        "max_symbols": MAX_SYMBOLS,
        "max_missing_days": MAX_MISSING_DAYS,
        "symbols": planned,
        "eligible_to_execute": executable,
        "execution_enabled_by_default": False,
        "scheduler_mutation": False,
        "new_network_collector": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def producer_command(repo_root: Path, symbols: list[str], plan: dict,
                     approved_source_sha: str) -> list[str]:
    if not plan["eligible_to_execute"]:
        raise ValueError("PLAN_BLOCKED")
    return [
        sys.executable,
        str(repo_root / "scripts/spot_v4_capital_rotation_backfill_v1.py"),
        "--data-root", str(DEFAULT_DATA_ROOT),
        "--start", plan["required_existing_cutoff_date"],
        "--archive-end", plan["target_last_closed_date"],
        "--intervals", "1d", "--workers", "1",
        "--source-git-sha", approved_source_sha,
        "--symbols", *symbols,
    ]


def verify_recovered(data_root: Path, symbols: list[str],
                     target_date: date, now: datetime) -> dict[str, bool]:
    """Verify completed UTC D1 cutoffs and 8-day continuity after writes."""
    verified: dict[str, bool] = {}
    for symbol in symbols:
        try:
            bars = _read_current_daily_cutoffs(data_root, symbol, now)
            latest = max(bars) if bars else None
            verified[symbol] = bool(
                latest is not None
                and _day_from_cutoff(latest) == target_date
                and all(latest - n * DAY_MS in bars for n in range(8))
            )
        except (OSError, ValueError, KeyError, csv.Error, EOFError):
            verified[symbol] = False
    return verified


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--symbols", nargs="+", required=True)
    p.add_argument("--expected-last-date", type=date.fromisoformat, required=True)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--ack-research-writes", action="store_true")
    p.add_argument("--approved-source-sha")
    p.add_argument("--evaluated-at", help="UTC ISO8601 fixture-only; cannot execute")
    args = p.parse_args()
    if args.execute and args.evaluated_at:
        p.error("EXPLICIT_EVALUATED_AT_FORBIDDEN_ON_EXECUTE")
    stamp = (datetime.fromisoformat(args.evaluated_at.replace("Z", "+00:00"))
             if args.evaluated_at else datetime.now(UTC))
    plan = build_plan(args.data_root, args.symbols, stamp,
                      expected_last_date=args.expected_last_date)
    print(json.dumps(plan, indent=2, sort_keys=True), flush=True)
    if not args.execute:
        print("DRY_RUN=YES; NO_NETWORK=YES; NO_WRITES=YES", flush=True)
        return 0 if plan["eligible_to_execute"] else 2
    if not plan["eligible_to_execute"]:
        raise SystemExit("EXECUTION_REFUSED_BLOCKED_PLAN")
    if args.data_root.resolve() != DEFAULT_DATA_ROOT:
        raise SystemExit("EXECUTION_REFUSED_NONCANONICAL_ROOT")
    if not args.ack_research_writes:
        raise SystemExit("EXECUTION_REFUSED_ACK_REQUIRED")
    if not args.approved_source_sha or not re.fullmatch(r"[0-9a-f]{40}", args.approved_source_sha):
        raise SystemExit("EXECUTION_REFUSED_EXACT_SHA_REQUIRED")
    repo_root = Path(__file__).resolve().parents[1]
    actual_sha = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
        text=True, capture_output=True, check=True, timeout=5,
    ).stdout.strip()
    if actual_sha != args.approved_source_sha:
        raise SystemExit("EXECUTION_REFUSED_GIT_SHA_MISMATCH")
    clean = subprocess.run(
        ["git", "-C", str(repo_root), "status", "--porcelain",
         "--untracked-files=no"],
        text=True, capture_output=True, check=True, timeout=5,
    ).stdout.strip()
    if clean:
        raise SystemExit("EXECUTION_REFUSED_DIRTY_SOURCE_TREE")
    command = producer_command(repo_root, args.symbols, plan, actual_sha)
    print("EXECUTION_SCOPE=D1_ONLY; WORKERS=1; MAX_SYMBOLS=10", flush=True)
    status = subprocess.run(command, cwd=repo_root, check=False).returncode
    if status:
        print("PRODUCER_FAILED_EXIT_CODE=" + str(status), flush=True)
        return status
    # Fail closed even if the legacy producer reports PASS with missing
    # sources; a successful subprocess exit is not proof of fresh D1.
    target_date = date.fromisoformat(plan["target_last_closed_date"])
    post = verify_recovered(DEFAULT_DATA_ROOT, args.symbols, target_date,
                            datetime.now(UTC))
    print("POST_RUN_D1_CLOSED_BAR_VERIFICATION=" +
          json.dumps(post, sort_keys=True), flush=True)
    return 0 if all(post.values()) else 3


if __name__ == "__main__":
    raise SystemExit(main())
