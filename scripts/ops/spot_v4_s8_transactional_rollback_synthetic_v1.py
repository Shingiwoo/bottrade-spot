"""Offline-only transactional restore fixture for S8 service/state/ledger/dedup.

Refuses host production roots, real systemd, and symlinked data. This proves
the serialization/restoration mechanics for *synthetic* data, NOT that every
production writer has been frozen. No live state or service is touched.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

EXPECTED_TOP = frozenset(("units", "timers", "state", "ledger", "telegram"))
MARKER = ".S8_SYNTHETIC_REHEARSAL_ONLY"


class RollbackBlocked(RuntimeError):
    pass


def trusted_qa_root(root: Path) -> Path:
    if os.geteuid() == 0:
        raise RollbackBlocked("synthetic QA never runs as root")
    if not root.is_absolute() or root.is_symlink():
        raise RollbackBlocked("noncanonical root")
    resolved = root.resolve(strict=True)
    tmpbase = Path(tempfile.gettempdir()).resolve(strict=True)
    if (not resolved.is_relative_to(tmpbase) or
            not resolved.name.startswith("spot_s8_rollback_qa_") or
            not (resolved / MARKER).is_file()):
        raise RollbackBlocked("not explicit isolated QA workspace")
    return resolved


def file_manifest(root: Path) -> dict[str, str]:
    result = {}
    for sub in sorted(EXPECTED_TOP):
        p = root / sub
        if not p.is_dir() or p.is_symlink():
            raise RollbackBlocked("missing or aliased QA state root")
        for item in sorted(p.rglob("*")):
            if item.is_symlink() or not (item.is_file() or item.is_dir()):
                raise RollbackBlocked("symlink or special file in QA state")
            if item.is_file():
                key = str(item.relative_to(root))
                result[key] = hashlib.sha256(item.read_bytes()).hexdigest()
    if not result or not any(k.startswith("ledger/") for k in result):
        raise RollbackBlocked("missing ledger")
    if not any(k.startswith("telegram/") for k in result):
        raise RollbackBlocked("missing dedup")
    if not any(k.startswith("units/") for k in result):
        raise RollbackBlocked("missing units")
    if not any(k.startswith("timers/") for k in result):
        raise RollbackBlocked("missing timers")
    return result


def freeze_synthetic(root: Path) -> dict:
    root = trusted_qa_root(root)
    if (root / ".qa_writers_running").exists():
        raise RollbackBlocked("writer active: cannot freeze")
    snap = root / ".frozen_epoch"
    if snap.exists():
        raise RollbackBlocked("backup already exists")
    manifest = file_manifest(root)
    snap.mkdir(mode=0o700)
    try:
        for sub in sorted(EXPECTED_TOP):
            shutil.copytree(root / sub, snap / sub, symlinks=False,
                            copy_function=shutil.copy2)
        frozen = file_manifest(snap)
        if frozen != manifest:
            raise RollbackBlocked("non-atomic or changing QA snapshot")
        receipt = {"epoch": "SYNTHETIC_NO_EXTERNAL_EFFECTS",
                   "frozen": manifest,
                   "quiesced_writers": True,
                   "remote_telegram_or_orders_mutated": False}
        (snap / "receipt.json").write_text(
            json.dumps(receipt, sort_keys=True), encoding="utf-8")
        return receipt
    except Exception:
        shutil.rmtree(snap)
        raise


def restore_synthetic(root: Path) -> dict:
    root = trusted_qa_root(root)
    if (root / ".qa_writers_running").exists():
        raise RollbackBlocked("writer still active: rollback unsafe")
    snap = root / ".frozen_epoch"
    if not snap.is_dir() or snap.is_symlink():
        raise RollbackBlocked("missing safe frozen epoch")
    try:
        receipt = json.loads((snap / "receipt.json").read_text())
    except (ValueError, OSError) as exc:
        raise RollbackBlocked("receipt invalid") from exc
    if not receipt.get("quiesced_writers") or receipt.get(
            "remote_telegram_or_orders_mutated") is not False:
        raise RollbackBlocked("external side effects or unsafe freeze")
    before = file_manifest(snap)
    if before != receipt["frozen"]:
        raise RollbackBlocked("snapshot tamper or drift")
    # Synthetic rehearsal only: physical restore after receipt + quiescence.
    # Real production requires one owner lock, writer drain and epoch fencing.
    for sub in sorted(EXPECTED_TOP):
        shutil.rmtree(root / sub)
        shutil.copytree(snap / sub, root / sub, symlinks=False,
                        copy_function=shutil.copy2)
    after = file_manifest(root)
    if after != receipt["frozen"]:
        raise RollbackBlocked("restored QA parity mismatch")
    return {"result": "SYNTHETIC_ROLLBACK_BYTE_PARITY_PASS",
            "file_count": len(after),
            "covered_domains": sorted(EXPECTED_TOP),
            "production_rollback_attested": False}
