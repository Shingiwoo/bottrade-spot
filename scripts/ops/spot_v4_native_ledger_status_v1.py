#!/usr/bin/env python3
"""Read-only status snapshot of the native WATCH ledger. No trading authority.

This tool never writes: it does not create `native_ledger_meta/`, does not
rebuild a missing manifest and does not touch the anchor. It only reads the
sealed-segment directory, the manifest document, the external anchor and the
scheduled-scrub `status.json`, so it is safe to run against production at any
time (including while the owner writer is appending).

Output is one JSON document on stdout. Capacity projections use the observed
sealed-segment rate over the last `--rate-window-days` (default 7).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
from pathlib import Path
import statistics
import sys

from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as ledger
from screener_v33.spot_v4.native_watch_ledger_limits_v1 import MAX_SEGMENTS

MODEL = "SPOT_V4_NATIVE_LEDGER_STATUS_V1"
ANCHOR = "native-ledger-manifest-anchor.json"
DEFAULT_STATE = Path("/var/lib/bottrade-spot-ledger-scrub/status.json")


def _parse_time(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)
    return parsed.astimezone(datetime.timezone.utc)


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None


def _manifest_summary(root: Path) -> dict:
    path = root / ledger.META_DIR / ledger.MANIFEST
    if not path.exists():
        return {"present": False, "path": str(path)}
    try:
        raw = path.read_bytes()
        document = json.loads(raw)
    except (OSError, ValueError, UnicodeError) as exc:
        return {"present": True, "path": str(path),
                "readable": False, "error": type(exc).__name__}
    entries = document.get("segments") if isinstance(document, dict) else None
    if not isinstance(entries, list):
        return {"present": True, "path": str(path), "readable": False,
                "error": "SEGMENTS_NOT_A_LIST"}
    canonical = json.dumps(
        entries, sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return {
        "present": True,
        "path": str(path),
        "readable": True,
        "size_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "segment_count": len(entries),
        "manifest_sha256": hashlib.sha256(canonical).hexdigest(),
        "sealed_record_count": sum(
            int(entry.get("record_count") or 0) for entry in entries
            if isinstance(entry, dict)),
        "entries": entries,
    }


def _active_summary(root: Path) -> dict:
    active = root / ledger.ACTIVE
    if not active.exists():
        return {"present": False, "path": str(active),
                "size_bytes": 0, "record_count": 0}
    try:
        meta = active.lstat()
        contents = active.read_bytes()
    except OSError as exc:
        return {"present": True, "path": str(active),
                "error": type(exc).__name__}
    terminated = contents.split(b"\n")
    rows = terminated[:-1]
    tail = terminated[-1]
    return {
        "present": True,
        "path": str(active),
        "size_bytes": meta.st_size,
        "record_count": len([row for row in rows if row.strip()]),
        "unterminated_tail_bytes": len(tail),
    }


def _anchor_summary(anchor_dir: Path | None, segment_count: int) -> dict:
    if anchor_dir is None:
        return {"present": False}
    path = Path(anchor_dir) / ANCHOR
    document = _read_json(path)
    if document is None:
        return {"present": path.exists(), "path": str(path),
                "readable": False}
    anchor_segment = document.get("segment_count")
    gap = None
    if isinstance(anchor_segment, int):
        gap = max(0, segment_count - anchor_segment)
    return {
        "present": True,
        "path": str(path),
        "readable": True,
        "segment": anchor_segment,
        "gap": gap,
        "scrubbed_at": document.get("scrubbed_at"),
        "manifest_sha256": document.get("manifest_sha256"),
        "last_segment_sha256": document.get("last_segment_sha256"),
        "record_count": document.get("record_count"),
    }


def _rate(entries: list, now: datetime.datetime, window_days: float) -> dict:
    """Mean and median daily seal rate over the window.

    The mean is distorted by one-off bulk seals (the A4b manifest bootstrap
    sealed 66 segments in one instant), so the projection uses the median of
    the days that actually sealed a segment. `bulk_seal_detected` makes that
    substitution explicit instead of hiding it.
    """
    cutoff = now - datetime.timedelta(days=window_days)
    per_day_counts: dict[str, int] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        sealed = _parse_time(entry.get("sealed_at"))
        if sealed is not None and sealed >= cutoff:
            day = sealed.date().isoformat()
            per_day_counts[day] = per_day_counts.get(day, 0) + 1
    sealed_total = sum(per_day_counts.values())
    mean = sealed_total / window_days if window_days > 0 else None
    daily = sorted(per_day_counts.values())
    median = statistics.median(daily) if daily else None
    bulk = bool(daily) and median is not None and max(daily) > 3 * median
    return {
        "window_days": window_days,
        "sealed_in_window": sealed_total,
        "segments_per_day": round(mean, 6) if mean is not None else None,
        "daily_counts": dict(sorted(per_day_counts.items())),
        "median_segments_per_day": median,
        "bulk_seal_detected": bulk,
        "projection_basis": "median_daily_window" if median else "none",
    }


def _projection(current: int, target: int, per_day, now: datetime.datetime):
    if not per_day or per_day <= 0 or current >= target:
        return None
    days = (target - current) / per_day
    eta = now + datetime.timedelta(days=days)
    return {"target_segment": target, "days": round(days, 3),
            "date_utc": eta.replace(microsecond=0).isoformat().replace("+00:00", "Z")}


def collect(root: Path, anchor_dir: Path | None = None,
            state_path: Path | None = DEFAULT_STATE,
            rate_window_days: float = 7.0) -> dict:
    root = Path(root)
    now = datetime.datetime.now(datetime.timezone.utc)
    report = {
        "model": MODEL,
        "authority": "OPERATIONS_READ_ONLY",
        "ledger_root": str(root),
        "generated_at": now.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "writes": False,
        "state_write": False,
        "anchor_write": False,
        "capacity_alarm_segments": 410,
        "max_segments": MAX_SEGMENTS,
        "problems": [],
    }
    try:
        segments = ledger._segments(root)
    except (ValueError, OSError) as exc:
        report["problems"].append(f"SEGMENTS_UNREADABLE:{exc}")
        segments = []
    report["segment_count"] = len(segments)
    active = _active_summary(root)
    report["active"] = {key: active.get(key) for key in
                        ("present", "size_bytes", "record_count",
                         "unterminated_tail_bytes", "error") if key in active}
    manifest = _manifest_summary(root)
    entries = manifest.pop("entries", [])
    report["manifest"] = manifest
    if not manifest.get("present"):
        report["problems"].append("MANIFEST_MISSING")
    elif not manifest.get("readable"):
        report["problems"].append("MANIFEST_UNREADABLE")
    elif manifest.get("segment_count") != len(segments):
        report["problems"].append("MANIFEST_SEGMENT_COUNT_MISMATCH")
    report["sealed_record_count"] = manifest.get("sealed_record_count", 0)
    reported_active = active.get("record_count", 0)
    report["record_count"] = report["sealed_record_count"] + reported_active
    report["active_record_count"] = reported_active
    if active.get("unterminated_tail_bytes"):
        report["problems"].append("ACTIVE_UNTERMINATED_TAIL")
    report["anchor"] = _anchor_summary(anchor_dir, len(segments))
    report["capacity_used_percent"] = round(
        100.0 * len(segments) / MAX_SEGMENTS, 3) if MAX_SEGMENTS else None
    rate = _rate(entries, now, rate_window_days)
    report["sealed_rate"] = rate
    basis_rate = rate["median_segments_per_day"] or rate["segments_per_day"]
    report["projection"] = {
        str(target): _projection(len(segments), target, basis_rate, now)
        for target in (410, 512)
    }
    if state_path is not None:
        state = _read_json(Path(state_path))
        if state is None:
            report["last_scrub"] = {"present": False, "path": str(state_path)}
        else:
            report["last_scrub"] = {
                "present": True,
                "path": str(state_path),
                "level": state.get("level"),
                "status": state.get("status"),
                "reasons": state.get("reasons"),
                "problems": state.get("problems"),
                "segment_count": state.get("segment_count"),
                "record_count": state.get("record_count"),
                "anchor_segment_gap": state.get("anchor_segment_gap"),
                "evaluated_at": state.get("evaluated_at"),
                "notification": state.get("notification"),
            }
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only native WATCH ledger status; never writes")
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--anchor-dir", type=Path, default=None)
    parser.add_argument("--state-file", type=Path, default=DEFAULT_STATE,
                        help="scheduled-scrub status.json (read-only)")
    parser.add_argument("--rate-window-days", type=float, default=7.0)
    args = parser.parse_args(argv)
    report = collect(args.root, args.anchor_dir, args.state_file,
                     args.rate_window_days)
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
