#!/usr/bin/env python3
from __future__ import annotations

"""Spot V4 Promotion Bottleneck Forensic V3 R1 — episode-integrity repair."""

import argparse
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R1"
SCHEMA_VERSION = "1.0.0"
EPISODE_INTEGRITY_VERSION = "COHERENT_TRACKER_OBSERVATION_R1"
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


BASE = _load(SCRIPT_DIR / "spot_v4_promotion_bottleneck_forensic_v3.py", "spot_v4_promotion_bottleneck_v3_r1_base")
EPISODE = _load(SCRIPT_DIR / "spot_v4_promotion_bottleneck_forensic_v3_r1_episode.py", "spot_v4_promotion_bottleneck_v3_r1_episode")
REPAIR = _load(SCRIPT_DIR / "spot_v4_promotion_bottleneck_forensic_v3_r1_repair.py", "spot_v4_promotion_bottleneck_v3_r1_repair")


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def build_report(*, target: Path, tracker: Path, symbols: tuple[str, ...], acceptance_window_minutes: int, replay_horizon_hours: float, max_generations: int, as_of: datetime, explicit: Mapping[str, str], tolerance: float) -> dict[str, Any]:
    original_selector = BASE.tracker_anchors
    BASE.tracker_anchors = lambda rows, requested: EPISODE.coherent_tracker_anchors(
        rows, requested, explicit=explicit, tolerance=tolerance
    )
    try:
        raw = BASE.build_report(
            target=target,
            tracker=tracker,
            symbols=symbols,
            acceptance_window_minutes=acceptance_window_minutes,
            replay_horizon_hours=replay_horizon_hours,
            max_generations=max_generations,
            as_of=as_of,
        )
    finally:
        BASE.tracker_anchors = original_selector
    return REPAIR.repair_report(
        raw,
        base=BASE,
        episode=EPISODE,
        model=MODEL,
        schema_version=SCHEMA_VERSION,
        integrity_version=EPISODE_INTEGRITY_VERSION,
    )


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print(f"EPISODE_INTEGRITY_VERSION={EPISODE_INTEGRITY_VERSION}")
    print("READ_ONLY=TRUE")
    print("PRODUCTION_GATE_CHANGE=NO")
    print("THRESHOLD_CHANGE=NO")
    print("COHORT_RESET=NO")
    print(f"PRIMARY_COHORT_INTEGRITY={'PASS' if summary.get('primary_cohort_integrity_pass') else 'FAIL'}")
    print(f"DYNAMIC_HL_ACCEPTANCE_RESCUE_BEFORE_4_COUNT={summary.get('dynamic_hl_acceptance_rescue_before_4_count')}")
    print(f"DYNAMIC_HL_READY_BEFORE_4_GENERATION_COUNT={summary.get('dynamic_hl_ready_before_4_generation_count')}")
    for row in alist(report.get("symbols")):
        if isinstance(row, Mapping):
            print("SYMBOL=" + json.dumps({
                "symbol": row.get("symbol"),
                "observation_id": row.get("observation_id"),
                "selection": row.get("selection"),
                "max_move": row.get("max_forward_return_pct"),
                "first_4pct_at": row.get("first_4pct_at"),
                "integrity": row.get("cohort_integrity"),
                "generations_before_4": row.get("generation_before_4_count"),
                "current_acceptance_before_4": row.get("current_acceptance_before_4_count"),
                "dynamic_acceptance_before_4": row.get("dynamic_hl_acceptance_before_4_count"),
                "rescued_before_4": row.get("dynamic_hl_acceptance_rescue_before_4_count"),
                "current_ready_before_4": row.get("current_ready_before_4_count"),
                "dynamic_ready_before_4": row.get("dynamic_hl_ready_before_4_count"),
                "pure_trigger_before_4": row.get("pure_trigger_generation_before_4_count"),
                "volume_fail_before_4": row.get("volume_fail_before_4_count"),
                "chase_fail_before_4": row.get("chase_fail_before_4_count"),
                "hl_fail_before_4": row.get("hl_fail_before_4_count"),
                "error": row.get("error"),
            }, sort_keys=True))


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Spot V4 promotion bottleneck forensic V3 R1")
    parser.add_argument("--target", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--tracker", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--symbols", default=",".join(EPISODE.DEFAULT_SYMBOLS))
    parser.add_argument("--episode-id", action="append", default=[])
    parser.add_argument("--fingerprint-tolerance-pct-points", type=float, default=EPISODE.DEFAULT_TOLERANCE)
    parser.add_argument("--acceptance-window-minutes", type=int, default=180)
    parser.add_argument("--replay-horizon-hours", type=float, default=72.0)
    parser.add_argument("--max-generations", type=int, default=64)
    parser.add_argument("--as-of", default="")
    args = parser.parse_args()

    target, tracker = args.target.resolve(), args.tracker.resolve()
    if not target.is_dir():
        raise RuntimeError(f"TARGET_NOT_FOUND:{target}")
    if not tracker.is_file():
        raise RuntimeError(f"TRACKER_NOT_FOUND:{tracker}")
    as_of = EPISODE.ts(args.as_of) if args.as_of else datetime.now(UTC)
    if as_of is None:
        raise RuntimeError(f"AS_OF_INVALID:{args.as_of}")
    symbols = tuple(dict.fromkeys(x.strip().upper() for x in args.symbols.split(",") if x.strip()))
    report = build_report(
        target=target,
        tracker=tracker,
        symbols=symbols,
        acceptance_window_minutes=args.acceptance_window_minutes,
        replay_horizon_hours=args.replay_horizon_hours,
        max_generations=args.max_generations,
        as_of=as_of,
        explicit=EPISODE.parse_episode_ids(args.episode_id),
        tolerance=args.fingerprint_tolerance_pct_points,
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    if not amap(report.get("summary")).get("primary_cohort_integrity_pass"):
        print("FORENSIC_FAIL_CLOSED=PRIMARY_COHORT_INTEGRITY_FAILED", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
