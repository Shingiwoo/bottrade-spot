#!/usr/bin/env python3
from __future__ import annotations

"""Forward-only V1.1 geometry sidecar; V1 output/runtime remains untouched."""

import argparse
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import sys

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) not in sys.path:
    sys.path.insert(0, str(GIT_ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.causal_geometry_freezer_v11 import (
    freeze_detection_geometry,
    geometry_contract,
)


def _load_v1_runner():
    path = GIT_ROOT / "scripts" / "spot_v4_causal_geometry_freezer_adapter_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_geometry_runner_v1_for_v11", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("V1_RUNNER_LOAD_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run(*, early_root: Path, macro_root: Path, output_root: Path, observed_at: datetime | None = None,
        client: BinancePublicClient | None = None):
    runner = _load_v1_runner()
    runner.freeze_detection_geometry = freeze_detection_geometry
    runner.geometry_contract = geometry_contract
    summary = runner.run(
        early_root=early_root,
        macro_root=macro_root,
        output_root=output_root,
        observed_at=observed_at,
        client=client,
    )
    summary["model"] = "SPOT_V4_CAUSAL_GEOMETRY_FREEZER_ADAPTER_RUNNER_V1_1"
    summary["schema_version"] = "1.1.0"
    summary["baseline_v1_mutation"] = False
    runner._atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--early-root", type=Path)
    parser.add_argument("--macro-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args()
    research = args.app_root / "research"
    summary = run(
        early_root=args.early_root or research / "spot_v4_early_entry_shadow_v1",
        macro_root=args.macro_root or research / "spot_v4_macro_context_v1",
        output_root=args.output_root or research / "spot_v4_causal_geometry_freezer_adapter_v1_1",
    )
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
