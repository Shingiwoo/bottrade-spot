#!/usr/bin/env python3
from __future__ import annotations

"""Non-destructive state migration from Coin Screener v3.3.34 to v3.3.35.

Telegram delivery evidence and advisory gainer history are merged.  Lifecycle
plans are archived but intentionally not activated because v3.3.35 changes the
READY contract (premium two-stage retest and null-room fail-closed).  The source
package and every source state file remain untouched.
"""

import argparse
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temp.replace(path)


def backup_existing(path: Path, stamp: str) -> str | None:
    if not path.exists():
        return None
    backup = path.with_name(path.name + f".before_v3335_{stamp}")
    shutil.copy2(path, backup)
    return str(backup)


def archive_source(path: Path, target_state: Path, stamp: str) -> str | None:
    if not path.exists():
        return None
    archive = target_state / "imported_history" / f"{path.name}.from_v3334_{stamp}"
    archive.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, archive)
    return str(archive)


def as_dict(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-package", type=Path, required=True)
    parser.add_argument("--target-package", type=Path, required=True)
    args = parser.parse_args()

    source = args.source_package.resolve()
    target = args.target_package.resolve()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    now = datetime.now(UTC).isoformat()
    target_state = target / ".screener_state"
    target_state.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {
        "schema_version": "1.0.0",
        "source_version": "3.3.34",
        "target_version": "3.3.35",
        "migrated_at": now,
        "source_package": str(source),
        "target_package": str(target),
        "policy": "MERGE_TELEGRAM_COPY_ADVISORY_ARCHIVE_LIFECYCLE_RESET_READY",
        "source_state_deleted": False,
        "items": [],
    }

    # Telegram: merge source and any existing target. Target wins only for an
    # identical fingerprint, preserving the most recent local delivery record.
    telegram_source = source / ".screener_state" / "telegram_delivery_v3334.json"
    telegram_target = target_state / "telegram_delivery_v3335.json"
    source_telegram = as_dict(read_json(telegram_source, {}))
    target_telegram = as_dict(read_json(telegram_target, {}))
    source_delivered = as_dict(source_telegram.get("delivered"))
    target_delivered = as_dict(target_telegram.get("delivered"))
    delivered = {**source_delivered, **target_delivered}
    telegram = {
        **source_telegram,
        **target_telegram,
        "schema_version": "1.2.0",
        "delivered": delivered,
        "migrated_from": str(telegram_source),
        "migrated_at": now,
        "migration_note": (
            "v3.3.34 delivery evidence retained; v3.3.35 READY fingerprints "
            "remain generation-sensitive and WATCH fingerprints remain material-state based"
        ),
    }
    backup = backup_existing(telegram_target, stamp)
    atomic_json(telegram_target, telegram)
    report["items"].append({
        "name": "telegram_delivery",
        "source": str(telegram_source),
        "source_exists": telegram_source.exists(),
        "target": str(telegram_target),
        "target_backup": backup,
        "source_delivered_count": len(source_delivered),
        "target_delivered_before_count": len(target_delivered),
        "delivered_count": len(delivered),
        "status": "MERGED_EVIDENCE_PRESERVED",
    })

    # Lifecycle: archive source evidence, but activate no old plan because the
    # promotion/readiness contract changed materially.
    lifecycle_source = source / ".screener_state" / "lifecycle_store_v3334.json"
    lifecycle_archive = archive_source(lifecycle_source, target_state, stamp)
    source_lifecycle = as_dict(read_json(lifecycle_source, {}))
    source_plan_count = len(as_dict(source_lifecycle.get("plans")))
    source_active_count = len(as_dict(source_lifecycle.get("active_by_symbol")))
    lifecycle_target = target_state / "lifecycle_store_v3335.json"
    backup = backup_existing(lifecycle_target, stamp)
    lifecycle = {
        "schema_version": "1.1.0",
        "active_by_symbol": {},
        "plans": {},
        "initialized_at": now,
        "reset_policy": "V3335_READY_CONTRACT_CUTOVER",
        "source_archive": lifecycle_archive,
        "source_plan_count": source_plan_count,
        "source_active_count": source_active_count,
    }
    atomic_json(lifecycle_target, lifecycle)
    report["items"].append({
        "name": "lifecycle_store",
        "source": str(lifecycle_source),
        "source_exists": lifecycle_source.exists(),
        "source_archive": lifecycle_archive,
        "source_plan_count": source_plan_count,
        "source_active_count": source_active_count,
        "target": str(lifecycle_target),
        "target_backup": backup,
        "imported_plan_count": 0,
        "imported_active_count": 0,
        "status": "ARCHIVED_AND_RESET",
    })

    # Gainer persistence is advisory, so preserving inter-scan history improves
    # leader-rotation acceleration without authorizing READY by itself.
    persistence_source = source / ".screener_state" / "gainer_persistence_v3334.json"
    persistence_target = target_state / "gainer_persistence_v3335.json"
    source_persistence = as_dict(read_json(persistence_source, {}))
    target_persistence = as_dict(read_json(persistence_target, {}))
    symbols = {
        **as_dict(source_persistence.get("symbols")),
        **as_dict(target_persistence.get("symbols")),
    }
    persistence = {
        **source_persistence,
        **target_persistence,
        "schema_version": "1.0.0",
        "symbols": symbols,
        "migrated_from": str(persistence_source),
        "migrated_at": now,
        "advisory_only": True,
    }
    backup = backup_existing(persistence_target, stamp)
    atomic_json(persistence_target, persistence)
    report["items"].append({
        "name": "gainer_persistence",
        "source": str(persistence_source),
        "source_exists": persistence_source.exists(),
        "target": str(persistence_target),
        "target_backup": backup,
        "symbol_count": len(symbols),
        "status": "MERGED_ADVISORY_ONLY",
    })

    # Forward tracker begins with a clean denominator at the v3.3.35 cutover.
    # Importing old candidates would create false first-discovery timestamps.
    forward_target = target_state / "forward_high_mover_v3335.json"
    backup = backup_existing(forward_target, stamp)
    forward = {
        "schema_version": "1.0.0",
        "tracker_version": "FORWARD_HIGH_MOVER_TRACKER_V3335",
        "initialized_at": now,
        "updated_at": now,
        "model": "FORWARD_HIGH_MOVER_AUDIT_V3335",
        "active": {},
        "summary": {
            "registered": 0,
            "resolved": 0,
            "threshold_hits": {"4": 0, "8": 0, "12": 0, "20": 0},
            "classifications": {},
        },
        "cutover_policy": "NEW_DENOMINATOR_NO_HISTORICAL_IMPORT",
    }
    atomic_json(forward_target, forward)
    report["items"].append({
        "name": "forward_high_mover_tracker",
        "target": str(forward_target),
        "target_backup": backup,
        "status": "INITIALIZED_CLEAN_DENOMINATOR",
    })

    report["shadow_state_policy"] = (
        "v3.3.35 shadow_acceptance_v3335 starts with new ready_state_v3335.json "
        "and compact runs.jsonl; v3.3.34 READY state is not imported."
    )
    report_path = target / "migration_v3334_to_v3335_report.json"
    atomic_json(report_path, report)

    print("STATE_MIGRATION_V3334_TO_V3335=PASS")
    print(f"REPORT={report_path}")
    print(f"TELEGRAM_DELIVERED_COUNT={len(delivered)}")
    print(f"SOURCE_LIFECYCLE_PLAN_COUNT={source_plan_count}")
    print("LIFECYCLE_PLAN_COUNT=0")
    print("LIFECYCLE_ACTIVE_IMPORTED=0")
    print("FORWARD_TRACKER_INITIALIZED=YES")
    print("SOURCE_STATE_DELETED=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
