from __future__ import annotations

"""Research-only Market Context adapter for Unified Opportunity Phase 2.

Consumes SPOT_V4_UNIFIED_OPPORTUNITY_V1 and attaches point-in-time causal
BTC, USDT.D, coin and relative-strength telemetry keyed by the existing
opportunity_id.  It does not create or mutate opportunity identity/provenance,
strategy, entry, READY, paper signals, Telegram, BE handoff or live orders.
"""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from copy import deepcopy
import hashlib
import math
from pathlib import Path
from typing import Any, Mapping

from screener_v33.spot_v4.current_macro_context_v1 import macro_context_ref

from screener_v33.spot_v4.causal_market_context_v1 import (
    btc_context,
    load_usdt_history,
    macro_regime,
    market_features,
    usdt_context_at,
)

MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
SCHEMA_VERSION = "1.7.0"
UPSTREAM_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_V1"
EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "NONE"

STRATEGY_MUTATION = False
READY_MUTATION = False
PAPER_MUTATION = False
TELEGRAM_MUTATION = False
BE_MUTATION = False
LIVE_ORDER_CHANGE = False

USDTD_TELEMETRY_ONLY_POLICY = "NOT_APPLIED_TELEMETRY_ONLY_V1"


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: Any) -> str:
    dt = _parse_dt(value)
    if dt is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return dt.isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _snapshot_id(opportunity_id: str, observed_at: datetime) -> str:
    raw = f"{MODEL}|{opportunity_id}|{_iso(observed_at)}".encode("utf-8")
    return "MC-" + hashlib.sha256(raw).hexdigest()[:20]


def _verify_cutoff(value: Any, observed_at: datetime, field: str) -> None:
    if value in (None, ""):
        return
    stamp = _parse_dt(value)
    if stamp is None:
        raise ValueError(f"UNIFIED_MARKET_CONTEXT_TIMESTAMP_INVALID:{field}")
    if stamp > observed_at:
        raise ValueError(f"UNIFIED_MARKET_CONTEXT_FUTURE_SOURCE:{field}")


def _relative_strength_from_features(
    coin: Mapping[str, Any],
    btc: Mapping[str, Any],
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "coin_ret_5m_pct": coin.get("ret_5m_pct"),
        "coin_ret_15m_pct": coin.get("ret_15m_pct"),
        "coin_ret_15m_prev_pct": coin.get("ret_15m_prev_pct"),
        "coin_ret_1h_pct": coin.get("ret_1h_pct"),
        "coin_ret_1h_prev_pct": coin.get("ret_1h_prev_pct"),
        "coin_ret_4h_pct": coin.get("ret_4h_pct"),
        "coin_ret_4h_prev_pct": coin.get("ret_4h_prev_pct"),
        "coin_ret_24h_pct": coin.get("ret_24h_pct"),
        "coin_closed_bar_cutoff_at": coin.get("closed_bar_cutoff_at"),
    }
    for label, coin_key, btc_key in (
        ("5m", "ret_5m_pct", "btc_ret_5m_pct"),
        ("15m", "ret_15m_pct", "btc_ret_15m_pct"),
        ("1h", "ret_1h_pct", "btc_ret_1h_pct"),
        ("4h", "ret_4h_pct", "btc_ret_4h_pct"),
        ("24h", "ret_24h_pct", "btc_ret_24h_pct"),
    ):
        coin_return = _float(coin.get(coin_key))
        btc_return = _float(btc.get(btc_key))
        result[f"coin_vs_btc_{label}_pct_points"] = (
            coin_return - btc_return
            if coin_return is not None and btc_return is not None
            else None
        )

    for label in ("5m", "15m", "1h"):
        rs_value = _float(result.get(f"coin_vs_btc_{label}_pct_points"))
        result[f"relative_strength_{label}_state"] = (
            "OUTPERFORMING"
            if rs_value is not None and rs_value > 0.0
            else "UNDERPERFORMING"
            if rs_value is not None and rs_value < 0.0
            else "FLAT_OR_UNKNOWN"
        )

    for label in ("15m", "1h", "4h"):
        current = _float(result.get(f"coin_vs_btc_{label}_pct_points"))
        coin_prev = _float(coin.get(f"ret_{label}_prev_pct"))
        btc_prev = _float(btc.get(f"btc_ret_{label}_prev_pct"))
        previous = (
            coin_prev - btc_prev
            if coin_prev is not None and btc_prev is not None
            else None
        )
        result[f"coin_vs_btc_{label}_prev_pct_points"] = previous
        result[f"rs_slope_{label}_pp"] = (
            current - previous
            if current is not None and previous is not None
            else None
        )

    rs_1h = _float(result.get("coin_vs_btc_1h_pct_points"))
    result["relative_strength_1h_state"] = (
        "OUTPERFORMING"
        if rs_1h is not None and rs_1h > 0.0
        else "UNDERPERFORMING"
        if rs_1h is not None and rs_1h < 0.0
        else "FLAT_OR_UNKNOWN"
    )
    result["relative_strength_complete"] = all(
        result.get(key) is not None
        for key in (
            "coin_vs_btc_15m_pct_points",
            "coin_vs_btc_1h_pct_points",
            "coin_vs_btc_4h_pct_points",
        )
    )
    result["relative_strength_multi_horizon_complete"] = all(
        result.get(key) is not None
        for key in (
            "coin_vs_btc_15m_pct_points",
            "coin_vs_btc_1h_pct_points",
            "coin_vs_btc_4h_pct_points",
            "coin_vs_btc_24h_pct_points",
            "rs_slope_15m_pp",
            "rs_slope_1h_pp",
            "rs_slope_4h_pp",
        )
    )
    return result

def _context_completeness(
    *,
    btc: Mapping[str, Any],
    usdt: Mapping[str, Any],
    strength: Mapping[str, Any],
    coin: Mapping[str, Any],
) -> dict[str, Any]:
    """Return required-vs-telemetry completeness without promoting USDT.D.

    USDT.D remains observable market context. When its declared policy is
    NOT_APPLIED_TELEMETRY_ONLY_V1 it cannot turn an otherwise complete causal
    context into WAIT_CONTEXT.
    """
    core_complete = bool(
        btc.get("btc_context_complete")
        and strength.get("relative_strength_complete")
        and coin.get("closed_bar_cutoff_at")
    )
    usdt_complete = bool(usdt.get("usdt_d_context_complete"))
    usdt_policy = str(usdt.get("usdt_d_riskoff_policy") or "")
    usdt_gate_applied = usdt_policy != USDTD_TELEMETRY_ONLY_POLICY
    complete = bool(
        core_complete
        and (usdt_complete if usdt_gate_applied else True)
    )
    return {
        "context_complete": complete,
        "core_context_complete": core_complete,
        "telemetry_context_complete": bool(core_complete and usdt_complete),
        "usdt_d_gate_applied": usdt_gate_applied,
        "usdt_d_policy": usdt_policy or None,
        "required_components": [
            "BTC",
            "COIN_CLOSED_BAR",
            "RELATIVE_STRENGTH",
        ] + (["USDT.D"] if usdt_gate_applied else []),
        "telemetry_only_components": (
            ["USDT.D"] if not usdt_gate_applied else []
        ),
    }



def _usdt_shadow_quality(
    *,
    side: Any,
    btc: Mapping[str, Any],
    usdt: Mapping[str, Any],
    strength: Mapping[str, Any],
) -> dict[str, Any]:
    """Non-authoritative quality label for forward evidence only."""

    direction = str(side or "LONG").upper()
    frames = usdt.get("usdt_d_frames") if isinstance(usdt.get("usdt_d_frames"), Mapping) else {}
    f15 = frames.get("15m") if isinstance(frames.get("15m"), Mapping) else {}
    f1h = frames.get("1h") if isinstance(frames.get("1h"), Mapping) else {}
    t15 = str(f15.get("trend") or "UNKNOWN")
    t1h = str(f1h.get("trend") or "UNKNOWN")
    btc_state = str(btc.get("btc_stress_state") or "INSUFFICIENT")
    rs_state = str(strength.get("relative_strength_1h_state") or "FLAT_OR_UNKNOWN")

    label = "NEUTRAL"
    reason = "NO_STRONG_ALIGNMENT"
    if not usdt.get("usdt_d_available"):
        label = "UNAVAILABLE"
        reason = str(usdt.get("usdt_d_unavailable_reason") or "USDTD_UNAVAILABLE")
    elif t15 == "UNKNOWN" or t1h == "UNKNOWN":
        label = "IMMATURE"
        reason = "USDTD_15M_OR_1H_IMMATURE"
    elif t15 != t1h and "UNKNOWN" not in {t15, t1h}:
        label = "MIXED"
        reason = "USDTD_15M_1H_DISAGREE"
    elif direction == "LONG":
        if (
            t15 == t1h == "UP"
            and btc_state in {"WEAK", "STRESS"}
            and rs_state == "UNDERPERFORMING"
        ):
            label = "STRONG_OPPOSITION"
            reason = "LONG_USDTD_UP_BTC_WEAK_RS_WEAK"
        elif (
            t15 == t1h == "DOWN"
            and btc_state in {"NEUTRAL", "STRONG"}
            and rs_state == "OUTPERFORMING"
        ):
            label = "ALIGNED"
            reason = "LONG_USDTD_DOWN_BTC_OK_RS_STRONG"
    elif direction == "SHORT":
        if (
            t15 == t1h == "DOWN"
            and btc_state == "STRONG"
            and rs_state == "OUTPERFORMING"
        ):
            label = "STRONG_OPPOSITION"
            reason = "SHORT_USDTD_DOWN_BTC_STRONG_RS_STRONG"
        elif (
            t15 == t1h == "UP"
            and btc_state in {"WEAK", "STRESS"}
            and rs_state == "UNDERPERFORMING"
        ):
            label = "ALIGNED"
            reason = "SHORT_USDTD_UP_BTC_WEAK_RS_WEAK"

    return {
        "model": "SPOT_V4_USDTD_SHADOW_QUALITY_V1",
        "label": label,
        "reason": reason,
        "side": direction,
        "btc_state": btc_state,
        "relative_strength_1h_state": rs_state,
        "usdt_d_15m_trend": t15,
        "usdt_d_1h_trend": t1h,
        "usdt_d_transition_state": usdt.get("usdt_d_transition_state"),
        "would_block_if_promoted": False,
        "promotion_retired": True,
        "replaced_by": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2",
        "decision_authority": "NONE",
        "ready_mutation": False,
        "execution_effect": "NONE",
    }


PRESSURE_TIMEFRAME_WEIGHTS = {"5m": 0.50, "15m": 0.30, "1h": 0.20}
PRESSURE_HOLD_TOLERANCE_PCT = {"5m": 0.10, "15m": 0.20, "1h": 0.35}
PRESSURE_TRACKING_RS_TOLERANCE_PP = {"5m": 0.10, "15m": 0.15, "1h": 0.25}


def _market_pressure_resilience_v2(
    *,
    btc: Mapping[str, Any],
    usdt: Mapping[str, Any],
    strength: Mapping[str, Any],
) -> dict[str, Any]:
    """Describe how a coin responds when BTC and USDT.D create risk-off pressure.

    This is ranking telemetry only. It never blocks a candidate and has no
    READY/entry/execution authority. 5M is primary for early response,
    15M is tactical confirmation and 1H is context confirmation.
    """

    frames = (
        usdt.get("usdt_d_frames")
        if isinstance(usdt.get("usdt_d_frames"), Mapping)
        else {}
    )
    response_scores = {
        "RISING_AGAINST_PRESSURE": 100.0,
        "HOLDING_AGAINST_PRESSURE": 82.0,
        "DECLINING_LESS_THAN_BTC": 65.0,
        "TRACKING_BTC": 45.0,
        "UNDERPERFORMING_BTC": 20.0,
    }
    by_timeframe: dict[str, dict[str, Any]] = {}
    weighted_score = 0.0
    used_weight = 0.0
    risk_off_frames: list[str] = []

    for label in ("5m", "15m", "1h"):
        frame = frames.get(label) if isinstance(frames.get(label), Mapping) else {}
        btc_return = _float(btc.get(f"btc_ret_{label}_pct"))
        coin_return = _float(strength.get(f"coin_ret_{label}_pct"))
        rs_pp = _float(strength.get(f"coin_vs_btc_{label}_pct_points"))
        usdt_trend = str(frame.get("trend") or "UNKNOWN")
        ready = bool(frame.get("ready"))

        if btc_return is None or coin_return is None or rs_pp is None or not ready:
            pressure_state = "INSUFFICIENT"
            response_state = "INSUFFICIENT"
        elif btc_return < 0.0 and usdt_trend == "UP":
            pressure_state = "RISK_OFF"
            risk_off_frames.append(label)
            hold_tol = PRESSURE_HOLD_TOLERANCE_PCT[label]
            tracking_tol = PRESSURE_TRACKING_RS_TOLERANCE_PP[label]
            if coin_return > hold_tol:
                response_state = "RISING_AGAINST_PRESSURE"
            elif abs(coin_return) <= hold_tol:
                response_state = "HOLDING_AGAINST_PRESSURE"
            elif rs_pp > tracking_tol:
                response_state = "DECLINING_LESS_THAN_BTC"
            elif abs(rs_pp) <= tracking_tol:
                response_state = "TRACKING_BTC"
            else:
                response_state = "UNDERPERFORMING_BTC"

            weight = PRESSURE_TIMEFRAME_WEIGHTS[label]
            weighted_score += weight * response_scores[response_state]
            used_weight += weight
        elif btc_return > 0.0 and usdt_trend == "DOWN":
            pressure_state = "RISK_ON"
            response_state = "RISK_ON_NOT_RESILIENCE_TEST"
        elif btc_return < 0.0:
            pressure_state = "BTC_ONLY_PRESSURE"
            response_state = "PARTIAL_PRESSURE_CONTEXT"
        elif usdt_trend == "UP":
            pressure_state = "USDTD_ONLY_PRESSURE"
            response_state = "PARTIAL_PRESSURE_CONTEXT"
        else:
            pressure_state = "MIXED_OR_NEUTRAL"
            response_state = "NO_RISK_OFF_TEST"

        by_timeframe[label] = {
            "btc_return_pct": btc_return,
            "usdt_d_trend": usdt_trend,
            "usdt_d_ready": ready,
            "coin_return_pct": coin_return,
            "coin_vs_btc_pp": rs_pp,
            "pressure_state": pressure_state,
            "response_state": response_state,
        }

    score = round(weighted_score / used_weight, 4) if used_weight > 0 else None
    if score is None:
        resilience_class = "NOT_TESTED_RISK_OFF"
    elif score >= 85.0:
        resilience_class = "COUNTER_MARKET_LEADER"
    elif score >= 72.0:
        resilience_class = "DEFENSIVE_OUTPERFORMER"
    elif score >= 55.0:
        resilience_class = "RELATIVE_OUTPERFORMER"
    elif score >= 35.0:
        resilience_class = "MARKET_FOLLOWER"
    else:
        resilience_class = "UNDERPERFORMER"

    if risk_off_frames == ["5m"]:
        confirmation_state = "EARLY_5M_ONLY"
    elif "1h" in risk_off_frames:
        confirmation_state = "CONFIRMED_WITH_1H"
    elif "5m" in risk_off_frames and "15m" in risk_off_frames:
        confirmation_state = "TACTICAL_5M_15M"
    elif risk_off_frames:
        confirmation_state = "PARTIAL_PRESSURE"
    else:
        confirmation_state = "NO_RISK_OFF_PRESSURE"

    return {
        "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2",
        "schema_version": "2.0.0",
        "primary_timeframe": "5m",
        "confirmation_timeframes": ["15m", "1h"],
        "resilience_class": resilience_class,
        "resilience_score": score,
        "confirmation_state": confirmation_state,
        "risk_off_frames": risk_off_frames,
        "timeframes": by_timeframe,
        "ranking_hint_only": True,
        "hard_gate": False,
        "decision_authority": "NONE",
        "used_for_decision": False,
        "ready_mutation": False,
        "execution_effect": "NONE",
    }


RESILIENCE_MEMORY_TTL_MINUTES = {
    "EARLY_5M_ONLY": 20.0,
    "TACTICAL_5M_15M": 45.0,
    "PARTIAL_PRESSURE": 30.0,
    "CONFIRMED_WITH_1H": 120.0,
}
RESILIENCE_MEMORY_DEFAULT_TTL_MINUTES = 30.0
RESILIENCE_BADGE_CLASSES = {
    "COUNTER_MARKET_LEADER",
    "DEFENSIVE_OUTPERFORMER",
    "RELATIVE_OUTPERFORMER",
}


def _resilience_memory_source(
    row: Mapping[str, Any],
) -> dict[str, Any] | None:
    memory = (
        row.get("market_pressure_resilience_memory")
        if isinstance(row.get("market_pressure_resilience_memory"), Mapping)
        else {}
    )
    if memory.get("last_proven_at") and memory.get("resilience_class"):
        return dict(memory)

    resilience = (
        row.get("market_pressure_resilience")
        if isinstance(row.get("market_pressure_resilience"), Mapping)
        else {}
    )
    klass = str(resilience.get("resilience_class") or "")
    risk_frames = list(resilience.get("risk_off_frames") or [])
    observed_at = row.get("observed_at")
    if (
        klass in RESILIENCE_BADGE_CLASSES
        and risk_frames
        and observed_at
        and resilience.get("resilience_score") is not None
    ):
        confirmation = str(resilience.get("confirmation_state") or "PARTIAL_PRESSURE")
        return {
            "state": "ACTIVE",
            "first_proven_at": observed_at,
            "last_proven_at": observed_at,
            "age_minutes": 0.0,
            "ttl_minutes": RESILIENCE_MEMORY_TTL_MINUTES.get(
                confirmation, RESILIENCE_MEMORY_DEFAULT_TTL_MINUTES
            ),
            "resilience_class": klass,
            "resilience_score": resilience.get("resilience_score"),
            "confirmation_state": confirmation,
            "risk_off_frames": risk_frames,
            "timeframes": deepcopy(resilience.get("timeframes") or {}),
        }
    return None


def apply_resilience_memory(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> dict[str, Any]:
    """Persist recent proven BTC-downside resilience with bounded hysteresis.

    A new risk-off test that no longer qualifies invalidates memory immediately.
    Neutral/risk-on refreshes retain the most recent qualifying observation only
    for the confirmation-specific TTL. This is research/presentation telemetry
    only and never changes READY, qualification or execution authority.
    """

    observed = _parse_dt(current_state.get("observed_at"))
    if observed is None:
        raise ValueError("CURRENT_MARKET_CONTEXT_OBSERVED_AT_INVALID")

    prior_by_symbol: dict[str, Mapping[str, Any]] = {}
    for raw in ((prior_state or {}).get("contexts") or []):
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        if not symbol:
            continue
        existing = prior_by_symbol.get(symbol)
        if existing is None:
            prior_by_symbol[symbol] = raw
            continue
        old_dt = _parse_dt(existing.get("observed_at"))
        new_dt = _parse_dt(raw.get("observed_at"))
        if new_dt is not None and (old_dt is None or new_dt > old_dt):
            prior_by_symbol[symbol] = raw

    active = recent = invalidated = expired = 0
    for row in current_state.get("contexts") or []:
        if not isinstance(row, dict):
            continue
        symbol = str(row.get("symbol") or "").upper()
        resilience = (
            row.get("market_pressure_resilience")
            if isinstance(row.get("market_pressure_resilience"), Mapping)
            else {}
        )
        klass = str(resilience.get("resilience_class") or "")
        risk_frames = list(resilience.get("risk_off_frames") or [])
        qualifies_now = bool(
            klass in RESILIENCE_BADGE_CLASSES
            and risk_frames
            and resilience.get("resilience_score") is not None
        )

        if qualifies_now:
            confirmation = str(
                resilience.get("confirmation_state") or "PARTIAL_PRESSURE"
            )
            prior_source = _resilience_memory_source(prior_by_symbol.get(symbol, {}))
            first_proven_at = (
                prior_source.get("first_proven_at")
                if prior_source
                and prior_source.get("resilience_class") == klass
                else current_state.get("observed_at")
            )
            row["market_pressure_resilience_memory"] = {
                "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1",
                "schema_version": "1.0.0",
                "state": "ACTIVE",
                "first_proven_at": first_proven_at,
                "last_proven_at": current_state.get("observed_at"),
                "age_minutes": 0.0,
                "ttl_minutes": RESILIENCE_MEMORY_TTL_MINUTES.get(
                    confirmation, RESILIENCE_MEMORY_DEFAULT_TTL_MINUTES
                ),
                "resilience_class": klass,
                "resilience_score": resilience.get("resilience_score"),
                "confirmation_state": confirmation,
                "risk_off_frames": risk_frames,
                "timeframes": deepcopy(resilience.get("timeframes") or {}),
                "ranking_hint_only": True,
                "hard_gate": False,
                "decision_authority": "NONE",
                "used_for_decision": False,
                "execution_effect": "NONE",
            }
            active += 1
            continue

        prior_source = _resilience_memory_source(prior_by_symbol.get(symbol, {}))

        # A fresh risk-off test is stronger evidence than stale memory. If the
        # coin fails the new test, clear the badge immediately.
        if risk_frames:
            row["market_pressure_resilience_memory"] = {
                "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1",
                "schema_version": "1.0.0",
                "state": "INVALIDATED_BY_NEW_PRESSURE",
                "invalidated_at": current_state.get("observed_at"),
                "resilience_class": klass,
                "resilience_score": resilience.get("resilience_score"),
                "confirmation_state": resilience.get("confirmation_state"),
                "risk_off_frames": risk_frames,
                "ranking_hint_only": True,
                "hard_gate": False,
                "decision_authority": "NONE",
                "used_for_decision": False,
                "execution_effect": "NONE",
            }
            invalidated += 1
            continue

        if prior_source:
            last_dt = _parse_dt(prior_source.get("last_proven_at"))
            ttl = float(
                prior_source.get("ttl_minutes")
                or RESILIENCE_MEMORY_TTL_MINUTES.get(
                    str(prior_source.get("confirmation_state") or ""),
                    RESILIENCE_MEMORY_DEFAULT_TTL_MINUTES,
                )
            )
            age = (
                max(0.0, (observed - last_dt).total_seconds() / 60.0)
                if last_dt is not None
                else ttl + 1.0
            )
            if age <= ttl:
                memory = deepcopy(prior_source)
                memory.update(
                    {
                        "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1",
                        "schema_version": "1.0.0",
                        "state": "RECENT_PROVEN",
                        "age_minutes": round(age, 3),
                        "ttl_minutes": ttl,
                        "ranking_hint_only": True,
                        "hard_gate": False,
                        "decision_authority": "NONE",
                        "used_for_decision": False,
                        "execution_effect": "NONE",
                    }
                )
                row["market_pressure_resilience_memory"] = memory
                recent += 1
                continue

            row["market_pressure_resilience_memory"] = {
                "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1",
                "schema_version": "1.0.0",
                "state": "EXPIRED",
                "last_proven_at": prior_source.get("last_proven_at"),
                "age_minutes": round(age, 3),
                "ttl_minutes": ttl,
                "resilience_class": prior_source.get("resilience_class"),
                "ranking_hint_only": True,
                "hard_gate": False,
                "decision_authority": "NONE",
                "used_for_decision": False,
                "execution_effect": "NONE",
            }
            expired += 1
            continue

        row["market_pressure_resilience_memory"] = {
            "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1",
            "schema_version": "1.0.0",
            "state": "NONE",
            "ranking_hint_only": True,
            "hard_gate": False,
            "decision_authority": "NONE",
            "used_for_decision": False,
            "execution_effect": "NONE",
        }

    counts = current_state.setdefault("counts", {})
    counts["market_pressure_resilience_memory"] = {
        "ACTIVE": active,
        "RECENT_PROVEN": recent,
        "INVALIDATED_BY_NEW_PRESSURE": invalidated,
        "EXPIRED": expired,
    }
    current_state["market_pressure_resilience_memory_policy"] = {
        "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_MEMORY_V1",
        "schema_version": "1.0.0",
        "ttl_minutes": dict(RESILIENCE_MEMORY_TTL_MINUTES),
        "default_ttl_minutes": RESILIENCE_MEMORY_DEFAULT_TTL_MINUTES,
        "new_risk_off_failure_invalidates_immediately": True,
        "ranking_hint_only": True,
        "hard_gate": False,
        "decision_authority": "NONE",
        "used_for_decision": False,
        "execution_effect": "NONE",
    }
    return current_state


def _context_signature(row: Mapping[str, Any]) -> tuple[Any, ...]:
    btc = row.get("btc") if isinstance(row.get("btc"), Mapping) else {}
    usdt = row.get("usdt_d") if isinstance(row.get("usdt_d"), Mapping) else {}
    rs = (
        row.get("relative_strength")
        if isinstance(row.get("relative_strength"), Mapping)
        else {}
    )
    resilience = (
        row.get("market_pressure_resilience")
        if isinstance(row.get("market_pressure_resilience"), Mapping)
        else {}
    )
    resilience_memory = (
        row.get("market_pressure_resilience_memory")
        if isinstance(row.get("market_pressure_resilience_memory"), Mapping)
        else {}
    )
    return (
        row.get("macro_regime"),
        btc.get("btc_stress_state"),
        bool(usdt.get("usdt_d_available")),
        rs.get("relative_strength_1h_state"),
        resilience.get("resilience_class"),
        resilience.get("confirmation_state"),
        resilience_memory.get("state"),
        resilience_memory.get("resilience_class"),
        resilience_memory.get("last_proven_at"),
        bool(row.get("context_complete")),
        row.get("error_code"),
    )


def build_market_context_registry(
    *,
    unified_state: Mapping[str, Any],
    client: Any,
    usdt_history_path: Path,
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
    current_macro_context: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    if str(unified_state.get("model") or "") != UPSTREAM_MODEL:
        raise ValueError("UNIFIED_OPPORTUNITY_MODEL_MISMATCH")

    source_evaluated = _parse_dt(unified_state.get("evaluated_at"))
    if source_evaluated is None:
        raise ValueError("UNIFIED_OPPORTUNITY_EVALUATED_AT_INVALID")

    observed = _parse_dt(evaluated_at) or datetime.now(UTC)
    macro_context = dict(current_macro_context or {})
    if not macro_context:
        macro_context = {
            "schema": "SPOT_V4_CURRENT_MACRO_CONTEXT_V1",
            "schema_version": "1.0.0",
            "status": "UNAVAILABLE",
            "macro_context_id": None,
            "as_of_timestamp": _iso(observed),
            "baseline_id": None,
            "active_revision_id": None,
            "event_state_id": None,
            "reaction_snapshot_id": None,
            "source_complete": False,
            "degraded_sources": ["MACRO_CONTEXT_NOT_SUPPLIED"],
            "decision_authority": "NONE",
            "ready_effect": "NONE",
            "execution_effect": "NONE",
        }
    macro_ref = macro_context_ref(macro_context, observed_at=observed)
    source_age_seconds = (observed - source_evaluated).total_seconds()
    if source_age_seconds < -1.0:
        raise ValueError("UNIFIED_OPPORTUNITY_FROM_FUTURE")
    if source_age_seconds > float(upstream_max_age_minutes) * 60.0:
        raise ValueError("UNIFIED_OPPORTUNITY_SOURCE_STALE")

    opportunities = [
        row
        for row in (unified_state.get("opportunities") or [])
        if isinstance(row, Mapping)
    ]
    expected_union = (unified_state.get("counts") or {}).get("union")
    if expected_union is not None and int(expected_union) != len(opportunities):
        raise ValueError("UNIFIED_OPPORTUNITY_COUNT_MISMATCH")

    opportunity_ids = [str(row.get("opportunity_id") or "") for row in opportunities]
    if any(not value for value in opportunity_ids):
        raise ValueError("UNIFIED_OPPORTUNITY_ID_MISSING")
    if len(opportunity_ids) != len(set(opportunity_ids)):
        raise ValueError("UNIFIED_OPPORTUNITY_ID_DUPLICATE")

    global_errors: list[str] = []
    try:
        btc = btc_context(client, observed)
        _verify_cutoff(
            btc.get("btc_closed_bar_cutoff_at"),
            observed,
            "btc_closed_bar_cutoff_at",
        )
    except Exception as exc:
        btc = {
            "btc_context_complete": False,
            "btc_stress_state": "INSUFFICIENT",
            "error_code": f"{type(exc).__name__}:{exc}",
        }
        global_errors.append("BTC_CONTEXT_UNAVAILABLE")

    try:
        history = load_usdt_history(Path(usdt_history_path))
        usdt = usdt_context_at(history, observed)
        _verify_cutoff(usdt.get("usdt_d_sample_at"), observed, "usdt_d_sample_at")
    except Exception as exc:
        usdt = {
            "usdt_d_available": False,
            "usdt_d_context_complete": False,
            "usdt_d_unavailable_reason": f"{type(exc).__name__}:{exc}",
            "usdt_d_riskoff": None,
            "usdt_d_riskoff_policy": "NOT_APPLIED_TELEMETRY_ONLY_V1",
        }
        global_errors.append("USDTD_CONTEXT_UNAVAILABLE")

    macro = macro_regime(btc, usdt)
    contexts: list[dict[str, Any]] = []

    # Bounded parallel warm-up hides network latency while BinancePublicClient
    # keeps one shared global request-rate limiter. The subsequent
    # market_features() calls hit the client's point-in-time cache.
    symbols_to_warm = sorted({
        str(row.get("symbol") or "").upper().strip()
        for row in opportunities
        if str(row.get("symbol") or "").strip()
    })
    if symbols_to_warm:
        import pandas as pd

        as_of = pd.Timestamp(observed)

        def _warm_symbol(symbol: str) -> str | None:
            try:
                client.get_klines(symbol, "5m", 100, as_of=as_of)
                client.get_klines(symbol, "15m", 120, as_of=as_of)
            except Exception:
                return symbol
            return None

        with ThreadPoolExecutor(max_workers=min(8, len(symbols_to_warm))) as pool:
            list(pool.map(_warm_symbol, symbols_to_warm))

    for opportunity in opportunities:
        opportunity_id = str(opportunity["opportunity_id"])
        symbol = str(opportunity.get("symbol") or "").upper().strip()
        if not symbol:
            contexts.append(
                {
                    "model": MODEL,
                    "schema_version": SCHEMA_VERSION,
                    "market_context_id": _snapshot_id(opportunity_id, observed),
                    "opportunity_id": opportunity_id,
                    "symbol": "",
                    "observed_at": _iso(observed),
                    "context_complete": False,
                    "causal_boundary_verified": False,
                    "macro_context_ref": dict(macro_ref),
                    "error_code": "SYMBOL_MISSING",
                    "decision_authority": DECISION_AUTHORITY,
                    "execution_effect": EXECUTION_EFFECT,
                }
            )
            continue

        try:
            coin = market_features(client, symbol, observed)
            _verify_cutoff(
                coin.get("closed_bar_cutoff_at"),
                observed,
                "coin_closed_bar_cutoff_at",
            )
            strength = _relative_strength_from_features(coin, btc)
            completeness = _context_completeness(
                btc=btc,
                usdt=usdt,
                strength=strength,
                coin=coin,
            )
            shadow_quality = _usdt_shadow_quality(
                side=opportunity.get("side"),
                btc=btc,
                usdt=usdt,
                strength=strength,
            )
            market_pressure_resilience = _market_pressure_resilience_v2(
                btc=btc,
                usdt=usdt,
                strength=strength,
            )
            complete = bool(completeness["context_complete"])
            error_code = None
            causal_verified = True
        except Exception as exc:
            coin = {
                "symbol": symbol,
                "closed_bar_cutoff_at": None,
                "bars_5m": 0,
                "bars_15m": 0,
            }
            strength = {
                "relative_strength_complete": False,
                "relative_strength_1h_state": "FLAT_OR_UNKNOWN",
            }
            shadow_quality = _usdt_shadow_quality(
                side=opportunity.get("side"),
                btc=btc,
                usdt=usdt,
                strength=strength,
            )
            market_pressure_resilience = _market_pressure_resilience_v2(
                btc=btc,
                usdt=usdt,
                strength=strength,
            )
            completeness = {
                "context_complete": False,
                "core_context_complete": False,
                "telemetry_context_complete": False,
                "usdt_d_gate_applied": (
                    str(usdt.get("usdt_d_riskoff_policy") or "")
                    != USDTD_TELEMETRY_ONLY_POLICY
                ),
                "usdt_d_policy": usdt.get("usdt_d_riskoff_policy"),
                "required_components": [],
                "telemetry_only_components": (
                    ["USDT.D"]
                    if str(usdt.get("usdt_d_riskoff_policy") or "")
                    == USDTD_TELEMETRY_ONLY_POLICY
                    else []
                ),
            }
            complete = False
            error_code = f"{type(exc).__name__}:{exc}"
            causal_verified = False

        contexts.append(
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "market_context_id": _snapshot_id(opportunity_id, observed),
                "opportunity_id": opportunity_id,
                "symbol": symbol,
                "side": opportunity.get("side"),
                "source_class": opportunity.get("source_class"),
                "sources": list(opportunity.get("sources") or []),
                "opportunity_first_seen_at": opportunity.get("first_seen_at"),
                "source_opportunity_evaluated_at": _iso(source_evaluated),
                "observed_at": _iso(observed),
                "market_data_as_of": _iso(observed),
                "source_snapshot_age_seconds": source_age_seconds,
                "btc": dict(btc),
                "usdt_d": dict(usdt),
                "coin_context": coin,
                "relative_strength": strength,
                "macro_regime": macro,
                "usdt_d_shadow_quality": shadow_quality,
                "market_pressure_resilience": market_pressure_resilience,
                "context_complete": complete,
                "core_context_complete": completeness["core_context_complete"],
                "telemetry_context_complete": completeness["telemetry_context_complete"],
                "context_complete_policy": "REQUIRED_COMPONENTS_ONLY_V1",
                "usdt_d_gate_applied": completeness["usdt_d_gate_applied"],
                "context_required_components": completeness["required_components"],
                "context_telemetry_only_components": completeness["telemetry_only_components"],
                "macro_context_ref": dict(macro_ref),
                "source_cutoffs": {
                    "btc_closed_bar_cutoff_at": btc.get("btc_closed_bar_cutoff_at"),
                    "coin_closed_bar_cutoff_at": coin.get("closed_bar_cutoff_at"),
                    "usdt_d_sample_at": usdt.get("usdt_d_sample_at"),
                    "macro_context_as_of": macro_ref.get("macro_context_as_of"),
                },
                "causal_boundary_verified": causal_verified,
                "retrospective_join": False,
                "future_source_read": False,
                "outcome_source_read": False,
                "decision_authority": DECISION_AUTHORITY,
                "shadow_only": True,
                "strategy_mutation": False,
                "ready_mutation": False,
                "paper_mutation": False,
                "telegram_mutation": False,
                "be_mutation": False,
                "live_order_change": False,
                "execution_effect": EXECUTION_EFFECT,
                "error_code": error_code,
            }
        )

    contexts.sort(key=lambda row: (str(row.get("symbol") or ""), row["opportunity_id"]))
    complete_count = sum(bool(row.get("context_complete")) for row in contexts)
    regimes = Counter(str(row.get("macro_regime") or "UNKNOWN") for row in contexts)
    source_classes = Counter(str(row.get("source_class") or "UNKNOWN") for row in contexts)
    shadow_quality_counts = Counter(
        str((row.get("usdt_d_shadow_quality") or {}).get("label") or "UNKNOWN")
        for row in contexts
    )
    resilience_counts = Counter(
        str((row.get("market_pressure_resilience") or {}).get("resilience_class") or "UNKNOWN")
        for row in contexts
    )
    errors = Counter(
        str(row.get("error_code"))
        for row in contexts
        if row.get("error_code")
    )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "decision_authority": DECISION_AUTHORITY,
        "observed_at": _iso(observed),
        "upstream": {
            "model": UPSTREAM_MODEL,
            "schema_version": unified_state.get("schema_version"),
            "evaluated_at": _iso(source_evaluated),
            "source_snapshot_age_seconds": source_age_seconds,
            "opportunity_count": len(opportunities),
        },
        "counts": {
            "opportunities": len(contexts),
            "context_complete": complete_count,
            "context_incomplete": len(contexts) - complete_count,
            "macro_regimes": dict(sorted(regimes.items())),
            "source_classes": dict(sorted(source_classes.items())),
            "usdt_d_shadow_quality": dict(sorted(shadow_quality_counts.items())),
            "market_pressure_resilience": dict(sorted(resilience_counts.items())),
            "errors": dict(sorted(errors.items())),
        },
        "global_errors": global_errors,
        "context_complete_policy": {
            "model": "SPOT_V4_MARKET_CONTEXT_COMPLETENESS_V1",
            "required_components": [
                "BTC",
                "COIN_CLOSED_BAR",
                "RELATIVE_STRENGTH",
            ],
            "usdt_d_policy": USDTD_TELEMETRY_ONLY_POLICY,
            "usdt_d_gate_applied_when_telemetry_only": False,
            "threshold_change": False,
            "decision_authority": DECISION_AUTHORITY,
        },
        "current_macro_context": macro_context,
        "macro_context_policy": {
            "role": "ADDITIVE_CONTEXT_ONLY",
            "core_context_gate": False,
            "stale_or_unavailable_behavior": "DEGRADE_MACRO_ONLY",
            "decision_authority": DECISION_AUTHORITY,
            "ready_effect": "NONE",
            "execution_effect": EXECUTION_EFFECT,
        },
        "contexts": contexts,
        "source_identity_preserved": True,
        "opportunity_mutation": False,
        "provenance_mutation": False,
        "strategy_mutation": STRATEGY_MUTATION,
        "ready_mutation": READY_MUTATION,
        "paper_mutation": PAPER_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "be_mutation": BE_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
    }


def classify_context_changes(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prior = {
        str(row.get("opportunity_id")): row
        for row in ((prior_state or {}).get("contexts") or [])
        if isinstance(row, Mapping) and row.get("opportunity_id")
    }
    events: list[dict[str, Any]] = []
    observed_at = current_state.get("observed_at")

    for row in current_state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        opportunity_id = str(row.get("opportunity_id") or "")
        old = prior.get(opportunity_id)
        if old is None:
            event_type = "MARKET_CONTEXT_INITIALIZED"
        elif _context_signature(old) != _context_signature(row):
            event_type = "MARKET_CONTEXT_STATE_CHANGED"
        else:
            continue
        events.append(
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "event": event_type,
                "observed_at": observed_at,
                "opportunity_id": opportunity_id,
                "market_context_id": row.get("market_context_id"),
                "symbol": row.get("symbol"),
                "source_class": row.get("source_class"),
                "macro_regime": row.get("macro_regime"),
                "btc_stress_state": (
                    row.get("btc", {}).get("btc_stress_state")
                    if isinstance(row.get("btc"), Mapping)
                    else None
                ),
                "relative_strength_1h_state": (
                    row.get("relative_strength", {}).get("relative_strength_1h_state")
                    if isinstance(row.get("relative_strength"), Mapping)
                    else None
                ),
                "context_complete": bool(row.get("context_complete")),
                "error_code": row.get("error_code"),
                "execution_effect": EXECUTION_EFFECT,
                "decision_authority": DECISION_AUTHORITY,
            }
        )
    return events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_market_context_registry",
    "classify_context_changes",
    "apply_resilience_memory",
    "_context_completeness",
    "USDTD_TELEMETRY_ONLY_POLICY",
]
