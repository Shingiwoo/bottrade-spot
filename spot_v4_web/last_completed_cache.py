"""Persist *validated* Web presentation snapshots across process restarts.

Opt-in only. The operator must provision an owner-private (0700) directory
and set BS_PRESENTATION_LAST_COMPLETED_SNAPSHOT_FILE to an absolute path.
This module has no producer, trading, or order mutation authority.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile

ENV_NAME = "BS_PRESENTATION_LAST_COMPLETED_SNAPSHOT_FILE"
VERSION = 1
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_AGE_SECONDS = 600


def _configured_file():
    raw = os.environ.get(ENV_NAME, "").strip()
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute() or path.name in {"", ".", ".."}:
        return None
    try:
        directory = path.parent
        info = directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid():
            return None
        if info.st_mode & 0o077:
            return None
    except OSError:
        return None
    return path


def _serialize(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def _eligible(value, *, now=None):
    if not isinstance(value, dict):
        return False
    ui = value.get("ui")
    if not isinstance(ui, dict):
        return False
    if (
        ui.get("status") != "FRESH"
        or ui.get("decision_authority") != "NONE"
        or ui.get("execution_effect") != "NONE"
        or ui.get("presentation_only") is not True
    ):
        return False
    try:
        source = datetime.fromisoformat(
            str(ui["source_evaluated_at"]).replace("Z", "+00:00")
        )
        if source.tzinfo is None:
            return False
        age = ((now or datetime.now(timezone.utc)) -
               source.astimezone(timezone.utc)).total_seconds()
        return -60 <= age <= MAX_AGE_SECONDS
    except (KeyError, ValueError, TypeError, OverflowError):
        return False


def save_completed_snapshot(canonical_root, value):
    """Best-effort atomic save. Never changes a live API response."""
    path = _configured_file()
    if path is None or not _eligible(value):
        return False
    temp_path = None
    try:
        snapshot_bytes = _serialize(value)
        if len(snapshot_bytes) > MAX_FILE_BYTES // 2:
            return False
        envelope = {
            "version": VERSION,
            "canonical_root": str(Path(canonical_root).resolve()),
            "digest": hashlib.sha256(snapshot_bytes).hexdigest(),
            "snapshot": value,
        }
        payload = _serialize(envelope)
        if len(payload) > MAX_FILE_BYTES:
            return False
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=path.parent, prefix=".completed-", delete=False
        ) as fh:
            temp_path = Path(fh.name)
            os.fchmod(fh.fileno(), 0o600)
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(temp_path, path)
        return True
    except (OSError, TypeError, ValueError):
        return False
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass


def load_completed_snapshot(canonical_root):
    """Recover only private, intact, same-source, unexpired completed data."""
    path = _configured_file()
    if path is None:
        return None
    try:
        info = path.lstat()
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or (info.st_mode & 0o077)
            or info.st_nlink != 1
            or info.st_size > MAX_FILE_BYTES
        ):
            return None
        # A symlink is rejected by lstat; reading only our own private file.
        envelope = json.loads(path.read_bytes())
        if (
            envelope.get("version") != VERSION
            or envelope.get("canonical_root") != str(Path(canonical_root).resolve())
        ):
            return None
        value = envelope.get("snapshot")
        if not _eligible(value):
            return None
        if hashlib.sha256(_serialize(value)).hexdigest() != envelope.get("digest"):
            return None
        return value
    except (OSError, ValueError, TypeError, AttributeError, OverflowError):
        return None
