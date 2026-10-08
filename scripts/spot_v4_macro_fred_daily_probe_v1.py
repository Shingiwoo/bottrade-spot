#!/usr/bin/env python3
"""Manual FRED daily macro verification; no production writes/trading.

Default: NETWORK_DISABLED. --live reads only root-owned 0600 credential file,
and emits NO API key, no request URL (API key is a URL query parameter).
"""
from __future__ import annotations
from datetime import UTC, datetime
import argparse
import json
from pathlib import Path
import stat

from screener_v33.spot_v4.macro_fred_daily_history_v1 import (
    SCHEMA, fetch_fred_public_daily,
)


def read_secret_file(path: Path) -> str | None:
    if path.is_symlink() or not path.is_file():
        return None
    info=path.stat()
    if (info.st_mode & 0o077) != 0 or info.st_size>256:
        return None
    # Never print the secret, or include it in an error string.
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError,UnicodeError):
        return None


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true",
                        help="Explicitly fetch four public FRED daily series")
    parser.add_argument("--secret-file",type=Path,
                        default=Path("/etc/bottrade-spot/secrets/fred_api_key"))
    args=parser.parse_args()
    if not args.live:
        print(json.dumps({"schema":SCHEMA,"status":"NETWORK_DISABLED",
                          "network_call_count":0,"pointer_mutation":False,
                          "m9f_reaction_eligible":False}))
        return 0
    result=fetch_fred_public_daily(
        api_key=read_secret_file(args.secret_file),
        as_of=datetime.now(UTC),
    )
    # Keep output small and safe for tickets / screenshot; never expose URLs
    # containing the API key (public reference links contain no key).
    report={
        "schema":SCHEMA,
        "status":result["status"],
        "source_count":result.get("source_count",0),
        "network_call_count":result["network_call_count"],
        "missing_or_invalid":result["missing_or_invalid"],
        "m9f_reaction_eligible":False,
        "dxy_inferred_from_trade_weighted_index":False,
        "pointer_mutation":False,
        "series":[{
            "id":sid,"status":row["status"],
            "observation_date":row["observation_date"],
            "value":row["value"],"unit":row["unit"],
            "frequency":"DAILY","calendar_age_days":row["calendar_age_days"],
        } for sid,row in (result.get("series") or {}).items()],
    }
    print(json.dumps(report,sort_keys=True,ensure_ascii=False))
    return 0


if __name__=="__main__":
    raise SystemExit(main())