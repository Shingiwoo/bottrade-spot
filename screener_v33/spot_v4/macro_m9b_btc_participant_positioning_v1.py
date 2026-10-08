from __future__ import annotations
"""BTC Binance USD-M account/position ratios: participant proxy, not institutional flow."""
from datetime import UTC,datetime
from math import isfinite
from typing import Any,Mapping

SCHEMA="SPOT_V4_M9B_BTC_PARTICIPANT_POSITIONING_PROXY_V1"
MAX_AGE_SECONDS=2*3600
FIELDS={
 "global_accounts":"global_long_short",
 "top_trader_accounts":"top_trader_accounts",
 "top_trader_positions":"top_trader_positions",
}
def _number(x:Any)->float|None:
 if isinstance(x,bool):return None
 try:v=float(x)
 except (ValueError,TypeError,OverflowError):return None
 return v if isfinite(v) else None
def _datetime_ms(x:Any)->datetime|None:
 if isinstance(x,bool):return None
 try:
  i=int(x)
  if i<946684800000 or i>4102444800000:return None
  return datetime.fromtimestamp(i/1000,UTC)
 except (ValueError,OverflowError,OSError,TypeError):return None
def summarize_btc_participant_positioning_proxy(
 futures:Mapping[str,Any]|None,*,as_of:datetime
)->dict[str,Any]:
 if as_of.utcoffset() is None:raise ValueError("AS_OF_TIMEZONE_REQUIRED")
 cutoff=as_of.astimezone(UTC)
 f=futures if isinstance(futures,Mapping) else {}
 blockers=[]
 rows={}
 for label,field in FIELDS.items():
  original=f.get(field)
  source=original if isinstance(original,Mapping) else {}
  ratio=_number(source.get("long_short_ratio"))
  observed=_datetime_ms(source.get("timestamp"))
  age=(cutoff-observed).total_seconds() if observed is not None else None
  if source.get("status")!="COMPLETE" or ratio is None or ratio<=0 or ratio>100:
   blockers.append("POSITIONING_"+label.upper()+"_RATIO_MISSING")
  if age is None or not 0<=age<=MAX_AGE_SECONDS:
   blockers.append("POSITIONING_"+label.upper()+"_TIMESTAMP_STALE_OR_MISSING")
  long_fraction=_number(source.get("long_account"))
  short_fraction=_number(source.get("short_account"))
  if long_fraction is not None or short_fraction is not None:
   if (long_fraction is None or short_fraction is None
       or not 0<=long_fraction<=1 or not 0<=short_fraction<=1
       or abs((long_fraction+short_fraction)-1)>0.015
       or ratio is None or ratio<=0
       or abs(ratio-(long_fraction/short_fraction if short_fraction else 0))>0.1):
    blockers.append("POSITIONING_"+label.upper()+"_ACCOUNT_FRACTIONS_INVALID")
  rows[label]={
   "source_id":{
     "global_accounts":"BINANCE_USDM_GLOBAL_LONG_SHORT_ACCOUNT_RATIO_1H",
     "top_trader_accounts":"BINANCE_USDM_TOP_TRADER_ACCOUNT_RATIO_1H",
     "top_trader_positions":"BINANCE_USDM_TOP_TRADER_POSITION_RATIO_1H",
   }[label],
   "observed_at_utc":observed.isoformat() if observed else None,
   "source_age_seconds":age,
   "long_short_ratio":ratio if ratio is not None and ratio>0 else None,
   "reported_long_account_fraction":long_fraction,
   "reported_short_account_fraction":short_fraction,
   "population_definition":"BINANCE_ACCOUNT_SUBSET_NOT_VERIFIED_INSTITUTIONAL_IDENTITY",
  }
 oi=f.get("open_interest")
 oi=oi if isinstance(oi,Mapping) else {}
 history=oi.get("history_72h")
 history=history if isinstance(history,list) else []
 latest=history[-1] if history and isinstance(history[-1],Mapping) else {}
 oi_observed=_datetime_ms(latest.get("timestamp"))
 oi_age=(cutoff-oi_observed).total_seconds() if oi_observed else None
 oi_value=_number(oi.get("current_open_interest_value"))
 if (oi.get("status")!="COMPLETE" or oi_value is None or oi_value<=0
     or oi_age is None or not 0<=oi_age<=MAX_AGE_SECONDS):
  blockers.append("OI_SOURCE_VALUE_OR_TIME_UNAVAILABLE")
 history_value=_number(latest.get("open_interest_value"))
 if (history_value is None or history_value<=0 or oi_value is None
     or abs(history_value-oi_value)>max(0.01,oi_value*1e-6)):
  blockers.append("OI_LAST_HISTORY_VALUE_NOT_ALIGNED")
 if f.get("available") is not True:
  blockers.append("BINANCE_USDM_FUTURES_UNAVAILABLE")
 return {
  "schema":SCHEMA,
  "status":"PARTICIPANT_POSITIONING_PROXY_AVAILABLE" if not blockers else "WAIT_PARTICIPANT_POSITIONING_SOURCE",
  "source_origin":"EXISTING_SOP_BINANCE_USDM_1H_PUBLIC_ENDPOINTS",
  "source_observation_clock":"EXCHANGE_SERIES_TIMESTAMP",
  "positions":rows if not blockers else {},
  "open_interest_value_quote":oi_value if not blockers else None,
  "open_interest_observed_at_utc":oi_observed.isoformat() if oi_observed else None,
  "blockers":sorted(set(blockers)),
  "institutional_identity_verified":False,
  "etf_flow_verified":False,
  "capital_origin_verified":False,
  "derivatives_positioning_only":True,
  "m9b_institutional_context_auto_complete":False,
  "m9b_pre_pricing_auto_complete":False,
  "m9f_reaction_eligible":False,
  "decision_authority":"NONE",
  "execution_effect":"NONE",
 }