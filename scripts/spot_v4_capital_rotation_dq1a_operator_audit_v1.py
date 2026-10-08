#!/usr/bin/env python3
from __future__ import annotations

"""DQ1A operator-side READ-ONLY diagnostic for Capital Rotation D1 archives.

No writes, external connections, package installation, service changes or
trading authority. Run only on a host you administrate with explicit approval.
Reports cutoff timestamps and counts, never price rows or credentials.
"""

import argparse
from collections import Counter
import csv
from datetime import UTC, datetime, timedelta
import gzip
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import subprocess

MODEL = "SPOT_V4_CAPITAL_ROTATION_DQ1A_OPERATOR_READ_ONLY_V1"
ARCHIVE_REL = Path("market/binance/spot/capital_rotation_v1/normalized/1d")
CONTROL_REL = Path("market/binance/spot/capital_rotation_v1/control")
DAY_MS = 86_400_000
MAX_AGE_SECONDS = 36 * 3600
SAMPLE = ("BTCUSDT", "ETHUSDT", "ONEUSDT", "LSKUSDT")
SCHEDULER_HINT = re.compile(r"capital.rotation|backfill|archive|normalize", re.I)


def _utc_ms(moment: datetime) -> int:
    if moment.tzinfo is None:
        raise ValueError("EVALUATED_AT_MUST_BE_TIMEZONE_AWARE")
    return int(moment.astimezone(UTC).timestamp() * 1000)


def _months(now: datetime) -> tuple[str, ...]:
    # Exact same month-selection window as the canonical daily return reader.
    return tuple(sorted({(now - timedelta(days=8)).strftime("%Y-%m"),
                         now.strftime("%Y-%m")}))


def analyse_symbol(folder: Path, symbol: str, evaluated_at: datetime) -> dict:
    """Only completed D1 closes; preserve the consumer's missing/stale policy."""
    asof_ms = _utc_ms(evaluated_at)
    observed: set[int] = set()
    errors = 0
    found_files = 0
    for month in _months(evaluated_at.astimezone(UTC)):
        path = folder / symbol / f"{symbol}-1d-{month}.csv.gz"
        if not path.is_file():
            continue
        found_files += 1
        try:
            with gzip.open(path, "rt", newline="") as stream:
                for raw in csv.DictReader(stream):
                    cutoff = int(raw["close_time_ms"])
                    price = float(raw["close"])  # validate; NEVER output price
                    if 0 < cutoff <= asof_ms and math.isfinite(price) and price > 0:
                        observed.add(cutoff)
        except (OSError, ValueError, KeyError, EOFError, csv.Error):
            errors += 1
    result = {
        "status": "MISSING", "latest_closed_bar_utc": None,
        "age_seconds": None, "consecutive_8": False,
        "selected_month_files": found_files, "file_read_errors": errors,
    }
    if not observed:
        return result
    latest = max(observed)
    age = (asof_ms - latest) / 1000
    result["latest_closed_bar_utc"] = datetime.fromtimestamp(
        latest / 1000, UTC
    ).isoformat().replace("+00:00", "Z")
    result["age_seconds"] = round(age, 3)
    result["consecutive_8"] = all(latest - n * DAY_MS in observed for n in range(8))
    if age > MAX_AGE_SECONDS:
        result["status"] = "STALE_REJECTED"
    elif not result["consecutive_8"]:
        result["status"] = "INSUFFICIENT_CONTIGUOUS_HISTORY"
    else:
        result["status"] = "AVAILABLE"
    return result


def _utc_mtime(path: Path) -> str | None:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat()
    except OSError:
        return None


def producer_control(data_root: Path) -> dict:
    """Only allowlisted keys from known manifests, never arbitrary file contents."""
    root = data_root / CONTROL_REL
    filenames = ("universe.json", "summary.json", "latest.json")
    keys = ("generated_at", "completed_at", "archive_end", "start",
            "source_git_sha", "intervals", "symbol_count", "status",
            "tasks_pass", "tasks_fail")
    out = {}
    for name in filenames:
        path = root / name
        item = {"exists": path.is_file(), "mtime_utc": _utc_mtime(path)}
        if item["exists"]:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(payload, dict):
                    item["fields"] = {
                        k: payload[k] for k in keys if k in payload
                        and isinstance(payload[k], (str, int, float, list, bool))
                    }
            except (OSError, ValueError):
                item["parse_status"] = "UNREADABLE_OR_INVALID"
        out[name] = item
    return out


def scheduler_hints() -> dict:
    """No changes and no unfiltered cron contents / secret-bearing ExecStart."""
    out = {"systemd_timer_units_matching_hint": [],
           "root_cron_matching_line_sha256": [],
           "scheduler_provenance_verified": False}
    try:
        proc = subprocess.run(
            ["systemctl", "list-timers", "--all", "--no-pager", "--plain"],
            capture_output=True, text=True, timeout=8, check=False,
        )
        # Emit only timer unit names, not command lines.
        matches = []
        for line in proc.stdout.splitlines():
            for word in line.split():
                if word.endswith(".timer") and SCHEDULER_HINT.search(word):
                    matches.append(word)
        out["systemd_timer_units_matching_hint"] = sorted(set(matches))
        out["systemd_query_returncode"] = proc.returncode
    except (OSError, subprocess.TimeoutExpired):
        out["systemd_query_status"] = "UNAVAILABLE"
    try:
        proc = subprocess.run(
            ["crontab", "-l", "-u", "root"],
            capture_output=True, text=True, timeout=8, check=False,
        )
        if proc.returncode == 0:
            out["root_cron_matching_line_sha256"] = [
                hashlib.sha256(line.encode("utf-8")).hexdigest()
                for line in proc.stdout.splitlines()
                if line.strip() and not line.lstrip().startswith("#")
                and SCHEDULER_HINT.search(line)
            ]
        out["root_cron_query_returncode"] = proc.returncode
    except (OSError, subprocess.TimeoutExpired):
        out["root_cron_query_status"] = "UNAVAILABLE"
    # No timer or cron match is NOT proof that no producer exists.
    return out


def audit(data_root: Path, evaluated_at: datetime, *, symbols: list[str] | None = None,
          include_scheduler: bool = True) -> dict:
    directory = data_root / ARCHIVE_REL
    if symbols is None:
        symbols = sorted(
            child.name for child in directory.iterdir()
            if child.is_dir() and re.fullmatch(r"[A-Z0-9]+USDT", child.name)
        ) if directory.is_dir() else []
    # Always include anchors for diagnostic output, whether present or absent.
    universe = sorted(set(symbols) | set(SAMPLE))
    details = {symbol: analyse_symbol(directory, symbol, evaluated_at)
               for symbol in universe}
    counts = Counter(item["status"] for item in details.values())
    cutoffs = Counter(
        item["latest_closed_bar_utc"] for item in details.values()
        if item["latest_closed_bar_utc"]
    )
    stale_ages = [float(item["age_seconds"]) for item in details.values()
                  if item["status"] == "STALE_REJECTED"
                  and item["age_seconds"] is not None]
    report = {
        "model": MODEL,
        "evaluated_at_utc": evaluated_at.astimezone(UTC).isoformat(),
        "archive_directory_exists": directory.is_dir(),
        "archive_directory": str(directory),
        "consumer_max_age_seconds": MAX_AGE_SECONDS,
        "consumer_required_contiguous_d1_closes": 8,
        "archive_folder_universe_count": len(universe),
        "taxonomy_t10_eligible_cohort_verified": False,
        "status_counts": dict(sorted(counts.items())),
        "latest_cutoff_distribution_top10": cutoffs.most_common(10),
        "stale_age_seconds_median": (
            round(statistics.median(stale_ages), 3) if stale_ages else None
        ),
        "file_read_error_symbols": sum(bool(d["file_read_errors"])
                                       for d in details.values()),
        "samples": {sym: details[sym] for sym in SAMPLE},
        "producer_control": producer_control(data_root),
        "authority": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "ready_paper_telegram_be_live_mutation": False,
            "archive_mutation": False,
        },
    }
    report["scheduler"] = (
        scheduler_hints() if include_scheduler else {"status": "NOT_REQUESTED"}
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("/mnt/bottrade-data"))
    parser.add_argument("--evaluated-at", default=None,
                        help="Optional explicit UTC ISO-8601 timestamp for fixtures")
    parser.add_argument("--no-scheduler", action="store_true")
    args = parser.parse_args()
    at = (datetime.fromisoformat(args.evaluated_at.replace("Z", "+00:00"))
          if args.evaluated_at else datetime.now(UTC))
    if at.tzinfo is None:
        parser.error("--evaluated-at requires a timezone")
    report = audit(args.data_root, at, include_scheduler=not args.no_scheduler)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
