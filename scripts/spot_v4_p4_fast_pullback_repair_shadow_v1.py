#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
from typing import Any, Mapping

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from screener_v33.spot_v4.p4_fast_pullback_repair_shadow_v1 import (
    HOLDOUT_WATERMARK,
    build_holdout_snapshot,
)

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_STRATEGY_FORWARD = (
    APP_ROOT / "research/spot_v4_strategy_forward_validation_v1/latest.json"
)
DEFAULT_READY = (
    APP_ROOT / "research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
)
DEFAULT_OUT = APP_ROOT / "research/spot_v4_p4_fast_pullback_repair_shadow_v1"


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--strategy-forward",
        type=Path,
        default=DEFAULT_STRATEGY_FORWARD,
    )
    parser.add_argument("--ready", type=Path, default=DEFAULT_READY)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    watermark = datetime.fromisoformat(HOLDOUT_WATERMARK.replace("Z", "+00:00"))
    result = build_holdout_snapshot(
        strategy_forward=load_json(args.strategy_forward),
        ready_feed=load_json(args.ready),
        holdout_watermark=watermark,
    )

    args.output_root.mkdir(parents=True, exist_ok=True)
    (args.output_root / "rows.jsonl").write_text(
        "".join(json.dumps(x, sort_keys=True) + "\n" for x in result["rows"]),
        encoding="utf-8",
    )
    (args.output_root / "latest_summary.json").write_text(
        json.dumps(result["summary"], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result["summary"], indent=2, sort_keys=True))

    summary = result["summary"]
    if summary.get("source_contract_failure_count", 0):
        return 2
    return 0 if summary.get("integrity_failure_count", 0) == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
