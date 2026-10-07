from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import time
from typing import Any

from screener_v33.spot_v4.canonical_bs_plan_ready_v1 import (
    build_canonical_plan_registry,
    build_ready_feed,
    classify_canonical_plan_changes,
)
from screener_v33.spot_v4.ready_authority_cutover_v1 import (
    DEFAULT_AUTHORITY_PATH,
)

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_TARGET_EXIT_STATE = APP_ROOT / "research" / "spot_v4_final_target_exit_plan_v1" / "latest.json"
DEFAULT_QUALIFICATION_STATE = APP_ROOT / "research" / "spot_v4_unified_final_qualification_v1" / "latest.json"
DEFAULT_MARKET_CONTEXT_STATE = APP_ROOT / "research" / "spot_v4_unified_market_context_v1" / "latest.json"
DEFAULT_OPPORTUNITY_STATE = APP_ROOT / "research" / "spot_v4_unified_opportunity_v1" / "latest.json"
DEFAULT_PARENT_STATE = APP_ROOT / "research" / "spot_v4_lane_parent_thesis_lifecycle_v1" / "latest.json"
DEFAULT_TIMING_STATE = APP_ROOT / "research" / "spot_v4_lane_entry_timing_v1" / "latest.json"
DEFAULT_STATE_ROOT = APP_ROOT / "research" / "spot_v4_canonical_bs_plan_ready_v1"
DEFAULT_CONSUMER_STATE = (
    APP_ROOT / "research" / "spot_v4_phase9_consumer_cutover_v1" / "state.json"
)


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


def _run_once(args) -> int:
    started = time.monotonic()
    latest_path = args.state_root / "latest.json"
    summary_path = args.state_root / "latest_summary.json"
    events_path = args.state_root / "events.jsonl"
    ready_feed_path = args.state_root / "ready_feed.json"

    prior = _read_optional(latest_path)
    current = build_canonical_plan_registry(
        target_exit_state=_read_json(args.target_exit_state),
        qualification_state=_read_json(args.qualification_state),
        market_context_state=_read_json(args.market_context_state),
        opportunity_state=_read_json(args.opportunity_state),
        parent_thesis_state=_read_optional(args.parent_state),
        lane_entry_timing_state=_read_optional(args.timing_state),
        prior_state=prior,
        authority_state=_read_optional(args.authority_state),
        upstream_max_age_minutes=args.upstream_max_age_min,
        dependency_max_age_minutes=args.dependency_max_age_min,
    )
    events = classify_canonical_plan_changes(prior, current)

    _atomic_json(latest_path, current)
    consumer_state = _read_optional(args.consumer_state)
    _atomic_json(
        ready_feed_path,
        build_ready_feed(current, consumer_state=consumer_state),
    )
    _append_events(events_path, events)

    summary = {
        "model": current["model"],
        "schema_version": current["schema_version"],
        "evaluated_at": current["evaluated_at"],
        "activation_watermark": current["activation_watermark"],
        "authority_mode": current["authority_mode"],
        "active_ready_owner": current["active_ready_owner"],
        "superseded_ready_owner": current.get("superseded_ready_owner"),
        "ready_authority": current.get("ready_authority"),
        "promotion_state": current["promotion_state"],
        "counts": current["counts"],
        "events_emitted": len(events),
        "runtime_seconds": round(time.monotonic() - started, 6),
        "runner_lock": "EXCLUSIVE_FLOCK",
        "decision_authority": current["decision_authority"],
        "execution_effect": current["execution_effect"],
        "shadow_only": current["shadow_only"],
        "symbol_only_join": current["symbol_only_join"],
        "ready_mutation": current["ready_mutation"],
        "paper_mutation": current["paper_mutation"],
        "telegram_mutation": current["telegram_mutation"],
        "be_mutation": current["be_mutation"],
        "live_order_change": current["live_order_change"],
        "ready_feed": str(ready_feed_path),
        "parent_thesis_status": current["upstream"].get("parent_thesis_status"),
        "lane_entry_timing_status": current["upstream"].get("lane_entry_timing_status"),
        "medium_swing_admission": "CURRENT_STATE_REVALIDATED_BEFORE_FIRST_READY_FAST_BYPASS",
        "next_gate": (
            "PHASE9_PRESENTATION_PAPER_BE_CUTOVER"
            if current["promotion_state"] == "CANONICAL_ACTIVE"
            else "PHASE8D_READY_AUTHORITY_ACTIVATION"
        ),
    }
    _atomic_json(summary_path, summary)
    print(json.dumps(summary, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-exit-state", type=Path, default=DEFAULT_TARGET_EXIT_STATE)
    parser.add_argument("--qualification-state", type=Path, default=DEFAULT_QUALIFICATION_STATE)
    parser.add_argument("--market-context-state", type=Path, default=DEFAULT_MARKET_CONTEXT_STATE)
    parser.add_argument("--opportunity-state", type=Path, default=DEFAULT_OPPORTUNITY_STATE)
    parser.add_argument("--parent-state", type=Path, default=DEFAULT_PARENT_STATE)
    parser.add_argument("--timing-state", type=Path, default=DEFAULT_TIMING_STATE)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--authority-state", type=Path, default=DEFAULT_AUTHORITY_PATH)
    parser.add_argument("--consumer-state", type=Path, default=DEFAULT_CONSUMER_STATE)
    parser.add_argument("--upstream-max-age-min", type=float, default=15.0)
    parser.add_argument("--dependency-max-age-min", type=float, default=15.0)
    args = parser.parse_args()
    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
