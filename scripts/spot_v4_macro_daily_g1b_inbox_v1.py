#!/usr/bin/env python3
"""G1B-safe daily Macro consumer; never fetches public market data itself."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from spot_v4_web.macro_daily_g1b_inbox_v1 import consume,SourceError

def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--research-root",type=Path,
       default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    options=parser.parse_args()
    try:
        result=consume(options.research_root)
    except (SourceError,ValueError,OSError,KeyError,TypeError) as error:
        print(json.dumps({"status":"BLOCKED","reason":str(error),
          "decision_authority":"NONE"},sort_keys=True))
        return 1
    print(json.dumps(result,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
