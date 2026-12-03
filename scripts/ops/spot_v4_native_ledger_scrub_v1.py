#!/usr/bin/env python3
"""Read-only scrub of the native WATCH ledger (manifest chain + receipt hashes).

Scheduled full verification lives here, outside the append hot path: the owner
writer trusts the seal performed once per segment plus the stat/hash-chain
manifest, and this tool is what re-proves the whole history.

Default mode never writes. `--init-manifest` is the one explicit write: it
creates or rebuilds `native_ledger_meta/segment_manifest.json` for the existing
sealed segments (used once after A4b lands on an already-rotated ledger).

`--advance-anchor` is the second explicit write, for a *legitimate* rotation:
the ledger data must scrub clean first (no problems at all), the previous
anchor is archived under `<anchor-dir>/anchors/`, and only then is the new
anchor written. Without it a rotated ledger keeps failing closed
(`MANIFEST_ANCHOR_MISMATCH`) forever, which is what D1 intended for tampering
but not for normal growth.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as ledger

MODEL = "SPOT_V4_NATIVE_LEDGER_SCRUB_V1"
ANCHOR = "native-ledger-manifest-anchor.json"


def _anchor_path(directory: Path) -> Path:
    return Path(directory) / ANCHOR


def _load_anchor(directory: Path) -> dict | None:
    """Return the stored anchor, None when absent, {} when unreadable.

    D1: a rebuilt manifest must be compared with the external anchor, otherwise
    deleting the manifest and editing a sealed segment would silently pass.
    """
    path = _anchor_path(directory)
    if not path.exists():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _archive_anchor(directory: Path, anchor: dict) -> Path:
    """Keep the superseded anchor byte-for-byte under `anchors/` before advancing.

    The archived copy is the evidence that the new anchor replaced a *known*
    state, so `--advance-anchor` never destroys the only external comparator.
    """
    stamp = ledger._utc_now().replace("-", "").replace(":", "")
    count = anchor.get("segment_count", "unknown")
    archive_dir = Path(directory) / "anchors"
    stem = f"{Path(ANCHOR).stem}-{stamp}-seg{count}"
    target = archive_dir / f"{stem}.json"
    suffix = 1
    while target.exists():
        target = archive_dir / f"{stem}-{suffix}.json"
        suffix += 1
    ledger._atomic_write_json(target, anchor)
    return target


def scrub(root: Path, init_manifest: bool = False, anchor_dir: Path | None = None,
          advance_anchor: bool = False) -> dict:
    root = Path(root)
    report = {
        "model": MODEL,
        "root": str(root),
        "authority": "OPERATIONS_READ_ONLY",
        "state_write": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "status": "PASS",
        "reason": None,
        "segment_count": 0,
        "record_count": 0,
        "problems": [],
    }
    try:
        segments = ledger._segments(root)
        report["segment_count"] = len(segments)
        manifest_present = ledger._manifest_path(root).exists()
        if not manifest_present and not init_manifest:
            report.update(status="INVALID", reason="MANIFEST_MISSING")
            return report
        manifest = ledger.load_segment_manifest(root, segments)
        if init_manifest and not manifest_present:
            report["state_write"] = True
            report["manifest_initialized"] = True
        entries = manifest["segments"]
        if len(entries) != len(segments):
            report.update(status="INVALID", reason="MANIFEST_SEGMENT_COUNT_MISMATCH")
            return report
        previous = ""
        total = 0
        for number, (entry, segment) in enumerate(zip(entries, segments), 1):
            if (entry.get("segment_id") != f"{number:06d}"
                    or entry.get("previous_segment_sha256") != previous):
                report["problems"].append(f"CHAIN_BROKEN:{number:06d}")
                continue
            with segment.open("rb") as stream:
                digest = hashlib.sha256(stream.read(ledger.MAX_BYTES + 1)).hexdigest()
            if entry.get("sha256") != digest:
                report["problems"].append(f"SHA256_MISMATCH:{number:06d}")
            try:
                verified = ledger._verify_segment(segment)
            except ValueError as exc:
                report["problems"].append(
                    f"RECEIPT_INVALID:{number:06d}:{exc}")
                previous = entry.get("sha256")
                continue
            for field in ("record_count", "size_bytes", "sha256",
                          "first_receipt_id", "last_receipt_id"):
                if entry.get(field) != verified[field]:
                    report["problems"].append(f"{field.upper()}_MISMATCH:{number:06d}")
            previous = entry.get("sha256")
            total += verified["record_count"]
        sealed_total = total
        active = root / ledger.ACTIVE
        if active.exists():
            total += len(list(ledger._iter_record_rows(active)))
        report["record_count"] = total
        # Hash the whole manifest chain, not only its head: a rebuilt manifest
        # must not be able to hide a change in an earlier sealed segment.
        manifest_sha = hashlib.sha256(json.dumps(
            entries, sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode()).hexdigest()
        anchor_core = {
            "model": "SPOT_V4_NATIVE_LEDGER_MANIFEST_ANCHOR_V1",
            "ledger_root": str(root),
            "segment_count": len(entries),
            "manifest_sha256": manifest_sha,
            "last_segment_sha256": previous,
            "last_segment_id": entries[-1]["segment_id"] if entries else "",
        }
        if anchor_dir is not None:
            anchor = _load_anchor(anchor_dir)
            if anchor is None:
                # First anchor: record it once. Later runs compare, never
                # overwrite, so a rebuilt manifest cannot launder tampering.
                ledger._atomic_write_json(
                    _anchor_path(anchor_dir),
                    dict(anchor_core, sealed_record_count=sealed_total,
                         record_count=total, scrubbed_at=ledger._utc_now()),
                )
                report["anchor"] = str(_anchor_path(anchor_dir))
                report["state_write"] = True
            elif not anchor:
                # Unreadable anchor: fail closed even with --advance-anchor. A
                # corrupted comparator must never be replaced by a fresh one.
                report["problems"].append("ANCHOR_UNREADABLE")
                report["problems"].append("ANCHOR_MISMATCH")
            elif any(anchor.get(key) != value
                     for key, value in anchor_core.items()):
                # Never advance over a manifest this run rebuilt: that is the
                # exact laundering path D1 exists to block.
                if not advance_anchor:
                    report["problems"].append("ANCHOR_MISMATCH")
                elif report["problems"]:
                    # The ledger itself is already bad; blaming the anchor would
                    # hide that, so keep the data problem as the reason.
                    report["problems"].append("ANCHOR_NOT_ADVANCED_DATA_INVALID")
                elif report.get("manifest_initialized"):
                    report["problems"].append("ANCHOR_MISMATCH")
                    report["problems"].append("ANCHOR_NOT_ADVANCED_MANIFEST_REBUILT")
                else:
                    archived = _archive_anchor(anchor_dir, anchor)
                    ledger._atomic_write_json(
                        _anchor_path(anchor_dir),
                        dict(anchor_core, sealed_record_count=sealed_total,
                             record_count=total, scrubbed_at=ledger._utc_now()),
                    )
                    report["anchor"] = str(_anchor_path(anchor_dir))
                    report["anchor_advanced"] = True
                    report["anchor_previous_archived"] = str(archived)
                    report["state_write"] = True
            elif advance_anchor:
                # Nothing to advance; explicit so a caller can tell the
                # difference between "already current" and "never asked".
                report["anchor_advanced"] = False
        if report["problems"]:
            reason = ("MANIFEST_ANCHOR_MISMATCH"
                      if "ANCHOR_MISMATCH" in report["problems"]
                      else "MANIFEST_OR_SEGMENT_MISMATCH")
            report.update(status="INVALID", reason=reason)
        return report
    except ValueError as exc:
        report.update(status="INVALID", reason=str(exc))
        return report
    except OSError as exc:
        report.update(status="UNAVAILABLE", reason=type(exc).__name__)
        return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only native WATCH ledger scrub; no trading authority")
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--init-manifest", action="store_true",
                        help="create/rebuild segment_manifest.json once (explicit write)")
    parser.add_argument("--anchor-dir", type=Path, default=None,
                        help="directory holding the manifest anchor: write once,"
                             " then compare (D1)")
    parser.add_argument("--advance-anchor", action="store_true",
                        help="after a clean scrub, archive the previous anchor"
                             " and write the current one (explicit write)")
    args = parser.parse_args(argv)
    if args.advance_anchor and args.anchor_dir is None:
        parser.error("--advance-anchor requires --anchor-dir")
    report = scrub(args.root, args.init_manifest, args.anchor_dir,
                   args.advance_anchor)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
