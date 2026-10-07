#!/usr/bin/env python3
from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import tempfile
import time
from typing import Any

from screener_v33.spot_v4.lane_regime_remaining_move_v1 import (
    build_lane_regime_remaining_move_registry,
)


APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_TIMING_STATE = (
    APP_ROOT / "research" / "spot_v4_lane_entry_timing_v1" / "latest.json"
)
DEFAULT_MARKET_STATE = (
    APP_ROOT / "research" / "spot_v4_unified_market_context_v1" / "latest.json"
)
DEFAULT_EVIDENCE_STATE = (
    APP_ROOT / "research" / "spot_v4_final_qualification_inputs_v1" / "latest.json"
)
DEFAULT_QUALIFICATION_STATE = (
    APP_ROOT / "research" / "spot_v4_unified_final_qualification_v1" / "latest.json"
)
DEFAULT_STATE_ROOT = (
    APP_ROOT / "research" / "spot_v4_lane_regime_remaining_move_v1"
)


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as tmp:
        json.dump(payload, tmp, indent=2, sort_keys=True)
        tmp.write("\n")
        temp = Path(tmp.name)
    os.replace(temp, path)
    path.chmod(0o644)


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
    current = build_lane_regime_remaining_move_registry(
        timing_state=_read_json(args.timing_state),
        market_context_state=_read_json(args.market_context_state),
        qualification_evidence_state=_read_json(args.evidence_state),
        qualification_state=_read_json(args.qualification_state),
        upstream_max_age_minutes=args.upstream_max_age_min,
    )
    _atomic_json(args.state_root / "latest.json", current)

    summary = {
        "model": current["model"],
        "schema_version": current["schema_version"],
        "evaluated_at": current["evaluated_at"],
        "counts": current["counts"],
        "lane_calibration": current["lane_calibration"],
        "remaining_move_contract": current["remaining_move_contract"],
        "regime_contract": current["regime_contract"],
        "runtime_seconds": round(time.monotonic() - started, 6),
        "runner_lock": "EXCLUSIVE_FLOCK",
        "market_fetch": False,
        "historical_reconstruction": False,
        "decision_authority": current["decision_authority"],
        "execution_effect": current["execution_effect"],
        "shadow_only": current["shadow_only"],
        "ready_mutation": current["ready_mutation"],
        "paper_mutation": current["paper_mutation"],
        "telegram_mutation": current["telegram_mutation"],
        "be_mutation": current["be_mutation"],
        "live_order_change": current["live_order_change"],
    }
    _atomic_json(args.state_root / "latest_summary.json", summary)
    print(json.dumps(summary, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing-state", type=Path, default=DEFAULT_TIMING_STATE)
    parser.add_argument("--market-context-state", type=Path, default=DEFAULT_MARKET_STATE)
    parser.add_argument("--evidence-state", type=Path, default=DEFAULT_EVIDENCE_STATE)
    parser.add_argument("--qualification-state", type=Path, default=DEFAULT_QUALIFICATION_STATE)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--upstream-max-age-min", type=float, default=15.0)
    args = parser.parse_args()
    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
