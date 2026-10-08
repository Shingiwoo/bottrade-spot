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

from screener_v33.spot_v4.unified_generation_requalification_v1 import (
    build_generation_registry,
    classify_generation_changes,
)

DEFAULT_INVALIDATION_STATE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_unified_invalidation_research_v1/latest.json"
)
DEFAULT_OPPORTUNITY_STATE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_unified_opportunity_v1/latest.json"
)
DEFAULT_GENERATION_REQUEST_STATE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_sonar_canonical_generation_bridge_v1/latest.json"
)
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_unified_generation_requalification_v1"
)


def _read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _read_json_optional(path: Path) -> dict | None:
    return _read_json(path) if path.exists() else None


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as tmp:
        json.dump(payload, tmp, indent=2, sort_keys=True)
        tmp.write("\n")
        temp = Path(tmp.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _append_events(path: Path, events: list[dict]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o644)
    try:
        for event in events:
            os.write(
                fd,
                (json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"),
            )
    finally:
        os.close(fd)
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
    latest_path = args.state_root / "latest.json"
    summary_path = args.state_root / "latest_summary.json"
    events_path = args.state_root / "events.jsonl"

    prior = _read_json(latest_path) if latest_path.exists() else None
    invalidation = _read_json(args.invalidation_state)
    opportunity = _read_json(args.opportunity_state)
    generation_request = _read_json_optional(args.generation_request_state)
    current = build_generation_registry(
        invalidation_state=invalidation,
        opportunity_state=opportunity,
        prior_state=prior,
        generation_request_state=generation_request,
        upstream_max_age_minutes=args.upstream_max_age_min,
        generation_request_max_age_minutes=args.generation_request_max_age_min,
    )
    events = classify_generation_changes(prior, current)
    _atomic_json(latest_path, current)
    _append_events(events_path, events)

    summary = {
        "model": current["model"],
        "schema_version": current["schema_version"],
        "evaluated_at": current["evaluated_at"],
        "counts": current["counts"],
        "events_emitted": len(events),
        "runtime_seconds": round(time.monotonic() - started, 6),
        "runner_lock": "EXCLUSIVE_FLOCK",
        "stop_widening": "FORBIDDEN",
        "reentry_premium_watch_pct": current["reentry_premium_watch_pct"],
        "sonar_generation_requests_ready": current["counts"].get("sonar_generation_requests_ready", 0),
        "sonar_generation_requests_consumed": current["counts"].get("sonar_generation_requests_consumed", 0),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "shadow_only": True,
        "opportunity_mutation": False,
        "market_context_mutation": False,
        "strategy_mutation": False,
        "entry_mutation": False,
        "invalidation_mutation": False,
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
    parser.add_argument("--invalidation-state", type=Path, default=DEFAULT_INVALIDATION_STATE)
    parser.add_argument("--opportunity-state", type=Path, default=DEFAULT_OPPORTUNITY_STATE)
    parser.add_argument("--generation-request-state", type=Path, default=DEFAULT_GENERATION_REQUEST_STATE)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--upstream-max-age-min", type=float, default=15.0)
    parser.add_argument("--generation-request-max-age-min", type=float, default=3.0)
    args = parser.parse_args()
    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
