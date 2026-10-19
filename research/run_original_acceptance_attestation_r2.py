from __future__ import annotations
import concurrent.futures, hashlib, json, sys, time
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from research.bs_original_acceptance_attestation_r2 import audit_original_acceptance
from research.bs_real_market_structure_t0_replay_r1 import load_split_receipt

REG=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/latest.json")
REFERENCE=ROOT/"research/fixtures/bs_t0_real_market_structure_replay_r1_20261019.json"
OUTPUT=ROOT/"research/fixtures/bs_original_acceptance_attestation_r2_20261019.json"
idx=load_split_receipt(REFERENCE)
ids=[r["signal_id"] for r in idx["rows"]]
source=json.loads(REG.read_text())
registrations={r["signal_id"]:r for r in source["ready_registry"] if r.get("signal_id") in ids}
if len(registrations)!=34:
    raise RuntimeError("READ_ONLY_REGISTRY_NO_LONGER_MATCHES_FROZEN_34")
def public(symbol,tf,ready):
    from datetime import datetime
    at=int(datetime.fromisoformat(ready.replace("Z","+00:00")).timestamp()*1000)
    url="https://data-api.binance.vision/api/v3/klines?"+urlencode({
        "symbol":symbol,"interval":tf,"endTime":at,"limit":1000
    })
    last=None
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":"BS-R2-Original-Producer-AsOf/1.0"}),timeout=11) as handle:
                bars=json.load(handle)
            if not isinstance(bars,list):raise ValueError("PUBLIC_KLINE_LIST_REQUIRED")
            return bars
        except Exception as exc:
            last=exc
            time.sleep(.5*(attempt+1))
    raise RuntimeError(str(last)[:150])
def run(signal):
    r=registrations[signal]
    try:
        b15=public(r["symbol"],"15m",r["ready_at"])
        b5=public(r["symbol"],"5m",r["ready_at"])
        result=audit_original_acceptance(r,b15,b5)
        result["public_15m_raw_sha256"]=hashlib.sha256(json.dumps(b15,separators=(",",":")).encode()).hexdigest()
        result["public_5m_raw_sha256"]=hashlib.sha256(json.dumps(b5,separators=(",",":")).encode()).hexdigest()
        return result
    except Exception as exc:
        return {
            "symbol":r["symbol"],"signal_id":signal,
            "generation_id":r["generation_id"],"ready_at":r["ready_at"],
            "status":"SOURCE_ATTESTATION_UNAVAILABLE","reason":str(exc)[:180],
        }
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    result=list(pool.map(run,ids))
counts=Counter(z.get("original_acceptance_state","UNAVAILABLE") for z in result)
touches=Counter((z.get("last_touch_closed_candle_check") or {}).get("status","UNAVAILABLE") for z in result)
out={
    "model":"BS_R2_ORIGINAL_PRODUCER_ACCEPTANCE_ASOF_AUDIT_V1",
    "authority":"RESEARCH_ONLY",
    "original_registry_sha256":hashlib.sha256(REG.read_bytes()).hexdigest(),
    "source_frozen_r1_34_ids_sha256":hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
    "cohort":34,
    "no_forward_outcome_data_loaded":True,
    "trade_authority":"NONE",
    "counts_by_original_source_state":dict(counts),
    "counts_by_candle_touch_corroboration":dict(touches),
    "rows":result,
}
part_files=[]
full=out.pop("rows")
for i,(first,last) in enumerate(((0,17),(17,34)),1):
    filename=f"bs_original_acceptance_attestation_r2_part{i}_20261019.json"
    data=(json.dumps({"model":out["model"],"part_index":i,"rows":full[first:last]},
                     indent=2,ensure_ascii=False)+"\n").encode()
    (OUTPUT.parent/filename).write_bytes(data)
    part_files.append({"file":filename,"row_count":last-first,"sha256":hashlib.sha256(data).hexdigest()})
out["part_files"]=part_files
OUTPUT.write_text(json.dumps(out,indent=2,ensure_ascii=False)+"\n")
print("AUDITED",len(result),"ORIGINAL_STATE",dict(counts),"TOUCH",dict(touches),flush=True)
for r in result:
    print(r["symbol"],r.get("original_acceptance_state","UNAVAILABLE"),
          (r.get("last_touch_closed_candle_check") or {}).get("status",""),
          r.get("reason",""),flush=True)
print("RECEIPT_BYTES",OUTPUT.stat().st_size,"SHA",hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),flush=True)
