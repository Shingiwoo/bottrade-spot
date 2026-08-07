#!/usr/bin/env python3
from __future__ import annotations

"""Non-destructive state migration from v3.3.33 to v3.3.34.

Telegram delivery evidence is preserved. Lifecycle state is archived but not
imported because v3.3.33 could claim READY plans from non-trading/stale markets
(e.g. LOKAUSDT). Gainer persistence is copied as advisory history; active
universe filtering in v3.3.34 prevents inactive symbols from promotion.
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
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def backup_existing(path: Path, stamp: str) -> str | None:
    if not path.exists():
        return None
    backup = path.with_name(path.name + f".before_v3334_{stamp}")
    shutil.copy2(path, backup)
    return str(backup)


def archive_source(path: Path, target_state: Path, stamp: str) -> str | None:
    if not path.exists():
        return None
    archive = target_state / "imported_history" / f"{path.name}.from_v3333_{stamp}"
    archive.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, archive)
    return str(archive)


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
        "source_version": "3.3.33",
        "target_version": "3.3.34",
        "migrated_at": datetime.now(UTC).isoformat(),
        "source_package": str(source),
        "target_package": str(target),
        "policy": "COPY_TELEGRAM_ARCHIVE_LIFECYCLE_RESET_ACTIVE_STATE",
        "source_state_deleted": False,
        "items": [],
    }

    telegram_source = source / ".screener_state" / "telegram_delivery_v3333.json"
    telegram_target = target_state / "telegram_delivery_v3334.json"
    telegram = read_json(telegram_source, {"schema_version": "1.2.0", "delivered": {}})
    if not isinstance(telegram, dict):
        telegram = {"schema_version": "1.2.0", "delivered": {}, "legacy_payload": telegram}
    if not isinstance(telegram.get("delivered"), dict):
        telegram["legacy_delivered_value"] = telegram.get("delivered")
        telegram["delivered"] = {}
    telegram["schema_version"] = "1.2.0"
    telegram["migrated_from"] = str(telegram_source)
    telegram["migration_note"] = "v3.3.33 evidence retained; v3.3.34 active-market gate is authoritative"
    backup = backup_existing(telegram_target, stamp)
    atomic_json(telegram_target, telegram)
    report["items"].append({
        "name": "telegram_delivery",
        "source": str(telegram_source),
        "source_exists": telegram_source.exists(),
        "target": str(telegram_target),
        "target_backup": backup,
        "delivered_count": len(telegram.get("delivered", {})),
        "status": "MIGRATED_EVIDENCE_PRESERVED",
    })

    lifecycle_source = source / ".screener_state" / "lifecycle_store_v3333.json"
    lifecycle_archive = archive_source(lifecycle_source, target_state, stamp)
    lifecycle_target = target_state / "lifecycle_store_v3334.json"
    source_lifecycle = read_json(lifecycle_source, {"active_by_symbol": {}, "plans": {}})
    source_plan_count = len(source_lifecycle.get("plans", {})) if isinstance(source_lifecycle, dict) else 0
    source_active_count = len(source_lifecycle.get("active_by_symbol", {})) if isinstance(source_lifecycle, dict) else 0
    lifecycle = {
        "schema_version": "1.1.0",
        "active_by_symbol": {},
        "plans": {},
        "initialized_at": datetime.now(UTC).isoformat(),
        "reset_policy": "MARKET_GUARD_CONTRACT_RESET",
        "source_archive": lifecycle_archive,
    }
    backup = backup_existing(lifecycle_target, stamp)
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

    persistence_source = source / ".screener_state" / "gainer_persistence_v3333.json"
    persistence_target = target_state / "gainer_persistence_v3334.json"
    persistence = read_json(persistence_source, {"schema_version": "1.0.0", "symbols": {}})
    if not isinstance(persistence, dict):
        persistence = {"schema_version": "1.0.0", "symbols": {}, "legacy_payload": persistence}
    persistence.setdefault("symbols", {})
    persistence["migrated_from"] = str(persistence_source)
    persistence["advisory_only"] = True
    backup = backup_existing(persistence_target, stamp)
    atomic_json(persistence_target, persistence)
    report["items"].append({
        "name": "gainer_persistence",
        "source": str(persistence_source),
        "source_exists": persistence_source.exists(),
        "target": str(persistence_target),
        "target_backup": backup,
        "symbol_count": len(persistence.get("symbols", {})),
        "status": "MIGRATED_ADVISORY_ONLY",
    })

    report["shadow_state_policy"] = (
        "v3.3.34 shadow_acceptance_v3334 starts with a new ready_state_v3334.json; "
        "v3.3.33 shadow READY state is intentionally not imported."
    )
    report_path = target / "migration_v3333_to_v3334_report.json"
    atomic_json(report_path, report)

    print("STATE_MIGRATION_V3333_TO_V3334=PASS")
    print(f"REPORT={report_path}")
    print(f"TELEGRAM_DELIVERED_COUNT={len(telegram.get('delivered', {}))}")
    print(f"SOURCE_LIFECYCLE_PLAN_COUNT={source_plan_count}")
    print("LIFECYCLE_PLAN_COUNT=0")
    print("LIFECYCLE_ACTIVE_IMPORTED=0")
    print("SOURCE_STATE_DELETED=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
