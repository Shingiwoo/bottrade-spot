#!/usr/bin/env python3
from __future__ import annotations

"""DQ1B read-only host and Unified BS timer observation; never starts recovery."""

import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

MODEL = "SPOT_V4_CAPITAL_ROTATION_DQ1B_QUIET_WINDOW_OBSERVATION_V1"
MAX_DURATION_SECONDS = 900
MAX_LOAD1_UNCHANGED = 1.5
TIMER = "spot-v4-unified-bs-v1.timer"
SERVICE = "spot-v4-unified-bs-v1.service"
CPU_PSI = Path("/proc/pressure/cpu")
PROPERTIES = ("LoadState", "ActiveState", "SubState", "Result",
              "ExecMainStatus", "LastTriggerUSec", "NextElapseUSecRealtime",
              "ActiveEnterTimestamp", "InactiveEnterTimestamp")


def safe_read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def psi_some_avg60(raw: str | None) -> float | None:
    if not raw:
        return None
    for line in raw.splitlines():
        if not line.startswith("some "):
            continue
        match = re.search(r"\bavg60=([0-9]+(?:\.[0-9]+)?)\b", line)
        if not match:
            return None
        try:
            val = float(match.group(1))
            return val if math.isfinite(val) and 0 <= val <= 100 else None
        except ValueError:
            return None
    return None


def parse_properties(output: str | None) -> dict:
    if not output:
        return {}
    props: dict[str, str] = {}
    for line in output.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key in PROPERTIES:
            props[key] = value
    return props


def read_unit(unit: str) -> dict:
    # Fixed allowlisted unit names only: never accepts arbitrary shell commands.
    if unit not in (TIMER, SERVICE):
        raise ValueError("UNAPPROVED_UNIT")
    try:
        result = subprocess.run(
            ["systemctl", "show", unit, "--no-pager",
             *["-p" + prop for prop in PROPERTIES]],
            capture_output=True, text=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"accessible": False, "fields": {}}
    if result.returncode != 0:
        return {"accessible": False, "fields": {}}
    fields = parse_properties(result.stdout)
    return {"accessible": bool(fields), "fields": fields}


def sample_at(utc_now: datetime | None = None) -> dict:
    try:
        load = float(os.getloadavg()[0])
        if not math.isfinite(load) or load < 0:
            load = None
    except (OSError, ValueError):
        load = None
    timer = read_unit(TIMER)
    service = read_unit(SERVICE)
    now = utc_now or datetime.now(timezone.utc)
    return {
        "utc": now.isoformat(),
        "load1": load,
        "load1_at_or_below_existing_limit": (
            load <= MAX_LOAD1_UNCHANGED if load is not None else False
        ),
        "cpu_psi_some_avg60_pct": psi_some_avg60(safe_read(CPU_PSI)),
        "timer": timer,
        "service": service,
    }



def actual_coverage(samples: list[dict], duration: float, interval: float) -> dict:
    """Use actual UTC sample timestamps, not the requested duration, as evidence."""
    result = {
        "complete": False,
        "elapsed_seconds": None,
        "max_gap_seconds": None,
        "required_samples": None,
        "reason": "INVALID_OR_MISSING_TIMESTAMPS",
    }
    if not samples or duration < 900 or interval <= 0:
        result["reason"] = "INSUFFICIENT_REQUESTED_DURATION"
        return result
    result["required_samples"] = math.floor(duration / interval) + 1
    times = []
    for row in samples:
        raw = row.get("utc")
        if not isinstance(raw, str):
            return result
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                return result
            times.append(parsed.astimezone(timezone.utc))
        except ValueError:
            return result
    elapsed = (times[-1] - times[0]).total_seconds()
    gaps = [(b - a).total_seconds() for a, b in zip(times, times[1:])]
    result["elapsed_seconds"] = round(elapsed, 3)
    result["max_gap_seconds"] = round(max(gaps), 3) if gaps else None
    if len(samples) < result["required_samples"]:
        result["reason"] = "TOO_FEW_SAMPLES"
    elif any(gap <= 0 or gap > interval * 1.5 + 3 for gap in gaps):
        result["reason"] = "NONCONTIGUOUS_SAMPLE_TIMES"
    elif elapsed < duration - min(10, interval * 0.25):
        result["reason"] = "OBSERVATION_TIME_SPAN_TOO_SHORT"
    else:
        result["complete"] = True
        result["reason"] = "ACTUAL_UTC_TIME_SPAN_VERIFIED"
    return result



def summarize(samples: list[dict], duration: float, interval: float) -> dict:
    completed = bool(samples) and all(
        row.get("timer", {}).get("accessible") and
        row.get("service", {}).get("accessible") and
        row.get("load1") is not None and
        row.get("cpu_psi_some_avg60_pct") is not None
        for row in samples
    )
    coverage = actual_coverage(samples, duration, interval)
    below = sum(1 for row in samples if row.get("load1_at_or_below_existing_limit"))
    triggers = []
    last = None
    for row in samples:
        fields = row.get("timer", {}).get("fields", {})
        trigger = fields.get("LastTriggerUSec")
        # A missing trigger is UNKNOWN, not evidence that no cycle occurred.
        if trigger and trigger not in ("n/a", "[not set]") and trigger != last:
            if last is not None:
                triggers.append({"observed_at_utc": row["utc"],
                                 "last_trigger_reported": trigger})
            last = trigger
    active_obs = sum(
        1 for row in samples
        if row.get("service", {}).get("fields", {}).get("ActiveState") in
        ("activating", "active", "reloading")
    )
    status = "INSUFFICIENT_EVIDENCE"
    if not completed:
        status = "INCOMPLETE_OBSERVABILITY"
    elif coverage["complete"] and len(triggers) >= 2:
        status = "OBSERVATION_COMPLETE_REVIEW_REQUIRED"
    return {
        "final_status": status,
        "observed_samples": len(samples),
        "requested_duration_seconds": duration,
        "sample_interval_seconds": interval,
        "load_gate_pass_samples": below,
        "load_gate_block_samples": len(samples) - below,
        "load_gate_pass_fraction_observed": round(below / len(samples), 4) if samples else None,
        "unified_bs_service_active_observations": active_obs,
        "unified_bs_timer_trigger_transitions_observed": len(triggers),
        "unified_bs_timer_transitions": triggers,
        "data_complete_per_sample": completed,
        "actual_time_coverage": coverage,
        "interpretation": (
            "Discrete observation only; passing load1 samples do not prove "
            "a continuous quiet window, timer safety or backfill authorization. "
            "CPU PSI some avg60 is contention, not CPU utilization."
        ),
        "recommended_change_to_load_gate": "NONE",
        "quiet_window_authorized": False,
        "producer_execution_authorized": False,
        "archive_writes": False,
        "scheduler_mutation": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def observe(duration: float = 900.0, interval: float = 30.0) -> dict:
    if not math.isfinite(duration) or not 0 <= duration <= MAX_DURATION_SECONDS:
        raise ValueError("DURATION_RANGE_0_TO_900")
    if not math.isfinite(interval) or not 1 <= interval <= 60:
        raise ValueError("INTERVAL_RANGE_1_TO_60")
    start = time.monotonic()
    samples = []
    next_tick = start
    while True:
        samples.append(sample_at())
        # Progress on stderr keeps long owner SSH sessions visibly active;
        # stdout remains one machine-readable JSON document at completion.
        item = samples[-1]
        print(
            f'OBS_PROGRESS count={len(samples)} '
            f'utc={item["utc"]} load1={item["load1"]} '
            f'cpu_psi_avg60={item["cpu_psi_some_avg60_pct"]} '
            f'timer={item["timer"]["fields"].get("ActiveState", "UNKNOWN")} '
            f'service={item["service"]["fields"].get("ActiveState", "UNKNOWN")}',
            file=sys.stderr, flush=True,
        )
        next_tick += interval
        remaining = start + duration - time.monotonic()
        if remaining <= 0 or next_tick > start + duration:
            break
        time.sleep(min(max(0.0, next_tick - time.monotonic()), remaining))
    return {
        "model": MODEL,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "existing_max_load1_unchanged": MAX_LOAD1_UNCHANGED,
        "summary": summarize(samples, duration, interval),
        "samples": samples,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration-seconds", type=float, default=900)
    parser.add_argument("--interval-seconds", type=float, default=30)
    args = parser.parse_args()
    print(json.dumps(observe(args.duration_seconds, args.interval_seconds),
                     indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
