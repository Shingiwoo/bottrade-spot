#!/usr/bin/env python3
"""ETF BTC holdings research poller; read-only network and no trade authority."""
from __future__ import annotations
import json
import argparse
from pathlib import Path
from spot_v4_web.etf_btc_holdings_v1 import publish,HoldingsError

def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--research-root",type=Path,default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    args=ap.parse_args()
    try:
        result=publish(args.research_root)
    except (HoldingsError,OSError,TimeoutError,UnicodeError,ValueError) as exc:
        print(json.dumps({"status":"UNAVAILABLE","reason":type(exc).__name__,
                          "decision_authority":"NONE"}))
        return 1
    print(json.dumps(result,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
