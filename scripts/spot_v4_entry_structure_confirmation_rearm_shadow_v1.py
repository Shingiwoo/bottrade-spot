#!/usr/bin/env python3
from __future__ import annotations

"""Forward-only structure confirmation for initial entry and post-invalid rearm.

The runner observes two already-existing sources without changing either:
1. Entry Planner V1 plan attempts created after this runner's activation.
2. Canonical forward frozen signals whose STOP_FIRST occurs after activation.

It fetches only closed Binance 5m bars from before each causal anchor through
now, derives 15m/1h bars locally, and writes research-only confirmation facts.
No READY, Telegram, paper, strategy, stop, target, or live-order owner is
mutated.
"""

import argparse
from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import time
from typing import Any, Iterable, Mapping

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.entry_structure_confirmation import (
    build_confirmation,
    confirmation_contract,
    normalize_bars,
)
from screener_v33.spot_v4.persistent_episode_rearm_shadow import (
    apply_confirmation,
    new_rearm_watch,
    rearm_contract,
)

MODEL = "SPOT_V4_ENTRY_STRUCTURE_CONFIRMATION_REARM_SHADOW_RUNNER_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
MAX_ACTIVE_PER_CYCLE = 24
PRE_ANCHOR_CONTEXT_HOURS = 6.0
FETCH_HORIZON_HOURS = 72.0


def _now() -> datetime:
    return datetime.now(UTC)


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _stable_id(prefix: str, *values: Any) -> str:
    payload = "|".join(str(value) for value in values)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]
    return f"{prefix}-{digest}"


def _records(path: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return result
    for item in sorted(path.glob("*.json")):
        row = _load(item)
        if not row:
            continue
        key = str(
            row.get("snapshot_id")
            or row.get("entry_plan_id")
            or row.get("strategy_candidate_id")
            or item.stem
        )
        result[key] = row
    return result


def _frame_rows(frame: Any) -> list[dict[str, Any]]:
    if frame is None:
        return []
    if hasattr(frame, "to_dict"):
        try:
            records = frame.to_dict("records")
            if isinstance(records, list):
                return [dict(row) for row in records if isinstance(row, Mapping)]
        except Exception:
            pass
    if isinstance(frame, list):
        return [dict(row) for row in frame if isinstance(row, Mapping)]
    return []


def _aggregate_aligned(rows_5m: Iterable[Mapping[str, Any]], minutes: int) -> list[dict[str, Any]]:
    rows = normalize_bars(rows_5m)
    width = minutes * 60
    buckets: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        open_at = _ts(row.get("open_time"))
        if open_at is None:
            continue
        key = int(open_at.timestamp()) // width
        buckets.setdefault(key, []).append(row)
    result: list[dict[str, Any]] = []
    for key in sorted(buckets):
        group = buckets[key]
        expected = minutes // 5
        if len(group) < expected:
            continue
        result.append(
            {
                "open_time": group[0]["open_time"],
                "close_time": group[-1]["close_time"],
                "open": group[0]["open"],
                "high": max(row["high"] for row in group),
                "low": min(row["low"] for row in group),
                "close": group[-1]["close"],
                "volume": sum(row["volume"] for row in group),
            }
        )
    return result


def _fetch_frames(
    client: BinancePublicClient,
    *,
    symbol: str,
    anchor_at: datetime,
    observed_at: datetime,
) -> dict[str, list[dict[str, Any]]]:
    start = anchor_at - timedelta(hours=PRE_ANCHOR_CONTEXT_HOURS)
    end = min(observed_at, anchor_at + timedelta(hours=FETCH_HORIZON_HOURS))
    frame = client.get_klines_between_paginated(
        symbol,
        "5m",
        start,
        end,
        max_rows=1000,
    )
    bars5 = normalize_bars(_frame_rows(frame), cutoff_at=end)
    return {
        "5m": bars5,
        "15m": _aggregate_aligned(bars5, 15),
        "1h": _aggregate_aligned(bars5, 60),
    }


def _support_context_from_plan(plan: Mapping[str, Any]) -> dict[str, Any]:
    geometry = plan.get("causal_geometry")
    geometry = geometry if isinstance(geometry, Mapping) else {}
    support = geometry.get("support_resistance")
    support = support if isinstance(support, Mapping) else {}
    return {
        "source": "ENTRY_PLANNER_CAUSAL_GEOMETRY",
        "room_state": plan.get("room_state"),
        "invalidation_source": plan.get("invalidation_source"),
        "support_resistance": dict(support),
        "role": "CONTEXT_NOT_TRIGGER",
    }


def _activation_summary(output_root: Path, observed_at: str, watermark: str) -> dict[str, Any]:
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "status": "ACTIVATED_NO_BACKFILL",
        "observed_at": observed_at,
        "activation_watermark_at": watermark,
        "forward_only": True,
        "historical_backfill": False,
        "selection_uses_outcome": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "market_fetch": True,
        "market_fetch_scope": "CLOSED_5M_BARS_FROM_PRE_ANCHOR_CONTEXT_THROUGH_NOW",
        "initial_entry_contract": "OBSERVE_NEW_ENTRY_PLANNER_CANDIDATES_ONLY",
        "post_invalid_contract": "OBSERVE_NEW_CANONICAL_STOP_FIRST_EVENTS_ONLY",
        "confirmation_contract": confirmation_contract(),
        "rearm_contract": rearm_contract(),
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def _freeze_initial_candidates(
    *,
    planner_root: Path,
    output_root: Path,
    watermark: datetime,
) -> int:
    created = 0
    attempts_root = planner_root / "plan_attempts"
    if not attempts_root.exists():
        return 0
    for item in sorted(attempts_root.glob("*.json")):
        plan = _load(item)
        if not plan:
            continue
        setup_at = _ts(plan.get("setup_detected_at"))
        if setup_at is None or setup_at <= watermark:
            continue
        candidate_key = str(plan.get("strategy_candidate_id") or item.stem)
        candidate_id = _stable_id("INITCONF", candidate_key, _iso(setup_at))
        path = output_root / "initial_candidates" / f"{candidate_id}.json"
        if path.exists():
            continue
        entry_price = _float(plan.get("entry_reference") or plan.get("setup_detected_price"))
        candidate = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "candidate_id": candidate_id,
            "context": "INITIAL_ENTRY",
            "strategy_candidate_id": candidate_key,
            "entry_plan_attempt_id": plan.get("entry_plan_id"),
            "setup_episode_id": plan.get("setup_episode_id"),
            "symbol": str(plan.get("symbol") or "").upper(),
            "matrix_cell": plan.get("matrix_cell"),
            "anchor_at": _iso(setup_at),
            "anchor_price": _float(plan.get("setup_detected_price")),
            "entry_price": entry_price,
            "stop_price": _float(plan.get("execution_invalid")),
            "support_context": _support_context_from_plan(plan),
            "status": "WAIT_STRUCTURE_SHADOW",
            "created_at": _iso(setup_at),
            "selection_uses_outcome": False,
            "direct_entry_allowed": False,
            "canonical_ready_allowed": False,
        }
        _atomic_json(path, candidate)
        created += 1
    return created


def _freeze_post_invalid_watches(
    *,
    paper_root: Path,
    output_root: Path,
    watermark: datetime,
) -> int:
    frozen = _records(paper_root / "frozen")
    settlements = _records(paper_root / "settlements")
    created = 0
    for snapshot_id, settlement in settlements.items():
        resolution = settlement.get("canonical_resolution")
        resolution = resolution if isinstance(resolution, Mapping) else {}
        if str(resolution.get("state") or "").upper() != "STOP_FIRST":
            continue
        stop_at = _ts(resolution.get("event_at"))
        if stop_at is None or stop_at <= watermark:
            continue
        snapshot = frozen.get(snapshot_id)
        if not snapshot:
            continue
        watch = new_rearm_watch(
            snapshot_id=snapshot_id,
            signal_id=snapshot.get("signal_id"),
            symbol=str(snapshot.get("symbol") or "").upper(),
            stop_at=stop_at,
            stop_price=snapshot.get("invalid_below"),
            entry_price=snapshot.get("entry_reference"),
        )
        path = output_root / "post_invalid_watches" / f"{watch['rearm_watch_id']}.json"
        if path.exists():
            continue
        watch["support_context"] = {
            "source": "CANONICAL_FROZEN_SIGNAL",
            "role": "ANCHOR_ONLY_NOT_BUY_TRIGGER",
            "risk_pct": (
                (float(snapshot["entry_reference"]) - float(snapshot["invalid_below"]))
                / float(snapshot["entry_reference"])
                * 100.0
                if _float(snapshot.get("entry_reference"))
                and _float(snapshot.get("invalid_below"))
                else None
            ),
        }
        _atomic_json(path, watch)
        created += 1
    return created


def _active_records(output_root: Path) -> list[tuple[str, Path, dict[str, Any]]]:
    result: list[tuple[str, Path, dict[str, Any]]] = []
    for context, subdir in (
        ("INITIAL_ENTRY", "initial_candidates"),
        ("POST_INVALID", "post_invalid_watches"),
    ):
        root = output_root / subdir
        if not root.exists():
            continue
        for path in sorted(root.glob("*.json")):
            row = _load(path)
            if not row:
                continue
            if str(row.get("rearm_state") or "").upper() == "TERMINAL_SHADOW":
                continue
            result.append((context, path, row))
    result.sort(key=lambda item: str(item[2].get("anchor_at") or item[2].get("stop_at") or ""))
    return result[:MAX_ACTIVE_PER_CYCLE]


def run(
    *,
    planner_root: Path,
    paper_root: Path,
    output_root: Path,
    observed_at: datetime | None = None,
    client: BinancePublicClient | None = None,
) -> dict[str, Any]:
    now = observed_at or _now()
    now_iso = _iso(now)
    output_root.mkdir(parents=True, exist_ok=True)
    activation_path = output_root / "activation.json"
    if not activation_path.exists():
        activation = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "activation_watermark_at": now_iso,
            "historical_backfill": False,
            "selection_uses_outcome": False,
            "execution_effect": EXECUTION_EFFECT,
        }
        _atomic_json(activation_path, activation)
        return _activation_summary(output_root, now_iso, now_iso)

    activation = _load(activation_path)
    watermark = _ts(activation.get("activation_watermark_at"))
    if watermark is None:
        raise RuntimeError("ACTIVATION_WATERMARK_INVALID")

    new_initial = _freeze_initial_candidates(
        planner_root=planner_root,
        output_root=output_root,
        watermark=watermark,
    )
    new_rearms = _freeze_post_invalid_watches(
        paper_root=paper_root,
        output_root=output_root,
        watermark=watermark,
    )

    api = client or BinancePublicClient()
    processed = 0
    fetch_errors = 0
    confirmation_errors = 0
    initial_core_confirmed = 0
    post_invalid_core_confirmed = 0
    high_confidence_count = 0
    handoff_pending_geometry = 0
    state_counts: dict[str, int] = {}
    errors: list[dict[str, Any]] = []
    samples: list[dict[str, Any]] = []

    for context, path, record in _active_records(output_root):
        symbol = str(record.get("symbol") or "").upper()
        anchor = _ts(record.get("anchor_at") or record.get("stop_at"))
        if not symbol or anchor is None:
            continue
        try:
            frames = _fetch_frames(api, symbol=symbol, anchor_at=anchor, observed_at=now)
        except Exception as exc:
            fetch_errors += 1
            errors.append(
                {
                    "context": context,
                    "symbol": symbol,
                    "stage": "FETCH",
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )
            continue
        try:
            confirmation = build_confirmation(
                context=context,
                anchor_at=anchor,
                frames=frames,
                stop_price=record.get("stop_price"),
                entry_price=record.get("entry_price") or record.get("prior_entry_price"),
                support_context=record.get("support_context")
                if isinstance(record.get("support_context"), Mapping)
                else {},
                observed_at=now,
            )
            if context == "POST_INVALID":
                updated = apply_confirmation(record, confirmation)
                _atomic_json(path, updated)
                state = str(updated.get("rearm_state") or "POST_INVALID_WATCH")
                if state == "HANDOFF_PENDING_GEOMETRY_SHADOW":
                    handoff_pending_geometry += 1
            else:
                updated = dict(record)
                updated["confirmation"] = confirmation
                updated["status"] = confirmation.get("confirmation_state")
                updated["updated_at"] = now_iso
                updated["handoff"] = (
                    {
                        "consumer": "ENTRY_PLANNER_SHADOW",
                        "reason": "INITIAL_STRUCTURE_CONFIRMATION",
                        "requires_geometry_rebuild": True,
                        "direct_entry_allowed": False,
                        "trigger_at": confirmation.get("shadow_trigger_at"),
                        "trigger_price": confirmation.get("shadow_trigger_price"),
                    }
                    if confirmation.get("core_confirmed")
                    else None
                )
                _atomic_json(path, updated)
                state = str(updated.get("status") or "WAIT_STRUCTURE_SHADOW")
            processed += 1
            state_counts[state] = state_counts.get(state, 0) + 1
            if bool(confirmation.get("core_confirmed")):
                if context == "INITIAL_ENTRY":
                    initial_core_confirmed += 1
                else:
                    post_invalid_core_confirmed += 1
            if bool(confirmation.get("high_confidence_confirmed")):
                high_confidence_count += 1
            if len(samples) < 20:
                samples.append(
                    {
                        "context": context,
                        "symbol": symbol,
                        "candidate_id": record.get("candidate_id") or record.get("rearm_watch_id"),
                        "confirmation_state": confirmation.get("confirmation_state"),
                        "core_confirmed": confirmation.get("core_confirmed"),
                        "high_confidence_confirmed": confirmation.get("high_confidence_confirmed"),
                        "shadow_trigger_at": confirmation.get("shadow_trigger_at"),
                        "shadow_trigger_price": confirmation.get("shadow_trigger_price"),
                        "selection_uses_outcome": False,
                    }
                )
        except Exception as exc:
            confirmation_errors += 1
            errors.append(
                {
                    "context": context,
                    "symbol": symbol,
                    "stage": "CONFIRMATION",
                    "error": f"{type(exc).__name__}:{exc}",
                }
            )
        time.sleep(0.02)

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "status": "PASS_SHADOW_CYCLE" if not errors else "PASS_WITH_OBSERVATION_ERRORS",
        "observed_at": now_iso,
        "activation_watermark_at": _iso(watermark),
        "forward_only": True,
        "historical_backfill": False,
        "selection_uses_outcome": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "market_fetch": True,
        "market_fetch_scope": "CLOSED_5M_BARS_FROM_PRE_ANCHOR_CONTEXT_THROUGH_NOW",
        "canonical_stop_first_preserved": True,
        "stop_first_is_direct_buy": False,
        "htf_support_role": "CONTEXT_NOT_TRIGGER",
        "counts": {
            "new_initial_candidate_count": new_initial,
            "new_post_invalid_watch_count": new_rearms,
            "processed_count": processed,
            "initial_core_confirmed_count": initial_core_confirmed,
            "post_invalid_core_confirmed_count": post_invalid_core_confirmed,
            "high_confidence_count": high_confidence_count,
            "handoff_pending_geometry_count": handoff_pending_geometry,
            "fetch_error_count": fetch_errors,
            "confirmation_error_count": confirmation_errors,
        },
        "state_counts": state_counts,
        "samples": samples,
        "errors": errors[:20],
        "confirmation_contract": confirmation_contract(),
        "rearm_contract": rearm_contract(),
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1")
    )
    parser.add_argument("--planner-root", type=Path)
    parser.add_argument("--paper-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args()
    research = args.app_root / "research"
    planner_root = args.planner_root or research / "spot_v4_entry_planner_persistent_episode_shadow_v1"
    paper_root = args.paper_root or args.app_root / "paper"
    output_root = args.output_root or research / "spot_v4_entry_structure_confirmation_rearm_shadow_v1"
    summary = run(
        planner_root=planner_root,
        paper_root=paper_root,
        output_root=output_root,
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
