from __future__ import annotations

"""R3 ONLY: horizontal / ascending / descending 15m corridor verification.

Diagnostic after S3/S6: no triangles, macro, breakout/entry, TP or SL.
Use original independent pivot confirmation clocks; only CLOSED bar data <= T0.
No thresholds fitted to signal outcomes.
"""

from dataclasses import dataclass
from typing import Any, Mapping
from math import isfinite

import pandas as pd

from research.bs_coin_structure_regime_s6 import (
    ResearchGeometryProfile, classify_coin_structure, _closed, _time,
)

THREE = frozenset({"HORIZONTAL_RANGE", "ASCENDING_CHANNEL", "DESCENDING_CHANNEL"})
MODEL = "BS_R3_THREE_RANGING_T0_CORRIDOR_AUDIT_V1"
SAFETY = {
    "authority": "RESEARCH_ONLY",
    "ready_mutation": False, "paper_mutation": False,
    "telegram_mutation": False, "be_mutation": False,
    "live_order_change": False, "stop_widening": False,
    "macro_owner_change": False, "market_outcome_used": False,
    "other_structure_classification_changed": False,
}


def audit_three_ranges_t0(
    *, symbol: str, generation_id: str,
    decision_cutoff: Any, closed_15m: pd.DataFrame,
    confirmed_5x5: list[Mapping[str, Any]],
    profile: ResearchGeometryProfile,
) -> dict[str, Any]:
    """Measure whether S6's three range *candidates* remain coherent at T0.

    A 3+3 anchor OLS fit alone does not certify that closes after the two
    lines became knowable were confined by the projected boundaries.
    Reports a descriptive cross/no-cross, not a trading veto/confirmation.
    """
    decision=_time(decision_cutoff)
    data=_closed(closed_15m, decision,generation_id,"15m")
    base=classify_coin_structure(
        symbol=symbol,timeframe="15m",generation_id=generation_id,
        decision_cutoff=decision,closed_bars=data,
        confirmed_anchors=confirmed_5x5,profile=profile,
        event_receipts=[],
    )
    out={
        "model":MODEL, "safety":dict(SAFETY), "symbol":symbol,
        "generation_id":generation_id,"decision_cutoff":decision.isoformat(),
        "profile_id":profile.profile_id,
        "classifier_ranging_label":base["primary_regime"] if base["primary_regime"] in THREE else None,
        "classifier_ranging_status":(
            "THREE_RANGE_GEOMETRY_CANDIDATE" if base["primary_regime"] in THREE else
            "S6_UNKNOWN" if base["primary_regime"]=="UNKNOWN" else "OTHER_SHAPE_OUT_OF_SCOPE"
        ),
        "verified_range_at_t0":False,"range_observation":"NOT_ESTABLISHED",
        "range_label_at_t0":None,"latest_closed_price":None,
        "position_fraction_of_corridor":None,
        "relative_position":"UNAVAILABLE",
        "upper_at_t0":None,"lower_at_t0":None,
        "width_at_t0_pct":None,
        "last_both_boundaries_known_at":None,
        "post_boundary_confirmation_closed_bars":0,
        "post_confirmation_close_breach_count":0,
        "first_post_confirmation_breach_at":None,
        "fit_diagnostics":base["confidence"],
        "source_tv_parity_certified":False,
        "decision_authority":"NONE",
    }
    if data.empty or base["primary_regime"] not in THREE:
        return out
    g=base.get("geometry")
    if g is None or g["intersection_or_degenerate"] or not g["residual_fit_valid"]:
        return out
    upper,lower=g["upper"],g["lower"]
    if upper["touch_count"]<profile.min_touch_per_side or lower["touch_count"]<profile.min_touch_per_side:
        raise ValueError("GEOMETRIC_ANCHORS_INSUFFICIENT")
    last_confirm=max(
        _time(upper["anchors"][-1]["available_at"]),
        _time(lower["anchors"][-1]["available_at"]),
    )
    if last_confirm>decision:
        raise ValueError("FUTURE_CORRIDOR_BOUNDARY_CONFIRMATION")
    boundary_upper=float(g["upper_now"])
    boundary_lower=float(g["lower_now"])
    if not (isfinite(boundary_upper) and isfinite(boundary_lower)
            and boundary_upper>boundary_lower>0):
        raise ValueError("INVALID_PROJECTED_CURRENT_BOUNDARY")
    close=float(data.iloc[-1]["close"])
    width=boundary_upper-boundary_lower
    frac=(close-boundary_lower)/width
    out.update({
        "latest_closed_price":close,
        "position_fraction_of_corridor":round(frac,7),
        "relative_position":(
            "ABOVE_UPPER" if frac>1 else "BELOW_LOWER" if frac<0 else
            "INSIDE_CURRENT_CORRIDOR"
        ),
        "upper_at_t0":boundary_upper, "lower_at_t0":boundary_lower,
        "width_at_t0_pct":round(float(g["width_now_pct"]),7),
        "last_both_boundaries_known_at":last_confirm.isoformat(),
    })
    # Only audit closed prices strictly *after both* 5-right swing confirmations,
    # not retroactively pretend a fitted line was known at an earlier candle.
    post=data.loc[data["close_time"]>last_confirm]
    out["post_boundary_confirmation_closed_bars"]=len(post)
    breaches=[]
    for i,row in post.iterrows():
        high_line=upper["intercept_price"]+upper["slope_price_per_bar"]*int(i)
        low_line=lower["intercept_price"]+lower["slope_price_per_bar"]*int(i)
        if high_line<=low_line or float(row["close"])>high_line or float(row["close"])<low_line:
            breaches.append(row["close_time"].isoformat())
    out["post_confirmation_close_breach_count"]=len(breaches)
    out["first_post_confirmation_breach_at"]=breaches[0] if breaches else None
    if len(post)==0:
        out["range_observation"]="NO_POST_CONFIRMATION_CLOSED_BAR"
    elif out["relative_position"]!="INSIDE_CURRENT_CORRIDOR":
        out["range_observation"]="LATEST_CLOSED_PRICE_OUTSIDE_CORRIDOR"
    elif breaches:
        out["range_observation"]="POST_CONFIRMATION_CLOSED_PRICE_BOUNDARY_BREACH"
    else:
        out["range_observation"]="CLOSED_PRICE_CORRIDOR_CONSISTENT_ASOF_T0"
        out["range_label_at_t0"]=base["primary_regime"]
        out["verified_range_at_t0"]=True
    return out
