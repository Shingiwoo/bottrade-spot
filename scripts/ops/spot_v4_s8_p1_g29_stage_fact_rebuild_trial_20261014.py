"""G2.9 recompute EXISTING Stage Fact with independently supplied provenance rows.

Test fixture only. Actual production root must obtain inputs from G2.7
protected owner FDs, root-locked previous V2 receipt and verified market
UDS/native HTF. Those trust boundaries are NOT fulfilled by this module.
"""
from __future__ import annotations
import os,re
from typing import Any,Mapping
from screener_v33.spot_v4.unified_opportunity_v1 import derive_movement_stage_facts_v1
from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest,_stamp

class StageFactTrialRejected(ValueError):pass

def recompute_stage_fact_test_only(
    *,proven_opportunity:Mapping[str,Any],
    proven_market_context:Mapping[str,Any],
    proven_generation:Mapping[str,Any],
    verified_prior_stage:Mapping[str,Any]|None,
    rebuilt_native_htf:Mapping[str,Any],
    evaluated_at:str,
    expected_stage_fact_sha256:str,
    expected_native_sha256:str,
    synthetic_source_fixture:bool=False,
)->dict[str,Any]:
    if synthetic_source_fixture is not True or os.geteuid()==0:
        raise StageFactTrialRejected("STAGE_FACT_ROOT_PROVENANCE_NOT_APPROVED")
    if (not isinstance(expected_stage_fact_sha256,str)
        or not re.fullmatch(r"[a-f0-9]{64}",expected_stage_fact_sha256)
        or not isinstance(expected_native_sha256,str)
        or not re.fullmatch(r"[a-f0-9]{64}",expected_native_sha256)):
        raise StageFactTrialRejected("STAGE_FACT_DIGEST_SCHEMA_INVALID")
    if (_stamp(evaluated_at) is None or
        not all(isinstance(item,Mapping) for item in (
            proven_opportunity,proven_market_context,proven_generation,
            rebuilt_native_htf))):
        raise StageFactTrialRejected("STAGE_FACT_CANONICAL_SOURCE_MISSING")
    sym=proven_opportunity.get("symbol")
    oid=proven_opportunity.get("opportunity_id")
    mcid=proven_market_context.get("market_context_id")
    if (not isinstance(sym,str) or not sym
        or not isinstance(oid,str) or not oid
        or not isinstance(mcid,str) or not mcid
        or proven_market_context.get("symbol")!=sym
        or proven_opportunity.get("market_context_id") not in (None,"",mcid)
        or proven_generation.get("market_context_id") not in (None,"",mcid)
        or proven_generation.get("symbol")!=sym
        or proven_generation.get("opportunity_id")!=oid
        or rebuilt_native_htf.get("symbol")!=sym):
        raise StageFactTrialRejected("STAGE_FACT_OWNER_IDENTITY_DRIFT")
    if _digest(rebuilt_native_htf)!=expected_native_sha256:
        raise StageFactTrialRejected("STAGE_FACT_NATIVE_HTF_HASH_MISMATCH")
    if (rebuilt_native_htf.get("status")!="PASS"
        or rebuilt_native_htf.get("complete") is not True
        or rebuilt_native_htf.get("causal_boundary_verified") is not True):
        raise StageFactTrialRejected("STAGE_FACT_NATIVE_SOURCE_NOT_CAUSAL")
    # Stage V2 is an EPISODE TRANSITION, never a first Stage seed. A new
    # event must bind to a real previous V2 state; absent prior is HOLD.
    # Only root ledger signature can prove the prior input is genuine.
    if (not isinstance(verified_prior_stage,Mapping)
        or verified_prior_stage.get("model")!="SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1"
        or verified_prior_stage.get("opportunity_id")!=oid
        or verified_prior_stage.get("symbol")!=sym
        or verified_prior_stage.get("market_context_id")!=mcid
        or _stamp(verified_prior_stage.get("last_source_close_time")) is None):
        raise StageFactTrialRejected("STAGE_FACT_PRIOR_STAGE_NOT_PROVEN")
    if (_stamp(rebuilt_native_htf.get("market_data_as_of")) is None
        or _stamp(rebuilt_native_htf["market_data_as_of"])>_stamp(evaluated_at)):
        raise StageFactTrialRejected("STAGE_FACT_NATIVE_ASOF_FUTURE")
    current=dict(proven_opportunity)
    current["market_context_id"]=mcid
    generation_state={
        "model":"SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "contexts":[dict(proven_generation)],
        "evaluated_at":evaluated_at,
        "decision_authority":"NONE",
        "ready_mutation":False,"paper_mutation":False,
        "be_mutation":False,"live_order_change":False,
    }
    try:
        facts=derive_movement_stage_facts_v1(
            current,rebuilt_native_htf,evaluated_at=evaluated_at,
            prior_stage=verified_prior_stage,generation_state=generation_state,
        )
    except (ValueError,TypeError,KeyError) as exc:
        raise StageFactTrialRejected("STAGE_FACT_EXISTING_BUILDER_REJECTED") from exc
    if (facts.get("status")!="PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
        or len(facts.get("facts") or [])!=1
        or facts.get("decision_authority")!="NONE"
        or facts.get("execution_effect")!="NONE"
        or any(facts.get(k) is not False for k in (
            "ready_mutation","paper_mutation","telegram_mutation",
            "be_mutation","live_order_change"))):
        raise StageFactTrialRejected("STAGE_FACT_NO_EXACT_NATIVE_EVENT")
    if _digest(facts)!=expected_stage_fact_sha256:
        raise StageFactTrialRejected("STAGE_FACT_RECOMPUTED_HASH_MISMATCH")
    return {
        "status":"EXISTING_CAUSAL_STAGE_FACT_RECOMPUTED_TEST_ONLY",
        "stage_fact_sha256":expected_stage_fact_sha256,
        "event_kind":facts["facts"][0].get("event_kind"),
        "protected_owner_provenance_authenticated":False,
        "prior_native_ledger_attested":False,
        "market_issuer_authenticated":False,
        "native_receipt_append_authorized":False,
        "root_signer_authorized":False,
        "runtime_acceptance_authorized":False,
        "decision_authority":"NONE","execution_effect":"NONE",
    }
