"""Non-authoritative, causal timing recheck for Spot V4.

Consumes already-qualified evidence. NEVER promotes READY or bypasses risk gates.
Separate movement_stage (FRESH/CONTINUATION/REACCEL) from trading_lane.
No network, persistence, alert sending, or order effects.
"""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
from math import isfinite
from typing import Any, Mapping

MODEL = "SPOT_V4_TIMING_RECHECK_ADVISORY_V22"
SCHEMA_VERSION = "0.1.0"
LANES = {"FAST", "MEDIUM", "SWING"}
BLOCKED_STAGES = {"VERTICAL_CHASE", "FAILED_RECLAIM", "POST_EXPANSION_RETEST"}


def _m(v: Any) -> Mapping[str, Any]:
    return v if isinstance(v, Mapping) else {}


def _n(v: Any) -> float | None:
    try:
        return float(v) if v is not None and v != "" else None
    except (ValueError, TypeError):
        return None


def _dt(v: Any) -> datetime | None:
    if not v:
        return None
    try:
        t = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        if t.tzinfo is None:
            return None
        return t.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def timing_recheck(
    row: Mapping[str, Any],
    *,
    trading_lane: str,
    closed_bar_at: str | None = None,
    evaluated_at: str | None = None,
    evidence: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a read-only watch event, not a trading signal.

    `closed_bar_at` MUST refer to a verified closed primary-trigger candle:
    FAST 5M, MEDIUM 15M, SWING 1H. Missing finality degrades to
    MOMENTUM_OBSERVED, never RECHECK_ENTRY_NOW. `evaluated_at` is actual
    observation time, not backfilled event time. Both must be provided for
    a RECHECK event. Last known source candle must be recent (2x TF).
    """
    lane = str(trading_lane).upper()
    if lane not in LANES:
        raise ValueError("TRADING_LANE_REQUIRED_FAST_MEDIUM_SWING")
    e = _m(evidence)
    snap = _m(row.get("decision_snapshot"))
    rs = _m(row.get("relative_strength"))
    flow = _m(row.get("flow"))
    btc = _m(row.get("btc_context"))
    resistance = _m(row.get("support_resistance"))
    feasibility = _m(row.get("target_feasibility"))
    movement = str(row.get("candidate_stage") or "UNCLASSIFIED").upper()
    status = str(row.get("qualification_status") or "UNKNOWN").upper()
    reasons: list[str] = []
    event = "WAIT_SETUP"
    primary = {"FAST": "5M", "MEDIUM": "15M", "SWING": "1H"}[lane]
    bar = _dt(closed_bar_at)
    now = _dt(evaluated_at)
    max_age = {"FAST": 600, "MEDIUM": 1800, "SWING": 7200}[lane]
    freshness_ok = bool(bar and now and 0 <= (now - bar).total_seconds() <= max_age)

    if movement in BLOCKED_STAGES or status == "CHASE":
        event, reasons = "DO_NOT_CHASE", ["CHASE_OR_FAILED_STRUCTURE"]
    elif status == "INVALID":
        # Historical deep-pullback invalidation may coexist with new strength;
        # show it for discovery, but DO NOT override canonical INVALID.
        historical_only = bool(snap.get("deep_pullback_from_prior_expansion")
                               and not snap.get("structural_invalidation_broken")
                               and (snap.get("breakout_5m") or snap.get("reclaim_5m")))
        event = "MOMENTUM_OBSERVED" if historical_only else "DO_NOT_CHASE"
        reasons = ["HISTORICAL_INVALID_REQUIRES_FRESH_GENERATION" if historical_only
                   else "CURRENT_INVALID_SETUP"]
    elif str(btc.get("verdict") or "") == "FAIL":
        event, reasons = "WAIT_MARKET", ["BTC_CONTEXT_FAIL"]
    elif feasibility.get("status") == "BLOCKED_MATURE_ACTIVE_RESISTANCE":
        event, reasons = "WAIT_RESISTANCE", ["ACTIVE_RESISTANCE_HARD_BLOCK"]
    elif lane == "FAST" and (
        (risk := _n(feasibility.get("structural_risk_pct"))) is None
        or not isfinite(risk) or risk <= 0 or risk > 5.0
    ):
        event, reasons = "WAIT_RISK", ["STRUCTURAL_RISK_MISSING_OR_TOO_WIDE_FAST"]
    elif lane == "FAST":
        # Early advisory: do not require 1H trend + 4/6 15M EMA acceptance
        # solely to report a closed 5M breakout or micro-reclaim opportunity.
        # Those remain mandatory downstream wherever production requires them.
        breakout = snap.get("breakout_5m") is True
        shallow_reclaim = bool(snap.get("reclaim_5m") and _m(row.get("execution_5m")).get("micro_higher_low"))
        rs15 = _n(rs.get("rs_15m_vs_btc_pp"))
        buyer5 = _n(flow.get("taker_buy_ratio_5m_3bar"))
        vol5 = _n(flow.get("volume_ratio_5m"))
        has_persistence = (buyer5 is not None and buyer5 >= 0.52 and vol5 is not None and vol5 >= 1.2)
        room = _n(resistance.get("nearest_resistance_room_pct"))
        location_ok = bool(
            not (resistance.get("inside_active_resistance") is True and
                 _m(resistance.get("fast_resistance_authority")).get("state") != "BREAKOUT_ACCEPTED")
            and room is not None and room >= 4.0
        )
        # At this stage resistance may be challenged: notify momentum, but do
        # not label it RECHECK if there is no accepted breakout/location room.
        if breakout or shallow_reclaim:
            if not freshness_ok:
                event, reasons = "MOMENTUM_OBSERVED", ["UNVERIFIED_OR_STALE_5M_BAR"]
            elif not has_persistence:
                event, reasons = "MOMENTUM_OBSERVED", ["IMMEDIATE_BUYER_OR_RVOL_NOT_CONFIRMED"]
            elif rs15 is None or rs15 <= 0:
                event, reasons = "MOMENTUM_OBSERVED", ["FORWARD_RS_15M_NOT_POSITIVE"]
            elif not location_ok:
                event, reasons = "MOMENTUM_OBSERVED", ["NEAREST_SUPPLY_ROOM_OR_ACCEPTANCE_NOT_CONFIRMED"]
            else:
                event, reasons = "RECHECK_ENTRY_NOW", ["FRESH_5M_BREAKOUT_OR_SHALLOW_RECLAIM"]
        else:
            reasons = ["NO_FRESH_5M_TRIGGER"]
    elif lane == "MEDIUM":
        # These fields must come from medium-native closed 15M + 1H evidence,
        # never synthesized from FAST's 5M qualifier alone.
        if e.get("accepted_15m") is True and e.get("structure_1h_intact") is True:
            event = "RECHECK_ENTRY_NOW" if freshness_ok and e.get("flow_confirmed") is True and e.get("rs_positive") is True else "MOMENTUM_OBSERVED"
            reasons = ["MEDIUM_15M_ACCEPTANCE" if freshness_ok else "UNVERIFIED_OR_STALE_15M_BAR"]
        else:
            reasons = ["MEDIUM_15M_OR_1H_EVIDENCE_NOT_CONFIRMED"]
    else:
        if e.get("accepted_1h") is True and e.get("structure_4h_intact") is True:
            event = "RECHECK_ENTRY_NOW" if freshness_ok and e.get("flow_confirmed") is True and e.get("rs_positive") is True else "MOMENTUM_OBSERVED"
            reasons = ["SWING_1H_RECLAIM" if freshness_ok else "UNVERIFIED_OR_STALE_1H_BAR"]
        else:
            reasons = ["SWING_1H_OR_4H_EVIDENCE_NOT_CONFIRMED"]

    # Observations do not change existing decision_key, admission, or signal.
    symbol = str(row.get("symbol") or "").upper()
    episode = str(_m(row.get("fast_strength_context")).get("episode_id") or "NO_EPISODE")
    event_id = ("TA-" + sha256(f"{symbol}|{lane}|{movement}|{episode}|{closed_bar_at}|{event}".encode()).hexdigest()[:18]) if freshness_ok else None
    return {
        "model": MODEL, "schema_version": SCHEMA_VERSION,
        "symbol": symbol, "trading_lane": lane, "movement_stage": movement,
        "existing_qualification_status": status,
        "primary_trigger_timeframe": primary,
        "observed_at": evaluated_at, "verified_closed_bar_at": closed_bar_at if freshness_ok else None,
        "event": event, "reason_codes": reasons, "event_id": event_id,
        "message": "RECHECK NOW - NOT BUY" if event == "RECHECK_ENTRY_NOW" else "INFORMATION ONLY - NOT BUY",
        "decision_authority": "NONE", "execution_effect": "NONE", "shadow_only": True,
        "actionable_entry_shadow": False, "canonical_ready": False,
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False, "live_order_change": False,
    }