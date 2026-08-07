#!/usr/bin/env python3
from __future__ import annotations

"""Non-destructive state migration from v3.3.32 to v3.3.33."""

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
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    temporary.replace(path)


def backup_existing(path: Path, stamp: str) -> str | None:
    if not path.exists():
        return None
    backup = path.with_name(path.name + f".before_v3333_{stamp}")
    shutil.copy2(path, backup)
    return str(backup)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-package", type=Path, required=True)
    parser.add_argument("--target-package", type=Path, required=True)
    args = parser.parse_args()

    source = args.source_package.resolve()
    target = args.target_package.resolve()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target_state = target / ".screener_state"
    target_state.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {
        "schema_version": "1.0.0",
        "source_version": "3.3.32",
        "target_version": "3.3.33",
        "migrated_at": datetime.now(UTC).isoformat(),
        "source_package": str(source),
        "target_package": str(target),
        "policy": "COPY_AND_ARCHIVE_NO_SOURCE_DELETE",
        "items": [],
    }

    telegram_source = source / ".screener_state" / "telegram_delivery_v3332.json"
    telegram_target = target_state / "telegram_delivery_v3333.json"
    telegram = read_json(telegram_source, {"schema_version": "1.2.0", "delivered": {}})
    if not isinstance(telegram, dict):
        telegram = {"schema_version": "1.2.0", "delivered": {}, "legacy_payload": telegram}
    if not isinstance(telegram.get("delivered"), dict):
        telegram["legacy_delivered_value"] = telegram.get("delivered")
        telegram["delivered"] = {}
    telegram["schema_version"] = "1.2.0"
    telegram["migrated_from"] = str(telegram_source)
    backup = backup_existing(telegram_target, stamp)
    atomic_json(telegram_target, telegram)
    report["items"].append({
        "name": "telegram_delivery",
        "source": str(telegram_source),
        "source_exists": telegram_source.exists(),
        "target": str(telegram_target),
        "target_backup": backup,
        "delivered_count": len(telegram.get("delivered", {})),
        "status": "MIGRATED",
    })

    lifecycle_candidates = [
        source / ".screener_state" / "lifecycle_store_v3332.json",
        source / "lifecycle_store_v3332.json",
    ]
    lifecycle_source = next((item for item in lifecycle_candidates if item.exists()), lifecycle_candidates[0])
    lifecycle_target = target_state / "lifecycle_store_v3333.json"
    lifecycle = read_json(lifecycle_source, {"schema_version": "1.1.0", "active_by_symbol": {}, "plans": {}})
    if not isinstance(lifecycle, dict):
        lifecycle = {"schema_version": "1.1.0", "active_by_symbol": {}, "plans": {}, "legacy_payload": lifecycle}
    lifecycle.setdefault("active_by_symbol", {})
    lifecycle.setdefault("plans", {})
    lifecycle["schema_version"] = "1.1.0"
    lifecycle["migrated_from"] = str(lifecycle_source)
    backup = backup_existing(lifecycle_target, stamp)
    atomic_json(lifecycle_target, lifecycle)
    report["items"].append({
        "name": "lifecycle_store",
        "source": str(lifecycle_source),
        "source_exists": lifecycle_source.exists(),
        "target": str(lifecycle_target),
        "target_backup": backup,
        "plan_count": len(lifecycle.get("plans", {})),
        "status": "MIGRATED",
    })

    persistence_target = target_state / "gainer_persistence_v3333.json"
    if not persistence_target.exists():
        atomic_json(persistence_target, {"schema_version": "1.0.0", "symbols": {}, "created_by_migration": True})
        persistence_status = "INITIALIZED_EMPTY"
    else:
        persistence_status = "PRESERVED_EXISTING"
    report["items"].append({
        "name": "gainer_persistence",
        "target": str(persistence_target),
        "status": persistence_status,
    })

    report["shadow_state_policy"] = (
        "v3.3.33 shadow_acceptance_v3333 starts with ready_state_v3333.json; "
        "v3.3.32 ready_state is intentionally not imported into the new shadow window."
    )
    report_path = target / "migration_v3332_to_v3333_report.json"
    atomic_json(report_path, report)
    print("STATE_MIGRATION_V3332_TO_V3333=PASS")
    print(f"REPORT={report_path}")
    print(f"TELEGRAM_DELIVERED_COUNT={len(telegram.get('delivered', {}))}")
    print(f"LIFECYCLE_PLAN_COUNT={len(lifecycle.get('plans', {}))}")
    print("SOURCE_STATE_DELETED=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
