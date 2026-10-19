from __future__ import annotations
import concurrent.futures,json,hashlib,time,sys
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from research.bs_real_market_structure_t0_replay_r1 import replay_ready_at_t0

ROOT=Path(__file__).resolve().parents[1]
REG=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/latest.json")
MANIFEST=ROOT/"research/fixtures/bs_s9_preregistered_holdout_20261019.json"
S8_IDS=[
 "BSP-47384c0a662558797f5c88c8",
 "BSP-d300b5f8c744c2858d2b5b99",
 "BSP-a5d12c5d728e2790c3c5620d",
 "BSP-a8463610be2db89b46e48f7b",
]
# S9 registry digest is from the original outcome-blind freeze, not future-price packet.
# Only run from an isolated research Git checkout; production root is never written.
manifest=json.loads(MANIFEST.read_text())
registry=json.loads(REG.read_text())
all_ids=S8_IDS + [r["signal_id"] for r in manifest["signals"]]
records={r["signal_id"]:r for r in registry["ready_registry"] if r.get("signal_id") in all_ids}
assert len(records)==len(all_ids) and len(all_ids)==34
BASE="https://data-api.binance.vision/api/v3/klines"
def fetch(symbol,tf,ready):
    cutoff=int(pd.Timestamp(ready).timestamp()*1000)
    # Always request oldest 1000 closed bars prior to the signal, never outcome.
    u=BASE+"?"+urlencode({"symbol":symbol,"interval":tf,"endTime":cutoff,"limit":1000})
    last=None
    for attempt in range(3):
        try:
            with urlopen(Request(u,headers={"User-Agent":"BS-T0-Only-S6-ResearchReplay/1.0"}),timeout=12) as rs:
                data=json.load(rs)
            if not isinstance(data,list):raise ValueError("KLINE_LIST_EXPECTED")
            return data
        except Exception as err:
            last=err
            time.sleep(.5*(attempt+1))
    raise RuntimeError(str(last)[:130])
def run(signal):
    r=records[signal]
    try:
        raw15=fetch(r["symbol"],"15m",r["ready_at"])
        raw5=fetch(r["symbol"],"5m",r["ready_at"])
        out=replay_ready_at_t0(r,raw15,raw5)
        out["public_source"]="BINANCE_SPOT_GET_API_V3_KLINES"
        out["15m_raw_kline_sha256"]=hashlib.sha256(json.dumps(raw15,separators=(",",":")).encode()).hexdigest()
        out["5m_raw_kline_sha256"]=hashlib.sha256(json.dumps(raw5,separators=(",",":")).encode()).hexdigest()
        return out
    except Exception as exc:
        return {"signal_id":signal,"symbol":r["symbol"],"generation_id":r["generation_id"],
                "ready_at":r["ready_at"],"status":"REPLAY_UNAVAILABLE",
                "reason":str(exc)[:180]}
selected=S8_IDS if len(sys.argv)<2 or sys.argv[1]=="four" else all_ids
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    result=list(pool.map(run,selected))
out=ROOT/"research/fixtures/bs_t0_real_market_structure_replay_r1_20261019.json"
def _compact(row):
    if row.get("status")=="REPLAY_UNAVAILABLE":
        return row
    # Audit digest of raw as-of candles plus explicit geometry components.
    # Preserve decisions, two side anchors and reason; avoid 3x repeated
    # provenance strings making a large, unreviewable Git artifact.
    profiles={}
    for name,z in row["profiles"].items():
        profiles[name]=dict(z) if name=="EXPERIMENTAL_R1_MID_NOT_CALIBRATED" else {
            "regime":z["regime"],"confidence":z["confidence"],
            "geometry_valid":z["geometry_valid"],
        }
    keep={
        k:row[k] for k in (
            "signal_id","symbol","generation_id","opportunity_id","plan_hash",
            "ready_at","original_entry_mode","original_macro_label",
            "closed_15m_count","closed_5m_count","last_15m_closed_at",
            "last_5m_closed_at","hhll_accepted_points","hhll_tie_semantics",
            "hhll_parity_status","profile_consensus","bs_active_zone_source_status",
            "s7_bos_choch_event_status","s4_early_parent_source_status",
            "canonical_entry_requalification","15m_raw_kline_sha256",
            "5m_raw_kline_sha256"
        )
    }
    keep["profiles"]=profiles
    keep["s7_location"]=row["s7_location"]
    return keep

if len(result)==34:
    result=[_compact(z) for z in result]
    obj={"model":"BS_STRUCTURE_T0_REAL_MARKET_REPLAY_R1",
         "stage":"S6_TO_S9_RETROACTIVE_INTEGRATION_GAP_REPAIR",
         "authority":"RESEARCH_ONLY",
         "source":"BINANCE_SPOT_PUBLIC_ASOF_ONLY",
         "no_post_ready_outcomes_read":True,
         "s9_preregistered_cohort_sha256":hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
         "s9_original_preoutcome_commit":"b2eed30338e46322aa1798a41ecff07c32d5a8a8",
         "cohort_description":"4 frozen S8 cases plus all 30 exact S9 original signal IDs",
         "excluded_downstream":"NO_S8_S9_FIRST_HIT_OUTCOMES_USED_FOR_REGIME_OR_LOCATION",
         "profiles_not_calibrated":True,
         "rows":result}
    full_rows=obj.pop("rows")
    pieces=[]
    for idx,(first,last) in enumerate(((0,17),(17,34)),start=1):
        filename=f"bs_t0_real_market_structure_replay_r1_part{idx}_20261019.json"
        payload={"model":obj["model"],"part_index":idx,"rows":full_rows[first:last]}
        encoded=(json.dumps(payload,indent=2,ensure_ascii=False,default=str)+"\n").encode()
        (out.parent/filename).write_bytes(encoded)
        pieces.append({"file":filename,"row_count":last-first,
                       "sha256":hashlib.sha256(encoded).hexdigest()})
    obj["part_files"]=pieces
    obj["total_rows"]=len(full_rows)
    out.write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=str)+"\n")
counts=Counter(x.get("status","REPLAYED") for x in result)
rcounts=Counter(x.get("profiles",{}).get("EXPERIMENTAL_R1_MID_NOT_CALIBRATED",{}).get("regime","ERROR") for x in result)
lcounts=Counter((x.get("s7_location") or {}).get("state","UNAVAILABLE") for x in result)
print("TOTAL",len(result),"REPLAY",dict(counts),"MID_GEOMETRY",dict(rcounts),"BS_S7_LOCATION",dict(lcounts),flush=True)
for x in result:
 print(x["symbol"],x.get("status","OK"),x.get("profiles",{}).get("EXPERIMENTAL_R1_MID_NOT_CALIBRATED",{}).get("regime",""),(x.get("s7_location") or {}).get("state","UNAVAILABLE"),x.get("reason",""),flush=True)
if out.exists():
 print("RECEIPT",out,"SHA256",hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
