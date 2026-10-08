from __future__ import annotations

"""Descriptive FRED daily historical changes, no BTC price/signal forecast.

The observation timestamps remain calendar DAYS, not intraday ticks.
For yields the natural change unit is percentage points / basis points,
never "% return on yield". This module never derives ICE DXY from DTWEXBGS.
"""
from datetime import date
from typing import Any, Mapping
import math

MODEL="SPOT_V4_MACRO_FRED_DAILY_MOMENTUM_V1"
SPECS={
    "DGS2":("PERCENT_APY","PERCENTAGE_POINTS"),
    "DGS10":("PERCENT_APY","PERCENTAGE_POINTS"),
    "DTWEXBGS":("INDEX_POINTS","INDEX_POINTS"),
    "DCOILWTICO":("USD_PER_BARREL","USD_PER_BARREL"),
}
WINDOWS=(1,5,20)


class FredHistoricalMomentumError(ValueError):
    pass


def _safe_numeric(value: Any) -> float:
    if isinstance(value,bool):
        raise FredHistoricalMomentumError("BOOLEAN_VALUE_INVALID")
    try:
        v=float(value)
    except (ValueError,TypeError) as exc:
        raise FredHistoricalMomentumError("DAILY_NUMBER_INVALID") from exc
    if not math.isfinite(v):
        raise FredHistoricalMomentumError("DAILY_NUMBER_NOT_FINITE")
    return v


def summarize_fred_daily_history(
    series_id: str,
    history: Mapping[str,Any],
) -> dict[str,Any]:
    if series_id not in SPECS:
        raise FredHistoricalMomentumError("SERIES_NOT_ALLOWLISTED")
    if not isinstance(history,Mapping) or history.get("frequency")!="DAILY" or history.get("intraday_eligible") is not False:
        raise FredHistoricalMomentumError("FRED_DAILY_IDENTITY_REQUIRED")
    unit,delta_unit=SPECS[series_id]
    if history.get("unit")!=unit:
        raise FredHistoricalMomentumError("DAILY_UNIT_MISMATCH")
    raw=history.get("observations")
    if not isinstance(raw,list):
        raise FredHistoricalMomentumError("DAILY_OBSERVATIONS_REQUIRED")
    values=[]
    last_day=None
    for item in raw:
        if not isinstance(item,Mapping):
            raise FredHistoricalMomentumError("DAILY_OBSERVATION_ROW_INVALID")
        try:
            day=date.fromisoformat(str(item.get("date") or ""))
        except (ValueError,TypeError) as exc:
            raise FredHistoricalMomentumError("DAILY_OBSERVATION_DATE_INVALID") from exc
        if last_day is not None and day>=last_day:
            raise FredHistoricalMomentumError("DAILY_DATES_NOT_DESCENDING_UNIQUE")
        if history.get("vintage_as_of_date"):
            try:
                vintage=date.fromisoformat(str(history["vintage_as_of_date"]))
            except ValueError as exc:
                raise FredHistoricalMomentumError("VINTAGE_DATE_INVALID") from exc
            if day>vintage:
                raise FredHistoricalMomentumError("OBSERVATION_AFTER_VINTAGE")
        values.append((day,_safe_numeric(item.get("value"))))
        last_day=day
    if values and history.get("latest_observation_date")!=values[0][0].isoformat():
        raise FredHistoricalMomentumError("LATEST_DATE_MISMATCH")
    result={
        "schema":MODEL,"series_id":series_id,"frequency":"DAILY",
        "observation_count":len(values),
        "latest_observation_date":values[0][0].isoformat() if values else None,
        "value_unit":unit,"delta_unit":delta_unit,
        "windows":{},
        "forecast":None,"btc_signal":None,
        "m9f_reaction_eligible":False,
        "dxy_substitute":False,
        "decision_authority":"NONE",
    }
    for n in WINDOWS:
        if len(values)<n+1:
            result["windows"][str(n)]={
                "status":"INSUFFICIENT_OBSERVATIONS",
                "required":n+1,"available":len(values),
                "change":None,"change_basis_points":None,
                "change_pct":None,"direction":"UNDETERMINED",
            }
            continue
        latest=values[0][1]
        previous=values[n][1]
        change=latest-previous
        row={
            "status":"AVAILABLE",
            "from_date":values[n][0].isoformat(),
            "to_date":values[0][0].isoformat(),
            "observation_steps":n,
            "change":round(change,8),
            "direction":"RISING" if change>0 else "FALLING" if change<0 else "UNCHANGED",
            "change_basis_points":round(change*100,6) if unit=="PERCENT_APY" else None,
            # % on yields is intentionally undefined: use change in bps.
            "change_pct":(
                round((latest/previous-1)*100,6)
                if unit!="PERCENT_APY" and previous>0 else None
            ),
        }
        result["windows"][str(n)]=row
    return result