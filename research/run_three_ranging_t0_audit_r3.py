from __future__ import annotations

"""R3 standalone reproduce ONLY three 15m ranging forms on frozen 34 IDs."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
import json,sys,time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from research.bs_real_market_structure_t0_replay_r1 import (
    load_split_receipt,asof_frame,PROFILES,
)
from research.bs_three_ranging_t0_audit_r3 import audit_three_ranges_t0
from research.tv_hhll_5x5_pine_state_comparator_v2 import compare_hhll

REG=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/latest.json")
R1=ROOT/"research/fixtures/bs_t0_real_market_structure_replay_r1_20261019.json"
DEST=ROOT/"research/fixtures/bs_three_ranging_t0_audit_r3_20261019.json"
locked=load_split_receipt(R1)
ids=[r["signal_id"] for r in locked["rows"]]
original=json.loads(REG.read_text())
by_id={r["signal_id"]:r for r in original["ready_registry"] if r.get("signal_id") in ids}
if len(by_id)!=34:
    raise RuntimeError("FROZEN_34_SOURCE_IDS_NOT_FOUND")
for frozen in locked["rows"]:
    actual=by_id[frozen["signal_id"]]
    if any(actual.get(k)!=frozen.get(k) for k in (
        "symbol","generation_id","opportunity_id","plan_hash","ready_at"
    )):
        raise RuntimeError("ORIGINAL_IMMUTABLE_READY_PROVENANCE_CHANGED")
def fetch15(record):
    ready=record["ready_at"]
    import datetime
    end_ms=int(datetime.datetime.fromisoformat(ready.replace("Z","+00:00")).timestamp()*1000)
    url="https://data-api.binance.vision/api/v3/klines?"+urlencode({
       "symbol":record["symbol"],"interval":"15m","endTime":end_ms,"limit":1000
    })
    last=None
    for i in range(3):
        try:
            req=Request(url,headers={"User-Agent":"BS-R3-Horizontal-Asc-Desc-Only/1.0"})
            with urlopen(req,timeout=12) as resp:
                bars=json.load(resp)
            if not isinstance(bars,list) or len(bars)<65:
                raise ValueError("INSUFFICIENT_SOURCE_BARS")
            return bars
        except Exception as e:
            last=e;time.sleep(.45*(i+1))
    raise RuntimeError(f"BINANCE_PUBLIC_KLINES_UNAVAILABLE: {type(last).__name__} {str(last)[:90]}")
def task(signal):
    record=by_id[signal]
    try:
        raw=fetch15(record)
        frame=asof_frame(raw,timeframe="15m",
                         decision_cutoff=record["ready_at"],
                         generation_id=record["generation_id"])
        hhll=compare_hhll(frame,decision_cutoff=record["ready_at"])
        pivots=[{
            "kind":p["kind"],"price":p["price"],
            "pivot_time":p["pivot_time"],"available_at":p["available_at"],
            "source_tf":"15m","generation_id":record["generation_id"],
            "source_version":"TV_HHLL_S3_PARTIAL_PINE_PARITY",
            "right_bars":5,"confirmation":"CONFIRMED_5X5",
        } for p in hhll["points"]]
        results=[
          audit_three_ranges_t0(
            symbol=record["symbol"],generation_id=record["generation_id"],
            decision_cutoff=record["ready_at"],closed_15m=frame,
            confirmed_5x5=pivots,profile=prof,
          ) for prof in PROFILES
        ]
        return {
            "symbol":record["symbol"],"signal_id":signal,
            "generation_id":record["generation_id"],
            "plan_hash":record["plan_hash"],"ready_at":record["ready_at"],
            "last_15m_closed_at":frame.iloc[-1]["close_time"].isoformat(),
            "source_raw_15m_sha256":sha256(json.dumps(raw,separators=(",",":")).encode()).hexdigest(),
            "s3_pine_parity":"NOT_TV_EXPORT_CERTIFIED",
            "profiles":{r["profile_id"]:{
                k:r[k] for k in (
                    "classifier_ranging_label","classifier_ranging_status",
                    "verified_range_at_t0","range_observation","range_label_at_t0",
                    "latest_closed_price","position_fraction_of_corridor",
                    "relative_position","upper_at_t0","lower_at_t0","width_at_t0_pct",
                    "last_both_boundaries_known_at","post_boundary_confirmation_closed_bars",
                    "post_confirmation_close_breach_count",
                    "first_post_confirmation_breach_at",
                    "fit_diagnostics",
                )
            } for r in results},
        }
    except Exception as e:
        return {
            "symbol":record["symbol"],"signal_id":signal,
            "generation_id":record["generation_id"],
            "status":"ASOF_15M_REPLAY_UNAVAILABLE","reason":str(e)[:200]
        }
with ThreadPoolExecutor(max_workers=4) as pool:
    data=list(pool.map(task,ids))
profiles={p.profile_id:p for p in PROFILES}
out={
    "model":"BS_R3_THREE_RANGING_T0_CORRIDOR_AUDIT_V1",
    "authority":"RESEARCH_ONLY",
    "scope":["HORIZONTAL_RANGE","ASCENDING_CHANNEL","DESCENDING_CHANNEL"],
    "r1_receipt_sha256":sha256(R1.read_bytes()).hexdigest(),
    "original_registry_snapshot_sha256":sha256(REG.read_bytes()).hexdigest(),
    "no_s8_s9_forward_outcome_read":True,
    "hypothetical_profiles_not_calibrated":True,
    "no_ready_entry_stop_target_changes":True,
    "rows":data,
}
full=out.pop("rows")
parts=[]
for part_index,(first,last) in enumerate(((0,17),(17,34)),start=1):
    filename=f"bs_three_ranging_t0_audit_r3_part{part_index}_20261019.json"
    part={"model":out["model"],"part_index":part_index,"rows":full[first:last]}
    encoded=(json.dumps(part,indent=2,ensure_ascii=False)+"\n").encode()
    (DEST.parent/filename).write_bytes(encoded)
    parts.append({"file":filename,"row_count":last-first,"sha256":sha256(encoded).hexdigest()})
out["part_files"]=parts
out["total_rows"]=34
DEST.write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n")
for name in profiles:
    count=Counter(r.get("profiles",{}).get(name,{}).get("classifier_ranging_label") or "NOT_THREE_RANGE" for r in data)
    states=Counter(r.get("profiles",{}).get(name,{}).get("range_observation","DATA_UNAVAILABLE") for r in data if r.get("profiles",{}).get(name,{}).get("classifier_ranging_label"))
    print("PROFILE",name,"CANDIDATES",dict(count),"RANGE_STATES",dict(states),flush=True)
print("RECEIPT_ROWS",len(data),"UNAVAILABLE",sum(z.get("status")=="ASOF_15M_REPLAY_UNAVAILABLE" for z in data),"SHA256",sha256(DEST.read_bytes()).hexdigest(),flush=True)
for z in data:
    mid=z.get("profiles",{}).get("EXPERIMENTAL_R1_MID_NOT_CALIBRATED")
    if mid and mid["classifier_ranging_label"]:
        print("MID",z["symbol"],mid["classifier_ranging_label"],mid["range_observation"],mid["position_fraction_of_corridor"],
              mid["post_boundary_confirmation_closed_bars"],mid["post_confirmation_close_breach_count"],flush=True)
