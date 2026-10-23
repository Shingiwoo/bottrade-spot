#!/usr/bin/env python3
"""ETF/BTC research-only reporter; no paid API keys, no trade authority."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from spot_v4_web.etf_btc_reaction_v1 import publish,ReactionError

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--research-root",type=Path,default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    opts=parser.parse_args()
    try:
        result=publish(opts.research_root)
    except (ReactionError,OSError,ValueError,TimeoutError,UnicodeError) as exc:
        print(json.dumps({"status":"UNAVAILABLE","reason":type(exc).__name__,
                          "decision_authority":"NONE"},sort_keys=True))
        return 1
    print(json.dumps(result,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
