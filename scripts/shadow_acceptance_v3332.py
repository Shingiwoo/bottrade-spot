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
from screener_v33.indicators import resolve_trade_sequence
from screener_v33.lifecycle_store import update_outcome


JSON_FILES = {
    "main_sendable": "hasil_screener_v3_3.json",
    "main_risk": "hasil_screener_risk_v3_3.json",
    "main_blocked": "hasil_screener_blocked_v3_3.json",
    "gainer_diagnostic": "hasil_gainer_diagnostic_v3_3.json",
    "pump_sendable": "hasil_pump_watch_v3_3.json",
    "pump_risk": "hasil_pump_watch_risk_v3_3.json",
    "ready": "hasil_ready_signal_v3_3.json",
    "metrics": "hasil_scan_metrics_v3_3.json",
}


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def canonical_plan(record: dict[str, Any]) -> dict[str, Any]:
    signal = record.get("canonical_signal", {})
    if isinstance(signal, dict) and signal:
        return {
            "ready_at": signal.get("ready_at"),
            "entry_reference": signal.get("entry_reference"),
            "entry_zone": signal.get("entry_zone"),
            "invalid_below": signal.get("invalid_below"),
            "targets": signal.get("targets", []),
        }
    trade = record.get("trade_reference") or record.get("trade_plan") or {}
    return {
        "ready_at": record.get("validated_at") or record.get("snapshot_as_of"),
        "entry_reference": trade.get("entry_reference"),
        "entry_zone": trade.get("entry_zone"),
        "invalid_below": trade.get("invalid_below"),
        "targets": trade.get("targets", []),
    }


def ready_key(record: dict[str, Any]) -> str:
    return "::".join([
        str(record.get("symbol", "UNKNOWN")),
        str(record.get("plan_generation_id") or record.get("snapshot_as_of") or "NO_GENERATION"),
    ])


def resolve_ready_outcome(
    client: BinancePublicClient,
    state: dict[str, Any],
    now: pd.Timestamp,
) -> dict[str, Any]:
    plan = state["plan"]
    ready_at = pd.Timestamp(plan["ready_at"])
    if ready_at.tzinfo is None:
        ready_at = ready_at.tz_localize("UTC")
    if now <= ready_at:
        return {"outcome": "PENDING", "reason": "NO_FUTURE_WINDOW"}
    targets = plan.get("targets") or []
    if not targets or plan.get("invalid_below") is None:
        return {"outcome": "UNRESOLVED", "reason": "PLAN_FIELDS_MISSING"}
    try:
        trades = client.get_aggregate_trades_between_paginated(
            symbol=state["symbol"],
            start=ready_at,
            end=now,
        )
    except Exception as exc:
        return {"outcome": "PENDING", "reason": f"AGG_TRADES_ERROR:{type(exc).__name__}"}
    if trades.empty:
        return {"outcome": "PENDING", "reason": "NO_AGG_TRADES"}
    entry = float(plan.get("entry_reference") or (plan.get("entry_zone") or [0, 0])[1])
    result = resolve_trade_sequence(
        trades,
        entry_price=entry,
        stop_price=float(plan["invalid_below"]),
        target_price=float(targets[0]["price"]),
        already_filled=True,
        initial_entry_time=ready_at.isoformat(),
    )
    return result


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
    for group in ("main_sendable", "main_risk", "main_blocked", "gainer_diagnostic", "pump_sendable", "pump_risk"):
        for record in payload.get(group, []):
            candidates.append({
                "group": group,
                "symbol": record.get("symbol"),
                "mode": record.get("best_mode") or record.get("watch_lane"),
                "status": record.get("status"),
                "plan_generation_id": record.get("plan_generation_id"),
                "snapshot_as_of": record.get("snapshot_as_of"),
                "rearmed_after_invalid_before_fill": record.get(
                    "rearmed_after_invalid_before_fill", False
                ),
                "smc_score": int((record.get("smc_confluence") or {}).get("score", 0) or 0),
                "smc_structure_score": int((record.get("smc_confluence") or {}).get("structure_score", 0) or 0),
                "smc_execution_score": int((record.get("smc_confluence") or {}).get("execution_readiness_score", 0) or 0),
                "smc_direction_pass": bool(((record.get("smc_confluence") or {}).get("ready_direction_gate") or {}).get("passed", True)),
                "smc_confluence": bool((record.get("smc_confluence") or {}).get("production_confluence", False)),
                "snr_room_gate_pass": bool((record.get("support_resistance") or {}).get("room_gate_pass", True)),
                "diagnostic_promoted": bool(record.get("diagnostic_promoted", False)),
                "pre_pump_status": (record.get("pre_pump_structure") or {}).get("status"),
            })
    payload["candidate_funnel"] = {
        "candidate_total": len(candidates),
        "by_group": dict(Counter(item["group"] for item in candidates)),
        "by_mode": dict(Counter(str(item["mode"]) for item in candidates)),
        "by_status": dict(Counter(str(item["status"]) for item in candidates)),
        "ready_total": len(payload.get("ready", [])),
        "rearmed_candidate_total": sum(
            1 for item in candidates if item["rearmed_after_invalid_before_fill"]
        ),
        "smc_confluence_candidate_total": sum(
            1 for item in candidates if item["smc_confluence"]
        ),
        "smc_score_distribution": dict(Counter(
            str(item["smc_score"]) for item in candidates
        )),
        "smc_structure_score_distribution": dict(Counter(
            str(item["smc_structure_score"]) for item in candidates
        )),
        "smc_execution_score_distribution": dict(Counter(
            str(item["smc_execution_score"]) for item in candidates
        )),
        "smc_direction_conflict_total": sum(
            1 for item in candidates if not item["smc_direction_pass"]
        ),
        "snr_room_block_total": sum(
            1 for item in candidates if not item["snr_room_gate_pass"]
        ),
        "pre_pump_promoted_total": sum(
            1 for item in candidates if item["diagnostic_promoted"]
        ),
        "pre_pump_watch_total": sum(
            1 for item in candidates if item["status"] == "PRE_PUMP_WATCH"
        ),
        "pre_pump_wait_trigger_total": sum(
            1
            for item in candidates
            if item["mode"] == "PRE_PUMP_STRUCTURE_ARMED"
            and item["status"] == "WAIT_TRIGGER"
        ),
    }
    return payload


def summarize(runs: list[dict[str, Any]], ready_states: dict[str, Any]) -> dict[str, Any]:
    mode_candidates: Counter[str] = Counter()
    status_candidates: Counter[str] = Counter()
    conversion: defaultdict[str, dict[str, int]] = defaultdict(lambda: {"candidate": 0, "ready": 0})
    for run in runs:
        funnel = run.get("candidate_funnel", {})
        mode_candidates.update(funnel.get("by_mode", {}))
        status_candidates.update(funnel.get("by_status", {}))
        seen_modes: Counter[str] = Counter()
        for group in ("main_sendable", "main_risk", "main_blocked", "gainer_diagnostic", "pump_sendable", "pump_risk"):
            for record in run.get(group, []):
                mode = str(record.get("best_mode") or record.get("watch_lane") or "UNKNOWN")
                seen_modes[mode] += 1
        ready_modes: Counter[str] = Counter(
            str(record.get("best_mode") or record.get("watch_lane") or "UNKNOWN")
            for record in run.get("ready", [])
        )
        for mode, count in seen_modes.items():
            conversion[mode]["candidate"] += count
        for mode, count in ready_modes.items():
            conversion[mode]["ready"] += count

    outcomes = Counter(
        str(item.get("outcome", {}).get("outcome", "PENDING"))
        for item in ready_states.values()
    )
    positive_controls: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in ready_states.values():
        if item.get("outcome", {}).get("outcome") == "TARGET_FIRST":
            positive_controls[str(item.get("mode", "UNKNOWN"))].append({
                "symbol": item.get("symbol"),
                "plan_generation_id": item.get("plan_generation_id"),
                "ready_at": item.get("plan", {}).get("ready_at"),
                "event_time": item.get("outcome", {}).get("event_time"),
                "smc_score": int((item.get("smc_confluence") or {}).get("score", 0) or 0),
                "smc_positives": list((item.get("smc_confluence") or {}).get("positives", [])),
                "source": "LIVE_SHADOW_ACCEPTANCE_V3332",
            })
    return {
        "schema_version": "1.0.0",
        "screener_version": VERSION,
        "run_count": len(runs),
        "first_run_at": runs[0]["started_at"] if runs else None,
        "last_run_at": runs[-1]["completed_at"] if runs else None,
        "candidate_by_mode": dict(mode_candidates),
        "candidate_by_status": dict(status_candidates),
        "candidate_to_ready_conversion": {
            mode: {
                **counts,
                "conversion_pct": round(counts["ready"] / counts["candidate"] * 100.0, 4)
                if counts["candidate"] else 0.0,
            }
            for mode, counts in sorted(conversion.items())
        },
        "pre_pump_promotion": {
            "promoted_total": sum(
                int(run.get("candidate_funnel", {}).get("pre_pump_promoted_total", 0))
                for run in runs
            ),
            "watch_total": sum(
                int(run.get("candidate_funnel", {}).get("pre_pump_watch_total", 0))
                for run in runs
            ),
            "wait_trigger_total": sum(
                int(run.get("candidate_funnel", {}).get("pre_pump_wait_trigger_total", 0))
                for run in runs
            ),
            "policy": "STRICT_DIAGNOSTIC_TO_PRE_PUMP_PROMOTION",
        },
        "smc_shadow": {
            "confluence_candidate_total": sum(
                int(run.get("candidate_funnel", {}).get("smc_confluence_candidate_total", 0))
                for run in runs
            ),
            "score_distribution": dict(Counter(
                score
                for run in runs
                for score, count in run.get("candidate_funnel", {}).get("smc_score_distribution", {}).items()
                for _ in range(int(count))
            )),
            "direction_conflict_total": sum(
                int(run.get("candidate_funnel", {}).get("smc_direction_conflict_total", 0))
                for run in runs
            ),
            "snr_room_block_total": sum(
                int(run.get("candidate_funnel", {}).get("snr_room_block_total", 0))
                for run in runs
            ),
            "policy": "RECENCY_AWARE_SMC_PLUS_POINT_IN_TIME_SNR_GATES",
        },
        "ready_plan_total": len(ready_states),
        "outcomes": dict(outcomes),
        "positive_mode_controls": dict(positive_controls),
        "ready_states": ready_states,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration-hours", type=float, default=0.0)
    parser.add_argument(
        "--interval-minutes",
        type=int,
        default=int(CONFIG["SHADOW_ACCEPTANCE_DEFAULT_INTERVAL_MINUTES"]),
    )
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--output-root", default="shadow_acceptance_v3332")
    parser.add_argument("--max-symbols", type=int, default=400)
    parser.add_argument("--workers", type=int, default=20)
    parser.add_argument("--revalidation-workers", type=int, default=10)
    args = parser.parse_args()

    root = Path(args.output_root)
    root.mkdir(parents=True, exist_ok=True)
    runs_path = root / "runs.jsonl"
    state_path = root / "ready_state.json"
    summary_path = root / "shadow_summary_v3332.json"
    ready_states = read_json(state_path, {})
    runs: list[dict[str, Any]] = []
    if runs_path.exists():
        for line in runs_path.read_text(encoding="utf-8").splitlines():
            try:
                runs.append(json.loads(line))
            except json.JSONDecodeError:
                continue

    started = pd.Timestamp.now(tz="UTC")
    deadline = started + pd.to_timedelta(max(0.0, args.duration_hours), unit="h")
    iteration = 0
    client = BinancePublicClient()
    while True:
        iteration += 1
        run_started = pd.Timestamp.now(tz="UTC")
        stamp = run_started.strftime("%Y%m%dT%H%M%SZ")
        output_dir = root / f"run_{stamp}"
        lifecycle_path = root / "lifecycle_store_v3332.json"
        child_env = dict(os.environ)
        child_env["SCREENER_LIFECYCLE_STORE"] = str(lifecycle_path.resolve())
        child_env["SCREENER_SHADOW_MODE"] = "1"
        child_env["SCREENER_ENFORCE_MODE_QUARANTINE"] = "1"
        command = [
            sys.executable,
            str(ROOT / "coin_screener_v3_3.py"),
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
        run = collect_run(output_dir, run_started, completed.returncode)
        run["log_path"] = str(log_path)
        runs.append(run)
        with runs_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(run, ensure_ascii=False) + "\n")

        for record in run.get("ready", []):
            key = ready_key(record)
            if key not in ready_states:
                plan = canonical_plan(record)
                ready_states[key] = {
                    "symbol": record.get("symbol"),
                    "mode": record.get("best_mode") or record.get("watch_lane"),
                    "plan_generation_id": record.get("plan_generation_id"),
                    "episode_id": record.get("episode_id"),
                    "rearmed_after_invalid_before_fill": record.get(
                        "rearmed_after_invalid_before_fill", False
                    ),
                    "smc_confluence": record.get("smc_confluence", {}),
                    "plan": plan,
                    "outcome": {"outcome": "PENDING"},
                }
        now = pd.Timestamp.now(tz="UTC")
        for key, state in ready_states.items():
            if state.get("outcome", {}).get("outcome") in {"TARGET_FIRST", "STOP_FIRST"}:
                continue
            state["outcome"] = resolve_ready_outcome(client, state, now)
            state["updated_at"] = now.isoformat()
            outcome_name = str(state.get("outcome", {}).get("outcome", "PENDING"))
            if state.get("plan_generation_id"):
                update_outcome(
                    str(state["plan_generation_id"]),
                    outcome_name,
                    state.get("outcome", {}).get("event_time"),
                    path=lifecycle_path,
                )
        state_path.write_text(json.dumps(ready_states, indent=2, ensure_ascii=False), encoding="utf-8")
        summary = summarize(runs, ready_states)
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"SHADOW_RUN={iteration} exit={completed.returncode} "
            f"candidates={run['candidate_funnel']['candidate_total']} "
            f"ready={run['candidate_funnel']['ready_total']} "
            f"summary={summary_path}"
        )

        if args.once or args.duration_hours <= 0 or pd.Timestamp.now(tz="UTC") >= deadline:
            break
        time.sleep(max(60, args.interval_minutes * 60))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
