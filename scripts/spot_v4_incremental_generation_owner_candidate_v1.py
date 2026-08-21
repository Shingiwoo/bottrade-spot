#!/usr/bin/env python3
from __future__ import annotations

"""Isolated runner for the SPOT V4 Phase-D incremental owner candidate.

This executable is not the active RC1.1 wrapper and is never imported by it.
It loads the same live V4 module, applies the already-approved RC1.1 operational
patches, then executes the isolated Phase-D candidate cycle into a separate
research directory.  No paper freeze, settlement, Telegram or live order is
owned by this runner.
"""

import argparse
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RC11_PATH = ROOT / "scripts" / "spot_v4_paper_rearm_rc1_1.py"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


RC11 = _load(RC11_PATH, "spot_v4_phase_d_rc11_candidate_dep_v1")
from screener_v33.spot_v4 import incremental_generation_owner_cycle as CYCLE  # noqa: E402

MODEL = "SPOT_V4_INCREMENTAL_GENERATION_OWNER_CANDIDATE_RUNNER_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "ISOLATED_RESEARCH_OWNER_CANDIDATE"
PRODUCTION_INSTALLED = False
LIVE_OWNER = False
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")


def status_payload() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_installed": PRODUCTION_INSTALLED,
        "live_owner": LIVE_OWNER,
        "strategy_version": RC11.STRATEGY_VERSION,
        "runtime_patch_version": RC11.RUNTIME_PATCH_VERSION,
        "owner_cycle_model": CYCLE.MODEL,
        "owner_cycle_output_owner": CYCLE.OUTPUT_OWNER,
        "active_rc1_1_wrapper_replaced": False,
        "paper_output_changed": False,
        "telegram_changed": False,
        "live_order_changed": False,
        "scheduler_policy_changed": False,
        "max_symbols_changed": False,
        "freshness_policy_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--git-root", type=Path, default=ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--observed-at")
    parser.add_argument("--active-hours", type=float, default=8.0)
    parser.add_argument("--max-symbols", type=int, default=60)
    parser.add_argument("--max-candidate-age-minutes", type=float, default=12.0)
    parser.add_argument("--acceptance-window-minutes", type=int, default=180)
    parser.add_argument("--horizon-hours", type=float, default=168.0)
    parser.add_argument("--contract-only", action="store_true")
    return parser


def _observed_at(value: str | None) -> datetime | None:
    if not value:
        return None
    stamp = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def main() -> int:
    args = _parser().parse_args()
    if args.contract_only:
        print(json.dumps(status_payload(), sort_keys=True))
        return 0

    git_root = args.git_root.resolve()
    runtime_root = args.runtime_root.resolve()
    state_dir = runtime_root / "state"
    tracker = state_dir / "forward_high_mover_v4.json"
    cutover_file = runtime_root / "CUTOVER_AT"

    live = RC11.BASE.load_live_engine(git_root)
    RC11.patch_live_module(live)

    rc, status = CYCLE.run_candidate_cycle(
        live=live,
        target_root=git_root,
        tracker=tracker,
        state_dir=state_dir,
        cutover_file=cutover_file,
        observed_at=_observed_at(args.observed_at),
        active_hours=args.active_hours,
        max_symbols=args.max_symbols,
        max_candidate_age_minutes=args.max_candidate_age_minutes,
        acceptance_window_minutes=args.acceptance_window_minutes,
        horizon_hours=args.horizon_hours,
    )
    print(json.dumps(status, ensure_ascii=False, sort_keys=True, default=str))
    return int(rc)


if __name__ == "__main__":
    raise SystemExit(main())
