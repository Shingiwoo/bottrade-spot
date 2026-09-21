#!/usr/bin/env python3
from __future__ import annotations

"""Fast cadence runner for the MTF lifecycle Telegram V2 observer.

The five-minute paper owner launches this detached child. The child runs bounded
~one-minute cycles and prefetches 15m klines concurrently. Lifecycle V2 then
routes observability only to existing Telegram topics:
DETEKSI AWAL -> PEMANTAUAN AWAL; canonical READY remains sole SIAP ENTRY owner.
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

from screener_v33.spot_v4 import early_setup_profile_forward_v1 as EARLY_SETUP_PROFILE
from screener_v33.spot_v4 import early_setup_profile_outcome_settlement_v1 as EARLY_SETUP_SETTLEMENT

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

V2_PATH = ROOT / "scripts" / "spot_v4_mtf_lifecycle_telegram_v2.py"
_spec = importlib.util.spec_from_file_location("spot_v4_mtf_lifecycle_telegram_v2_engine", V2_PATH)
if _spec is None or _spec.loader is None:
    raise RuntimeError(f"V2_LOAD_FAILED:{V2_PATH}")
V2 = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = V2
_spec.loader.exec_module(V2)
BASE = V2.V1
# Compatibility alias retained for the existing cadence V1 regression tests.
V1 = BASE

MODEL = "SPOT_V4_MTF_LIFECYCLE_TELEGRAM_CADENCE_V2"
SCHEMA_VERSION = "2.0.0"
DEFAULT_WORKERS = 6
DEFAULT_BATCH = 100
DEFAULT_LOOPS = 5
DEFAULT_INTERVAL_SECONDS = 60.0
MAX_WORKERS = 8
MAX_BATCH = 100


def _bounded_int(name: str, default: int, lower: int, upper: int) -> int:
    try:
        value = int(os.environ.get(name, default))
    except (TypeError, ValueError):
        value = default
    return max(lower, min(upper, value))


def _bounded_float(name: str, default: float, lower: float, upper: float) -> float:
    try:
        value = float(os.environ.get(name, default))
    except (TypeError, ValueError):
        value = default
    return max(lower, min(upper, value))


def _selection(runtime_root: Path, batch: int) -> list[str]:
    tracker = BASE._read_json(BASE._tracker_path(runtime_root))
    latest = BASE.latest_tracker_rows(tracker)
    state = BASE._read_json(V2._state_path(runtime_root))
    selection_state: dict[str, Any] = dict(state)
    return list(BASE._select_symbols(latest, selection_state, batch))


def _prefetch(symbols: list[str], clock: datetime, workers: int) -> tuple[dict[str, Any], float]:
    started = time.monotonic()
    cache: dict[str, Any] = {}

    def one(symbol: str) -> tuple[str, Any]:
        try:
            return symbol, BASE._fetch_frame(symbol, clock)
        except Exception as exc:
            return symbol, exc

    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="mtf-lifecycle-v2") as pool:
        future_map = {pool.submit(one, symbol): symbol for symbol in symbols}
        for future in as_completed(future_map):
            symbol, value = future.result()
            cache[symbol] = value
    return cache, time.monotonic() - started


def run_fast_cycle(runtime_root: Path, *, now: datetime | None = None, workers: int | None = None, batch: int | None = None) -> dict[str, Any]:
    clock = now or datetime.now(UTC)
    clock = clock.replace(tzinfo=UTC) if clock.tzinfo is None else clock.astimezone(UTC)
    worker_count = workers or _bounded_int("SPOT_V4_MTF_EARLY_W3_MAX_WORKERS", DEFAULT_WORKERS, 1, MAX_WORKERS)
    batch_size = batch or _bounded_int("SPOT_V4_MTF_EARLY_W3_SCAN_BATCH", DEFAULT_BATCH, 1, MAX_BATCH)

    previous_batch = os.environ.get("SPOT_V4_MTF_EARLY_W3_SCAN_BATCH")
    os.environ["SPOT_V4_MTF_EARLY_W3_SCAN_BATCH"] = str(batch_size)
    symbols = _selection(runtime_root, batch_size)
    cache, prefetch_seconds = _prefetch(symbols, clock, worker_count)
    original_fetch = BASE._fetch_frame

    def cached_fetch(symbol: str, cycle_clock: datetime, *, timeout: float = 5.0):
        value = cache.get(symbol)
        if isinstance(value, Exception):
            raise value
        if value is not None:
            return value
        return original_fetch(symbol, cycle_clock, timeout=timeout)

    BASE._fetch_frame = cached_fetch
    try:
        result = dict(V2.run_cycle(runtime_root, clock))
    finally:
        BASE._fetch_frame = original_fetch
        if previous_batch is None:
            os.environ.pop("SPOT_V4_MTF_EARLY_W3_SCAN_BATCH", None)
        else:
            os.environ["SPOT_V4_MTF_EARLY_W3_SCAN_BATCH"] = previous_batch

    result.update({
        "cadence_model": MODEL,
        "cadence_schema_version": SCHEMA_VERSION,
        "prefetched_symbols": len(symbols),
        "prefetch_seconds": round(prefetch_seconds, 3),
        "max_workers": worker_count,
        "scan_batch": batch_size,
        "canonical_detection_delay_dependency": "NO",
        "ready_delay_dependency": "NO",
        "topic_creation": "NO",
    })
    return result


def _run_early_setup_profile(runtime_root: Path, clock: datetime) -> dict[str, Any]:
    """Run the early setup/profile observer fail-open on the existing cadence."""
    try:
        result = EARLY_SETUP_PROFILE.observe_from_tracker(
            runtime_root=runtime_root,
            now=clock,
        )
        return {
            "model": result.get("model", EARLY_SETUP_PROFILE.MODEL),
            "status": result.get("status"),
            "registration_count": result.get("registration_count"),
            "new_registration_count": result.get("new_registration_count"),
            "scanned_this_cycle": result.get("scanned_this_cycle"),
            "error_count": result.get("error_count"),
            "wait_reasons": result.get("wait_reasons"),
        }
    except Exception as exc:
        return {
            "model": EARLY_SETUP_PROFILE.MODEL,
            "status": "FAILED_FAIL_OPEN",
            "error": f"{type(exc).__name__}:{exc}",
        }


def _run_early_setup_settlement(runtime_root: Path, clock: datetime) -> dict[str, Any]:
    """Settle frozen ESP registrations in a separate fail-open outcome plane."""
    try:
        result = EARLY_SETUP_SETTLEMENT.run_once(
            runtime_root=runtime_root,
            now=clock,
        )
        return {
            "model": result.get("model", EARLY_SETUP_SETTLEMENT.MODEL),
            "status": result.get("status"),
            "source_registration_count": result.get("source_registration_count"),
            "selected_this_cycle": result.get("selected_this_cycle"),
            "decisive_count": result.get("decisive_count"),
            "tp1_first_count": result.get("tp1_first_count"),
            "stop_first_count": result.get("stop_first_count"),
            "decisive_tp1_rate_pct": result.get("decisive_tp1_rate_pct"),
            "risk_cap_pass_decisive_count": result.get("risk_cap_pass_decisive_count"),
            "risk_cap_pass_tp1_rate_pct": result.get("risk_cap_pass_tp1_rate_pct"),
            "finalized_24h_count": result.get("finalized_24h_count"),
            "error_count_this_cycle": result.get("error_count_this_cycle"),
        }
    except Exception as exc:
        return {
            "model": EARLY_SETUP_SETTLEMENT.MODEL,
            "status": "FAILED_FAIL_OPEN",
            "error": f"{type(exc).__name__}:{exc}",
        }


def main() -> int:
    runtime_root = BASE._runtime_root()
    lock_path = V2._lock_path(runtime_root)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    loops = _bounded_int("SPOT_V4_MTF_EARLY_W3_LOOPS_PER_LAUNCH", DEFAULT_LOOPS, 1, 5)
    interval = _bounded_float("SPOT_V4_MTF_EARLY_W3_INTERVAL_SECONDS", DEFAULT_INTERVAL_SECONDS, 30.0, 120.0)

    with lock_path.open("a+") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"model": MODEL, "status": "SKIP_LOCKED"}, sort_keys=True))
            return 0

        for index in range(loops):
            cycle_started = time.monotonic()
            cycle_clock = datetime.now(UTC)
            early_setup = _run_early_setup_profile(runtime_root, cycle_clock)
            early_settlement = _run_early_setup_settlement(runtime_root, cycle_clock)
            try:
                result = run_fast_cycle(runtime_root, now=cycle_clock)
                result["early_setup_profile_forward"] = early_setup
                result["early_setup_profile_settlement"] = early_settlement
                result["loop_index"] = index + 1
                result["loops_per_launch"] = loops
                result["target_interval_seconds"] = interval
                print(json.dumps(result, ensure_ascii=False, sort_keys=True), flush=True)
            except Exception as exc:
                print(json.dumps({
                    "model": MODEL,
                    "loop_index": index + 1,
                    "status": "FAILED_FAIL_OPEN",
                    "error": f"{type(exc).__name__}:{exc}",
                }, ensure_ascii=False, sort_keys=True), flush=True)
            if index + 1 >= loops:
                break
            elapsed = time.monotonic() - cycle_started
            time.sleep(max(0.0, interval - elapsed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
