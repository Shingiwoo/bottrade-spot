#!/usr/bin/env python3
from __future__ import annotations

"""Forward-only Entry Planner + Persistent Episode Shadow V1.1 sidecar."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) not in sys.path:
    sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.entry_planner_shadow_v11 import (
    bind_episode,
    build_entry_plan,
    planner_contract,
)


def _load_v1_runner():
    path = GIT_ROOT / "scripts" / "spot_v4_entry_planner_persistent_episode_shadow_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_entry_planner_runner_v1_for_v11", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("V1_RUNNER_LOAD_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run(*, early_root: Path, macro_root: Path, geometry_root: Path, output_root: Path,
        observed_at=None):
    runner = _load_v1_runner()
    runner.build_entry_plan = build_entry_plan
    runner.bind_episode = bind_episode
    runner.planner_contract = planner_contract
    summary = runner.run(
        early_root=early_root,
        macro_root=macro_root,
        geometry_root=geometry_root,
        output_root=output_root,
        observed_at=observed_at,
    )
    summary["model"] = "SPOT_V4_ENTRY_PLANNER_PERSISTENT_EPISODE_SHADOW_V1_1"
    summary["schema_version"] = "1.1.0"
    summary["baseline_v1_mutation"] = False
    runner._atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--early-root", type=Path)
    parser.add_argument("--macro-root", type=Path)
    parser.add_argument("--geometry-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args()
    research = args.app_root / "research"
    summary = run(
        early_root=args.early_root or research / "spot_v4_early_entry_shadow_v1",
        macro_root=args.macro_root or research / "spot_v4_macro_context_v1",
        geometry_root=args.geometry_root or research / "spot_v4_causal_geometry_freezer_adapter_v1_1" / "snapshots",
        output_root=args.output_root or research / "spot_v4_entry_planner_persistent_episode_shadow_v1_1",
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
