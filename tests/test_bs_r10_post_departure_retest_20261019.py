from __future__ import annotations
from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
import json

import pytest
from research.bs_r10_post_departure_retest import (
 MODEL,SAFETY,analyze_retest_after_departure,load_verified_r10_receipt,
)

F=Path(__file__).resolve().parents[1]/"research/fixtures"
R9=F/"bs_r9_source_matched_taker_flow_index_20261019.json"
R10=F/"bs_r10_post_departure_retest_index_20261019.json"
R7=F/"bs_r7_original34_base_departure_index_20261019.json"
R8=F/"bs_r8_nonready_fast_wait_base_index_20261019.json"

def kline_fixture(*, lows=None,closes=None,tf="1m",n=110):
    low_override=lows or {}
    close_override=closes or {}
    start=int(datetime(2026,10,15,tzinfo=timezone.utc).timestamp()*1000)
    step=60000 if tf=="1m" else 300000
    rows=[]
    for i in range(n):
        o,c,lo,hi=102.,102.,101.5,103.
        if i==70:o,c,lo,hi=101.5,104.,101.5,104.
        if i in low_override:
            lo=low_override[i]
        if i in close_override:
            c=close_override[i]
            lo=min(lo,o,c)
            hi=max(hi,o,c)
        rows.append([start+i*step,str(o),str(hi),str(lo),str(c),"100",
                     start+(i+1)*step-1,"100",3,"50","45","0"])
    def stamp(ms):
        return datetime.fromtimestamp(ms/1000,tz=timezone.utc).isoformat()
    candidate={
        "base_start_at":stamp(rows[66][0]),
        "base_end_at":stamp(rows[68][6]),
        "departure_closed_at":stamp(rows[70][6]),
        "base_bottom":100.,"base_top":101.,
    }
    # Change 70 opening candle must close above base top, already true.
    return rows,candidate,stamp(rows[-1][6])

def audit(rows,candidate,cutoff,tf="1m",digest=None):
    return analyze_retest_after_departure(
        raw_klines=rows,candidate=candidate,cutoff=cutoff,timeframe=tf,
        source_sha256=digest or sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest(),
    )

def r9_rows():
    d=json.loads(R9.read_text())
    rows=[]
    for p in d["part_files"]:
        rows+=json.loads((F/p["file"]).read_text())["rows"]
    return rows

def read_audit(p=R10):
    return load_verified_r10_receipt(
        p,original_r9_rows=r9_rows(),
        original_r9_sha256=sha256(R9.read_bytes()).hexdigest(),
        original_r7_sha256=sha256(R7.read_bytes()).hexdigest(),
        original_r8_sha256=sha256(R8.read_bytes()).hexdigest(),
    )

def copy_index(tmp_path):
    copyfile(R10,tmp_path/R10.name)
    d=json.loads(R10.read_text())
    for part in d["part_files"]:
        copyfile(F/part["file"],tmp_path/part["file"])
    return tmp_path/R10.name

def test_never_retested_source_is_not_called_support():
    bars,c,t=kline_fixture()
    a=audit(bars,c,t)
    assert a["status"]=="BASE_NOT_RETESTED_AFTER_DEPARTURE"
    assert a["post_departure_closed_retest_bar_count"]==0
    assert a["certified_demand_zone"] is False
    assert a["certified_support_zone"] is False
    assert a["trade_ready_action"]=="NONE"

def test_true_touch_with_next_closed_above_base_not_automatic_certification():
    bars,c,t=kline_fixture(lows={88:100.5})
    a=audit(bars,c,t)
    assert a["status"]=="RETEST_NEXT_CLOSED_BAR_ABOVE_BASE"
    assert a["post_departure_closed_retest_bar_count"]==1
    assert a["post_departure_next_closed_above_base_count"]==1
    assert a["independent_support_validation"] is False

def test_touched_at_last_available_candle_remains_pending():
    bars,c,t=kline_fixture(lows={109:100.2})
    a=audit(bars,c,t)
    assert a["status"]=="RETEST_PENDING_NEXT_CLOSED_BAR"
    assert a["first_retest_closed_at"]==a["last_retest_closed_at"]
    assert not a["post_departure_next_closed_above_base_count"]

def test_untested_base_with_pre_t0_close_below_must_flag_inconsistent():
    bars,c,t=kline_fixture(closes={87:99.})
    a=audit(bars,c,t)
    assert a["status"]=="ORIGINAL_R6_SELECTED_CANDIDATE_INCONSISTENT_CLOSE_BELOW"
    assert a["post_departure_close_below_base_count"]==1

def test_wick_below_not_equivalent_close_invalidation():
    bars,c,t=kline_fixture(lows={89:99.})
    a=audit(bars,c,t)
    assert a["post_departure_wick_below_base_count"]==1
    assert a["post_departure_close_below_base_count"]==0
    assert a["post_departure_closed_retest_bar_count"]==1

def test_two_separate_retest_episodes_not_count_same_cluster_twice():
    bars,c,t=kline_fixture(lows={88:100.2,89:100.5,94:100.1})
    a=audit(bars,c,t)
    assert a["post_departure_closed_retest_bar_count"]==3
    assert a["post_departure_retest_episode_count"]==2

@pytest.mark.parametrize("tf",["1m","5m"])
def test_tfs_have_source_provenance_not_parents(tf):
    bars,c,t=kline_fixture(tf=tf)
    a=audit(bars,c,t,tf=tf)
    assert a["source_tf"]==tf
    assert a["post_departure_closed_bars"]==len(bars)-71

def test_source_sha_mismatch_hard_fail():
    bars,c,t=kline_fixture()
    with pytest.raises(ValueError,match="R10_SOURCE_DRIFT"):
        audit(bars,c,t,digest="0"*64)

def test_future_source_bar_not_used_when_malformed_spot_future():
    bars,c,t=kline_fixture()
    t=datetime.fromtimestamp(bars[100][6]/1000,tz=timezone.utc).isoformat()
    original=audit(bars,c,t)
    bars[-1][4]="SENTINEL_AFTER_CUTOFF"
    now=audit(bars,c,t)
    assert original["post_departure_closed_bars"]==now["post_departure_closed_bars"]
    assert now["cutoff"]==original["cutoff"]

def test_future_candidate_timestamp_hard_fail():
    bars,c,t=kline_fixture()
    c["departure_closed_at"]="2029-01-01T00:00:00+00:00"
    with pytest.raises(ValueError,match="INVALID_BASE_DEPARTURE_OR_CUTOFF"):
        audit(bars,c,t)

def test_wrong_tf_and_kline_gap_fails():
    bars,c,t=kline_fixture()
    with pytest.raises(ValueError,match="KLINE_GAP_OR_WRONG_TF"):
        audit(bars,c,t,tf="5m")
    bars,c,t=kline_fixture()
    del bars[40]
    with pytest.raises(ValueError,match="KLINE_GAP_OR_WRONG_TF"):
        audit(bars,c,t)

def test_full_real_62_replay_has_54_exact_verified_departures():
    packet=read_audit()
    assert packet["model"]==MODEL
    assert len(packet["rows"])==62
    assert packet["verified_original_selected_departures"]==54
    assert packet["preselected_no_close_below_base_tautology_acknowledged"]
    assert packet["independent_support_validation"] is False
    assert all(r["retest"] is None or r["retest"]["certified_demand_zone"] is False
               for r in packet["rows"])

def test_real_ready_retest_counts_and_wait_not_false_negative():
    packet=read_audit()
    ready=packet["status_summary"]["ORIGINAL_READY_34/ORIGINAL_READY"]
    wait=packet["status_summary"]["ORIGINAL_FAST_WAIT_14/WAIT_DECISION"]
    assert (ready["any_retest_count"],ready["no_retest_count"])==(9,23)
    assert (ready["with_next_closed_bar_above_base_count"],ready["close_below_base_count"])==(7,0)
    assert (wait["any_retest_count"],wait["no_retest_count"])==(5,5)
    assert wait["with_next_closed_bar_above_base_count"]==5
    assert all(v["demand_certified_count"]==0 for v in packet["status_summary"].values())

def test_gmx_retested_while_gtc_amp_edu_untested():
    rows={x["id"]:x for x in read_audit()["rows"]}
    fixed={
        "BSP-47384c0a662558797f5c88c8":"RETEST_NEXT_CLOSED_BAR_ABOVE_BASE",
        "BSP-d300b5f8c744c2858d2b5b99":"BASE_NOT_RETESTED_AFTER_DEPARTURE",
        "BSP-a5d12c5d728e2790c3c5620d":"BASE_NOT_RETESTED_AFTER_DEPARTURE",
        "BSP-a8463610be2db89b46e48f7b":"BASE_NOT_RETESTED_AFTER_DEPARTURE",
    }
    assert {k:rows[k]["retest"]["status"] for k in fixed}==fixed

def test_receipt_hash_mutation_rejected(tmp_path):
    p=copy_index(tmp_path)
    meta=json.loads(p.read_text())["part_files"]
    (tmp_path/meta[0]["file"]).write_text("{}")
    with pytest.raises(ValueError,match="R10_RECEIPT_PART_SHA_DRIFT"):
        read_audit(p)

def test_forged_original_generation_rejected_even_when_part_rehashed(tmp_path):
    p=copy_index(tmp_path)
    index=json.loads(p.read_text())
    source=tmp_path/index["part_files"][0]["file"]
    part=json.loads(source.read_text())
    part["rows"][0]["generation_id"]="FABRICATED"
    blob=(json.dumps(part,indent=2)+"\n").encode()
    source.write_bytes(blob)
    index["part_files"][0]["sha256"]=sha256(blob).hexdigest()
    p.write_text(json.dumps(index,indent=2)+"\n")
    with pytest.raises(ValueError,match="R10_ORIGINAL_CUTOFF_OR_ID_CHANGED"):
        read_audit(p)

def test_missing_or_future_retest_not_promoted(tmp_path):
    p=copy_index(tmp_path)
    index=json.loads(p.read_text());source=tmp_path/index["part_files"][0]["file"]
    part=json.loads(source.read_text())
    target=next(x for x in part["rows"] if x["retest"] and x["retest"]["first_retest_closed_at"])
    target["retest"]["first_retest_closed_at"]="2029-01-01T00:00:00+00:00"
    blob=(json.dumps(part,indent=2)+"\n").encode()
    source.write_bytes(blob)
    index["part_files"][0]["sha256"]=sha256(blob).hexdigest()
    p.write_text(json.dumps(index,indent=2)+"\n")
    with pytest.raises(ValueError,match="R10_FUTURE_RETEST_LEAK"):
        read_audit(p)

def test_no_new_veto_or_canonical_owner():
    assert SAFETY["authority"]=="RESEARCH_ONLY"
    for k in ("ready_mutation","wait_mutation","stop_mutation","paper_mutation",
              "telegram_mutation","be_mutation","live_order_change",
              "no_retest_entry_veto","support_certified","demand_certified",
              "post_cutoff_outcome_used","requalified_original_R6_candidate"):
        assert SAFETY[k] is False
