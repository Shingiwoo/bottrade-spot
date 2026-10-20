#!/usr/bin/env python3
"""One-shot immutable 07:00 WIB Macro daily snapshot (separate from M9A)."""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path

from spot_v4_web.macro_daily import publish_today


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--research-root", type=Path,
                        default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    args = parser.parse_args()
    result = publish_today(args.research_root, now=datetime.now(UTC))
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
