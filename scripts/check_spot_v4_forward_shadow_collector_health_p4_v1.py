#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_FORWARD_SHADOW_COLLECTOR_HEALTH_P4_V1"


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _load_json(path: Path) -> Mapping[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, Mapping) else None


def evaluate_health(*, state_dir: Path, now: datetime, max_cycle_age_minutes: float = 6.0) -> dict[str, Any]:
    status_path = state_dir / "collector_status.json"
    cutover_path = state_dir / "CUTOVER_AT"
    lock_path = state_dir / "CUTOVER_LOCK.json"
    status = _load_json(status_path)
    lock = _load_json(lock_path)
    violations: list[str] = []

    if status is None:
        violations.append("COLLECTOR_STATUS_MISSING_OR_INVALID")
        status = {}
    if lock is None:
        violations.append("CUTOVER_LOCK_MISSING_OR_INVALID")
        lock = {}

    try:
        raw_cutover = cutover_path.read_text(encoding="utf-8").strip()
    except OSError:
        raw_cutover = ""
        violations.append("CUTOVER_FILE_MISSING")

    file_cutover = _ts(raw_cutover)
    status_cutover = _ts(status.get("cutover_at"))
    lock_cutover = _ts(lock.get("cutover_at"))
    if file_cutover is None:
        violations.append("CUTOVER_FILE_INVALID")
    if status_cutover is None:
        violations.append("STATUS_CUTOVER_INVALID")
    if lock_cutover is None:
        violations.append("LOCK_CUTOVER_INVALID")
    if file_cutover and status_cutover and file_cutover != status_cutover:
        violations.append("CUTOVER_STATUS_MISMATCH")
    if file_cutover and lock_cutover and file_cutover != lock_cutover:
        violations.append("CUTOVER_LOCK_MISMATCH")
    if lock and lock.get("immutable") is not True:
        violations.append("CUTOVER_LOCK_NOT_IMMUTABLE")

    if status.get("cycle_status") != "PASS":
        violations.append("LAST_CYCLE_NOT_PASS")
    if status.get("read_only") is not True:
        violations.append("READ_ONLY_INVARIANT_FAILED")
    if status.get("execution_effect") != "NONE":
        violations.append("EXECUTION_EFFECT_INVARIANT_FAILED")
    if status.get("production_gate_change") != "NO":
        violations.append("PRODUCTION_GATE_CHANGE_INVARIANT_FAILED")

    cycle_at = _ts(status.get("cycle_at"))
    cycle_age_minutes = None
    if cycle_at is None:
        violations.append("CYCLE_AT_INVALID")
    else:
        cycle_age_minutes = max(0.0, (now - cycle_at).total_seconds() / 60.0)
        if cycle_age_minutes > max(0.1, float(max_cycle_age_minutes)):
            violations.append("COLLECTOR_CYCLE_STALE")

    freeze = status.get("freeze") if isinstance(status.get("freeze"), Mapping) else {}
    settle = status.get("settle") if isinstance(status.get("settle"), Mapping) else {}
    freeze_rejected = int(freeze.get("freeze_rejected_count") or 0)
    settlement_errors = int(settle.get("settlement_error_count") or 0)
    if freeze_rejected != 0:
        violations.append("FREEZE_REJECTED_NONZERO")
    if settlement_errors != 0:
        violations.append("SETTLEMENT_ERROR_NONZERO")

    return {
        "model": MODEL,
        "health": "PASS" if not violations else "FAIL",
        "state_dir": str(state_dir),
        "cycle_at": status.get("cycle_at"),
        "cycle_age_minutes": round(cycle_age_minutes, 6) if cycle_age_minutes is not None else None,
        "cutover_at": file_cutover.isoformat() if file_cutover else None,
        "freeze_rejected_count": freeze_rejected,
        "settlement_error_count": settlement_errors,
        "finalized_scored_snapshot_count": ((status.get("cohort") or {}).get("finalized_scored_snapshot_count", 0) if isinstance(status.get("cohort"), Mapping) else 0),
        "violations": violations,
        "production_gate_change": "NO",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify recurring SPOT V4 P4 collector health")
    parser.add_argument("--state-dir", default="/home/coin_screener_v3_3_35_package/research/spot_v4_forward_shadow_p4_v2")
    parser.add_argument("--max-cycle-age-minutes", type=float, default=6.0)
    args = parser.parse_args()
    report = evaluate_health(
        state_dir=Path(args.state_dir),
        now=datetime.now(UTC),
        max_cycle_age_minutes=max(0.1, args.max_cycle_age_minutes),
    )
    print(MODEL)
    print(f"HEALTH={report['health']}")
    print(f"CYCLE_AT={report['cycle_at']}")
    print(f"CYCLE_AGE_MINUTES={report['cycle_age_minutes']}")
    print(f"CUTOVER_AT={report['cutover_at']}")
    print(f"FREEZE_REJECTED_COUNT={report['freeze_rejected_count']}")
    print(f"SETTLEMENT_ERROR_COUNT={report['settlement_error_count']}")
    print(f"FINALIZED_SCORED_SNAPSHOT_COUNT={report['finalized_scored_snapshot_count']}")
    print("VIOLATIONS=" + json.dumps(report["violations"], sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")
    return 0 if report["health"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
