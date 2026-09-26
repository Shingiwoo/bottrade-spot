#!/usr/bin/env python3
from __future__ import annotations

"""Fast bounded Phase-B monthly audit runner from a completed sample cache.

This runner never discovers the current Binance pair list and never mutates
trading authority. It derives the historical prefilter only from the completed
archive sample cache, then advances the same full_monthly cache used by the
canonical cohort freezer.
"""

import argparse
from datetime import date
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any

HERE = Path(__file__).resolve().parent

FREEZER_PATH = HERE / "spot_v4_phase_b_40_cohort_freeze_v1.py"
FREEZER_SPEC = importlib.util.spec_from_file_location("phase_b_freezer_for_runner", FREEZER_PATH)
if FREEZER_SPEC is None or FREEZER_SPEC.loader is None:
    raise RuntimeError("FREEZER_IMPORT_SPEC_FAIL")
freezer = importlib.util.module_from_spec(FREEZER_SPEC)
sys.modules[FREEZER_SPEC.name] = freezer
FREEZER_SPEC.loader.exec_module(freezer)

AUDIT_PATH = HERE / "spot_v4_phase_b_40_monthly_chunk_audit_v1.py"
AUDIT_SPEC = importlib.util.spec_from_file_location("phase_b_monthly_for_runner", AUDIT_PATH)
if AUDIT_SPEC is None or AUDIT_SPEC.loader is None:
    raise RuntimeError("MONTHLY_IMPORT_SPEC_FAIL")
monthly = importlib.util.module_from_spec(AUDIT_SPEC)
sys.modules[AUDIT_SPEC.name] = monthly
AUDIT_SPEC.loader.exec_module(monthly)

MODEL = "SPOT_V4_PHASE_B_40_MONTHLY_RUNNER_V1"
SCHEMA_VERSION = "1.0.0"
START = date(2024, 1, 1)
END = date(2026, 9, 24)


def symbols_digest(symbols: list[str]) -> str:
    return hashlib.sha256(("\n".join(symbols) + "\n").encode("utf-8")).hexdigest()


def load_completed_prefilter(
    sample_dir: Path,
    *,
    expected_cache_rows: int,
    prefilter_limit: int,
) -> dict[str, Any]:
    files = sorted(sample_dir.glob("*.json"))
    if len(files) != expected_cache_rows:
        raise RuntimeError(f"SAMPLE_CACHE_ROW_COUNT:{len(files)}:{expected_cache_rows}")

    passed: list[dict[str, Any]] = []
    structural: list[dict[str, Any]] = []
    transient: list[dict[str, Any]] = []
    for path in files:
        value = json.loads(path.read_text(encoding="utf-8"))
        if value.get("ok"):
            row = value.get("value")
            if not isinstance(row, dict) or not row.get("symbol"):
                raise RuntimeError(f"SAMPLE_PASS_ROW_INVALID:{path.name}")
            passed.append(row)
            continue
        error = value.get("error")
        if not isinstance(error, dict):
            raise RuntimeError(f"SAMPLE_ERROR_ROW_INVALID:{path.name}")
        text = str(error.get("error") or "")
        if error.get("structural_absence") or "HTTPError:HTTP Error 404" in text:
            structural.append(error)
        else:
            transient.append(error)

    if transient:
        raise RuntimeError(f"SAMPLE_TRANSIENT_ERRORS:{len(transient)}")
    if len(passed) < prefilter_limit:
        raise RuntimeError(f"SAMPLE_PASS_INSUFFICIENT:{len(passed)}:{prefilter_limit}")

    passed.sort(key=lambda x: (-float(x["sample_median_daily_quote_volume_usdt"]), str(x["symbol"])))
    symbols = [str(x["symbol"]) for x in passed[:prefilter_limit]]
    for symbol in freezer.PHASE_A:
        if symbol not in symbols:
            symbols.append(symbol)

    missing_phase_a = [symbol for symbol in freezer.PHASE_A if symbol not in {str(x["symbol"]) for x in passed}]
    if missing_phase_a:
        raise RuntimeError("PHASE_A_SAMPLE_MISSING:" + ",".join(missing_phase_a))

    return {
        "sample_cache_rows": len(files),
        "sample_pass_count": len(passed),
        "sample_structural_absence_count": len(structural),
        "sample_transient_error_count": 0,
        "prefilter_limit": prefilter_limit,
        "prefilter_symbol_count": len(symbols),
        "prefilter_symbols": symbols,
        "prefilter_digest_sha256": symbols_digest(symbols),
    }


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    freezer.atomic_json(path, payload)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--cache-dir", type=Path, required=True)
    p.add_argument("--expected-sample-cache-rows", type=int, default=676)
    p.add_argument("--prefilter-limit", type=int, default=120)
    p.add_argument("--max-period-tasks", type=int, default=3)
    p.add_argument("--timeout", type=float, default=15.0)
    p.add_argument("--retries", type=int, default=3)
    p.add_argument("--guard-root", type=Path, default=Path("/mnt/bottrade-data"))
    p.add_argument("--max-load1", type=float, default=1.5)
    p.add_argument("--min-available-memory-gib", type=float, default=3.0)
    p.add_argument("--min-free-gib", type=float, default=120.0)
    p.add_argument("--summary", type=Path, default=None)
    p.add_argument("--lock-file", type=Path, default=None)
    args = p.parse_args()

    if args.max_period_tasks < 1:
        raise SystemExit("MAX_PERIOD_TASKS_MUST_BE_POSITIVE")

    lock_path = args.lock_file or (args.cache_dir.parent / "phase_b_40_cohort_freeze_v1.lock")
    run_lock = freezer.acquire_run_lock(lock_path)
    if run_lock is None:
        print(json.dumps({"model": MODEL, "status": "SKIP_LOCKED", "lock_file": str(lock_path)}, sort_keys=True))
        return 0

    prefilter = load_completed_prefilter(
        args.cache_dir / "sample",
        expected_cache_rows=args.expected_sample_cache_rows,
        prefilter_limit=args.prefilter_limit,
    )
    symbols = list(prefilter["prefilter_symbols"])

    state = monthly.run_bounded_audit(
        symbols,
        cache_root=args.cache_dir / "full_monthly",
        start=START,
        end=END,
        max_period_tasks=args.max_period_tasks,
        loader=lambda symbol, periods: freezer.daily_quote_volumes(
            symbol, periods, timeout=args.timeout, retries=args.retries
        ),
        guard=lambda: freezer.resource_guard(
            args.guard_root,
            max_load1=args.max_load1,
            min_available_memory_gib=args.min_available_memory_gib,
            min_free_gib=args.min_free_gib,
        ),
    )
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": state.get("status"),
        "prefilter": prefilter,
        "monthly_audit": state,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    summary = args.summary or (args.cache_dir.parent / "phase_b_40_monthly_runner_latest.json")
    atomic_json(summary, payload)
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
