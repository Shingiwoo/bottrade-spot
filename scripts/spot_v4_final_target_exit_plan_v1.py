from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import UTC, datetime
import fcntl
import json
import os
from pathlib import Path
import time
from typing import Any

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.final_target_exit_plan_research_v1 import (
    build_target_exit_registry,
    classify_target_exit_changes,
)

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_QUALIFICATION_STATE = (
    APP_ROOT / "research" / "spot_v4_unified_final_qualification_v1" / "latest.json"
)
DEFAULT_EVIDENCE_STATE = (
    APP_ROOT / "research" / "spot_v4_final_target_exit_inputs_v1" / "latest.json"
)
DEFAULT_PARENT_STATE = (
    APP_ROOT / "research" / "spot_v4_lane_parent_thesis_lifecycle_v1" / "latest.json"
)
DEFAULT_TIMING_STATE = (
    APP_ROOT / "research" / "spot_v4_lane_entry_timing_v1" / "latest.json"
)
DEFAULT_STATE_ROOT = APP_ROOT / "research" / "spot_v4_final_target_exit_plan_v1"


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _read_optional(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return _read_json(path)


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def _append_events(path: Path, events: list[dict[str, Any]]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")


@contextmanager
def _exclusive_state_lock(state_root: Path):
    state_root.mkdir(parents=True, exist_ok=True)
    lock_path = state_root / ".runner.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield lock_path
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _tick_sizes_for_qualified(
    qualification_state: dict[str, Any],
    client: BinancePublicClient,
) -> dict[str, float]:
    symbols = {
        str(row.get("symbol") or "")
        for row in qualification_state.get("contexts") or []
        if isinstance(row, dict)
        and row.get("qualification_status") == "QUALIFIED_RESEARCH_CANDIDATE"
        and row.get("symbol")
    }
    if not symbols:
        return {}

    exchange_info = client.get_spot_exchange_info()
    result: dict[str, float] = {}
    for symbol in sorted(symbols):
        info = exchange_info.get(symbol)
        if not isinstance(info, dict):
            continue
        for filter_row in info.get("filters") or []:
            if not isinstance(filter_row, dict):
                continue
            if str(filter_row.get("filterType") or "") != "PRICE_FILTER":
                continue
            try:
                tick_size = float(filter_row.get("tickSize"))
            except (TypeError, ValueError):
                continue
            if tick_size > 0:
                result[symbol] = tick_size
            break
    return result


def _run_once(args) -> int:
    started = time.monotonic()
    latest_path = args.state_root / "latest.json"
    summary_path = args.state_root / "latest_summary.json"
    events_path = args.state_root / "events.jsonl"

    prior = _read_optional(latest_path)
    qualification_state = _read_json(args.qualification_state)
    evidence_state = _read_optional(args.evidence_state)
    parent_state = _read_optional(args.parent_state)
    timing_state = _read_optional(args.timing_state)

    client = BinancePublicClient()
    try:
        tick_sizes = _tick_sizes_for_qualified(qualification_state, client)
        exchange_info_status = "PASS"
        exchange_info_error_type = None
    except Exception as exc:
        # Exchange metadata is executability telemetry, not BS decision authority.
        # A temporary public API failure must not crash Phase 7 or create a target
        # on an unknown price grid. Empty metadata makes qualified rows fail closed
        # as WAIT_TARGET_EXECUTABILITY_METADATA.
        tick_sizes = {}
        exchange_info_status = "DEGRADED_FAIL_CLOSED"
        exchange_info_error_type = type(exc).__name__

    current = build_target_exit_registry(
        qualification_state=qualification_state,
        tick_size_by_symbol=tick_sizes,
        target_exit_evidence_state=evidence_state,
        parent_thesis_state=parent_state,
        lane_entry_timing_state=timing_state,
        prior_state=prior,
        upstream_max_age_minutes=args.upstream_max_age_min,
        evidence_max_age_minutes=args.evidence_max_age_min,
        dependency_max_age_minutes=args.dependency_max_age_min,
    )
    events = classify_target_exit_changes(prior, current)

    _atomic_json(latest_path, current)
    _append_events(events_path, events)

    summary = {
        "model": current["model"],
        "schema_version": current["schema_version"],
        "evaluated_at": current["evaluated_at"],
        "activation_watermark": current["activation_watermark"],
        "counts": current["counts"],
        "events_emitted": len(events),
        "runtime_seconds": round(time.monotonic() - started, 6),
        "runner_lock": "EXCLUSIVE_FLOCK",
        "tp1_contract": "TP1_DISTANCE_PCT_GTE_MAX_4PCT_OR_2R",
        "tp1_tick_rounding": "CEIL",
        "later_target_tick_rounding": "FLOOR",
        "target_count": "LANE_CAPACITY_FAST3_MEDIUM5_SWING10_NULL_FAST3",
        "lane_null_fallback": "FAST",
        "default_ladder_policy": "DEFAULT_LANE_RISK_SPACING_LADDER_V1",
        "default_ladder_formula": "TPN=max(previous*1.04,entry+(n+1)R)",
        "strategy_profile_required_for_default_ladder": False,
        "default_exit_policy": "FULL_TP1_V1_FAIL_CLOSED",
        "advanced_runner_router": "DEFERRED_POST_TP2_RUNNER_HORIZON_SELECTOR",
        "identity_target_evidence_join": "EXACT_OPPORTUNITY_ID_PLUS_GENERATION_ID_ONLY",
        "symbol_only_join": "FORBIDDEN",
        "exchange_info_status": exchange_info_status,
        "exchange_info_error_type": exchange_info_error_type,
        "canonical_ready": "DEFER_PHASE8",
        "medium_swing_admission": "REQUIRE_CANONICAL_PARENT_PLUS_TIMING_FAST_BYPASS",
        "parent_thesis_status": current["upstream"].get("parent_thesis_status"),
        "lane_entry_timing_status": current["upstream"].get("lane_entry_timing_status"),
        "decision_authority": "RESEARCH_ONLY",
        "execution_effect": "NONE",
        "shadow_only": True,
        "opportunity_mutation": False,
        "market_context_mutation": False,
        "strategy_mutation": False,
        "entry_mutation": False,
        "invalidation_mutation": False,
        "target_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    _atomic_json(summary_path, summary)
    print(json.dumps(summary, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--qualification-state",
        type=Path,
        default=DEFAULT_QUALIFICATION_STATE,
    )
    parser.add_argument("--evidence-state", type=Path, default=DEFAULT_EVIDENCE_STATE)
    parser.add_argument("--parent-state", type=Path, default=DEFAULT_PARENT_STATE)
    parser.add_argument("--timing-state", type=Path, default=DEFAULT_TIMING_STATE)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--upstream-max-age-min", type=float, default=15.0)
    parser.add_argument("--evidence-max-age-min", type=float, default=15.0)
    parser.add_argument("--dependency-max-age-min", type=float, default=15.0)
    args = parser.parse_args()
    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
