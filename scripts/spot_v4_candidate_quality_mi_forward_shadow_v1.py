#!/usr/bin/env python3
from __future__ import annotations

"""Read-only Spot V4 candidate-quality + Market Intelligence forward shadow.

This observer never fetches market data and never mutates READY, ranking,
execution, Telegram, Spot paper state, or Market Intelligence state.  It freezes
Spot ex-ante candidate evidence from the canonical V4 READY feed, joins the
already-existing MI event-time annotation by exact Spot signal identity, and
later attaches the canonical Spot settlement as a separate outcome overlay.
"""

import argparse
from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Iterable, Mapping

from screener_v33.spot_v4.forward_shadow import outcome_fields_present

MODEL = "SPOT_V4_CANDIDATE_QUALITY_MI_FORWARD_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
READY_MUTATION = "NO"
RANKING_MUTATION = "NO"
TELEGRAM_EFFECT = "NONE"
MI_MUTATION = "NO"
MARKET_FETCH = "NO"


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _signal_key(signal_id: str) -> str:
    return hashlib.sha256(signal_id.encode("utf-8")).hexdigest()[:24]


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def immutable_json(path: Path, payload: Mapping[str, Any]) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    canonical = _canonical(payload) + "\n"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        existing = json.loads(path.read_text(encoding="utf-8"))
        if _digest(existing) != _digest(dict(payload)):
            raise RuntimeError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(canonical)
        handle.flush()
        os.fsync(handle.fileno())
    return True


def load_ready_feed(path: Path) -> list[dict[str, Any]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if isinstance(payload, list):
        return [dict(row) for row in payload if isinstance(row, Mapping)]
    if isinstance(payload, Mapping):
        rows = payload.get("rows")
        if isinstance(rows, list):
            return [dict(row) for row in rows if isinstance(row, Mapping)]
        return [dict(payload)]
    return []


def derive_quality_features(record: Mapping[str, Any]) -> dict[str, Any]:
    features = dict(amap(record.get("ex_ante_features")))
    entry = fnum(record.get("entry_reference") or features.get("entry_reference"))
    invalid = fnum(record.get("invalid_below"))
    tp1 = fnum(record.get("tp1") or features.get("tp1"))
    risk_pct = fnum(features.get("risk_pct"))
    if risk_pct is None and entry is not None and invalid is not None and 0 < invalid < entry:
        risk_pct = (entry - invalid) / entry * 100.0
    reward_pct = None
    if entry is not None and tp1 is not None and tp1 > entry > 0:
        reward_pct = (tp1 - entry) / entry * 100.0
    rr = fnum(features.get("rr_tp1"))
    if rr is None and risk_pct is not None and risk_pct > 0 and reward_pct is not None:
        rr = reward_pct / risk_pct

    hold5 = int(features.get("ema13_hold_5m") or 0)
    hold15 = int(features.get("ema13_hold_15m") or 0)
    chase = fnum(features.get("local_chase_pct"))
    chase_limit = fnum(features.get("local_chase_limit_pct"))
    chase_util = None
    if chase is not None and chase_limit is not None and chase_limit > 0:
        chase_util = chase / chase_limit

    return {
        "risk_pct": risk_pct,
        "reward_pct": reward_pct,
        "rr_tp1": rr,
        "ema13_hold_5m": hold5,
        "ema13_hold_15m": hold15,
        "ema13_hold_max": max(hold5, hold15),
        "local_chase_pct": chase,
        "local_chase_limit_pct": chase_limit,
        "chase_utilization": chase_util,
        "chase_headroom_pct": fnum(features.get("local_chase_headroom_pct")),
        "volume_accel": fnum(features.get("volume_accel")),
        "volume_accel_min": fnum(features.get("volume_accel_min")),
        "volume_accel_ratio": fnum(features.get("volume_accel_ratio_to_min")),
        "room_state": features.get("room_state"),
        "room_pct": fnum(features.get("room_pct")),
        "room_minimum_pct": fnum(features.get("room_minimum_pct")),
        "room_headroom_pct": fnum(features.get("room_headroom_pct")),
        "open_room": bool(features.get("open_room_no_active_resistance", False)),
        "support_mature": bool(features.get("support_mature", False)),
        "support_source": features.get("support_source"),
        "support_timeframe": features.get("support_timeframe"),
        "smc_direction_pass": bool(features.get("smc_direction_pass", False)),
        "smc_structure_score": fnum(features.get("smc_structure_score")),
        "smc_execution_readiness_score": fnum(features.get("smc_execution_readiness_score")),
        "opposing_volume_contracting": bool(features.get("opposing_volume_contracting", False)),
        "trigger_valid": bool(features.get("trigger_valid", False)),
        "structure_valid": bool(features.get("structure_valid", False)),
    }


def build_candidate_snapshot(record: Mapping[str, Any], *, observed_at: datetime) -> dict[str, Any]:
    forbidden = outcome_fields_present(record)
    if forbidden:
        raise ValueError("OUTCOME_EVIDENCE_PRESENT_AT_CANDIDATE_FREEZE:" + ",".join(forbidden))
    signal_id = str(record.get("signal_id") or "").strip()
    symbol = str(record.get("symbol") or "").strip().upper()
    generation_id = str(record.get("generation_id") or record.get("rearm_generation_id") or "").strip()
    trigger_at = _ts(record.get("trigger_at") or record.get("ready_at"))
    if not signal_id or not symbol or not generation_id or trigger_at is None:
        raise ValueError("CANDIDATE_IDENTITY_INCOMPLETE")
    if not isinstance(record.get("ex_ante_features"), Mapping):
        raise ValueError("EX_ANTE_FEATURES_REQUIRED")
    identity = {
        "signal_id": signal_id,
        "symbol": symbol,
        "generation_id": generation_id,
        "trigger_at": trigger_at.isoformat(),
    }
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": READY_MUTATION,
        "ranking_mutation": RANKING_MUTATION,
        "telegram_effect": TELEGRAM_EFFECT,
        "mi_mutation": MI_MUTATION,
        "market_fetch": MARKET_FETCH,
        "snapshot_id": "CQMI-" + _digest(identity)[:24],
        "signal_id": signal_id,
        "symbol": symbol,
        "generation_id": generation_id,
        "trigger_at": trigger_at.isoformat(),
        "observer_frozen_at": observed_at.astimezone(UTC).isoformat(),
        "entry_reference": fnum(record.get("entry_reference")),
        "invalid_below": fnum(record.get("invalid_below")),
        "tp1": fnum(record.get("tp1")),
        "quality_features": derive_quality_features(record),
        "source_ex_ante_features": dict(amap(record.get("ex_ante_features"))),
        "outcome_used_for_selection": False,
        "outcome_fields_present_at_freeze": [],
    }


def iter_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    try:
        handle = path.open("r", encoding="utf-8", errors="replace")
    except OSError:
        return []
    rows: list[dict[str, Any]] = []
    with handle:
        for raw in handle:
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, Mapping):
                rows.append(dict(payload))
    return rows


def mi_by_signal(path: Path, wanted: set[str]) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    if not wanted:
        return found
    for row in iter_jsonl(path):
        if str(row.get("consumer") or "").upper() != "SPOT":
            continue
        signal_id = str(row.get("canonical_record_id") or "")
        if signal_id not in wanted:
            continue
        found[signal_id] = row
    return found


def compact_mi(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "annotation_id": row.get("annotation_id"),
        "canonical_record_id": row.get("canonical_record_id"),
        "canonical_event_at_ms": row.get("canonical_event_at_ms"),
        "annotation_observed_at_ms": row.get("annotation_observed_at_ms"),
        "annotation_delay_ms": row.get("annotation_delay_ms"),
        "event_time_eligible": row.get("event_time_eligible"),
        "mi_available": row.get("mi_available"),
        "mi_stale": row.get("mi_stale"),
        "mi_profile": row.get("mi_profile"),
        "mi_flow_state": row.get("mi_flow_state"),
        "mi_flow_watch": row.get("mi_flow_watch"),
        "mi_age_ms": row.get("mi_age_ms"),
        "mi_coverage_pct": row.get("mi_coverage_pct"),
        "mi_early_pump_score": row.get("mi_early_pump_score"),
        "mi_continuation_score": row.get("mi_continuation_score"),
        "mi_exhaustion_score": row.get("mi_exhaustion_score"),
        "mi_direction_hint": row.get("mi_direction_hint"),
        "primary_ab_eligible": row.get("primary_ab_eligible"),
        "primary_ab_group": row.get("primary_ab_group"),
        "execution_effect": row.get("execution_effect"),
        "promotion_effect": row.get("promotion_effect"),
        "ready_mutation": row.get("ready_mutation"),
    }


def frozen_signal_map(paper_dir: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for path in sorted((paper_dir / "frozen").glob("P4F-*.json")):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(row, Mapping):
            continue
        signal_id = str(row.get("signal_id") or "")
        snapshot_id = str(row.get("snapshot_id") or "")
        if signal_id and snapshot_id:
            out[signal_id] = snapshot_id
    return out


def settlement_for_snapshot(paper_dir: Path, snapshot_id: str) -> dict[str, Any] | None:
    path = paper_dir / "settlements" / f"{snapshot_id}.json"
    try:
        row = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(row) if isinstance(row, Mapping) else None


def run_once(*, runtime_root: Path, mi_annotations: Path, state_dir: Path, observed_at: datetime) -> dict[str, Any]:
    paper_dir = runtime_root / "paper"
    ready_feed = paper_dir / "ready_feed.json"
    candidates_dir = state_dir / "candidates"
    mi_dir = state_dir / "mi"
    outcomes_dir = state_dir / "outcomes"

    created = duplicate = rejected = 0
    candidate_ids: set[str] = set()
    for record in load_ready_feed(ready_feed):
        try:
            snapshot = build_candidate_snapshot(record, observed_at=observed_at)
        except ValueError:
            rejected += 1
            continue
        signal_id = str(snapshot["signal_id"])
        candidate_ids.add(signal_id)
        path = candidates_dir / f"{_signal_key(signal_id)}.json"
        if immutable_json(path, snapshot):
            created += 1
        else:
            duplicate += 1

    all_candidates: dict[str, dict[str, Any]] = {}
    for path in sorted(candidates_dir.glob("*.json")):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(row, Mapping) and row.get("signal_id"):
            all_candidates[str(row["signal_id"])] = dict(row)

    pending_mi = {
        signal_id
        for signal_id in all_candidates
        if not (mi_dir / f"{_signal_key(signal_id)}.json").exists()
    }
    mi_matches = mi_by_signal(mi_annotations, pending_mi)
    mi_created = 0
    for signal_id, row in mi_matches.items():
        overlay = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "execution_effect": EXECUTION_EFFECT,
            "signal_id": signal_id,
            "mi": compact_mi(row),
        }
        if immutable_json(mi_dir / f"{_signal_key(signal_id)}.json", overlay):
            mi_created += 1

    frozen_map = frozen_signal_map(paper_dir)
    outcome_created = 0
    finalized = 0
    for signal_id in all_candidates:
        out_path = outcomes_dir / f"{_signal_key(signal_id)}.json"
        if out_path.exists():
            finalized += 1
            continue
        snapshot_id = frozen_map.get(signal_id)
        if not snapshot_id:
            continue
        settlement = settlement_for_snapshot(paper_dir, snapshot_id)
        if not settlement or not bool(settlement.get("finalized")):
            continue
        overlay = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "execution_effect": EXECUTION_EFFECT,
            "signal_id": signal_id,
            "spot_snapshot_id": snapshot_id,
            "settlement": settlement,
        }
        if immutable_json(out_path, overlay):
            outcome_created += 1
            finalized += 1

    mi_count = len(list(mi_dir.glob("*.json")))
    candidate_count = len(all_candidates)
    outcome_count = len(list(outcomes_dir.glob("*.json")))
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": READY_MUTATION,
        "ranking_mutation": RANKING_MUTATION,
        "telegram_effect": TELEGRAM_EFFECT,
        "mi_mutation": MI_MUTATION,
        "market_fetch": MARKET_FETCH,
        "observed_at": observed_at.astimezone(UTC).isoformat(),
        "ready_feed_rows_seen": len(load_ready_feed(ready_feed)),
        "candidate_created": created,
        "candidate_duplicate": duplicate,
        "candidate_rejected": rejected,
        "candidate_snapshot_count": candidate_count,
        "mi_overlay_created": mi_created,
        "mi_overlay_count": mi_count,
        "mi_pending_count": max(0, candidate_count - mi_count),
        "outcome_overlay_created": outcome_created,
        "outcome_overlay_count": outcome_count,
        "finalized_candidate_count": finalized,
        "production_mutation": False,
    }
    atomic_json(state_dir / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--runtime-root", default="/home/coin_screener_v4_0_0_rc1_1")
    parser.add_argument(
        "--mi-annotations",
        default="/home/market-intelligence-research/phase1/downstream_event_annotations_v1.jsonl",
    )
    parser.add_argument(
        "--state-dir",
        default="/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_candidate_quality_mi_forward_shadow_v1",
    )
    args = parser.parse_args()

    summary = run_once(
        runtime_root=Path(args.runtime_root),
        mi_annotations=Path(args.mi_annotations),
        state_dir=Path(args.state_dir),
        observed_at=datetime.now(UTC),
    )
    print(MODEL)
    for key in sorted(summary):
        print(f"{key.upper()}={summary[key]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
