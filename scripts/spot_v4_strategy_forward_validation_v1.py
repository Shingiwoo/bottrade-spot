#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import sys

DEFAULT_APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=DEFAULT_APP_ROOT)
    parser.add_argument("--state-root", type=Path)
    parser.add_argument("--preregister", type=Path)
    parser.add_argument("--observed-at")
    args = parser.parse_args()

    app_root = args.app_root
    sys.path.insert(0, str(app_root / "app"))
    from screener_v33.spot_v4.strategy_forward_validation_v1 import run

    state_root = args.state_root or app_root / "research" / "spot_v4_strategy_forward_validation_v1"
    preregister = args.preregister or state_root / "preregister.json"
    observed_at = None
    if args.observed_at:
        observed_at = datetime.fromisoformat(args.observed_at.replace("Z", "+00:00"))
        if observed_at.tzinfo is None:
            observed_at = observed_at.replace(tzinfo=UTC)

    result = run(
        ready_feed_path=app_root / "research" / "spot_v4_canonical_bs_plan_ready_v1" / "ready_feed.json",
        paper_signals_dir=app_root / "research" / "spot_v4_signal_dev_paper_v1" / "signals",
        state_root=state_root,
        preregister_path=preregister,
        observed_at=observed_at,
    )
    print(json.dumps({
        "model": result["model"],
        "schema_version": result["schema_version"],
        "evaluated_at": result["evaluated_at"],
        "summary": result["summary"],
        "snapshot_sha256": result["snapshot_sha256"],
        "strategy_mutation": result["strategy_mutation"],
        "ready_mutation": result["ready_mutation"],
        "live_order_change": result["live_order_change"],
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
