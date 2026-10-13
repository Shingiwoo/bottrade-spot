#!/usr/bin/env python3
"""Root-only, read-only S8 Phase 7/8 input provenance probe.

Never opens /home, PAPER, BE, LIVE, secret or credential paths. Uses a fixed
allowlist and exports only sanitized file facts; it does not execute a scanner,
modify any state, change ACL, access the exchange, or start a service.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat

STATE = Path("/var/lib/bottrade-spot-s8/bs")
DEST = Path("/mnt/spot/ext/tmp/s8-diagnostics")
MAX_BYTES = 4 * 1024 * 1024
INPUTS = {
    "opportunity": ("research/spot_v4_unified_opportunity_v1/latest.json", True),
    "market": ("research/spot_v4_unified_market_context_v1/latest.json", True),
    "generation": ("research/spot_v4_unified_generation_requalification_v1/latest.json", True),
    "qualification_evidence": ("research/spot_v4_final_qualification_inputs_v1/latest.json", False),
    "qualification": ("research/spot_v4_unified_final_qualification_v1/latest.json", True),
    "parent": ("research/spot_v4_lane_parent_thesis_lifecycle_v1/latest.json", False),
    "timing": ("research/spot_v4_lane_entry_timing_v1/latest.json", False),
    "regime": ("research/spot_v4_lane_regime_remaining_move_v1/latest.json", False),
    "target_evidence": ("research/spot_v4_final_target_exit_inputs_v1/latest.json", False),
    "target_exit": ("research/spot_v4_final_target_exit_plan_v1/latest.json", False),
    "native_target_exit": ("research/spot_v4_lane_native_target_exit_v1/latest.json", False),
    "canonical_plan": ("research/spot_v4_canonical_bs_plan_ready_v1/latest.json", False),
    "strategy_forward_preregister": ("research/spot_v4_strategy_forward_validation_v1/preregister.json", False),
    "ready_authority": ("research/spot_v4_ready_authority_v1/authority.json", False),
    "phase9_consumer": ("research/spot_v4_phase9_consumer_cutover_v1/state.json", False),
}


def _iso(seconds: float) -> str:
    return datetime.fromtimestamp(seconds, tz=timezone.utc).isoformat()


def _timestamp(value: object) -> float | None:
    if not isinstance(value, str) or len(value) > 48:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None or dt.utcoffset() is None:
            return None
        return dt.timestamp()
    except (ValueError, OverflowError):
        return None


def _safe_parent(path: Path) -> bool:
    for parent in (STATE, STATE / "research", path.parent):
        if not parent.is_dir() or parent.is_symlink():
            return False
    return True


def inspect_file(relative: str, required: bool, *, as_of: float) -> dict:
    # "required" refers to upstream input for a fresh Phase-7 run, not
    # whether a rolled-back historical namespace must currently contain it.
    path = STATE / relative
    row = {"required_upstream_for_fresh_run": required, "state": "ABSENT"}
    if not path.is_relative_to(STATE) or not _safe_parent(path):
        row["state"] = "PARENT_ABSENT_OR_UNTRUSTED"
        return row
    try:
        meta = path.lstat()
    except FileNotFoundError:
        return row
    except OSError:
        row["state"] = "STAT_ERROR"
        return row
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        row["state"] = "NON_REGULAR_OR_LINK"
        return row
    row.update({
        "state": "PRESENT_UNVALIDATED",
        "mtime_utc": _iso(meta.st_mtime),
        "mtime_age_minutes": round((as_of - meta.st_mtime) / 60, 2),
        "bytes": meta.st_size,
    })
    if meta.st_size > MAX_BYTES:
        row["state"] = "OVERSIZE_UNINSPECTED"
        return row
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            row["state"] = "OVERSIZE_UNINSPECTED"
            return row
        doc = json.loads(raw)
    except (OSError, UnicodeDecodeError, ValueError):
        row["state"] = "JSON_UNREADABLE_OR_INVALID"
        return row
    if not isinstance(doc, dict):
        row["state"] = "JSON_NOT_OBJECT"
        return row
    row["state"] = "JSON_OBJECT"
    # No original content, symbols, signal IDs, secret fields or raw payload.
    stamp = _timestamp(doc.get("evaluated_at"))
    if stamp is not None:
        row["evaluated_at_utc"] = _iso(stamp)
        row["evaluation_age_minutes"] = round((as_of - stamp) / 60, 2)
        row["fresh_within_15m"] = (-1 <= (as_of - stamp) / 60 <= 15)
    else:
        row["evaluated_at_status"] = "ABSENT_OR_INVALID"
    contexts = doc.get("contexts")
    if isinstance(contexts, list):
        row["context_row_count"] = len(contexts)
    return row


def _safe_output_dir() -> None:
    for parent in (Path("/mnt/spot"), Path("/mnt/spot/ext"),
                   Path("/mnt/spot/ext/tmp"), DEST):
        meta = parent.lstat()
        if not stat.S_ISDIR(meta.st_mode) or stat.S_ISLNK(meta.st_mode):
            raise RuntimeError("UNSAFE_OUTPUT_DIRECTORY")
        if meta.st_mode & stat.S_IWOTH:
            raise RuntimeError("WORLD_WRITABLE_OUTPUT_DIRECTORY")


def generate(report_id: str, *, as_of: float | None = None) -> dict:
    if not re.fullmatch(r"S8_PHASE78_[A-Za-z0-9_-]{3,60}", report_id):
        raise ValueError("INVALID_REPORT_ID")
    if os.geteuid() != 0:
        raise PermissionError("ROOT_REQUIRED")
    _safe_output_dir()
    moment = datetime.now(timezone.utc).timestamp() if as_of is None else as_of
    data = {
        "model": "SPOT_V4_S8_PHASE78_PROTECTED_READONLY_V1",
        "observed_at_utc": _iso(moment),
        "scope": "BS_PROTECTED_METADATA_ONLY",
        "paths": {key: inspect_file(rel, required, as_of=moment)
                  for key, (rel, required) in INPUTS.items()},
        "raw_state_exported": False,
        "secret_exported": False,
        "paper_be_live_access": False,
        "runtime_mutation": False,
        "natural_ready_verified": False,
    }
    encoded = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode("utf-8")
    output = DEST / (report_id + ".json")
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                 getattr(os, "O_NOFOLLOW", 0), 0o644)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(encoded)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(output, 0o644)
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return {"status": "SANITIZED_READ_ONLY_RECEIPT_CREATED",
            "path": str(output), "items": len(data["paths"])}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report-id", required=True)
    args = parser.parse_args()
    print(json.dumps(generate(args.report_id), sort_keys=True))


if __name__ == "__main__":
    main()
