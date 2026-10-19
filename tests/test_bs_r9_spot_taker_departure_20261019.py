from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import json

import pytest

from research.bs_r9_spot_taker_buy_departure import (
    MODEL,SAFETY,audit_taker_share_on_departure,load_verified_r9_receipt,
)
from research.bs_r7_base_quality_audit import load_and_verify_r7
from research.bs_entry_sl_support_demand_base_r5 import load_split_r5_receipt

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/"research/fixtures"
P=R/"bs_r9_source_matched_taker_flow_index_20261019.json"
R7=R/"bs_r7_original34_base_departure_index_20261019.json"
R8=R/"bs_r8_nonready_fast_wait_base_index_20261019.json"
F=R/"bs_r8_nonready_fast_wait_frozen_source_20261019.json"

def raw(tf="5m",n=100):
    first=int(datetime(2026,10,15,tzinfo=timezone.utc).timestamp()*1000)
    step=300000 if tf=="5m" else 60000
    res=[]
    for i in range(n):
        quote=300 if i==68 else 100
        taker=240 if i==68 else 55 if 65<=i<=67 else 40
        res.append([
            first+i*step,"100","102","98","100","100",
            first+(i+1)*step-1,str(quote),20,str(min(taker,100)),
            str(taker),"0",
        ])
    return res

def case(tf="5m"):
    rows=raw(tf)
    step=300000 if tf=="5m" else 60000
    timestamp=lambda ms:datetime.fromtimestamp(ms/1000,tz=timezone.utc).isoformat()
    return rows,{
        "base_start_at":timestamp(rows[65][0]),
        "base_end_at":timestamp(rows[67][6]),
        "departure_closed_at":timestamp(rows[68][6]),
    },timestamp(rows[-1][6])

def run(rows,cand,cutoff,tf="5m",expected=None):
    return audit_taker_share_on_departure(
        raw_klines=rows,candidate=cand,cutoff=cutoff,timeframe=tf,
        expected_source_sha256=expected or sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest(),
    )

@pytest.fixture(scope="module")
def originals():
    r7=load_and_verify_r7(R7,load_split_r5_receipt(R/"bs_entry_sl_support_demand_base_r5_20261019.json")["rows"])["rows"]
    header=json.loads(R8.read_text())
    r8=[]
    for part in header["part_files"]:
        r8+=json.loads((R/part["file"]).read_text())["rows"]
    return r7,r8

def verify(originals,source=P):
    ready,wait=originals
    return load_verified_r9_receipt(
        source,original_r7_rows=ready,original_r8_rows=wait,
        original_r7_sha256=sha256(R7.read_bytes()).hexdigest(),
        original_r8_sha256=sha256(R8.read_bytes()).hexdigest(),
        original_r8_freeze_sha256=sha256(F.read_bytes()).hexdigest(),
    )

def copy_parts(tmp_path):
    copyfile(P,tmp_path/P.name)
    index=json.loads(P.read_text())
    for part in index["part_files"]:
        copyfile(R/part["file"],tmp_path/part["file"])
    return tmp_path/P.name

def test_share_is_source_quote_volume_ratio_not_total_volume():
    rows,cand,t0=case()
    v=run(rows,cand,t0)
    assert v["model"]==MODEL
    assert v["departure_taker_buy_quote_volume"]=="240"
    assert v["departure_quote_volume"]=="300"
    assert v["departure_taker_buy_quote_share"]==pytest.approx(.8)
    assert v["prior_20_quote_weighted_taker_buy_share"]==pytest.approx(.4)
    assert v["base_quote_weighted_taker_buy_share"]==pytest.approx(.55)
    assert v["departure_minus_prior20_taker_share"]==pytest.approx(.4)
    assert v["departure_vs_prior20_mean_quote_volume"]==pytest.approx(3)
    assert v["departure_taker_buy_share_above_half"] is True
    assert v["demand_zone_certified"] is False

def test_taker_buy_below_half_still_not_a_trade_block():
    rows,cand,t0=case()
    rows[68][10]="60"
    v=run(rows,cand,t0)
    assert v["departure_taker_buy_quote_share"]==pytest.approx(.2)
    assert v["departure_taker_buy_share_above_half"] is False
    assert v["trade_ready_action"]=="NONE"

@pytest.mark.parametrize("tf",("1m","5m"))
def test_fast_tfs_supported_and_correct_base_clock(tf):
    rows,c,t=case(tf)
    v=run(rows,c,t,tf)
    assert v["source_tf"]==tf
    assert v["base_closed_candles"]==3

def test_taker_buy_more_than_quote_rejected():
    rows,c,t=case()
    rows[68][10]="350"
    with pytest.raises(ValueError,match="TAKER_VOLUME_EXCEEDS_CANDLE_TOTAL"):
        run(rows,c,t)

def test_negative_and_nan_volume_rejected():
    for invalid in ("-1","NaN","Infinity"):
        rows,c,t=case()
        rows[68][10]=invalid
        with pytest.raises(ValueError,match="INVALID_KLINE_VOLUME_FIELD"):
            run(rows,c,t)

def test_missing_spot_fields_rejected():
    rows,c,t=case()
    rows[68]=rows[68][:8]
    with pytest.raises(ValueError,match="BINANCE_SPOT_12_KLINE_FIELDS_REQUIRED"):
        run(rows,c,t)

def test_departure_after_t0_fails_closed():
    rows,c,t=case()
    old=datetime.fromtimestamp(rows[66][6]/1000,tz=timezone.utc).isoformat()
    with pytest.raises(ValueError,match="NONCAUSAL_BASE_OR_DEPARTURE_TIMESTAMPS"):
        run(rows,c,old)

def test_timeframe_mix_and_gap_rejected():
    rows,c,t=case()
    with pytest.raises(ValueError,match="WRONG_SPOT_TF_CLOSE_TIME"):
        run(rows,c,t,tf="1m")
    rows,c,t=case()
    del rows[54]
    with pytest.raises(ValueError,match="KLINE_SOURCE_GAP_OR_ORDERING"):
        run(rows,c,t)

def test_preexisting_source_hash_is_binding():
    rows,c,t=case()
    wrong="f"*64
    with pytest.raises(ValueError,match="R9_SOURCE_DRIFT_FROM_R7_OR_R8_HASH"):
        run(rows,c,t,expected=wrong)

def test_selected_departure_bar_must_exist():
    rows,c,t=case()
    from datetime import timedelta
    c["departure_closed_at"]=(
        datetime.fromtimestamp(rows[68][6]/1000,tz=timezone.utc)-
        timedelta(seconds=1)
    ).isoformat()
    with pytest.raises(ValueError,match="ORIGINAL_DEPARTURE_CLOSED_BAR_NOT_IN_SOURCE"):
        run(rows,c,t)

def test_verified_receipt_62_unaltered_exact_cohorts(originals):
    d=verify(originals)
    assert d["observation_count"]==62
    assert d["original_ready_count"]==34
    assert d["original_wait_count"]==14
    assert d["verified_source_request_count"]==54
    assert d["no_trade_outcomes_read"]
    assert d["not_certified_demand"]
    assert d["not_matched_independent_holdout"]
    assert len(set((x["cohort"],x["id"],x["clock_kind"]) for x in d["rows"]))==62

def test_actual_54_candle_metrics_summary_verified(originals):
    d=verify(originals)
    summaries=d["summary"]
    assert summaries["ORIGINAL_READY_34/ORIGINAL_READY"]["with_candidate_departure_and_verified_volume"]==32
    assert summaries["ORIGINAL_READY_34/ORIGINAL_READY"]["taker_buy_share_above_50pct_count"]==26
    assert summaries["ORIGINAL_FAST_WAIT_14/SOURCE_FROZEN_EVIDENCE"]["with_candidate_departure_and_verified_volume"]==12
    assert summaries["ORIGINAL_FAST_WAIT_14/SOURCE_FROZEN_EVIDENCE"]["taker_buy_share_above_50pct_count"]==11
    assert summaries["ORIGINAL_FAST_WAIT_14/WAIT_DECISION"]["with_candidate_departure_and_verified_volume"]==10
    assert summaries["ORIGINAL_FAST_WAIT_14/WAIT_DECISION"]["taker_buy_share_above_50pct_count"]==9
    assert all(v["candidate_certified_demand_count"]==0 for v in summaries.values())

def test_four_frozen_ready_cases_are_not_outcome_labels(originals):
    d=verify(originals)
    rows={x["symbol"]:x for x in d["rows"] if x["cohort"]=="ORIGINAL_READY_34"}
    # There may be other READY records for a symbol; assert exact original ID.
    target={
        "GMXUSDT":"BSP-47384c0a662558797f5c88c8",
        "GTCUSDT":"BSP-d300b5f8c744c2858d2b5b99",
        "AMPUSDT":"BSP-a5d12c5d728e2790c3c5620d",
        "EDUUSDT":"BSP-a8463610be2db89b46e48f7b",
    }
    items={x["id"]:x for x in d["rows"]}
    expected={"GMXUSDT":.75519546,"GTCUSDT":.86941929,
              "AMPUSDT":.64585602,"EDUUSDT":.47214453}
    for sym,sid in target.items():
        x=items[sid]
        assert x["symbol"]==sym
        assert x["evidence"]["departure_taker_buy_quote_share"]==pytest.approx(expected[sym])
        assert x["evidence"]["demand_zone_certified"] is False
        assert x["evidence"]["trade_ready_action"]=="NONE"
        assert "first_hit" not in str(x).lower()

def test_part_digest_tamper_rejected(originals,tmp_path):
    dest=copy_parts(tmp_path)
    part=json.loads(dest.read_text())["part_files"][0]["file"]
    (tmp_path/part).write_text("{}")
    with pytest.raises(ValueError,match="R9_PART_SHA_MISMATCH"):
        verify(originals,dest)

def test_rehashed_fake_ready_stop_id_does_not_relabel_originals(originals,tmp_path):
    dest=copy_parts(tmp_path)
    idx=json.loads(dest.read_text())
    part=tmp_path/idx["part_files"][0]["file"]
    data=json.loads(part.read_text())
    data["rows"][0]["generation_id"]="FORGED"
    raw=(json.dumps(data,indent=2)+"\n").encode()
    part.write_bytes(raw)
    idx["part_files"][0]["sha256"]=sha256(raw).hexdigest()
    dest.write_text(json.dumps(idx,indent=2)+"\n")
    with pytest.raises(ValueError,match="R9_READY_SOURCE_IDENTITY_CHANGED"):
        verify(originals,dest)

def test_no_new_gate_or_claim_of_orderbook_absorption():
    assert SAFETY["authority"]=="RESEARCH_ONLY"
    for k in ("ready_mutation","wait_mutation","sl_tp_mutation","paper_mutation",
              "telegram_mutation","be_mutation","live_order_change",
              "flow_proxy_is_certified_demand","flow_absence_is_trade_veto",
              "source_cutoff_override","post_t0_outcome_used"):
        assert SAFETY[k] is False
