from __future__ import annotations

"""Pure M9F checkpoint driver for controlled, point-in-time canaries.

Deliberately no network, timers, writes or mutable event pointers.
This is NOT the production reaction dispatcher. Missing source provenance
always returns WAIT_SOURCE without building an M3 snapshot.
"""
from datetime import UTC, datetime, timedelta
from typing import Any, Mapping

from .macro_m9f_binance_btc_5m_v1 import (
    M9FBinanceSourceError,
    project_btc_binance_5m_to_m3_evidence,
)
from .macro_reaction_evidence_v1 import (
    normalize_market_observation,
)
from .macro_reaction_scheduler_v1 import (
    _verified_event, _ts, M9FPlanningError, CHECKPOINT_OFFSETS_SECONDS,
    MAX_CHECKPOINT_DELAY_SECONDS, MAX_SOURCE_AGE_SECONDS, CROSS_FIELDS,
)
from .macro_reaction_snapshot_v1 import build_reaction_snapshot, MacroReactionValidationError

MODEL = "SPOT_V4_MACRO_M9F_CHECKPOINT_DRYRUN_V1"
AUTHORITY = {"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"}


def evaluate_m9f_checkpoint_dryrun(
    event_state: Mapping[str, Any],
    *,
    checkpoint: str,
    as_of: datetime,
    btc_5m_source: Mapping[str, Any] | None,
    cross_observations: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Build M3 only in memory, when every source and checkpoint gate passes."""
    if checkpoint not in MAX_CHECKPOINT_DELAY_SECONDS:
        raise M9FPlanningError("CHECKPOINT_INVALID")
    point = _ts(as_of)
    def result(status: str, blockers: list[str], snapshot: dict[str,Any] | None = None):
        return {
            "schema":MODEL, "status":status,
            "event_id":event_state.get("event_id"),
            "checkpoint":checkpoint, "as_of_utc":point.isoformat(),
            "blockers":sorted(set(blockers)),
            "dryrun_m3_snapshot":snapshot,
            "m3_snapshot_published":False,
            "pointer_mutation":False,"network_call_count":0,
            **AUTHORITY,
        }
    if not _verified_event(event_state):
        return result("WAIT_OFFICIAL_ACTUAL",["OFFICIAL_M2_NOT_VERIFIED"])
    try:
        official_observed=_ts(event_state.get("observed_at"))
    except M9FPlanningError:
        return result("WAIT_OFFICIAL_ACTUAL",["OFFICIAL_M2_OBSERVED_AT_INVALID"])
    if official_observed>point:
        return result("WAIT_OFFICIAL_ACTUAL",["OFFICIAL_M2_FROM_FUTURE"])
    scheduled=_ts(event_state.get("scheduled_at_utc"))
    due=scheduled+timedelta(seconds=CHECKPOINT_OFFSETS_SECONDS[checkpoint])
    delay=(point-due).total_seconds()
    if delay<0:
        return result("NOT_DUE",["CHECKPOINT_NOT_DUE"])
    if delay>MAX_CHECKPOINT_DELAY_SECONDS[checkpoint]:
        return result("MISSED_NO_CAUSAL_SNAPSHOT",["CHECKPOINT_WINDOW_EXPIRED"])

    failures: list[str]=[]
    validated:dict[str,dict[str,Any]]={}
    for key in CROSS_FIELDS:
        raw=(cross_observations or {}).get(key)
        if not isinstance(raw,Mapping):
            failures.append(key.upper()+"_MISSING")
            continue
        try:
            validated[key]=normalize_market_observation(
                key,raw,as_of=point,
                max_age_seconds=MAX_SOURCE_AGE_SECONDS[checkpoint],
            )
        except M9FPlanningError as exc:
            failures.append(str(exc))

    btc=None
    if not isinstance(btc_5m_source,Mapping):
        failures.append("BTC_5M_SOURCE_MISSING")
    else:
        try:
            btc=project_btc_binance_5m_to_m3_evidence(btc_5m_source)
            captured=_ts(btc_5m_source.get("as_of"))
            max_age=MAX_SOURCE_AGE_SECONDS[checkpoint]
            if not 0<=(point-captured).total_seconds()<=max_age:
                failures.append("BTC_5M_CAPTURE_STALE_OR_LOOKAHEAD")
            for leg in (btc_5m_source.get("source_manifest") or {}).values():
                stamp=_ts(leg.get("source_observed_at"))
                retrieved=_ts(leg.get("retrieved_at"))
                if not (stamp<=retrieved<=captured<=point):
                    failures.append("BTC_5M_LEG_CAUSAL_ORDER_INVALID")
                elif (point-stamp).total_seconds()>max_age:
                    failures.append("BTC_5M_LEG_STALE")
        except (M9FBinanceSourceError,M9FPlanningError,ValueError,TypeError) as exc:
            failures.append("BTC_5M_INVALID:"+str(exc))
    if failures:
        return result("WAIT_SOURCE",failures)
    try:
        snapshot=build_reaction_snapshot(
            event_state,checkpoint=checkpoint,observed_at=point.isoformat(),
            btc_evidence=btc,cross_market_evidence=validated,
            technical_acceptance="UNRESOLVED",
        )
    except (MacroReactionValidationError, ValueError, TypeError) as exc:
        return result("WAIT_SOURCE",["M3_BUILDER_REJECTED:"+str(exc)])
    if snapshot.get("decision_authority")!="NONE" or snapshot.get("execution_effect")!="NONE":
        return result("WAIT_SOURCE",["M3_AUTHORITY_INVALID"])
    return result("DRYRUN_M3_BUILT_NOT_PUBLISHED",[],snapshot)