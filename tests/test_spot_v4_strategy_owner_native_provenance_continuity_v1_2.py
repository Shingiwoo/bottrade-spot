from __future__ import annotations
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def load(name, path):
    spec=importlib.util.spec_from_file_location(name,path); assert spec and spec.loader
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

mod=load("owner_continuity", ROOT/"research/spot_v4_strategy_owner_native_provenance_continuity_v1_2.py")
p3=load("p3_continuity", ROOT/"research/spot_v4_causal_provenance_gate_v1.py")

def route(cell="FAST_MOMENTUM"):
    return {"detection_id":"DET-new","symbol":"AAAUSDT","detection_at":"2026-09-14T03:30:00Z","primary_cell":cell,"primary_lane":"FAST","primary_strategy":"MOMENTUM","promotable":True,"ready_allowed":False,"execution_effect":"NONE"}

def registration(at="2026-09-14T03:35:00Z"):
    r=route()
    return {"model":mod.BASE.MODEL,"schema_version":mod.BASE.SCHEMA_VERSION,"detection_id":r["detection_id"],"symbol":r["symbol"],"detection_at":r["detection_at"],"primary_cell":r["primary_cell"],"primary_lane":r["primary_lane"],"primary_strategy":r["primary_strategy"],"registered_at":at,"source_p2_observed_at":"2026-09-14T03:34:59Z","source_p2_route_sha256":"abc","owner_persistence_policy":mod.OWNER_PERSISTENCE_POLICY,"owner_persistence_not_before":"2026-09-14T04:00:00Z","owner_persistence_eligible":True,**mod.BASE.SAFETY}

def event(at,kind,close):
    return {"event_at":at,"kind":kind,"direction":"BULLISH","close":close,"level":close-0.1,"break_pct":0.5,"pivot_confirmed_at":at}

def arb(routes=None):
    return {"model":mod.BASE.ARBITRATOR_MODEL,"integrity":"PASS","observed_at":"2026-09-14T04:10:00Z","execution_effect":"NONE","ready_allowed":False,"outcome_used_for_arbitration":False,"routes":routes or []}

def test_current_exact_owner_has_precedence():
    state,resolved=mod.resolve_owner_route({"DET-new":route()},registration(),owner_persistence_not_before=datetime(2026,9,14,4,0,tzinfo=UTC))
    assert state=="CURRENT_P2_ROUTE"
    assert resolved["owner_binding_source"]=="CURRENT_P2_ROUTE"

def test_current_identity_drift_fails_closed():
    bad=route("MEDIUM_MOMENTUM")
    state,resolved=mod.resolve_owner_route({"DET-new":bad},registration(),owner_persistence_not_before=datetime(2026,9,14,3,0,tzinfo=UTC))
    assert state=="WAIT_P2_OWNER_IDENTITY_MISMATCH"
    assert resolved is None

def test_pre_policy_registration_is_not_revived():
    state,resolved=mod.resolve_owner_route({},registration("2026-09-14T03:35:00Z"),owner_persistence_not_before=datetime(2026,9,14,4,0,tzinfo=UTC))
    assert state=="WAIT_P2_OWNER_RECONFIRMATION"
    assert resolved is None

def test_post_policy_timestamp_without_policy_marker_is_not_revived():
    reg=registration("2026-09-14T04:05:00Z")
    reg["owner_persistence_policy"]=None
    reg["owner_persistence_eligible"]=False
    state,resolved=mod.resolve_owner_route({},reg,owner_persistence_not_before=datetime(2026,9,14,4,0,tzinfo=UTC))
    assert state=="WAIT_P2_OWNER_RECONFIRMATION"
    assert resolved is None

def test_post_policy_registration_uses_frozen_owner():
    state,resolved=mod.resolve_owner_route({},registration("2026-09-14T04:05:00Z"),owner_persistence_not_before=datetime(2026,9,14,4,0,tzinfo=UTC))
    assert state=="FROZEN_REGISTRATION"
    assert resolved["detection_id"]=="DET-new"
    assert resolved["owner_binding_source"]=="FROZEN_REGISTRATION"
    assert resolved["owner_persistence_policy"]==mod.OWNER_PERSISTENCE_POLICY

def test_frozen_owner_signal_preserves_native_provenance_and_passes_p3():
    _,owner=mod.resolve_owner_route({},registration("2026-09-14T04:05:00Z"),owner_persistence_not_before=datetime(2026,9,14,4,0,tzinfo=UTC))
    state,signal=mod.BASE.build_signal_from_events(owner,registration("2026-09-14T04:05:00Z"),structure_15m={"events":[event("2026-09-14T04:15:00Z","CHOCH",1.0),event("2026-09-14T04:30:00Z","BOS",1.02)]},structure_5m={"events":[event("2026-09-14T04:35:00Z","BOS",1.03)]},observed_at="2026-09-14T04:36:00Z")
    assert state=="NATIVE_PROVENANCE_FROZEN"
    verdict=p3.validate_provenance(signal["structure_provenance"],expected_symbol="AAAUSDT",expected_detection_id="DET-new",gate_at="2026-09-14T04:37:00Z")
    assert verdict["p4_shadow_eligible"] is True
    assert signal["selection_uses_outcome"] is False
    assert signal["historical_backfill"] is False
    assert signal["historical_structure_reconstruction"] is False

def test_run_cycle_does_not_fetch_for_pre_policy_registration():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); out=root/"owner"; (out/"registrations").mkdir(parents=True)
        (out/"registrations/DET-new.json").write_text(json.dumps(registration("2026-09-14T03:35:00Z")))
        ap=root/"arb.json"; ap.write_text(json.dumps(arb()))
        calls=[]
        mod.validate_arbitrator=lambda payload: []
        result=mod.run_cycle(arbitrator_path=ap,output_root=out,union_root=root/"union",legacy_signal_dir=root/"legacy",forward_not_before=datetime(2026,9,14,3,0,tzinfo=UTC),owner_persistence_not_before=datetime(2026,9,14,4,0,tzinfo=UTC),observed_at=datetime(2026,9,14,4,10,tzinfo=UTC),fetcher=lambda *a:(calls.append(a) or []))
        assert result["state_counts"]=={"WAIT_P2_OWNER_RECONFIRMATION":1}
        assert calls==[]
        assert result["pre_policy_registrations_revived"] is False

def test_run_cycle_post_policy_registration_continues_without_current_p2():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); out=root/"owner"; (out/"registrations").mkdir(parents=True)
        (out/"registrations/DET-new.json").write_text(json.dumps(registration("2026-09-14T04:05:00Z")))
        ap=root/"arb.json"; ap.write_text(json.dumps(arb()))
        def fetch(symbol,interval,now,limit):
            return []
        mod.validate_arbitrator=lambda payload: []
        result=mod.run_cycle(arbitrator_path=ap,output_root=out,union_root=root/"union",legacy_signal_dir=root/"legacy",forward_not_before=datetime(2026,9,14,3,0,tzinfo=UTC),owner_persistence_not_before=datetime(2026,9,14,4,0,tzinfo=UTC),observed_at=datetime(2026,9,14,4,10,tzinfo=UTC),fetcher=fetch)
        assert result["state_counts"]["FROZEN_OWNER_CONTINUATION"]==1
        assert result["state_counts"]["WAIT_15M_CHOCH"]==1
        assert result["owner_persistence_not_before"]=="2026-09-14T04:00:00Z"
        assert result["samples"][0]["owner_binding_source"]=="FROZEN_REGISTRATION"
