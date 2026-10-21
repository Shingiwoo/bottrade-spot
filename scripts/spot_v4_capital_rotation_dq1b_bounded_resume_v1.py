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
import hashlib
import json
import math
import os
import shutil
from pathlib import Path
import re
import subprocess
import sys
import time

MODEL = "SPOT_V4_CAPITAL_ROTATION_DQ1B_BOUNDED_D1_RESUME_V1"
MAX_SYMBOLS = 10
MAX_MISSING_DAYS = 4
MAX_LOAD1 = 1.5
MIN_AVAILABLE_MEMORY_GIB = 3.0
MIN_FREE_DISK_GIB = 120.0
DAY_MS = 86_400_000
DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
SYMBOL_RE = re.compile(r"^[A-Z0-9]+USDT$")
TEMP_EXCEPTION_DATE = date(2026, 10, 8)
TEMP_SYMBOLS = frozenset(("BTCUSDT", "ETHUSDT", "ONEUSDT", "LSKUSDT"))
TEMP_MAX_LOAD_PER_CPU = 0.75
TEMP_MAX_CPU_PSI_AVG60 = 25.0
TEMP_MAX_IO_PSI_AVG60 = 5.0
TEMP_MAX_CPU_BUSY = 65.0


def _day_from_cutoff(cutoff: int) -> date:
    # For canonical UTC 1D bars, close is exactly 23:59:59.999 UTC.
    if (cutoff + 1) % DAY_MS != 0:
        raise ValueError("NON_CANONICAL_D1_CLOSE_TIME")
    return datetime.fromtimestamp(cutoff / 1000, UTC).date()


def _read_current_daily_cutoffs(root: Path, symbol: str, now: datetime) -> set[int]:
    # Read the current and two prior calendar months. A 7/8-day
    # contiguous check can cross a month boundary even when the original
    # latest closed bar is in the first days of this month.
    current_month = now.date().replace(day=1)
    prev_month = current_month - timedelta(days=1)
    prev2_month = prev_month.replace(day=1) - timedelta(days=1)
    month_keys = {
        current_month.strftime("%Y-%m"),
        prev_month.strftime("%Y-%m"),
        prev2_month.strftime("%Y-%m"),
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


def isolated_receipt_root(symbols: list[str], plan: dict,
                          approved_source_sha: str) -> Path:
    """Keep bounded batch control receipts away from the global 604-symbol manifest."""
    stable = "\\n".join(
        [*sorted(symbols), plan["required_existing_cutoff_date"],
         plan["target_last_closed_date"], approved_source_sha]
    )
    digest = hashlib.sha256(stable.encode("utf-8")).hexdigest()[:16]
    root = (DEFAULT_DATA_ROOT / "market/binance/spot/capital_rotation_v1"
            / "control/dq1b_batches")
    return root / f'{plan["target_last_closed_date"]}-{digest}'


def producer_command(repo_root: Path, symbols: list[str], plan: dict,
                     approved_source_sha: str) -> list[str]:
    if not plan["eligible_to_execute"]:
        raise ValueError("PLAN_BLOCKED")
    return [
        sys.executable,
        str(repo_root / "scripts/spot_v4_capital_rotation_backfill_v1.py"),
        "--data-root", str(DEFAULT_DATA_ROOT),
        "--state-root", str(isolated_receipt_root(
            symbols, plan, approved_source_sha
        )),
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


def check_host_resources(data_root: Path) -> dict:
    """Read-only fail-closed resource gate, same conservative H2.3 limits.

    No override CLI flags: elevated operator actions should not weaken limits
    without a distinct reviewed change. Check at launch, immediately before
    the existing producer is invoked.
    """
    reasons: list[str] = []
    load1 = None
    try:
        load1 = float(os.getloadavg()[0])
        if not math.isfinite(load1) or load1 > MAX_LOAD1:
            reasons.append("LOAD1_ABOVE_1_5")
    except (OSError, ValueError):
        reasons.append("LOAD1_UNAVAILABLE")

    available = None
    try:
        with open("/proc/meminfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("MemAvailable:"):
                    available = int(line.split()[1]) * 1024
                    break
    except (OSError, ValueError, IndexError):
        pass
    if available is None:
        reasons.append("MEM_AVAILABLE_UNKNOWN")
    elif available < int(MIN_AVAILABLE_MEMORY_GIB * 1024 ** 3):
        reasons.append("MEM_AVAILABLE_BELOW_3_GIB")

    disk_free = None
    try:
        disk_free = shutil.disk_usage(data_root).free
    except OSError:
        reasons.append("DATA_ROOT_DISK_UNAVAILABLE")
    if disk_free is not None and disk_free < int(MIN_FREE_DISK_GIB * 1024 ** 3):
        reasons.append("DISK_FREE_BELOW_120_GIB")
    return {
        "passed": not reasons,
        "reasons": reasons,
        "load1": load1,
        "max_load1": MAX_LOAD1,
        "available_memory_bytes": available,
        "min_available_memory_gib": MIN_AVAILABLE_MEMORY_GIB,
        "data_free_bytes": disk_free,
        "min_data_free_gib": MIN_FREE_DISK_GIB,
        "gate_semantics": "READ_ONLY_FAIL_CLOSED_EXECUTION_GATE",
    }


def _temporary_psi_some_avg60(path: str) -> float | None:
    try:
        with open(path, encoding="utf-8") as stream:
            for line in stream:
                if not line.startswith("some "):
                    continue
                match = re.search(r"(?:^|\s)avg60=([0-9]+(?:\.[0-9]+)?)", line)
                if match:
                    value = float(match.group(1))
                    return value if math.isfinite(value) and 0 <= value <= 100 else None
    except (OSError, ValueError):
        pass
    return None


def _temporary_cpu_ticks() -> tuple[int, int, int] | None:
    try:
        with open("/proc/stat", encoding="utf-8") as stream:
            line = stream.readline().split()
        if not line or line[0] != "cpu" or len(line) < 9:
            return None
        values = [int(v) for v in line[1:]]
        if any(v < 0 for v in values):
            return None
        return sum(values), values[3], values[4]
    except (OSError, ValueError):
        return None


def _protected_unified_bs_timer_ok(now: datetime) -> tuple[bool, str]:
    """Read-only fixed allowlist. Never stops, delays or modifies Unified BS."""
    def systemd_props(unit: str) -> dict[str, str] | None:
        try:
            result = subprocess.run(
                ["systemctl", "show", unit, "--no-pager",
                 "-pActiveState", "-pResult", "-pExecMainStatus"],
                capture_output=True, text=True, timeout=4, check=False,
            )
            if result.returncode:
                return None
            return dict(row.split("=", 1) for row in result.stdout.splitlines() if "=" in row)
        except (OSError, subprocess.TimeoutExpired):
            return None

    timer = systemd_props("spot-v4-unified-bs-v1.timer")
    service = systemd_props("spot-v4-unified-bs-v1.service")
    if not timer or timer.get("ActiveState") != "active":
        return False, "PROTECTED_TIMER_NOT_ACTIVE"
    if not service or any((
        service.get("ActiveState") != "inactive",
        service.get("Result") != "success",
        service.get("ExecMainStatus") != "0",
    )):
        return False, "UNIFIED_BS_NOT_IDLE_HEALTHY"
    try:
        unit = subprocess.run(
            ["systemctl", "cat", "spot-v4-unified-bs-v1.timer"],
            capture_output=True, text=True, timeout=4, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False, "TIMER_CONTRACT_UNREADABLE"
    if (unit.returncode or "OnCalendar=*-*-* *:00/5:00" not in unit.stdout
            or "RandomizedDelaySec=10" not in unit.stdout):
        return False, "TIMER_CONTRACT_CHANGED"
    since = now.timestamp() % 300
    if since <= 70 or 300 - since <= 90:
        return False, "NO_60S_PROTECTED_TIMER_SLICE"
    return True, "PROTECTED_TIMER_SLICE_CONFIRMED"


def assess_temporary_capacity(
    resource: dict, *, now: datetime, symbols: list[str],
    allowed_cpus: int | None, cpu_busy_pct: float | None,
    cpu_psi_avg60_pct: float | None, io_psi_avg60_pct: float | None,
    free_inodes: int | None, filesystem_writable: bool,
    protected_timer_ok: bool,
) -> dict:
    """Temporary alternative ONLY to LOAD1_ABOVE_1_5; never to disk/RAM/scope."""
    reasons: list[str] = []
    if now.astimezone(UTC).date() != TEMP_EXCEPTION_DATE:
        reasons.append("TEMP_EXCEPTION_EXPIRED")
    if len(symbols) != 1 or symbols[0] not in TEMP_SYMBOLS:
        reasons.append("TEMP_SINGLE_SYMBOL_SCOPE_REQUIRED")
    if set(resource.get("reasons", [])) - {"LOAD1_ABOVE_1_5"}:
        reasons.append("ORIGINAL_NONLOAD_RESOURCE_BLOCKED")
    load = resource.get("load1")
    if not isinstance(load, (int, float)) or not math.isfinite(load) or load < 0:
        reasons.append("LOAD_UNKNOWN")
    if not isinstance(allowed_cpus, int) or allowed_cpus < 1:
        reasons.append("ALLOWED_CPU_UNKNOWN")
    elif isinstance(load, (int, float)) and math.isfinite(load) and load / allowed_cpus > TEMP_MAX_LOAD_PER_CPU:
        reasons.append("NORMALIZED_LOAD_HIGH")
    if not isinstance(cpu_busy_pct, (float, int)) or not math.isfinite(cpu_busy_pct) or cpu_busy_pct > TEMP_MAX_CPU_BUSY:
        reasons.append("CPU_BUSY_HIGH_OR_UNKNOWN")
    if not isinstance(cpu_psi_avg60_pct, (float, int)) or not math.isfinite(cpu_psi_avg60_pct) or cpu_psi_avg60_pct > TEMP_MAX_CPU_PSI_AVG60:
        reasons.append("CPU_PSI_HIGH_OR_UNKNOWN")
    if not isinstance(io_psi_avg60_pct, (float, int)) or not math.isfinite(io_psi_avg60_pct) or io_psi_avg60_pct > TEMP_MAX_IO_PSI_AVG60:
        reasons.append("IO_PSI_HIGH_OR_UNKNOWN")
    if free_inodes is None or free_inodes <= 0 or not filesystem_writable:
        reasons.append("FILESYSTEM_UNSAFE_OR_UNKNOWN")
    if not protected_timer_ok:
        reasons.append("UNIFIED_BS_TIMER_NOT_PROTECTED")
    return {
        "passed": not reasons, "reasons": reasons,
        "expiry_date_utc": TEMP_EXCEPTION_DATE.isoformat(),
        "scope": "ONE_EXPLICIT_SPOT_D1_SYMBOL_NO_SCHEDULER_MUTATION",
        "load_per_allowed_cpu": round(load / allowed_cpus, 4)
            if isinstance(load, (int, float)) and math.isfinite(load) and allowed_cpus and allowed_cpus > 0 else None,
        "cpu_busy_pct": cpu_busy_pct,
        "cpu_psi_avg60_pct": cpu_psi_avg60_pct,
        "io_psi_avg60_pct": io_psi_avg60_pct,
        "free_inodes": free_inodes,
        "decision_authority": "OWNER_ROOT_EXPLICIT_ONLY",
        "auto_execute": False,
        "original_load_limit_changed": False,
    }


def check_temporary_capacity(resource: dict, *, now: datetime,
                             symbols: list[str], data_root: Path) -> dict:
    # Bounded one-second interval; all missing measurements are fail-closed.
    try:
        allowed = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        allowed = None
    initial = _temporary_cpu_ticks()
    time.sleep(1.0)
    final = _temporary_cpu_ticks()
    cpu_busy = None
    if initial is not None and final is not None:
        total, idle, wait = [end - start for start, end in zip(initial, final)]
        if total > 0 and idle >= 0 and wait >= 0 and idle + wait <= total:
            cpu_busy = round(100 * (total - idle - wait) / total, 2)
    try:
        st = os.statvfs(data_root)
        free_inodes = st.f_favail
        writable = not bool(st.f_flag & getattr(os, "ST_RDONLY", 1))
    except OSError:
        free_inodes, writable = None, False
    timer_ok, timer_reason = _protected_unified_bs_timer_ok(datetime.now(UTC))
    evaluation = assess_temporary_capacity(
        resource, now=now, symbols=symbols, allowed_cpus=allowed,
        cpu_busy_pct=cpu_busy,
        cpu_psi_avg60_pct=_temporary_psi_some_avg60("/proc/pressure/cpu"),
        io_psi_avg60_pct=_temporary_psi_some_avg60("/proc/pressure/io"),
        free_inodes=free_inodes, filesystem_writable=writable,
        protected_timer_ok=timer_ok,
    )
    evaluation["protected_timer_reason"] = timer_reason
    return evaluation


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--symbols", nargs="+", required=True)
    p.add_argument("--expected-last-date", type=date.fromisoformat, required=True)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--ack-research-writes", action="store_true")
    p.add_argument("--approved-source-sha")
    p.add_argument("--temporary-load-exception", action="store_true")
    p.add_argument("--ack-temporary-load-exception", action="store_true")
    p.add_argument("--evaluated-at", help="UTC ISO8601 fixture-only; cannot execute")
    args = p.parse_args()
    if args.execute and args.evaluated_at:
        p.error("EXPLICIT_EVALUATED_AT_FORBIDDEN_ON_EXECUTE")
    stamp = (datetime.fromisoformat(args.evaluated_at.replace("Z", "+00:00"))
             if args.evaluated_at else datetime.now(UTC))
    plan = build_plan(args.data_root, args.symbols, stamp,
                      expected_last_date=args.expected_last_date)
    plan["resource_guard"] = check_host_resources(args.data_root)
    if args.temporary_load_exception:
        plan["temporary_capacity"] = check_temporary_capacity(
            plan["resource_guard"], now=stamp, symbols=args.symbols,
            data_root=args.data_root,
        )
    print(json.dumps(plan, indent=2, sort_keys=True), flush=True)
    if not args.execute:
        print("DRY_RUN=YES; NO_NETWORK=YES; NO_WRITES=YES", flush=True)
        return 0 if plan["eligible_to_execute"] else 2
    if args.temporary_load_exception and (
        not args.ack_temporary_load_exception or
        os.geteuid() != 0 or
        stamp.astimezone(UTC).date() != TEMP_EXCEPTION_DATE or
        len(args.symbols) != 1 or args.symbols[0] not in TEMP_SYMBOLS
    ):
        raise SystemExit("EXECUTION_REFUSED_TEMP_EXPLICIT_ROOT_ONE_DAY_SCOPE")
    if args.ack_temporary_load_exception and not args.temporary_load_exception:
        raise SystemExit("EXECUTION_REFUSED_TEMP_ACK_WITHOUT_EXCEPTION")
    if args.temporary_load_exception and not plan["temporary_capacity"]["passed"]:
        raise SystemExit("EXECUTION_REFUSED_TEMP_CAPACITY_GUARD")
    # Validate immutable production data root before reporting time-dependent
    # eligibility; this invariant must be explicit even with an overdue batch.
    if args.data_root.resolve() != DEFAULT_DATA_ROOT:
        raise SystemExit("EXECUTION_REFUSED_NONCANONICAL_ROOT")
    if not plan["eligible_to_execute"]:
        raise SystemExit("EXECUTION_REFUSED_BLOCKED_PLAN")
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
    # Gate again immediately before the producer call; preview eligibility is
    # not authorization and an earlier resource check may already be stale.
    final_resource_gate = check_host_resources(DEFAULT_DATA_ROOT)
    print("RESOURCE_GATE_BEFORE_PRODUCER=" +
          json.dumps(final_resource_gate, sort_keys=True), flush=True)
    if args.temporary_load_exception:
        temp_gate = check_temporary_capacity(
            final_resource_gate, now=datetime.now(UTC),
            symbols=args.symbols, data_root=DEFAULT_DATA_ROOT,
        )
        print("TEMPORARY_CAPACITY_GATE_BEFORE_PRODUCER=" +
              json.dumps(temp_gate, sort_keys=True), flush=True)
        if not temp_gate["passed"]:
            raise SystemExit("EXECUTION_REFUSED_TEMP_CAPACITY_GUARD_RECHECK")
        print("TEMP_LOAD1_ONLY_EXCEPTION_ACCEPTED=YES; ORIGINAL_MAX_LOAD1_UNCHANGED=1.5",
              flush=True)
    elif not final_resource_gate["passed"]:
        raise SystemExit("EXECUTION_REFUSED_RESOURCE_GUARD")
    command = producer_command(repo_root, args.symbols, plan, actual_sha)
    if args.temporary_load_exception:
        # Daily archive-only recovery: avoid REST tail API workload during exception.
        command.append("--no-rest-tail")
    print("EXECUTION_SCOPE=D1_ONLY; WORKERS=1; MAX_SYMBOLS=10", flush=True)
    print("BATCH_RECEIPT_ROOT=" +
          str(isolated_receipt_root(args.symbols, plan, actual_sha)), flush=True)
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
