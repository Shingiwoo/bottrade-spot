"""Pure P1 V2 two-snapshot bridge tests: no runtime writer, no S8 service."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone, timedelta
import json
import pytest

from screener_v33.spot_v4.stage_episode_continuity_v2 import (
    MODEL, PRIOR_MODEL, _digest, verify_stage_episode_continuity_v2,
    seal_new_stage_seed_v2,
)
from screener_v33.spot_v4.unified_market_context_v1 import _snapshot_id
from screener_v33.spot_v4.unified_invalidation_research_v1 import _snapshot_id as _inv_id

OID = "UO-FIXTURE-A"
SYMBOL = "DEMOUSDT"     # Synthetic test symbol, NOT an actual recommendation
SOURCE_SHA = "a" * 40
FIRST = "2026-10-13T00:30:00+00:00"
OLD_OBS = "2026-10-13T01:00:00+00:00"
OLD_EVAL = "2026-10-13T01:00:10+00:00"
NEW_OBS = "2026-10-13T02:00:15+00:00"
NEW_EVAL = "2026-10-13T02:00:20+00:00"
NEW_BAR = "2026-10-13T02:00:00+00:00"


def case():
    prior_context_id = _snapshot_id(OID, datetime.fromisoformat(OLD_OBS))
    new_context_id = _snapshot_id(OID, datetime.fromisoformat(NEW_OBS))
    assert prior_context_id != new_context_id
    old_inv_id = _inv_id(OID, prior_context_id)
    new_inv_id = _inv_id(OID, new_context_id)
    old_stage = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1",
        "opportunity_id": OID, "symbol": SYMBOL,
        "market_context_id": prior_context_id,
        "stage": "PRE_GAINER", "previous_stage": "UNAVAILABLE",
        "last_source_close_time": OLD_OBS, "evaluated_at": OLD_EVAL,
        "stage_observed_at": OLD_OBS, "first_generation_id": None,
        "second_leg_generation_id": None, "transition_count": 1,
        "blockers": [], "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
    }
    prior = {
        "model": PRIOR_MODEL, "status": "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY",
        "opportunity_id": OID, "symbol": SYMBOL, "episode_index": 1,
        "first_seen_at": FIRST,
        "source_release_sha": SOURCE_SHA,
        "market_context_id": prior_context_id,
        "market_context_observed_at": OLD_OBS, "evaluated_at": OLD_EVAL,
        "source_close_time": OLD_OBS, "stage_state": old_stage,
        "generation_id": "GEN-A", "invalidation_research_id": old_inv_id,
        "invalidation_level": 96.0,
        "prior_thesis_anchor_price": 96.0,
        "generation_started_at": "2026-10-13T00:45:00+00:00",
        "generation_seq": 1,
        "source_packet_sha256": {
            "opportunity": "b"*64, "market_context": "c"*64,
            "phase3": "d"*64, "generation": "e"*64,
            "native_htf": "f"*64,
        },
        "stage_carryover_authorized": False,
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "telegram_mutation": False,
        "be_mutation": False, "live_order_change": False,
    }
    prior["receipt_id"] = _digest(prior)
    opp = {
        "opportunity_id": OID, "symbol": SYMBOL, "episode_index": 1,
        "first_seen_at": FIRST,
    }
    market = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "opportunity_id": OID, "symbol": SYMBOL,
        "market_context_id": new_context_id,
        "observed_at": NEW_OBS, "market_data_as_of": NEW_OBS,
        "causal_boundary_verified": True, "context_complete": True,
    }
    generation = {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "opportunity_id": OID, "symbol": SYMBOL,
        "market_context_id": new_context_id,
        "invalidation_research_id": new_inv_id,
        "generation_alive": True, "generation_seq": 1, "generation": {
            "generation_id": "GEN-A", "status": "ACTIVE_RESEARCH",
            "started_at": "2026-10-13T00:45:00+00:00",
        },
    }
    phase3 = {
        "model": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
        "opportunity_id": OID, "market_context_id": new_context_id,
        "invalidation_research_id": new_inv_id,
        "market_data_as_of": "2026-10-13T02:00:16+00:00",
        "causal_boundary_verified": True, "geometry_complete": True,
        "source_cutoffs": {
            "5m_closed_bar_cutoff_at": NEW_BAR,
            "15m_closed_bar_cutoff_at": NEW_BAR,
        },
        "thesis_invalidation": {
            "scope": "THESIS", "canonical_sl": False,
            "anchor": {"timeframe": "15m", "price": 96.0,
                       "confirmed_at": "2026-10-13T01:45:00+00:00"},
        },
    }
    native = {
        "model": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1", "symbol": SYMBOL,
        "market_data_as_of": NEW_OBS, "causal_boundary_verified": True,
        "timeframes": {"1h": {
            "status": "PASS", "available": True,
            "causal_boundary_verified": True, "closed_bar_cutoff": NEW_BAR,
            "latest_close": 110.0, "structure": {"last_event": None},
        }},
        "closed_bar_cutoffs": {"1h": NEW_BAR},
    }
    return {
        "prior_receipt": prior, "prior_ledger_digest": prior["receipt_id"],
        "opportunity": opp, "market_context": market,
        "generation": generation, "phase3": phase3,
        "native_htf": native, "source_release_sha": SOURCE_SHA,
        "current_closed_1h_at": NEW_BAR, "evaluated_at": NEW_EVAL,
    }


def check(p):
    return verify_stage_episode_continuity_v2(**p)


def test_positive_exact_two_closed_snapshots_are_watch_only_and_immutable():
    p = case()
    snapshot = deepcopy(p)
    r = check(p)
    assert r["model"] == MODEL
    assert r["status"] == "PASS_CAUSAL_EPISODE_CONTINUITY_WATCH_ONLY", r
    assert r["prior_market_context_id"] != r["current_market_context_id"]
    assert r["previous_receipt_id"] == p["prior_ledger_digest"]
    assert r["prior_stage_for_current"]["stage"] == "PRE_GAINER"
    assert r["prior_stage_for_current"]["market_context_id"] == p["market_context"]["market_context_id"]
    for k in ("ready_mutation", "paper_mutation", "be_mutation", "live_order_change", "telegram_mutation"):
        assert r[k] is False
    assert r["decision_authority"] == "NONE"
    assert r["stage_carryover_authorized"] is False
    assert p == snapshot  # original protected record is not rewritten
    assert "private_plan" not in r["prior_stage_for_current"]


@pytest.mark.parametrize("change,reason", [
    (lambda p: p.update(prior_ledger_digest="0" * 64), "PRIOR_RECEIPT_LEDGER_HASH_MISMATCH"),
    (lambda p: p["prior_receipt"].update(model="SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1"), "V2_RECEIPT_MODEL_AUTHORITY_OR_SOURCE_INVALID"),
    (lambda p: p["prior_receipt"].update(ready_mutation=True), "V2_RECEIPT_MODEL_AUTHORITY_OR_SOURCE_INVALID"),
    (lambda p: p.update(source_release_sha="b" * 40), "V2_RECEIPT_MODEL_AUTHORITY_OR_SOURCE_INVALID"),
    (lambda p: p["opportunity"].update(opportunity_id="UO-FORGED"), "OPPORTUNITY_EPISODE_OR_FIRST_SEEN_MISMATCH"),
    (lambda p: p["opportunity"].update(episode_index=2), "OPPORTUNITY_EPISODE_OR_FIRST_SEEN_MISMATCH"),
    (lambda p: p["opportunity"].update(first_seen_at="2026-10-13T00:31:00Z"), "OPPORTUNITY_EPISODE_OR_FIRST_SEEN_MISMATCH"),
    (lambda p: p["market_context"].update(market_context_id="MC-FORGED"), "SINGLE_SNAPSHOT_CONTEXT_PROVENANCE_INVALID"),
    (lambda p: p["market_context"].update(causal_boundary_verified=False), "SINGLE_SNAPSHOT_CONTEXT_PROVENANCE_INVALID"),
    (lambda p: p["generation"]["generation"].update(generation_id="GEN-CHANGED"), "GENERATION_OR_INVALIDATION_THESIS_CHANGED"),
    (lambda p: p["prior_receipt"].update(invalidation_research_id="OLD_FORGED"), "PRIOR_RECEIPT_LEDGER_HASH_MISMATCH"),
    (lambda p: p["prior_receipt"].update(prior_thesis_anchor_price=None), "PRIOR_RECEIPT_LEDGER_HASH_MISMATCH"),
    (lambda p: p["generation"].update(invalidation_research_id="IR-CHANGED"), "GENERATION_OR_INVALIDATION_THESIS_CHANGED"),
    (lambda p: p["generation"]["generation"].update(started_at="2026-10-13T01:15:00Z"), "GENERATION_OR_INVALIDATION_THESIS_CHANGED"),
    (lambda p: p["generation"].update(generation_seq=2), "GENERATION_OR_INVALIDATION_THESIS_CHANGED"),
    (lambda p: p["prior_receipt"].pop("source_packet_sha256"), "PRIOR_RECEIPT_LEDGER_HASH_MISMATCH"),
    (lambda p: p["phase3"]["thesis_invalidation"].update(canonical_sl=True), "BROKEN_THESIS_SUPPORT_OR_MISSING_CLOSE"),
    (lambda p: p["native_htf"]["timeframes"]["1h"]["structure"].update(last_event={
        "direction": "BULLISH", "kind": "BOS",
        "event_at": "2026-10-13T02:15:00Z",
    }), "FUTURE_OR_UNTIMED_NATIVE_STRUCTURE_EVENT"),
    (lambda p: p["phase3"]["thesis_invalidation"]["anchor"].update(price=90.0), "PRIOR_THESIS_ANCHOR_MISSING_OR_WEAKENED"),
    (lambda p: p["phase3"]["thesis_invalidation"]["anchor"].update(price=115.0), "BROKEN_THESIS_SUPPORT_OR_MISSING_CLOSE"),
    (lambda p: p["native_htf"]["timeframes"]["1h"].update(latest_close=None), "BROKEN_THESIS_SUPPORT_OR_MISSING_CLOSE"),
    (lambda p: p["native_htf"]["timeframes"]["1h"]["structure"].update(last_event={
        "direction": "BEARISH", "kind": "BOS",
        "event_at": "2026-10-13T02:00:00Z",
    }), "BEARISH_STRUCTURE_INVALIDATED_PRIOR_STAGE"),
    (lambda p: p["phase3"].update(invalidation_research_id="IR-CHANGED"), "PHASE3_FROZEN_INVALIDATION_OR_CLOSED_BAR_INVALID"),
    (lambda p: p["phase3"].update(geometry_complete=False), "PHASE3_FROZEN_INVALIDATION_OR_CLOSED_BAR_INVALID"),
    (lambda p: p["phase3"]["source_cutoffs"].update(**{"15m_closed_bar_cutoff_at": "2026-10-13T02:10:00Z"}), "PHASE3_FROZEN_INVALIDATION_OR_CLOSED_BAR_INVALID"),
    (lambda p: p["native_htf"]["timeframes"]["1h"].update(causal_boundary_verified=False), "NATIVE_1H_CLOSED_BAR_NOT_ATTESTED"),
    (lambda p: p["native_htf"]["closed_bar_cutoffs"].update(**{"1h": "2026-10-13T01:00:00Z"}), "NATIVE_1H_CLOSED_BAR_NOT_ATTESTED"),
    (lambda p: p.update(current_closed_1h_at="2026-10-13T01:00:00Z"), "FUTURE_STALE_OR_NONMONOTONIC_CAUSAL_TIME"),
    (lambda p: p.update(current_closed_1h_at="2026-10-13T02:10:00Z"), "FUTURE_STALE_OR_NONMONOTONIC_CAUSAL_TIME"),
    (lambda p: p.update(evaluated_at="2026-10-13T01:55:00Z"), "FUTURE_STALE_OR_NONMONOTONIC_CAUSAL_TIME"),
    (lambda p: p["market_context"].update(market_data_as_of="2026-10-13T03:00:00Z"), "FUTURE_STALE_OR_NONMONOTONIC_CAUSAL_TIME"),
])
def test_negative_does_not_advance_stage(change,reason):
    p=case()
    change(p)
    r=check(p)
    assert r["status"] == "WAIT_EPISODE_CONTINUITY"
    assert r["blocker"] == reason
    assert r["prior_stage_for_current"] is None
    assert r["ready_mutation"] is False


def test_rehash_of_untrusted_modified_receipt_still_fails_original_ledger_anchor():
    p=case()
    p["prior_receipt"]["stage_state"]["stage"]="ACTIVE_MOVER"
    p["prior_receipt"]["receipt_id"]=_digest({
        k:v for k,v in p["prior_receipt"].items() if k!="receipt_id"
    })
    r=check(p)
    assert r["blocker"]=="PRIOR_RECEIPT_LEDGER_HASH_MISMATCH"


def test_additional_ledger_fields_never_leak_into_rebased_stage():
    p=case()
    p["prior_receipt"]["stage_state"]["private_plan"]="NEVER_EXPORT"
    prior=p["prior_receipt"]
    prior["receipt_id"]=_digest({k:v for k,v in prior.items() if k!="receipt_id"})
    p["prior_ledger_digest"]=prior["receipt_id"]
    r=check(p)
    assert r["status"]=="PASS_CAUSAL_EPISODE_CONTINUITY_WATCH_ONLY"
    assert "private_plan" not in json.dumps(r)


def test_missing_trusted_ledger_anchor_never_defaults_to_self_hash():
    p=case();p["prior_ledger_digest"]=None
    r=check(p)
    assert r["blocker"]=="TRUSTED_LEDGER_OR_SOURCE_PIN_REQUIRED"


def test_resealed_but_missing_original_packet_hashes_fails():
    p=case()
    p["prior_receipt"].pop("source_packet_sha256")
    prior=p["prior_receipt"]
    prior["receipt_id"]=_digest({k:v for k,v in prior.items() if k!="receipt_id"})
    p["prior_ledger_digest"]=prior["receipt_id"]
    assert check(p)["blocker"]=="PRIOR_SOURCE_PACKET_PROVENANCE_MISSING"


def test_v1_old_receipt_not_upgraded_implicitly_even_if_hash_resealed():
    p=case()
    p["prior_receipt"]["model"]="SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1"
    prior=p["prior_receipt"]
    prior["receipt_id"]=_digest({k:v for k,v in prior.items() if k!="receipt_id"})
    p["prior_ledger_digest"]=prior["receipt_id"]
    assert check(p)["blocker"]=="V2_RECEIPT_MODEL_AUTHORITY_OR_SOURCE_INVALID"


def test_no_orders_or_network_or_filesystem_access_in_pure_source():
    from pathlib import Path
    import screener_v33.spot_v4.stage_episode_continuity_v2 as mod
    text=Path(mod.__file__).read_text()
    for banned in ("subprocess.", "requests.", "urlopen(", "systemctl", "binance", "open(", "os.environ"):
        assert banned not in text
    assert json.loads(json.dumps(check(case())))["status"].startswith("PASS_CAUSAL")


def seed_case():
    p=case()
    old=deepcopy(p["prior_receipt"])
    old["model"]="SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1"
    old["previous_receipt_id"]=None
    old["receipt_id"]=_digest({k:v for k,v in old.items() if k!="receipt_id"})
    return p, {
        "source_receipt_v1": old,
        "source_ledger_digest": old["receipt_id"],
        "first_seen_at": FIRST,
        "source_release_sha": SOURCE_SHA,
        "activation_watermark": "2026-10-13T00:59:00Z",
    }


def test_fresh_trusted_v1_seed_to_v2_then_real_two_snapshot_bridge_contract():
    p,args=seed_case()
    input_copy=deepcopy(args)
    result=seal_new_stage_seed_v2(**args)
    assert result["status"]=="PASS_NEW_V2_SEED_WATCH_ONLY"
    assert result["ready_mutation"] is False
    new=result["receipt"]
    assert new["model"]==PRIOR_MODEL
    assert new["original_v1_receipt_id"]==args["source_ledger_digest"]
    assert new["stage_carryover_authorized"] is False
    assert args == input_copy
    p.update(prior_receipt=new,prior_ledger_digest=new["receipt_id"])
    r=check(p)
    assert r["status"]=="PASS_CAUSAL_EPISODE_CONTINUITY_WATCH_ONLY",r
    assert r["prior_stage_for_current"]["stage"]=="PRE_GAINER"


@pytest.mark.parametrize("mutation,expected",[
    (lambda x:x.update(source_ledger_digest="0"*64), "UNATTESTED_V1_LEDGER_HASH"),
    (lambda x:x.update(activation_watermark="2026-10-13T01:30:00Z"), "HISTORICAL_STALE_OR_FUTURE_SEED_DISALLOWED"),
    (lambda x:x.update(first_seen_at="2026-10-13T03:30:00Z"), "HISTORICAL_STALE_OR_FUTURE_SEED_DISALLOWED"),
    (lambda x:x["source_receipt_v1"].update(model=PRIOR_MODEL), "NOT_NEW_V1_CAUSAL_STAGE_OWNER_RECEIPT"),
    (lambda x:x["source_receipt_v1"].update(ready_mutation=True), "NOT_NEW_V1_CAUSAL_STAGE_OWNER_RECEIPT"),
    (lambda x:x["source_receipt_v1"]["stage_state"].update(stage="ACTIVE_MOVER"), "UNATTESTED_V1_LEDGER_HASH"),
    (lambda x:x["source_receipt_v1"]["stage_state"].update(transition_count=3), "UNATTESTED_V1_LEDGER_HASH"),
    (lambda x:x["source_receipt_v1"].update(previous_receipt_id="OLDER-V1"), "UNATTESTED_V1_LEDGER_HASH"),
    (lambda x:x["source_receipt_v1"].update(market_context_id="MC-BAD"), "UNATTESTED_V1_LEDGER_HASH"),
    (lambda x:x["source_receipt_v1"].pop("source_packet_sha256"), "UNATTESTED_V1_LEDGER_HASH"),
])
def test_v2_seed_refuses_untrusted_historical_or_malformed_inputs(mutation,expected):
    _,args=seed_case()
    mutation(args)
    r=seal_new_stage_seed_v2(**args)
    assert r["status"]=="WAIT_V2_SEED"
    assert r["blocker"]==expected
    assert r["receipt"] is None


def test_resealed_v1_noninitial_stage_still_forbidden_as_seed():
    _,args=seed_case()
    r=args["source_receipt_v1"]
    r["stage_state"]["stage"]="ACTIVE_MOVER"
    r["stage_state"]["transition_count"]=3
    r["receipt_id"]=_digest({k:v for k,v in r.items() if k!="receipt_id"})
    args["source_ledger_digest"]=r["receipt_id"]
    result=seal_new_stage_seed_v2(**args)
    assert result["blocker"]=="SEED_STAGE_IDENTITY_OR_CONTEXT_INVALID"


def test_v2_seed_hides_unrelated_fields_even_from_resealed_owner_receipt():
    _,args=seed_case()
    r=args["source_receipt_v1"]
    r["stage_state"]["private_plan"]="SHOULD_NOT_LEAK"
    r["receipt_id"]=_digest({k:v for k,v in r.items() if k!="receipt_id"})
    args["source_ledger_digest"]=r["receipt_id"]
    result=seal_new_stage_seed_v2(**args)
    assert result["status"]=="PASS_NEW_V2_SEED_WATCH_ONLY"
    assert "SHOULD_NOT_LEAK" not in json.dumps(result)


def test_seeding_requires_external_trusted_ledger_anchor():
    _,args=seed_case()
    args["source_ledger_digest"]=None
    result=seal_new_stage_seed_v2(**args)
    assert result["status"]=="WAIT_V2_SEED"
    assert result["blocker"]=="OWNER_SOURCE_LEDGER_AND_RELEASE_REQUIRED"
