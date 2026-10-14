from copy import deepcopy
import pytest
from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from test_spot_v4_unified_opportunity_stage_facts_l3_2 import (
    OPP,NOW,PAST_CLOSE,CURRENT_CLOSE,packet,pattern,gen_registry,bridge,prior,
)
from scripts.ops.spot_v4_s8_p1_g29_stage_fact_rebuild_trial_20261014 import (
    StageFactTrialRejected,recompute_stage_fact_test_only,
)

@pytest.fixture
def source():
    native=packet()
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        "CONFIRMED",confirmed=CURRENT_CLOSE,pivot=PAST_CLOSE)
    generation=gen_registry()["contexts"][0]
    old=prior("PRE_GAINER")
    expected=bridge(native,current_prior=old,generation=gen_registry())
    assert expected["status"]=="PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
    return {
        "proven_opportunity":deepcopy(OPP),
        "proven_market_context":{"symbol":OPP["symbol"],"market_context_id":OPP["market_context_id"]},
        "proven_generation":generation,
        "verified_prior_stage":old,
        "rebuilt_native_htf":native,
        "evaluated_at":NOW.isoformat(),
        "expected_stage_fact_sha256":_digest(expected),
        "expected_native_sha256":_digest(native),
        "synthetic_source_fixture":True,
    }

def test_existing_stage_fact_builder_recomputes_one_event_but_stays_hold(source):
    out=recompute_stage_fact_test_only(**source)
    assert out["event_kind"]=="FIRST_RECLAIM_ACCEPTED"
    assert out["root_signer_authorized"] is False
    assert out["runtime_acceptance_authorized"] is False
    assert out["market_issuer_authenticated"] is False

def test_production_path_cannot_be_authorized(source):
    with pytest.raises(StageFactTrialRejected,match="NOT_APPROVED"):
        recompute_stage_fact_test_only(**{**source,"synthetic_source_fixture":False})

def test_altered_stage_fact_hash_rejected(source):
    with pytest.raises(StageFactTrialRejected,match="RECOMPUTED_HASH_MISMATCH"):
        recompute_stage_fact_test_only(**{**source,"expected_stage_fact_sha256":"f"*64})

def test_forged_native_packet_hash_rejected(source):
    with pytest.raises(StageFactTrialRejected,match="NATIVE_HTF_HASH_MISMATCH"):
        recompute_stage_fact_test_only(**{**source,"expected_native_sha256":"f"*64})

def test_wrong_market_context_id_rejects_digest_even_with_same_source(source):
    market=dict(source["proven_market_context"])
    market["market_context_id"]="MC-FORGED"
    with pytest.raises(StageFactTrialRejected,match="OWNER_IDENTITY_DRIFT"):
        recompute_stage_fact_test_only(**{**source,"proven_market_context":market})

def test_wrong_generation_owner_identity_rejected(source):
    gen=dict(source["proven_generation"])
    gen["opportunity_id"]="FORGED"
    with pytest.raises(StageFactTrialRejected,match="OWNER_IDENTITY_DRIFT"):
        recompute_stage_fact_test_only(**{**source,"proven_generation":gen})

def test_future_evaluation_invalid(source):
    with pytest.raises(StageFactTrialRejected):
        recompute_stage_fact_test_only(**{**source,"evaluated_at":"2026-10-01T00:00:00+00:00"})

def test_candle_without_trigger_never_mints_stage_event(source):
    native=packet()
    with pytest.raises(StageFactTrialRejected,match="NO_EXACT_NATIVE_EVENT"):
        recompute_stage_fact_test_only(**{**source,
            "rebuilt_native_htf":native,"expected_native_sha256":_digest(native)})

def test_replayed_prior_stage_prevents_same_close_event(source):
    old=deepcopy(source["verified_prior_stage"])
    old["last_source_close_time"]=CURRENT_CLOSE.isoformat()
    with pytest.raises(StageFactTrialRejected,match="NO_EXACT_NATIVE_EVENT"):
        recompute_stage_fact_test_only(**{**source,"verified_prior_stage":old})

def test_native_authority_elevation_denied_even_when_digest_recomputed(source):
    native=deepcopy(source["rebuilt_native_htf"])
    native["ready_mutation"]=True
    with pytest.raises(StageFactTrialRejected,match="NO_EXACT_NATIVE_EVENT"):
        recompute_stage_fact_test_only(**{**source,
            "rebuilt_native_htf":native,"expected_native_sha256":_digest(native)})

def test_generation_market_context_id_change_denied(source):
    gen=dict(source["proven_generation"])
    gen["market_context_id"]="MC-FORGED"
    with pytest.raises(StageFactTrialRejected,match="OWNER_IDENTITY_DRIFT"):
        recompute_stage_fact_test_only(**{**source,"proven_generation":gen})

def test_invalid_prior_stage_not_canonical(source):
    with pytest.raises(StageFactTrialRejected,match="PRIOR_STAGE_NOT_PROVEN"):
        recompute_stage_fact_test_only(**{**source,"verified_prior_stage":"FAKE"})


def test_missing_protected_prior_native_ledger_must_never_mint_first_stage(source):
    with pytest.raises(StageFactTrialRejected,match="PRIOR_STAGE_NOT_PROVEN"):
        recompute_stage_fact_test_only(**{**source,"verified_prior_stage":None})
