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


def recompute_stage_fact_from_prior_content_only(
    *, owner_opportunity: Mapping[str, Any],
    owner_market_context: Mapping[str, Any],
    owner_generation: Mapping[str, Any],
    native_rebuilt: Mapping[str, Any],
    prior_read_result: Mapping[str, Any],
    evaluated_at: str,
) -> dict[str, Any]:
    """G2.9 Stage Fact derived from G2.8 + G2.10 RESULT DATA, without trust.

    Existing G2.10 actual root reader must produce the prior_read_result in
    the future independently approved root process. This function is pure;
    passing a forged dict with matching fields can only produce CONTENT,
    never origin/UID0 ledger authority. It does NOT re-read or lock ledger.
    Do NOT use after releasing broker's sole-writer lock to authorize append.
    """
    from datetime import timedelta
    if (not all(isinstance(x, Mapping) for x in (
            owner_opportunity, owner_market_context, owner_generation,
            native_rebuilt, prior_read_result))
            or prior_read_result.get("status") != "PRIOR_STAGE_SOURCE_CHAIN_READ_ONLY"
            or prior_read_result.get("root_commit_signed") is not False
            or prior_read_result.get("root_writer_authorized") is not False
            or prior_read_result.get("runtime_acceptance_authorized") is not False
            or type(prior_read_result.get("rows_checked")) is not int
            or prior_read_result["rows_checked"] < 1):
        raise StageFactTrialRejected("STAGE_FACT_PRIOR_READ_RESULT_NOT_VALID")
    def timestamp(value):
        dt = _stamp(value)
        if dt is None:
            raise StageFactTrialRejected("STAGE_FACT_TIME_INVALID")
        return dt

    sym = owner_opportunity.get("symbol")
    oid = owner_opportunity.get("opportunity_id")
    mcid = owner_market_context.get("market_context_id")
    if (not isinstance(sym, str) or not sym
            or not isinstance(oid, str) or not oid
            or not isinstance(mcid, str) or not mcid
            or any(x.get("symbol") != sym or
                   x.get("opportunity_id") != oid or
                   x.get("market_context_id") != mcid
                   for x in (owner_opportunity, owner_market_context,
                             owner_generation))
            or native_rebuilt.get("model") != "SPOT_V4_NATIVE_HTF_STRUCTURE_V1"
            or native_rebuilt.get("symbol") != sym
            or native_rebuilt.get("status") != "PASS"
            or native_rebuilt.get("complete") is not True
            or native_rebuilt.get("causal_boundary_verified") is not True
            or native_rebuilt.get("decision_authority") != "NONE"
            or native_rebuilt.get("ready_mutation") is not False
            or native_rebuilt.get("be_mutation") is not False
            or native_rebuilt.get("live_order_change") is not False):
        raise StageFactTrialRejected("STAGE_FACT_OWNER_NATIVE_IDENTITY_DRIFT")
    for obj in (owner_opportunity, owner_market_context, owner_generation):
        if (any(obj.get(key) not in (None, False) for key in (
            "ready_mutation", "paper_mutation", "be_mutation",
            "live_order_change", "telegram_mutation"))
                or obj.get("decision_authority", "NONE") != "NONE"):
            raise StageFactTrialRejected("STAGE_FACT_OWNER_EFFECT_FORBIDDEN")
    prior = prior_read_result.get("prior_stage")
    if (not isinstance(prior, Mapping)
            or prior.get("model") !=
                "SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1"
            or prior.get("symbol") != sym
            or prior.get("opportunity_id") != oid
            or prior.get("market_context_id") != mcid
            or not isinstance(prior_read_result.get("prior_receipt_id"), str)
            or re.fullmatch(r"[0-9a-f]{64}", prior_read_result["prior_receipt_id"]) is None
            or not isinstance(prior_read_result.get(
                "verified_ledger_tail_receipt_id"), str)
            or re.fullmatch(r"[0-9a-f]{64}", prior_read_result["verified_ledger_tail_receipt_id"]) is None
            or prior.get("decision_authority") != "NONE"
            or prior.get("ready_mutation") is not False
            or prior.get("paper_mutation") is not False
            or prior.get("be_mutation") is not False
            or prior.get("live_order_change") is not False):
        raise StageFactTrialRejected("STAGE_FACT_PRIOR_EPISODE_DRIFT")
    assessed = timestamp(evaluated_at)
    native_asof = timestamp(native_rebuilt.get("market_data_as_of"))
    cutoffs = native_rebuilt.get("closed_bar_cutoffs")
    if not isinstance(cutoffs, Mapping) or set(cutoffs) != {"1h", "4h", "1d"}:
        raise StageFactTrialRejected("STAGE_FACT_NATIVE_CUTOFF_SET_DRIFT")
    timeframes = native_rebuilt.get("timeframes")
    if (not isinstance(timeframes, Mapping)
            or set(timeframes) != set(cutoffs)
            or any(not isinstance(timeframes[tf], Mapping)
                   or timeframes[tf].get("status") != "PASS"
                   or timeframes[tf].get("causal_boundary_verified") is not True
                   or timestamp(timeframes[tf].get("closed_bar_cutoff"))
                      != timestamp(cutoffs[tf])
                   for tf in cutoffs)):
        raise StageFactTrialRejected("STAGE_FACT_NATIVE_FRAME_CUTOFF_DRIFT")
    one_h_inclusive = timestamp(cutoffs["1h"])
    one_h_exclusive = one_h_inclusive + timedelta(milliseconds=1)
    earlier = timestamp(prior.get("last_source_close_time"))
    if (not earlier < one_h_exclusive <= native_asof <= assessed
            or (assessed - native_asof).total_seconds() > 900
            or (assessed - one_h_exclusive).total_seconds() > 7200
            or one_h_exclusive.minute != 0
            or one_h_exclusive.second != 0
            or one_h_exclusive.microsecond != 0
            or timestamp(prior_read_result.get("prior_source_close_time"))
               != earlier):
        raise StageFactTrialRejected("STAGE_FACT_PRIOR_NATIVE_CAUSAL_DRIFT")
    generation_packet = {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "contexts": [dict(owner_generation)],
        "evaluated_at": evaluated_at,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
    }
    try:
        facts = derive_movement_stage_facts_v1(
            dict(owner_opportunity), dict(native_rebuilt),
            evaluated_at=evaluated_at, prior_stage=dict(prior),
            generation_state=generation_packet,
        )
    except (ValueError, TypeError, KeyError) as exc:
        raise StageFactTrialRejected("STAGE_FACT_NATIVE_BUILDER_REJECTED") from exc
    if (facts.get("status") != "PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
            or len(facts.get("facts") or []) != 1
            or facts.get("decision_authority") != "NONE"
            or facts.get("execution_effect") != "NONE"
            or any(facts.get(k) is not False for k in (
                "ready_mutation", "paper_mutation", "telegram_mutation",
                "be_mutation", "live_order_change"))):
        raise StageFactTrialRejected("STAGE_FACT_NO_NEW_NATIVE_STAGE_EVENT")
    # The expected output hash is NEVER read from BS/issuer. A trusted root
    # service must compare its own computed hash while holding lock+pidfd.
    computed_hash = _digest(facts)
    return {
        "status": "G29_STAGE_FACT_FROM_G28_AND_G210_CONTENT_ONLY",
        "stage_fact_sha256": computed_hash,
        "native_htf_sha256": _digest(native_rebuilt),
        "prior_receipt_id": prior_read_result["prior_receipt_id"],
        "verified_ledger_tail_receipt_id":
            prior_read_result["verified_ledger_tail_receipt_id"],
        "event_kind": facts["facts"][0].get("event_kind"),
        "owner_root_fd_authenticated": False,
        "market_issuer_authenticated": False,
        "immutable_release_authenticated": False,
        "prior_native_ledger_attested_to_caller": False,
        "root_pidfd_held_through_commit": False,
        "root_native_receipt_appended": False,
        "root_hmac_receipt_signed": False,
        "runtime_acceptance_authorized": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
