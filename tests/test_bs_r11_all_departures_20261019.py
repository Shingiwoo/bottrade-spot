from __future__ import annotations

from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import json

import pytest

from research.bs_r11_all_departure_survivor_audit import (
    MODEL,SAFETY,analyze_all_original_departures,
)
from research.bs_r11_verified_receipt import verify_r11_receipt
from research.bs_r7_base_quality_audit import load_and_verify_r7
from research.bs_entry_sl_support_demand_base_r5 import load_split_r5_receipt
from research.bs_r9_spot_taker_buy_departure import load_verified_r9_receipt
from research.bs_r10_post_departure_retest import load_verified_r10_receipt
from research.bs_closed_base_departure_r6 import (
    closed_spot_ohlcv,_slice_research,HYPOTHESES,
)

ROOT=Path(__file__).resolve().parents[1]
F=ROOT/"research/fixtures"
R7=F/"bs_r7_original34_base_departure_index_20261019.json"
R8=F/"bs_r8_nonready_fast_wait_base_index_20261019.json"
R9=F/"bs_r9_source_matched_taker_flow_index_20261019.json"
R10=F/"bs_r10_post_departure_retest_index_20261019.json"
R11=F/"bs_r11_all_base_variants_index_20261019.json"
RF=F/"bs_r8_nonready_fast_wait_frozen_source_20261019.json"

def load_predecessors():
    orig7=load_and_verify_r7(
        R7,load_split_r5_receipt(F/"bs_entry_sl_support_demand_base_r5_20261019.json")["rows"]
    )["rows"]
    orig8=[]
    r8index=json.loads(R8.read_text())
    for p in r8index["part_files"]:
        assert sha256((F/p["file"]).read_bytes()).hexdigest()==p["sha256"]
        orig8+=json.loads((F/p["file"]).read_text())["rows"]
    orig9=load_verified_r9_receipt(
        R9,original_r7_rows=orig7,original_r8_rows=orig8,
        original_r7_sha256=sha256(R7.read_bytes()).hexdigest(),
        original_r8_sha256=sha256(R8.read_bytes()).hexdigest(),
        original_r8_freeze_sha256=sha256(RF.read_bytes()).hexdigest(),
    )["rows"]
    orig10=load_verified_r10_receipt(
        R10,original_r9_rows=orig9,
        original_r9_sha256=sha256(R9.read_bytes()).hexdigest(),
        original_r7_sha256=sha256(R7.read_bytes()).hexdigest(),
        original_r8_sha256=sha256(R8.read_bytes()).hexdigest(),
    )["rows"]
    return orig7,orig8,orig10

@pytest.fixture(scope="module")
def originals():
    return load_predecessors()

def load_r11(predecessors,source=R11):
    a,b,c=predecessors
    return verify_r11_receipt(
        source,r7_rows=a,r8_rows=b,r10_rows=c,
        r7_index_sha256=sha256(R7.read_bytes()).hexdigest(),
        r8_index_sha256=sha256(R8.read_bytes()).hexdigest(),
        r9_index_sha256=sha256(R9.read_bytes()).hexdigest(),
        r10_index_sha256=sha256(R10.read_bytes()).hexdigest(),
    )

def raw(tf="5m",invalidated=False):
    # Align both TFs to the same original READY cutoff. A 1m source is
    # necessarily offset in open-time when only its most recent bars are used.
    length=150 if tf=="1m" else 100
    t=int(datetime(2026,10,15,tzinfo=timezone.utc).timestamp()*1000)
    t+=350*60000 if tf=="1m" else 0
    step={"5m":300000,"1m":60000}[tf]
    out=[]
    for i in range(length):
        op,hi,lo,cl,vol=100.,101.,99.,100.,100.
        if 80<=i<=82:
            op,hi,lo,cl,vol=100.1,100.2,99.8,100.,100.
        if i==83:
            op,hi,lo,cl,vol=100.15,103.5,100.,103.,290.
        if i>=84:
            op,hi,lo,cl,vol=102.,102.4,101.6,102.,100.
        if invalidated and i==95:
            op,hi,lo,cl=99.,100.,98.,98.7
        out.append([
            t+i*step,str(op),str(hi),str(lo),str(cl),"100",
            t+(i+1)*step-1,str(vol),10,"50","25","0",
        ])
    return out

def sample(invalidated=False,original_selected=None,cutoff=None):
    raws={"5m":raw("5m",invalidated),"1m":raw("1m",invalidated)}
    if cutoff is None:
        cutoff=datetime.fromtimestamp(raws["5m"][-1][6]/1000,tz=timezone.utc).isoformat()
    hashes={tf:sha256(json.dumps(value,separators=(",",":")).encode()).hexdigest() for tf,value in raws.items()}
    result=analyze_all_original_departures(
        row_identity={"symbol":"TESTUSDT","generation_id":"G1","opportunity_id":"OP1"},
        cutoff=cutoff,raw_by_tf=raws,
        expected_source_sha_by_tf=hashes,
        original_selected=original_selected or {"candidate_tf":None,"base":None},
    )
    return raws,hashes,result

def test_source_includes_invalidated_not_only_survivors():
    _,_,a=sample(True)
    assert any(v["invalidated_before_cutoff"] for e in a["departure_events"] for v in e["base_anchor_variants"])
    assert sum(v["invalidated_base_variants"] for v in a["timeframes"].values())>0
    assert a["demand_zone_certified"] is False

def test_same_price_movement_aggregates_overlapping_base_variants():
    _,_,a=sample()
    for tf in ("5m","1m"):
        v=a["timeframes"][tf]
        assert v["unselected_and_selected_raw_departure_base_variants"]>=v["distinct_departure_candle_events"]
        events=[e for e in a["departure_events"] if e["tf"]==tf]
        assert sum(e["variant_count"] for e in events)==v["unselected_and_selected_raw_departure_base_variants"]
    assert a["overlapping_window_events_not_independent"] is True

def test_correct_original_selected_candidate_parity_reconstructed():
    src=raw("5m")
    cutoff=datetime.fromtimestamp(src[-1][6]/1000,tz=timezone.utc).isoformat()
    frame=closed_spot_ohlcv(src,timeframe="5m",t0=cutoff,generation_id="G1")
    _,variants=_slice_research(frame,HYPOTHESES[1])
    selected=[c for c in variants if not c["invalidated_after_departure"]][-1]
    _,_,result=sample(original_selected={"candidate_tf":"5m","base":selected})
    assert result["original_selected_parity_checked"]
    assert result["original_selected_had_departure"]

def test_preselected_invalidated_original_cannot_be_claimed_selected():
    src=raw("5m",True)
    cutoff=datetime.fromtimestamp(src[-1][6]/1000,tz=timezone.utc).isoformat()
    frame=closed_spot_ohlcv(src,timeframe="5m",t0=cutoff,generation_id="G1")
    _,variants=_slice_research(frame,HYPOTHESES[1])
    bad=next(v for v in variants if v["invalidated_after_departure"])
    with pytest.raises(ValueError,match="R6_SELECTED_ORIGINAL_ALREADY_INVALIDATED"):
        sample(invalidated=True,original_selected={"candidate_tf":"5m","base":bad})

def test_missing_original_public_sha_fails_closed():
    r={"5m":raw("5m"),"1m":raw("1m")}
    hashes={tf:sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest() for tf,rows in r.items()}
    hashes["1m"]="f"*64
    with pytest.raises(ValueError,match="R11_PUBLIC_SPOT_SOURCE_SHA_DRIFT"):
        analyze_all_original_departures(
            row_identity={"symbol":"TESTUSDT","generation_id":"G1","opportunity_id":"OP1"},
            cutoff=datetime.fromtimestamp(r["5m"][-1][6]/1000,tz=timezone.utc).isoformat(),
            raw_by_tf=r,expected_source_sha_by_tf=hashes,
            original_selected={"candidate_tf":None,"base":None},
        )

def test_future_candles_cropped_from_original_cutoff():
    source=raw("5m")
    cutoff=datetime.fromtimestamp(source[89][6]/1000,tz=timezone.utc).isoformat()
    _,_,result=sample(cutoff=cutoff)
    assert all(__import__("pandas").Timestamp(v["departure_closed_at"])<=__import__("pandas").Timestamp(cutoff)
               for v in result["departure_events"])

def test_gapped_original_source_fail_closed():
    r={"5m":raw("5m"),"1m":raw("1m")}
    del r["5m"][50]
    hashes={tf:sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest() for tf,rows in r.items()}
    with pytest.raises(ValueError):
        analyze_all_original_departures(
            row_identity={"symbol":"TESTUSDT","generation_id":"G1","opportunity_id":"OP1"},
            cutoff=datetime.fromtimestamp(r["1m"][-1][6]/1000,tz=timezone.utc).isoformat(),
            raw_by_tf=r,expected_source_sha_by_tf=hashes,
            original_selected={"candidate_tf":None,"base":None},
        )

def test_full_original_62_exact_cutoffs_and_two_TF_sha_sources(originals):
    data=load_r11(originals)
    assert data["model"]==MODEL
    assert data["observation_count"]==62
    assert data["actual_two_tf_source_reads"]==124
    assert data["unique_original_identities"]==48
    assert len(data["rows"])==62
    assert data["all_pre_T0_invalidated_base_variants_included"]
    assert data["no_future_outcomes"]

def test_ready_all_candidate_events_and_invalidated_counts(originals):
    d=load_r11(originals)
    s=d["summary"]["ORIGINAL_READY_34/ORIGINAL_READY"]
    assert (s["distinct_tf_departure_events_including_invalidated"],s["raw_base_anchor_variants"])==(108,135)
    assert (s["invalidated_raw_base_anchor_variants"],s["surviving_raw_base_anchor_variants"])==(40,95)
    assert s["events_all_base_variants_invalidated"]==31
    assert s["certified_demand_zones"]==s["trade_vetoes"]==0

def test_wait_two_cutoffs_are_distinct_not_28_independent_trade_outcomes(originals):
    d=load_r11(originals)
    s=d["summary"]
    a=s["ORIGINAL_FAST_WAIT_14/SOURCE_FROZEN_EVIDENCE"]
    b=s["ORIGINAL_FAST_WAIT_14/WAIT_DECISION"]
    assert (a["distinct_tf_departure_events_including_invalidated"],a["invalidated_raw_base_anchor_variants"])==(49,14)
    assert (b["distinct_tf_departure_events_including_invalidated"],b["invalidated_raw_base_anchor_variants"])==(40,21)
    assert a["share_of_independent_trading_episodes"].startswith("UNAVAILABLE")
    assert not d["not_independent_sample"] is False

def test_gmx_gtc_amp_edu_fixed_ids_are_not_symbol_joins(originals):
    d=load_r11(originals)
    fixed={
        "BSP-47384c0a662558797f5c88c8":"GMXUSDT",
        "BSP-d300b5f8c744c2858d2b5b99":"GTCUSDT",
        "BSP-a5d12c5d728e2790c3c5620d":"AMPUSDT",
        "BSP-a8463610be2db89b46e48f7b":"EDUUSDT",
    }
    byid={x["identity"]["id"]:x for x in d["rows"]}
    for sig,symbol in fixed.items():
        assert byid[sig]["identity"]["symbol"]==symbol
        assert byid[sig]["audit"]["demand_zone_certified"] is False

def snapshot_copy(tmp_path):
    copyfile(R11,tmp_path/R11.name)
    doc=json.loads(R11.read_text())
    for p in doc["part_files"]:copyfile(F/p["file"],tmp_path/p["file"])
    return tmp_path/R11.name

def test_receipt_sha_tamper_detected(originals,tmp_path):
    path=snapshot_copy(tmp_path)
    part=tmp_path/json.loads(path.read_text())["part_files"][0]["file"]
    part.write_text("{}")
    with pytest.raises(ValueError,match="R11_RECEIPT_SHA_OR_LENGTH_MISMATCH"):
        load_r11(originals,path)

def test_rehashed_original_plan_id_rejected(originals,tmp_path):
    path=snapshot_copy(tmp_path)
    header=json.loads(path.read_text());part=tmp_path/header["part_files"][0]["file"]
    value=json.loads(part.read_text())
    value["rows"][0]["identity"]["generation_id"]="FAKE"
    raw=(json.dumps(value,indent=2)+"\n").encode()
    part.write_bytes(raw)
    header["part_files"][0]["sha256"]=sha256(raw).hexdigest()
    header["part_files"][0]["bytes"]=len(raw)
    path.write_text(json.dumps(header,indent=2)+"\n")
    with pytest.raises(ValueError,match="R11_R10_ORIGINAL_IDENTITY_DRIFT"):
        load_r11(originals,path)

def test_rehashed_future_invalidation_cannot_be_registered(originals,tmp_path):
    path=snapshot_copy(tmp_path)
    header=json.loads(path.read_text());part=tmp_path/header["part_files"][0]["file"]
    value=json.loads(part.read_text())
    found=False
    for r in value["rows"]:
        for e in r["audit"]["departure_events"]:
            for v in e["base_anchor_variants"]:
                if v["invalidated_before_cutoff"]:
                    v["first_invalidating_closed_at"]="2029-01-01T00:00:00+00:00"
                    found=True
                    break
            if found:break
        if found:break
    assert found
    raw=(json.dumps(value,indent=2)+"\n").encode()
    part.write_bytes(raw)
    header["part_files"][0]["sha256"]=sha256(raw).hexdigest()
    header["part_files"][0]["bytes"]=len(raw)
    path.write_text(json.dumps(header,indent=2)+"\n")
    with pytest.raises(ValueError,match="R11_POST_CUTOFF_INVALIDATION"):
        load_r11(originals,path)

def test_rehashed_invalidation_count_contradiction_rejected(originals,tmp_path):
    path=snapshot_copy(tmp_path)
    header=json.loads(path.read_text());part=tmp_path/header["part_files"][0]["file"]
    value=json.loads(part.read_text())
    for r in value["rows"]:
        if r["audit"]["departure_events"]:
            r["audit"]["departure_events"][0]["invalidated_variant_count"]+=1
            break
    raw=(json.dumps(value,indent=2)+"\n").encode()
    part.write_bytes(raw)
    header["part_files"][0]["sha256"]=sha256(raw).hexdigest()
    header["part_files"][0]["bytes"]=len(raw)
    path.write_text(json.dumps(header,indent=2)+"\n")
    with pytest.raises(ValueError,match="R11_VARIANTS_INCONSISTENT"):
        load_r11(originals,path)

def test_safety_no_new_entry_demand_or_stop_owner():
    assert SAFETY["authority"]=="RESEARCH_ONLY"
    for k in ("canonical_ready_mutation","wait_mutation","sl_tp_mutation",
              "paper_mutation","telegram_mutation","be_mutation",
              "live_order_change","no_base_trade_veto","demand_certified",
              "base_retest_is_entry_confirmation","economics_optimization",
              "unselected_retroactive_entry"):
        assert SAFETY[k] is False
