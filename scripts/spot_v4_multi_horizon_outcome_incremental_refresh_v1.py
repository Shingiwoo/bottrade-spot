#!/usr/bin/env python3
from __future__ import annotations

"""F3 A2.1 incremental refresh.

Maintains A2 raw market-path outcomes without entering the trading critical path.
It preserves fully mature 7d rows, refreshes only non-final rows/new anchors, and
uses A2's per-symbol tail-incremental 1m cache.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import statistics
import sys
from typing import Any, Mapping

ROOT=Path(__file__).resolve().parents[1]
BASE_PATH=ROOT/"scripts"/"spot_v4_multi_horizon_outcome_dataset_v1.py"
DEFAULT_RUNTIME_ROOT=Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_READY_FEED=DEFAULT_RUNTIME_ROOT/"research"/"spot_v4_canonical_bs_plan_ready_v1"/"ready_feed.json"
DEFAULT_STATE_ROOT=DEFAULT_RUNTIME_ROOT/"research"/"spot_v4_multi_horizon_outcome_dataset_v1"
REFRESH_MODEL="SPOT_V4_MULTI_HORIZON_OUTCOME_INCREMENTAL_REFRESH_V1"
REFRESH_SCHEMA_VERSION="1.2.0"
CURSOR_MODEL="SPOT_V4_A2_INCREMENTAL_REFRESH_CURSOR_V1"
CURSOR_SCHEMA_VERSION="1.0.0"
DEFAULT_MAX_EXISTING_REFRESH_ROWS=300

def _load(path:Path,name:str):
    spec=importlib.util.spec_from_file_location(name,path)
    if spec is None or spec.loader is None: raise RuntimeError(f"MODULE_LOAD_FAILED:{path}")
    m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m); return m
BASE=_load(BASE_PATH,"spot_v4_multi_horizon_outcome_dataset_v1_base")

def _iso(dt:datetime)->str:
    return dt.astimezone(UTC).isoformat().replace("+00:00","Z")

def _read_json(path:Path)->dict[str,Any]:
    if not path.is_file(): return {}
    value=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value,Mapping): raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)

def _read_jsonl(path:Path)->list[dict[str,Any]]:
    if not path.is_file(): return []
    out=[]
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        value=json.loads(line)
        if isinstance(value,Mapping): out.append(dict(value))
    return out

def _anchor_from_previous(row:Mapping[str,Any])->dict[str,Any]:
    identity=row.get("identity") if isinstance(row.get("identity"),Mapping) else {}
    decision=row.get("decision") if isinstance(row.get("decision"),Mapping) else {}
    ready_at=BASE._parse_dt(decision.get("ready_at"))
    if ready_at is None: raise ValueError("PREVIOUS_READY_AT_INVALID")
    entry=BASE._float(decision.get("entry_reference"))
    if entry is None or entry<=0: raise ValueError("PREVIOUS_ENTRY_INVALID")
    return {
      "signal_id":identity.get("signal_id"),
      "opportunity_id":identity.get("opportunity_id"),
      "generation_id":identity.get("generation_id"),
      "plan_hash":identity.get("plan_hash"),
      "symbol":identity.get("symbol"),
      "side":decision.get("side"),
      "lane":decision.get("lane"),
      "strategy":decision.get("strategy"),
      "profile":decision.get("profile"),
      "ready_at":decision.get("ready_at"),
      "decision_at":decision.get("ready_at"),
      "entry_reference":entry,
      "anchor_policy":decision.get("anchor_policy"),
      "first_full_bar_at":decision.get("first_full_bar_at") or _iso(BASE._ceil_minute(ready_at)),
    }

def _identity_tuple(anchor:Mapping[str,Any])->tuple[Any,...]:
    return (
      anchor.get("opportunity_id"),anchor.get("generation_id"),anchor.get("plan_hash"),
      anchor.get("symbol"),anchor.get("side"),anchor.get("lane"),anchor.get("ready_at"),
      BASE._float(anchor.get("entry_reference")),
    )

def _final_7d(row:Mapping[str,Any])->bool:
    horizons=row.get("horizons") if isinstance(row.get("horizons"),Mapping) else {}
    h=horizons.get("7d") if isinstance(horizons.get("7d"),Mapping) else {}
    return h.get("state")=="MATURE_COMPLETE" and h.get("data_complete") is True

def _cursor_key(anchor:Mapping[str,Any])->tuple[str,str]:
    return (str(anchor.get("ready_at") or ""),str(anchor.get("signal_id") or ""))

def _select_existing_chunk(candidates:Mapping[str,dict[str,Any]], *,
                           limit:int, after_key:list[str]|tuple[str,str]|None
                           )->tuple[dict[str,dict[str,Any]],list[str]|None,bool]:
    ordered=sorted(candidates.items(),key=lambda item:_cursor_key(item[1]))
    if not ordered: return {},list(after_key) if after_key else None,False
    if limit<=0 or limit>=len(ordered):
        chosen=ordered
        return dict(chosen),list(_cursor_key(chosen[-1][1])),False
    cursor_tuple=(str(after_key[0]),str(after_key[1])) if after_key and len(after_key)==2 else None
    start=0
    if cursor_tuple is not None:
        for idx,(_sid,anchor) in enumerate(ordered):
            if _cursor_key(anchor)>cursor_tuple:
                start=idx; break
        else:
            start=0
    selected=[]
    wrapped=False
    for offset in range(limit):
        idx=(start+offset)%len(ordered)
        if start+offset>=len(ordered): wrapped=True
        selected.append(ordered[idx])
    return dict(selected),list(_cursor_key(selected[-1][1])),wrapped

def _summary(dataset:list[dict[str,Any]], *, feed:Mapping[str,Any], raw_count:int,
             current_anchor_count:int, exclusions:Counter[str], fetch_errors:dict[str,str],
             evaluated_at:datetime)->dict[str,Any]:
    lane_counts=Counter(str(row["decision"]["lane"]) for row in dataset)
    horizon_summary={}
    for label,_hours in BASE.HORIZONS:
        complete=[r for r in dataset if r["horizons"][label]["data_complete"] is True]
        mfes=[float(r["horizons"][label]["mfe_pct"]) for r in complete if r["horizons"][label]["mfe_pct"] is not None]
        maes=[float(r["horizons"][label]["mae_pct"]) for r in complete if r["horizons"][label]["mae_pct"] is not None]
        horizon_summary[label]={
          "mature_complete":len(complete),
          "mature_incomplete":sum(r["horizons"][label]["state"]=="MATURE_INCOMPLETE" for r in dataset),
          "partial":sum(r["horizons"][label]["state"]=="PARTIAL" for r in dataset),
          "median_mfe_pct":round(statistics.median(mfes),8) if mfes else None,
          "median_mae_pct":round(statistics.median(maes),8) if maes else None,
        }
    threshold_summary={}
    for pct in BASE.THRESHOLDS_PCT:
        key=f"plus_{pct}pct"; states=Counter(str(r["thresholds"][key]["status"]) for r in dataset)
        hit_times=[float(r["thresholds"][key]["time_to_hit_bar_close_min"]) for r in dataset if r["thresholds"][key]["time_to_hit_bar_close_min"] is not None]
        threshold_summary[key]={
          "hit":states["HIT"],"not_hit_7d":states["NOT_HIT_7D"],
          "pending_7d":states["PENDING_7D"],"unresolved_data_incomplete":states["UNRESOLVED_DATA_INCOMPLETE"],
          "median_time_to_hit_bar_close_min":round(statistics.median(hit_times),6) if hit_times else None,
        }
    return {
      "model":BASE.MODEL,"schema_version":BASE.SCHEMA_VERSION,"evaluated_at":_iso(evaluated_at),
      "source_ready_owner":feed.get("ready_owner"),"source_signal_count":raw_count,
      "eligible_anchor_count":current_anchor_count,"dataset_row_count":len(dataset),
      "unique_symbol_count":len({r["identity"]["symbol"] for r in dataset}),
      "excluded_count":sum(exclusions.values()),"exclusions":dict(sorted(exclusions.items())),
      "fetch_error_symbol_count":len(fetch_errors),"fetch_errors":fetch_errors,
      "lane_counts":dict(sorted(lane_counts.items())),"horizons":horizon_summary,
      "thresholds":threshold_summary,"research_only":True,
      "outcome_independent_of_exit_policy":True,**BASE.MUTATION_CONTRACT,
    }

def run_incremental(*, ready_feed_path:Path, state_root:Path, evaluated_at:datetime,
                    source_git_sha:str|None, api_base:str, request_timeout:float,
                    sleep_seconds:float, cache_root:Path|None=None,
                    new_anchors_only:bool=False,
                    max_existing_refresh_rows:int=DEFAULT_MAX_EXISTING_REFRESH_ROWS)->dict[str,Any]:
    raw_bytes=ready_feed_path.read_bytes()
    feed=json.loads(raw_bytes.decode("utf-8"))
    if not isinstance(feed,dict): raise ValueError("READY_FEED_OBJECT_REQUIRED")
    raw_rows=BASE.ready_rows(feed)

    current:dict[str,dict[str,Any]]={}
    exclusions:Counter[str]=Counter()
    for raw in raw_rows:
        anchor,reason=BASE.extract_anchor(raw)
        if anchor is None:
            exclusions[str(reason or "UNKNOWN")]+=1
            continue
        sid=str(anchor["signal_id"])
        if sid in current: raise ValueError(f"DUPLICATE_CURRENT_SIGNAL_ID:{sid}")
        current[sid]=anchor

    dataset_path=state_root/"dataset.jsonl"
    previous_rows=_read_jsonl(dataset_path)
    previous:dict[str,dict[str,Any]]={}
    for row in previous_rows:
        sid=str((row.get("identity") or {}).get("signal_id") or "")
        if not sid or sid in previous: raise ValueError(f"PREVIOUS_IDENTITY_INVALID:{sid}")
        previous[sid]=row

    identity_drift=[]
    for sid,anchor in current.items():
        old=previous.get(sid)
        if old is None: continue
        old_anchor=_anchor_from_previous(old)
        if _identity_tuple(old_anchor)!=_identity_tuple(anchor):
            identity_drift.append(sid)
    if identity_drift:
        raise ValueError("IDENTITY_DRIFT:"+",".join(sorted(identity_drift)[:20]))

    all_anchors=dict(current)
    previous_only=[]
    for sid,row in previous.items():
        if sid not in all_anchors:
            all_anchors[sid]=_anchor_from_previous(row)
            previous_only.append(sid)

    preserved_final:dict[str,dict[str,Any]]={}
    preserved_existing_nonfinal:dict[str,dict[str,Any]]={}
    new_refresh:dict[str,dict[str,Any]]={}
    existing_nonfinal:dict[str,dict[str,Any]]={}
    for sid,anchor in all_anchors.items():
        old=previous.get(sid)
        if old is None:
            new_refresh[sid]=anchor
        elif _final_7d(old):
            preserved_final[sid]=old
        else:
            existing_nonfinal[sid]=anchor

    cursor_path=state_root/"incremental_refresh_cursor.json"
    cursor_doc=_read_json(cursor_path)
    cursor_before=cursor_doc.get("after_key") if isinstance(cursor_doc.get("after_key"),list) else None
    cursor_after=cursor_before
    cursor_wrapped=False

    if new_anchors_only:
        selected_existing={}
        preserved_existing_nonfinal={sid:previous[sid] for sid in existing_nonfinal}
        refresh_mode="NEW_ANCHORS_ONLY"
    else:
        selected_existing,cursor_after,cursor_wrapped=_select_existing_chunk(
          existing_nonfinal,limit=max_existing_refresh_rows,after_key=cursor_before
        )
        preserved_existing_nonfinal={
          sid:previous[sid] for sid in existing_nonfinal if sid not in selected_existing
        }
        refresh_mode="CHUNKED_NONFINAL" if max_existing_refresh_rows>0 else "FULL_NONFINAL"

    refresh={**new_refresh,**selected_existing}
    new_count=len(new_refresh)
    refreshed_existing=len(selected_existing)

    effective_cache=cache_root or (state_root/"cache"/"binance_spot_1m")
    provider=BASE.cached_binance_1m_provider(
      effective_cache,api_base=api_base,timeout=request_timeout,sleep_seconds=sleep_seconds
    )
    by_symbol:dict[str,list[dict[str,Any]]]=defaultdict(list)
    for anchor in refresh.values(): by_symbol[str(anchor["symbol"])].append(anchor)

    refreshed_rows:dict[str,dict[str,Any]]={}
    fetch_errors:dict[str,str]={}
    for symbol in sorted(by_symbol):
        anchors=by_symbol[symbol]
        starts=[BASE._parse_dt(a["first_full_bar_at"]) for a in anchors]
        ends=[BASE._parse_dt(a["ready_at"])+timedelta(hours=168) for a in anchors]
        if any(x is None for x in starts) or any(x is None for x in ends):
            fetch_errors[symbol]="INVALID_FETCH_WINDOW"; continue
        start_at=min(starts)  # type: ignore[arg-type]
        end_at=min(evaluated_at,max(ends))  # type: ignore[arg-type]
        if end_at<=start_at:
            fetch_errors[symbol]="INVALID_FETCH_WINDOW"; continue
        try:
            bars=provider(symbol,start_at,end_at)
        except Exception as exc:
            fetch_errors[symbol]=f"{type(exc).__name__}:{exc}"; continue
        for anchor in anchors:
            row=BASE.compute_outcome_row(anchor,bars,evaluated_at=evaluated_at)
            refreshed_rows[str(anchor["signal_id"])]=row

    # Fail closed: a network/data failure must leave the previous published A2
    # dataset untouched. UI can mark the refresh attempt stale from status file.
    if fetch_errors:
        raise RuntimeError("FETCH_ERRORS:"+json.dumps(fetch_errors,sort_keys=True))

    merged={**preserved_final,**preserved_existing_nonfinal,**refreshed_rows}
    missing=set(all_anchors)-set(merged)
    if missing: raise RuntimeError("MISSING_OUTPUT_ROWS:"+",".join(sorted(missing)[:20]))
    dataset=list(merged.values())
    dataset.sort(key=lambda row:(str(row["decision"]["ready_at"]),str(row["identity"]["signal_id"])))

    summary=_summary(dataset,feed=feed,raw_count=len(raw_rows),current_anchor_count=len(current),
                     exclusions=exclusions,fetch_errors={},evaluated_at=evaluated_at)
    summary.update({
      "source_ready_feed":str(ready_feed_path),
      "source_ready_feed_sha256":BASE._sha256_bytes(raw_bytes),
      "source_git_sha":source_git_sha,
      "dataset_sha256":BASE._sha256_json(dataset),
      "bar_cache_root":str(effective_cache),
      "bar_cache_policy":"TAIL_INCREMENTAL_LOCAL_PER_SYMBOL_JSONL_V2",
      "horizon_contract":{
        "FAST":{"capture_horizon":"0-6h","research_objective_pct":"20-50"},
        "MEDIUM":{"capture_horizon":"~1-2d","research_objective_pct":"80-150"},
        "SWING":{"capture_horizon":"<=7d","research_objective_pct":"300-500"},
        "objective_bands_are_hard_gates":False,
      },
      "incremental_refresh":{
        "model":REFRESH_MODEL,"schema_version":REFRESH_SCHEMA_VERSION,
        "previous_dataset_rows":len(previous_rows),
        "preserved_final_7d_rows":len(preserved_final),
        "refreshed_existing_rows":refreshed_existing,
        "new_anchor_rows":new_count,
        "previous_only_anchor_rows":len(previous_only),
        "current_feed_eligible_rows":len(current),
        "union_anchor_rows":len(all_anchors),
        "identity_drift_count":0,
        "refresh_mode":refresh_mode,
        "preserved_existing_nonfinal_rows":len(preserved_existing_nonfinal),
        "existing_nonfinal_candidate_rows":len(existing_nonfinal),
        "selected_refresh_rows":len(refresh),
        "selected_existing_refresh_rows":len(selected_existing),
        "max_existing_refresh_rows":max_existing_refresh_rows,
        "cursor_before":cursor_before,
        "cursor_after":cursor_after,
        "cursor_wrapped":cursor_wrapped,
      }
    })

    state_root.mkdir(parents=True,exist_ok=True)
    BASE._atomic_jsonl(dataset_path,dataset)
    summary["dataset_file_sha256"]=hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    BASE._atomic_json(state_root/"latest_summary.json",summary)
    manifest={
      "model":BASE.MODEL,"schema_version":BASE.SCHEMA_VERSION,
      "refresh_model":REFRESH_MODEL,"refresh_schema_version":REFRESH_SCHEMA_VERSION,
      "generated_at":_iso(evaluated_at),"dataset_path":str(dataset_path),
      "summary_path":str(state_root/"latest_summary.json"),
      "dataset_row_count":len(dataset),"dataset_sha256":summary["dataset_sha256"],
      "dataset_file_sha256":summary["dataset_file_sha256"],
      "source_ready_feed_sha256":summary["source_ready_feed_sha256"],
      "source_git_sha":source_git_sha,**BASE.MUTATION_CONTRACT,
    }
    BASE._atomic_json(state_root/"manifest.json",manifest)
    if not new_anchors_only:
        cursor_payload={
          "model":CURSOR_MODEL,"schema_version":CURSOR_SCHEMA_VERSION,
          "updated_at":_iso(evaluated_at),"after_key":cursor_after,
          "candidate_rows":len(existing_nonfinal),
          "selected_existing_rows":len(selected_existing),
          "max_existing_refresh_rows":max_existing_refresh_rows,
          "wrapped":cursor_wrapped,"source_git_sha":source_git_sha,
        }
        BASE._atomic_json(cursor_path,cursor_payload)
    return summary

class _RefreshTimeout(Exception): pass
def _alarm(_signum,_frame): raise _RefreshTimeout("REFRESH_RUNTIME_TIMEOUT")

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--ready-feed",type=Path,default=DEFAULT_READY_FEED)
    p.add_argument("--state-root",type=Path,default=DEFAULT_STATE_ROOT)
    p.add_argument("--cache-root",type=Path,default=None)
    p.add_argument("--source-git-sha",default=None)
    p.add_argument("--api-base",default="https://api.binance.com")
    p.add_argument("--request-timeout",type=float,default=15.0)
    p.add_argument("--sleep-seconds",type=float,default=0.05)
    p.add_argument("--runtime-max-sec",type=int,default=840)
    p.add_argument("--min-free-gib",type=float,default=120.0)
    p.add_argument("--nice",type=int,default=10)
    p.add_argument(
        "--max-existing-refresh-rows",type=int,
        default=DEFAULT_MAX_EXISTING_REFRESH_ROWS,
        help=(
            "Maximum existing non-final A2 rows matured per scheduled cycle. "
            "0 means refresh all existing non-final rows. New anchors are always included."
        ),
    )
    p.add_argument(
        "--new-anchors-only",
        action="store_true",
        help=(
            "Bounded research fast-path: preserve all existing A2 rows and "
            "fetch/append only current READY anchors not yet present in A2. "
            "The scheduled default remains full non-final refresh."
        ),
    )
    args=p.parse_args()

    args.state_root.mkdir(parents=True,exist_ok=True)
    lock_path=args.state_root/"incremental_refresh.lock"
    status_path=args.state_root/"last_refresh_attempt.json"
    lock_handle=lock_path.open("a+")
    try:
        fcntl.flock(lock_handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        status={"model":REFRESH_MODEL,"status":"SKIP_LOCKED","at":_iso(datetime.now(UTC)),
                "decision_authority":"NONE"}
        BASE._atomic_json(status_path,status)
        print(json.dumps(status,sort_keys=True)); return 0

    disk_target=args.state_root if args.state_root.exists() else args.state_root.parent
    free=shutil.disk_usage(disk_target).free
    required=int(args.min_free_gib*(1024**3))
    if free<required:
        status={"model":REFRESH_MODEL,"status":"SKIP_DISK_GUARD","at":_iso(datetime.now(UTC)),
                "free_bytes":free,"required_free_bytes":required,"decision_authority":"NONE"}
        BASE._atomic_json(status_path,status)
        print(json.dumps(status,sort_keys=True)); return 0

    if args.nice>0:
        try: os.nice(args.nice)
        except OSError: pass

    if args.runtime_max_sec>0:
        signal.signal(signal.SIGALRM,_alarm); signal.alarm(args.runtime_max_sec)
    started=datetime.now(UTC)
    try:
        summary=run_incremental(
          ready_feed_path=args.ready_feed,state_root=args.state_root,evaluated_at=datetime.now(UTC),
          source_git_sha=args.source_git_sha,api_base=args.api_base,
          request_timeout=args.request_timeout,sleep_seconds=max(0.0,args.sleep_seconds),
          cache_root=args.cache_root,new_anchors_only=args.new_anchors_only,
          max_existing_refresh_rows=max(0,args.max_existing_refresh_rows),
        )
        status={"model":REFRESH_MODEL,"status":"PASS","started_at":_iso(started),
                "finished_at":_iso(datetime.now(UTC)),
                "dataset_row_count":summary["dataset_row_count"],
                "dataset_sha256":summary["dataset_sha256"],
                "incremental_refresh":summary["incremental_refresh"],
                "refresh_mode":summary["incremental_refresh"].get("refresh_mode"),
                "decision_authority":"NONE"}
        BASE._atomic_json(status_path,status)
        print(json.dumps(status,sort_keys=True))
        return 0
    except Exception as exc:
        status={"model":REFRESH_MODEL,"status":"STALE_ERROR","started_at":_iso(started),
                "finished_at":_iso(datetime.now(UTC)),
                "error":f"{type(exc).__name__}:{exc}"[:2000],
                "dataset_preserved":True,"decision_authority":"NONE"}
        BASE._atomic_json(status_path,status)
        print(json.dumps(status,sort_keys=True),file=sys.stderr)
        return 2
    finally:
        if args.runtime_max_sec>0: signal.alarm(0)
        fcntl.flock(lock_handle.fileno(),fcntl.LOCK_UN)
        lock_handle.close()

if __name__=="__main__":
    raise SystemExit(main())
