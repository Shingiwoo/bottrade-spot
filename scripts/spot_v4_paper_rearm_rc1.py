#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4.0.0-rc1 paper READY owner.

The V4-owned discovery journal is the only symbol source. This wrapper reuses
the already-regressed V4 generation-rearm qualification engine, but changes its
ownership contract from challenger shadow to the active V4 paper cohort:

* no v3.3.35 runtime tracker or mutable state is consumed;
* every recent V4-discovered lineage is eligible for V4 rearm evaluation; legacy
  WATCH/ARMED state is not an admission requirement;
* generation-scoped rearm and fresh room/risk/SMC/anti-chase revalidation stay
  unchanged;
* a qualified V4 generation becomes the canonical READY of the V4 paper cohort,
  is frozen before outcome evidence, and is settled by the V4 paper ledger;
* live Binance order eligibility remains false.
"""

import argparse
from datetime import UTC, datetime, timedelta
import fcntl
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_RC1_PAPER_REARM_OWNER_V1"
VERSION = "4.0.0-rc1-paper"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PAPER_ONLY"
DISCOVERY_POLICY = "V4_NATIVE_FRESH_STATE_INHERITED_VALIDATED_DISCOVERY"
UNIVERSE_POLICY = "ALL_RECENT_V4_DISCOVERED_LEGACY_WATCH_NOT_REQUIRED"
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1")
DEFAULT_GIT_ROOT = Path("/home/bottrade-spot-sync")


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def signal_id(symbol: str, generation_id: str, ready_at: Any) -> str:
    raw = f"{symbol}|{generation_id}|{ready_at}|{VERSION}".encode("utf-8")
    return "V4R1-" + hashlib.sha256(raw).hexdigest()[:18]


def build_rc1_universe(live: Any):
    """Return an admission function that follows every recent V4 discovery.

    WATCH/ARMED timestamps remain useful only for ordering API budget. They never
    decide whether a recently discovered V4 lineage is allowed into the rearm
    evaluator. This removes the remaining behavioral dependency on the legacy
    WATCH/ARMED promotion path that the false-negative audit identified as
    defective.
    """

    def build(
        observations: Mapping[str, Mapping[str, Any]],
        *,
        cutover: datetime,
        now: datetime,
        active_hours: float,
        max_symbols: int,
    ) -> list[dict[str, Any]]:
        cutoff = now - timedelta(hours=max(1.0, float(active_hours)))
        rows: list[dict[str, Any]] = []
        for symbol, raw in observations.items():
            if not isinstance(raw, Mapping):
                continue
            observation = dict(raw)
            discovered = live.ts(observation.get("first_discovered_at"))
            if discovered is None:
                continue
            last_seen = live.ts(observation.get("last_observed_at") or observation.get("checkpoint_at"))
            if last_seen is not None and last_seen < cutoff:
                continue
            current_move = live.fnum(observation.get("last_forward_return_pct")) or 0.0
            peak_move = live.fnum(observation.get("max_forward_return_pct")) or 0.0
            watch_rank = 2 if observation.get("first_armed_at") else 1 if observation.get("first_watch_at") else 0
            rows.append({
                "symbol": str(symbol).upper(),
                "observation": observation,
                "scan_anchor_at": live.discovery_anchor(observation, cutover),
                "priority": (
                    watch_rank,
                    max(current_move, peak_move, 0.0),
                    discovered.timestamp(),
                    last_seen.timestamp() if last_seen else 0.0,
                ),
            })
        rows.sort(key=lambda row: row["priority"], reverse=True)
        return rows[: max(1, int(max_symbols))]

    return build


def patch_live_module(live: Any) -> None:
    """Turn the validated shadow engine into the V4 RC1 paper owner.

    Qualification math is not patched. Ownership, universe admission and
    Telegram presentation are changed for the versioned RC1 paper cohort.
    """
    live.MODEL = MODEL
    live.EXECUTION_EFFECT = EXECUTION_EFFECT
    live.DISCOVERY_SOURCE_POLICY = DISCOVERY_POLICY
    live.build_live_universe = build_rc1_universe(live)
    original_feed = live._generation_feed_record

    def paper_feed(**kwargs: Any) -> dict[str, Any]:
        row = dict(original_feed(**kwargs))
        symbol = str(row.get("symbol") or "").upper()
        generation_id = str(row.get("generation_id") or "")
        ready_at = row.get("ready_at") or row.get("trigger_at")
        row.update({
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "strategy_version": VERSION,
            "execution_effect": EXECUTION_EFFECT,
            "status": "READY_SIGNAL",
            "event_type": "READY_SIGNAL",
            "canonical_ready": True,
            "paper_execution_eligible": True,
            "live_execution_eligible": False,
            "signal_id": signal_id(symbol, generation_id, ready_at),
            "discovery_source_policy": DISCOVERY_POLICY,
            "universe_policy": UNIVERSE_POLICY,
            "v4_paper_owner": True,
            "v3335_runtime_dependency": False,
        })
        for key in list(row):
            if key.startswith("control_v3335_"):
                row.pop(key, None)
        observation = kwargs.get("observation")
        if isinstance(observation, Mapping):
            row["v4_first_discovered_at"] = observation.get("first_discovered_at")
            row["v4_first_watch_at"] = observation.get("first_watch_at")
            row["v4_first_armed_at"] = observation.get("first_armed_at")
        return row

    def format_alert(event: Mapping[str, Any]) -> str:
        state = str(event.get("state") or "V4_WATCH")
        icon = {
            "V4_WATCH": "🧪",
            "V4_ARMED": "🟡",
            "V4_SHADOW_READY": "🟢",
            "V4_POSITION_ACTIVE_SHADOW": "📙",
        }.get(state, "🧪")
        label = {
            "V4_WATCH": "V4 RC1 PEMANTAUAN",
            "V4_ARMED": "V4 RC1 ARMED",
            "V4_SHADOW_READY": "V4 RC1 PAPER READY",
            "V4_POSITION_ACTIVE_SHADOW": "V4 RC1 PAPER ACTIVE",
        }.get(state, state.replace("_", " "))
        symbol = str(event.get("symbol") or "").upper()
        display = symbol[:-4] if symbol.endswith("USDT") else symbol
        lines = [
            f"{icon} {label}",
            "",
            f"Symbol: ${display}/USDT",
            f"Generation: {event.get('generation_id') or '-'}",
        ]
        if event.get("entry_reference") is not None:
            lines.append(f"Entry ref: {event.get('entry_reference')}")
        if event.get("invalid_below") is not None:
            lines.append(f"Invalid: {event.get('invalid_below')}")
        if event.get("tp1") is not None:
            lines.append(f"TP1: {event.get('tp1')}")
        blockers = event.get("blockers") if isinstance(event.get("blockers"), list) else []
        if blockers and state != "V4_SHADOW_READY":
            lines.append("Menunggu: " + ", ".join(str(item) for item in blockers[:3]))
        lines.extend([
            "",
            f"Version: {VERSION}",
            "V4 adalah paper signal owner aktif; live order tetap diblokir.",
        ])
        return "\n".join(lines)

    live._generation_feed_record = paper_feed
    live._format_alert = format_alert


def load_live_engine(git_root: Path):
    script = git_root / "scripts" / "spot_v4_live_rearm_shadow_v1.py"
    live = load_module(script, "spot_v4_rc1_live_engine_dep")
    patch_live_module(live)
    return live


def normalize_status(live: Any, status: Mapping[str, Any], runtime_root: Path) -> dict[str, Any]:
    """Rewrite shadow-era status semantics into the active RC1 paper contract."""
    out = dict(status)
    safety = dict(out.get("safety") or {})
    safety.pop("canonical_ready_changed", None)
    safety.pop("paper_executor_changed", None)
    safety.update({
        "v3335_canonical_ready_used_for_v4_qualification": False,
        "v3335_blocker_used_for_v4_qualification": False,
        "v3335_used_as_symbol_discovery_only": False,
        "v3335_runtime_dependency": False,
        "legacy_watch_or_armed_required_for_v4_universe": False,
        "v4_native_discovery_owned": True,
        "v4_all_recent_discoveries_admitted_before_budget_cap": True,
        "v4_paper_canonical_ready_owner": True,
        "v4_paper_ledger_owned": True,
        "v4_generation_rearm_enabled": True,
        "live_order_enabled": False,
        "live_order_change": False,
        "risk_policy_changed": False,
        "room_minimum_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "stale_candidate_backfill_allowed": False,
    })
    out.pop("read_only", None)
    out.update({
        "model": MODEL,
        "version": VERSION,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "market_data_access": "PUBLIC_READ_ONLY",
        "paper_state_writes": True,
        "paper_owner": True,
        "live_order_change": "NO",
        "discovery_source_policy": DISCOVERY_POLICY,
        "universe_policy": UNIVERSE_POLICY,
        "runtime_root": str(runtime_root),
        "safety": safety,
    })
    live.atomic_json(runtime_root / "paper" / "stream_status.json", out)
    return out


def run_cycle(
    *,
    git_root: Path,
    runtime_root: Path,
    observed_at: datetime | None = None,
    active_hours: float = 8.0,
    max_symbols: int = 60,
    max_candidate_age_minutes: float = 12.0,
    acceptance_window_minutes: int = 180,
    settlement_interval_minutes: float = 15.0,
    horizon_hours: float = 168.0,
) -> tuple[int, dict[str, Any]]:
    git_root = git_root.resolve()
    runtime_root = runtime_root.resolve()
    tracker = runtime_root / "state" / "forward_high_mover_v4.json"
    discovery_marker = runtime_root / "state" / "DISCOVERY_READY.json"
    cutover = runtime_root / "CUTOVER_AT"
    if not discovery_marker.is_file():
        raise RuntimeError(f"V4_DISCOVERY_MARKER_REQUIRED:{discovery_marker}")
    if not tracker.is_file():
        raise RuntimeError(f"V4_TRACKER_REQUIRED:{tracker}")
    if not cutover.is_file():
        raise RuntimeError(f"V4_CUTOVER_REQUIRED:{cutover}")

    live = load_live_engine(git_root)
    paper_dir = runtime_root / "paper"
    paper_dir.mkdir(parents=True, exist_ok=True)
    rc, status = live.run_cycle(
        target=git_root,
        tracker=tracker,
        state_dir=paper_dir,
        cutover_file=cutover,
        observed_at=observed_at or datetime.now(UTC),
        active_hours=max(1.0, active_hours),
        max_symbols=max(1, max_symbols),
        max_candidate_age_minutes=max(1.0, max_candidate_age_minutes),
        acceptance_window_minutes=max(20, acceptance_window_minutes),
        settlement_interval_minutes=max(1.0, settlement_interval_minutes),
        horizon_hours=max(1.0, horizon_hours),
    )
    status = normalize_status(live, status, runtime_root)
    return rc, status


def print_compact(status: Mapping[str, Any]) -> None:
    freeze = status.get("freeze") if isinstance(status.get("freeze"), Mapping) else {}
    settle = status.get("settle") if isinstance(status.get("settle"), Mapping) else {}
    forward = status.get("forward_summary") if isinstance(status.get("forward_summary"), Mapping) else {}
    cohort = forward.get("cohort") if isinstance(forward.get("cohort"), Mapping) else {}
    telegram = status.get("telegram") if isinstance(status.get("telegram"), Mapping) else {}
    print(MODEL)
    print(f"VERSION={VERSION}")
    print("EXECUTION_EFFECT=PAPER_ONLY")
    print("MARKET_DATA_ACCESS=PUBLIC_READ_ONLY")
    print("PAPER_STATE_WRITES=TRUE")
    print("PAPER_OWNER=TRUE")
    print("V3335_RUNTIME_DEPENDENCY=FALSE")
    print("V3335_CANONICAL_READY_USED_FOR_V4_QUALIFICATION=FALSE")
    print("LEGACY_WATCH_OR_ARMED_REQUIRED_FOR_V4_UNIVERSE=FALSE")
    print(f"UNIVERSE_POLICY={UNIVERSE_POLICY}")
    print("V4_NATIVE_DISCOVERY_OWNED=TRUE")
    print("V4_PAPER_CANONICAL_READY_OWNER=TRUE")
    print("V4_PAPER_LEDGER_OWNED=TRUE")
    print("V4_GENERATION_REARM_ENABLED=TRUE")
    print(f"CUTOVER_AT={status.get('cutover_at')}")
    print(f"LIVE_UNIVERSE_COUNT={status.get('live_universe_count', 0)}")
    print("STAGE_COUNTS=" + json.dumps(status.get("stage_counts") or {}, sort_keys=True))
    print(f"FRESH_READY_FEED_COUNT={status.get('fresh_ready_feed_count', 0)}")
    print(f"FROZEN_CREATED_COUNT={freeze.get('frozen_created_count', 0)}")
    print(f"FROZEN_REJECTED_COUNT={freeze.get('freeze_rejected_count', 0)}")
    print(f"SETTLEMENT_ERROR_COUNT={settle.get('settlement_error_count', 0)}")
    print(f"FINALIZED_SCORED_COUNT={cohort.get('finalized_scored_snapshot_count', 0)}")
    print(f"TELEGRAM_SENT_COUNT={telegram.get('sent', 0)}")
    print(f"TELEGRAM_FAILED_COUNT={telegram.get('failed', 0)}")
    print(f"FRAME_OR_SYMBOL_ERROR_COUNT={status.get('frame_or_symbol_error_count', 0)}")
    print("LIVE_ORDER_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one V4.0.0-rc1 paper rearm owner cycle")
    parser.add_argument("--git-root", type=Path, default=DEFAULT_GIT_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--active-hours", type=float, default=8.0)
    parser.add_argument("--max-symbols", type=int, default=60)
    parser.add_argument("--max-candidate-age-minutes", type=float, default=12.0)
    parser.add_argument("--acceptance-window-minutes", type=int, default=180)
    parser.add_argument("--settlement-interval-minutes", type=float, default=15.0)
    parser.add_argument("--horizon-hours", type=float, default=168.0)
    args = parser.parse_args()

    runtime_root = args.runtime_root.resolve()
    lock_dir = runtime_root / "paper"
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_path = lock_dir / ".cycle.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(MODEL)
            print("CYCLE_SKIPPED=LOCK_HELD")
            return 0
        try:
            rc, status = run_cycle(
                git_root=args.git_root,
                runtime_root=runtime_root,
                active_hours=args.active_hours,
                max_symbols=args.max_symbols,
                max_candidate_age_minutes=args.max_candidate_age_minutes,
                acceptance_window_minutes=args.acceptance_window_minutes,
                settlement_interval_minutes=args.settlement_interval_minutes,
                horizon_hours=args.horizon_hours,
            )
        except Exception as exc:
            print(MODEL)
            print("CYCLE_STATUS=FATAL")
            print(f"ERROR={type(exc).__name__}:{exc}")
            print("LIVE_ORDER_CHANGE=NO")
            return 2
    print_compact(status)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
