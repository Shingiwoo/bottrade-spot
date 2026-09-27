#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping

MODEL="SPOT_V4_H5_LOOKAHEAD_AUDIT_CLOSEOUT_V1"
SCHEMA_VERSION="1.1.0"
PHASE_A="PHASE_A_TOP10"
PHASE_B="PHASE_B_TOTAL40"
SUPPORTED_PHASES={PHASE_A,PHASE_B}
REQUIRED_COMBOS={
    ("FAST","BREAKOUT","FAST_EXPLOSIVE"),
    ("FAST","BREAKOUT","SWING_EXPANSION"),
    ("FAST","PULLBACK","PULLBACK_EXPANSION"),
    ("MEDIUM","BREAKOUT","SWING_EXPANSION"),
    ("MEDIUM","PULLBACK","PULLBACK_EXPANSION"),
    ("SWING","MOMENTUM","SWING_EXPANSION"),
}
REQUIRED_YEARS={2024,2025,2026}

def canonical(v:Any)->str:
    return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str)

def sha_file(p:Path)->str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def atomic_json(p:Path,v:Mapping[str,Any])->None:
    p.parent.mkdir(parents=True,exist_ok=True)
    t=p.with_suffix(p.suffix+".tmp")
    t.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    os.replace(t,p)

def _combos_from_h4_anchors(path:Path)->set[tuple[Any,Any,Any]]:
    rows=[json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    combos=set()
    for row in rows:
        ev=row.get("lane_strategy_profile_research") or {}
        combos.add((ev.get("lane"),ev.get("strategy_id"),ev.get("profile_id")))
    return combos


def closeout(
    audits:list[Path],
    output:Path,
    *,
    phase:str=PHASE_A,
    h4_anchors:Path|None=None,
)->dict[str,Any]:
    if not audits:
        raise ValueError("H5_NO_AUDITS")
    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"H5_CLOSEOUT_PHASE_UNSUPPORTED:{phase}")
    if phase==PHASE_A:
        required_combos=set(REQUIRED_COMBOS)
    else:
        if h4_anchors is None or not h4_anchors.is_file():
            raise FileNotFoundError("H5_PHASE_B_H4_ANCHORS_REQUIRED")
        required_combos=_combos_from_h4_anchors(h4_anchors)
        if not required_combos:
            raise ValueError("H5_PHASE_B_REQUIRED_COMBOS_EMPTY")
    rows=[]
    combos=set()
    years=set()
    lane_counts=Counter()
    strategy_counts=Counter()
    profile_counts=Counter()
    decision_mismatches=anchor_mismatches=stage_mismatches=future_rows=0
    failures=[]
    for path in audits:
        m=json.loads(path.read_text(encoding="utf-8"))
        if m.get("model")!="SPOT_V4_H5_LOOKAHEAD_AUDIT_V1":
            failures.append(f"MODEL_MISMATCH:{path}")
        if m.get("status")!="LOOKAHEAD_PASS":
            failures.append(f"NOT_PASS:{path}")
        if m.get("h3_source_phase")!=phase:
            failures.append(f"PHASE_MISMATCH:{path}")
        decision_mismatches += int((m.get("decision_comparison") or {}).get("mismatch_count") or 0)
        anchor_mismatches += int((m.get("anchor_comparison") or {}).get("mismatch_count") or 0)
        stage_mismatches += int(m.get("stage_mismatch_count") or 0)
        future_rows += int((m.get("physical_data") or {}).get("future_row_violations") or 0)
        if m.get("expected_anchor_match") is False:
            failures.append(f"EXPECTED_ANCHOR_MISSING:{path}")
        target_ms=int(m["target_ms"])
        year=datetime.fromtimestamp(target_ms/1000,tz=UTC).year
        years.add(year)
        for sr in m.get("stage_results") or []:
            stages=sr.get("stages") or {}
            ev=None
            # strategy/profile are contained in the audited stage value only by hash,
            # so read them from the logical anchor artifact next to the audit.
            logical_path=path.parent/"logical"/"historical_causal_anchors.jsonl"
            logical_rows=[json.loads(x) for x in logical_path.read_text(encoding="utf-8").splitlines() if x.strip()]
            for a in logical_rows:
                ident=a.get("identity") or {}
                if ident.get("opportunity_id")==sr.get("opportunity_id") and ident.get("generation_id")==sr.get("generation_id"):
                    ev=a.get("lane_strategy_profile_research") or {}
                    break
            if ev:
                combo=(ev.get("lane"),ev.get("strategy_id"),ev.get("profile_id"))
                combos.add(combo)
                lane_counts[str(combo[0])]+=1
                strategy_counts[str(combo[1])]+=1
                profile_counts[str(combo[2])]+=1
        rows.append({
            "audit_path":str(path),
            "audit_sha256":sha_file(path),
            "target_ms":target_ms,
            "year":year,
            "status":m.get("status"),
            "decision_rows":(m.get("decision_comparison") or {}).get("logical_count"),
            "anchor_rows":(m.get("anchor_comparison") or {}).get("logical_count"),
            "decision_mismatches":(m.get("decision_comparison") or {}).get("mismatch_count"),
            "anchor_mismatches":(m.get("anchor_comparison") or {}).get("mismatch_count"),
            "stage_mismatches":m.get("stage_mismatch_count"),
            "physical_future_rows":(m.get("physical_data") or {}).get("future_row_violations"),
        })
    missing_combos=sorted(required_combos-combos)
    missing_years=sorted(REQUIRED_YEARS-years)
    if decision_mismatches: failures.append("DECISION_MISMATCH")
    if anchor_mismatches: failures.append("ANCHOR_MISMATCH")
    if stage_mismatches: failures.append("STAGE_MISMATCH")
    if future_rows: failures.append("PHYSICAL_FUTURE_ROWS")
    if missing_combos: failures.append("OBSERVED_COMBO_COVERAGE_INCOMPLETE")
    if missing_years: failures.append("YEAR_COVERAGE_INCOMPLETE")
    result={
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "status":(
            "LOOKAHEAD_PASS_PHASE_A" if phase==PHASE_A else "LOOKAHEAD_PASS_PHASE_B"
        ) if not failures else "LOOKAHEAD_FAIL",
        "phase":phase,
        "audit_scope":"STRATIFIED_ALL_OBSERVED_LANE_STRATEGY_PROFILE_COMBOS_PLUS_2024_2026_YEAR_COVERAGE",
        "exhaustive_anchor_by_anchor":False,
        "audit_count":len(rows),
        "audits":rows,
        "decision_mismatches":decision_mismatches,
        "anchor_mismatches":anchor_mismatches,
        "stage_mismatches":stage_mismatches,
        "physical_future_row_violations":future_rows,
        "covered_combos":[list(x) for x in sorted(combos)],
        "required_combos":[list(x) for x in sorted(required_combos)],
        "missing_combos":[list(x) for x in missing_combos],
        "covered_years":sorted(years),
        "required_years":sorted(REQUIRED_YEARS),
        "missing_years":missing_years,
        "lane_counts":dict(sorted(lane_counts.items())),
        "strategy_counts":dict(sorted(strategy_counts.items())),
        "profile_counts":dict(sorted(profile_counts.items())),
        "fail_reasons":failures,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
        "h6_gate":"READY_TO_START" if not failures else "BLOCKED",
        "h6_started":False,
        "h4_anchor_source":str(h4_anchors) if h4_anchors is not None else None,
    }
    atomic_json(output,result)
    return result

def main()->int:
    p=argparse.ArgumentParser()
    p.add_argument("--audit",action="append",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--phase",choices=sorted(SUPPORTED_PHASES),default=PHASE_A)
    p.add_argument("--h4-anchors")
    a=p.parse_args()
    r=closeout(
        [Path(x) for x in a.audit],
        Path(a.output),
        phase=a.phase,
        h4_anchors=Path(a.h4_anchors) if a.h4_anchors else None,
    )
    print(json.dumps(r,indent=2,sort_keys=True))
    return 0 if str(r["status"]).startswith("LOOKAHEAD_PASS_") else 2

if __name__=="__main__":
    raise SystemExit(main())
