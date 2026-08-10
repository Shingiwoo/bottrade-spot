#!/usr/bin/env python3
from __future__ import annotations

"""Canonical READY-file adapter for SPOT V4 P4 forward shadow.

The adapter reads existing shadow-acceptance `hasil_ready_signal_v3_3.json`
files directly and never reads paper-outcome state.  An explicit cutover blocks
historical READY records.  Operationally, both the source READY file and the
READY timestamp itself must still be fresh; missed/stale signals are never
backfilled into the forward denominator.  For each signal id in the eligible
set, only the earliest canonical READY observation is emitted and only
whitelisted pre-outcome fields are copied.
"""

import argparse
import copy
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_CANONICAL_READY_FEED_ADAPTER_P4_V1"
SCHEMA_VERSION = "1.2.0"


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"READY_FILE_READ_FAILED:{path}:{type(exc).__name__}") from exc


def _ready_files(shadow_root: Path) -> list[Path]:
    paths = [
        run / "hasil_ready_signal_v3_3.json"
        for run in shadow_root.glob("run_*")
        if (run / "hasil_ready_signal_v3_3.json").is_file()
    ]
    return sorted(paths, key=lambda path: path.parent.name)


def _canonical_source(record: Mapping[str, Any]) -> Mapping[str, Any] | None:
    canonical = record.get("canonical_signal")
    source = canonical if isinstance(canonical, Mapping) else record
    if str(record.get("status") or "").upper() != "READY_SIGNAL" and str(source.get("event_type") or "").upper() != "READY_SIGNAL":
        return None
    return source


def _tp1_present(targets: Any) -> bool:
    if not isinstance(targets, list) or not targets:
        return False
    first = targets[0]
    if isinstance(first, Mapping):
        return first.get("price") not in (None, "")
    return first not in (None, "")


def adapt_ready_record(record: Mapping[str, Any], *, cutover_at: datetime) -> tuple[dict[str, Any] | None, str | None]:
    source = _canonical_source(record)
    if source is None:
        return None, "NOT_CANONICAL_READY"

    signal_id = str(source.get("signal_id") or record.get("signal_id") or "").strip()
    symbol = str(source.get("symbol") or record.get("symbol") or "").upper().strip()
    ready_at_raw = source.get("ready_at") or record.get("validated_at") or record.get("snapshot_as_of")
    ready_at = _ts(ready_at_raw)
    if not signal_id:
        return None, "SIGNAL_ID_REQUIRED"
    if not symbol:
        return None, "SYMBOL_REQUIRED"
    if ready_at is None:
        return None, "READY_AT_REQUIRED"
    if ready_at < cutover_at:
        return None, "BEFORE_CUTOVER"

    entry = source.get("entry_reference")
    zone = source.get("entry_zone")
    invalid = source.get("invalid_below")
    targets = source.get("targets")
    if entry in (None, "") or invalid in (None, "") or not isinstance(zone, list) or len(zone) != 2 or not _tp1_present(targets):
        return None, "CANONICAL_GEOMETRY_INCOMPLETE"

    generation_id = str(
        source.get("plan_generation_id")
        or source.get("rearm_generation_id")
        or source.get("generation_id")
        or f"SIGNAL-{signal_id}"
    )
    adapted = {
        "adapter_model": MODEL,
        "adapter_schema_version": SCHEMA_VERSION,
        "canonical_ready": True,
        "status": "READY_SIGNAL",
        "event_type": "READY_SIGNAL",
        "signal_id": signal_id,
        "generation_id": generation_id,
        "symbol": symbol,
        "trigger_at": ready_at.isoformat(),
        "ready_at": ready_at.isoformat(),
        "entry_reference": copy.deepcopy(entry),
        "entry_zone": copy.deepcopy(zone),
        "invalid_below": copy.deepcopy(invalid),
        "targets": copy.deepcopy(targets),
        "best_mode": source.get("best_mode") or record.get("best_mode") or record.get("watch_lane"),
        "mode": source.get("best_mode") or record.get("best_mode") or record.get("watch_lane"),
        "lane": source.get("lane") or record.get("watch_lane") or record.get("best_mode"),
        "support_resistance": copy.deepcopy(source.get("support_resistance") or record.get("support_resistance") or {}),
        "recent_impulse_phase": copy.deepcopy(source.get("recent_impulse_phase") or record.get("recent_impulse_phase") or {}),
        "atr_15m_pct": copy.deepcopy(source.get("atr_15m_pct") or record.get("atr_15m_pct")),
        "discovery_source": source.get("discovery_source") or record.get("discovery_source"),
        "discovery_sources": copy.deepcopy(source.get("discovery_sources") or record.get("discovery_sources") or []),
        "leader_rotation_confirmed": bool(source.get("leader_rotation_confirmed") or record.get("leader_rotation_confirmed")),
        "leader_evidence": copy.deepcopy(source.get("leader_evidence") or record.get("leader_evidence")),
        "trigger_timeframe": source.get("trigger_timeframe") or record.get("trigger_timeframe"),
        "trigger_closed_at": source.get("trigger_closed_at") or record.get("trigger_closed_at"),
        "plan_generation_id": source.get("plan_generation_id") or record.get("plan_generation_id"),
        "episode_id": source.get("episode_id") or record.get("episode_id"),
        "structure_valid": True,
        "trigger_valid": True,
        "p1_ranking_used": False,
        "source_ready_file": None,
        "source_ready_file_mtime": None,
        "adapter_observed_at": None,
        "ready_age_minutes_at_observation": None,
    }
    return adapted, None


def build_feed(
    *,
    shadow_root: Path,
    cutover_at: datetime,
    observed_at: datetime | None = None,
    max_ready_file_age_minutes: float | None = None,
    max_ready_age_minutes: float | None = None,
) -> dict[str, Any]:
    files = _ready_files(shadow_root)
    observed = observed_at or datetime.now(UTC)
    max_file_age_seconds = (
        max(0.0, float(max_ready_file_age_minutes)) * 60.0
        if max_ready_file_age_minutes is not None
        else None
    )
    max_ready_age_seconds = (
        max(0.0, float(max_ready_age_minutes)) * 60.0
        if max_ready_age_minutes is not None
        else None
    )
    first_by_signal: dict[str, dict[str, Any]] = {}
    rejected: dict[str, int] = {}
    scanned_records = 0
    eligible_file_count = 0

    for path in files:
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)
        file_age_seconds = (observed - mtime).total_seconds()
        if max_file_age_seconds is not None and (
            file_age_seconds < -60.0 or file_age_seconds > max_file_age_seconds
        ):
            rejected["STALE_READY_FILE_FOR_FORWARD_FREEZE"] = rejected.get("STALE_READY_FILE_FOR_FORWARD_FREEZE", 0) + 1
            continue
        eligible_file_count += 1
        payload = _load_json(path)
        if not isinstance(payload, list):
            rejected["READY_FILE_ROOT_NOT_LIST"] = rejected.get("READY_FILE_ROOT_NOT_LIST", 0) + 1
            continue
        for raw in payload:
            if not isinstance(raw, Mapping):
                continue
            scanned_records += 1
            adapted, reason = adapt_ready_record(raw, cutover_at=cutover_at)
            if adapted is None:
                reason = reason or "UNKNOWN_REJECT"
                rejected[reason] = rejected.get(reason, 0) + 1
                continue
            ready_at = _ts(adapted.get("ready_at"))
            ready_age_seconds = (observed - ready_at).total_seconds() if ready_at else float("inf")
            if max_ready_age_seconds is not None and (
                ready_age_seconds < -60.0 or ready_age_seconds > max_ready_age_seconds
            ):
                rejected["STALE_READY_SIGNAL_FOR_FORWARD_FREEZE"] = rejected.get("STALE_READY_SIGNAL_FOR_FORWARD_FREEZE", 0) + 1
                continue
            signal_id = str(adapted["signal_id"])
            if signal_id in first_by_signal:
                continue
            adapted["source_ready_file"] = str(path)
            adapted["source_ready_file_mtime"] = mtime.isoformat()
            adapted["adapter_observed_at"] = observed.isoformat()
            adapted["ready_age_minutes_at_observation"] = round(max(0.0, ready_age_seconds) / 60.0, 6)
            first_by_signal[signal_id] = adapted

    rows = sorted(
        first_by_signal.values(),
        key=lambda row: (str(row.get("trigger_at") or ""), str(row.get("signal_id") or "")),
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "read_only": True,
        "execution_effect": "NONE",
        "shadow_root": str(shadow_root),
        "cutover_at": cutover_at.isoformat(),
        "adapter_observed_at": observed.isoformat(),
        "max_ready_file_age_minutes": max_ready_file_age_minutes,
        "max_ready_age_minutes": max_ready_age_minutes,
        "ready_file_count": len(files),
        "eligible_ready_file_count": eligible_file_count,
        "scanned_record_count": scanned_records,
        "canonical_forward_ready_count": len(rows),
        "rejected_reason_counts": dict(sorted(rejected.items())),
        "rows": rows,
        "production_gate_change": "NO",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Adapt canonical shadow READY files to P4 pre-entry feed")
    parser.add_argument("--shadow-root", required=True)
    parser.add_argument("--cutover-at", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--summary-out", default="")
    parser.add_argument(
        "--max-ready-file-age-minutes",
        type=float,
        default=5.0,
        help="Fail-closed file freshness window; stale READY files are never backfilled.",
    )
    parser.add_argument(
        "--max-ready-age-minutes",
        type=float,
        default=10.0,
        help="Fail-closed READY timestamp freshness; old repeated READY signals are excluded.",
    )
    args = parser.parse_args()

    cutover = _ts(args.cutover_at)
    if cutover is None:
        raise RuntimeError("CUTOVER_AT_INVALID")
    shadow_root = Path(args.shadow_root)
    if not shadow_root.is_dir():
        raise RuntimeError(f"SHADOW_ROOT_NOT_FOUND:{shadow_root}")
    report = build_feed(
        shadow_root=shadow_root,
        cutover_at=cutover,
        observed_at=datetime.now(UTC),
        max_ready_file_age_minutes=max(0.0, args.max_ready_file_age_minutes),
        max_ready_age_minutes=max(0.0, args.max_ready_age_minutes),
    )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report["rows"], ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    if args.summary_out:
        summary = Path(args.summary_out)
        summary.parent.mkdir(parents=True, exist_ok=True)
        summary.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"CUTOVER_AT={report['cutover_at']}")
    print(f"ADAPTER_OBSERVED_AT={report['adapter_observed_at']}")
    print(f"MAX_READY_FILE_AGE_MINUTES={report['max_ready_file_age_minutes']}")
    print(f"MAX_READY_AGE_MINUTES={report['max_ready_age_minutes']}")
    print(f"READY_FILE_COUNT={report['ready_file_count']}")
    print(f"ELIGIBLE_READY_FILE_COUNT={report['eligible_ready_file_count']}")
    print(f"SCANNED_RECORD_COUNT={report['scanned_record_count']}")
    print(f"CANONICAL_FORWARD_READY_COUNT={report['canonical_forward_ready_count']}")
    print("REJECTED_REASON_COUNTS=" + json.dumps(report["rejected_reason_counts"], sort_keys=True))
    print(f"FEED_OUTPUT={output}")
    print("PRODUCTION_GATE_CHANGE=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
