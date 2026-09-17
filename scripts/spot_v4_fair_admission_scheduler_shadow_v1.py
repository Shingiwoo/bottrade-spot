#!/usr/bin/env python3
from __future__ import annotations

"""Read-only fair-admission scheduler shadow for active SPOT V4 RC1.

The active RC1 paper owner is not modified. This tool reads the same V4-native
continuation tracker, reconstructs the current top-N selection policy, and
compares it with a bounded fair-admission selector using the exact same symbol
budget. It performs no Binance market-data requests and creates no READY signal.

Rationale: RC1 intentionally removed legacy WATCH/ARMED as an admission
requirement, but the bounded universe ranking still sorts WATCH/ARMED rank before
movement. Under sustained universe pressure, a discovery without legacy WATCH
can therefore be starved from the top-N budget. This shadow reserves only the
minimum number of fair slots needed to target a bounded full-universe coverage
horizon; remaining slots preserve current priority ordering.
"""

import argparse
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Optional

_SCRIPT_ROOT = Path(__file__).resolve().parents[1]
if str(_SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_ROOT))
from screener_v33.config import is_excluded_spot_symbol

MODEL = "SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
STATUS = "ACTIVE SHADOW / RESEARCH"
EXECUTION_EFFECT = "NONE"
STRATEGY_CHANGE = "NO"
COHORT_RESET = "NO"
LIVE_ORDER_CHANGE = "NO"
PRODUCTION_GATE_CHANGE = "NO"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_GIT_ROOT = Path("/home/bottrade-spot-sync")
DEFAULT_STATE = Path("/mnt/spot/ext/replay/spot_v4_fair_admission_scheduler_shadow_v1_state.json")
DEFAULT_JOURNAL = Path("/mnt/spot/ext/replay/spot_v4_fair_admission_scheduler_shadow_v1.jsonl")
DEFAULT_ACTIVE_HOURS = 8.0
DEFAULT_MAX_SYMBOLS = 60
DEFAULT_CADENCE_MINUTES = 5.0
# Admission Latency Forensic V1 observed 75.1056 minutes at the 25th
# percentile from discovery to +4% for >=20% mover episodes. 75m is used as a
# forward shadow coverage target only; it is not a READY or strategy threshold.
DEFAULT_TARGET_COVERAGE_MINUTES = 75.0


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> Optional[datetime]:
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


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, default=str) + "\n")


def _load_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _watch_rank(observation: Mapping[str, Any]) -> int:
    if observation.get("first_armed_at"):
        return 2
    if observation.get("first_watch_at"):
        return 1
    return 0


def build_eligible_pool(
    observations: Mapping[str, Mapping[str, Any]],
    *,
    now: datetime,
    active_hours: float,
) -> list[dict[str, Any]]:
    """Mirror RC1.1 recent-discovery eligibility before the max-symbol slice."""
    cutoff = now - timedelta(hours=max(1.0, float(active_hours)))
    rows: list[dict[str, Any]] = []
    for symbol, raw in observations.items():
        symbol_text = str(symbol or "").upper()
        if is_excluded_spot_symbol(symbol_text):
            continue
        if not isinstance(raw, Mapping):
            continue
        observation = dict(raw)
        discovered = _ts(observation.get("first_discovered_at"))
        if discovered is None:
            continue
        last_seen = _ts(observation.get("last_observed_at") or observation.get("checkpoint_at"))
        if last_seen is not None and last_seen < cutoff:
            continue
        current_move = _fnum(observation.get("last_forward_return_pct")) or 0.0
        peak_move = _fnum(observation.get("max_forward_return_pct")) or 0.0
        rows.append({
            "symbol": symbol_text,
            "observation": observation,
            "discovered_at": discovered,
            "last_seen_at": last_seen,
            "watch_rank": _watch_rank(observation),
            "movement_priority": max(current_move, peak_move, 0.0),
        })
    return rows


def current_priority_key(row: Mapping[str, Any]) -> tuple[int, float, float, float]:
    """Exact RC1.1 priority ordering: WATCH/ARMED rank dominates movement."""
    discovered = _ts(row.get("discovered_at"))
    last_seen = _ts(row.get("last_seen_at"))
    return (
        int(row.get("watch_rank") or 0),
        float(row.get("movement_priority") or 0.0),
        discovered.timestamp() if discovered else 0.0,
        last_seen.timestamp() if last_seen else 0.0,
    )


def select_current_priority(pool: list[dict[str, Any]], max_symbols: int) -> list[dict[str, Any]]:
    ranked = sorted(pool, key=current_priority_key, reverse=True)
    return ranked[: max(1, int(max_symbols))]


def required_fairness_slots(
    *,
    pool_count: int,
    max_symbols: int,
    cadence_minutes: float,
    target_coverage_minutes: float,
) -> int:
    """Minimum fair slots/cycle needed for target full-pool coverage horizon."""
    budget = max(1, int(max_symbols))
    count = max(0, int(pool_count))
    if count <= budget:
        return 0
    cadence = max(0.1, float(cadence_minutes))
    horizon = max(cadence, float(target_coverage_minutes))
    slots = int(math.ceil(count * cadence / horizon))
    return min(budget, max(1, slots))


def _state_row(state: Mapping[str, Any], symbol: str) -> Mapping[str, Any]:
    symbols = _map(state.get("symbols"))
    return _map(symbols.get(symbol))


def fairness_key(row: Mapping[str, Any], state: Mapping[str, Any]) -> tuple[int, float, float, str]:
    symbol = str(row.get("symbol") or "").upper()
    history = _state_row(state, symbol)
    selected = _ts(history.get("last_selected_at"))
    discovered = _ts(row.get("discovered_at"))
    # Never-selected first, then least-recently selected, then oldest discovery.
    return (
        0 if selected is None else 1,
        selected.timestamp() if selected else 0.0,
        discovered.timestamp() if discovered else 0.0,
        symbol,
    )


def select_fair_shadow(
    pool: list[dict[str, Any]],
    *,
    state: Mapping[str, Any],
    max_symbols: int,
    cadence_minutes: float,
    target_coverage_minutes: float,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    budget = max(1, int(max_symbols))
    if len(pool) <= budget:
        selected = sorted(pool, key=current_priority_key, reverse=True)
        return selected, {
            "fairness_slots": 0,
            "priority_slots": len(selected),
            "target_coverage_minutes": float(target_coverage_minutes),
            "projected_fair_full_coverage_minutes": 0.0,
        }

    fair_slots = required_fairness_slots(
        pool_count=len(pool),
        max_symbols=budget,
        cadence_minutes=cadence_minutes,
        target_coverage_minutes=target_coverage_minutes,
    )
    fair_ranked = sorted(pool, key=lambda row: fairness_key(row, state))
    fair = fair_ranked[:fair_slots]
    fair_symbols = {str(row["symbol"]) for row in fair}

    priority_ranked = sorted(pool, key=current_priority_key, reverse=True)
    priority = [row for row in priority_ranked if str(row["symbol"]) not in fair_symbols]
    priority = priority[: max(0, budget - len(fair))]
    selected = fair + priority

    projected_cycles = math.ceil(len(pool) / fair_slots) if fair_slots else 0
    projected_minutes = projected_cycles * max(0.1, float(cadence_minutes)) if fair_slots else 0.0
    return selected, {
        "fairness_slots": fair_slots,
        "priority_slots": len(priority),
        "target_coverage_minutes": float(target_coverage_minutes),
        "projected_fair_full_coverage_minutes": projected_minutes,
    }


def update_selection_state(
    previous: Mapping[str, Any],
    selected: list[Mapping[str, Any]],
    *,
    observed_at: datetime,
) -> dict[str, Any]:
    symbols = {str(k): dict(v) for k, v in _map(previous.get("symbols")).items() if isinstance(v, Mapping)}
    for row in selected:
        symbol = str(row.get("symbol") or "").upper()
        if not symbol:
            continue
        old = symbols.get(symbol, {})
        symbols[symbol] = {
            "first_selected_at": old.get("first_selected_at") or observed_at.isoformat(),
            "last_selected_at": observed_at.isoformat(),
            "selected_count": int(old.get("selected_count") or 0) + 1,
        }
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "updated_at": observed_at.isoformat(),
        "symbols": symbols,
    }


def build_cycle_report(
    *,
    pool: list[dict[str, Any]],
    current: list[dict[str, Any]],
    fair: list[dict[str, Any]],
    meta: Mapping[str, Any],
    observed_at: datetime,
) -> dict[str, Any]:
    current_symbols = [str(row["symbol"]) for row in current]
    fair_symbols = [str(row["symbol"]) for row in fair]
    current_set = set(current_symbols)
    fair_set = set(fair_symbols)
    fair_only = sorted(fair_set - current_set)
    current_only = sorted(current_set - fair_set)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": STATUS,
        "execution_effect": EXECUTION_EFFECT,
        "observed_at": observed_at.isoformat(),
        "eligible_pool_count": len(pool),
        "current_selected_count": len(current),
        "fair_selected_count": len(fair),
        "selection_overlap_count": len(current_set & fair_set),
        "fair_only_count": len(fair_only),
        "current_only_count": len(current_only),
        "fairness_slots": int(meta.get("fairness_slots") or 0),
        "priority_slots": int(meta.get("priority_slots") or 0),
        "target_coverage_minutes": meta.get("target_coverage_minutes"),
        "projected_fair_full_coverage_minutes": meta.get("projected_fair_full_coverage_minutes"),
        "current_selected_symbols": current_symbols,
        "fair_selected_symbols": fair_symbols,
        "fair_only_symbols": fair_only,
        "current_only_symbols": current_only,
        "strategy_change": STRATEGY_CHANGE,
        "cohort_reset": COHORT_RESET,
        "live_order_change": LIVE_ORDER_CHANGE,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "market_data_requests_added": 0,
        "ready_created": 0,
        "paper_state_mutated": False,
    }


def _load_observations(git_root: Path, tracker: Path) -> Mapping[str, Mapping[str, Any]]:
    if str(git_root) not in sys.path:
        sys.path.insert(0, str(git_root))
    from screener_v33.high_mover_continuation import canonical_continuation_observations, tracker_rows

    return canonical_continuation_observations(tracker_rows(tracker))


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one read-only V4 fair-admission scheduler shadow cycle")
    parser.add_argument("--git-root", type=Path, default=DEFAULT_GIT_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--tracker", type=Path, default=None)
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--journal", type=Path, default=DEFAULT_JOURNAL)
    parser.add_argument("--active-hours", type=float, default=DEFAULT_ACTIVE_HOURS)
    parser.add_argument("--max-symbols", type=int, default=DEFAULT_MAX_SYMBOLS)
    parser.add_argument("--cadence-minutes", type=float, default=DEFAULT_CADENCE_MINUTES)
    parser.add_argument("--target-coverage-minutes", type=float, default=DEFAULT_TARGET_COVERAGE_MINUTES)
    parser.add_argument("--observed-at", default=None)
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args()

    git_root = args.git_root.resolve()
    runtime_root = args.runtime_root.resolve()
    tracker = (args.tracker or (runtime_root / "state" / "forward_high_mover_v4.json")).resolve()
    if not git_root.is_dir():
        raise RuntimeError(f"GIT_ROOT_NOT_FOUND:{git_root}")
    if not tracker.is_file():
        raise RuntimeError(f"TRACKER_NOT_FOUND:{tracker}")
    now = _ts(args.observed_at) or datetime.now(UTC)

    observations = _load_observations(git_root, tracker)
    pool = build_eligible_pool(observations, now=now, active_hours=args.active_hours)
    current = select_current_priority(pool, args.max_symbols)
    prior_state = _load_json(args.state, {})
    if not isinstance(prior_state, Mapping):
        prior_state = {}
    fair, meta = select_fair_shadow(
        pool,
        state=prior_state,
        max_symbols=args.max_symbols,
        cadence_minutes=args.cadence_minutes,
        target_coverage_minutes=args.target_coverage_minutes,
    )
    report = build_cycle_report(pool=pool, current=current, fair=fair, meta=meta, observed_at=now)

    if not args.no_write:
        state = update_selection_state(prior_state, fair, observed_at=now)
        _atomic_json(args.state, state)
        _append_jsonl(args.journal, report)

    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"ELIGIBLE_POOL_COUNT={report['eligible_pool_count']}")
    print(f"CURRENT_SELECTED_COUNT={report['current_selected_count']}")
    print(f"FAIR_SELECTED_COUNT={report['fair_selected_count']}")
    print(f"FAIRNESS_SLOTS={report['fairness_slots']}")
    print(f"PRIORITY_SLOTS={report['priority_slots']}")
    print(f"SELECTION_OVERLAP_COUNT={report['selection_overlap_count']}")
    print(f"FAIR_ONLY_COUNT={report['fair_only_count']}")
    print(f"CURRENT_ONLY_COUNT={report['current_only_count']}")
    print(f"TARGET_COVERAGE_MINUTES={report['target_coverage_minutes']}")
    print(f"PROJECTED_FAIR_FULL_COVERAGE_MINUTES={report['projected_fair_full_coverage_minutes']}")
    print("MARKET_DATA_REQUESTS_ADDED=0")
    print("READY_CREATED=0")
    print("PAPER_STATE_MUTATED=FALSE")
    print("STRATEGY_CHANGE=NO")
    print("COHORT_RESET=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print("PRODUCTION_GATE_CHANGE=NO")
    print(f"STATE={args.state}")
    print(f"JOURNAL={args.journal}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
