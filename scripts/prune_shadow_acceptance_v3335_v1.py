#!/usr/bin/env python3
from __future__ import annotations

"""Fail-closed compaction/prune for the completed v3.3.35 168h acceptance.

Default mode is dry-run.  --execute is destructive, but only after validating
that all live consumers have cut over to the continuous forward producer and
that the completed acceptance evidence is internally consistent.
"""

import argparse
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V3335_ACCEPTANCE_PRUNE_V1"
SCHEMA_VERSION = "1.0.0"
EXPECTED_FINAL_MODEL = "SPOT_V3335_FINAL_ACCEPTANCE_AUDIT_V1"
EXPECTED_PRODUCER_MODEL = "SPOT_FORWARD_READY_PRODUCER_V3335_V1"


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"JSON_READ_FAILED:{path}:{type(exc).__name__}") from exc


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8", errors="strict") as handle:
            for lineno, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise RuntimeError(f"JSONL_INVALID:{path}:{lineno}") from exc
                if not isinstance(row, dict):
                    raise RuntimeError(f"JSONL_ROW_NOT_OBJECT:{path}:{lineno}")
                rows.append(row)
    except OSError as exc:
        raise RuntimeError(f"JSONL_READ_FAILED:{path}:{type(exc).__name__}") from exc
    return rows


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n", encoding="utf-8")
    os.replace(temp, path)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _tree_bytes(path: Path) -> int:
    if path.is_symlink():
        return 0
    try:
        if path.is_file():
            return path.stat().st_size
    except OSError:
        return 0
    total = 0
    if not path.is_dir():
        return total
    for base, dirs, files in os.walk(path, followlinks=False):
        base_path = Path(base)
        dirs[:] = [name for name in dirs if not (base_path / name).is_symlink()]
        for name in files:
            item = base_path / name
            if item.is_symlink():
                continue
            try:
                if item.is_file():
                    total += item.stat().st_size
            except OSError:
                continue
    return total


def _iso(value: Any) -> datetime:
    text = str(value or "").strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError as exc:
        raise RuntimeError(f"TIMESTAMP_INVALID:{value}") from exc
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _ready_count(run_dir: Path) -> int:
    path = run_dir / "hasil_ready_signal_v3_3.json"
    if not path.exists():
        return 0
    if path.is_symlink() or not path.is_file():
        raise RuntimeError(f"READY_FILE_UNSAFE:{path}")
    payload = _load_json(path)
    if not isinstance(payload, list):
        raise RuntimeError(f"READY_FILE_ROOT_NOT_LIST:{path}")
    return len(payload)


def _run_name_from_row(row: Mapping[str, Any], root: Path) -> str:
    raw = str(row.get("output_dir") or "").strip()
    if not raw:
        raise RuntimeError("RUN_OUTPUT_DIR_REQUIRED")
    path = Path(raw)
    name = path.name
    if not name.startswith("run_"):
        raise RuntimeError(f"RUN_NAME_INVALID:{name}")
    expected = root / name
    try:
        if path.is_absolute() and path != expected:
            raise RuntimeError(f"RUN_OUTPUT_OUTSIDE_ROOT:{path}")
    except OSError as exc:
        raise RuntimeError(f"RUN_PATH_INVALID:{path}") from exc
    return name


def build_plan(root: Path) -> dict[str, Any]:
    root = root.resolve()
    if root.name != "shadow_acceptance_v3335" or not root.is_dir():
        raise RuntimeError(f"ACCEPTANCE_ROOT_INVALID:{root}")

    final_path = root / "final_acceptance_audit_v1.json"
    final = _load_json(final_path)
    if not isinstance(final, Mapping):
        raise RuntimeError("FINAL_AUDIT_INVALID")
    if final.get("operational_acceptance_status") != "PASS":
        raise RuntimeError("FINAL_ACCEPTANCE_NOT_PASS")
    if final.get("violations") not in ([], None):
        raise RuntimeError("FINAL_ACCEPTANCE_HAS_VIOLATIONS")

    runs_path = root / "runs.jsonl"
    rows = _read_jsonl(runs_path)
    expected_count = int(final.get("run_count") or 0)
    valid_count = int(final.get("valid_run_count") or 0)
    if expected_count <= 0 or expected_count != valid_count or len(rows) != expected_count:
        raise RuntimeError(
            f"RUN_INDEX_COUNT_MISMATCH:index={len(rows)}:run_count={expected_count}:valid={valid_count}"
        )
    if any(int(row.get("exit_code", -1)) != 0 for row in rows):
        raise RuntimeError("RUN_INDEX_NONZERO_EXIT_PRESENT")

    ordered_names = [_run_name_from_row(row, root) for row in rows]
    if len(set(ordered_names)) != len(ordered_names):
        raise RuntimeError("DUPLICATE_RUN_OUTPUT_DIR")

    disk_dirs: dict[str, Path] = {}
    for item in root.glob("run_*"):
        if item.name.endswith(".log"):
            continue
        if item.is_symlink():
            raise RuntimeError(f"RUN_SYMLINK_FORBIDDEN:{item}")
        if item.is_dir():
            disk_dirs[item.name] = item
    indexed = set(ordered_names)
    unindexed = sorted(set(disk_dirs) - indexed)
    missing = sorted(indexed - set(disk_dirs))
    if unindexed:
        raise RuntimeError("UNINDEXED_RUN_DIRS:" + ",".join(unindexed[:10]))
    if missing:
        raise RuntimeError("INDEXED_RUN_DIRS_MISSING:" + ",".join(missing[:10]))

    ready_names: list[str] = []
    ready_counts: dict[str, int] = {}
    for name in ordered_names:
        count = _ready_count(disk_dirs[name])
        if count > 0:
            ready_names.append(name)
            ready_counts[name] = count

    preserve_reasons: dict[str, set[str]] = {}
    def keep(name: str, reason: str) -> None:
        preserve_reasons.setdefault(name, set()).add(reason)

    keep(ordered_names[0], "WINDOW_FIRST_RUN")
    keep(ordered_names[-1], "WINDOW_LAST_RUN")
    index_by_name = {name: idx for idx, name in enumerate(ordered_names)}
    for name in ready_names:
        idx = index_by_name[name]
        keep(name, "NONEMPTY_CANONICAL_READY")
        if idx > 0:
            keep(ordered_names[idx - 1], "READY_PREVIOUS_CONTEXT")
        if idx + 1 < len(ordered_names):
            keep(ordered_names[idx + 1], "READY_NEXT_CONTEXT")

    preserve_names = sorted(preserve_reasons, key=index_by_name.get)
    delete_names = [name for name in ordered_names if name not in preserve_reasons]

    preserve_bytes = sum(_tree_bytes(disk_dirs[name]) for name in preserve_names)
    delete_dir_bytes = sum(_tree_bytes(disk_dirs[name]) for name in delete_names)
    delete_log_bytes = 0
    delete_logs: list[str] = []
    preserve_logs: list[str] = []
    for name in ordered_names:
        log = root / f"{name}.log"
        if log.is_symlink():
            raise RuntimeError(f"RUN_LOG_SYMLINK_FORBIDDEN:{log}")
        if not log.exists():
            continue
        if not log.is_file():
            raise RuntimeError(f"RUN_LOG_NOT_FILE:{log}")
        if name in preserve_reasons:
            preserve_logs.append(log.name)
        else:
            delete_logs.append(log.name)
            delete_log_bytes += log.stat().st_size

    core_entries = []
    core_bytes = 0
    for item in sorted(root.iterdir(), key=lambda p: p.name):
        if item.name in disk_dirs or item.name in set(delete_logs) or item.name in set(preserve_logs):
            continue
        if item.name.startswith("run_") and item.name.endswith(".log"):
            continue
        if item.is_symlink():
            raise RuntimeError(f"CORE_SYMLINK_FORBIDDEN:{item}")
        size = _tree_bytes(item)
        core_entries.append({"name": item.name, "bytes": size, "type": "dir" if item.is_dir() else "file"})
        core_bytes += size

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "root": str(root),
        "run_count": len(ordered_names),
        "ready_run_count": len(ready_names),
        "ready_runs": ready_names,
        "ready_record_counts": ready_counts,
        "preserve_run_count": len(preserve_names),
        "preserve_runs": [
            {"name": name, "reasons": sorted(preserve_reasons[name]), "bytes": _tree_bytes(disk_dirs[name])}
            for name in preserve_names
        ],
        "delete_run_count": len(delete_names),
        "delete_runs": delete_names,
        "preserve_log_count": len(preserve_logs),
        "delete_log_count": len(delete_logs),
        "delete_logs": delete_logs,
        "preserve_run_bytes": preserve_bytes,
        "candidate_reclaim_bytes": delete_dir_bytes + delete_log_bytes,
        "core_entry_count": len(core_entries),
        "core_bytes": core_bytes,
        "core_entries": core_entries,
        "critical_hashes": {
            "runs.jsonl": _sha256(runs_path),
            "final_acceptance_audit_v1.json": _sha256(final_path),
        },
    }


def _systemctl(*args: str) -> str:
    result = subprocess.run(["systemctl", *args], capture_output=True, text=True, check=False)
    return (result.stdout or result.stderr).strip()


def live_guards(
    *,
    root: Path,
    producer_root: Path,
    p4_state: Path,
    max_producer_age_minutes: float,
    min_successful_producer_runs: int,
) -> dict[str, Any]:
    root = root.resolve()
    producer_root = producer_root.resolve()
    if producer_root == root:
        raise RuntimeError("PRODUCER_ROOT_MUST_DIFFER_FROM_ACCEPTANCE")

    pointer = p4_state / "SHADOW_ROOT"
    try:
        pointer_value = Path(pointer.read_text(encoding="utf-8").strip()).resolve()
    except OSError as exc:
        raise RuntimeError("P4_SHADOW_ROOT_POINTER_REQUIRED") from exc
    if pointer_value != producer_root:
        raise RuntimeError(f"P4_POINTER_MISMATCH:{pointer_value}")

    status = _load_json(producer_root / "producer_status.json")
    marker = _load_json(producer_root / "PRODUCER_READY.json")
    if status.get("model") != EXPECTED_PRODUCER_MODEL or marker.get("model") != EXPECTED_PRODUCER_MODEL:
        raise RuntimeError("PRODUCER_MODEL_MISMATCH")
    if status.get("cycle_status") != "PASS" or int(status.get("child_exit_code", -1)) != 0:
        raise RuntimeError("LATEST_PRODUCER_CYCLE_NOT_PASS")
    if Path(str(status.get("producer_root") or "")).resolve() != producer_root:
        raise RuntimeError("PRODUCER_STATUS_ROOT_MISMATCH")
    if Path(str(marker.get("producer_root") or "")).resolve() != producer_root:
        raise RuntimeError("PRODUCER_MARKER_ROOT_MISMATCH")
    success_at = _iso(marker.get("last_success_at"))
    age = (datetime.now(UTC) - success_at).total_seconds() / 60.0
    if age < -1.0 or age > max_producer_age_minutes:
        raise RuntimeError(f"PRODUCER_SUCCESS_STALE:{age:.3f}>{max_producer_age_minutes:.3f}")

    producer_rows = _read_jsonl(producer_root / "runs.jsonl")
    successful = [row for row in producer_rows if int(row.get("exit_code", -1)) == 0]
    if len(successful) < min_successful_producer_runs:
        raise RuntimeError(
            f"PRODUCER_SUCCESS_RUNS_INSUFFICIENT:{len(successful)}<{min_successful_producer_runs}"
        )
    tail = producer_rows[-min_successful_producer_runs:]
    if len(tail) < min_successful_producer_runs or any(int(row.get("exit_code", -1)) != 0 for row in tail):
        raise RuntimeError("LATEST_PRODUCER_RUNS_NOT_ALL_SUCCESS")

    acceptance_active = _systemctl("is-active", "coin-screener-shadow3335.service")
    acceptance_enabled = _systemctl("is-enabled", "coin-screener-shadow3335.service")
    hm_active = _systemctl("is-active", "coin-screener-hm-telegram.service")
    paper_active = _systemctl("is-active", "coin-screener-spot-paper-signal.service")
    if acceptance_active != "inactive" or acceptance_enabled != "disabled":
        raise RuntimeError(f"ACCEPTANCE_SERVICE_NOT_FROZEN:{acceptance_active}:{acceptance_enabled}")
    if hm_active != "active" or paper_active != "active":
        raise RuntimeError(f"CONSUMER_SERVICE_NOT_ACTIVE:{hm_active}:{paper_active}")

    hm_dropin = Path("/etc/systemd/system/coin-screener-hm-telegram.service.d/zz-forward-producer-v1.conf")
    paper_dropin = Path("/etc/systemd/system/coin-screener-spot-paper-signal.service.d/zz-forward-producer-v1.conf")
    if str(producer_root) not in hm_dropin.read_text(encoding="utf-8"):
        raise RuntimeError("HM_DROPIN_PRODUCER_ROOT_MISSING")
    if str(producer_root) not in paper_dropin.read_text(encoding="utf-8"):
        raise RuntimeError("PAPER_DROPIN_PRODUCER_ROOT_MISSING")

    process_text = subprocess.run(
        ["ps", "-eo", "pid=,args="], capture_output=True, text=True, check=False
    ).stdout
    suspicious: list[str] = []
    for line in process_text.splitlines():
        if str(root) not in line:
            continue
        if any(token in line for token in (
            "shadow_acceptance_v3335.py",
            "high_mover_telegram_sidecar",
            "spot_paper_signal_sidecar",
            "spot_v4_forward_shadow_collector",
        )):
            suspicious.append(line.strip())
    if suspicious:
        raise RuntimeError("OLD_ACCEPTANCE_LIVE_CONSUMER:" + " | ".join(suspicious[:5]))

    return {
        "producer_success_age_minutes": round(age, 6),
        "producer_run_count": len(producer_rows),
        "producer_successful_run_count": len(successful),
        "p4_pointer": str(pointer_value),
        "acceptance_service": acceptance_active,
        "acceptance_enabled": acceptance_enabled,
        "hm_service": hm_active,
        "paper_service": paper_active,
    }


def _copy_core(root: Path, backup_dir: Path, plan: Mapping[str, Any]) -> None:
    core = backup_dir / "core"
    if backup_dir.exists():
        raise RuntimeError(f"BACKUP_DIR_ALREADY_EXISTS:{backup_dir}")
    core.mkdir(parents=True, mode=0o700)
    for entry in plan["core_entries"]:
        name = str(entry["name"])
        src = root / name
        dst = core / name
        if src.is_dir():
            shutil.copytree(src, dst, symlinks=False)
        else:
            shutil.copy2(src, dst)

    for rel, expected in plan["critical_hashes"].items():
        copied = core / rel
        if not copied.is_file() or _sha256(copied) != expected:
            raise RuntimeError(f"BACKUP_CRITICAL_HASH_MISMATCH:{rel}")


def _backup_hashes(backup_dir: Path) -> None:
    lines: list[str] = []
    for base, dirs, files in os.walk(backup_dir / "core", followlinks=False):
        base_path = Path(base)
        dirs[:] = [name for name in dirs if not (base_path / name).is_symlink()]
        for name in sorted(files):
            path = base_path / name
            if path.is_symlink() or not path.is_file():
                continue
            rel = path.relative_to(backup_dir)
            lines.append(f"{_sha256(path)}  {rel.as_posix()}")
    (backup_dir / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")


def execute_prune(root: Path, backup_dir: Path, plan: dict[str, Any], guards: Mapping[str, Any]) -> dict[str, Any]:
    root = root.resolve()
    backup_dir = backup_dir.resolve()
    _copy_core(root, backup_dir, plan)
    _atomic_json(backup_dir / "prune_plan_v1.json", plan)
    _atomic_json(backup_dir / "live_guards_v1.json", guards)
    _backup_hashes(backup_dir)

    deleted_dirs = 0
    deleted_logs = 0
    for name in plan["delete_runs"]:
        path = root / str(name)
        if path.is_symlink() or not path.is_dir() or path.parent != root:
            raise RuntimeError(f"DELETE_RUN_PATH_UNSAFE:{path}")
        shutil.rmtree(path)
        deleted_dirs += 1
    for name in plan["delete_logs"]:
        path = root / str(name)
        if path.is_symlink() or not path.is_file() or path.parent != root:
            raise RuntimeError(f"DELETE_LOG_PATH_UNSAFE:{path}")
        path.unlink()
        deleted_logs += 1

    for row in plan["preserve_runs"]:
        path = root / str(row["name"])
        if not path.is_dir():
            raise RuntimeError(f"PRESERVED_RUN_MISSING_AFTER_PRUNE:{path}")
    for rel, expected in plan["critical_hashes"].items():
        path = root / rel
        if not path.is_file() or _sha256(path) != expected:
            raise RuntimeError(f"ROOT_CRITICAL_HASH_CHANGED:{rel}")

    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "executed_at": datetime.now(UTC).isoformat(),
        "deletion_performed": True,
        "root": str(root),
        "backup_dir": str(backup_dir),
        "deleted_run_count": deleted_dirs,
        "deleted_log_count": deleted_logs,
        "preserved_run_count": plan["preserve_run_count"],
        "ready_run_count": plan["ready_run_count"],
        "candidate_reclaim_bytes": plan["candidate_reclaim_bytes"],
        "remaining_root_bytes": _tree_bytes(root),
        "production_gate_change": "NO",
    }
    _atomic_json(root / "prune_manifest_v1.json", result)
    _atomic_json(backup_dir / "prune_manifest_v1.json", result)
    return result


def _gib(value: int) -> str:
    return f"{value / (1024 ** 3):.3f}GiB"


def main() -> int:
    parser = argparse.ArgumentParser(description="Fail-closed prune of completed v3.3.35 acceptance")
    parser.add_argument("--root", default="/home/coin_screener_v3_3_35_package/shadow_acceptance_v3335")
    parser.add_argument("--producer-root", default="/home/coin_screener_v3_3_35_package/forward_runtime_v3335")
    parser.add_argument("--p4-state", default="/home/coin_screener_v3_3_35_package/research/spot_v4_forward_shadow_p4_v2")
    parser.add_argument("--backup-dir", default="/mnt/spot/backup/acceptance/v3335_168h_final_20260812")
    parser.add_argument("--max-producer-age-minutes", type=float, default=30.0)
    parser.add_argument("--min-successful-producer-runs", type=int, default=2)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()

    root = Path(args.root)
    try:
        plan = build_plan(root)
        guards = live_guards(
            root=root,
            producer_root=Path(args.producer_root),
            p4_state=Path(args.p4_state),
            max_producer_age_minutes=max(1.0, args.max_producer_age_minutes),
            min_successful_producer_runs=max(2, args.min_successful_producer_runs),
        )
        if args.execute:
            result = execute_prune(root, Path(args.backup_dir), plan, guards)
        else:
            result = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "deletion_performed": False,
                "plan": plan,
                "live_guards": guards,
                "backup_dir": str(Path(args.backup_dir)),
                "production_gate_change": "NO",
            }
        if args.json_out:
            _atomic_json(Path(args.json_out), result)
    except Exception as exc:
        print(MODEL)
        print("STATUS=FAIL")
        print(f"ERROR={type(exc).__name__}:{exc}")
        print("DELETION_PERFORMED=FALSE")
        print("PRODUCTION_GATE_CHANGE=NO")
        return 2

    print(MODEL)
    print("STATUS=PASS")
    print(f"MODE={'EXECUTE' if args.execute else 'DRY_RUN'}")
    print(f"RUN_COUNT={plan['run_count']}")
    print(f"READY_RUN_COUNT={plan['ready_run_count']}")
    print(f"PRESERVE_RUN_COUNT={plan['preserve_run_count']}")
    print(f"DELETE_RUN_COUNT={plan['delete_run_count']}")
    print(f"DELETE_LOG_COUNT={plan['delete_log_count']}")
    print(f"CANDIDATE_RECLAIM={_gib(int(plan['candidate_reclaim_bytes']))}")
    print("PRESERVE_RUNS=" + json.dumps(plan["preserve_runs"], sort_keys=True))
    print(f"PRODUCER_RUN_COUNT={guards['producer_run_count']}")
    print(f"PRODUCER_SUCCESSFUL_RUN_COUNT={guards['producer_successful_run_count']}")
    print(f"PRODUCER_SUCCESS_AGE_MINUTES={guards['producer_success_age_minutes']}")
    print(f"P4_POINTER={guards['p4_pointer']}")
    print(f"ACCEPTANCE_SERVICE={guards['acceptance_service']}")
    print(f"ACCEPTANCE_ENABLED={guards['acceptance_enabled']}")
    if args.execute:
        print(f"BACKUP_DIR={result['backup_dir']}")
        print(f"REMAINING_ROOT={_gib(int(result['remaining_root_bytes']))}")
        print("DELETION_PERFORMED=TRUE")
    else:
        print(f"BACKUP_DIR={args.backup_dir}")
        print("DELETION_PERFORMED=FALSE")
    print("PRODUCTION_GATE_CHANGE=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
