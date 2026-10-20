#!/usr/bin/env python3
"""Read-only Farside ETF flow public-data ingestion; no trading imports."""
from __future__ import annotations
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
from spot_v4_web.etf_flow_radar import publish, SourceUnavailable

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--research-root", type=Path,
                   default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    args = p.parse_args()
    try:
        result = publish(args.research_root, now=datetime.now(UTC))
    except (SourceUnavailable, TimeoutError, OSError, UnicodeError, ValueError) as exc:
        print(json.dumps({"status": "SOURCE_UNAVAILABLE",
                          "reason": type(exc).__name__,
                          "decision_authority": "NONE"}, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
