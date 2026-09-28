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

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.unified_market_context_v1 import (
    apply_resilience_memory,
    build_market_context_registry,
    classify_context_changes,
)
from screener_v33.spot_v4.usdt_d_provider_v1 import refresh_usdt_d_history

DEFAULT_UNIFIED_STATE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_unified_opportunity_v1/latest.json"
)
DEFAULT_USDTD_HISTORY = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_macro_context_v1/usdt_d_history.jsonl"
)
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_unified_market_context_v1"
)


def _read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=path.parent,
        delete=False,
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
            payload = (
                json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n"
            ).encode("utf-8")
            os.write(fd, payload)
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
    events_path = args.state_root / "events.jsonl"
    summary_path = args.state_root / "latest_summary.json"

    prior = _read_json(latest_path) if latest_path.exists() else None
    unified = _read_json(args.unified_opportunity_state)

    # Unified Market Context owns USDT.D freshness. Provider failure is
    # fail-open because USDT.D remains telemetry-only; the causal builder will
    # reuse last-known-good history and expose explicit stale/unavailable state.
    try:
        usdt_refresh = refresh_usdt_d_history(args.usdt_d_history)
    except Exception as exc:
        usdt_refresh = {
            "model": "SPOT_V4_USDTD_PROVIDER_V1",
            "refresh_owner": "UNIFIED_MARKET_CONTEXT",
            "execution_effect": "NONE",
            "status": "REFRESH_EXCEPTION_USING_LAST_KNOWN_GOOD",
            "appended": False,
            "error": f"{type(exc).__name__}:{exc}",
        }

    current = build_market_context_registry(
        unified_state=unified,
        client=BinancePublicClient(),
        usdt_history_path=args.usdt_d_history,
        upstream_max_age_minutes=args.upstream_max_age_minutes,
    )
    current = apply_resilience_memory(prior, current)
    events = classify_context_changes(prior, current)
    runtime_seconds = time.monotonic() - started

    _atomic_json(latest_path, current)
    _append_events(events_path, events)
    _atomic_json(
        summary_path,
        {
            "model": current["model"],
            "schema_version": current["schema_version"],
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "observed_at": current["observed_at"],
            "upstream": current["upstream"],
            "counts": current["counts"],
            "global_errors": current["global_errors"],
            "usdt_d_refresh": usdt_refresh,
            "events_emitted": len(events),
            "runtime_seconds": round(runtime_seconds, 6),
            "runner_lock": "EXCLUSIVE_FLOCK",
            "source_identity_preserved": True,
            "opportunity_mutation": False,
            "provenance_mutation": False,
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
    )
    print(json.dumps(_read_json(summary_path), sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--unified-opportunity-state",
        type=Path,
        default=DEFAULT_UNIFIED_STATE,
    )
    parser.add_argument(
        "--usdt-d-history",
        type=Path,
        default=DEFAULT_USDTD_HISTORY,
    )
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument("--upstream-max-age-minutes", type=float, default=15.0)
    args = parser.parse_args()

    with _exclusive_state_lock(args.state_root):
        return _run_once(args)


if __name__ == "__main__":
    raise SystemExit(main())
