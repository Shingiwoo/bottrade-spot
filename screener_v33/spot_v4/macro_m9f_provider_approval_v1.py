from __future__ import annotations

"""Strict provider-authorization gate for M9F cross-market observations.

No vendor is approved by this module. A runtime caller must supply a separately
reviewed, nonexpired, signed-off policy document; absent policy is WAIT.
This never fetches data, publishes M3, changes permissions or trades.
"""
from datetime import UTC, datetime
from typing import Any, Mapping
import hashlib
import json
from .macro_reaction_evidence_v1 import INSTRUMENTS, OBSERVATION_SCHEMA
from .macro_reaction_scheduler_v1 import CROSS_FIELDS, _ts, M9FPlanningError
from .macro_m9f_checkpoint_dryrun_v1 import evaluate_m9f_checkpoint_dryrun

MODEL="SPOT_V4_M9F_SOURCE_PROVIDER_APPROVAL_V1"
DENIED_SOURCE_HINTS=("YAHOO", "TEST_FIXTURE", "UNKNOWN", "UNVERIFIED", "MOCK", "DEMO")
AUTHORITY={"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}


def _check_approval(
    key:str, observation:Mapping[str,Any] | None,
    approval:Mapping[str,Any] | None,
    *,
    at:datetime,
) -> list[str]:
    upper=key.upper()
    if not isinstance(observation,Mapping):
        return [upper+"_OBSERVATION_MISSING"]
    if not isinstance(approval,Mapping):
        return [upper+"_PROVIDER_APPROVAL_MISSING"]
    if approval.get("schema")!=MODEL:
        return [upper+"_APPROVAL_SCHEMA_INVALID"]
    if approval.get("instrument")!=INSTRUMENTS[key][0] or approval.get("unit")!=INSTRUMENTS[key][1]:
        return [upper+"_APPROVED_INSTRUMENT_MISMATCH"]
    provider=str(approval.get("provider_id") or "")
    source=str(observation.get("source") or "")
    if not provider or not source or source!=provider:
        return [upper+"_SOURCE_NOT_APPROVED"]
    if any(bad in provider.upper() for bad in DENIED_SOURCE_HINTS):
        return [upper+"_RESEARCH_OR_UNVERIFIED_PROVIDER_BLOCKED"]
    if observation.get("schema")!=OBSERVATION_SCHEMA:
        return [upper+"_OBSERVATION_SCHEMA_INVALID"]
    if not approval.get("license_record_id") or not approval.get("approved_by"):
        return [upper+"_SOURCE_ENTITLEMENT_NOT_RECORDED"]
    if approval.get("authorized_use")!="AUTOMATED_INTRADAY_INTERNAL":
        return [upper+"_AUTOMATION_USE_NOT_AUTHORIZED"]
    if approval.get("approval_status")!="ACTIVE":
        return [upper+"_PROVIDER_APPROVAL_INACTIVE"]
    if approval.get("live_market_data") is not True:
        return [upper+"_INTRADAY_LIVE_ENTITLEMENT_NOT_VERIFIED"]
    if approval.get("max_provider_delay_seconds") is None or isinstance(approval.get("max_provider_delay_seconds"),bool):
        return [upper+"_PROVIDER_DELAY_POLICY_MISSING"]
    try:
        max_delay=int(approval["max_provider_delay_seconds"])
        approved_at=_ts(approval.get("approved_at"))
        expires_at=_ts(approval.get("expires_at"))
        observed=_ts(observation.get("source_observed_at"))
        retrieved=_ts(observation.get("retrieved_at"))
    except (M9FPlanningError,ValueError,TypeError):
        return [upper+"_PROVIDER_TIMESTAMPS_INVALID"]
    if not 0<max_delay<=120:
        return [upper+"_PROVIDER_DELAY_UNSUITABLE"]
    if not approved_at<=at<expires_at:
        return [upper+"_PROVIDER_APPROVAL_EXPIRED_OR_FUTURE"]
    if not observed<=retrieved<=at or (at-observed).total_seconds()>max_delay:
        return [upper+"_PROVIDER_DATA_DELAY_OR_LOOKAHEAD"]
    return []


def assess_m9f_provider_approval(
    *,
    at:datetime,
    cross_observations:Mapping[str,Any] | None,
    provider_registry:Mapping[str,Any] | None,
) -> dict[str,Any]:
    point=_ts(at)
    registry=provider_registry or {}
    entries=registry.get("approved_sources") if isinstance(registry,Mapping) else None
    entries=entries if isinstance(entries,Mapping) else {}
    reasons=[]
    for key in CROSS_FIELDS:
        obs=(cross_observations or {}).get(key) if isinstance(cross_observations,Mapping) else None
        reasons.extend(_check_approval(key,obs,entries.get(key),at=point))
    return {
        "schema":MODEL,
        "status":"PROVIDER_APPROVED_FOR_DRYRUN" if not reasons else "WAIT_PROVIDER_APPROVAL",
        "reasons":sorted(set(reasons)),
        "approved_count":len(CROSS_FIELDS)-len({x.split("_",1)[0] for x in reasons}),
        "file_mutation":False,"network_call_count":0,
        "m3_snapshot_published":False,
        **AUTHORITY,
    }


def evaluate_m9f_authorized_checkpoint_dryrun(
    event_state:Mapping[str,Any],
    *,
    checkpoint:str,
    as_of:datetime,
    btc_5m_source:Mapping[str,Any] | None,
    cross_observations:Mapping[str,Any] | None,
    provider_registry:Mapping[str,Any] | None,
) -> dict[str,Any]:
    """Provider authorization is a prerequisite, never post-hoc decoration."""
    assessment=assess_m9f_provider_approval(
        at=as_of,cross_observations=cross_observations,
        provider_registry=provider_registry,
    )
    if assessment["status"]!="PROVIDER_APPROVED_FOR_DRYRUN":
        return {
            "schema":"SPOT_V4_MACRO_M9F_CHECKPOINT_AUTHORIZED_DRYRUN_V1",
            "status":"WAIT_PROVIDER_APPROVAL",
            "event_id":event_state.get("event_id"),
            "checkpoint":checkpoint,
            "blockers":assessment["reasons"],
            "dryrun_m3_snapshot":None,
            "m3_snapshot_published":False,
            "canonical_pointer_mutation":False,
            "network_call_count":0,
            **AUTHORITY,
        }
    result=evaluate_m9f_checkpoint_dryrun(
        event_state,checkpoint=checkpoint,as_of=as_of,
        btc_5m_source=btc_5m_source,cross_observations=cross_observations,
    )
    policy_hash=hashlib.sha256(
        json.dumps(provider_registry,sort_keys=True,separators=(",",":"),
                   ensure_ascii=False,allow_nan=False).encode("utf-8")
    ).hexdigest()
    return {
        **result,
        "schema":"SPOT_V4_MACRO_M9F_CHECKPOINT_AUTHORIZED_DRYRUN_V1",
        "provider_approval_verified":True,
        "provider_registry_sha256":policy_hash,
        "canonical_pointer_mutation":False,
    }