#!/usr/bin/env python3
"""Read-only BTC versus US equity cash-session research producer."""
from __future__ import annotations
import argparse,json
from pathlib import Path
from spot_v4_web.btc_wallstreet_session_v1 import publish,SessionError

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--research-root",type=Path,default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    args=p.parse_args()
    try: result=publish(args.research_root)
    except (SessionError,OSError,ValueError,TimeoutError,UnicodeError,KeyError) as error:
        print(json.dumps({"status":"UNAVAILABLE","reason":type(error).__name__,"decision_authority":"NONE"}))
        return 1
    print(json.dumps(result,sort_keys=True))
    return 0

if __name__=="__main__":raise SystemExit(main())
