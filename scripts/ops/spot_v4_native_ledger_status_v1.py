#!/usr/bin/env python3
"""Read-only status snapshot of the native WATCH ledger. No trading authority.

This tool never writes: it does not create `native_ledger_meta/`, does not
rebuild a missing manifest and does not touch the anchor. It only reads the
sealed-segment directory, the manifest document, the external anchor and the
scheduled-scrub `status.json`, so it is safe to run against production at any
time (including while the owner writer is appending).

Output is one JSON document on stdout. Capacity projections use the observed
inter-segment cadence measured from each sealed segment's `mtime_ns`, not from
`sealed_at`: the manifest rebuild during the A4b bootstrap rewrote `sealed_at`
for the first 65 segments, so daily seal buckets made the rate look ~2x faster
than the real rotation cadence.

Two windows (3 and 7 days) are measured independently. Gaps more than five
times a window's median are treated as an outage (for example the 21-day gap
between part-065 and part-066) and excluded; zero-length gaps from a bulk seal
are excluded too. The headline projection is the *earliest* date of the two
windows, and both windows plus the chosen `basis` are reported.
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
from screener_v33.spot_v4.native_watch_ledger_limits_v1 import (
    CAPACITY_ALARM_SEGMENTS,
    MAX_SEGMENTS,
)

MODEL = "SPOT_V4_NATIVE_LEDGER_STATUS_V1"
ANCHOR = "native-ledger-manifest-anchor.json"
DEFAULT_STATE = Path("/var/lib/bottrade-spot-ledger-scrub/status.json")

SHORT_WINDOW_DAYS = 3.0
LONG_WINDOW_DAYS = 7.0
MIN_GAPS = 3
OUTLIER_FACTOR = 5.0
NANOSECONDS_PER_DAY = 86_400_000_000_000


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


def _segment_mtime_ns(segment: Path, entry: dict | None) -> int | None:
    """Prefer the live segment mtime; the manifest pins the same value."""
    try:
        return segment.stat().st_mtime_ns
    except OSError:
        value = entry.get("mtime_ns") if isinstance(entry, dict) else None
        return value if isinstance(value, int) else None


def _window_rate(segments: list, entries: list, now: datetime.datetime,
                 window_days: float) -> dict:
    """Median inter-segment gap for rotations that finished in the window.

    A gap is the difference between consecutive sealed segments' `mtime_ns`.
    Only gaps whose *end* falls inside the window are considered, so the number
    tracks recent cadence rather than the whole history. Gaps over
    `OUTLIER_FACTOR` x the window median are outages and are excluded; zero
    gaps are bulk-seal artifacts and are excluded as well. Fewer than
    `MIN_GAPS` usable gaps is reported honestly as `insufficient_data` instead
    of extrapolating from one or two points.
    """
    cutoff_ns = int((now - datetime.timedelta(days=window_days)).timestamp()
                    * 1_000_000_000)
    gaps: list[int] = []
    zero_gaps = 0
    for index in range(1, len(segments)):
        previous_entry = entries[index - 1] if index - 1 < len(entries) else None
        current_entry = entries[index] if index < len(entries) else None
        previous = _segment_mtime_ns(segments[index - 1], previous_entry)
        current = _segment_mtime_ns(segments[index], current_entry)
        if previous is None or current is None or current < cutoff_ns:
            continue
        gap = current - previous
        if gap == 0:
            zero_gaps += 1
            continue
        if gap > 0:
            gaps.append(gap)
    result = {
        "window_days": window_days,
        "gap_count": len(gaps),
        "zero_gaps": zero_gaps,
        "outlier_gaps_excluded": 0,
        "median_gap_hours": None,
        "segments_per_day": None,
        "status": "insufficient_data",
    }
    if len(gaps) < MIN_GAPS:
        return result
    median = statistics.median(gaps)
    kept = [gap for gap in gaps if gap <= OUTLIER_FACTOR * median]
    result["outlier_gaps_excluded"] = len(gaps) - len(kept)
    if len(kept) < MIN_GAPS:
        return result
    median = statistics.median(kept)
    per_day = NANOSECONDS_PER_DAY / median
    result.update(
        median_gap_hours=round(median / 3_600_000_000_000, 4),
        segments_per_day=round(per_day, 6),
        status="ok",
    )
    return result


def _rate(segments: list, entries: list, now: datetime.datetime,
          short_days: float = SHORT_WINDOW_DAYS,
          long_days: float = LONG_WINDOW_DAYS) -> dict:
    windows = {
        f"{short_days:g}d": _window_rate(segments, entries, now, short_days),
        f"{long_days:g}d": _window_rate(segments, entries, now, long_days),
    }
    usable = [(name, window) for name, window in windows.items()
              if window["status"] == "ok"]
    if usable:
        # Earliest projected date == fastest observed cadence.
        basis = max(usable, key=lambda item: item[1]["segments_per_day"])[0]
    else:
        basis = "insufficient_data"
    return {
        "method": "median_inter_segment_gap",
        "timestamp_source": "segment_mtime_ns",
        "windows": windows,
        "basis": basis,
        "bulk_seal_detected": any(window["zero_gaps"] > 0
                                  for window in windows.values()),
    }


def _projection(current: int, target: int, per_day, now: datetime.datetime):
    if not per_day or per_day <= 0 or current >= target:
        return None
    days = (target - current) / per_day
    eta = now + datetime.timedelta(days=days)
    return {"target_segment": target, "days": round(days, 3),
            "date_utc": eta.replace(microsecond=0).isoformat().replace("+00:00", "Z")}


def _projections(current: int, rate: dict, now: datetime.datetime) -> dict:
    """Per target: headline (earliest) date, both windows, and the basis."""
    projections = {}
    for target in (CAPACITY_ALARM_SEGMENTS, MAX_SEGMENTS):
        by_window = {}
        for name, window in rate["windows"].items():
            if window["status"] != "ok":
                continue
            projected = _projection(current, target,
                                    window["segments_per_day"], now)
            if projected is not None:
                by_window[name] = projected
        if by_window:
            basis = min(by_window, key=lambda name: by_window[name]["days"])
            headline = by_window[basis]
            projections[str(target)] = {
                "target_segment": target,
                "date_utc": headline["date_utc"],
                "days": headline["days"],
                "basis": basis,
                "by_window": by_window,
            }
        else:
            projections[str(target)] = {
                "target_segment": target,
                "date_utc": None,
                "days": None,
                "basis": "insufficient_data",
                "by_window": {},
            }
    return projections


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
        "capacity_alarm_segments": CAPACITY_ALARM_SEGMENTS,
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
    short_days = min(SHORT_WINDOW_DAYS, rate_window_days)
    rate = _rate(segments, entries, now, short_days, rate_window_days)
    report["sealed_rate"] = rate
    report["projection"] = _projections(len(segments), rate, now)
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
