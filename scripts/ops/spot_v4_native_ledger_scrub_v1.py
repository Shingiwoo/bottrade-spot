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

Tahap 1 (v1-compatible prefix check): with an anchor present, the scrub
recomputes `sha256(manifest[:anchor.segment_count])` and compares it with the
anchor's `manifest_sha256` and `last_segment_sha256`. A verified prefix plus a
longer ledger is reported as `PASS_GROWTH` (or `ANCHOR_STALE_DEEP` after 30
segments) instead of a generic anchor mismatch; a changed prefix is
`ALERT_PREFIX_TAMPERED`; a shorter ledger is
`ALERT_LEDGER_SHORTER_THAN_ANCHOR`. The anchor schema itself is unchanged.

`--advance-anchor` now guards magnitude and prefix as well: a shorter ledger or
a changed prefix is refused unless `--acknowledge-loss --loss-reason "..."` is
given, in which case the old anchor is archived and an append-only
`advance-receipts.jsonl` records the acknowledged loss. A corrupt anchor is
always refused, even with the acknowledgement flags.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import sys

from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as ledger

MODEL = "SPOT_V4_NATIVE_LEDGER_SCRUB_V1"

# Write guard: --init-manifest / --advance-anchor must not write production
# state when --root is a sandbox copy. Read-only scrubs are always allowed.
PRODUCTION_LEDGER_ROOT = Path("/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1")
PRODUCTION_ANCHOR_DIR = Path("/mnt/spot/research/ops_audit_receipts")
PRODUCTION_STATE_PREFIXES = (
    Path("/var/lib/bottrade-spot-ledger-scrub"),
    Path("/var/lib/bottrade-spot-ledger-health"),
    Path("/var/lib/bottrade-spot-ledger-backup"),
    Path("/var/lib/bottrade-spot-ledger-backup-remote"),
    Path("/mnt/spot"),
    Path("/var/lib/bottrade-spot-s8"),
)


def is_production_root(root: Path) -> bool:
    try:
        return Path(root).resolve() == PRODUCTION_LEDGER_ROOT.resolve()
    except OSError:
        return False


def _inside_production_state(path: Path) -> bool:
    try:
        resolved = Path(path).resolve()
    except OSError:
        return False
    return any(resolved == prefix or prefix in resolved.parents
               for prefix in PRODUCTION_STATE_PREFIXES)
ANCHOR = "native-ledger-manifest-anchor.json"
ADVANCE_RECEIPTS = "advance-receipts.jsonl"
DEEP_ANCHOR_GAP = 30


def _entries_sha256(entries: list) -> str:
    """Canonical digest of a manifest slice, byte-for-byte the v1 anchor form."""
    return hashlib.sha256(json.dumps(
        entries, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


def _document_sha256(document: dict) -> str:
    return hashlib.sha256(json.dumps(
        document, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")).hexdigest()


def _problem_segment(token) -> int | None:
    """Extract the 6-digit segment id from `PROBLEM:000001[:...]` tokens."""
    if not isinstance(token, str):
        return None
    for part in token.split(":")[1:]:
        if len(part) == 6 and part.isdigit():
            return int(part)
    return None


def _in_anchored_prefix(token, anchored: int) -> bool:
    number = _problem_segment(token)
    return number is not None and 1 <= number <= anchored


def _append_advance_receipt(directory: Path, receipt: dict) -> None:
    """Append one line to the anchor-directory audit trail (never rewritten)."""
    path = Path(directory) / ADVANCE_RECEIPTS
    payload = (json.dumps(receipt, sort_keys=True, separators=(",", ":"),
                          allow_nan=False) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        ledger._write_all(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)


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
          advance_anchor: bool = False, acknowledge_loss: bool = False,
          loss_reason: str | None = None, operator: str | None = None,
          deep_gap_segments: int = DEEP_ANCHOR_GAP) -> dict:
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
        anchor_state = None
        anchor_gap = None
        anchored = 0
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
                anchor_state = "INITIALIZED"
            elif not anchor:
                # Unreadable anchor: fail closed even with --advance-anchor. A
                # corrupted comparator must never be replaced by a fresh one.
                report["problems"].append("ANCHOR_UNREADABLE")
                report["problems"].append("ANCHOR_MISMATCH")
                anchor_state = "UNREADABLE"
            else:
                count = anchor.get("segment_count")
                if not isinstance(count, int) or count < 0:
                    report["problems"].append("ANCHOR_UNREADABLE")
                    report["problems"].append("ANCHOR_MISMATCH")
                    anchor_state = "UNREADABLE"
                else:
                    anchored = count
                    if count > len(entries):
                        # L5 on the compare path: the anchor commits to more
                        # segments than the ledger still has.
                        anchor_state = "LEDGER_SHORTER"
                    else:
                        # Tahap 1 keeps the v1 anchor schema: the anchor only
                        # stores the aggregate digest of `manifest[:count]`.
                        # Recomputing it proves no anchored entry was rewritten.
                        prefix_sha = _entries_sha256(entries[:count])
                        prefix_last = (entries[count - 1].get("sha256")
                                       if count else "")
                        if (prefix_sha == anchor.get("manifest_sha256")
                                and prefix_last == anchor.get("last_segment_sha256")
                                and anchor.get("ledger_root") == str(root)):
                            anchor_state = "PREFIX_VERIFIED"
                        elif report.get("manifest_initialized"):
                            # A rebuild stamps a fresh sealed_at, so an anchor
                            # mismatch is expected; keep the old refusal.
                            anchor_state = "MANIFEST_REBUILT"
                        else:
                            anchor_state = "PREFIX_CHANGED"
                    if anchor_state == "PREFIX_VERIFIED":
                        anchor_gap = len(entries) - count

            if advance_anchor:
                if anchor_state == "UNREADABLE":
                    report.update(
                        status="ADVANCE_REFUSED_ANCHOR_UNREADABLE",
                        reason="ADVANCE_REFUSED_ANCHOR_UNREADABLE")
                    return report
                if report["problems"]:
                    # The ledger itself is already bad; blaming the anchor would
                    # hide that, so keep the data problem as the reason.
                    report["problems"].append("ANCHOR_NOT_ADVANCED_DATA_INVALID")
                elif anchor_state == "MANIFEST_REBUILT":
                    report["problems"].append("ANCHOR_NOT_ADVANCED_MANIFEST_REBUILT")
                elif anchor_state in ("LEDGER_SHORTER", "PREFIX_CHANGED"):
                    refusal = ("ADVANCE_REFUSED_LEDGER_SHORTER"
                               if anchor_state == "LEDGER_SHORTER"
                               else "ADVANCE_REFUSED_PREFIX_CHANGED")
                    if not acknowledge_loss:
                        report.update(status=refusal, reason=refusal)
                        return report
                    if not loss_reason:
                        report.update(
                            status="ADVANCE_REFUSED_LOSS_REASON_REQUIRED",
                            reason="ADVANCE_REFUSED_LOSS_REASON_REQUIRED")
                        return report
                    archived = _archive_anchor(anchor_dir, anchor)
                    new_anchor = dict(
                        anchor_core, sealed_record_count=sealed_total,
                        record_count=total, scrubbed_at=ledger._utc_now())
                    _append_advance_receipt(anchor_dir, {
                        "at": ledger._utc_now(),
                        "old_segment_count": anchored,
                        "new_segment_count": len(entries),
                        "records_lost": max(
                            0, int(anchor.get("record_count") or 0) - total),
                        "prefix_mismatch_segments": (
                            max(0, anchored - len(entries))
                            if anchor_state == "LEDGER_SHORTER" else None),
                        "prefix_mismatch_localized": False,
                        "reason": loss_reason,
                        "operator": operator or getpass.getuser(),
                        "acknowledge_loss": True,
                        "old_anchor_sha256": _document_sha256(anchor),
                        "new_anchor_sha256": _document_sha256(new_anchor),
                    })
                    ledger._atomic_write_json(_anchor_path(anchor_dir), new_anchor)
                    report["anchor"] = str(_anchor_path(anchor_dir))
                    report["anchor_advanced"] = True
                    report["anchor_previous_archived"] = str(archived)
                    report["state_write"] = True
                    anchor_state = "ADVANCED"
                    anchor_gap = None
                elif anchor_state == "PREFIX_VERIFIED":
                    if any(anchor.get(key) != value
                           for key, value in anchor_core.items()):
                        archived = _archive_anchor(anchor_dir, anchor)
                        ledger._atomic_write_json(
                            _anchor_path(anchor_dir),
                            dict(anchor_core, sealed_record_count=sealed_total,
                                 record_count=total,
                                 scrubbed_at=ledger._utc_now()),
                        )
                        report["anchor"] = str(_anchor_path(anchor_dir))
                        report["anchor_advanced"] = True
                        report["anchor_previous_archived"] = str(archived)
                        report["state_write"] = True
                        anchor_state = "ADVANCED"
                        anchor_gap = None
                    else:
                        # Nothing to advance; explicit so a caller can tell the
                        # difference between "already current" and "never asked".
                        report["anchor_advanced"] = False
        if anchor_state == "MANIFEST_REBUILT" and not report["problems"]:
            report["problems"].append("ANCHOR_MISMATCH")
        if report["problems"]:
            if (anchor_state == "PREFIX_VERIFIED"
                    and any(_in_anchored_prefix(token, anchored)
                            for token in report["problems"])):
                # T3b/T3c: anchored bytes no longer match their sealed entry.
                report.update(status="ALERT_PREFIX_TAMPERED",
                              reason="PREFIX_TAMPERED")
            else:
                reason = ("MANIFEST_ANCHOR_MISMATCH"
                          if "ANCHOR_MISMATCH" in report["problems"]
                          else "MANIFEST_OR_SEGMENT_MISMATCH")
                report.update(status="INVALID", reason=reason)
        elif anchor_state == "LEDGER_SHORTER":
            report.update(
                status="ALERT_LEDGER_SHORTER_THAN_ANCHOR",
                reason=(f"ALERT_LEDGER_SHORTER_THAN_ANCHOR:"
                        f"{len(entries)}/{anchored}"))
        elif anchor_state == "PREFIX_CHANGED":
            report.update(status="ALERT_PREFIX_TAMPERED",
                          reason="PREFIX_TAMPERED")
        elif anchor_state == "PREFIX_VERIFIED" and anchor_gap:
            if anchor_gap >= deep_gap_segments:
                report.update(status="ANCHOR_STALE_DEEP",
                              reason=f"ANCHOR_STALE_DEEP:{anchor_gap}seg")
            else:
                report.update(status="PASS_GROWTH", reason="PASS_GROWTH")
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
    parser.add_argument("--acknowledge-loss", action="store_true",
                        help="allow --advance-anchor to accept a shorter ledger"
                             " or a changed prefix; requires --loss-reason")
    parser.add_argument("--loss-reason", default=None,
                        help="operator reason stored in advance-receipts.jsonl")
    parser.add_argument("--operator", default=None,
                        help="operator name stored in the advance receipt")
    parser.add_argument("--allow-non-production-writes", action="store_true",
                        help="permit a write from a sandbox --root (tests/drills)")
    args = parser.parse_args(argv)
    if args.advance_anchor and args.anchor_dir is None:
        parser.error("--advance-anchor requires --anchor-dir")
    if args.acknowledge_loss and not args.loss_reason:
        parser.error("--acknowledge-loss requires --loss-reason")
    writes = args.init_manifest or args.advance_anchor
    if writes and not args.allow_non_production_writes:
        sandbox_root = (not is_production_root(args.root)
                        and _inside_production_state(args.root))
        sandbox_anchor = (args.advance_anchor and args.anchor_dir is not None
                          and Path(args.anchor_dir).resolve()
                          == PRODUCTION_ANCHOR_DIR.resolve()
                          and not is_production_root(args.root))
        if sandbox_root or sandbox_anchor:
            parser.error("refusing to write production state from a sandbox "
                         "--root; pass --allow-non-production-writes for a "
                         "drill")
    report = scrub(args.root, args.init_manifest, args.anchor_dir,
                   args.advance_anchor, args.acknowledge_loss,
                   args.loss_reason, args.operator)
    print(json.dumps(report, sort_keys=True))
    # Growth and a deep-but-proven stale anchor are warnings, not failures. A
    # non-zero exit here would make the scheduled wrapper alert on them.
    return 0 if report["status"] in ("PASS", "PASS_GROWTH",
                                     "ANCHOR_STALE_DEEP") else 2


if __name__ == "__main__":
    sys.exit(main())
