"""Hermetic rollback rehearsal for WATCH v1.1. Never operates on production.

Only a freshly allocated, private OS temporary fixture is permitted.
No service, timer, exchange, ledger, deployment, or credentials are touched.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

MODEL = "SPOT_V4_L0_S8_WATCH_V11_ISOLATED_ROLLBACK_REHEARSAL_V1"
PREFIX = "s8-watch-v11-rehearsal-"
PATHS = ("units/unified.service", "units/unified.timer",
         "state/pointer.json", "state/native_watch.jsonl")
MARKER = ".only-synthetic-rehearsal"


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _guard(root: Path) -> None:
    tmp = Path(tempfile.gettempdir()).resolve()
    if (root.is_symlink() or not root.name.startswith(PREFIX)
        or root.parent.resolve() != tmp or not root.is_dir()
        or root.stat().st_uid != os.geteuid()
        or stat.S_IMODE(root.stat().st_mode) != 0o700):
        raise ValueError("REHEARSAL_ROOT_NOT_PRIVATE_EPHEMERAL")
    marker = root / MARKER
    if (marker.is_symlink() or not marker.is_file()
        or marker.read_bytes() != b"FIXTURE_ONLY\n"):
        raise ValueError("REHEARSAL_MARKER_MISSING")


def _allowed(rel: str) -> bool:
    return rel in PATHS or rel in {"backup/manifest.json"} | {
        f"backup/{name}" for name in PATHS
    }


def _read(root: Path, rel: str) -> bytes:
    _guard(root)
    if not _allowed(rel):
        raise ValueError("UNAPPROVED_REHEARSAL_PATH")
    path = root / rel
    for parent in path.parents:
        if parent == root.parent:
            break
        if parent.is_symlink():
            raise ValueError("REHEARSAL_SYMLINK_PARENT")
    s = path.lstat()
    if (not stat.S_ISREG(s.st_mode) or s.st_nlink != 1
        or s.st_mode & 0o077 or s.st_uid != os.geteuid()):
        raise ValueError("REHEARSAL_UNTRUSTED_FILE")
    data = path.read_bytes()
    a = path.lstat()
    if (s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) != (
        a.st_ino, a.st_size, a.st_mtime_ns, a.st_ctime_ns
    ) or len(data) != s.st_size:
        raise ValueError("REHEARSAL_FILE_CHANGED_DURING_READ")
    return data


def _write(root: Path, rel: str, data: bytes, *, replace=False) -> None:
    _guard(root)
    if not _allowed(rel):
        raise ValueError("UNAPPROVED_REHEARSAL_PATH")
    target = root / rel
    cursor = root
    for part in rel.split("/")[:-1]:
        cursor = cursor / part
        if cursor.is_symlink():
            raise ValueError("REHEARSAL_SYMLINK_PARENT")
        if not cursor.exists():
            cursor.mkdir(mode=0o700)
        m = cursor.lstat()
        if (not stat.S_ISDIR(m.st_mode) or m.st_uid != os.geteuid()
            or stat.S_IMODE(m.st_mode) != 0o700):
            raise ValueError("REHEARSAL_UNTRUSTED_PARENT")
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError("REHEARSAL_TARGET_NOT_REGULAR")
    if not replace and target.exists():
        raise ValueError("REHEARSAL_EXCLUSIVE_CREATE_REQUIRED")
    fd, scratch = tempfile.mkstemp(prefix=".rehearsal-", dir=target.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as f:
            fd = -1
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if replace:
            os.replace(scratch, target)
        else:
            os.link(scratch, target, follow_symlinks=False)
        dfd = os.open(target.parent, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    finally:
        if fd >= 0:
            os.close(fd)
        if os.path.lexists(scratch):
            os.unlink(scratch)


def _ledger() -> bytes:
    row = {"schema_version": "1.0.0", "evaluated_at": "fixture-only",
           "single_canonical_owner_preserved": True}
    row["receipt_id"] = _sha(json.dumps(row, sort_keys=True,
                                       separators=(",", ":")).encode())
    return (json.dumps(row, sort_keys=True) + "\n").encode()


def _validate_ledger(raw: bytes) -> None:
    if not raw.endswith(b"\n") or len(raw) > 8_000_000:
        raise ValueError("REHEARSAL_LEDGER_INCOMPLETE")
    seen = set()
    for item in raw.splitlines():
        row = json.loads(item)
        if (not isinstance(row, dict) or row.get("schema_version") != "1.0.0"
            or row.get("single_canonical_owner_preserved") is not True):
            raise ValueError("REHEARSAL_LEDGER_CONTRACT_DRIFT")
        sig = row.pop("receipt_id", None)
        expected = _sha(json.dumps(row, sort_keys=True,
                                   separators=(",", ":")).encode())
        if sig != expected or sig in seen:
            raise ValueError("REHEARSAL_LEDGER_HASH_OR_DUPLICATE")
        seen.add(sig)


def init_fixture(root: Path) -> None:
    if (root.is_symlink() or root.parent.resolve() !=
        Path(tempfile.gettempdir()).resolve() or not root.name.startswith(PREFIX)):
        raise ValueError("REHEARSAL_INIT_SCOPE_INVALID")
    root.chmod(0o700)
    (root / MARKER).write_bytes(b"FIXTURE_ONLY\n")
    (root / MARKER).chmod(0o600)
    originals = {
        "units/unified.service": b"[Service]\nExecStart=/fixture/original\n",
        "units/unified.timer": b"[Timer]\nOnCalendar=fixture\n",
        "state/pointer.json": b'{"release":"v1.0","generation":"epoch-1"}\n',
        "state/native_watch.jsonl": _ledger(),
    }
    for rel, data in originals.items():
        _write(root, rel, data)


def checkpoint(root: Path, *, drained: bool) -> str:
    if not drained:
        raise ValueError("REHEARSAL_WRITERS_NOT_DRAINED")
    before = {rel: _read(root, rel) for rel in PATHS}
    _validate_ledger(before["state/native_watch.jsonl"])
    for rel in PATHS:
        _write(root, f"backup/{rel}", before[rel])
    manifest = {"model": MODEL, "epoch": "epoch-1", "drained": True,
                "files": {rel: _sha(before[rel]) for rel in PATHS},
                "ledger_reconciliation": "NO_WRITES_AFTER_SNAPSHOT_REQUIRED"}
    raw = (json.dumps(manifest, sort_keys=True) + "\n").encode()
    _write(root, "backup/manifest.json", raw)
    return _sha(raw)


def restore(root: Path, *, writers_drained: bool,
            external_side_effects: bool = False) -> dict:
    if not writers_drained:
        raise ValueError("REHEARSAL_WRITERS_NOT_DRAINED")
    if external_side_effects:
        raise ValueError("REHEARSAL_EXTERNAL_EFFECTS_UNRECONCILED")
    raw = _read(root, "backup/manifest.json")
    manifest = json.loads(raw)
    if (manifest.get("model") != MODEL or manifest.get("drained") is not True
        or manifest.get("epoch") != "epoch-1"
        or manifest.get("ledger_reconciliation") != "NO_WRITES_AFTER_SNAPSHOT_REQUIRED"
        or set(manifest.get("files", {})) != set(PATHS)):
        raise ValueError("REHEARSAL_SNAPSHOT_MANIFEST_INVALID")
    backups = {}
    for rel in PATHS:
        b = _read(root, f"backup/{rel}")
        if _sha(b) != manifest["files"][rel]:
            raise ValueError("REHEARSAL_SNAPSHOT_FILE_TAMPERED")
        backups[rel] = b
    _validate_ledger(backups["state/native_watch.jsonl"])
    # Never silently rewind or truncate any appended ledger event.
    if _sha(_read(root, "state/native_watch.jsonl")) != (
        manifest["files"]["state/native_watch.jsonl"]
    ):
        raise ValueError("REHEARSAL_UNRECONCILED_LEDGER_APPENDS")
    for rel in PATHS:
        if rel != "state/native_watch.jsonl":
            _write(root, rel, backups[rel], replace=True)
    if any(_sha(_read(root, rel)) != manifest["files"][rel] for rel in PATHS):
        raise ValueError("REHEARSAL_RESTORED_HASH_MISMATCH")
    return {"result": "PASS_ISOLATED_FIXTURE_RESTORE_ONLY",
            "manifest_sha256": _sha(raw), "files_verified": len(PATHS),
            "native_ledger_preserved": True, "service_units_restored": True,
            "production_restore_tested": False, "deployment_authorized": False,
            "service_mutated": False, "orders_created": False}


def run() -> dict:
    with tempfile.TemporaryDirectory(prefix=PREFIX) as name:
        root = Path(name)
        init_fixture(root)
        fd = os.open(root / "sandbox.lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            checkpoint_sha = checkpoint(root, drained=True)
            _write(root, "units/unified.service",
                   b"[Service]\nExecStart=/fixture/candidate\n", replace=True)
            _write(root, "state/pointer.json",
                   b'{"release":"v1.1","generation":"epoch-1"}\n', replace=True)
            result = restore(root, writers_drained=True)
            if result["manifest_sha256"] != checkpoint_sha:
                raise ValueError("REHEARSAL_MANIFEST_CHANGED")
            return {"model": MODEL, **result,
                    "negative_controls": "see hermetic regression suite"}
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))
