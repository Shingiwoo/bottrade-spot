from __future__ import annotations

"""Lane regime + causal remaining-move compatibility for Spot V4.

S7 consumes the already-produced S6 timing state, exact Phase-2 market context,
S2/S3 HTF structure evidence, and Phase-6 qualification risk/location evidence.

It does not create Lane, targets, READY, or orders. Lane objective bands are
calibration semantics only:
- MEDIUM: ~20-40% capture objective
- SWING: ~50-100%+ capture objective

They are never implemented as crude hard room thresholds.
"""

from collections import Counter
from datetime import UTC, datetime
import math
from typing import Any, Mapping


MODEL = "SPOT_V4_LANE_REGIME_REMAINING_MOVE_V1"
SCHEMA_VERSION = "1.0.0"
TIMING_MODEL = "SPOT_V4_LANE_ENTRY_TIMING_V1"
MARKET_MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
EVIDENCE_MODEL = "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"
QUALIFICATION_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"

DECISION_AUTHORITY = "RESEARCH_REGIME_ROOM_ONLY"
EXECUTION_EFFECT = "NONE"
LANES = frozenset({"MEDIUM", "SWING"})

LANE_CALIBRATION = {
    "MEDIUM": {
        "horizon": "1_2_DAYS",
        "capture_objective_pct": [20.0, 40.0],
    },
    "SWING": {
        "horizon": "UP_TO_7_DAYS",
        "capture_objective_pct": [50.0, 100.0],
    },
}

MIN_ACTIVE_MOVE_PCT = 4.0
MIN_REWARD_RISK = 2.0

EXCEPTIONAL_RESILIENCE_CLASSES = frozenset({
    "COUNTER_MARKET_LEADER",
    "DEFENSIVE_OUTPERFORMER",
})
EXCEPTIONAL_CONFIRMATION_STATES = frozenset({
    "TACTICAL_5M_15M",
    "CONFIRMED_WITH_1H",
})


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: Any) -> str | None:
    dt = _parse_dt(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _index_opportunity(
    state: Mapping[str, Any] | None,
    *,
    duplicate_error: str,
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in ((state or {}).get("contexts") or []):
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            continue
        if oid in result:
            raise ValueError(duplicate_error)
        result[oid] = dict(row)
    return result


def _index_exact(
    state: Mapping[str, Any] | None,
    *,
    duplicate_error: str,
) -> dict[tuple[str, str], dict[str, Any]]:
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for row in ((state or {}).get("contexts") or []):
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        if not oid or not gid:
            continue
        key = (oid, gid)
        if key in result:
            raise ValueError(duplicate_error)
        result[key] = dict(row)
    return result


def _usdt_trends(market: Mapping[str, Any]) -> dict[str, Any]:
    usdt = market.get("usdt_d") if isinstance(market.get("usdt_d"), Mapping) else {}
    frames = usdt.get("usdt_d_frames") if isinstance(usdt.get("usdt_d_frames"), Mapping) else {}

    def trend(tf: str) -> str:
        frame = frames.get(tf) if isinstance(frames.get(tf), Mapping) else {}
        return str(frame.get("trend") or "UNKNOWN").upper()

    return {
        "available": usdt.get("usdt_d_available") is True,
        "transition": str(usdt.get("usdt_d_transition_state") or "IMMATURE"),
        "trend_15m": trend("15m"),
        "trend_1h": trend("1h"),
        "trend_4h": trend("4h"),
        "policy": usdt.get("usdt_d_riskoff_policy"),
    }


def _exceptional_independent_strength(market: Mapping[str, Any]) -> dict[str, Any]:
    rs = market.get("relative_strength") if isinstance(market.get("relative_strength"), Mapping) else {}
    resilience = (
        market.get("market_pressure_resilience")
        if isinstance(market.get("market_pressure_resilience"), Mapping)
        else {}
    )
    memory = (
        market.get("market_pressure_resilience_memory")
        if isinstance(market.get("market_pressure_resilience_memory"), Mapping)
        else {}
    )

    active_class = str(resilience.get("resilience_class") or "")
    active_confirmation = str(resilience.get("confirmation_state") or "")
    memory_state = str(memory.get("state") or "")
    memory_class = str(memory.get("resilience_class") or "")
    memory_confirmation = str(memory.get("confirmation_state") or "")

    resilience_ok = bool(
        (
            active_class in EXCEPTIONAL_RESILIENCE_CLASSES
            and active_confirmation in EXCEPTIONAL_CONFIRMATION_STATES
        )
        or (
            memory_state in {"ACTIVE", "RECENT_PROVEN"}
            and memory_class in EXCEPTIONAL_RESILIENCE_CLASSES
            and memory_confirmation in EXCEPTIONAL_CONFIRMATION_STATES
        )
    )

    rs_1h = _float(rs.get("coin_vs_btc_1h_pct_points"))
    rs_4h = _float(rs.get("coin_vs_btc_4h_pct_points"))
    slope_15m = _float(rs.get("rs_slope_15m_pp"))
    slope_1h = _float(rs.get("rs_slope_1h_pp"))

    rs_level_ok = bool(
        rs_1h is not None
        and rs_4h is not None
        and rs_1h > 0.0
        and rs_4h > 0.0
    )
    slope_ok = bool(
        (slope_1h is not None and slope_1h >= 0.0)
        or (slope_15m is not None and slope_15m > 0.0)
    )
    passed = bool(resilience_ok and rs_level_ok and slope_ok)
    return {
        "passed": passed,
        "resilience_ok": resilience_ok,
        "rs_level_ok": rs_level_ok,
        "rs_slope_ok": slope_ok,
        "active_resilience_class": active_class or None,
        "active_confirmation_state": active_confirmation or None,
        "memory_state": memory_state or None,
        "memory_resilience_class": memory_class or None,
        "memory_confirmation_state": memory_confirmation or None,
        "rs_1h_vs_btc_pp": rs_1h,
        "rs_4h_vs_btc_pp": rs_4h,
        "rs_slope_15m_pp": slope_15m,
        "rs_slope_1h_pp": slope_1h,
    }


def _regime_compatibility(
    *,
    lane: str,
    side: str,
    market: Mapping[str, Any],
) -> dict[str, Any]:
    btc = market.get("btc") if isinstance(market.get("btc"), Mapping) else {}
    btc_state = str(btc.get("btc_stress_state") or "INSUFFICIENT").upper()
    usdt = _usdt_trends(market)
    exceptional = _exceptional_independent_strength(market)

    if side != "LONG":
        return {
            "state": "NOT_APPLIED_NON_LONG",
            "compatible": True,
            "btc_state": btc_state,
            "usdt_d": usdt,
            "exceptional_independent_strength": exceptional,
            "reason_codes": ["S7_SPOT_LONG_REGIME_POLICY_NOT_APPLIED_TO_NON_LONG"],
        }

    confirmed_usdt_up = bool(
        usdt["transition"] == "CONFIRMED_UP"
        or (usdt["trend_15m"] == "UP" and usdt["trend_1h"] == "UP")
    )
    confirmed_usdt_down = bool(
        usdt["transition"] == "CONFIRMED_DOWN"
        or (usdt["trend_15m"] == "DOWN" and usdt["trend_1h"] == "DOWN")
    )
    risk_off = bool(
        btc_state == "STRESS"
        or (btc_state == "WEAK" and confirmed_usdt_up)
    )
    supportive = bool(
        btc_state in {"STRONG", "NEUTRAL"}
        and (confirmed_usdt_down or not usdt["available"] or not confirmed_usdt_up)
    )

    if risk_off:
        if lane == "SWING":
            return {
                "state": "RISK_OFF_FAIL_CLOSED_SWING",
                "compatible": False,
                "btc_state": btc_state,
                "usdt_d": usdt,
                "exceptional_independent_strength": exceptional,
                "reason_codes": [
                    "SWING_LONG_STANDARD_CONTINUATION_RISK_OFF_FAIL_CLOSED",
                    "REVERSAL_TRANSITION_REQUIRES_NEW_CONFIRMATION",
                ],
            }
        if exceptional["passed"]:
            return {
                "state": "RISK_OFF_EXCEPTIONAL_MEDIUM",
                "compatible": True,
                "btc_state": btc_state,
                "usdt_d": usdt,
                "exceptional_independent_strength": exceptional,
                "reason_codes": [
                    "MEDIUM_RISK_OFF_EXCEPTION_ALLOWED_BY_CONFIRMED_INDEPENDENT_STRENGTH",
                    "EXPECTATION_AND_SIZING_SHOULD_REMAIN_REDUCED",
                ],
            }
        return {
            "state": "RISK_OFF_WAIT_MEDIUM",
            "compatible": False,
            "btc_state": btc_state,
            "usdt_d": usdt,
            "exceptional_independent_strength": exceptional,
            "reason_codes": [
                "MEDIUM_RISK_OFF_REQUIRES_EXCEPTIONAL_INDEPENDENT_STRENGTH",
            ],
        }

    if supportive:
        return {
            "state": "SUPPORTIVE",
            "compatible": True,
            "btc_state": btc_state,
            "usdt_d": usdt,
            "exceptional_independent_strength": exceptional,
            "reason_codes": ["BTC_MARKET_REGIME_SUPPORTIVE_FOR_LANE"],
        }

    return {
        "state": "MIXED_CAUTION",
        "compatible": True,
        "btc_state": btc_state,
        "usdt_d": usdt,
        "exceptional_independent_strength": exceptional,
        "reason_codes": [
            "MARKET_REGIME_MIXED_SELECTIVE_ROTATION_ONLY",
            "RELATIVE_STRENGTH_AND_FLOW_MUST_REMAIN_CONFIRMED",
        ],
    }


def _resistance_price(zone: Mapping[str, Any] | None) -> float | None:
    if not isinstance(zone, Mapping):
        return None
    for key in ("bottom", "price", "top"):
        value = _float(zone.get(key))
        if value is not None and value > 0:
            return value
    return None


def _add_level(
    levels: list[dict[str, Any]],
    *,
    price: Any,
    timeframe: str,
    source: str,
    entry: float,
    metadata: Mapping[str, Any] | None = None,
) -> None:
    value = _float(price)
    if value is None or value <= entry:
        return
    room = (value / entry - 1.0) * 100.0
    levels.append({
        "price": value,
        "timeframe": timeframe,
        "source": source,
        "room_pct": round(room, 6),
        "metadata": dict(metadata or {}),
    })


def _remaining_move(
    *,
    lane: str,
    qualification: Mapping[str, Any],
    evidence: Mapping[str, Any],
    market: Mapping[str, Any],
) -> dict[str, Any]:
    entry = _float(qualification.get("candidate_entry_reference"))
    risk_policy = qualification.get("risk_policy") if isinstance(qualification.get("risk_policy"), Mapping) else {}
    execution_risk = _float(
        risk_policy.get("execution_structural_risk_pct")
        or qualification.get("selected_structural_risk_pct")
    )
    calibration = dict(LANE_CALIBRATION[lane])
    base: dict[str, Any] = {
        "entry_reference": entry,
        "execution_risk_pct": execution_risk,
        "minimum_active_move_pct": MIN_ACTIVE_MOVE_PCT,
        "minimum_reward_risk": MIN_REWARD_RISK,
        "calibration": calibration,
        "calibration_is_hard_gate": False,
        "hard_threshold_20_or_50_used": False,
        "levels": [],
        "nearest_structural_room_pct": None,
        "furthest_confirmed_room_pct": None,
        "reward_risk_to_nearest": None,
        "room_state": "WAIT_EVIDENCE",
        "usable": False,
        "objective_alignment": "UNKNOWN",
        "reason_codes": [],
    }
    if entry is None or entry <= 0 or execution_risk is None or execution_risk <= 0:
        base["reason_codes"] = ["ENTRY_OR_EXECUTION_RISK_INVALID"]
        return base

    levels: list[dict[str, Any]] = []
    active_gate = (
        qualification.get("active_resistance_gate")
        if isinstance(qualification.get("active_resistance_gate"), Mapping)
        else {}
    )
    nearest_ltf = (
        active_gate.get("nearest_resistance")
        if isinstance(active_gate.get("nearest_resistance"), Mapping)
        else None
    )
    if nearest_ltf:
        _add_level(
            levels,
            price=_resistance_price(nearest_ltf),
            timeframe=str(nearest_ltf.get("timeframe") or "15m").lower(),
            source="PHASE6_ACTIVE_RESISTANCE",
            entry=entry,
            metadata={
                "state": active_gate.get("state"),
                "accepted_breakout_or_reclaim": active_gate.get("accepted_breakout_or_reclaim"),
            },
        )

    native = evidence.get("native_htf_structure") if isinstance(evidence.get("native_htf_structure"), Mapping) else {}
    timeframes = native.get("timeframes") if isinstance(native.get("timeframes"), Mapping) else {}
    relevant = ("1h", "4h") if lane == "MEDIUM" else ("4h", "1d")
    for tf in relevant:
        snap = timeframes.get(tf) if isinstance(timeframes.get(tf), Mapping) else {}
        sr = snap.get("support_demand") if isinstance(snap.get("support_demand"), Mapping) else {}
        resistance = sr.get("nearest_resistance") if isinstance(sr.get("nearest_resistance"), Mapping) else None
        if resistance:
            _add_level(
                levels,
                price=_resistance_price(resistance),
                timeframe=tf,
                source="S2_NATIVE_HTF_RESISTANCE",
                entry=entry,
                metadata={
                    "inside_active_resistance": sr.get("inside_active_resistance"),
                    "causal_boundary_verified": sr.get("causal_boundary_verified"),
                },
            )

    coin = market.get("coin_context") if isinstance(market.get("coin_context"), Mapping) else {}
    from_4h_high = _float(coin.get("from_4h_high_pct"))
    latest_market_price = _float(coin.get("latest_closed_5m_price"))
    if (
        from_4h_high is not None
        and from_4h_high < 0
        and latest_market_price is not None
        and latest_market_price > 0
        and (1.0 + from_4h_high / 100.0) > 0
    ):
        proxy_price = latest_market_price / (1.0 + from_4h_high / 100.0)
        _add_level(
            levels,
            price=proxy_price,
            timeframe="4h",
            source="PHASE2_CAUSAL_4H_HIGH_PROXY",
            entry=entry,
            metadata={"from_4h_high_pct": from_4h_high},
        )

    # Deduplicate near-identical price levels while preserving the closest
    # causal source ordering.
    levels.sort(key=lambda item: (item["price"], item["timeframe"], item["source"]))
    deduped: list[dict[str, Any]] = []
    for level in levels:
        if deduped and abs(level["price"] / deduped[-1]["price"] - 1.0) <= 0.0005:
            continue
        deduped.append(level)
    base["levels"] = deduped

    if not deduped:
        base["room_state"] = "WAIT_STRUCTURAL_ROOM_EVIDENCE"
        base["reason_codes"] = ["NO_CAUSAL_OVERHEAD_STRUCTURE_AVAILABLE"]
        return base

    nearest = deduped[0]
    furthest = deduped[-1]
    nearest_room = float(nearest["room_pct"])
    furthest_room = float(furthest["room_pct"])
    rr = nearest_room / execution_risk if execution_risk > 0 else None
    base["nearest_level"] = nearest
    base["furthest_level"] = furthest
    base["nearest_structural_room_pct"] = nearest_room
    base["furthest_confirmed_room_pct"] = furthest_room
    base["reward_risk_to_nearest"] = round(rr, 6) if rr is not None else None

    objective_floor = float(calibration["capture_objective_pct"][0])
    if furthest_room >= objective_floor:
        alignment = "WITHIN_OR_ABOVE_OBJECTIVE_BAND"
    elif furthest_room >= MIN_ACTIVE_MOVE_PCT:
        alignment = "BELOW_OBJECTIVE_BAND_BUT_NOT_HARD_REJECT"
    else:
        alignment = "BELOW_MINIMUM_ACTIVE_MOVE"
    base["objective_alignment"] = alignment

    if nearest_room + 1e-12 < MIN_ACTIVE_MOVE_PCT:
        base["room_state"] = "NO_USABLE_ROOM"
        base["reason_codes"] = [
            "NEAREST_CAUSAL_RESISTANCE_BELOW_4PCT_ACTIVE_MOVE",
            "OBJECTIVE_BAND_NOT_USED_AS_HARD_GATE",
        ]
        return base
    if rr is None or rr + 1e-12 < MIN_REWARD_RISK:
        base["room_state"] = "NO_USABLE_RR_TO_FIRST_OBSTACLE"
        base["reason_codes"] = [
            "NEAREST_CAUSAL_RESISTANCE_BELOW_2R",
            "OBJECTIVE_BAND_NOT_USED_AS_HARD_GATE",
        ]
        return base

    base["usable"] = True
    base["room_state"] = (
        "USABLE_OBJECTIVE_ALIGNED"
        if alignment == "WITHIN_OR_ABOVE_OBJECTIVE_BAND"
        else "USABLE_BELOW_OBJECTIVE_CALIBRATION"
    )
    base["reason_codes"] = [
        "CAUSAL_REMAINING_MOVE_USABLE",
        "FIRST_OBSTACLE_AT_LEAST_4PCT_AND_2R",
        "LANE_OBJECTIVE_BAND_CALIBRATION_ONLY",
    ]
    return base


def _classify(
    timing: Mapping[str, Any],
    *,
    market: Mapping[str, Any] | None,
    evidence: Mapping[str, Any] | None,
    qualification: Mapping[str, Any] | None,
    evaluated_at: datetime,
) -> dict[str, Any]:
    lane = str(timing.get("lane") or "").upper()
    side = str(timing.get("side") or "LONG").upper()
    if side == "BUY":
        side = "LONG"
    elif side == "SELL":
        side = "SHORT"

    base = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "opportunity_id": timing.get("opportunity_id"),
        "generation_id": timing.get("generation_id"),
        "market_context_id": timing.get("market_context_id"),
        "symbol": timing.get("symbol"),
        "side": side,
        "lane": lane or None,
        "evaluated_at": _iso(evaluated_at),
        "timing_status": timing.get("timing_status"),
        "timing_entry_window_open": timing.get("entry_window_open") is True,
        "regime_compatibility": None,
        "remaining_move": None,
        "compatibility_status": "WAIT_INTEGRITY",
        "compatible": False,
        "reason_codes": [],
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if lane not in LANES:
        base["compatibility_status"] = "OUT_OF_SCOPE"
        base["reason_codes"] = ["S7_MEDIUM_SWING_ONLY"]
        return base

    m = market if isinstance(market, Mapping) else {}
    e = evidence if isinstance(evidence, Mapping) else {}
    q = qualification if isinstance(qualification, Mapping) else {}
    oid = str(timing.get("opportunity_id") or "")
    gid = str(timing.get("generation_id") or "")
    mcid = str(timing.get("market_context_id") or "")

    if (
        not m
        or str(m.get("opportunity_id") or "") != oid
        or str(m.get("market_context_id") or "") != mcid
        or m.get("context_complete") is not True
        or m.get("causal_boundary_verified") is not True
    ):
        base["compatibility_status"] = "WAIT_MARKET_CONTEXT"
        base["reason_codes"] = ["EXACT_CAUSAL_MARKET_CONTEXT_MISSING_OR_MISMATCH"]
        return base
    if (
        not e
        or str(e.get("generation_id") or "") != gid
        or str(e.get("market_context_id") or "") != mcid
    ):
        base["compatibility_status"] = "WAIT_HTF_EVIDENCE"
        base["reason_codes"] = ["EXACT_GENERATION_HTF_EVIDENCE_MISSING_OR_MISMATCH"]
        return base
    if (
        not q
        or str(q.get("generation_id") or "") != gid
        or str(q.get("market_context_id") or "") != mcid
    ):
        base["compatibility_status"] = "WAIT_QUALIFICATION"
        base["reason_codes"] = ["EXACT_QUALIFICATION_MISSING_OR_MISMATCH"]
        return base

    regime = _regime_compatibility(lane=lane, side=side, market=m)
    remaining = _remaining_move(
        lane=lane,
        qualification=q,
        evidence=e,
        market=m,
    )
    base["regime_compatibility"] = regime
    base["remaining_move"] = remaining

    if timing.get("entry_window_open") is not True:
        base["compatibility_status"] = "WAIT_ENTRY_TIMING"
        base["reason_codes"] = [
            str(timing.get("timing_status") or "S6_ENTRY_TIMING_NOT_READY")
        ]
        return base
    if regime.get("compatible") is not True:
        base["compatibility_status"] = "WAIT_REGIME"
        base["reason_codes"] = list(regime.get("reason_codes") or ["REGIME_NOT_COMPATIBLE"])
        return base
    if remaining.get("usable") is not True:
        base["compatibility_status"] = "WAIT_REMAINING_MOVE"
        base["reason_codes"] = list(remaining.get("reason_codes") or ["REMAINING_MOVE_NOT_USABLE"])
        return base

    base["compatible"] = True
    base["compatibility_status"] = "LANE_REGIME_ROOM_COMPATIBLE"
    base["reason_codes"] = [
        *list(regime.get("reason_codes") or []),
        *list(remaining.get("reason_codes") or []),
    ]
    return base


def build_lane_regime_remaining_move_registry(
    *,
    timing_state: Mapping[str, Any],
    market_context_state: Mapping[str, Any],
    qualification_evidence_state: Mapping[str, Any],
    qualification_state: Mapping[str, Any],
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    if str(timing_state.get("model") or "") != TIMING_MODEL:
        raise ValueError("S7_TIMING_MODEL_MISMATCH")
    if str(market_context_state.get("model") or "") != MARKET_MODEL:
        raise ValueError("S7_MARKET_MODEL_MISMATCH")
    if str(qualification_evidence_state.get("model") or "") != EVIDENCE_MODEL:
        raise ValueError("S7_EVIDENCE_MODEL_MISMATCH")
    if str(qualification_state.get("model") or "") != QUALIFICATION_MODEL:
        raise ValueError("S7_QUALIFICATION_MODEL_MISMATCH")

    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    for label, state in (
        ("TIMING", timing_state),
        ("MARKET", market_context_state),
        ("EVIDENCE", qualification_evidence_state),
        ("QUALIFICATION", qualification_state),
    ):
        stamp = _parse_dt(state.get("evaluated_at") or state.get("observed_at"))
        if stamp is None:
            raise ValueError(f"S7_{label}_TIME_MISSING")
        age = (now - stamp).total_seconds()
        if age < -1.0:
            raise ValueError(f"S7_{label}_FROM_FUTURE")
        if age > float(upstream_max_age_minutes) * 60.0:
            raise ValueError(f"S7_{label}_STALE")

    market = _index_opportunity(
        market_context_state,
        duplicate_error="S7_MARKET_OPPORTUNITY_DUPLICATE",
    )
    evidence = _index_exact(
        qualification_evidence_state,
        duplicate_error="S7_EVIDENCE_IDENTITY_DUPLICATE",
    )
    qualification = _index_exact(
        qualification_state,
        duplicate_error="S7_QUALIFICATION_IDENTITY_DUPLICATE",
    )

    contexts: list[dict[str, Any]] = []
    for raw in timing_state.get("contexts") or []:
        if not isinstance(raw, Mapping):
            continue
        oid = str(raw.get("opportunity_id") or "")
        gid = str(raw.get("generation_id") or "")
        contexts.append(
            _classify(
                raw,
                market=market.get(oid),
                evidence=evidence.get((oid, gid)),
                qualification=qualification.get((oid, gid)),
                evaluated_at=now,
            )
        )

    contexts.sort(key=lambda row: (str(row.get("symbol") or ""), str(row.get("opportunity_id") or "")))
    statuses = Counter(str(row.get("compatibility_status") or "UNKNOWN") for row in contexts)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "counts": {
            "contexts": len(contexts),
            "compatible": sum(row.get("compatible") is True for row in contexts),
            "statuses": dict(sorted(statuses.items())),
        },
        "lane_calibration": {
            lane: {
                **value,
                "hard_gate": False,
            }
            for lane, value in LANE_CALIBRATION.items()
        },
        "remaining_move_contract": {
            "primary_question": "CAUSAL_REMAINING_MOVE_FROM_PROPOSED_ENTRY",
            "first_obstacle_minimum_active_move_pct": MIN_ACTIVE_MOVE_PCT,
            "first_obstacle_minimum_reward_risk": MIN_REWARD_RISK,
            "objective_bands_are_fixed_room_gates": False,
            "hard_medium_20pct_gate": False,
            "hard_swing_50pct_gate": False,
        },
        "regime_contract": {
            "MEDIUM": "RISK_OFF_EXCEPTION_ONLY_WITH_CONFIRMED_INDEPENDENT_STRENGTH",
            "SWING": "STANDARD_LONG_CONTINUATION_FAIL_CLOSED_IN_RISK_OFF",
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "contexts": contexts,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_lane_regime_remaining_move_registry",
]
