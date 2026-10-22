#!/usr/bin/env python3
"""Capital Rotation 1H/D1 operator review inventory (STRICTLY READ-ONLY).

Candle snapshots, manifest states, and event archive storage eligibility are
observed here. This tool deliberately has NO historical writer or deploy path.
"""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.spot_v4_capital_rotation_rolling_health_v1 import (
    DEFAULT_ROOT, DEFAULT_RUNTIME_ROOT, build_report,
)
from scripts.spot_v4_capital_rotation_event_archive_v1 import (
    DEFAULT_ROOT as DEFAULT_EVENT_ROOT, plan as archive_copy_preview,
)

MODEL = "SPOT_V4_CR_RECOVERY_RELEASE_PREFLIGHT_V1"
SYMBOL_RE = re.compile(r"^[A-Z0-9]{2,30}USDT$")
MAX_SYMBOLS = 10


def _symbol_check(symbols: tuple[str, ...]) -> None:
    if not 1 <= len(symbols) <= MAX_SYMBOLS or len(set(symbols)) != len(symbols):
        raise ValueError("SYMBOLS_MUST_BE_UNIQUE_1_TO_10")
    if any(not SYMBOL_RE.fullmatch(s) for s in symbols):
        raise ValueError("SYMBOL_PAIR_INVALID")


def summarize(report: dict[str, Any], archive: dict[str, Any],
              *, symbols: tuple[str, ...]) -> dict[str, Any]:
    """No authorizes: every proposed slice requires an independent signed writer."""
    _symbol_check(symbols)
    anchors: dict[str, dict[str, Any]] = {}
    blockers = []
    total_bars = 0
    for symbol in symbols:
        if symbol not in report["anchors"]:
            raise ValueError("MISSING_ANCHOR_IN_REPORT:" + symbol)
        anchors[symbol] = {}
        for interval in ("1d", "1h"):
            entry = report["anchors"][symbol][interval]
            status = entry["recovery_status"]
            coverage = entry["rolling_coverage"]
            remaining = int(coverage["missing_bars"])
            total_bars += remaining
            chunks = entry["catch_up_preview"].get("windows", [])
            first = chunks[0] if status == "TAIL_GAP_PREVIEW" and chunks else None
            source_failures = int(entry["source_failures"])
            failure_review = entry.get("source_failure_review") or {
                "covered": 0, "unresolved": source_failures,
            }
            unresolved = int(failure_review["unresolved"])
            if first and (first["from_utc"] != coverage["first_missing_open_utc"]
                          or unresolved):
                status = "HOLD_INCONSISTENT_FIRST_MISSING"
                first = None
            if status not in ("CURRENT", "TAIL_GAP_PREVIEW"):
                blockers.append(f"{symbol}:{interval}:{status}")
            if status == "TAIL_GAP_PREVIEW" and not first:
                blockers.append(f"{symbol}:{interval}:NO_SAFE_TRANCHE")
            anchors[symbol][interval] = {
                "status": status,
                "manifest_last_open_utc": entry["manifest_last_utc"],
                "normalized_last_open_utc": coverage["latest_normalized_open_utc"],
                "first_missing_open_utc": coverage["first_missing_open_utc"],
                "missing_closed_bars": remaining,
                "first_tranche": first,
                "remaining_after_first_tranche": remaining - int(first["bars"]) if first else remaining,
                "source_failures": source_failures,
                "historical_failures_covered": int(failure_review["covered"]),
                "unresolved_source_failures": unresolved,
                "execution_allowed": False,
                "writer": "GUARDED_D1_OPERATOR" if interval == "1d"
                          else "GUARDED_1H_OPERATOR_NOT_YET_APPROVED",
            }
    return {
        "model": MODEL,
        "as_of_utc": report["as_of_utc"],
        "mode": "READ_ONLY_RELEASE_PREFLIGHT",
        "decision_authority": "NONE",
        "execution_allowed": False,
        "auto_backfill_enabled": False,
        "auto_archive_copy_enabled": False,
        "live_order_changes": False,
        "total_missing_bars": total_bars,
        "history_health": report["health"],
        "data_warnings": blockers,
        "anchors": anchors,
        "archive_copy": {
            "eligible_at_storage_preview": archive["eligible"],
            "available_gib": archive["available_gib"],
            "blocked_reasons": archive["blocked_reasons"],
            "source_size": archive["source_size"],
            "segments_completed": archive["segments_completed"],
            "proposed_segment_start": archive["start"],
            "proposed_segment_end": archive["end"],
            "active_log_rotate": False,
            "reclaim_disk_bytes": 0,
            "execution_allowed": False,
        },
        "operator_prerequisites": [
            "INDEPENDENT_EXACT_SHA_RELEASE_REVIEW",
            "D1_ROOT_TRANCHE_OPERATOR_APPROVAL_AND_BACKUP",
            "NEW_EQUIVALENTLY_GUARDED_1H_OPERATOR_APPROVAL_AND_BACKUP",
            "EXACT_PAIR_DELIST_PREFLIGHT",
            "POST_WRITE_NORMALIZED_CLOSED_BAR_AND_MANIFEST_VERIFICATION",
            "EVENT_COPY_READER_INVENTORY_BEFORE_ANY_TRUE_ROTATION",
        ],
    }


def build_preview(*, data_root: Path, runtime_root: Path,
                  event_root: Path, now: datetime,
                  symbols: tuple[str, ...] = ("BTCUSDT", "ETHUSDT")) -> dict[str, Any]:
    _symbol_check(symbols)
    if now.tzinfo is None:
        raise ValueError("UTC_TIMEZONE_REQUIRED")
    snapshot = build_report(data_root, now.astimezone(UTC), days=120,
                            anchors=symbols, runtime_root=runtime_root)
    archive = archive_copy_preview(event_root)
    return summarize(snapshot, archive, symbols=symbols)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--event-root", type=Path, default=DEFAULT_EVENT_ROOT)
    parser.add_argument("--symbols", nargs="+", default=["BTCUSDT", "ETHUSDT"])
    parser.add_argument("--as-of-utc", help="Fixture clock for read-only reports")
    options = parser.parse_args()
    now = (datetime.fromisoformat(options.as_of_utc.replace("Z", "+00:00"))
           if options.as_of_utc else datetime.now(UTC))
    data = build_preview(data_root=options.data_root,
                         runtime_root=options.runtime_root,
                         event_root=options.event_root,
                         now=now, symbols=tuple(options.symbols))
    print(json.dumps(data, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
