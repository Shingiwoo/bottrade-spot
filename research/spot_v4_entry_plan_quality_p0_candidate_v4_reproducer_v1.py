#!/usr/bin/env python3
from __future__ import annotations

"""Recovered exact Candidate V4 generator.

Core functions are recovered verbatim from SentinelX audit line 4724
(2026-09-18T01:38:00Z). The dependency module is recovered verbatim from
audit line 4685. This file only adds deterministic module loading and a CLI;
the Candidate V4 selection/execution logic is unchanged.

RESEARCH ONLY. No READY, Telegram, paper/live execution or BE authority.
"""

import argparse
import importlib.util
import json
from pathlib import Path
from datetime import timedelta

import pandas as pd
from screener_v33 import smc

HERE = Path(__file__).resolve().parent
BASE = HERE / "spot_v4_entry_plan_quality_p0_replay_v1_recovered.py"
spec = importlib.util.spec_from_file_location("p0_recovered", BASE)
if spec is None or spec.loader is None:
    raise RuntimeError("RECOVERED_BASE_IMPORT_FAILED")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

AUDIT_PROVENANCE = {
    "base_source_audit_line": 4685,
    "base_source_timestamp": "2026-09-18T01:03:30+00:00",
    "candidate_v4_audit_line": 4724,
    "candidate_v4_timestamp": "2026-09-18T01:38:00+00:00",
    "logic_recovered_verbatim": True,
    "selection_uses_outcome": False,
}

def latest_low_before(frame, idx, left=2,right=2):
    _, lows=smc.confirmed_pivots(frame.iloc[:idx+1],left=left,right=right)
    return lows[-1] if lows else None

def successor_v4(frame, arm_at, bos, baseline_invalid=None):
    indices=frame.index[frame["close_time"]>=pd.Timestamp(arm_at)].tolist()
    if not indices:
        return {"state":"NO_TRADE","reason":"ARM_CANDLE_MISSING"}
    arm_idx=indices[0]
    events=smc.structure_events(frame,left=2,right=2).get("events") or []
    _, lows2=smc.confirmed_pivots(frame,left=2,right=2)
    highs5,lows5=smc.confirmed_pivots(frame,left=5,right=5)
    max_time=arm_at+timedelta(hours=12)

    # A. Liquidity-resolution path around the frozen execution-invalid zone.
    if baseline_invalid and baseline_invalid>0:
        for low in lows2:
            low_at=m.ts(low.time); conf=m.ts(low.confirmed_at)
            if not low_at or not conf or low_at<=arm_at or conf>max_time:
                continue
            atrrow=frame[frame["close_time"]<=pd.Timestamp(conf)].tail(1)
            if atrrow.empty: continue
            atr=m.fnum(atrrow.iloc[0]["atr14"]) or 0.0
            tol=max(atr*0.20, baseline_invalid*0.001)
            if float(low.price)>baseline_invalid+tol:
                continue
            # Require bullish CHOCH after low confirmation, then bullish BOS.
            choch=None; bos_evt=None
            for e in events:
                et=m.ts(e.get("event_at"))
                if not et or et<=conf or et>max_time: continue
                if e.get("direction")=="BULLISH" and e.get("kind")=="CHOCH":
                    choch=e; break
            if choch:
                ct=m.ts(choch["event_at"])
                for e in events:
                    et=m.ts(e.get("event_at"))
                    if not et or et<=ct or et>max_time: continue
                    if e.get("direction")=="BULLISH" and e.get("kind")=="BOS":
                        bos_evt=e; break
            if not bos_evt:
                continue
            bt=m.ts(bos_evt["event_at"])
            nxt=frame[frame["open_time"]>pd.Timestamp(bt)].head(1)
            if nxt.empty: continue
            entry=float(nxt.iloc[0]["open"])
            atrb=frame[frame["close_time"]<=pd.Timestamp(bt)].tail(1)
            atr=m.fnum(atrb.iloc[0]["atr14"]) if not atrb.empty else None
            if not atr: continue
            stop=float(low.price)-0.20*atr
            rp=m.risk_pct(entry,stop)
            if rp>5.0: continue
            return {"state":"EXECUTABLE","archetype":"SWEEP_CHOCH_BOS",
                    "entry_at":m.ts(nxt.iloc[0]["open_time"]),"entry_price":entry,
                    "stop":stop,"structural_low":float(low.price),"risk_pct":rp,
                    "retrace_ratio":None}

    # B. No-deep-retest continuation: a major 5/5 HL confirmed after arm,
    # then a fresh bullish BOS after that confirmation.
    prev_major_low=None
    for low in lows5:
        lat=m.ts(low.time); conf=m.ts(low.confirmed_at)
        if not lat or not conf: continue
        if lat<=arm_at:
            prev_major_low=float(low.price)
            continue
        if conf>max_time: break
        if prev_major_low is None or float(low.price)<=prev_major_low:
            prev_major_low=float(low.price)
            continue
        # HL must hold above the frozen BOS level, or at least not break invalid zone.
        if float(low.price)<bos*0.995:
            prev_major_low=float(low.price); continue
        if baseline_invalid and float(low.price)<=baseline_invalid:
            prev_major_low=float(low.price); continue
        evt=None
        for e in events:
            et=m.ts(e.get("event_at"))
            if not et or et<=conf or et>max_time: continue
            if e.get("direction")=="BULLISH" and e.get("kind")=="BOS":
                evt=e; break
        if not evt:
            prev_major_low=float(low.price); continue
        bt=m.ts(evt["event_at"])
        nxt=frame[frame["open_time"]>pd.Timestamp(bt)].head(1)
        if nxt.empty: continue
        entry=float(nxt.iloc[0]["open"])
        atrb=frame[frame["close_time"]<=pd.Timestamp(bt)].tail(1)
        atr=m.fnum(atrb.iloc[0]["atr14"]) if not atrb.empty else None
        if not atr: continue
        stop=float(low.price)-0.20*atr
        rp=m.risk_pct(entry,stop)
        if rp>3.5: continue
        return {"state":"EXECUTABLE","archetype":"CONFIRMED_HL_BOS_CONTINUATION",
                "entry_at":m.ts(nxt.iloc[0]["open_time"]),"entry_price":entry,
                "stop":stop,"structural_low":float(low.price),"risk_pct":rp,
                "retrace_ratio":None}
    return {"state":"NO_TRADE","reason":"NO_RESOLVED_EXECUTION_STRUCTURE"}

def replay_v4(signal, client):
    symbol=str(signal.get("symbol") or "").upper()
    decision,fill_at=m.ts(signal.get("decision_at")),m.ts(signal.get("fill_at"))
    fill,target=m.fnum(signal.get("fill_price") or signal.get("entry_reference")),m.tp1_price(signal)
    if not decision or not fill_at or not fill or not target:
        return {"symbol":symbol,"signal_id":signal.get("signal_id"),"integrity":"FAIL","errors":["BASELINE_SOURCE_FIELDS_MISSING"]}
    end=decision+timedelta(hours=24)
    frame=m.prep(client.get_klines_between(symbol,"5m",pd.Timestamp(decision-timedelta(hours=12)),pd.Timestamp(end),limit=1000))
    if frame.empty:
        return {"symbol":symbol,"signal_id":signal.get("signal_id"),"integrity":"FAIL","errors":["KLINE_FRAME_EMPTY"]}
    native=m.internal_bos(signal)
    if native:
        arm_at,bos,event_id=native
    else:
        rc=m.reconstruct_causal_arm(frame,decision)
        if not rc:
            return {"symbol":symbol,"signal_id":signal.get("signal_id"),"integrity":"FAIL","errors":["CAUSAL_ARM_EVENT_MISSING"]}
        arm_at,bos,_=rc; event_id=None
    plan=successor_v4(frame,arm_at,bos,m.fnum(signal.get("invalid_below")))
    scored=m.score(frame,plan,target,end)
    post=frame[(frame["close_time"]>=pd.Timestamp(arm_at))&(frame["close_time"]<=pd.Timestamp(end))]
    old_target=bool(not post.empty and float(post["high"].max())>=target)
    base=m.baseline_outcome(signal)
    closed=False; retained=None
    if base=="STOP_FIRST":
        closed=(scored["successor_outcome"]=="TP1_FIRST") or (scored["successor_outcome"]=="NO_TRADE" and not old_target)
    elif base=="TP1_FIRST":
        retained=scored["successor_outcome"]=="TP1_FIRST"
    return {"integrity":"PASS","symbol":symbol,"signal_id":signal.get("signal_id"),
            "baseline_outcome":base,"old_tp1_reached_after_arm":old_target,
            "successor_state":plan.get("state"),"successor_archetype":plan.get("archetype"),
            "successor_entry_at":m.iso(plan.get("entry_at")),"successor_entry_price":plan.get("entry_price"),
            "successor_invalidation":plan.get("stop"),"successor_risk_pct":plan.get("risk_pct"),
            "successor_reason":plan.get("reason"),"defect_closed":closed,
            "positive_control_retained":retained,**scored}

def run_candidate_v4(*, signal_dir: Path, output: Path, start_at: str, end_at: str):
    original = m.replay_one
    try:
        m.replay_one = replay_v4
        start = m.ts(start_at)
        end = m.ts(end_at)
        if not start or not end or end <= start:
            raise ValueError("INVALID_REPLAY_WINDOW")
        return m.run(signal_dir, output, start, end)
    finally:
        m.replay_one = original


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--signal-dir", type=Path, required=True)
    ap.add_argument("--output-root", type=Path, required=True)
    ap.add_argument("--start-at", required=True)
    ap.add_argument("--end-at", required=True)
    args = ap.parse_args()
    result = run_candidate_v4(
        signal_dir=args.signal_dir,
        output=args.output_root,
        start_at=args.start_at,
        end_at=args.end_at,
    )
    printable = {k: v for k, v in result.items() if k != "rows"}
    printable["recovery_provenance"] = AUDIT_PROVENANCE
    print(json.dumps(printable, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
