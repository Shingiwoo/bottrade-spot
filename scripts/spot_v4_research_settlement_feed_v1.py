#!/usr/bin/env python3
from __future__ import annotations

"""Publish a stable post-entry settlement/outcome contract for Spot V4 research.

This contract is intentionally separate from SPOT_V4_RESEARCH_SIGNAL_FEED_V2.
Only BOTTRADE-SPOT parses internal frozen/settlement artifacts. Downstream
consumers join by stable source_signal_id/generation_id and never read P4F
internals directly.
"""

import argparse
import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_RESEARCH_SETTLEMENT_FEED_V1"
SCHEMA_VERSION = "1.0.0"
ADAPTER_VERSION = "SPOT_V4_RESEARCH_SETTLEMENT_ADAPTER_V1"
SOURCE_CONTRACT_VERSION = "SPOT_V4_FORWARD_PRE_ENTRY_FROZEN_SHADOW_P4_V1"
SIGNAL_FEED_MODEL = "SPOT_V4_RESEARCH_SIGNAL_FEED_V2"


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"JSON_READ_FAILED:{path}:{type(exc).__name__}") from exc


def _parse_ts(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise RuntimeError(f"{field}:TIMESTAMP_REQUIRED")
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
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


def _sha256_json(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _as_float(value: Any, field: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"{field}:NUMBER_REQUIRED") from exc
    if not (result == result and abs(result) != float("inf")):
        raise RuntimeError(f"{field}:NUMBER_INVALID")
    return result


def _adapt_pair(*, frozen: Mapping[str, Any], settlement: Mapping[str, Any], producer_git_sha: str) -> dict[str, Any]:
    if frozen.get("version") != SOURCE_CONTRACT_VERSION:
        raise RuntimeError("FROZEN_SOURCE_CONTRACT_MISMATCH")
    if settlement.get("version") != SOURCE_CONTRACT_VERSION:
        raise RuntimeError("SETTLEMENT_SOURCE_CONTRACT_MISMATCH")
    if frozen.get("execution_effect") != "NONE" or settlement.get("execution_effect") != "NONE":
        raise RuntimeError("EXECUTION_EFFECT_UNSAFE")
    if settlement.get("finalized") is not True or settlement.get("scored") is not True:
        raise RuntimeError("SETTLEMENT_NOT_FINALIZED_SCORED")

    snapshot_id = str(frozen.get("snapshot_id") or "").strip()
    if not snapshot_id or str(settlement.get("snapshot_id") or "").strip() != snapshot_id:
        raise RuntimeError("SNAPSHOT_ID_MISMATCH")
    frozen_fp = str(frozen.get("source_fingerprint") or "").strip()
    if not frozen_fp or str(settlement.get("frozen_source_fingerprint") or "").strip() != frozen_fp:
        raise RuntimeError("FROZEN_FINGERPRINT_MISMATCH")

    source_signal_id = str(frozen.get("signal_id") or "").strip()
    generation_id = str(frozen.get("generation_id") or "").strip()
    symbol = str(frozen.get("symbol") or "").strip().upper()
    if not source_signal_id or not generation_id or not symbol:
        raise RuntimeError("IDENTITY_INCOMPLETE")

    signal_at = _parse_ts(frozen.get("trigger_at"), "trigger_at")
    evaluated_at = _parse_ts(settlement.get("evaluated_at"), "evaluated_at")
    resolution = settlement.get("canonical_resolution")
    benchmark = settlement.get("benchmark")
    if not isinstance(resolution, Mapping) or not isinstance(benchmark, Mapping):
        raise RuntimeError("SETTLEMENT_PAYLOAD_INCOMPLETE")
    if resolution.get("resolved") is not True:
        raise RuntimeError("SETTLEMENT_NOT_RESOLVED")

    canonical_outcome = str(benchmark.get("canonical_outcome") or resolution.get("state") or "").strip().upper()
    if canonical_outcome not in {"TP1_FIRST", "STOP_FIRST"}:
        raise RuntimeError("CANONICAL_OUTCOME_UNSUPPORTED")
    outcome_class = "TP1_PLUS" if canonical_outcome == "TP1_FIRST" else "STOP_BEFORE_TP1"
    tp1_hit = canonical_outcome == "TP1_FIRST"
    direct_sl = canonical_outcome == "STOP_FIRST"

    entry = _as_float(frozen.get("entry_reference"), "entry_reference")
    invalid = _as_float(frozen.get("invalid_below"), "invalid_below")
    tp1 = _as_float(frozen.get("canonical_tp1"), "canonical_tp1")
    risk = entry - invalid
    reward = tp1 - entry
    if risk <= 0 or reward <= 0:
        raise RuntimeError("REFERENCE_GEOMETRY_INVALID")
    reference_r = reward / risk if tp1_hit else -1.0

    resolved_at = _parse_ts(resolution.get("event_at"), "resolution.event_at")
    if resolved_at < signal_at:
        raise RuntimeError("RESOLUTION_BEFORE_SIGNAL")

    row = {
        "adapter_model": MODEL,
        "adapter_schema_version": SCHEMA_VERSION,
        "adapter_version": ADAPTER_VERSION,
        "source_contract_version": SOURCE_CONTRACT_VERSION,
        "source_signal_feed_model": SIGNAL_FEED_MODEL,
        "producer_git_sha": producer_git_sha,
        "execution_effect": "NONE",
        "canonical_execution_eligible": False,
        "settlement_id": f"RESEARCH_SETTLEMENT::{source_signal_id}",
        "source_signal_id": source_signal_id,
        "generation_id": generation_id,
        "source_snapshot_id": snapshot_id,
        "source_frozen_fingerprint": frozen_fp,
        "source_settlement_fingerprint": _sha256_json(settlement),
        "symbol": symbol,
        "signal_at": _iso(signal_at),
        "evaluated_at": _iso(evaluated_at),
        "resolved_at": _iso(resolved_at),
        "settlement_status": "FINALIZED",
        "canonical_outcome": canonical_outcome,
        "outcome_class": outcome_class,
        "entry_filled": resolution.get("filled") is True,
        "entry_fill_price_proxy": resolution.get("fill_price_proxy"),
        "tp1_hit": tp1_hit,
        "direct_sl": direct_sl,
        "reference_r": round(reference_r, 12),
        "gross_return_pct": benchmark.get("gross_return_pct"),
        "net_return_pct": benchmark.get("net_return_pct"),
        "exit_price": benchmark.get("exit_price"),
        "horizon_hours": settlement.get("horizon_hours"),
        "horizon_complete": settlement.get("horizon_complete") is True,
        "cohort_provenance": settlement.get("cohort_provenance"),
    }
    return row


def build_feed(*, frozen_dir: Path, settlements_dir: Path, cutover_at: datetime, producer_git_sha: str, generated_at: datetime) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    historical_excluded = 0
    unresolved_excluded = 0
    rejected: dict[str, int] = {}
    seen: set[str] = set()

    for settlement_path in sorted(settlements_dir.glob("P4F-*.json")):
        settlement = _load_json(settlement_path)
        if not isinstance(settlement, Mapping):
            rejected["SETTLEMENT_NOT_MAPPING"] = rejected.get("SETTLEMENT_NOT_MAPPING", 0) + 1
            continue
        snapshot_id = str(settlement.get("snapshot_id") or settlement_path.stem).strip()
        frozen_path = frozen_dir / f"{snapshot_id}.json"
        if not frozen_path.is_file():
            rejected["FROZEN_SOURCE_MISSING"] = rejected.get("FROZEN_SOURCE_MISSING", 0) + 1
            continue
        frozen = _load_json(frozen_path)
        if not isinstance(frozen, Mapping):
            rejected["FROZEN_NOT_MAPPING"] = rejected.get("FROZEN_NOT_MAPPING", 0) + 1
            continue
        try:
            signal_at = _parse_ts(frozen.get("trigger_at"), "trigger_at")
        except RuntimeError as exc:
            key = str(exc).split(":", 1)[0]
            rejected[key] = rejected.get(key, 0) + 1
            continue
        if signal_at < cutover_at:
            historical_excluded += 1
            continue
        if settlement.get("finalized") is not True or settlement.get("scored") is not True:
            unresolved_excluded += 1
            continue
        try:
            row = _adapt_pair(frozen=frozen, settlement=settlement, producer_git_sha=producer_git_sha)
        except RuntimeError as exc:
            key = str(exc).split(":", 1)[0]
            rejected[key] = rejected.get(key, 0) + 1
            continue
        identity = row["source_signal_id"]
        if identity in seen:
            raise RuntimeError(f"DUPLICATE_SOURCE_SIGNAL_ID:{identity}")
        seen.add(identity)
        rows.append(row)

    rows.sort(key=lambda row: (row["signal_at"], row["source_signal_id"]))
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "adapter_version": ADAPTER_VERSION,
        "source_contract_version": SOURCE_CONTRACT_VERSION,
        "source_signal_feed_model": SIGNAL_FEED_MODEL,
        "producer_git_sha": producer_git_sha,
        "generated_at": _iso(generated_at),
        "cutover_at": _iso(cutover_at),
        "latest_resolved_at": max((row["resolved_at"] for row in rows), default=None),
        "execution_effect": "NONE",
        "canonical_execution_eligible": False,
        "settled_signal_count": len(rows),
        "historical_excluded_count": historical_excluded,
        "unresolved_excluded_count": unresolved_excluded,
        "rejected_reason_counts": dict(sorted(rejected.items())),
        "rows": rows,
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Publish stable Spot V4 research settlement feed V1")
    p.add_argument("--frozen-dir", required=True, type=Path)
    p.add_argument("--settlements-dir", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--summary-out", type=Path)
    p.add_argument("--cutover-at", required=True)
    p.add_argument("--producer-git-sha", required=True)
    args = p.parse_args()

    report = build_feed(
        frozen_dir=args.frozen_dir,
        settlements_dir=args.settlements_dir,
        cutover_at=_parse_ts(args.cutover_at, "cutover_at"),
        producer_git_sha=args.producer_git_sha.strip(),
        generated_at=datetime.now(UTC),
    )
    _atomic_json(args.output, report)
    if args.summary_out:
        _atomic_json(args.summary_out, {k: v for k, v in report.items() if k != "rows"})
    print(f"MODEL={MODEL}")
    print(f"SCHEMA_VERSION={SCHEMA_VERSION}")
    print(f"SETTLED_SIGNAL_COUNT={report['settled_signal_count']}")
    print(f"HISTORICAL_EXCLUDED_COUNT={report['historical_excluded_count']}")
    print(f"UNRESOLVED_EXCLUDED_COUNT={report['unresolved_excluded_count']}")
    print("EXECUTION_EFFECT=NONE")
    print("CANONICAL_EXECUTION_ELIGIBLE=FALSE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
