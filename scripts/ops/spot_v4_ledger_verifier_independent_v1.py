#!/usr/bin/env python3
"""H6 independent verifier for the native WATCH ledger.

Deliberately does not import the writer/scrub modules: it re-derives every
hash from bytes on disk and compares against the manifest and anchor. Read-only
(no writes anywhere).

Exit codes: 0 PASS, 1 FAIL, 2 usage error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

MODEL = "SPOT_V4_NATIVE_LEDGER_INDEPENDENT_VERIFIER_V1"
SEALED_GLOB = "native_pattern_lane_watch_receipts.part-*.jsonl"
ACTIVE_NAME = "native_pattern_lane_watch_receipts.jsonl"
MANIFEST_REL = "native_ledger_meta/segment_manifest.json"
ANCHOR_NAME = "native-ledger-manifest-anchor.json"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _jsonl_valid(path: Path) -> tuple[bool, int, str | None]:
    if not path.is_file():
        return False, 0, "MISSING_ACTIVE"
    if path.stat().st_size == 0:
        return True, 0, None
    data = path.read_bytes()
    if not data.endswith(b"\n"):
        return False, 0, "ACTIVE_NO_TRAILING_NEWLINE"
    count = 0
    for index, line in enumerate(data.splitlines(), start=1):
        try:
            json.loads(line)
        except ValueError:
            return False, count, f"ACTIVE_BAD_JSON_LINE:{index}"
        count += 1
    return True, count, None


def verify(root: Path, anchor_dir: Path | None = None) -> dict:
    problems: list[str] = []
    warnings: list[str] = []
    manifest_path = root / MANIFEST_REL
    if not manifest_path.is_file():
        return {"model": MODEL, "status": "FAIL",
                "problems": ["MANIFEST_MISSING"], "warnings": []}
    manifest_bytes = manifest_path.read_bytes()
    try:
        manifest = json.loads(manifest_bytes)
    except ValueError:
        return {"model": MODEL, "status": "FAIL",
                "problems": ["MANIFEST_UNREADABLE"], "warnings": []}
    entries = manifest.get("segments")
    if not isinstance(entries, list):
        return {"model": MODEL, "status": "FAIL",
                "problems": ["MANIFEST_SEGMENTS_MISSING"], "warnings": []}

    checked = 0
    records = 0
    for entry in entries:
        segment_id = str(entry.get("segment_id", ""))
        path = root / f"native_pattern_lane_watch_receipts.part-{segment_id}.jsonl"
        if not path.is_file():
            problems.append(f"SEGMENT_MISSING:{segment_id}")
            continue
        size = path.stat().st_size
        if int(entry.get("size_bytes", -1)) != size:
            problems.append(f"SEGMENT_SIZE_MISMATCH:{segment_id}")
        actual = sha256_file(path)
        if actual != entry.get("sha256"):
            problems.append(f"SEGMENT_SHA256_MISMATCH:{segment_id}")
        checked += 1

    manifest_names = {str(entry.get("segment_id")) for entry in entries}
    on_disk = {path.name.split(".part-")[1].split(".jsonl")[0]
               for path in root.glob(SEALED_GLOB)}
    for extra in sorted(on_disk - manifest_names):
        warnings.append(f"SEGMENT_NOT_IN_MANIFEST:{extra}")

    active_ok, active_records, active_problem = _jsonl_valid(root / ACTIVE_NAME)
    if not active_ok and active_problem:
        problems.append(active_problem)
    records = active_records

    anchor_doc = None
    if anchor_dir is not None:
        anchor_path = anchor_dir / ANCHOR_NAME
        if not anchor_path.is_file():
            warnings.append("ANCHOR_MISSING")
        else:
            try:
                anchor_doc = json.loads(anchor_path.read_bytes())
            except ValueError:
                problems.append("ANCHOR_UNREADABLE")
            if isinstance(anchor_doc, dict):
                expected_manifest = hashlib.sha256(manifest_bytes).hexdigest()
                if anchor_doc.get("manifest_sha256") not in (None, expected_manifest):
                    warnings.append("ANCHOR_MANIFEST_SHA_MISMATCH")
                anchor_segments = anchor_doc.get("segment_count")
                if isinstance(anchor_segments, int) and anchor_segments > len(entries):
                    problems.append("LEDGER_SHORTER_THAN_ANCHOR")
                elif isinstance(anchor_segments, int):
                    warnings.append(
                        f"ANCHOR_STALE:{len(entries) - anchor_segments}seg")

    return {
        "model": MODEL,
        "evaluated_at": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "root": str(root),
        "status": "FAIL" if problems else "PASS",
        "problems": problems,
        "warnings": warnings,
        "sealed_checked": checked,
        "sealed_manifest": len(entries),
        "active_records": records,
        "anchor_segment_count": (anchor_doc or {}).get("segment_count"),
        "ledger_write": False,
        "anchor_write": False,
        "paper_only": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--anchor-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    result = verify(args.root, args.anchor_dir)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
