#!/usr/bin/env python3
"""Read-only M9A/M9E health check. No timers, network, M2 or M7 writes."""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import subprocess

DEFAULT_STATE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1")
BASE = Path("/home/coin_screener_v4_0_0_rc1_1")
W43_PMI_UNSUPPORTED = (
    "SPGLOBAL-US-FLASH-MANUF-PMI-2026-10-23",
    "SPGLOBAL-US-FLASH-SERVICES-PMI-2026-10-23",
)


def _read(path: Path) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 128000:
        return {}
    try:
        item = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return {}
    return item if isinstance(item, dict) else {}


def _timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        point = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    return point.astimezone(UTC) if point.tzinfo and point.utcoffset() is not None else None


def inspect_launcher(*, timer_text: str, service_text: str, launcher_text: str,
                     timer_active: bool, timer_enabled: bool,
                     duplicate_timer_active: bool) -> dict:
    """Config proof does NOT establish ancestry of each completed run."""
    checks = [
        "Unit=spot-v4-unified-bs-v1.service" in timer_text,
        "OnCalendar=*-*-* *:00/5:00" in timer_text,
        "spot_v4_strategy_matrix_shadow_v1.py" in service_text,
        "--app-root /home/coin_screener_v4_0_0_rc1_1" in service_text,
        "def _run_macro_automation_sidecar(" in launcher_text,
        "macro_automation_sidecar = _run_macro_automation_sidecar(args.app_root)" in launcher_text,
        'state_root=app_root / "research" / "spot_v4_weekly_macro_context_v1"' in launcher_text,
    ]
    valid = all(checks)
    if duplicate_timer_active:
        status = "DUPLICATE_TIMER_RISK"
    elif valid and timer_active and timer_enabled:
        status = "CONFIG_VERIFIED_TIMER_ACTIVE"
    elif valid and not timer_active:
        status = "CONFIG_VERIFIED_TIMER_INACTIVE"
    else:
        status = "LAUNCHER_NOT_VERIFIED"
    return {
        "status": status,
        "candidate": "UNIFIED_BS_TIMER_SIDE_CAR" if valid else "UNVERIFIED",
        "config_verified": valid,
        "unified_timer_active": bool(timer_active),
        "unified_timer_enabled": bool(timer_enabled),
        "duplicate_timer_active": bool(duplicate_timer_active),
        "run_id_process_provenance_verified": False,
        "note": "Configured launcher and observed unit state, not per-run process ancestry.",
    }


def _text(path: Path) -> str:
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 80000:
            return ""
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""


def _systemctl(unit: str, command: str) -> bool:
    try:
        check = subprocess.run(["systemctl", command, unit], capture_output=True,
                               text=True, check=False, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return check.returncode == 0 and check.stdout.strip() in {"active", "enabled"}


def inspect_production_launcher() -> dict:
    units = Path("/etc/systemd/system")
    return inspect_launcher(
        timer_text=_text(units / "spot-v4-unified-bs-v1.timer"),
        service_text=_text(units / "spot-v4-unified-bs-v1.service"),
        launcher_text=_text(BASE / "app/scripts/spot_v4_strategy_matrix_shadow_v1.py"),
        timer_active=_systemctl("spot-v4-unified-bs-v1.timer", "is-active"),
        timer_enabled=_systemctl("spot-v4-unified-bs-v1.timer", "is-enabled"),
        duplicate_timer_active=_systemctl("webanalisa-macro-automation.timer", "is-active"),
    )


def evaluate(root: Path, *, now: datetime, freshness_minutes: int = 15,
             launcher: dict | None = None) -> dict:
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("NOW_TIMEZONE_REQUIRED")
    latest = _read(root / "automation/latest_weekly_run.json")
    state = _read(root / "automation/latest_automation_state.json")
    pointer = _read(root / "macro_baseline_active.json")
    finished = _timestamp(latest.get("completed_at"))
    age = (now.astimezone(UTC) - finished).total_seconds() if finished else None
    status = ("HEALTHY_RECORD" if age is not None
              and 0 <= age <= 60 * freshness_minutes else "STALE_OR_MISSING_RECORD")
    if age is not None and age < 0:
        status = "FUTURE_RECORD_INVALID"
    if latest.get("error_class") or latest.get("status") == "ERROR" or state.get("status") == "ERROR":
        status = "ERROR_REPORTED"
    flags = latest.get("feature_flags") or {}
    if (flags.get("SPOT_V4_MACRO_AUTOMATION_ENABLED") is not True
            or flags.get("SPOT_V4_MACRO_EVENT_AUTO") is not True):
        status = "EVENT_AUTO_NOT_ENABLED"
    event = latest.get("event_work") or {}
    unsupported = sorted({str(x) for x in event.get("unsupported_event_ids") or [] if x})
    match = bool(pointer.get("baseline_id") and pointer.get("week_id") == state.get("week_id"))
    if not match and status == "HEALTHY_RECORD":
        status = "BASELINE_STATE_MISMATCH"
    return {
        "schema": "SPOT_V4_M9A_READINESS_AUDIT_V1",
        "as_of_utc": now.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "status": status,
        "latest_run_id": latest.get("run_id"),
        "latest_run_completed_at": latest.get("completed_at"),
        "run_age_minutes": round(age / 60, 1) if age is not None else None,
        "event_work_status": event.get("status"),
        "next_event_id": state.get("next_event_id"),
        "next_due_job_at": state.get("next_due_job_at"),
        "unsupported_event_ids": unsupported,
        "pmis_oct23_need_official_adapter": [
            key for key in W43_PMI_UNSUPPORTED if key in unsupported],
        "baseline_pointer_matches_week": match,
        "source_coverage": "PARTIAL" if unsupported else event.get("source_adapter_coverage", "UNKNOWN"),
        "scheduler_origin": (launcher or {}).get("candidate", "NOT_VERIFIED_BY_THIS_REPORT"),
        "scheduler": launcher or {"status": "NOT_CHECKED", "run_id_process_provenance_verified": False},
        "scheduler_warning": "Fresh state + active timer does not prove each run's process ancestry.",
        "read_only": True,
        "decision_authority": "NONE",
        "ready_effect": "NONE",
        "execution_effect": "NONE",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--max-age-minutes", type=int, default=15)
    parser.add_argument("--inspect-production-launcher", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.max_age_minutes <= 1440:
        parser.error("--max-age-minutes must be 1..1440")
    evidence = inspect_production_launcher() if args.inspect_production_launcher else None
    report = evaluate(args.state_root, now=datetime.now(UTC),
                      freshness_minutes=args.max_age_minutes, launcher=evidence)
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["status"] == "HEALTHY_RECORD" else 2


if __name__ == "__main__":
    raise SystemExit(main())
