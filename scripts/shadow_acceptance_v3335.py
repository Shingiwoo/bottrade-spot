#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import CONFIG, VERSION
from screener_v33.lifecycle_store import update_outcome
from screener_v33.telegram_notifier import notify_lifecycle_events

JSON_FILES = {
    "main_sendable": "hasil_screener_v3_3.json",
    "main_risk": "hasil_screener_risk_v3_3.json",
    "main_blocked": "hasil_screener_blocked_v3_3.json",
    "gainer_diagnostic": "hasil_gainer_diagnostic_v3_3.json",
    "leader_rotation": "hasil_leader_rotation_v3335.json",
    "pump_sendable": "hasil_pump_watch_v3_3.json",
    "pump_risk": "hasil_pump_watch_risk_v3_3.json",
    "ready": "hasil_ready_signal_v3_3.json",
    "metrics": "hasil_scan_metrics_v3_3.json",
}
TERMINAL = {"TARGET_FIRST", "STOP_FIRST", "INVALID_BEFORE_FILL"}


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def utc(value: Any) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def canonical_plan(record: dict[str, Any]) -> dict[str, Any]:
    signal = record.get("canonical_signal") if isinstance(record.get("canonical_signal"), dict) else None
    source = signal or record
    if source.get("entry_zone") and source.get("invalid_below") is not None:
        return {
            "ready_at": source.get("ready_at") or record.get("validated_at") or record.get("snapshot_as_of"),
            "entry_reference": source.get("entry_reference"),
            "entry_zone": source.get("entry_zone"),
            "invalid_below": source.get("invalid_below"),
            "targets": source.get("targets", []),
            "tp1": source.get("tp1"),
            "planned_rr": source.get("planned_rr", source.get("rr")),
        }
    trade = record.get("trade_reference") or record.get("trade_plan") or {}
    return {
        "ready_at": record.get("validated_at") or record.get("snapshot_as_of"),
        "entry_reference": trade.get("entry_reference"),
        "entry_zone": trade.get("entry_zone"),
        "invalid_below": trade.get("invalid_below"),
        "targets": trade.get("targets", []),
        "tp1": trade.get("tp1"),
        "planned_rr": trade.get("planned_rr", trade.get("rr")),
    }


def ready_key(record: dict[str, Any]) -> str:
    return str(
        record.get("state_key")
        or record.get("signal_id")
        or "::".join([
            str(record.get("symbol", "UNKNOWN")),
            str(record.get("plan_generation_id") or record.get("ready_at") or "NO_GENERATION"),
        ])
    )


def classify_ordered_trades(
    trades: pd.DataFrame,
    *,
    entry: float,
    stop: float,
    target: float,
    ready_at: pd.Timestamp,
) -> dict[str, Any]:
    """Resolve first event and retain post-stop path diagnostics."""
    if trades.empty:
        return {"outcome": "PENDING", "classification": "NO_AGG_TRADES"}
    ordered = trades.sort_values(["time", "agg_id"]).copy()
    prices = ordered["price"].astype(float)
    times = ordered["time"]
    first_event_index = None
    outcome = "FILLED_NO_EVENT"
    for index, price in prices.items():
        if price <= stop:
            outcome = "STOP_FIRST"
            first_event_index = index
            break
        if price >= target:
            outcome = "TARGET_FIRST"
            first_event_index = index
            break
    before = ordered if first_event_index is None else ordered.loc[:first_event_index]
    before_prices = before["price"].astype(float)
    mfe = (float(before_prices.max()) / entry - 1.0) * 100.0
    mae = (float(before_prices.min()) / entry - 1.0) * 100.0
    payload: dict[str, Any] = {
        "outcome": outcome,
        "classification": outcome,
        "entry_time": ready_at.isoformat(),
        "event_time": None,
        "event_price": None,
        "mfe_before_event_pct": round(mfe, 6),
        "mae_before_event_pct": round(mae, 6),
        "window_high": round(float(prices.max()), 12),
        "window_low": round(float(prices.min()), 12),
    }
    if first_event_index is None:
        return payload
    event_row = ordered.loc[first_event_index]
    event_time = utc(event_row["time"])
    event_price = float(event_row["price"])
    payload.update({
        "event_time": event_time.isoformat(),
        "event_price": round(event_price, 12),
        "time_to_event_minutes": round((event_time - ready_at).total_seconds() / 60.0, 4),
        "result_pct": round((event_price / entry - 1.0) * 100.0, 6),
    })
    if outcome == "TARGET_FIRST":
        payload["classification"] = "TARGET_FIRST"
        return payload
    after = ordered[ordered["time"] >= event_row["time"]]
    after_prices = after["price"].astype(float)
    post_low = float(after_prices.min())
    post_high = float(after_prices.max())
    recovered_rows = after[after["price"].astype(float) >= entry]
    target_rows = after[after["price"].astype(float) >= target]
    payload.update({
        "post_stop_low": round(post_low, 12),
        "post_stop_high": round(post_high, 12),
        "post_stop_low_pct": round((post_low / entry - 1.0) * 100.0, 6),
        "post_stop_high_pct": round((post_high / entry - 1.0) * 100.0, 6),
        "recovered_entry_after_stop": not recovered_rows.empty,
        "target_level_after_stop": not target_rows.empty,
        "time_to_post_stop_recovery_minutes": (
            round((utc(recovered_rows.iloc[0]["time"]) - event_time).total_seconds() / 60.0, 4)
            if not recovered_rows.empty else None
        ),
    })
    if not target_rows.empty:
        payload["classification"] = "STOP_THEN_TARGET_LEVEL"
    elif not recovered_rows.empty:
        payload["classification"] = "STOP_THEN_REBOUND_ENTRY"
    else:
        payload["classification"] = "STOP_CONTINUED_DOWN"
    return payload


def resolve_ready_outcome(client: BinancePublicClient, state: dict[str, Any], now: pd.Timestamp) -> dict[str, Any]:
    plan = state["plan"]
    if not plan.get("ready_at"):
        return {"outcome": "UNRESOLVED", "classification": "READY_TIME_MISSING"}
    ready_at = utc(plan["ready_at"])
    if now <= ready_at:
        return {"outcome": "PENDING", "classification": "NO_FUTURE_WINDOW"}
    targets = plan.get("targets") or []
    target = plan.get("tp1")
    if target is None and targets and isinstance(targets[0], dict):
        target = targets[0].get("price")
    if target is None or plan.get("invalid_below") is None:
        return {"outcome": "UNRESOLVED", "classification": "PLAN_FIELDS_MISSING"}
    entry = float(plan.get("entry_reference") or (plan.get("entry_zone") or [0, 0])[1])
    try:
        trades = client.get_aggregate_trades_between_paginated(
            symbol=state["symbol"], start=ready_at, end=now,
        )
    except Exception as exc:
        return {"outcome": "PENDING", "classification": f"AGG_TRADES_ERROR:{type(exc).__name__}"}
    return classify_ordered_trades(
        trades,
        entry=entry,
        stop=float(plan["invalid_below"]),
        target=float(target),
        ready_at=ready_at,
    )


def collect_run(output_dir: Path, started_at: pd.Timestamp, rc: int) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "started_at": started_at.isoformat(),
        "completed_at": pd.Timestamp.now(tz="UTC").isoformat(),
        "exit_code": rc,
        "output_dir": str(output_dir),
    }
    for key, filename in JSON_FILES.items():
        payload[key] = read_json(output_dir / filename, {} if key == "metrics" else [])
    candidates: list[dict[str, Any]] = []
    groups = ("main_sendable", "main_risk", "main_blocked", "gainer_diagnostic", "pump_sendable", "pump_risk")
    for group in groups:
        for record in payload.get(group, []):
            smc = record.get("smc_confluence") or {}
            candidates.append({
                "group": group,
                "symbol": record.get("symbol"),
                "mode": record.get("best_mode") or record.get("watch_lane"),
                "status": record.get("status"),
                "diagnostic_promoted": bool(record.get("diagnostic_promoted", False)),
                "smc_confluence": bool(smc.get("production_confluence", False)),
                "smc_score": int(smc.get("score", 0) or 0),
                "smc_direction_pass": bool((smc.get("ready_direction_gate") or {}).get("passed", True)),
                "snr_room_gate_pass": bool((record.get("support_resistance") or {}).get("room_gate_pass", True)),
                "support_maturity_pass": bool((record.get("support_resistance") or {}).get("support_maturity_gate_pass", True)),
            })
    payload["candidate_funnel"] = {
        "candidate_total": len(candidates),
        "by_group": dict(Counter(item["group"] for item in candidates)),
        "by_mode": dict(Counter(str(item["mode"]) for item in candidates)),
        "by_status": dict(Counter(str(item["status"]) for item in candidates)),
        "ready_total": len(payload.get("ready", [])),
        "smc_confluence_candidate_total": sum(1 for item in candidates if item["smc_confluence"]),
        "smc_direction_conflict_total": sum(1 for item in candidates if not item["smc_direction_pass"]),
        "snr_room_block_total": sum(1 for item in candidates if not item["snr_room_gate_pass"]),
        "support_maturity_block_total": sum(1 for item in candidates if not item["support_maturity_pass"]),
        "pre_pump_promoted_total": sum(1 for item in candidates if item["diagnostic_promoted"]),
        "pre_pump_watch_total": sum(1 for item in candidates if item["status"] == "PRE_PUMP_WATCH"),
        "pre_pump_wait_retest_total": sum(1 for item in candidates if item["status"] == "WAIT_RETEST"),
        "pre_pump_armed_total": sum(1 for item in candidates if item["status"] == "ARMED"),
        "pre_pump_wait_trigger_total": sum(1 for item in candidates if item["mode"] == "PRE_PUMP_STRUCTURE_ARMED" and item["status"] == "WAIT_TRIGGER"),
        "pre_pump_wait_rearm_total": sum(1 for item in candidates if str(item["status"]).startswith("WAIT_REARM")),
    }
    return payload



def compact_run_record(run: dict[str, Any]) -> dict[str, Any]:
    """Retain cumulative metrics while leaving full arrays in run_* artifacts."""
    return {
        "schema_version": "1.2.0-compact",
        "started_at": run.get("started_at"),
        "completed_at": run.get("completed_at"),
        "exit_code": run.get("exit_code"),
        "output_dir": run.get("output_dir"),
        "log_path": run.get("log_path"),
        "candidate_funnel": dict(run.get("candidate_funnel") or {}),
        "forward_high_mover": dict(
            (run.get("metrics") or {}).get("forward_high_mover") or {}
        ),
    }

def lifecycle_event(state: dict[str, Any], outcome: dict[str, Any]) -> dict[str, Any]:
    plan = state.get("plan") or {}
    event_type = str(outcome.get("outcome", "UNKNOWN"))
    return {
        "event_type": event_type,
        "classification": outcome.get("classification"),
        "symbol": state.get("symbol"),
        "signal_id": state.get("signal_id"),
        "position_id": f"shadow:{state.get('signal_id') or state.get('plan_generation_id')}",
        "plan_generation_id": state.get("plan_generation_id"),
        "entry_price": plan.get("entry_reference"),
        "invalid_below": plan.get("invalid_below"),
        "event_price": outcome.get("event_price"),
        "result_pct": outcome.get("result_pct"),
        "event_time": outcome.get("event_time"),
        "paper_shadow": True,
    }


def summarize(
    runs: list[dict[str, Any]],
    ready_states: dict[str, Any],
    *,
    started: pd.Timestamp,
    deadline: pd.Timestamp,
) -> dict[str, Any]:
    current_states = {
        key: state for key, state in ready_states.items()
        if state.get("plan", {}).get("ready_at") and started <= utc(state["plan"]["ready_at"]) <= deadline
    }
    outcomes = Counter(str((state.get("outcome") or {}).get("outcome", "PENDING")) for state in current_states.values())
    classifications = Counter(str((state.get("outcome") or {}).get("classification", "UNKNOWN")) for state in current_states.values())
    return {
        "schema_version": "1.1.0",
        "screener_version": VERSION,
        "shadow_started_at": started.isoformat(),
        "shadow_deadline": deadline.isoformat(),
        "run_count": len(runs),
        "first_run_at": runs[0]["started_at"] if runs else None,
        "last_run_at": runs[-1]["completed_at"] if runs else None,
        "candidate_by_status": dict(sum(
            (
                Counter({str(status): int(count) for status, count in (run.get("candidate_funnel", {}).get("by_status", {}) or {}).items()})
                for run in runs
            ),
            Counter(),
        )),
        "pre_pump_promotion": {
            "promoted_total": sum(int(run.get("candidate_funnel", {}).get("pre_pump_promoted_total", 0)) for run in runs),
            "watch_total": sum(int(run.get("candidate_funnel", {}).get("pre_pump_watch_total", 0)) for run in runs),
            "wait_retest_total": sum(int(run.get("candidate_funnel", {}).get("pre_pump_wait_retest_total", 0)) for run in runs),
            "armed_total": sum(int(run.get("candidate_funnel", {}).get("pre_pump_armed_total", 0)) for run in runs),
            "wait_trigger_total": sum(int(run.get("candidate_funnel", {}).get("pre_pump_wait_trigger_total", 0)) for run in runs),
            "wait_rearm_total": sum(int(run.get("candidate_funnel", {}).get("pre_pump_wait_rearm_total", 0)) for run in runs),
        },
        "historical_ready_ignored": len(ready_states) - len(current_states),
        "current_window_ready_total": len(current_states),
        "current_window_outcomes": dict(outcomes),
        "current_window_classifications": dict(classifications),
        "ready_states_current_window": current_states,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration-hours", type=float, default=0.0)
    parser.add_argument("--interval-minutes", type=int, default=int(CONFIG["SHADOW_ACCEPTANCE_DEFAULT_INTERVAL_MINUTES"]))
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--output-root", default="shadow_acceptance_v3335")
    parser.add_argument("--max-symbols", type=int, default=400)
    parser.add_argument("--workers", type=int, default=int(CONFIG["MAX_WORKERS"]))
    parser.add_argument("--revalidation-workers", type=int, default=int(CONFIG["REVALIDATION_WORKERS"]))
    args = parser.parse_args()

    root = Path(args.output_root)
    root.mkdir(parents=True, exist_ok=True)
    metadata_path = root / "shadow_metadata_v3335.json"
    metadata = read_json(metadata_path, {})
    if metadata.get("shadow_started_at"):
        started = utc(metadata["shadow_started_at"])
        deadline = utc(metadata["shadow_deadline"])
    else:
        started = pd.Timestamp.now(tz="UTC")
        deadline = started + pd.to_timedelta(max(0.0, args.duration_hours), unit="h")
        metadata = {
            "schema_version": "1.0.0",
            "screener_version": VERSION,
            "shadow_started_at": started.isoformat(),
            "shadow_deadline": deadline.isoformat(),
            "state_policy": "CURRENT_WINDOW_ONLY_NO_IMPORTED_READY_STATE",
        }
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    runs_path = root / "runs.jsonl"
    state_path = root / "ready_state_v3335.json"
    summary_path = root / "shadow_summary_v3335.json"
    lifecycle_path = root / "lifecycle_store_v3335.json"
    ready_states = read_json(state_path, {})
    runs: list[dict[str, Any]] = []
    if runs_path.exists():
        with runs_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    runs.append(compact_run_record(json.loads(line)))
                except json.JSONDecodeError:
                    continue

    iteration = 0
    client = BinancePublicClient()
    while True:
        iteration += 1
        run_started = pd.Timestamp.now(tz="UTC")
        stamp = run_started.strftime("%Y%m%dT%H%M%SZ")
        output_dir = root / f"run_{stamp}"
        child_env = dict(os.environ)
        child_env["SCREENER_LIFECYCLE_STORE"] = str(lifecycle_path.resolve())
        child_env["SCREENER_SHADOW_MODE"] = "1"
        child_env["SCREENER_ENFORCE_MODE_QUARANTINE"] = "1"
        child_env.setdefault("SCREENER_GAINER_PERSISTENCE_STORE", str((root / "gainer_persistence_v3335.json").resolve()))
        child_env.setdefault("SCREENER_FORWARD_TRACKER_STORE", str((root / "forward_high_mover_v3335.json").resolve()))
        child_env.setdefault("SCREENER_FORWARD_TRACKER_JOURNAL", str((root / "forward_high_mover_v3335.jsonl").resolve()))
        command = [
            sys.executable, str(ROOT / "coin_screener_v3_3.py"),
            "--max-symbols", str(args.max_symbols),
            "--workers", str(args.workers),
            "--revalidation-workers", str(args.revalidation_workers),
            "--pump-table-mode", "compact",
            "--output-dir", str(output_dir),
            "--log-level", "INFO",
        ]
        log_path = root / f"run_{stamp}.log"
        with log_path.open("w", encoding="utf-8") as log:
            completed = subprocess.run(command, cwd=ROOT, env=child_env, stdout=log, stderr=subprocess.STDOUT, check=False)
        full_run = collect_run(output_dir, run_started, completed.returncode)
        full_run["log_path"] = str(log_path)

        for record in full_run.get("ready", []):
            key = ready_key(record)
            if key not in ready_states:
                plan = canonical_plan(record)
                ready_states[key] = {
                    "state_key": key,
                    "signal_id": record.get("signal_id"),
                    "symbol": record.get("symbol"),
                    "mode": record.get("best_mode") or record.get("lane"),
                    "plan_generation_id": record.get("plan_generation_id"),
                    "signal_generation": record.get("signal_generation", 1),
                    "episode_id": record.get("episode_id"),
                    "smc_confluence": record.get("smc_confluence", {}),
                    "support_resistance": record.get("support_resistance", {}),
                    "pre_pump_structure": record.get("pre_pump_structure", {}),
                    "plan": plan,
                    "outcome": {"outcome": "PENDING", "classification": "PENDING"},
                }


        run = compact_run_record(full_run)
        runs.append(run)
        with runs_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(run, ensure_ascii=False) + "\n")
        del full_run

        now = pd.Timestamp.now(tz="UTC")
        lifecycle_events: list[dict[str, Any]] = []
        for state in ready_states.values():
            prior_outcome = str((state.get("outcome") or {}).get("outcome", "PENDING"))
            new_outcome = resolve_ready_outcome(client, state, now)
            state["outcome"] = new_outcome
            state["updated_at"] = now.isoformat()
            current_outcome = str(new_outcome.get("outcome", "PENDING"))
            if current_outcome in TERMINAL and prior_outcome not in TERMINAL:
                lifecycle_events.append(lifecycle_event(state, new_outcome))
            if state.get("plan_generation_id"):
                update_outcome(
                    str(state["plan_generation_id"]), current_outcome,
                    new_outcome.get("event_time"), path=lifecycle_path,
                )
        if lifecycle_events:
            notify_lifecycle_events(lifecycle_events)
        state_path.write_text(json.dumps(ready_states, indent=2, ensure_ascii=False), encoding="utf-8")
        summary = summarize(runs, ready_states, started=started, deadline=deadline)
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"SHADOW_RUN={iteration} exit={completed.returncode} "
            f"candidates={run['candidate_funnel']['candidate_total']} "
            f"ready={run['candidate_funnel']['ready_total']} summary={summary_path}"
        )
        if args.once or args.duration_hours <= 0 or pd.Timestamp.now(tz="UTC") >= deadline:
            break
        time.sleep(max(60, args.interval_minutes * 60))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
