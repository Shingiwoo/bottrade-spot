from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from typing import Any, Mapping

import pandas as pd

from research import mtf_structure_entry_abcd_replay_v1 as base
from research import mtf_quality_timing_telemetry_v1 as telemetry
from research import spot_v4_timing_advisor_v1 as v1
from research.mtf_parent_structure_v1 import infer_parent_structure
from research.tv_trendline_snr_reference_v1 import (
    compare_reference_with_bs_snr,
    snr_swing_hilo20_reference,
)

MODEL = "SPOT_V4_TIMING_ADVISOR_V2_STABLE_PLAN"
SALT = "TIMING_ADVISOR_V2_STABLE_PLAN|"
OLD_EXCLUDED = tuple(sorted(set(telemetry.LEGACY) | set(telemetry._plan_symbols(
    json.load(open("research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json"))
)[:12]) | set(v1.FROZEN_HOLDOUT)))
FROZEN_HOLDOUT = (
    "BERAUSDT","BATUSDT","IDUSDT","AXLUSDT","ZAMAUSDT","SYNUSDT",
    "1INCHUSDT","AUSDT","AAOIBUSDT","AEVOUSDT","DOTUSDT","QKCUSDT",
)

SAFETY = {
    **base.SAFETY,
    "timing_advisor_only": True,
    "entry_gate_authority": False,
    "ready_authority": False,
    "quality_ranking_authority": False,
    "candidate_drop_authority": False,
    "frozen_geometry_replacement": False,
}


def _support_index(frames: Mapping[str,pd.DataFrame], cutoff: Any, entry: float, snr: Mapping[str,Any]):
    parent=infer_parent_structure(
        frames["1h"],frames["15m"],frames["5m"],decision_cutoff=cutoff,
        parent_tf="1h",child_tf="15m",micro_tf="5m")
    trend=base._trendline_health(frames["15m"],frames["5m"],cutoff)
    tv=snr_swing_hilo20_reference(frames["15m"],decision_cutoff=cutoff)
    comp=compare_reference_with_bs_snr(tv,snr,entry_reference=entry) if tv.get("available") else None
    room=None
    if comp:
        room=(((comp.get("distance_reference_delta") or {}).get("resistance") or {}).get("reference_distance_pct"))
    parts={
      "parent_early_validated":1 if str(parent.get("state","")).endswith("_EARLY_VALIDATED") else 0,
      "trendline_positive":1 if trend.get("positive_line_evidence") else 0,
      "trendline_unresolved_lower_break":-1 if trend.get("adverse_unresolved_lower_break") else 0,
      "tv_snr_reference_room_ge_4pct":1 if room is not None and float(room)>=4.0 else 0,
    }
    return {
      "timing_support_index":sum(parts.values()),"parts":parts,
      "parent_state":parent.get("state"),
      "trendline_positive":bool(trend.get("positive_line_evidence")),
      "trendline_adverse":bool(trend.get("adverse_unresolved_lower_break")),
      "tv_snr_reference_room_pct":room,
      "meaning":"TIMING_SUPPORT_ONLY_NOT_QUALITY_SCORE"
    }


def _snapshot(item, frames, cutoff):
    sliced={tf:base._slice(df,cutoff) for tf,df in frames.items()}
    entry=base._latest_close(sliced["5m"])
    if entry is None or entry<=0:
        return None
    plan,snr,anti=base._causal_plan(item.symbol,sliced,entry=entry,strategy=item.strategy)
    valid=bool(
      plan.get("complete") and not plan.get("plan_blockers")
      and snr.get("room_gate_pass",True)
      and not anti.get("blocked",False))
    targets=plan.get("targets") or []
    tp1=base._f((targets[0] or {}).get("price")) if targets else None
    stop=base._f(plan.get("invalid_below"))
    if not valid or stop is None or tp1 is None or not (0<stop<entry<tp1):
        return None
    evidence=plan.get("support_resistance_evidence") or {}
    nearest=evidence.get("nearest_support") or {}
    fp=(
      item.strategy,item.lane,
      nearest.get("zone_id"),
      plan.get("invalid_source"),
      plan.get("support_tier"),
      (targets[0] or {}).get("source"),
    )
    zone=plan.get("entry_zone") or []
    if len(zone)!=2:
        return None
    return {
      "cutoff":base._iso(cutoff),"entry":entry,"plan":plan,"snr":snr,"anti":anti,
      "fingerprint":fp,
      "geometry":{"entry_zone":[float(zone[0]),float(zone[1])],"invalid_below":stop,"tp1":tp1}
    }


def _baseline_outcome(item,frames):
    return base._outcome(frames["5m"],entry_at=item.baseline_decision_at,
                         entry_price=item.baseline_entry,tp1=item.baseline_tp1,
                         stop=item.baseline_invalid)


def _advise(item,frames):
    prev_fp=None
    streak=0
    frozen=None
    stable_found=False

    for cutoff in base._candidate_cutoffs(frames["5m"],item.decision_anchor_at,item.baseline_decision_at):
        snap=_snapshot(item,frames,cutoff)
        if snap is None:
            prev_fp=None; streak=0; frozen=None
            continue

        fp=snap["fingerprint"]
        if frozen is None:
            if fp==prev_fp:
                streak+=1
            else:
                prev_fp=fp; streak=1
            if streak>=2:
                frozen={"fingerprint":fp,"geometry":dict(snap["geometry"]),"stabilized_at":snap["cutoff"]}
                stable_found=True
            else:
                continue
        else:
            if fp!=frozen["fingerprint"]:
                frozen=None
                prev_fp=fp
                streak=1
                continue

        price=snap["entry"]
        lo,hi=frozen["geometry"]["entry_zone"]
        stop=frozen["geometry"]["invalid_below"]
        tp1=frozen["geometry"]["tp1"]
        if not (lo<=price<=hi and 0<stop<price<tp1):
            continue

        sliced={tf:base._slice(df,cutoff) for tf,df in frames.items()}
        support=_support_index(sliced,cutoff,price,snap["snr"])
        if support["timing_support_index"]<1:
            continue

        adv=base._outcome(frames["5m"],entry_at=cutoff,entry_price=price,tp1=tp1,stop=stop)
        return {
          "symbol":item.symbol,"cluster_id":item.cluster_id,
          "advisor_status":"EARLIER_WINDOW_ADVISED" if base._ts(cutoff)<base._ts(item.baseline_decision_at) else "FALLBACK_CANONICAL_PLAN",
          "stable_plan_found":True,
          "candidate_preserved":True,
          "baseline_decision_at":item.baseline_decision_at,
          "advisory_entry_at":base._iso(cutoff),
          "lead_minutes_vs_baseline":round((base._ts(item.baseline_decision_at)-base._ts(cutoff)).total_seconds()/60,3),
          "baseline_entry":item.baseline_entry,
          "advisory_entry":round(price,12),
          "entry_price_improvement_pct":round((item.baseline_entry/price-1)*100,6),
          "frozen_plan":{"stabilized_at":frozen["stabilized_at"],"fingerprint":list(frozen["fingerprint"]),**frozen["geometry"]},
          "timing_support":support,
          "baseline_outcome":_baseline_outcome(item,frames),
          "advisory_outcome":adv,
        }

    baseout=_baseline_outcome(item,frames)
    return {
      "symbol":item.symbol,"cluster_id":item.cluster_id,
      "advisor_status":"FALLBACK_CANONICAL_PLAN",
      "stable_plan_found":stable_found,
      "candidate_preserved":True,
      "baseline_decision_at":item.baseline_decision_at,
      "advisory_entry_at":item.baseline_decision_at,
      "lead_minutes_vs_baseline":0.0,
      "baseline_entry":item.baseline_entry,
      "advisory_entry":item.baseline_entry,
      "entry_price_improvement_pct":0.0,
      "frozen_plan":frozen,
      "timing_support":None,
      "baseline_outcome":baseout,
      "advisory_outcome":baseout,
    }


def _eligible_symbols(dataset):
    seen=set(OLD_EXCLUDED)
    syms=[s for s in telemetry._plan_symbols(dataset) if s not in seen]
    return sorted(syms,key=lambda s:sha256((SALT+s).encode()).hexdigest())


def _summary(rows):
    if not rows:return {"n":0}
    early=[r for r in rows if r["advisor_status"]=="EARLIER_WINDOW_ADVISED"]
    def pct(which,key):
        return round(100*sum(bool(r[which].get(key)) for r in rows)/len(rows),6)
    def med(which,key):
        vals=[float(r[which][key]) for r in rows if r[which].get(key) is not None]
        return round(median(vals),6) if vals else None
    return {
      "n":len(rows),
      "candidate_recall_pct":100.0,
      "stable_plan_found_pct":round(100*sum(bool(r["stable_plan_found"]) for r in rows)/len(rows),6),
      "earlier_advisory_count":len(early),
      "fallback_count":len(rows)-len(early),
      "early_only_median_lead_minutes":round(median([r["lead_minutes_vs_baseline"] for r in early]),6) if early else None,
      "early_only_median_entry_price_improvement_pct":round(median([r["entry_price_improvement_pct"] for r in early]),6) if early else None,
      "baseline":{
        "TP1_first_pct":pct("baseline_outcome","TP1_first"),
        "SL_first_pct":pct("baseline_outcome","SL_first"),
        "plus4_pct":pct("baseline_outcome","hit_plus_4"),
        "plus10_pct":pct("baseline_outcome","hit_plus_10"),
        "median_MFE24_pct":med("baseline_outcome","MFE_24h"),
        "median_MAE24_pct":med("baseline_outcome","MAE_24h"),
      },
      "advisory":{
        "TP1_first_pct":pct("advisory_outcome","TP1_first"),
        "SL_first_pct":pct("advisory_outcome","SL_first"),
        "plus4_pct":pct("advisory_outcome","hit_plus_4"),
        "plus10_pct":pct("advisory_outcome","hit_plus_10"),
        "median_MFE24_pct":med("advisory_outcome","MFE_24h"),
        "median_MAE24_pct":med("advisory_outcome","MAE_24h"),
      },
      "baseline_TP1_to_advisory_SL_regressions":[r["symbol"] for r in rows if r["baseline_outcome"].get("TP1_first") and r["advisory_outcome"].get("SL_first")],
      "early_symbols":[r["symbol"] for r in early],
    }


def _compute(job):
    item,frames,meta=job
    row=_advise(item,frames); row["fetch_meta"]=meta
    return row


def run(dataset_path:Path,output:Path,workers:int=3):
    d=json.loads(dataset_path.read_text())
    selected=_eligible_symbols(d)[:12]
    if tuple(selected)!=FROZEN_HOLDOUT:
        raise RuntimeError(f"holdout mismatch expected={FROZEN_HOLDOUT} actual={tuple(selected)}")
    items=base.select_cohort(d,symbols=FROZEN_HOLDOUT)
    client=base.BinancePublicClient()
    jobs=[]; failures=[]
    for item in items:
        try:
            frames,meta=base._fetch_frames(client,item); jobs.append((item,frames,meta))
        except Exception as exc:
            failures.append({"symbol":item.symbol,"error":f"{type(exc).__name__}: {exc}"})
    wc=max(1,min(int(workers),3))
    if wc==1:
        rows=[_compute(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=wc) as ex:
            rows=list(ex.map(_compute,jobs,chunksize=1))
    payload={"model":MODEL,"schema_version":"1.0.0","safety":SAFETY,
             "holdout_symbols":list(FROZEN_HOLDOUT),"rows":rows,
             "summary":_summary(rows),"fetch_failures":failures,
             "execution":{"fetch":"SEQUENTIAL","compute":"PROCESS_POOL" if wc>1 else "SERIAL","workers":wc}}
    payload["result_sha256"]=base._json_hash({k:v for k,v in payload.items() if k not in {"result_sha256","execution"}})
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n")
    return payload


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--dataset",default="research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json")
    ap.add_argument("--output",required=True)
    ap.add_argument("--workers",type=int,default=3)
    a=ap.parse_args()
    p=run(Path(a.dataset),Path(a.output),a.workers)
    print(json.dumps({"result_sha256":p["result_sha256"],"summary":p["summary"],"failures":p["fetch_failures"]},indent=2))


if __name__=="__main__":
    main()
