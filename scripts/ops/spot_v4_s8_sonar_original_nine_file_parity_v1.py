#!/usr/bin/env python3
"""Read-only SHA and forward-registration integrity audit of Sonar original cohort.

This neither restores/migrates nor activates the historical Attention Sonar.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import stat

MODEL = "SPOT_V4_S8_SONAR_ORIGINAL_NINE_FILE_PARITY_V1"
EXPECTED_NAMES = frozenset({
    "latest.json", "state.json", "forward_state.json", "forward_latest.json",
    "forward_v2_state.json", "forward_v2_latest.json",
    "pulse_events.jsonl", "events.jsonl", "audit.json",
})
BACKUP = Path("/var/backups/bottrade-spot-sonar-legacy-20261023-0725")
LIVE = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1")


class ParityDenied(ValueError):
    pass


def hash_protected_file(path: Path, expected_bytes: int) -> str:
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or before.st_size != expected_bytes):
        raise ParityDenied("non-regular or changed historic file")
    digest = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        initial = os.fstat(fd)
        if (initial.st_ino != before.st_ino or
                initial.st_size != before.st_size or
                initial.st_mtime_ns != before.st_mtime_ns):
            raise ParityDenied("file changed before hash")
        while block := os.read(fd, 4 * 1024 * 1024):
            digest.update(block)
        end = os.fstat(fd)
        after = path.lstat()
        if ((end.st_ino, end.st_size, end.st_mtime_ns) !=
                (initial.st_ino, initial.st_size, initial.st_mtime_ns) or
                (after.st_ino, after.st_size, after.st_mtime_ns) !=
                (initial.st_ino, initial.st_size, initial.st_mtime_ns)):
            raise ParityDenied("writer modified file while hashing")
    finally:
        os.close(fd)
    return digest.hexdigest()


def _load_json(path: Path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ParityDenied("untrusted JSON format")
    with path.open("rb") as reader:
        return json.load(reader)


def verify(backup: Path = BACKUP, live: Path = LIVE) -> dict:
    manifest = _load_json(backup / "backup_manifest.json")
    records = manifest.get("file_hashes")
    if (manifest.get("migration_authorized") is not False or
            not isinstance(records, dict) or set(records) != EXPECTED_NAMES):
        raise ParityDenied("backup provenance/cohort mismatch")
    if manifest.get("source") != str(live):
        raise ParityDenied("unexpected original source")
    total = 0
    for name in sorted(EXPECTED_NAMES):
        rec = records[name]
        if (not isinstance(rec, dict) or type(rec.get("bytes")) is not int or
                not isinstance(rec.get("sha256"), str) or
                rec["bytes"] <= 0 or len(rec["sha256"]) != 64):
            raise ParityDenied("bad expected file descriptor")
        total += rec["bytes"]
        for root in (backup, live):
            if hash_protected_file(root / name, rec["bytes"]) != rec["sha256"]:
                raise ParityDenied("live/backup cohort hash mismatch")
    audit = _load_json(live / "audit.json")
    outcome = audit["sonar_forward_outcome"]
    expected_counts = (
        outcome["legacy_v1_counts"]["registrations"],
        outcome["causal_v2_counts"]["pulse_registrations"],
    )
    results = []
    for state, latest, count, count_field in (
        ("forward_state.json", "forward_latest.json", expected_counts[0], "registrations"),
        ("forward_v2_state.json", "forward_v2_latest.json", expected_counts[1], "pulse_registrations"),
    ):
        a = _load_json(live / state)
        keys = set(a["registrations"])
        if len(keys) != count:
            raise ParityDenied("registered pulse count mismatch")
        del a
        gc.collect()
        b = _load_json(live / latest)
        rows = b["rows"]
        row_ids = [r["pulse_id"] for r in rows]
        if (len(row_ids) != count or len(set(row_ids)) != count or
                set(row_ids) != keys or b["counts"][count_field] != count):
            raise ParityDenied("snapshot row-to-registration correspondence mismatch")
        results.append(count)
        del b, rows, row_ids
        gc.collect()
    return {
        "model": MODEL,
        "status": "ORIGINAL_NINE_FILE_BACKUP_LIVE_PARITY_PASS",
        "verified_file_count": len(EXPECTED_NAMES),
        "verified_total_bytes": total,
        "v1_registration_ids_matched": results[0],
        "v2_registration_ids_matched": results[1],
        "original_backup_migration_required": False,
        "single_writer_frozen": False,
        "micro_source_fresh": False,
        "sonar_live_producer_pass": False,
        "market_requests": 0,
        "state_mutations": 0,
        "trading_mutations": 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backup", type=Path, default=BACKUP)
    parser.add_argument("--live", type=Path, default=LIVE)
    args = parser.parse_args()
    try:
        report = verify(args.backup, args.live)
    except (OSError, KeyError, ValueError, TypeError, IndexError) as exc:
        print(json.dumps({"model": MODEL, "status": "HOLD_SONAR_HISTORIC_PARITY",
                          "reason_type": type(exc).__name__,
                          "market_requests": 0, "state_mutations": 0}))
        return 2
    print(json.dumps(report,sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
