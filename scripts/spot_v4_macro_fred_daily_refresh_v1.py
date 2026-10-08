#!/usr/bin/env python3
"""FRED daily cache job. No trades, macro revisions or production pointers."""
from __future__ import annotations
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
from screener_v33.spot_v4.macro_fred_daily_cache_v1 import (
    run_fred_daily_refresh, audit_fred_daily_cache,
)

ROOT=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fred_daily_history_v1")
SECRET=Path("/etc/bottrade-spot/secrets/fred_api_key")


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--refresh",action="store_true",help="One official FRED fetch + isolated cache write")
    parser.add_argument("--audit",action="store_true",help="Validate existing cache without HTTP/write")
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--secret-file",type=Path,default=SECRET)
    args=parser.parse_args()
    if args.audit:
        result=audit_fred_daily_cache(root=args.root)
    else:
        result=run_fred_daily_refresh(
            root=args.root,secret_path=args.secret_file,
            now=datetime.now(UTC),enable_write=args.refresh,
        )
    # Output omits FRED key, URL query strings and raw payloads.
    output={
        k:result.get(k) for k in (
            "status","snapshot_status","latest_status","snapshot_sha256",
            "series_count","as_of_utc","missing_or_invalid",
            "network_call_count","m9f_reaction_eligible",
            "canonical_macro_pointer_mutation","baseline_mutation","revision_mutation",
            "ready_paper_telegram_be_live_mutation",
        ) if k in result
    }
    print(json.dumps(output,sort_keys=True))
    return 0 if output.get("status") in (
        "DRY_RUN_NO_FETCH_NO_WRITE","CACHE_UPDATED","CACHE_VALID","ALREADY_RUNNING",
    ) else 2


if __name__=="__main__":
    raise SystemExit(main())