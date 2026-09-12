#!/usr/bin/env python3
from __future__ import annotations

"""Fast cadence runner for the MTF Early-W3 Telegram observer.

The paper-owner scheduler itself runs every five minutes. This detached child
holds the existing MTF observer flock and performs five target-one-minute cycles
per owner launch. Each cycle prefetches the exact V1-selected symbols with a
bounded thread pool, then executes the unchanged V1 state/dedupe/Telegram logic
against that in-memory frame cache.

This keeps the canonical DETEKSI AWAL and READY critical paths unchanged while
reducing MTF universe revisit latency. Binance request concurrency and batch size
are bounded through environment variables.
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

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

V1_PATH = ROOT / "scripts" / "spot_v4_mtf_early_w3_telegram_v1.py"
_spec = importlib.util.spec_from_file_location("spot_v4_mtf_early_w3_telegram_v1_engine", V1_PATH)
if _spec is None or _spec.loader is None:
    raise RuntimeError(f"V1_LOAD_FAILED:{V1_PATH}")
V1 = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = V1
_spec.loader.exec_module(V1)

MODEL = "SPOT_V4_MTF_EARLY_W3_TELEGRAM_CADENCE_V1"
SCHEMA_VERSION = "1.0.0"
DEFAULT_WORKERS = 6
DEFAULT_BATCH = 100
DEFAULT_LOOPS = 5
DEFAULT_INTERVAL_SECONDS = 60.0
MAX_WORKERS = 8
MAX_BATCH = 100  # V1 currently hard-caps batch at 100; keep exact parity.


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
    tracker = V1._read_json(V1._tracker_path(runtime_root))
    latest = V1.latest_tracker_rows(tracker)
    state = V1._read_json(V1._state_path(runtime_root))
    # _select_symbols mutates only the supplied top-level cursor. Use an
    # isolated copy so prefetch does not advance persisted observer state.
    selection_state: dict[str, Any] = dict(state)
    return list(V1._select_symbols(latest, selection_state, batch))


def _prefetch(
    symbols: list[str],
    clock: datetime,
    workers: int,
) -> tuple[dict[str, Any], float]:
    started = time.monotonic()
    cache: dict[str, Any] = {}

    def one(symbol: str) -> tuple[str, Any]:
        try:
            return symbol, V1._fetch_frame(symbol, clock)
        except Exception as exc:  # preserve V1 failure semantics on replay
            return symbol, exc

    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="mtf-w3") as pool:
        future_map = {pool.submit(one, symbol): symbol for symbol in symbols}
        for future in as_completed(future_map):
            symbol, value = future.result()
            cache[symbol] = value
    return cache, time.monotonic() - started


def run_fast_cycle(
    runtime_root: Path,
    *,
    now: datetime | None = None,
    workers: int | None = None,
    batch: int | None = None,
) -> dict[str, Any]:
    clock = now or datetime.now(UTC)
    if clock.tzinfo is None:
        clock = clock.replace(tzinfo=UTC)
    else:
        clock = clock.astimezone(UTC)

    worker_count = workers or _bounded_int(
        "SPOT_V4_MTF_EARLY_W3_MAX_WORKERS", DEFAULT_WORKERS, 1, MAX_WORKERS
    )
    batch_size = batch or _bounded_int(
        "SPOT_V4_MTF_EARLY_W3_SCAN_BATCH", DEFAULT_BATCH, 1, MAX_BATCH
    )
    # V1 reads the same env variable. Freeze it to the bounded value so the
    # prefetch selection and V1 state-machine selection remain identical.
    previous_batch = os.environ.get("SPOT_V4_MTF_EARLY_W3_SCAN_BATCH")
    os.environ["SPOT_V4_MTF_EARLY_W3_SCAN_BATCH"] = str(batch_size)

    symbols = _selection(runtime_root, batch_size)
    cache, prefetch_seconds = _prefetch(symbols, clock, worker_count)
    original_fetch = V1._fetch_frame

    def cached_fetch(symbol: str, cycle_clock: datetime, *, timeout: float = 5.0):
        value = cache.get(symbol)
        if isinstance(value, Exception):
            raise value
        if value is not None:
            return value
        # Tracker/state can move between prefetch and V1 selection. A bounded
        # direct fallback preserves correctness rather than returning stale data.
        return original_fetch(symbol, cycle_clock, timeout=timeout)

    V1._fetch_frame = cached_fetch
    try:
        result = dict(V1.run_cycle(runtime_root, clock))
    finally:
        V1._fetch_frame = original_fetch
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
    })
    return result


def main() -> int:
    runtime_root = V1._runtime_root()
    lock_path = V1._lock_path(runtime_root)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    loops = _bounded_int("SPOT_V4_MTF_EARLY_W3_LOOPS_PER_LAUNCH", DEFAULT_LOOPS, 1, 5)
    interval = _bounded_float(
        "SPOT_V4_MTF_EARLY_W3_INTERVAL_SECONDS", DEFAULT_INTERVAL_SECONDS, 30.0, 120.0
    )

    with lock_path.open("a+") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"model": MODEL, "status": "SKIP_LOCKED"}, sort_keys=True))
            return 0

        for index in range(loops):
            cycle_started = time.monotonic()
            try:
                result = run_fast_cycle(runtime_root)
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
