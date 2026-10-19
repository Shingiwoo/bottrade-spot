from __future__ import annotations

from datetime import timedelta
import json
from pathlib import Path
import pandas as pd
import pytest

from research.bs_coin_structure_regime_s6 import ResearchGeometryProfile
from research.bs_three_ranging_t0_audit_r3 import audit_three_ranges_t0,THREE,SAFETY

ROOT=Path(__file__).resolve().parents[1]
INDEX=ROOT/"research/fixtures/bs_three_ranging_t0_audit_r3_20261019.json"
GEN="R3-SYNTHETIC-ONLY"
TIME0=pd.Timestamp("2026-10-10T00:00:00Z")
H=(20,60,100)
L=(40,80,120)
PROFILE=ResearchGeometryProfile(
    "EXPERIMENTAL_R3_SYNTHETIC_CHECKS",3,.015,.02,.2,.5,10,5,
)

def fixture(upper_slope=0.,lower_slope=0.,n=151):
    frame=[]
    for i in range(n):
        t=TIME0.to_pydatetime()+timedelta(minutes=i*15)
        high_boundary=12+upper_slope*i
        low_boundary=8+lower_slope*i
        assert high_boundary>low_boundary
        center=(high_boundary+low_boundary)/2
        frame.append({
            "open_time":t,"close_time":t+timedelta(minutes=15,milliseconds=-1),
            "open":center,"high":high_boundary if i in H else center+.15,
            "low":low_boundary if i in L else center-.15,
            "close":center,"is_closed":True,
            "generation_id":GEN,"source_version":"R3_CLOSED_BAR_TEST",
        })
    data=pd.DataFrame(frame)
    receipts=[]
    for i in H+L:
        if i+5 >= n:continue
        kind="HIGH" if i in H else "LOW"
        receipts.append({
            "kind":kind,"price":float(data.iloc[i]["high" if kind=="HIGH" else "low"]),
            "pivot_time":data.iloc[i]["open_time"].isoformat(),
            "available_at":data.iloc[i+5]["close_time"].isoformat(),
            "right_bars":5,"confirmation":"CONFIRMED_5X5",
            "source_tf":"15m","source_version":"R3_INPUT_ANCHORS",
            "generation_id":GEN,
        })
    return data,receipts

def run(upper,lower,frame=None,receipts=None,cutoff=None,**kwargs):
    if frame is None:
        frame,default=fixture(upper,lower)
    else:
        default=fixture(upper,lower)[1]
    return audit_three_ranges_t0(
        symbol="AMPUSDT",generation_id=GEN,
        decision_cutoff=cutoff or frame.iloc[-1]["close_time"],
        closed_15m=frame,confirmed_5x5=receipts or default,
        profile=PROFILE,**kwargs
    )

@pytest.mark.parametrize("upper,lower,label",[
    (0.,0.,"HORIZONTAL_RANGE"),
    (.015,.015,"ASCENDING_CHANNEL"),
    (-.015,-.015,"DESCENDING_CHANNEL"),
])
def test_three_independent_pivot_channels_inside_boundaries(upper,lower,label):
    out=run(upper,lower)
    assert out["classifier_ranging_label"]==label
    assert out["range_label_at_t0"]==label
    assert out["range_observation"]=="CLOSED_PRICE_CORRIDOR_CONSISTENT_ASOF_T0"
    assert out["verified_range_at_t0"] is True
    assert 0 < out["position_fraction_of_corridor"] < 1
    assert out["post_boundary_confirmation_closed_bars"] > 0
    assert out["post_confirmation_close_breach_count"]==0
    assert out["source_tv_parity_certified"] is False

@pytest.mark.parametrize("upper,lower",[(0.,0.),(.015,.015),(-.015,-.015)])
def test_latest_close_outside_corridor_invalidates_three_range_claim(upper,lower):
    f,p=fixture(upper,lower)
    top=12+upper*150
    f.loc[150,["open","close","high"]] = [top+.05,top+.05,top+.1]
    out=run(upper,lower,frame=f,receipts=p)
    assert out["classifier_ranging_label"] in THREE
    assert out["range_observation"]=="LATEST_CLOSED_PRICE_OUTSIDE_CORRIDOR"
    assert out["relative_position"]=="ABOVE_UPPER"
    assert out["range_label_at_t0"] is None
    assert not out["verified_range_at_t0"]

def test_prior_close_breach_then_reentry_not_silent_certification():
    f,p=fixture()
    f.loc[140,["open","close","high"]] = [12.5,12.5,12.6]
    out=run(0.,0.,frame=f,receipts=p)
    assert out["relative_position"]=="INSIDE_CURRENT_CORRIDOR"
    assert out["range_observation"]=="POST_CONFIRMATION_CLOSED_PRICE_BOUNDARY_BREACH"
    assert out["post_confirmation_close_breach_count"]==1
    assert out["range_label_at_t0"] is None

def test_zero_post_confirmation_bars_never_certifies_range():
    f,p=fixture(n=126)
    out=run(0.,0.,frame=f,receipts=p)
    assert out["classifier_ranging_label"]=="HORIZONTAL_RANGE"
    assert out["range_observation"]=="NO_POST_CONFIRMATION_CLOSED_BAR"
    assert out["post_boundary_confirmation_closed_bars"]==0
    assert not out["verified_range_at_t0"]

def test_future_unclosed_bar_price_not_used_at_old_t0():
    f,p=fixture()
    cutoff=f.iloc[135]["close_time"]
    before=run(0.,0.,frame=f,receipts=p,cutoff=cutoff)
    f.loc[150,["open","high","low","close"]] = [99999,100000,1,99999]
    after=run(0.,0.,frame=f,receipts=p,cutoff=cutoff)
    assert before==after
    assert pd.Timestamp(after["decision_cutoff"])==pd.Timestamp(cutoff)

def test_compaction_not_conflated_with_horizontal_range():
    f,p=fixture(-.012,.012)
    out=run(-.012,.012,frame=f,receipts=p)
    assert out["classifier_ranging_label"] is None
    assert out["classifier_ranging_status"]=="OTHER_SHAPE_OUT_OF_SCOPE"
    assert out["range_label_at_t0"] is None

def test_insufficient_independent_pivots_cannot_claim_range():
    f,p=fixture()
    out=run(0.,0.,frame=f,receipts=p[:-1])
    assert out["classifier_ranging_label"] is None
    assert out["classifier_ranging_status"]=="S6_UNKNOWN"

def test_exact_real_34_asof_cohort_three_range_integrity():
    doc=load_receipt(INDEX)
    assert doc["model"]=="BS_R3_THREE_RANGING_T0_CORRIDOR_AUDIT_V1"
    assert doc["no_s8_s9_forward_outcome_read"] is True
    rows=doc["rows"]
    assert len(rows)==34
    assert len({x["signal_id"] for x in rows})==34
    mid="EXPERIMENTAL_R1_MID_NOT_CALIBRATED"
    counts={}
    for x in rows:
        p=x["profiles"][mid]
        if p["classifier_ranging_label"]:
            counts[x["symbol"]]=p
        assert pd.Timestamp(x["last_15m_closed_at"])<=pd.Timestamp(x["ready_at"])
        assert len(x["source_raw_15m_sha256"])==64
        for z in x["profiles"].values():
            if z["last_both_boundaries_known_at"]:
                assert pd.Timestamp(z["last_both_boundaries_known_at"])<=pd.Timestamp(x["ready_at"])
    assert set(counts)=={"AMPUSDT","LDOUSDT","GLMUSDT","PDDBUSDT","ZROUSDT","KITEUSDT"}
    assert {s for s,z in counts.items() if z["verified_range_at_t0"]}=={"LDOUSDT","ZROUSDT"}
    assert sum(z["verified_range_at_t0"] for z in counts.values())==2
    assert sum(z["range_observation"]=="LATEST_CLOSED_PRICE_OUTSIDE_CORRIDOR"
               for z in counts.values())==3
    assert sum(z["range_observation"]=="POST_CONFIRMATION_CLOSED_PRICE_BOUNDARY_BREACH"
               for z in counts.values())==1


def load_receipt(path):
    from hashlib import sha256
    index=json.loads(Path(path).read_text())
    parts=index.get("part_files")
    if not isinstance(parts,list) or len(parts)!=2:
        raise ValueError("TWO_SHA_BOUND_17_ROW_PARTS_REQUIRED")
    rows=[]
    for i,part in enumerate(parts,1):
        name=part["file"]
        if Path(name).name != name or part.get("row_count")!=17:
            raise ValueError("INVALID_RECEIPT_PART")
        raw=(Path(path).parent/name).read_bytes()
        if sha256(raw).hexdigest()!=part.get("sha256"):
            raise ValueError("RECEIPT_PART_SHA_MISMATCH")
        content=json.loads(raw)
        if content["part_index"]!=i or len(content["rows"])!=17:
            raise ValueError("RECEIPT_PART_ORDER_MISMATCH")
        rows+=content["rows"]
    if len(rows)!=34:
        raise ValueError("R3_FROZEN_34_ID_COHORT_REQUIRED")
    return {**index,"rows":rows}


def test_all_three_range_controls_never_touch_canonical_owner():
    assert all(SAFETY[k] is False for k in (
        "ready_mutation","paper_mutation","telegram_mutation","be_mutation",
        "live_order_change","stop_widening","macro_owner_change",
        "market_outcome_used","other_structure_classification_changed",
    ))


def test_tampered_17_row_receipt_rejected(tmp_path):
    from shutil import copyfile
    index=json.loads(INDEX.read_text())
    copyfile(INDEX,tmp_path/INDEX.name)
    for part in index["part_files"]:
        copyfile(INDEX.parent/part["file"],tmp_path/part["file"])
    first=tmp_path/index["part_files"][0]["file"]
    first.write_bytes(b"tampered")
    with pytest.raises(ValueError,match="RECEIPT_PART_SHA_MISMATCH"):
        load_receipt(tmp_path/INDEX.name)




def test_fifth_right_confirmation_not_fabricated_by_early_cutoff():
    frame, receipts=fixture()
    cutoff=frame.iloc[124]["close_time"]
    out=run(0.,0.,frame=frame,receipts=receipts,cutoff=cutoff)
    assert out["classifier_ranging_label"] is None
    assert out["range_label_at_t0"] is None


def test_lower_boundary_break_does_not_become_ascending_valid_range():
    frame, receipts=fixture(.015,.015)
    lower=8+.015*150
    frame.loc[150,["open","close","low"]] = [lower-.02,lower-.02,lower-.08]
    out=run(.015,.015,frame=frame,receipts=receipts)
    assert out["classifier_ranging_label"]=="ASCENDING_CHANNEL"
    assert out["relative_position"]=="BELOW_LOWER"
    assert out["range_observation"]=="LATEST_CLOSED_PRICE_OUTSIDE_CORRIDOR"
    assert out["range_label_at_t0"] is None
