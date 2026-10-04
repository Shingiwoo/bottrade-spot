from __future__ import annotations

"""MACRO-M8 separated post-week accuracy audit.

The audit is evidence-only and immutable. It scores frozen weekly predictions
against post-week realized evidence by layer and never rewrites baseline,
events, reaction snapshots, revisions, READY, Paper, Telegram, BE or LIVE.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from .macro_baseline_v1 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    READY_EFFECT,
    validate_baseline,
)

MODEL="SPOT_V4_MACRO_ACCURACY_AUDIT_V1"
SCHEMA_VERSION="1.0.0"
REALIZED_MODEL="SPOT_V4_MACRO_POST_WEEK_REALIZED_V1"
DEFAULT_STATE_ROOT=Path("research/spot_v4_weekly_macro_context_v1")
LEGACY_STATE_BASENAME="spot_v4_macro_context_v1"
VERDICTS={"HIT","PARTIAL","MISS","INVALIDATED","UNAVAILABLE"}
DIRECTIONS={"UP","DOWN","FLAT","MIXED","UNAVAILABLE"}

METRIC_NAMES=(
 "DATA_FORECAST_ACCURACY","DATA_DIRECTION_ACCURACY","DATA_RANGE_ACCURACY",
 "SURPRISE_CLASS_ACCURACY","RATES_REACTION_ACCURACY","DXY_REACTION_ACCURACY",
 "OIL_OVERRIDE_ACCURACY","BTC_DIRECTION_ACCURACY",
 "BTC_IMMEDIATE_REACTION_ACCURACY","BTC_1H_REACTION_ACCURACY",
 "BTC_4H_REACTION_ACCURACY","REACTION_TIMING_ACCURACY",
 "BTC_TURNING_WINDOW_ACCURACY","BTC_MAGNITUDE_ACCURACY",
 "TECHNICAL_LEVEL_ACCURACY","SUPPORT_RESISTANCE_REACTION_ACCURACY",
 "ABSORPTION_CLASSIFICATION_ACCURACY","BTC_PATH_ACCURACY",
 "REFORECAST_DECISION_ACCURACY",
)
LAYER_METRICS={
 "DATA":("DATA_FORECAST_ACCURACY","DATA_DIRECTION_ACCURACY","DATA_RANGE_ACCURACY","SURPRISE_CLASS_ACCURACY"),
 "TRANSMISSION":("RATES_REACTION_ACCURACY","DXY_REACTION_ACCURACY","OIL_OVERRIDE_ACCURACY"),
 "BTC_REACTION":("BTC_DIRECTION_ACCURACY","BTC_IMMEDIATE_REACTION_ACCURACY","BTC_1H_REACTION_ACCURACY","BTC_4H_REACTION_ACCURACY","REACTION_TIMING_ACCURACY","BTC_TURNING_WINDOW_ACCURACY","BTC_MAGNITUDE_ACCURACY"),
 "TECHNICAL_PATH":("TECHNICAL_LEVEL_ACCURACY","SUPPORT_RESISTANCE_REACTION_ACCURACY","ABSORPTION_CLASSIFICATION_ACCURACY","BTC_PATH_ACCURACY","REFORECAST_DECISION_ACCURACY"),
}


class MacroAccuracyAuditError(ValueError):
    pass


class MacroAccuracyPublishError(RuntimeError):
    pass


@dataclass(frozen=True)
class AuditPublishResult:
    status:str
    audit_id:str
    content_hash:str
    audit_path:str
    idempotent:bool
    def as_dict(self)->dict[str,Any]:
        return {
          "status":self.status,"audit_id":self.audit_id,"content_hash":self.content_hash,
          "audit_path":self.audit_path,"idempotent":self.idempotent,
          "decision_authority":DECISION_AUTHORITY,"ready_effect":READY_EFFECT,
          "execution_effect":EXECUTION_EFFECT,
        }


def _canonical(v:Any)->str:
    return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str)


def _hash(prefix:str,v:Mapping[str,Any],n:int=24)->str:
    return prefix+hashlib.sha256(_canonical(v).encode()).hexdigest()[:n]


def content_hash(v:Mapping[str,Any])->str:
    row=dict(v); row.pop("content_hash",None)
    return hashlib.sha256(_canonical(row).encode()).hexdigest()


def _dt(v:Any)->datetime|None:
    if v in (None,""): return None
    try: d=v if isinstance(v,datetime) else datetime.fromisoformat(str(v).replace("Z","+00:00"))
    except ValueError: return None
    if d.tzinfo is None or d.utcoffset() is None: return None
    return d.astimezone(UTC)


def _num(v:Any)->float|None:
    if isinstance(v,bool) or v in (None,""): return None
    try: return float(v)
    except (TypeError,ValueError): return None


def _norm(v:Any)->Any:
    if isinstance(v,str): return v.strip().upper()
    if isinstance(v,list): return [_norm(x) for x in v]
    if isinstance(v,Mapping): return {str(k):_norm(x) for k,x in sorted(v.items())}
    return v


def _same(a:Any,b:Any)->bool:
    if a in (None,"",[],{}) or b in (None,"",[],{}): return False
    return _norm(a)==_norm(b)


def _direction_from_delta(actual:float|None, reference:float|None, tolerance:float=0.0)->str|None:
    if actual is None or reference is None: return None
    d=actual-reference
    if abs(d)<=abs(tolerance): return "FLAT"
    return "UP" if d>0 else "DOWN"


def _range_row(baseline:Mapping[str,Any],event_id:str)->dict[str,Any]:
    for raw in baseline.get("forecast_actual_ranges") or []:
        if isinstance(raw,Mapping) and str(raw.get("event_id") or "")==event_id:
            return dict(raw)
    return {}


def _scenario_row(baseline:Mapping[str,Any],event_id:str)->dict[str,Any]:
    for raw in baseline.get("surprise_scenarios") or []:
        if isinstance(raw,Mapping) and str(raw.get("event_id") or "")==event_id:
            return dict(raw)
    return {}


def _latest_official_event(rows:Sequence[Mapping[str,Any]],event_id:str,cutoff:datetime)->dict[str,Any]:
    eligible=[]
    for raw in rows:
        if str(raw.get("event_id") or "")!=event_id or raw.get("actual_verified") is not True:
            continue
        at=_dt(raw.get("observed_at"))
        if at and at<=cutoff: eligible.append((at,dict(raw)))
    eligible.sort(key=lambda x:x[0])
    return eligible[-1][1] if eligible else {}


def _metric_result(verdicts:Sequence[str])->dict[str,Any]:
    usable=[v for v in verdicts if v in {"HIT","PARTIAL","MISS","INVALIDATED"}]
    counts={k:sum(v==k for v in verdicts) for k in VERDICTS}
    if not usable:
        return {"status":"UNAVAILABLE","scored":0,"hit":0,"partial":0,"miss":0,"invalidated":0,"unavailable":counts["UNAVAILABLE"],"accuracy_pct":None}
    credit=counts["HIT"]+0.5*counts["PARTIAL"]
    return {
      "status":"SCORED","scored":len(usable),"hit":counts["HIT"],"partial":counts["PARTIAL"],
      "miss":counts["MISS"],"invalidated":counts["INVALIDATED"],"unavailable":counts["UNAVAILABLE"],
      "accuracy_pct":round(100.0*credit/len(usable),3),
    }


def _layer_status(metrics:Mapping[str,Mapping[str,Any]],names:Sequence[str])->dict[str,Any]:
    scored=[metrics[n] for n in names if metrics[n]["status"]=="SCORED"]
    return {
      "status":"SCORED" if scored else "UNAVAILABLE",
      "scored_metric_count":len(scored),
      "metric_count":len(names),
      "metrics":list(names),
      "combined_accuracy_pct":None,
      "combined_score_forbidden":True,
    }


def validate_realized_packet(packet:Mapping[str,Any],*,baseline:Mapping[str,Any])->dict[str,Any]:
    if not isinstance(packet,Mapping): raise MacroAccuracyAuditError("REALIZED_PACKET_MAPPING_REQUIRED")
    row=dict(packet)
    if row.get("schema")!=REALIZED_MODEL: raise MacroAccuracyAuditError("REALIZED_PACKET_SCHEMA_INVALID")
    if row.get("week_id")!=baseline.get("week_id"): raise MacroAccuracyAuditError("REALIZED_WEEK_ID_MISMATCH")
    at=_dt(row.get("observed_at"))
    until=_dt(baseline.get("valid_until"))
    if at is None: raise MacroAccuracyAuditError("REALIZED_OBSERVED_AT_INVALID")
    if until and at<until: raise MacroAccuracyAuditError("POST_WEEK_AUDIT_BEFORE_WEEK_END_FORBIDDEN")
    events=row.get("events")
    if not isinstance(events,list): raise MacroAccuracyAuditError("REALIZED_EVENTS_LIST_REQUIRED")
    manifest=row.get("source_manifest")
    if not isinstance(manifest,list) or not manifest: raise MacroAccuracyAuditError("REALIZED_SOURCE_MANIFEST_REQUIRED")
    for i,e in enumerate(events):
        if not isinstance(e,Mapping) or not e.get("event_id"):
            raise MacroAccuracyAuditError(f"REALIZED_EVENT_ID_REQUIRED:{i}")
        if not e.get("evidence_as_of"):
            raise MacroAccuracyAuditError(f"REALIZED_EVENT_EVIDENCE_AS_OF_REQUIRED:{i}")
        ev_at=_dt(e.get("evidence_as_of"))
        if ev_at is None or ev_at>at:
            raise MacroAccuracyAuditError(f"REALIZED_EVENT_EVIDENCE_TIME_INVALID:{i}")
    return row


def _cmp(expected:Any,actual:Any)->str:
    if expected in (None,"",[],{}) or actual in (None,"",[],{}):
        return "UNAVAILABLE"
    if _same(expected,actual):
        return "HIT"
    if isinstance(expected,list) and isinstance(actual,list):
        a={_canonical(_norm(x)) for x in expected}
        b={_canonical(_norm(x)) for x in actual}
        if a & b:
            return "PARTIAL"
    return "MISS"


def _range_verdict(low:Any,high:Any,actual:Any)->str:
    lo,hi,val=_num(low),_num(high),_num(actual)
    if lo is None or hi is None or val is None:
        return "UNAVAILABLE"
    if lo>hi:
        lo,hi=hi,lo
    return "HIT" if lo<=val<=hi else "MISS"


def _point_forecast_verdict(point:Any,tolerance:Any,actual:Any)->str:
    p,t,val=_num(point),_num(tolerance),_num(actual)
    if p is None or val is None:
        return "UNAVAILABLE"
    if t is None:
        return "UNAVAILABLE"
    return "HIT" if abs(val-p)<=abs(t) else "MISS"


def build_accuracy_audit(
    *,
    baseline:Mapping[str,Any],
    realized:Mapping[str,Any],
    event_states:Sequence[Mapping[str,Any]]=(),
    revisions:Sequence[Mapping[str,Any]]=(),
    generated_at:Any=None,
)->dict[str,Any]:
    base=validate_baseline(baseline,require_content_hash=("content_hash" in baseline))
    real=validate_realized_packet(realized,baseline=base)
    audit_at=_dt(generated_at) if generated_at is not None else datetime.now(UTC)
    if audit_at is None: raise MacroAccuracyAuditError("AUDIT_GENERATED_AT_INVALID")
    real_at=_dt(real.get("observed_at"))
    if real_at and audit_at<real_at: raise MacroAccuracyAuditError("AUDIT_BEFORE_REALIZED_PACKET_FORBIDDEN")

    per_event=[]
    metric_verdicts={name:[] for name in METRIC_NAMES}
    for raw in real.get("events") or []:
        obs=dict(raw); eid=str(obs["event_id"])
        forecast=_range_row(base,eid); scenario=_scenario_row(base,eid)
        official=_latest_official_event(event_states,eid,real_at or audit_at)
        official_actual=official.get("actual") if official else obs.get("actual")
        if official and obs.get("actual") not in (None,"") and _num(obs.get("actual"))!=_num(official_actual):
            raise MacroAccuracyAuditError(f"REALIZED_ACTUAL_CONFLICTS_OFFICIAL:{eid}")

        prior=official.get("previous_revised")
        if prior is None: prior=official.get("previous_original")
        if prior is None: prior=forecast.get("previous")
        actual_dir=_direction_from_delta(_num(official_actual),_num(prior),_num(forecast.get("direction_tolerance")) or 0.0)

        v={
          "DATA_FORECAST_ACCURACY":_point_forecast_verdict(forecast.get("point_forecast"),forecast.get("point_tolerance"),official_actual),
          "DATA_RANGE_ACCURACY":_range_verdict(forecast.get("low"),forecast.get("high"),official_actual),
          "DATA_DIRECTION_ACCURACY":_cmp(forecast.get("expected_direction"),actual_dir),
          "SURPRISE_CLASS_ACCURACY":_cmp(scenario.get("expected_surprise_class"),official.get("surprise_class") or obs.get("surprise_class")),
          "RATES_REACTION_ACCURACY":_cmp(scenario.get("predicted_yield_direction"),obs.get("actual_yield_direction")),
          "DXY_REACTION_ACCURACY":_cmp(scenario.get("predicted_dxy_direction"),obs.get("actual_dxy_direction")),
          "OIL_OVERRIDE_ACCURACY":_cmp(scenario.get("predicted_oil_override_state"),obs.get("actual_oil_override_state")),
          "BTC_DIRECTION_ACCURACY":_cmp(scenario.get("predicted_btc_direction"),obs.get("actual_btc_direction")),
          "BTC_IMMEDIATE_REACTION_ACCURACY":_cmp(scenario.get("predicted_btc_immediate_direction"),obs.get("actual_btc_immediate_direction")),
          "BTC_1H_REACTION_ACCURACY":_cmp(scenario.get("predicted_btc_1h_direction"),obs.get("actual_btc_1h_direction")),
          "BTC_4H_REACTION_ACCURACY":_cmp(scenario.get("predicted_btc_4h_direction"),obs.get("actual_btc_4h_direction")),
          "REACTION_TIMING_ACCURACY":_cmp(scenario.get("predicted_reaction_timing"),obs.get("actual_reaction_timing")),
          "BTC_TURNING_WINDOW_ACCURACY":_cmp(scenario.get("predicted_turning_window"),obs.get("actual_turning_window")),
          "BTC_MAGNITUDE_ACCURACY":_range_verdict(scenario.get("predicted_btc_magnitude_low_pct"),scenario.get("predicted_btc_magnitude_high_pct"),obs.get("actual_btc_magnitude_pct")),
          "TECHNICAL_LEVEL_ACCURACY":_cmp(scenario.get("predicted_technical_level"),obs.get("actual_technical_level")),
          "SUPPORT_RESISTANCE_REACTION_ACCURACY":_cmp(scenario.get("predicted_support_resistance_reaction"),obs.get("actual_support_resistance_reaction")),
          "ABSORPTION_CLASSIFICATION_ACCURACY":_cmp(scenario.get("predicted_absorption_classification"),obs.get("actual_absorption_classification")),
          "BTC_PATH_ACCURACY":(
              "INVALIDATED"
              if obs.get("path_invalidated") is True and scenario.get("predicted_btc_path") not in (None,"",[],{})
              else _cmp(scenario.get("predicted_btc_path"),obs.get("actual_btc_path"))
          ),
          "REFORECAST_DECISION_ACCURACY":_cmp(scenario.get("predicted_reforecast_decision"),obs.get("actual_reforecast_decision")),
        }
        for name,verdict in v.items(): metric_verdicts[name].append(verdict)

        scored=[x for x in v.values() if x!="UNAVAILABLE"]
        misses=[name for name,x in v.items() if x in {"MISS","PARTIAL","INVALIDATED"}]
        path_status=v["BTC_PATH_ACCURACY"]
        root_cause=obs.get("root_cause")
        if misses and not root_cause:
            root_cause="UNAVAILABLE"
        per_event.append({
          "event_id":eid,
          "event_state_id":official.get("event_state_id"),
          "predicted_actual_range":{"low":forecast.get("low"),"high":forecast.get("high")},
          "actual":official_actual,
          "forecast_error":(
             round(_num(official_actual)-((_num(forecast.get("low"))+_num(forecast.get("high")))/2.0),12)
             if _num(official_actual) is not None and _num(forecast.get("low")) is not None and _num(forecast.get("high")) is not None else None
          ),
          "predicted_dxy_direction":scenario.get("predicted_dxy_direction"),
          "actual_dxy_direction":obs.get("actual_dxy_direction"),
          "predicted_yield_direction":scenario.get("predicted_yield_direction"),
          "actual_yield_direction":obs.get("actual_yield_direction"),
          "predicted_btc_path":scenario.get("predicted_btc_path"),
          "actual_btc_path":obs.get("actual_btc_path"),
          "path_status":path_status,
          "root_cause":root_cause,
          "metric_verdicts":v,
          "scored_metric_count":len(scored),
          "evidence_as_of":obs.get("evidence_as_of"),
          "source_refs":list(obs.get("source_refs") or []),
        })

    metrics={name:_metric_result(metric_verdicts[name]) for name in METRIC_NAMES}
    layers={layer:_layer_status(metrics,names) for layer,names in LAYER_METRICS.items()}
    identity={
      "baseline_id":base.get("baseline_id"),"baseline_hash":base.get("content_hash"),
      "week_id":base.get("week_id"),"realized_packet_id":real.get("realized_packet_id"),
      "realized_observed_at":real.get("observed_at"),
      "revision_hashes":[r.get("content_hash") for r in revisions if isinstance(r,Mapping)],
    }
    audit={
      "schema":MODEL,"schema_version":SCHEMA_VERSION,"audit_id":_hash("MAA-",identity),
      "generated_at":audit_at.isoformat().replace("+00:00","Z"),
      "week_id":base.get("week_id"),"baseline_id":base.get("baseline_id"),
      "baseline_content_hash":base.get("content_hash"),
      "realized_packet_id":real.get("realized_packet_id"),
      "realized_observed_at":real.get("observed_at"),
      "revision_ids":[r.get("revision_id") for r in revisions if isinstance(r,Mapping)],
      "revision_content_hashes":[r.get("content_hash") for r in revisions if isinstance(r,Mapping)],
      "event_count":len(per_event),"events":per_event,"metrics":metrics,"layers":layers,
      "overall_accuracy_pct":None,"overall_score_forbidden":True,
      "hindsight_rewriting":0,
      "baseline_mutation":False,"revision_mutation":False,
      "source_manifest":list(real.get("source_manifest") or []),
      "decision_authority":DECISION_AUTHORITY,"ready_effect":READY_EFFECT,
      "execution_effect":EXECUTION_EFFECT,
    }
    audit["content_hash"]=content_hash(audit)
    return audit


def _atomic(path:Path,payload:Mapping[str,Any])->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(dict(payload),indent=2,sort_keys=True,ensure_ascii=False,default=str)+"\n")
    os.replace(tmp,path)


def _immutable(path:Path,payload:Mapping[str,Any])->bool:
    path.parent.mkdir(parents=True,exist_ok=True)
    raw=_canonical(payload)+"\n"
    try: fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o644)
    except FileExistsError:
        existing=json.loads(path.read_text())
        if _canonical(existing)!=_canonical(dict(payload)):
            raise MacroAccuracyPublishError(f"IMMUTABLE_COLLISION:{path}")
        return False
    with os.fdopen(fd,"w") as fh:
        fh.write(raw); fh.flush(); os.fsync(fh.fileno())
    return True


def publish_accuracy_audit(audit:Mapping[str,Any],*,state_root:Path|str=DEFAULT_STATE_ROOT)->AuditPublishResult:
    root=Path(state_root)
    if LEGACY_STATE_BASENAME in root.resolve().parts: raise MacroAccuracyPublishError("LEGACY_MACRO_NAMESPACE_FORBIDDEN")
    if audit.get("schema")!=MODEL or audit.get("schema_version")!=SCHEMA_VERSION:
        raise MacroAccuracyPublishError("AUDIT_SCHEMA_INVALID")
    if audit.get("overall_accuracy_pct") is not None or audit.get("overall_score_forbidden") is not True:
        raise MacroAccuracyPublishError("COMBINED_ACCURACY_SCORE_FORBIDDEN")
    if audit.get("hindsight_rewriting")!=0 or audit.get("baseline_mutation") is not False or audit.get("revision_mutation") is not False:
        raise MacroAccuracyPublishError("HINDSIGHT_MUTATION_FORBIDDEN")
    if audit.get("decision_authority")!="NONE" or audit.get("ready_effect")!="NONE" or audit.get("execution_effect")!="NONE":
        raise MacroAccuracyPublishError("AUDIT_AUTHORITY_INVALID")
    supplied=audit.get("content_hash")
    if not supplied or supplied!=content_hash(audit): raise MacroAccuracyPublishError("AUDIT_CONTENT_HASH_INVALID")
    aid=str(audit.get("audit_id") or "")
    if not aid: raise MacroAccuracyPublishError("AUDIT_ID_REQUIRED")
    path=root/"accuracy_audits"/f"{aid}.json"
    created=_immutable(path,audit)
    _atomic(root/"latest_accuracy_audit.json",audit)
    return AuditPublishResult("ACCURACY_AUDIT_PUBLISHED",aid,str(supplied),str(path),not created)


__all__=[
 "MODEL","SCHEMA_VERSION","REALIZED_MODEL","METRIC_NAMES","LAYER_METRICS",
 "MacroAccuracyAuditError","MacroAccuracyPublishError","AuditPublishResult",
 "validate_realized_packet","build_accuracy_audit","publish_accuracy_audit",
]
