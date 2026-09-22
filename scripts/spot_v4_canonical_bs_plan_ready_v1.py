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
    classify_canonical_plan_changes,
)

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_TARGET_EXIT_STATE = APP_ROOT / "research" / "spot_v4_final_target_exit_plan_v1" / "latest.json"
DEFAULT_QUALIFICATION_STATE = APP_ROOT / "research" / "spot_v4_unified_final_qualification_v1" / "latest.json"
DEFAULT_MARKET_CONTEXT_STATE = APP_ROOT / "research" / "spot_v4_unified_market_context_v1" / "latest.json"
DEFAULT_OPPORTUNITY_STATE = APP_ROOT / "research" / "spot_v4_unified_opportunity_v1" / "latest.json"
DEFAULT_STATE_ROOT = APP_ROOT / "research" / "spot_v4_canonical_bs_plan_ready_v1"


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

    prior = _read_optional(latest_path)
    current = build_canonical_plan_registry(
        target_exit_state=_read_json(args.target_exit_state),
        qualification_state=_read_json(args.qualification_state),
        market_context_state=_read_json(args.market_context_state),
        opportunity_state=_read_json(args.opportunity_state),
        prior_state=prior,
        upstream_max_age_minutes=args.upstream_max_age_min,
    )
    events = classify_canonical_plan_changes(prior, current)

    _atomic_json(latest_path, current)
    _append_events(events_path, events)

    summary = {
        "model": current["model"],
        "schema_version": current["schema_version"],
        "evaluated_at": current["evaluated_at"],
        "activation_watermark": current["activation_watermark"],
        "authority_mode": current["authority_mode"],
        "active_ready_owner": current["active_ready_owner"],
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
        "next_gate": "PHASE8C_NATURAL_COMPLETE_PLAN_ACCEPTANCE",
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
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--upstream-max-age-min", type=float, default=15.0)
    args = parser.parse_args()
    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
