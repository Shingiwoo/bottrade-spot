#!/usr/bin/env python3
from __future__ import annotations

"""Migrate v3.3.31 lifecycle state into v3.3.32.

Ready/lifecycle state is merged. Historical run streams and Telegram
fingerprints are archived but deliberately not merged because v3.3.32 adds a
new pre-pump lane and an auditable material-state delivery schema.
"""

import argparse
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return default


def atomic_write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, ensure_ascii=False, sort_keys=True)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def merge_lifecycle(source: dict[str, Any], target: dict[str, Any]) -> dict[str, Any]:
    source_plans = source.get("plans") if isinstance(source.get("plans"), dict) else {}
    target_plans = target.get("plans") if isinstance(target.get("plans"), dict) else {}
    source_active = source.get("active_by_symbol") if isinstance(source.get("active_by_symbol"), dict) else {}
    target_active = target.get("active_by_symbol") if isinstance(target.get("active_by_symbol"), dict) else {}
    plans = dict(source_plans)
    plans.update(target_plans)
    active = dict(source_active)
    active.update(target_active)
    return {
        "schema_version": "1.0.0",
        "migrated_from": "3.3.31",
        "target_version": "3.3.32",
        "plans": plans,
        "active_by_symbol": active,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source-package",
        type=Path,
        default=Path("/home/coin_screener_v3_3_31_package"),
    )
    parser.add_argument(
        "--target-package",
        type=Path,
        default=Path(__file__).resolve().parents[1],
    )
    args = parser.parse_args()

    source_package = args.source_package.resolve()
    target_package = args.target_package.resolve()
    source_shadow = source_package / "shadow_acceptance_v3331"
    target_shadow = target_package / "shadow_acceptance_v3332"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    archive_root = target_package / "imported_history"
    archive = archive_root / f"shadow_acceptance_v3331_{stamp}"

    if not source_shadow.is_dir():
        raise SystemExit(f"SOURCE_SHADOW_NOT_FOUND={source_shadow}")
    source_ready_path = source_shadow / "ready_state.json"
    if not source_ready_path.is_file():
        raise SystemExit(f"SOURCE_READY_STATE_NOT_FOUND={source_ready_path}")

    archive_root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source_shadow, archive)
    target_shadow.mkdir(parents=True, exist_ok=True)

    for name in ("ready_state.json", "lifecycle_store_v3332.json"):
        path = target_shadow / name
        if path.exists():
            shutil.copy2(path, path.with_name(path.name + f".bak_{stamp}"))

    source_ready = read_json(source_ready_path, {})
    target_ready = read_json(target_shadow / "ready_state.json", {})
    if not isinstance(source_ready, dict) or not isinstance(target_ready, dict):
        raise SystemExit("READY_STATE_SCHEMA_INVALID")

    merged_ready: dict[str, Any] = {}
    for key, state in source_ready.items():
        if not isinstance(state, dict):
            continue
        migrated = dict(state)
        migrated.setdefault("source_screener_version", "3.3.31")
        migrated.setdefault("imported_into_version", "3.3.32")
        migrated.setdefault("imported_at", stamp)
        merged_ready[str(key)] = migrated
    merged_ready.update(target_ready)
    atomic_write(target_shadow / "ready_state.json", merged_ready)

    source_shadow_lifecycle = read_json(source_shadow / "lifecycle_store_v3331.json", {})
    target_shadow_lifecycle = read_json(target_shadow / "lifecycle_store_v3332.json", {})
    merged_shadow_lifecycle = merge_lifecycle(
        source_shadow_lifecycle if isinstance(source_shadow_lifecycle, dict) else {},
        target_shadow_lifecycle if isinstance(target_shadow_lifecycle, dict) else {},
    )
    merged_shadow_lifecycle["migrated_at"] = stamp
    atomic_write(target_shadow / "lifecycle_store_v3332.json", merged_shadow_lifecycle)

    source_prod_path = source_package / ".screener_state" / "lifecycle_store_v3331.json"
    target_prod_path = target_package / ".screener_state" / "lifecycle_store_v3332.json"
    source_prod = read_json(source_prod_path, {})
    target_prod = read_json(target_prod_path, {})
    production_migrated = isinstance(source_prod, dict) and bool(source_prod)
    if production_migrated:
        merged_prod = merge_lifecycle(
            source_prod,
            target_prod if isinstance(target_prod, dict) else {},
        )
        merged_prod["migrated_at"] = stamp
        atomic_write(target_prod_path, merged_prod)

    source_summary = source_shadow / "shadow_summary_v3331.json"
    if source_summary.exists():
        shutil.copy2(source_summary, target_shadow / "imported_shadow_summary_v3331.json")

    source_telegram = source_package / ".screener_state" / "telegram_delivery_v3331.json"
    if source_telegram.is_file():
        telegram_archive = archive_root / "telegram_delivery"
        telegram_archive.mkdir(parents=True, exist_ok=True)
        shutil.copy2(
            source_telegram,
            telegram_archive / f"telegram_delivery_v3331_{stamp}.json",
        )

    metadata = target_shadow / "IMPORT_V3331_METADATA.txt"
    metadata.write_text(
        "\n".join(
            [
                "SOURCE_VERSION=3.3.31",
                "TARGET_VERSION=3.3.32",
                f"IMPORTED_AT_UTC={stamp}",
                f"SOURCE_PATH={source_shadow}",
                f"SOURCE_ARCHIVE={archive}",
                "RUNS_JSONL_MERGED=NO",
                "REASON=v3.3.31 runs predate PRE_PUMP_STRUCTURE_ARMED promotion",
                "TELEGRAM_DELIVERY_STORE_MERGED=NO",
                "REASON_TELEGRAM=v3.3.32 uses auditable material-state schema 1.1",
                "",
            ]
        ),
        encoding="utf-8",
    )

    summary = {
        "migration_status": "PASS",
        "source_ready_states": len(source_ready),
        "existing_target_ready_states": len(target_ready),
        "merged_ready_states": len(merged_ready),
        "merged_shadow_lifecycle_plans": len(merged_shadow_lifecycle.get("plans", {})),
        "merged_shadow_active_symbols": len(merged_shadow_lifecycle.get("active_by_symbol", {})),
        "production_lifecycle_migrated": production_migrated,
        "source_archive": str(archive),
        "target_shadow": str(target_shadow),
        "runs_jsonl_merged": False,
        "telegram_delivery_store_merged": False,
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
