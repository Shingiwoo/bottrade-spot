#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import sys
import time
from typing import Any, Mapping

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.dynamic_target_ladder import build_dynamic_target_ladder
from screener_v33.multi_target_outcome import apply_ordered_trades, new_outcome_state, target_state_map

MODEL = "SPOT_PAPER_SIGNAL_RESEARCH_V1"
SCHEMA_VERSION = "1.0.0"


def _load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def _append_jsonl(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")


def _ready_files_after(shadow_root: Path, last_ready_file: str | None) -> list[Path]:
    candidates: list[Path] = []
    for run_dir in shadow_root.glob("run_*"):
        ready = run_dir / "hasil_ready_signal_v3_3.json"
        if ready.is_file():
            candidates.append(ready)
    candidates.sort(key=lambda path: path.parent.name)
    if not last_ready_file:
        return candidates
    last_name = Path(last_ready_file).parent.name
    return [path for path in candidates if path.parent.name > last_name]


def _signal_source(record: Mapping[str, Any]) -> dict[str, Any] | None:
    canonical = record.get("canonical_signal")
    source = copy.deepcopy(canonical if isinstance(canonical, Mapping) else record)
    if str(record.get("status")) != "READY_SIGNAL" and str(source.get("event_type")) != "READY_SIGNAL":
        return None
    signal_id = str(source.get("signal_id") or record.get("signal_id") or "")
    if not signal_id:
        return None
    ready_at = source.get("ready_at") or record.get("validated_at") or record.get("snapshot_as_of")
    if not ready_at:
        return None
    entry = source.get("entry_reference")
    invalid = source.get("invalid_below")
    if entry is None or invalid is None:
        return None
    return {
        **source,
        "signal_id": signal_id,
        "symbol": source.get("symbol") or record.get("symbol"),
        "ready_at": ready_at,
        "best_mode": source.get("best_mode") or record.get("best_mode") or record.get("watch_lane"),
        "lane": source.get("lane") or record.get("watch_lane") or record.get("best_mode"),
        "support_resistance": source.get("support_resistance") or record.get("support_resistance") or {},
        "recent_impulse_phase": source.get("recent_impulse_phase") or record.get("recent_impulse_phase") or {},
        "canonical_signal": source,
    }


def _new_research_signal(record: Mapping[str, Any]) -> dict[str, Any] | None:
    source = _signal_source(record)
    if source is None:
        return None
    ladder = build_dynamic_target_ladder(source)
    if not ladder.get("valid"):
        return None
    signal = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "signal_id": source["signal_id"],
        "symbol": source.get("symbol"),
        "side": "LONG",
        "lane": source.get("lane"),
        "best_mode": source.get("best_mode"),
        "ready_at": source.get("ready_at"),
        "entry_reference": source.get("entry_reference"),
        "entry_zone": source.get("entry_zone"),
        "invalid_below": source.get("invalid_below"),
        "canonical_targets": copy.deepcopy(source.get("targets") or []),
        "extended_targets": copy.deepcopy(ladder["targets"]),
        "target_count": int(ladder["target_count"]),
        "target_ladder_model": ladder["model"],
        "canonical_tp1_preserved": bool(ladder.get("canonical_tp1_preserved")),
        "research_extension_used": bool(ladder.get("research_extension_used")),
        "risk_pct": ladder.get("risk_pct"),
        "trigger_timeframe": source.get("trigger_timeframe"),
        "trigger_closed_at": source.get("trigger_closed_at"),
        "plan_generation_id": source.get("plan_generation_id"),
        "episode_id": source.get("episode_id"),
        "source_signal_snapshot": copy.deepcopy(source),
    }
    signal["outcome"] = new_outcome_state(signal)
    return signal


def _update_active_signal(
    client: BinancePublicClient,
    signal: dict[str, Any],
    *,
    now: pd.Timestamp,
    max_hold_hours: float,
) -> tuple[dict[str, Any], str | None]:
    outcome = signal.get("outcome") or new_outcome_state(signal)
    if outcome.get("status") != "ACTIVE":
        return signal, None
    start = pd.Timestamp(outcome.get("last_checked_at") or signal["ready_at"])
    if start.tzinfo is None:
        start = start.tz_localize("UTC")
    else:
        start = start.tz_convert("UTC")
    try:
        trades = client.get_aggregate_trades_between_paginated(
            symbol=str(signal["symbol"]),
            start=start,
            end=now,
        )
    except Exception as exc:  # fail open for research tracking, never mutate terminal state
        return signal, f"{signal.get('symbol')}:AGG_TRADES_ERROR:{type(exc).__name__}"
    signal = copy.deepcopy(signal)
    signal["outcome"] = apply_ordered_trades(
        signal,
        outcome,
        trades,
        now=now,
        max_hold_hours=max_hold_hours,
    )
    return signal, None


def process_cycle(
    *,
    shadow_root: Path,
    state_path: Path,
    events_path: Path,
    latest_output_path: Path,
    max_hold_hours: float,
    dry_run: bool,
    client: BinancePublicClient | None = None,
) -> dict[str, Any]:
    state = _load_json(
        state_path,
        {"schema_version": SCHEMA_VERSION, "model": MODEL, "signals": {}, "last_ready_file": None},
    )
    signals = state.get("signals") if isinstance(state.get("signals"), dict) else {}
    ready_files = _ready_files_after(shadow_root, state.get("last_ready_file"))
    new_count = 0
    errors: list[str] = []
    for ready_file in ready_files:
        ready_records = _load_json(ready_file, [])
        if isinstance(ready_records, list):
            for record in ready_records:
                if not isinstance(record, Mapping):
                    continue
                research = _new_research_signal(record)
                if research is None:
                    continue
                signal_id = research["signal_id"]
                if signal_id not in signals:
                    signals[signal_id] = research
                    new_count += 1
                    if not dry_run:
                        _append_jsonl(
                            events_path,
                            {"event": "PAPER_SIGNAL_CREATED", "signal_id": signal_id, "symbol": research.get("symbol"), "ready_at": research.get("ready_at"), "target_count": research.get("target_count")},
                        )
        state["last_ready_file"] = str(ready_file)

    now = pd.Timestamp.now(tz="UTC")
    active_before = sum(1 for signal in signals.values() if (signal.get("outcome") or {}).get("status") == "ACTIVE")
    terminal_events = 0
    if client is None:
        client = BinancePublicClient()
    for signal_id in sorted(signals):
        signal = signals[signal_id]
        before_status = (signal.get("outcome") or {}).get("status")
        updated, error = _update_active_signal(client, signal, now=now, max_hold_hours=max_hold_hours)
        if error:
            errors.append(error)
        signals[signal_id] = updated
        after_status = (updated.get("outcome") or {}).get("status")
        if before_status == "ACTIVE" and after_status == "TERMINAL":
            terminal_events += 1
            if not dry_run:
                _append_jsonl(
                    events_path,
                    {
                        "event": "PAPER_SIGNAL_TERMINAL",
                        "signal_id": signal_id,
                        "symbol": updated.get("symbol"),
                        "terminal_reason": updated["outcome"].get("terminal_reason"),
                        "highest_tp_hit": updated["outcome"].get("highest_tp_hit"),
                        "first_unreached_tp": updated["outcome"].get("first_unreached_tp"),
                        "mfe_pct": updated["outcome"].get("mfe_pct"),
                        "mae_pct": updated["outcome"].get("mae_pct"),
                    },
                )

    state["signals"] = signals
    state["updated_at"] = now.isoformat()
    state["model"] = MODEL
    state["schema_version"] = SCHEMA_VERSION
    active_after = sum(1 for signal in signals.values() if (signal.get("outcome") or {}).get("status") == "ACTIVE")
    terminal_total = sum(1 for signal in signals.values() if (signal.get("outcome") or {}).get("status") == "TERMINAL")

    latest_rows: list[dict[str, Any]] = []
    for signal in signals.values():
        outcome = signal.get("outcome") or {}
        latest_rows.append(
            {
                "signal_id": signal.get("signal_id"),
                "symbol": signal.get("symbol"),
                "lane": signal.get("lane"),
                "best_mode": signal.get("best_mode"),
                "ready_at": signal.get("ready_at"),
                "entry_reference": signal.get("entry_reference"),
                "invalid_below": signal.get("invalid_below"),
                "target_count": signal.get("target_count"),
                "targets": signal.get("extended_targets"),
                "outcome_status": outcome.get("status"),
                "terminal_reason": outcome.get("terminal_reason"),
                "highest_tp_hit": outcome.get("highest_tp_hit"),
                "first_unreached_tp": outcome.get("first_unreached_tp"),
                "mfe_pct": outcome.get("mfe_pct"),
                "mae_pct": outcome.get("mae_pct"),
                **target_state_map(outcome),
            }
        )
    latest_rows.sort(key=lambda row: str(row.get("ready_at") or ""), reverse=True)

    if not dry_run:
        _atomic_json(state_path, state)
        _atomic_json(latest_output_path, latest_rows)

    return {
        "model": MODEL,
        "dry_run": dry_run,
        "ready_files_processed": len(ready_files),
        "last_ready_file": state.get("last_ready_file"),
        "signal_count": len(signals),
        "new_signal_count": new_count,
        "active_before": active_before,
        "active_after": active_after,
        "terminal_total": terminal_total,
        "new_terminal_count": terminal_events,
        "errors": errors,
        "state_path": str(state_path),
        "latest_output_path": str(latest_output_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shadow-root", type=Path, default=Path(os.environ.get("SCREENER_SHADOW_ROOT", "shadow_acceptance_v3335")))
    parser.add_argument("--state", type=Path, default=Path(os.environ.get("SCREENER_PAPER_SIGNAL_STATE", ".screener_state/spot_paper_signal_research_v1.json")))
    parser.add_argument("--events", type=Path, default=Path(os.environ.get("SCREENER_PAPER_SIGNAL_EVENTS", ".screener_state/spot_paper_signal_events_v1.jsonl")))
    parser.add_argument("--latest-output", type=Path, default=Path(os.environ.get("SCREENER_PAPER_SIGNAL_LATEST", ".screener_state/spot_paper_signals_latest_v1.json")))
    parser.add_argument("--max-hold-hours", type=float, default=float(os.environ.get("SCREENER_PAPER_SIGNAL_MAX_HOLD_HOURS", "168")))
    parser.add_argument("--interval-seconds", type=float, default=float(os.environ.get("SCREENER_PAPER_SIGNAL_INTERVAL_SECONDS", "60")))
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    while True:
        result = process_cycle(
            shadow_root=args.shadow_root,
            state_path=args.state,
            events_path=args.events,
            latest_output_path=args.latest_output,
            max_hold_hours=args.max_hold_hours,
            dry_run=args.dry_run,
        )
        print(json.dumps(result, sort_keys=True), flush=True)
        if args.once:
            return 0 if not result["errors"] else 2
        time.sleep(max(30.0, args.interval_seconds))


if __name__ == "__main__":
    raise SystemExit(main())
