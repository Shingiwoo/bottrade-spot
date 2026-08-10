#!/usr/bin/env python3
from __future__ import annotations

"""Recurring P4 forward collector.

Designed to be invoked by cron/systemd at a cadence shorter than the READY-file
freshness window.  The collector freezes canonical READY observations every
cycle, while market-data settlement is rate-limited independently.

Research only.  It never mutates scanner, executor, Telegram, or acceptance
state.  Its writable scope is the selected P4 state directory.
"""

import argparse
from datetime import UTC, datetime, timedelta
import fcntl
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) in sys.path:
    sys.path.remove(str(GIT_ROOT))
sys.path.insert(0, str(GIT_ROOT))

MODEL = "SPOT_V4_FORWARD_SHADOW_COLLECTOR_P4_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"


def _load_script(filename: str, module_name: str):
    path = Path(__file__).resolve().with_name(filename)
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"SCRIPT_LOAD_FAILED:{filename}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ADAPTER = _load_script(
    "spot_v4_ready_feed_adapter_p4_v1.py",
    "spot_v4_ready_feed_adapter_p4_v1_dep_collector",
)
HARNESS = _load_script(
    "spot_v4_forward_shadow_harness_p4_v2.py",
    "spot_v4_forward_shadow_harness_p4_v2_dep_collector",
)


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    temp.replace(path)


def _load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _read_cutover(cutover_file: Path) -> datetime:
    try:
        raw = cutover_file.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise RuntimeError(f"CUTOVER_FILE_REQUIRED:{cutover_file}") from exc
    cutover = _ts(raw)
    if cutover is None:
        raise RuntimeError(f"CUTOVER_FILE_INVALID:{cutover_file}")
    return cutover


def _lock_cutover(state_dir: Path, cutover: datetime, *, observed_at: datetime) -> dict[str, Any]:
    lock_path = state_dir / "CUTOVER_LOCK.json"
    normalized = cutover.isoformat()
    existing = _load_json(lock_path, None)
    if existing is None:
        payload = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "cutover_at": normalized,
            "locked_at": observed_at.isoformat(),
            "immutable": True,
        }
        _atomic_json(lock_path, payload)
        return payload
    if not isinstance(existing, Mapping):
        raise RuntimeError("CUTOVER_LOCK_INVALID")
    locked = _ts(existing.get("cutover_at"))
    if locked is None:
        raise RuntimeError("CUTOVER_LOCK_TIMESTAMP_INVALID")
    if locked != cutover:
        raise RuntimeError(
            "CUTOVER_IMMUTABILITY_VIOLATION:"
            f"locked={locked.isoformat()}:requested={normalized}"
        )
    return dict(existing)


def _settlement_due(
    *,
    previous_status: Mapping[str, Any] | None,
    observed_at: datetime,
    interval_minutes: float,
    newly_frozen: int,
) -> tuple[bool, str]:
    if newly_frozen > 0:
        return True, "NEW_FROZEN_SNAPSHOT"
    if not previous_status:
        return True, "NO_PREVIOUS_COLLECTOR_STATUS"
    prior = _ts(previous_status.get("last_settlement_attempt_at"))
    if prior is None:
        return True, "NO_PREVIOUS_SETTLEMENT_TIMESTAMP"
    due_at = prior + timedelta(minutes=max(1.0, float(interval_minutes)))
    if observed_at >= due_at:
        return True, "SETTLEMENT_INTERVAL_ELAPSED"
    return False, "SETTLEMENT_INTERVAL_NOT_DUE"


def run_cycle(
    *,
    target: Path,
    shadow_root: Path,
    state_dir: Path,
    cutover_file: Path,
    observed_at: datetime | None = None,
    max_ready_file_age_minutes: float = 5.0,
    max_ready_age_minutes: float = 10.0,
    settlement_interval_minutes: float = 15.0,
    horizon_hours: float = 168.0,
    tp1_fraction: float = 0.50,
    fee_rate: float = 0.001,
    extension_cap_pct: float = 150.0,
) -> tuple[int, dict[str, Any]]:
    state_dir.mkdir(parents=True, exist_ok=True)
    now = observed_at or datetime.now(UTC)
    status_path = state_dir / "collector_status.json"
    feed_path = state_dir / "ready_feed.json"
    adapter_summary_path = state_dir / "adapter_summary.json"
    latest_summary_path = state_dir / "latest_summary.json"

    cutover = _read_cutover(cutover_file)
    cutover_lock = _lock_cutover(state_dir, cutover, observed_at=now)
    if not shadow_root.is_dir():
        raise RuntimeError(f"SHADOW_ROOT_NOT_FOUND:{shadow_root}")
    if not target.is_dir():
        raise RuntimeError(f"TARGET_NOT_FOUND:{target}")

    previous_status = _load_json(status_path, {})
    if not isinstance(previous_status, Mapping):
        previous_status = {}

    adapter_report = ADAPTER.build_feed(
        shadow_root=shadow_root,
        cutover_at=cutover,
        observed_at=now,
        max_ready_file_age_minutes=max(0.0, float(max_ready_file_age_minutes)),
        max_ready_age_minutes=max(0.0, float(max_ready_age_minutes)),
    )
    _atomic_json(feed_path, adapter_report.get("rows") or [])
    _atomic_json(adapter_summary_path, adapter_report)

    freeze_result = HARNESS.v1.freeze_feed(
        feed_path=feed_path,
        state_dir=state_dir,
        tp1_fraction=tp1_fraction,
        fee_rate=fee_rate,
        extension_cap_pct=extension_cap_pct,
    )

    newly_frozen = int(freeze_result.get("frozen_created_count") or 0)
    due, due_reason = _settlement_due(
        previous_status=previous_status,
        observed_at=now,
        interval_minutes=settlement_interval_minutes,
        newly_frozen=newly_frozen,
    )

    settle_result: dict[str, Any]
    settlement_attempt_at: str | None = None
    if due:
        settle_result = HARNESS.settle_all_v2(
            target=target,
            state_dir=state_dir,
            as_of=now,
            horizon_hours=max(1.0, float(horizon_hours)),
        )
        settlement_attempt_at = now.isoformat()
    else:
        settle_result = {
            "settlement_deferred": True,
            "settlement_due_reason": due_reason,
            "settlement_written_count": 0,
            "settlement_skipped_finalized_count": 0,
            "settlement_error_count": 0,
            "errors": [],
        }

    summary = HARNESS.v1.compact_summary(
        state_dir=state_dir,
        freeze_result=freeze_result,
        settle_result=settle_result,
    )
    _atomic_json(latest_summary_path, summary)

    freeze_rejected = int(freeze_result.get("freeze_rejected_count") or 0)
    settlement_errors = int(settle_result.get("settlement_error_count") or 0)
    cycle_ok = freeze_rejected == 0 and settlement_errors == 0
    last_settlement_attempt_at = (
        settlement_attempt_at
        or str(previous_status.get("last_settlement_attempt_at") or "")
        or None
    )

    status = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "cycle_status": "PASS" if cycle_ok else "ERROR",
        "cycle_at": now.isoformat(),
        "cutover_at": cutover.isoformat(),
        "cutover_locked_at": cutover_lock.get("locked_at"),
        "max_ready_file_age_minutes": float(max_ready_file_age_minutes),
        "max_ready_age_minutes": float(max_ready_age_minutes),
        "settlement_interval_minutes": float(settlement_interval_minutes),
        "settlement_due": due,
        "settlement_due_reason": due_reason,
        "last_settlement_attempt_at": last_settlement_attempt_at,
        "adapter": {
            "ready_file_count": adapter_report.get("ready_file_count", 0),
            "eligible_ready_file_count": adapter_report.get("eligible_ready_file_count", 0),
            "scanned_record_count": adapter_report.get("scanned_record_count", 0),
            "canonical_forward_ready_count": adapter_report.get("canonical_forward_ready_count", 0),
            "rejected_reason_counts": adapter_report.get("rejected_reason_counts") or {},
        },
        "freeze": freeze_result,
        "settle": settle_result,
        "cohort": summary.get("cohort") or {},
        "paths": {
            "state_dir": str(state_dir),
            "feed": str(feed_path),
            "adapter_summary": str(adapter_summary_path),
            "latest_summary": str(latest_summary_path),
            "status": str(status_path),
        },
        "production_gate_change": "NO",
    }
    _atomic_json(status_path, status)
    return (0 if cycle_ok else 2), status


def _print_status(status: Mapping[str, Any]) -> None:
    adapter = status.get("adapter") if isinstance(status.get("adapter"), Mapping) else {}
    freeze = status.get("freeze") if isinstance(status.get("freeze"), Mapping) else {}
    settle = status.get("settle") if isinstance(status.get("settle"), Mapping) else {}
    cohort = status.get("cohort") if isinstance(status.get("cohort"), Mapping) else {}
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("V4_CODE_SOURCE=GIT_CHECKOUT")
    print(f"CYCLE_STATUS={status.get('cycle_status')}")
    print(f"CYCLE_AT={status.get('cycle_at')}")
    print(f"CUTOVER_AT={status.get('cutover_at')}")
    print(f"SETTLEMENT_DUE={str(bool(status.get('settlement_due'))).upper()}")
    print(f"SETTLEMENT_DUE_REASON={status.get('settlement_due_reason')}")
    print(f"READY_FILE_COUNT={adapter.get('ready_file_count', 0)}")
    print(f"ELIGIBLE_READY_FILE_COUNT={adapter.get('eligible_ready_file_count', 0)}")
    print(f"CANONICAL_FORWARD_READY_COUNT={adapter.get('canonical_forward_ready_count', 0)}")
    print("ADAPTER_REJECTED_REASON_COUNTS=" + json.dumps(adapter.get("rejected_reason_counts") or {}, sort_keys=True))
    print(f"FREEZE_CREATED_COUNT={freeze.get('frozen_created_count', 0)}")
    print(f"FREEZE_DUPLICATE_COUNT={freeze.get('frozen_duplicate_count', 0)}")
    print(f"FREEZE_REJECTED_COUNT={freeze.get('freeze_rejected_count', 0)}")
    print(f"SETTLEMENT_WRITTEN_COUNT={settle.get('settlement_written_count', 0)}")
    print(f"SETTLEMENT_ERROR_COUNT={settle.get('settlement_error_count', 0)}")
    print(f"FINALIZED_SCORED_SNAPSHOT_COUNT={cohort.get('finalized_scored_snapshot_count', 0)}")
    print("FORWARD_DECISION=" + str(cohort.get("decision") or ""))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Recurring SPOT V4 P4 forward collector")
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--shadow-root", default="/home/coin_screener_v3_3_35_package/shadow_acceptance_v3335")
    parser.add_argument("--state-dir", default="/home/coin_screener_v3_3_35_package/research/spot_v4_forward_shadow_p4_v2")
    parser.add_argument("--cutover-file", default="")
    parser.add_argument("--max-ready-file-age-minutes", type=float, default=5.0)
    parser.add_argument("--max-ready-age-minutes", type=float, default=10.0)
    parser.add_argument("--settlement-interval-minutes", type=float, default=15.0)
    parser.add_argument("--horizon-hours", type=float, default=168.0)
    parser.add_argument("--tp1-fraction", type=float, default=0.50)
    parser.add_argument("--fee-rate", type=float, default=0.001)
    parser.add_argument("--extension-cap-pct", type=float, default=150.0)
    args = parser.parse_args()

    state_dir = Path(args.state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    cutover_file = Path(args.cutover_file) if args.cutover_file else state_dir / "CUTOVER_AT"
    lock_path = state_dir / "collector.lock"

    with lock_path.open("a+", encoding="utf-8") as lock_handle:
        try:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(MODEL)
            print("COLLECTOR_LOCK=BUSY_SKIP")
            print("PRODUCTION_GATE_CHANGE=NO")
            return 0

        try:
            rc, status = run_cycle(
                target=Path(args.target),
                shadow_root=Path(args.shadow_root),
                state_dir=state_dir,
                cutover_file=cutover_file,
                observed_at=datetime.now(UTC),
                max_ready_file_age_minutes=args.max_ready_file_age_minutes,
                max_ready_age_minutes=args.max_ready_age_minutes,
                settlement_interval_minutes=args.settlement_interval_minutes,
                horizon_hours=args.horizon_hours,
                tp1_fraction=args.tp1_fraction,
                fee_rate=args.fee_rate,
                extension_cap_pct=args.extension_cap_pct,
            )
        except Exception as exc:
            failure = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "read_only": True,
                "execution_effect": EXECUTION_EFFECT,
                "cycle_status": "FATAL",
                "cycle_at": datetime.now(UTC).isoformat(),
                "error": f"{type(exc).__name__}:{exc}",
                "production_gate_change": "NO",
            }
            _atomic_json(state_dir / "collector_status.json", failure)
            print(MODEL)
            print("CYCLE_STATUS=FATAL")
            print(f"ERROR={failure['error']}")
            print("PRODUCTION_GATE_CHANGE=NO")
            return 2

        _print_status(status)
        return rc


if __name__ == "__main__":
    raise SystemExit(main())
