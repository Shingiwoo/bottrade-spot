"""L4 proof that lane-pattern context cannot become a parallel READY owner."""
from copy import deepcopy

from screener_v33.spot_v4.lane_parent_thesis_lifecycle_v1 import (
    attest_three_lane_parent_child_watch_v1 as attest,
)
from test_spot_v4_l4_three_lane_pattern_confluence_watch_v1 import run as patterns

NOW="2026-10-12T01:00:08Z"
MC="MC-123"
GID="UG-current"

def generation():
    return {"model":"SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
       "evaluated_at":NOW,"contexts":[
          {"symbol":"TESTUSDT","opportunity_id":"UO-123","market_context_id":MC,
            "generation_alive":True,"generation":{"generation_id":GID,"status":"ACTIVE_RESEARCH"}}
       ]}

def parent(lane="SWING"):
    tf="1h" if lane=="MEDIUM" else "4h"
    return {"symbol":"TESTUSDT","opportunity_id":"UO-123",
       "thesis_id":"TH-"+lane,"lane":lane,"market_context_id":MC,
       "generation_id":GID,"canonical_parent_eligible":True,"thesis_state":"ACTIVE",
       "canonical_identity":{"opportunity_id":"UO-123","generation_id":GID,
             "market_context_id":MC,"lane":lane,"thesis_id":"TH-"+lane},
       "thesis_invalidation_frozen":True,
       "thesis_invalidation":{"scope":"THESIS","timeframe":tf,"anchor":{"timeframe":tf,"price":90}},
       "thesis_health":{"state":"HEALTHY","closed_bar_cutoff":"2026-10-12T00:00:00Z"},
       "fresh_generation_required":False,"stale_generation_reuse_blocked":False,
       "new_thesis_required":False}

def state(rows=None):
    return {"model":"SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1",
       "ready_mutation":False,"be_mutation":False,"evaluated_at":NOW,
       "contexts":rows if rows is not None else [parent()]}

def run(rows=None, gen=None, pw=None, now=NOW):
    return attest(pattern_watch=pw or patterns(generation_id=GID),
       parent_state=state(rows),generation_state=gen or generation(),evaluated_at=now)

def test_healthy_swing_exact_while_fast_is_partial_and_medium_has_no_parent():
    d=run()
    assert d["status"]=="PASS_CONTEXTUAL_WATCH_ONLY"
    assert d["lanes"]["FAST"]["status"]=="OBSERVATION_ONLY_NO_PARENT"
    assert d["lanes"]["FAST"]["pattern_status"]=="PARTIAL"
    assert d["lanes"]["MEDIUM"]["status"]=="WAIT_PARENT_CURRENT"
    assert d["lanes"]["SWING"]["status"]=="EXACT_PARENT_CHILD_CONTEXT_WATCH_ONLY"
    assert d["lanes"]["SWING"]["ready_authorized"] is False
    assert d["canonical_owner_status"]=="NOT_ATTESTED"
    assert all(d[k] is False for k in ("ready_mutation","paper_mutation","be_mutation","telegram_mutation","live_order_change"))

def test_old_or_stale_generation_never_gets_exact_active_match():
    p=parent()
    p["generation_id"]="UG-old"
    assert run(rows=[p])["lanes"]["SWING"]["status"]=="WAIT_PARENT_CURRENT"
    gen=generation()
    gen["contexts"][0]["generation_alive"]=False
    assert run(gen=gen)["lanes"]["SWING"]["status"]=="WAIT_PARENT_CURRENT"
    gen=generation()
    gen["evaluated_at"]="2026-10-11T00:00:00Z"
    assert run(gen=gen)["status"]=="WAIT_SOURCE_PROVENANCE"

def test_multiple_active_parent_claims_for_symbol_block_all():
    d=run(rows=[parent("MEDIUM"),parent("SWING")])
    assert d["canonical_owner_status"]=="MULTIPLE_ACTIVE_PARENT_CLAIMS_BLOCKED"
    assert d["status"]=="WAIT_PARENT_CHILD_CURRENT"
    assert all(d["lanes"][lane]["status"]=="WAIT_PARENT_CURRENT" for lane in ("MEDIUM","SWING"))

def test_market_context_and_thesis_mismatch_block_only_parent_not_fast_observation():
    p=parent()
    p["market_context_id"]="MC-old"
    d=run(rows=[p])
    assert d["lanes"]["SWING"]["status"]=="WAIT_PARENT_CURRENT"
    assert d["lanes"]["FAST"]["status"]=="OBSERVATION_ONLY_NO_PARENT"
    p=parent()
    p["thesis_invalidation"]["timeframe"]="15m"
    assert run(rows=[p])["lanes"]["SWING"]["status"]=="WAIT_PARENT_CURRENT"

def test_evidence_time_and_authority_fail_closed():
    pw=patterns(generation_id=GID)
    pw["evaluated_at"]="2026-10-12T01:17:00Z"
    assert run(pw=pw)["status"]=="WAIT_SOURCE_PROVENANCE"
    pw=patterns(generation_id=GID)
    pw["ready_mutation"]=True
    assert run(pw=pw)["status"]=="WAIT_SOURCE_PROVENANCE"

def test_generation_identity_unavailable_is_not_attested():
    d=run(pw=patterns())
    assert d["status"]=="WAIT_SOURCE_PROVENANCE" or d["status"]=="WAIT_PARENT_CHILD_CURRENT"
    assert d["lanes"].get("SWING",{}).get("ready_authorized") is not True
