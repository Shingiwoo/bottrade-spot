"""Real regression: exact active BS Native row was hidden on non-Primary Workspace."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import pytest
from spot_v4_web.app import _p1_workspace_detection_from_reconciliation
from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation

NOW=datetime.now(timezone.utc)

def live_shape():
    native={"symbol":"NEARUSDT","opportunity_id":"UO-native-source","episode_index":345,
            "generation_id":"UG-exact-live","market_context_id":"MC-exact-live",
            "market_data_as_of":(NOW-timedelta(minutes=5)).isoformat(),
            "evaluated_at":(NOW-timedelta(minutes=1)).isoformat(),
            "pattern_evidence":[{"label":"DOUBLE_BOTTOM","status":"CONFIRMED",
                                 "timeframe":"15m","source_close_time":(NOW-timedelta(minutes=7)).isoformat()}],
            "canonical_ready":False}
    row={"symbol":"NEARUSDT","opportunity_id":"UO-native-source",
         "episode_index":345,"generation_id":None,
         "identity_quality":"EXACT_OPPORTUNITY","source_membership":["CURRENT_CANONICAL_PLAN","MARKET_MOVER","PURE_BS"],
         "first_seen_at":(NOW-timedelta(days=3)).isoformat(),
         "first_seen_scope":"UNIFIED_BS_OBSERVED_WINDOW",
         "movement_stage_current":None,"movement_stage_previous":None,
         "movement_stage_history":[],"native_pattern_lane_watch":native,
         "native_watch_status":"EXACT_CURRENT_OWNER_WATCH_ONLY",
         "operational_explanation":{"next":{"text":"WAIT_RETEST · original BS"}}}
    snapshot={"ui":{"status":"FRESH"},"candidate_reconciliation":{"evaluated_at":NOW.isoformat(),"rows":[row]}}
    detail={"identity":{"symbol":"NEARUSDT","opportunity_id":None,"generation_id":None,
                        "plan_hash":None,"signal_id":None}}
    return snapshot,detail


def test_active_original_bs_nonprimary_without_deep_detail_identity_displays_real_packet():
    packet,detail=live_shape()
    shown=_p1_workspace_detection_from_reconciliation(packet,detail,"NEARUSDT")
    assert shown["status"]=="EXACT_CURRENT_BS_OBSERVATIONAL"
    assert shown["identity_source"]=="CURRENT_UNIFIED_BS_EXACT_OPPORTUNITY_EPISODE"
    assert shown["opportunity_id"]=="UO-native-source" and shown["episode_index"]==345
    assert shown["native_pattern_lane_watch"]["pattern_evidence"][0]==packet["candidate_reconciliation"]["rows"][0]["native_pattern_lane_watch"]["pattern_evidence"][0]
    assert shown["first_seen_at"] and shown["movement_stage_current"] is None
    assert shown["canonical_ready"] is False and shown["decision_authority"]=="NONE"

@pytest.mark.parametrize("edit",[
    lambda p,d:p["candidate_reconciliation"]["rows"][0].update(identity_quality="UNVERIFIED_SYMBOL_ONLY"),
    lambda p,d:p["candidate_reconciliation"]["rows"][0].update(source_membership=["MARKET_MOVER"]),
    lambda p,d:p["candidate_reconciliation"]["rows"][0].update(episode_index=None),
    lambda p,d:p["candidate_reconciliation"]["rows"][0].update(episode_index=True),
    lambda p,d:p["candidate_reconciliation"]["rows"][0].update(episode_index=0),
    lambda p,d:p["candidate_reconciliation"]["rows"][0].update(opportunity_id=None),
    lambda p,d:p["candidate_reconciliation"]["rows"].append(deepcopy(p["candidate_reconciliation"]["rows"][0])),
    lambda p,d:p["candidate_reconciliation"]["rows"][0].update(first_seen_scope="UNAVAILABLE"),
    lambda p,d:d["identity"].update(signal_id="UNBOUND"),
    lambda p,d:d["identity"].update(plan_hash="UNBOUND"),
    lambda p,d:d["identity"].update(opportunity_id="UO-wrong"),
    lambda p,d:p["candidate_reconciliation"].update(evaluated_at=(NOW-timedelta(minutes=17)).isoformat()),
    lambda p,d:p["candidate_reconciliation"].update(evaluated_at=(NOW+timedelta(minutes=3)).isoformat()),
    lambda p,d:p["ui"].update(status="STALE"),
])
def test_missing_detail_fallback_refuses_weak_current_identity(edit):
    packet,detail=live_shape();edit(packet,detail)
    result=_p1_workspace_detection_from_reconciliation(packet,detail,"NEARUSDT")
    assert result["status"]=="UNAVAILABLE_EXACT_CURRENT_OWNER"
    assert result["native_pattern_lane_watch"] is None
    assert result["first_seen_at"] is None and result["canonical_ready"] is False

@pytest.mark.parametrize("edit",[
    lambda row:row["native_pattern_lane_watch"].update(episode_index=344),
    lambda row:row["native_pattern_lane_watch"].update(episode_index=True),
    lambda row:row["native_pattern_lane_watch"].update(opportunity_id="UO-other"),
    lambda row:row.update(native_watch_status="SOURCE_STALE"),
    lambda row:row.update(generation_id="UG-drift"),
])
def test_current_original_first_seen_survives_but_native_mismatch_suppressed(edit):
    packet,detail=live_shape();edit(packet["candidate_reconciliation"]["rows"][0]);out=_p1_workspace_detection_from_reconciliation(packet,detail,"NEARUSDT")
    assert out["status"]=="EXACT_CURRENT_BS_OBSERVATIONAL"
    assert out["native_pattern_lane_watch"] is None
    assert out["canonical_ready"] is False


def test_reconciler_exposes_native_episode_from_exact_original_opportunity():
    from spot_v4_web.candidate_reconciliation import _opportunity_rows
    rows={};now=NOW
    bysym=_opportunity_rows([{"symbol":"NEARUSDT","opportunity_id":"UO-native-source",
                           "episode_index":345,"sources":["PURE_BS"],"first_seen_at":NOW.isoformat()}],rows,now)
    assert bysym["NEARUSDT"][0]["episode_index"]==345
    assert bysym["NEARUSDT"][0]["first_seen_scope"]=="UNIFIED_BS_OBSERVED_WINDOW"


def test_full_reconciliation_exposes_native_current_episode_without_ready():
    native=live_shape()[0]["candidate_reconciliation"]["rows"][0]["native_pattern_lane_watch"]
    native["native_watch_scope"]="EXACT_CURRENT_NATIVE_BS_WATCH_NOT_READY"
    packet=build_candidate_reconciliation(
        unified_opportunities=[{"symbol":"NEARUSDT","opportunity_id":"UO-native-source",
                                "episode_index":345,"sources":["PURE_BS"],"pure_bs_selected":True,
                                "first_seen_at":(NOW-timedelta(days=3)).isoformat()}],
        canonical_contexts=[],ready_pending_positions=[],early_evidence_candidates=[],signal_history=[],
        market_movers={},evaluated_at=NOW.isoformat(),native_watch_data=[native])
    rows=[r for r in packet["rows"] if r.get("symbol")=="NEARUSDT"]
    assert len(rows)==1
    row=rows[0]
    assert row["opportunity_id"]=="UO-native-source" and row["episode_index"]==345
    assert row["native_watch_status"]=="EXACT_CURRENT_OWNER_WATCH_ONLY"
    assert row["native_pattern_lane_watch"]["generation_id"]=="UG-exact-live"
    assert row["movement_stage_current"] is None and row["canonical_ready"] is False
    assert row["current_ready_identity_source"] is None
    # The actual Web root nests reconciliation under candidate_reconciliation.
    browsing=_p1_workspace_detection_from_reconciliation({
        "ui":{"status":"FRESH"},"candidate_reconciliation":packet,
    },live_shape()[1],"NEARUSDT")
    assert browsing["native_pattern_lane_watch"]==native
    assert browsing["canonical_ready"] is False and browsing["movement_stage_current"] is None


def test_live_cvx_detail_generation_matches_four_source_native_when_reconciliation_gen_null():
    packet,detail=live_shape()
    # Reproduces actual CVXUSDT: exact deep-detail Opportunity+active Generation,
    # broad reconciliation Generation null, original native receipt verifies it.
    detail["identity"].update(opportunity_id="UO-native-source",
                              generation_id="UG-exact-live",signal_id="BSP-shadow-source")
    x=_p1_workspace_detection_from_reconciliation(packet,detail,"NEARUSDT")
    assert x["status"]=="EXACT_CURRENT_BS_OBSERVATIONAL"
    assert x["identity_source"]=="CURRENT_DEEP_DETAIL_EXACT_BS"
    assert x["native_pattern_lane_watch"]["generation_id"]==detail["identity"]["generation_id"]
    assert x["movement_stage_current"] is None and x["canonical_ready"] is False
    packet["candidate_reconciliation"]["rows"][0]["native_pattern_lane_watch"]["generation_id"]="UG-mismatched"
    rejected=_p1_workspace_detection_from_reconciliation(packet,detail,"NEARUSDT")
    assert rejected["status"]=="UNAVAILABLE_EXACT_CURRENT_OWNER"
    assert rejected["native_pattern_lane_watch"] is None and rejected["canonical_ready"] is False
    packet,detail=live_shape()
    detail["identity"].update(opportunity_id="UO-native-source",generation_id="UG-exact-live")
    packet["candidate_reconciliation"]["rows"][0]["native_watch_status"]="UNAVAILABLE_SOURCE_NOT_PUBLISHED"
    assert _p1_workspace_detection_from_reconciliation(packet,detail,"NEARUSDT")["status"]=="UNAVAILABLE_EXACT_CURRENT_OWNER"


def test_positive_reconciliation_generation_conflict_always_blocks_even_when_native_matches_detail():
    packet,detail=live_shape()
    detail["identity"].update(opportunity_id="UO-native-source",generation_id="UG-exact-live")
    packet["candidate_reconciliation"]["rows"][0]["generation_id"]="UG-other"
    assert _p1_workspace_detection_from_reconciliation(packet,detail,"NEARUSDT")["status"]=="UNAVAILABLE_EXACT_CURRENT_OWNER"
