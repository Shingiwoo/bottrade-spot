#!/usr/bin/env python3
"""Safe legacy discovery CSV reclamation: exact regenerate-from-JSON matches only.

Never touches canonical JSON, JSONL, ready, ledger, signals or active runs.
Dry-run by default. All deletion is opt-in and per-file digest proven.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import stat
from typing import Any

import pandas as pd
from screener_v33.engine import flatten_for_csv

ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/discovery")
LEDGER = Path("/home/coin_screener_v4_0_0_rc1_1/state/discovery_runs.jsonl")
FILES = ("hasil_gainer_diagnostic_v3_3.csv", "hasil_screener_v3_3.csv")
MIN_AGE_HOURS = 72
KEEP_NEWEST_RUNS = 24
MAX_FILES = 48
MAX_ALLOC = 1024 * 1024 * 1024
MODEL = "LEGACY_DISCOVERY_DERIVED_CSV_RECLAIM_V1"


def digest_file(p: Path) -> str:
    d=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024), b""):
            d.update(b)
    return d.hexdigest()


def _regular(p: Path, dev: int, cutoff: float) -> os.stat_result:
    x=p.lstat()
    if (not stat.S_ISREG(x.st_mode) or x.st_nlink != 1 or x.st_dev != dev
        or x.st_mtime >= cutoff or x.st_size >= 128*1024*1024):
        raise ValueError("FILE_NOT_STABLE_REGULAR")
    return x


def _completed(root: Path, ledger: Path) -> set[str]:
    if ledger.is_symlink() or not ledger.is_file() or ledger.stat().st_size > 64*1024*1024:
        raise ValueError("LEDGER_INVALID")
    completed=set()
    with ledger.open(encoding="utf-8") as f:
        for line in f:
            try:r=json.loads(line)
            except json.JSONDecodeError:raise ValueError("LEDGER_CORRUPT")
            name=Path(str(r.get("output_dir") or "")).name
            if (r.get("exit_code") == 0 and
                str(r.get("cycle_status") or "PASS").upper() == "PASS" and
                str(r.get("output_dir") or "").startswith(str(root)+"/") and
                name.startswith("run_")):
                completed.add(name)
    return completed


def _exactly_reconstructed(csv: Path, js: Path, dev: int, cutoff: float) -> tuple[int,str]:
    a=_regular(csv,dev,cutoff); b=_regular(js,dev,cutoff)
    json_hash=digest_file(js)
    records=json.loads(js.read_text(encoding="utf-8"))
    if not isinstance(records,list) or any(not isinstance(x,dict) for x in records):
        raise ValueError("SOURCE_JSON_NOT_LIST")
    generated=(pd.DataFrame([flatten_for_csv(row) for row in records]).to_csv(index=False)
               if records else pd.DataFrame().to_csv(index=False))
    digest=hashlib.sha256(generated.encode("utf-8")).hexdigest()
    if digest != digest_file(csv):
        raise ValueError("DERIVED_CSV_DIGEST_MISMATCH")
    def stable(st: os.stat_result) -> tuple:
        # Ignore atime: merely reading a file can update it with ext4 relatime.
        return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_nlink
    if (digest_file(js) != json_hash or stable(csv.lstat())!=stable(a)
        or stable(js.lstat())!=stable(b)):
        raise ValueError("SOURCE_CHANGED")
    return a.st_blocks*512, digest


def sweep(root: Path = ROOT, ledger: Path = LEDGER, *, execute: bool = False,
          fixture: bool = False, now: datetime | None = None, max_files: int = MAX_FILES) -> dict[str, Any]:
    if not 1 <= max_files <= MAX_FILES:
        raise ValueError("MAX_FILES_UNSAFE")
    if fixture:
        if root.parent.name != "s8_csv_fixture":
            raise ValueError("FIXTURE_PATH_INVALID")
    elif (root != ROOT or ledger != LEDGER or os.geteuid() != 0
          or root.stat().st_uid != 0):
        raise ValueError("LEGACY_ROOT_OWNER_OR_PATH_MISMATCH")
    if root.is_symlink() or not root.is_dir():
        raise ValueError("ROOT_INVALID")
    dev=root.stat().st_dev
    if ledger.stat().st_dev != dev:
        raise ValueError("LEDGER_DEVICE_MISMATCH")
    cutoff=((now or datetime.now(timezone.utc))-timedelta(hours=MIN_AGE_HOURS)).timestamp()
    completed=_completed(root,ledger)
    runs=sorted(p for p in root.iterdir() if p.name.startswith("run_") and p.is_dir() and not p.is_symlink())
    protected={p.name for p in runs[-KEEP_NEWEST_RUNS:]}
    count=0;alloc=0;skip=0;errors=0;processed=[]
    for run in runs:
        if count>=max_files or alloc>=MAX_ALLOC:
            break
        if (run.name in protected or run.name not in completed or run.stat().st_mtime>=cutoff
            or run.stat().st_dev!=dev):
            continue
        for filename in FILES:
            if count>=max_files:break
            csv=run/filename
            js=csv.with_suffix(".json")
            if not csv.exists() or not js.exists() or csv.is_symlink() or js.is_symlink():
                skip+=1
                continue
            try:
                size, checksum=_exactly_reconstructed(csv,js,dev,cutoff)
                if size>MAX_ALLOC-alloc:
                    skip+=1; continue
                if execute:
                    # A second regeneration prevents deletion on late source mutation.
                    second,check2=_exactly_reconstructed(csv,js,dev,cutoff)
                    if second!=size or check2!=checksum:
                        raise ValueError("SECOND_CHECK_CHANGED")
                    csv.unlink()
                count+=1;alloc+=size
                processed.append({"run":run.name,"file":filename,"bytes":size,
                                  "sha256":checksum,"json_retained":True})
            except (OSError,ValueError,TypeError,UnicodeError,MemoryError):
                errors+=1
                continue
    return {"model":MODEL,"status":"PASS" if errors==0 else "PARTIAL_FAIL_CLOSED",
            "executed":execute,"deleted_files":count if execute else 0,
            "eligible_files":count,"eligible_allocated_bytes":alloc,
            "errors":errors,"skipped":skip,"source_json_deleted":False,
            "ready_or_ledger_modified":False,"file_receipts":processed}


def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--execute",action="store_true")
    ap.add_argument("--max-files",type=int,default=MAX_FILES)
    args=ap.parse_args()
    try:
        result=sweep(execute=args.execute,max_files=args.max_files)
        code=0 if result["status"]=="PASS" else 4
    except (OSError,ValueError,RuntimeError) as ex:
        result={"model":MODEL,"status":"NO_GO","error_type":type(ex).__name__,
                "deleted_files":0,"source_json_deleted":False}
        code=4
    print(json.dumps(result,sort_keys=True),flush=True)
    return code

if __name__=="__main__":
    raise SystemExit(main())
