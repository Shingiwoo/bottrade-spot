#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path

from screener_v33.spot_v4.macro_automation_v1 import AutomationConfig, automation_tick


def main() -> int:
    parser = argparse.ArgumentParser(description="Spot V4 Weekly Macro M9A lightweight automation tick")
    parser.add_argument(
        "--state-root",
        type=Path,
        default=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1"),
    )
    parser.add_argument("--now")
    args = parser.parse_args()
    point = datetime.fromisoformat(args.now.replace("Z", "+00:00")) if args.now else None
    result = automation_tick(
        state_root=args.state_root,
        now=point,
        config=AutomationConfig.from_environ(),
    )
    print(json.dumps(result, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
