"""R2: read-only handoff of S6 regime and S7 location to R1 lifecycle."""
from __future__ import annotations

from collections.abc import Mapping
from research.bs_lane_lifecycle_context_r1 import evaluate as r1, utc

MODEL = "BS_LIFECYCLE_S6_S7_BRIDGE_R2"
S6 = "BS_COIN_STRUCTURE_GEOMETRY_S6_V1"
S7 = "BS_LOCATION_EVENT_S7_RESEARCH_V1"
REGIMES = {"UNKNOWN", "HORIZONTAL_RANGE", "ASCENDING_CHANNEL", "DESCENDING_CHANNEL",
           "ASCENDING_TREND", "DESCENDING_TREND", "ASCENDING_TRIANGLE",
           "DESCENDING_TRIANGLE", "SYMMETRICAL_COMPRESSION", "EXPANDING_STRUCTURE", "TRANSITION"}
LOCATIONS = {"UNCONFIRMED", "MID_RANGE", "AT_SUPPORT", "NEAR_SUPPORT",
             "AT_RESISTANCE", "INSIDE_ACTIVE_RESISTANCE", "BREAKOUT_ABOVE", "BREAKOUT_BELOW"}
STATUSES = {"PARENT_INVALID_OBSERVATION_ONLY", "EXECUTION_FAILED_WAIT_REENTRY",
            "LONG_COUNTERTREND_NOT_AUTHORIZED", "REFERENCE_RESISTANCE_OVERLAP_RECHECK",
            "RECHECK_EXISTING_QUALIFICATION_ONLY", "WAIT_REACTION_RESEARCH_ONLY",
            "WAIT_SOURCE_EVIDENCE_RESEARCH_ONLY"}

def bound(record, expected, signal, cutoff):
    if not isinstance(record, Mapping) or record.get("model") != expected or record.get("authority") != "RESEARCH_ONLY":
        raise ValueError("MODEL_OR_RESEARCH_AUTHORITY_MISMATCH")
    if record.get("symbol") != signal["symbol"] or record.get("generation_id") != signal["generation_id"]:
        raise ValueError("EXACT_GENERATION_MISMATCH")
    if utc(record.get("decision_cutoff")) > cutoff:
        raise ValueError("FUTURE_SOURCE_RECEIPT")
    safety = record.get("safety")
    if not isinstance(safety, Mapping):
        raise ValueError("SOURCE_SAFETY_REQUIRED")
    flags = ("ready_mutation", "paper_mutation", "telegram_mutation", "be_mutation", "live_order_change")
    if any(safety.get(k) is not False for k in flags):
        raise ValueError("SOURCE_SAFETY_VIOLATION")

def evaluate(signal, *, s6=None, s7=None, btc_timeframes=None):
    base = r1(signal, btc_timeframes=btc_timeframes)
    cutoff = utc(signal["ready_at"])
    if s7 is not None and s6 is None:
        raise ValueError("S7_WITHOUT_S6_CANNOT_BIND")
    observed = {"s6": "MISSING", "s7": "MISSING"}
    if s6 is not None:
        bound(s6, S6, signal, cutoff)
        if s6.get("timeframe") != "15m" or s6.get("primary_regime") not in REGIMES:
            raise ValueError("S6_15M_REGIME_INVALID")
        profile = s6.get("profile")
        if not isinstance(profile, Mapping) or not str(profile.get("profile_id") or "").startswith("EXPERIMENTAL_"):
            raise ValueError("S6_EXPERIMENTAL_PROFILE_REQUIRED")
        versions = s6.get("source_versions")
        if not isinstance(versions, list) or not versions or any(not isinstance(v, str) or not v for v in versions):
            raise ValueError("S6_CLOSED_BAR_SOURCE_VERSIONS_REQUIRED")
        if s6.get("preregistration") != "SYNTHETIC_EXPERIMENT_ONLY_NOT_CALIBRATED_FOR_PRODUCTION":
            raise ValueError("S6_PREREG_EXPERIMENT_ONLY_REQUIRED")
        if s6.get("global_market_regime_evaluated") is not False:
            raise ValueError("S6_IS_NOT_BTC_GLOBAL_CONTEXT")
        if not isinstance(s6.get("evidence"), Mapping):
            raise ValueError("S6_EVIDENCE_MISSING")
        if s6["primary_regime"] != "UNKNOWN":
            base["coin_timeframes"]["15m"]["regime"] = s6["primary_regime"]
            base["coin_timeframes"]["15m"]["regime_source"] = S6
        observed["s6"] = {"state": "EXPERIMENTAL_OBSERVATION", "regime": s6["primary_regime"],
                          "cutoff": s6["decision_cutoff"], "confidence": s6.get("confidence")}
    if s7 is not None:
        bound(s7, S7, signal, cutoff)
        if s7.get("lane") != base["lane"] or s7.get("price_source_tf") != "5m":
            raise ValueError("S7_LANE_OR_SOURCE_TF_MISMATCH")
        if utc(s7["decision_cutoff"]) < utc(s6["decision_cutoff"]):
            raise ValueError("S7_BEFORE_S6_GEOMETRY_AVAILABLE")
        if utc(s7.get("price_closed_at")) > utc(s7["decision_cutoff"]):
            raise ValueError("S7_UNCLOSED_PRICE_USED")
        if s7.get("structure_regime") != s6["primary_regime"]:
            raise ValueError("S7_S6_REGIME_MISMATCH")
        if s7.get("location") not in LOCATIONS or s7.get("research_status") not in STATUSES:
            raise ValueError("S7_LOCATION_OR_STATUS_UNRECOGNIZED")
        if s7.get("stop_or_tp_mutation") is not False or s7.get("global_macro_evaluated") is not False:
            raise ValueError("S7_UNAUTHORIZED_OWNER_MUTATION")
        events = s7.get("causal_events")
        if not isinstance(events, list): raise ValueError("S7_EVENTS_REQUIRED")
        for event in events:
            if not isinstance(event, Mapping) or event.get("source_tf") not in ("5m", "15m") or not event.get("source_version"):
                raise ValueError("S7_EVENT_SOURCE_INVALID")
            if utc(event.get("candle_close_at")) > utc(event.get("observed_at")) or utc(event["observed_at"]) > utc(s7["decision_cutoff"]):
                raise ValueError("S7_FUTURE_EVENT")
        base["coin_timeframes"]["5m"]["price_location"] = s7["location"]
        base["coin_timeframes"]["5m"]["location_source"] = S7
        observed["s7"] = {"state": "EXPERIMENTAL_OBSERVATION", "location": s7["location"],
                          "research_status": s7["research_status"], "parent_thesis": s7.get("parent_thesis"),
                          "child_failed": s7.get("latest_child_failed") is True,
                          "source_price_closed_at": s7["price_closed_at"], "event_count": len(events)}
        if s7["research_status"] in ("PARENT_INVALID_OBSERVATION_ONLY", "EXECUTION_FAILED_WAIT_REENTRY"):
            base["flags"].append("S7_FAILURE_NEEDS_CANONICAL_OWNER_RECHECK")
        if s6["primary_regime"] in ("HORIZONTAL_RANGE", "SYMMETRICAL_COMPRESSION") and s7["location"] == "MID_RANGE":
            base["flags"].append("RANGE_OR_COMPRESSION_MIDRANGE_OBSERVATION")
    # R1 already preserves UNKNOWN lifecycle phase/zone when no real source exists.
    fields = tuple(base["lane_timeframes"].values())
    base["lane_lifecycle_complete"] = all(all(base["coin_timeframes"][tf][key] != "UNKNOWN"
        for key in ("regime", "phase", "price_location")) for tf in fields)
    base["model"] = MODEL
    base["s6_s7_evidence"] = observed
    base["signal_revalidation"] = ("RECHECK_RECOMMENDED_RESEARCH_ONLY"
        if "S7_FAILURE_NEEDS_CANONICAL_OWNER_RECHECK" in base["flags"]
        else "NOT_PERFORMED_NO_POST_READY_LIFECYCLE_EVENT")
    return base
