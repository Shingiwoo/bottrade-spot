#!/usr/bin/env python3
from __future__ import annotations

"""Publish a stable, causal Spot V4 research feed from immutable P4F snapshots.

The publisher owns BS-internal parsing. Consumers must only depend on this
versioned contract and must never scan ``paper/frozen`` directly.
"""

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_RESEARCH_SIGNAL_FEED_V2"
SCHEMA_VERSION = "2.0.0"
ADAPTER_VERSION = "SPOT_V4_RESEARCH_SIGNAL_ADAPTER_V2"
SOURCE_CONTRACT_VERSION = "SPOT_V4_FORWARD_PRE_ENTRY_FROZEN_SHADOW_P4_V1"

FORBIDDEN_KEYS = {
    "outcome",
    "terminal_reason",
    "highest_tp_hit",
    "first_unreached_tp",
    "mfe_pct",
    "mae_pct",
    "future_candles",
    "settlement",
    "last_checked_at",
    "terminal_at",
}


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"P4F_READ_FAILED:{path}:{type(exc).__name__}") from exc


def _parse_ts(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise RuntimeError(f"{field}:TIMESTAMP_REQUIRED")
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise RuntimeError(f"{field}:TIMESTAMP_INVALID") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise RuntimeError(f"{field}:TIMESTAMP_TIMEZONE_REQUIRED")
    return parsed.astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    temp.replace(path)


def _target_prices(raw_targets: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_targets, list) or not raw_targets:
        raise RuntimeError("TARGETS_REQUIRED")
    targets: list[dict[str, Any]] = []
    for index, target in enumerate(raw_targets, start=1):
        if not isinstance(target, Mapping) or target.get("price") in (None, ""):
            raise RuntimeError(f"TARGET_{index}_INVALID")
        targets.append({
            "level": int(target.get("level") or index),
            "price": target["price"],
            "kind": target.get("kind"),
            "source": target.get("source"),
        })
    return targets


def adapt_p4f(snapshot: Mapping[str, Any], *, producer_git_sha: str) -> dict[str, Any]:
    source_version = str(snapshot.get("version") or "")
    if source_version != SOURCE_CONTRACT_VERSION:
        raise RuntimeError("P4F_SOURCE_CONTRACT_MISMATCH")
    if snapshot.get("valid") is not True:
        raise RuntimeError("P4F_NOT_VALID")
    if snapshot.get("execution_effect") != "NONE":
        raise RuntimeError("P4F_EXECUTION_EFFECT_UNSAFE")
    if snapshot.get("ready_mutated") is not False:
        raise RuntimeError("P4F_READY_MUTATED")
    if snapshot.get("outcome_fields_present_at_freeze") not in ([], tuple()):
        raise RuntimeError("P4F_OUTCOME_PRESENT_AT_FREEZE")

    source_signal_id = str(snapshot.get("signal_id") or "").strip()
    generation_id = str(snapshot.get("generation_id") or "").strip()
    symbol = str(snapshot.get("symbol") or "").strip().upper()
    if not source_signal_id or not generation_id or not symbol:
        raise RuntimeError("P4F_IDENTITY_INCOMPLETE")

    signal_at = _parse_ts(snapshot.get("trigger_at"), "trigger_at")
    ready_at = _parse_ts(snapshot.get("frozen_at"), "frozen_at")
    entry = snapshot.get("entry_reference")
    entry_zone = snapshot.get("entry_zone")
    invalidation = snapshot.get("invalid_below")
    if entry in (None, "") or invalidation in (None, ""):
        raise RuntimeError("P4F_GEOMETRY_INCOMPLETE")
    if not isinstance(entry_zone, list) or len(entry_zone) != 2:
        raise RuntimeError("P4F_ENTRY_ZONE_REQUIRED")

    ladder = snapshot.get("p2_target_ladder")
    if not isinstance(ladder, Mapping):
        raise RuntimeError("P4F_TARGET_LADDER_REQUIRED")
    targets = _target_prices(ladder.get("targets"))
    target_profile = ladder.get("target_profile") if isinstance(ladder.get("target_profile"), Mapping) else {}

    row = {
        "adapter_model": MODEL,
        "adapter_schema_version": SCHEMA_VERSION,
        "adapter_version": ADAPTER_VERSION,
        "source_contract_version": SOURCE_CONTRACT_VERSION,
        "producer_git_sha": producer_git_sha,
        "signal_plane": "RESEARCH",
        "signal_eligibility": "RESEARCH",
        "execution_mode_eligibility": ["SIMULATE"],
        "execution_effect": "NONE",
        "canonical_execution_eligible": False,
        "signal_id": f"RESEARCH::{source_signal_id}",
        "source_signal_id": source_signal_id,
        "source_generation_id": generation_id,
        "generation_id": generation_id,
        "source_snapshot_id": str(snapshot.get("snapshot_id") or ""),
        "symbol": symbol,
        "side": str(snapshot.get("side") or "LONG").upper(),
        "signal_at": _iso(signal_at),
        "ready_at": _iso(ready_at),
        "strategy": snapshot.get("strategy_id") or snapshot.get("strategy"),
        "profile": target_profile.get("profile"),
        "trigger_tf": snapshot.get("trigger_timeframe") or snapshot.get("trigger_tf"),
        "trigger_closed_at": _iso(signal_at),
        "entry": entry,
        "entry_reference": entry,
        "entry_zone": list(entry_zone),
        "invalidation": invalidation,
        "invalid_below": invalidation,
        "targets": targets,
        "target_count": len(targets),
        "risk_pct": ladder.get("risk_pct"),
    }
    encoded = json.dumps(row, sort_keys=True)
    if any(f'"{key}"' in encoded for key in FORBIDDEN_KEYS):
        raise RuntimeError("FORBIDDEN_FIELD_INTERNAL_ERROR")
    return row


def build_feed(*, frozen_dir: Path, cutover_at: datetime, producer_git_sha: str, generated_at: datetime) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    historical_excluded = 0
    rejected: dict[str, int] = {}
    seen: set[str] = set()

    for path in sorted(frozen_dir.glob("P4F-*.json")):
        raw = _load_json(path)
        if not isinstance(raw, Mapping):
            rejected["P4F_NOT_MAPPING"] = rejected.get("P4F_NOT_MAPPING", 0) + 1
            continue
        try:
            row = adapt_p4f(raw, producer_git_sha=producer_git_sha)
            signal_at = _parse_ts(row["signal_at"], "signal_at")
        except RuntimeError as exc:
            key = str(exc).split(":", 1)[0]
            rejected[key] = rejected.get(key, 0) + 1
            continue
        if signal_at < cutover_at:
            historical_excluded += 1
            continue
        identity = row["source_signal_id"]
        if identity in seen:
            raise RuntimeError(f"DUPLICATE_SOURCE_SIGNAL_ID:{identity}")
        seen.add(identity)
        rows.append(row)

    rows.sort(key=lambda row: (row["signal_at"], row["source_signal_id"]))
    latest_signal_at = rows[-1]["signal_at"] if rows else None
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "adapter_version": ADAPTER_VERSION,
        "source_contract_version": SOURCE_CONTRACT_VERSION,
        "producer_git_sha": producer_git_sha,
        "generated_at": _iso(generated_at),
        "cutover_at": _iso(cutover_at),
        "latest_signal_at": latest_signal_at,
        "signal_plane": "RESEARCH",
        "execution_mode_eligibility": ["SIMULATE"],
        "execution_effect": "NONE",
        "canonical_execution_eligible": False,
        "source_signal_count": len(rows),
        "historical_excluded_count": historical_excluded,
        "rejected_reason_counts": dict(sorted(rejected.items())),
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish durable Spot V4 research feed V2")
    parser.add_argument("--frozen-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--summary-out", type=Path)
    parser.add_argument("--cutover-at", required=True)
    parser.add_argument("--producer-git-sha", required=True)
    args = parser.parse_args()

    cutover_at = _parse_ts(args.cutover_at, "cutover_at")
    generated_at = datetime.now(UTC)
    report = build_feed(
        frozen_dir=args.frozen_dir,
        cutover_at=cutover_at,
        producer_git_sha=args.producer_git_sha.strip(),
        generated_at=generated_at,
    )
    _atomic_json(args.output, report)
    if args.summary_out:
        summary = {key: value for key, value in report.items() if key != "rows"}
        _atomic_json(args.summary_out, summary)

    print(f"MODEL={MODEL}")
    print(f"SCHEMA_VERSION={SCHEMA_VERSION}")
    print(f"SOURCE_SIGNAL_COUNT={report['source_signal_count']}")
    print(f"HISTORICAL_EXCLUDED_COUNT={report['historical_excluded_count']}")
    print(f"LATEST_SIGNAL_AT={report['latest_signal_at'] or ''}")
    print("EXECUTION_EFFECT=NONE")
    print("CANONICAL_EXECUTION_ELIGIBLE=FALSE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
