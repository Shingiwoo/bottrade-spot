#!/usr/bin/env python3
"""Publishes reviewed offline W43/W44 preview; NEVER fetches market data."""
from __future__ import annotations
import argparse,json,os
from datetime import UTC,datetime
from pathlib import Path
from spot_v4_web.macro_weekend_update_v1 import MODEL,ROOT,NONE,_hash,read

def publish(root:Path,reviewed:Path,*,now:datetime)->dict:
    if now.tzinfo is None or now.utcoffset() is None:raise ValueError("TZ_REQUIRED")
    blob=json.loads(reviewed.read_text())
    if blob.get("schema")!=MODEL or any(blob.get(k)!=v for k,v in NONE.items()):raise ValueError("INVALID_REVIEWED_PACKET")
    if blob.get("canonical_m1_mutated") is not False or blob.get("m7_revision_published") is not False:raise ValueError("AUTHORITY_GATE")
    if blob.get("week_review")!="2026-10-19/2026-10-25" or blob.get("next_week_preview")!="2026-10-26/2026-11-01":raise ValueError("WEEK_GATE")
    if blob.get("btc_snapshot",{}).get("source")!="BINANCE_FIRST_PARTY_SPOT_PLUGIN_READ_ONLY":raise ValueError("PRICE_SOURCE_GATE")
    stamp=now.astimezone(UTC).isoformat()
    blob["btc_snapshot"]["observation_not_after_utc"]=stamp
    blob["created_at_utc"]=stamp
    blob["content_hash"]=_hash(blob)
    dest=root/ROOT
    if dest.is_symlink():raise ValueError("UNSAFE_ROOT")
    (dest/"evidence").mkdir(parents=True,exist_ok=True)
    file=dest/"evidence"/(blob["content_hash"]+".json")
    if not file.exists():
        with file.open("x",encoding="utf8") as handle:
            json.dump(blob,handle,sort_keys=True,ensure_ascii=False)
            handle.write("\n");handle.flush();os.fsync(handle.fileno())
    assert json.loads(file.read_text())==blob
    ptr={"schema":"SPOT_V4_WEEKEND_MACRO_LATEST_V1","evidence_hash":blob["content_hash"],**NONE}
    temp=dest/("latest.json."+str(os.getpid())+".tmp")
    with temp.open("x",encoding="utf8") as handle:
        json.dump(ptr,handle,sort_keys=True);handle.write("\n");handle.flush();os.fsync(handle.fileno())
    os.replace(temp,dest/"latest.json")
    result=read(root,now=now)
    if result["status"]!="AVAILABLE":raise ValueError("READ_AFTER_WRITE_FAILED")
    return {"status":"PUBLISHED","evidence_hash":blob["content_hash"],"week_review":blob["week_review"],
            "w44_preview":True,"decision_authority":"NONE"}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--research-root",type=Path,default=Path("/home/coin_screener_v4_0_0_rc1_1/research"))
    ap.add_argument("--reviewed-json",type=Path,required=True)
    args=ap.parse_args()
    print(json.dumps(publish(args.research_root,args.reviewed_json,now=datetime.now(UTC)),sort_keys=True))

if __name__=="__main__":main()
