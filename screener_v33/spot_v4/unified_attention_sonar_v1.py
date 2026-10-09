from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from statistics import median
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1"
SCHEMA_VERSION = "1.4.0"
EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "NONE"

TRIGGER_WEIGHTS: dict[str, int] = {
    "SOURCE_OVERLAP": 4,
    "OPPORTUNITY_REAPPEARED": 4,
    "PURE_BS_RANK_STRENGTHENING": 3,
    "FRESH_ROTATION_RANK_STRENGTHENING": 4,
    "GAINER_RANK_ACCEL_1H": 12,
    "GAINER_RANK_ACCEL_4H": 6,
    "EARLY_RANK_ACCELERATION": 18,
    "VOLUME_ACCELERATION": 10,
    "TAKER_BUY_DOMINANT": 8,
    "RS_1H_STRONG": 10,
    "BREAKOUT_VOLUME_GTE_3X": 8,
    "BREAKOUT_HOLD": 8,
    "EARLY_HYPER_WATCH": 12,
    "HYPER_ARMED": 20,
    "WINDOW_ALIGNED_UP": 5,
    "MICRO_RANK_ACCEL_1M": 10,
    "MICRO_RELATIVE_VOLUME_GTE_2X": 8,
    "MICRO_PERSISTENCE_UP_5M": 12,
    "MICRO_EARLY_ARMED": 14,
}

DECAY_WEIGHTS: dict[str, int] = {
    "MOVER_1H_DETERIORATION": 8,
    "MOVER_LOSER_TRANSITION": 12,
    "WINDOW_ALIGNED_DOWN": 8,
    "FAILED_BREAKOUT": 12,
}

ACTIVE_PULSE_WINDOWS_MIN = (15, 60)
PULSE_HISTORY_LIMIT = 128

PULSE_MIN_SCORE = 30
PULSE_DYNAMIC_FLAGS = {
    "GAINER_RANK_ACCEL_1H",
    "GAINER_RANK_ACCEL_4H",
    "EARLY_RANK_ACCELERATION",
    "BREAKOUT_HOLD",
    "EARLY_HYPER_WATCH",
    "HYPER_ARMED",
    "MICRO_RANK_ACCEL_1M",
    "MICRO_PERSISTENCE_UP_5M",
    "MICRO_EARLY_ARMED",
}
PULSE_FUEL_FLAGS = {
    "VOLUME_ACCELERATION",
    "TAKER_BUY_DOMINANT",
    "RS_1H_STRONG",
    "BREAKOUT_VOLUME_GTE_3X",
    "BREAKOUT_HOLD",
    "EARLY_HYPER_WATCH",
    "HYPER_ARMED",
    "MICRO_RELATIVE_VOLUME_GTE_2X",
    "MICRO_PERSISTENCE_UP_5M",
    "MICRO_EARLY_ARMED",
}
PULSE_ESCALATION_FLAGS = {
    "EARLY_RANK_ACCELERATION",
    "BREAKOUT_HOLD",
    "EARLY_HYPER_WATCH",
    "HYPER_ARMED",
    "MICRO_PERSISTENCE_UP_5M",
    "MICRO_EARLY_ARMED",
}
STATE_ORDER = {
    "NORMAL": 0,
    "WATCH": 1,
    "BUILDING": 2,
    "ARMED": 3,
    "IGNITION": 4,
}
FORWARD_THRESHOLDS = (5.0, 10.0, 20.0)
FORWARD_MILESTONES_MIN = (15, 30, 60, 180)

LEGACY_MONITORING_STATES = {
    "V4_WATCH",
    "V4_ARMED",
}
LEGACY_PROGRESS_STATES = {
    "V4_SHADOW_READY",
    "V4_POSITION_ACTIVE_SHADOW",
}


def _as_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _as_float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _now_iso(now: datetime | None = None) -> str:
    stamp = now or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc).isoformat()




def _parse_iso(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc)


def _active_pulse_counts(
    history: Iterable[Any],
    observed_at: str,
) -> tuple[int, int, list[str]]:
    now = _parse_iso(observed_at)
    if now is None:
        return 0, 0, []
    kept: list[str] = []
    active15 = 0
    active60 = 0
    for raw in history:
        stamp = _parse_iso(raw)
        if stamp is None:
            continue
        age_min = (now - stamp).total_seconds() / 60.0
        if age_min < 0:
            continue
        if age_min <= 60.0:
            kept.append(stamp.isoformat())
            active60 += 1
            if age_min <= 15.0:
                active15 += 1
    return active15, active60, kept[-PULSE_HISTORY_LIMIT:]


def _price_from_row(row: Mapping[str, Any]) -> tuple[float | None, str | None]:
    sources = [
        _as_mapping(source)
        for source in (row.get("source_provenance") or [])
        if isinstance(source, Mapping)
    ]
    priority = ("FRESH_ROTATION", "PURE_BS")
    for wanted in priority:
        for source in sources:
            if str(source.get("source") or "") != wanted:
                continue
            price = _as_float(source.get("price"))
            if price is not None and price > 0:
                return price, wanted
    for source in sources:
        price = _as_float(source.get("price"))
        if price is not None and price > 0:
            return price, str(source.get("source") or "UNKNOWN")
    return None, None




def _current_market_price(
    row: Mapping[str, Any],
    micro_row: Mapping[str, Any] | None,
    *,
    observed_at: str,
    freshness_seconds: float = 180.0,
) -> tuple[float | None, str | None, dict[str, Any]]:
    """Select fresh public Spot price for presentation/forward anchors.

    SOURCE provenance can contain setup-reference prices even if observed_at is
    recent. Do not treat PURE_BS / FRESH_ROTATION static rank priority as the
    current ticker when a fresh Binance Micro Observer quote is available.
    Observational only; no change to score, qualification or entry authority.
    """
    import math

    original_price, original_source = _price_from_row(row)
    now = _parse_iso(observed_at)
    micro = _as_mapping(micro_row)

    def valid(price: float | None) -> bool:
        return price is not None and math.isfinite(price) and price > 0

    def age(value: Any) -> float | None:
        stamp = _parse_iso(value)
        if now is None or stamp is None:
            return None
        seconds = (now - stamp).total_seconds()
        return seconds if 0 <= seconds <= freshness_seconds else None

    def details(price: float | None, source: str | None, as_of: Any, age_seconds: float | None) -> dict[str, Any]:
        deviation = (
            (price / original_price - 1.0) * 100.0
            if valid(price) and valid(original_price)
            else None
        )
        return {
            "status": (
                "FRESH_MARKET_PRICE"
                if age_seconds is not None and source in {"MICRO_SONAR_BINANCE_SPOT_1M", "FAST_STRENGTH"}
                else "REFERENCE_PRICE_NOT_MARKET_VERIFIED"
            ),
            "market_price_source": source,
            "market_price_as_of": as_of,
            "market_price_age_seconds": round(age_seconds, 3) if age_seconds is not None else None,
            "legacy_source": original_source,
            "legacy_price": original_price,
            "legacy_price_divergence_pct": round(deviation, 6) if deviation is not None else None,
            "source_price_conflict": deviation is not None and abs(deviation) >= 5.0,
            "decision_authority": "NONE",
            "changes_ready": False,
            "changes_paper": False,
            "changes_live_order": False,
        }

    micro_price = _as_float(micro.get("price"))
    micro_age = age(micro.get("observed_at"))
    if valid(micro_price) and micro_age is not None:
        return micro_price, "MICRO_SONAR_BINANCE_SPOT_1M", details(
            micro_price, "MICRO_SONAR_BINANCE_SPOT_1M", micro.get("observed_at"), micro_age
        )

    candidates: list[tuple[float, float, str, Any]] = []
    for item in row.get("source_provenance") or []:
        source = _as_mapping(item)
        price = _as_float(source.get("price"))
        observed = source.get("observed_at")
        source_age = age(observed)
        if valid(price) and source_age is not None:
            candidates.append((source_age, price, str(source.get("source") or "UNKNOWN"), observed))
    if candidates:
        source_age, price, source_name, observed = min(candidates, key=lambda c: c[0])
        return price, source_name, details(price, source_name, observed, source_age)

    return original_price, original_source, details(
        original_price, original_source, None, None
    )



def extract_fresh_rotation_market_prices(
    payload: Mapping[str, Any],
) -> tuple[dict[str, float], str | None]:
    movers = _as_mapping(payload.get("market_movers"))
    rank_index = _as_mapping(movers.get("rank_index"))
    prices: dict[str, float] = {}
    for symbol_raw, row_raw in rank_index.items():
        symbol = str(symbol_raw or "")
        row = _as_mapping(row_raw)
        price = _as_float(row.get("price"))
        if symbol and price is not None and price > 0:
            prices[symbol] = price

    metadata = _as_mapping(payload.get("metadata"))
    observed_at = (
        movers.get("captured_at_utc")
        or metadata.get("captured_at_utc")
        or None
    )
    return prices, str(observed_at) if observed_at else None


def _pulse_qualified(evidence: Mapping[str, Any]) -> tuple[bool, list[str]]:
    flags = {str(flag) for flag in (evidence.get("evidence_flags") or [])}
    score = int(evidence.get("attention_score") or 0)
    dynamic = sorted(flags & PULSE_DYNAMIC_FLAGS)
    fuel = sorted(flags & PULSE_FUEL_FLAGS)
    qualifies = score >= PULSE_MIN_SCORE and bool(dynamic) and bool(fuel)
    reasons = []
    if qualifies:
        reasons.append("SCORE_GTE_30")
        reasons.extend(f"DYNAMIC:{flag}" for flag in dynamic)
        reasons.extend(f"FUEL:{flag}" for flag in fuel)
    return qualifies, reasons


def _state_rank(value: Any) -> int:
    return STATE_ORDER.get(str(value or "NORMAL"), 0)


def _source_payloads(row: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    payloads: list[Mapping[str, Any]] = []
    for source in row.get("source_provenance") or []:
        source_map = _as_mapping(source)
        payload = _as_mapping(source_map.get("payload"))
        if payload:
            payloads.append(payload)
    return payloads


def _first_value(
    key: str,
    *sources: Mapping[str, Any],
) -> Any:
    for source in sources:
        if not source:
            continue
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None


def _fresh_source(row: Mapping[str, Any]) -> Mapping[str, Any]:
    for source in row.get("source_provenance") or []:
        source_map = _as_mapping(source)
        if source_map.get("source") == "FRESH_ROTATION":
            return source_map
    return {}


def _fresh_payload(row: Mapping[str, Any]) -> Mapping[str, Any]:
    return _as_mapping(_fresh_source(row).get("payload"))


def _early_evidence(payload: Mapping[str, Any]) -> Mapping[str, Any]:
    return _as_mapping(payload.get("early_spot_expansion_evidence"))


def extract_evidence(
    row: Mapping[str, Any],
    market_mover_row: Mapping[str, Any] | None = None,
    micro_sonar_row: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    fresh_payload = _fresh_payload(row)
    mover_payload = _as_mapping(market_mover_row)
    micro_payload = _as_mapping(micro_sonar_row)
    source_payloads = _source_payloads(row)
    fallback_payloads = [
        payload for payload in source_payloads if payload is not fresh_payload
    ]

    reasons: set[str] = set()
    for source_payload in source_payloads:
        reasons.update(str(x) for x in (source_payload.get("reasons") or []))

    def value(key: str) -> Any:
        # Market Mover telemetry is the freshest authority for rank/change/window.
        # Opportunity source payloads remain fallback evidence only.
        return _first_value(key, mover_payload, fresh_payload, *fallback_payloads)

    rank_1h = _as_int(value("gainer_rank_1h"))
    delta_1h = _as_int(value("gainer_rank_delta_1h"))
    delta_4h = _as_int(value("gainer_rank_delta_4h"))
    change_1h = _as_float(value("change_1h_pct"))
    change_4h = _as_float(value("change_4h_pct"))
    change_24h = _as_float(value("change_24h_pct"))
    state_1h = str(value("gainer_state_1h") or "")
    loser_state_1h = str(value("loser_state_1h") or "")
    window_alignment = str(value("window_alignment") or "")
    leader_memory = _as_mapping(mover_payload.get("leader_memory"))

    early_state = str(row.get("early_spot_expansion_state") or "")
    if not early_state:
        early_state = str(value("early_spot_expansion_state") or "")

    early: Mapping[str, Any] = {}
    for source_payload in [fresh_payload, *fallback_payloads]:
        candidate = _early_evidence(source_payload)
        if candidate:
            early = candidate
            break

    rs_1h = _as_float(early.get("rs_1h_vs_btc_pct"))
    breakout_volume_ratio = _as_float(early.get("breakout_volume_ratio"))
    post_breakout_volume_ratio = _as_float(early.get("post_breakout_volume_ratio"))
    hold_candles = _as_int(early.get("hold_candles_15m"))

    micro_flags = {str(x) for x in (micro_payload.get("evidence_flags") or [])}
    micro_state = str(micro_payload.get("micro_state") or "")
    micro_rank = _as_int(micro_payload.get("rank_1m"))
    micro_rank_delta = _as_int(micro_payload.get("rank_delta_1m"))
    micro_volume_ratio = _as_float(micro_payload.get("volume_ratio_vs_prior_median"))
    micro_persistence = _as_mapping(micro_payload.get("persistence_5m"))

    flags: list[str] = []

    def add(condition: bool, name: str) -> None:
        if condition:
            flags.append(name)

    add(int(row.get("source_count") or 0) >= 2 or row.get("source_class") == "BOTH", "SOURCE_OVERLAP")
    add(row.get("identity_event") == "OPPORTUNITY_REAPPEARED", "OPPORTUNITY_REAPPEARED")
    add((_as_int(row.get("pure_bs_rank_delta")) or 0) > 0, "PURE_BS_RANK_STRENGTHENING")
    add((_as_int(row.get("fresh_rotation_rank_delta")) or 0) > 0, "FRESH_ROTATION_RANK_STRENGTHENING")
    add(
        rank_1h is not None
        and rank_1h <= 20
        and state_1h in {"NEW_GAINER", "GAINER_ACCELERATING"}
        and (change_1h or 0.0) > 0.0,
        "EARLY_RANK_ACCELERATION",
    )
    add(delta_1h is not None and delta_1h >= 10 and (change_1h or 0.0) > 0.0, "GAINER_RANK_ACCEL_1H")
    add(delta_4h is not None and delta_4h >= 10 and (change_4h or 0.0) > 0.0, "GAINER_RANK_ACCEL_4H")
    add("VOLUME_ACCELERATION" in reasons, "VOLUME_ACCELERATION")
    add("TAKER_BUY_DOMINANT" in reasons, "TAKER_BUY_DOMINANT")
    add("RS_1H_VS_BTC_STRONG" in reasons or (rs_1h is not None and rs_1h >= 1.5), "RS_1H_STRONG")
    add(breakout_volume_ratio is not None and breakout_volume_ratio >= 3.0, "BREAKOUT_VOLUME_GTE_3X")
    add(
        hold_candles is not None
        and hold_candles >= 2
        and (post_breakout_volume_ratio is None or post_breakout_volume_ratio >= 2.0),
        "BREAKOUT_HOLD",
    )
    add(early_state == "EARLY_HYPER_WATCH", "EARLY_HYPER_WATCH")
    add(early_state == "HYPER_ARMED", "HYPER_ARMED")
    add(window_alignment.startswith("UP_"), "WINDOW_ALIGNED_UP")
    add("RANK_ACCELERATION_1M" in micro_flags, "MICRO_RANK_ACCEL_1M")
    add("RELATIVE_VOLUME_GTE_2X" in micro_flags, "MICRO_RELATIVE_VOLUME_GTE_2X")
    add("PERSISTENCE_UP_5M" in micro_flags, "MICRO_PERSISTENCE_UP_5M")
    add(micro_state == "EARLY_ARMED", "MICRO_EARLY_ARMED")

    decay_flags: list[str] = []
    def decay(condition: bool, name: str) -> None:
        if condition:
            decay_flags.append(name)

    decay(state_1h == "GAINER_DECELERATING" or (delta_1h is not None and delta_1h <= -10), "MOVER_1H_DETERIORATION")
    decay(loser_state_1h in {"NEW_LOSER", "LOSER_ACCELERATING"}, "MOVER_LOSER_TRANSITION")
    decay(window_alignment.startswith("DOWN_"), "WINDOW_ALIGNED_DOWN")
    decay("BREAKOUT_FAILED" in reasons or "FAILED_BREAKOUT" in reasons, "FAILED_BREAKOUT")

    flags = sorted(set(flags))
    decay_flags = sorted(set(decay_flags))
    gross_score = min(100, sum(TRIGGER_WEIGHTS.get(flag, 0) for flag in flags))
    attention_decay = sum(DECAY_WEIGHTS.get(flag, 0) for flag in decay_flags)
    score = max(0, gross_score - attention_decay)

    if score >= 70:
        state = "IGNITION"
    elif score >= 50:
        state = "ARMED"
    elif score >= 30:
        state = "BUILDING"
    elif score >= 15:
        state = "WATCH"
    else:
        state = "NORMAL"

    extension_flag = None
    if change_24h is not None and change_24h >= 20.0:
        extension_flag = "HIGH_24H_EXTENSION"
    elif change_24h is not None and change_24h >= 10.0:
        extension_flag = "EXTENDED_24H"

    if bool(leader_memory.get("reacceleration_context")):
        motion_lane = "REACCEL"
    elif bool(leader_memory.get("fresh_acceleration_context")):
        motion_lane = "FRESH"
    elif bool(leader_memory.get("prior_top10_leader")) and micro_state == "EARLY_ARMED":
        motion_lane = "SECOND_LEG"
    elif "EARLY_RANK_ACCELERATION" in flags or "MICRO_RANK_ACCEL_1M" in flags:
        motion_lane = "FRESH_OR_CONTINUATION"
    else:
        motion_lane = "UNCLASSIFIED"

    return {
        "evidence_flags": flags,
        "decay_flags": decay_flags,
        "gross_attention_score": gross_score,
        "attention_decay": attention_decay,
        "attention_score": score,
        "sonar_state": state,
        "motion_lane": motion_lane,
        "extension_flag": extension_flag,
        "features": {
            "change_1h_pct": change_1h,
            "change_4h_pct": change_4h,
            "change_24h_pct": change_24h,
            "gainer_rank_1h": rank_1h,
            "gainer_rank_delta_1h": delta_1h,
            "gainer_rank_delta_4h": delta_4h,
            "gainer_state_1h": state_1h or None,
            "loser_state_1h": loser_state_1h or None,
            "window_alignment": window_alignment or None,
            "breakout_volume_ratio": breakout_volume_ratio,
            "post_breakout_volume_ratio": post_breakout_volume_ratio,
            "hold_candles_15m": hold_candles,
            "rs_1h_vs_btc_pct": rs_1h,
            "market_mover_observed": bool(mover_payload),
            "market_mover_source_agnostic": bool(mover_payload and not fresh_payload),
            "micro_sonar_observed": bool(micro_payload),
            "micro_state": micro_state or None,
            "micro_rank_1m": micro_rank,
            "micro_rank_delta_1m": micro_rank_delta,
            "micro_volume_ratio": micro_volume_ratio,
            "micro_persistence_up_5m": bool(micro_persistence.get("persistent_up")),
            "leader_memory": dict(leader_memory),
        },
    }


def new_state(*, activated_at: str) -> dict[str, Any]:
    return {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "activated_at": activated_at,
        "retroactive_trigger_counting": False,
        "pulse_tracking_activated_at": activated_at,
        "episodes": {},
    }


def _synthetic_micro_opportunities(
    unified_payload: Mapping[str, Any],
    micro_sonar_payload: Mapping[str, Any] | None,
) -> list[dict[str, Any]]:
    existing = {
        str(_as_mapping(row).get("symbol") or "").upper()
        for row in (unified_payload.get("opportunities") or [])
        if str(_as_mapping(row).get("symbol") or "")
    }
    observed_at = str(_as_mapping(micro_sonar_payload).get("evaluated_at") or "")
    synthetic: list[dict[str, Any]] = []
    for raw in (_as_mapping(micro_sonar_payload).get("rows") or []):
        row = _as_mapping(raw)
        symbol = str(row.get("symbol") or "").upper()
        state = str(row.get("micro_state") or "")
        price = _as_float(row.get("price"))
        if (
            not symbol
            or symbol in existing
            or symbol == "BTCUSDT"
            or state not in {"BUILDING", "EARLY_ARMED"}
            or price is None
            or price <= 0
        ):
            continue
        synthetic.append(
            {
                "opportunity_id": f"MICRO:{symbol}",
                "symbol": symbol,
                "episode_index": 1,
                "source_class": "MICRO_ONLY",
                "sources": ["MICRO_SONAR"],
                "identity_event": "MICRO_ONLY_DETECTED",
                "first_seen_at": observed_at or None,
                "last_seen_at": observed_at or None,
                "source_count": 1,
                "source_provenance": [
                    {
                        "source": "MICRO_SONAR",
                        "price": price,
                        "payload": {
                            "micro_state": state,
                            "micro_rank_1m": row.get("rank_1m"),
                            "micro_rank_delta_1m": row.get("rank_delta_1m"),
                        },
                    }
                ],
            }
        )
    synthetic.sort(key=lambda row: row["symbol"])
    return synthetic


def build_snapshot(
    unified_payload: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    market_mover_payload: Mapping[str, Any] | None = None,
    micro_sonar_payload: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> tuple[
    dict[str, Any],
    dict[str, Any],
    list[dict[str, Any]],
    list[dict[str, Any]],
]:
    observed_at = _now_iso(now)
    prior = dict(prior_state or {})
    first_activation = not prior_state
    pulse_activation_cycle = not bool(prior.get("pulse_tracking_activated_at"))
    state = deepcopy(prior or new_state(activated_at=observed_at))
    if pulse_activation_cycle:
        state["pulse_tracking_activated_at"] = observed_at
    state["schema_version"] = SCHEMA_VERSION

    episodes = state.setdefault("episodes", {})
    rows: list[dict[str, Any]] = []
    raw_events: list[dict[str, Any]] = []
    pulse_events: list[dict[str, Any]] = []
    current_ids: set[str] = set()
    market_movers = _as_mapping(
        _as_mapping(market_mover_payload).get("market_movers")
    )
    market_mover_index = _as_mapping(market_movers.get("rank_index"))
    micro_sonar_index = {
        str(_as_mapping(item).get("symbol") or ""): _as_mapping(item)
        for item in (_as_mapping(micro_sonar_payload).get("rows") or [])
        if str(_as_mapping(item).get("symbol") or "")
    }

    candidate_rows = [
        *list(unified_payload.get("opportunities") or []),
        *_synthetic_micro_opportunities(unified_payload, micro_sonar_payload),
    ]

    for row_raw in candidate_rows:
        row = _as_mapping(row_raw)
        opportunity_id = str(row.get("opportunity_id") or "")
        symbol = str(row.get("symbol") or "")
        if not opportunity_id or not symbol:
            continue
        current_ids.add(opportunity_id)

        evidence = extract_evidence(
            row,
            market_mover_row=_as_mapping(market_mover_index.get(symbol)),
            micro_sonar_row=_as_mapping(micro_sonar_index.get(symbol)),
        )
        current_price, price_source, price_diagnostics = _current_market_price(
            row,
            micro_sonar_index.get(symbol),
            observed_at=observed_at,
        )
        current_flags = set(evidence["evidence_flags"])
        pulse_qualified, pulse_qualification_reasons = _pulse_qualified(evidence)

        memory = episodes.get(opportunity_id)
        is_new_memory = not isinstance(memory, Mapping)
        if is_new_memory:
            memory = {
                "opportunity_id": opportunity_id,
                "symbol": symbol,
                "first_observed_at": observed_at,
                "last_observed_at": observed_at,
                "appearance_cycles": 0,
                "reappearance_count": 0,
                "attention_trigger_count": 0,
                "raw_evidence_transition_count": 0,
                "sonar_pulse_count": 0,
                "pulse_history": [],
                "active_evidence": [],
                "baseline_evidence": sorted(current_flags),
                "active_last_cycle": False,
                "pulse_active_last_cycle": False,
            }
            episodes[opportunity_id] = memory

        raw_count = int(
            memory.get(
                "raw_evidence_transition_count",
                memory.get("attention_trigger_count", 0),
            )
            or 0
        )
        pulse_count = int(memory.get("sonar_pulse_count") or 0)
        prior_flags = set(memory.get("active_evidence") or [])
        was_active = bool(memory.get("active_last_cycle"))
        prior_pulse_active = bool(memory.get("pulse_active_last_cycle"))
        prior_sonar_state = str(memory.get("last_sonar_state") or "NORMAL")

        memory["appearance_cycles"] = int(memory.get("appearance_cycles") or 0) + 1
        memory["last_observed_at"] = observed_at

        if was_active is False and int(memory["appearance_cycles"]) > 1:
            memory["reappearance_count"] = int(memory.get("reappearance_count") or 0) + 1

        # Raw evidence is forensic telemetry. The activation cycle freezes the
        # evidence already present and existing behaviour remains compatible.
        should_count_raw = not first_activation and not is_new_memory
        new_flags = sorted(current_flags - prior_flags) if should_count_raw else []
        for flag in new_flags:
            raw_count += 1
            raw_events.append({
                "model": f"{MODEL}_EVIDENCE_TRANSITION",
                "schema_version": SCHEMA_VERSION,
                "observed_at": observed_at,
                "opportunity_id": opportunity_id,
                "symbol": symbol,
                "trigger_key": flag,
                "trigger_sequence": raw_count,
                "attention_score": evidence["attention_score"],
                "sonar_state": evidence["sonar_state"],
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
            })

        # Sonar xN is deliberately stricter than raw evidence xN.
        # Existing evidence is frozen when V1.1 pulse tracking activates.
        pulse_reason_keys: list[str] = []
        if not pulse_activation_cycle and pulse_qualified:
            entered_qualified = is_new_memory or not prior_pulse_active
            state_escalated = (
                _state_rank(evidence["sonar_state"]) > _state_rank(prior_sonar_state)
                and _state_rank(evidence["sonar_state"]) >= _state_rank("BUILDING")
            )
            escalation_flags = sorted(set(new_flags) & PULSE_ESCALATION_FLAGS)
            if entered_qualified:
                pulse_reason_keys.append(
                    "NEW_QUALIFYING_EPISODE" if is_new_memory else "QUALIFICATION_ENTERED"
                )
            if state_escalated:
                pulse_reason_keys.append(
                    f"STATE_ESCALATION:{prior_sonar_state}->{evidence['sonar_state']}"
                )
            pulse_reason_keys.extend(f"EVIDENCE_ESCALATION:{flag}" for flag in escalation_flags)

        if pulse_reason_keys:
            pulse_count += 1
            pulse_event = {
                "model": f"{MODEL}_PULSE_EVENT",
                "schema_version": SCHEMA_VERSION,
                "observed_at": observed_at,
                "opportunity_id": opportunity_id,
                "symbol": symbol,
                "pulse_sequence": pulse_count,
                "pulse_label": f"x{pulse_count}",
                "pulse_reason_keys": sorted(set(pulse_reason_keys)),
                "qualification_reasons": pulse_qualification_reasons,
                "attention_score": evidence["attention_score"],
                "sonar_state": evidence["sonar_state"],
                "evidence_flags": sorted(current_flags),
                "anchor_price": current_price,
                "price_source": price_source,
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
            }
            pulse_events.append(pulse_event)
            memory["last_pulse_at"] = observed_at
            memory["last_pulse_state"] = evidence["sonar_state"]
            pulse_history = list(memory.get("pulse_history") or [])
            pulse_history.append(observed_at)
            memory["pulse_history"] = pulse_history[-PULSE_HISTORY_LIMIT:]

        active_pulse_15m, active_pulse_60m, pulse_history = _active_pulse_counts(
            memory.get("pulse_history") or [],
            observed_at,
        )
        memory["pulse_history"] = pulse_history
        if evidence["decay_flags"] and active_pulse_15m == 0:
            activity_state = "DECAY"
        elif evidence["motion_lane"] == "REACCEL" and active_pulse_15m > 0:
            activity_state = "REACCELERATION"
        elif evidence["motion_lane"] == "SECOND_LEG" and active_pulse_15m > 0:
            activity_state = "SECOND_LEG"
        elif evidence["motion_lane"] == "FRESH" and active_pulse_15m > 0:
            activity_state = "FRESH_ACCELERATION"
        elif active_pulse_15m > 0:
            activity_state = "ACTIVE"
        elif evidence["extension_flag"]:
            activity_state = "EXTENDED"
        else:
            activity_state = "DORMANT"

        memory["active_pulse_15m"] = active_pulse_15m
        memory["active_pulse_60m"] = active_pulse_60m
        memory["activity_state"] = activity_state

        memory["attention_trigger_count"] = raw_count  # compatibility alias
        memory["raw_evidence_transition_count"] = raw_count
        memory["sonar_pulse_count"] = pulse_count
        memory["active_evidence"] = sorted(current_flags)
        memory["active_last_cycle"] = True
        memory["pulse_active_last_cycle"] = pulse_qualified
        memory["last_attention_score"] = evidence["attention_score"]
        memory["last_sonar_state"] = evidence["sonar_state"]
        memory["last_price"] = current_price
        memory["last_price_source"] = price_source

        rows.append({
            "opportunity_id": opportunity_id,
            "symbol": symbol,
            "episode_index": row.get("episode_index"),
            "source_class": row.get("source_class"),
            "sources": list(row.get("sources") or []),
            "identity_event": row.get("identity_event"),
            "first_seen_at": row.get("first_seen_at"),
            "last_seen_at": row.get("last_seen_at"),
            "appearance_cycles": memory["appearance_cycles"],
            "reappearance_count": memory["reappearance_count"],
            "current_price": current_price,
            "price_source": price_source,
            "price_diagnostics": price_diagnostics,
            "raw_evidence_transition_count": raw_count,
            "raw_evidence_transition_label": f"raw x{raw_count}",
            "attention_trigger_count": raw_count,
            "attention_trigger_label": f"raw x{raw_count}",
            "sonar_pulse_count": pulse_count,
            "sonar_pulse_label": f"x{pulse_count}" if pulse_count else "—",
            "lifetime_pulse": pulse_count,
            "active_pulse_15m": active_pulse_15m,
            "active_pulse_60m": active_pulse_60m,
            "activity_state": activity_state,
            "pulse_qualified": pulse_qualified,
            "pulse_qualification_reasons": pulse_qualification_reasons,
            "new_trigger_keys": new_flags,
            "new_pulse": bool(pulse_reason_keys),
            "new_pulse_reason_keys": sorted(set(pulse_reason_keys)),
            **evidence,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            "changes_admission": False,
            "changes_score": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        })

    for opportunity_id, memory in list(episodes.items()):
        if opportunity_id not in current_ids:
            memory["active_last_cycle"] = False
            memory["active_evidence"] = []
            memory["pulse_active_last_cycle"] = False

    rows.sort(
        key=lambda item: (
            -int(item["active_pulse_15m"]),
            -int(item["active_pulse_60m"]),
            -int(item["attention_score"]),
            -int(_as_int(_as_mapping(item.get("features")).get("micro_rank_delta_1m")) or 0),
            -int(_as_int(_as_mapping(item.get("features")).get("gainer_rank_delta_1h")) or 0),
            item["symbol"],
        )
    )
    state["last_evaluated_at"] = observed_at
    state["episodes"] = episodes

    counts = Counter(row["sonar_state"] for row in rows)
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": observed_at,
        "activation_watermark": state.get("activated_at"),
        "pulse_tracking_activation_watermark": state.get("pulse_tracking_activated_at"),
        "retroactive_trigger_counting": False,
        "retroactive_pulse_counting": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "source_model": unified_payload.get("model"),
        "source_evaluated_at": unified_payload.get("evaluated_at"),
        "micro_only_admission": {
            "enabled": True,
            "eligible_micro_states": ["BUILDING", "EARLY_ARMED"],
            "btc_reference_excluded": True,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        },
        "rows": rows,
        "counts": {
            "total": len(rows),
            "normal": counts.get("NORMAL", 0),
            "watch": counts.get("WATCH", 0),
            "building": counts.get("BUILDING", 0),
            "armed": counts.get("ARMED", 0),
            "ignition": counts.get("IGNITION", 0),
            "pulse_qualified": sum(bool(row["pulse_qualified"]) for row in rows),
            "new_evidence_transitions": len(raw_events),
            "new_trigger_events": len(raw_events),  # compatibility alias
            "new_pulse_events": len(pulse_events),
            "active_pulse_15m": sum(int(row["active_pulse_15m"] > 0) for row in rows),
            "active_pulse_60m": sum(int(row["active_pulse_60m"] > 0) for row in rows),
            "decay": sum(row["activity_state"] == "DECAY" for row in rows),
        },
        "policy": {
            "score_profile": "RESEARCH_V0",
            "score_cap": 100,
            "weights": TRIGGER_WEIGHTS,
            "decay_weights": DECAY_WEIGHTS,
            "active_pulse_windows_min": list(ACTIVE_PULSE_WINDOWS_MIN),
            "ranking_order": "ACTIVE_15M_THEN_ACTIVE_60M_THEN_SCORE_THEN_RANK_ACCEL_THEN_RECENCY",
            "raw_evidence_semantics": "FALSE_TO_TRUE_EVIDENCE_TRANSITION_ONLY",
            "sonar_pulse_semantics": (
                "QUALIFIED_MOMENTUM_PLUS_FUEL_ENTRY_OR_STATE_ESCALATION_ONLY"
            ),
            "pulse_min_score": PULSE_MIN_SCORE,
            "refresh_increments_trigger": False,
            "initial_evidence_is_baseline": True,
            "initial_pulse_state_is_baseline": True,
            "automatic_promotion": False,
        },
    }
    return snapshot, state, raw_events, pulse_events


def update_forward_tracker(
    snapshot: Mapping[str, Any],
    pulse_events: Iterable[Mapping[str, Any]],
    *,
    prior_state: Mapping[str, Any] | None = None,
    market_prices: Mapping[str, Any] | None = None,
    market_price_observed_at: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    observed_at = str(snapshot.get("evaluated_at") or _now_iso())
    pulse_event_rows = [dict(event) for event in pulse_events]
    state = deepcopy(dict(prior_state or {}))
    state.setdefault("model", f"{MODEL}_FORWARD_STATE")
    state["schema_version"] = SCHEMA_VERSION
    registrations = state.setdefault("registrations", {})

    price_board = {
        str(symbol): price
        for symbol, raw_price in (market_prices or {}).items()
        if (price := _as_float(raw_price)) is not None and price > 0
    }

    for event_raw in pulse_event_rows:
        event = _as_mapping(event_raw)
        opportunity_id = str(event.get("opportunity_id") or "")
        sequence = int(event.get("pulse_sequence") or 0)
        anchor_price = _as_float(event.get("anchor_price"))
        if not opportunity_id or sequence <= 0 or anchor_price is None or anchor_price <= 0:
            continue
        pulse_id = f"{opportunity_id}:P{sequence}"
        registrations.setdefault(pulse_id, {
            "pulse_id": pulse_id,
            "opportunity_id": opportunity_id,
            "symbol": event.get("symbol"),
            "pulse_sequence": sequence,
            "pulse_at": event.get("observed_at"),
            "anchor_price": anchor_price,
            "price_source": event.get("price_source"),
            "anchor_attention_score": event.get("attention_score"),
            "anchor_sonar_state": event.get("sonar_state"),
            "pulse_reason_keys": list(event.get("pulse_reason_keys") or []),
            "evidence_flags": list(event.get("evidence_flags") or []),
            "observation_count": 0,
            "max_return_pct": 0.0,
            "min_return_pct": 0.0,
            "current_return_pct": 0.0,
            "first_5pct_at": None,
            "first_10pct_at": None,
            "first_20pct_at": None,
            "time_to_5pct_min": None,
            "time_to_10pct_min": None,
            "time_to_20pct_min": None,
            "milestones": {},
            "status": "REGISTERED",
        })

    for registration in registrations.values():
        registration.setdefault("milestones", {})
        for threshold in FORWARD_THRESHOLDS:
            registration.setdefault(f"time_to_{int(threshold)}pct_min", None)
        symbol = str(registration.get("symbol") or "")
        price = _as_float(price_board.get(symbol))
        anchor = _as_float(registration.get("anchor_price"))
        if price is None or price <= 0 or anchor is None or anchor <= 0:
            registration["status"] = "MARKET_PRICE_UNAVAILABLE"
            registration["last_market_price_observed_at"] = market_price_observed_at
            continue

        registration["forward_price_source"] = "FRESH_ROTATION_MARKET_MOVERS_RANK_INDEX"
        registration["last_market_price_observed_at"] = market_price_observed_at
        return_pct = (price / anchor - 1.0) * 100.0
        registration["last_observed_at"] = observed_at
        registration["last_price"] = price
        registration["current_return_pct"] = round(return_pct, 6)
        registration["max_return_pct"] = round(
            max(float(registration.get("max_return_pct") or 0.0), return_pct),
            6,
        )
        registration["min_return_pct"] = round(
            min(float(registration.get("min_return_pct") or 0.0), return_pct),
            6,
        )
        registration["observation_count"] = int(registration.get("observation_count") or 0) + 1
        pulse_at = _parse_iso(registration.get("pulse_at"))
        current_at = _parse_iso(observed_at)
        age_min: float | None = None
        if pulse_at and current_at:
            age_min = max(0.0, (current_at - pulse_at).total_seconds() / 60.0)
            registration["age_min"] = round(age_min, 6)

        for threshold in FORWARD_THRESHOLDS:
            suffix = int(threshold)
            first_key = f"first_{suffix}pct_at"
            time_key = f"time_to_{suffix}pct_min"
            if registration.get(first_key) is None and return_pct >= threshold:
                registration[first_key] = observed_at
                if age_min is not None:
                    registration[time_key] = round(age_min, 6)
            elif registration.get(first_key) and registration.get(time_key) is None:
                first_at = _parse_iso(registration.get(first_key))
                if pulse_at and first_at:
                    registration[time_key] = round(
                        max(0.0, (first_at - pulse_at).total_seconds() / 60.0),
                        6,
                    )

        milestones = registration.setdefault("milestones", {})
        if age_min is not None:
            for target_min in FORWARD_MILESTONES_MIN:
                milestone_key = f"{target_min}m"
                if age_min < target_min or milestone_key in milestones:
                    continue
                milestones[milestone_key] = {
                    "target_min": target_min,
                    "captured_at": observed_at,
                    "captured_age_min": round(age_min, 6),
                    "late_by_min": round(max(0.0, age_min - target_min), 6),
                    "price": price,
                    "return_pct": round(return_pct, 6),
                    "mfe_pct": registration["max_return_pct"],
                    "mae_pct": registration["min_return_pct"],
                    "hit_5pct": bool(registration.get("first_5pct_at")),
                    "hit_10pct": bool(registration.get("first_10pct_at")),
                    "hit_20pct": bool(registration.get("first_20pct_at")),
                }
        registration["status"] = "TRACKING"

    state["last_evaluated_at"] = observed_at
    state["registrations"] = registrations
    rows = list(registrations.values())
    rows.sort(key=lambda row: str(row.get("pulse_at") or ""), reverse=True)

    tracked = [row for row in rows if row.get("observation_count")]
    milestone_counts = {
        f"{target_min}m": sum(
            f"{target_min}m" in (row.get("milestones") or {}) for row in rows
        )
        for target_min in FORWARD_MILESTONES_MIN
    }
    summary = {
        "model": f"{MODEL}_FORWARD_OUTCOME_V1",
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": observed_at,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "selection_uses_outcome": False,
        "new_pulse_registrations": len(pulse_event_rows),
        "counts": {
            "registrations": len(rows),
            "tracked": len(tracked),
            "source_not_current": sum(
                row.get("status") in {"SOURCE_NOT_CURRENT", "MARKET_PRICE_UNAVAILABLE"}
                for row in rows
            ),
            "market_price_unavailable": sum(
                row.get("status") == "MARKET_PRICE_UNAVAILABLE" for row in rows
            ),
            "hit_5pct": sum(bool(row.get("first_5pct_at")) for row in rows),
            "hit_10pct": sum(bool(row.get("first_10pct_at")) for row in rows),
            "hit_20pct": sum(bool(row.get("first_20pct_at")) for row in rows),
        },
        "milestone_counts": milestone_counts,
        "rows": rows,
        "policy": {
            "anchor": "MEANINGFUL_SONAR_PULSE_PRICE",
            "anchor_price_source": "UNIFIED_OPPORTUNITY_PROVENANCE_AT_PULSE",
            "forward_price_source": "FRESH_ROTATION_MARKET_MOVERS_RANK_INDEX",
            "continues_after_opportunity_exit": True,
            "new_binance_request": False,
            "thresholds_pct": list(FORWARD_THRESHOLDS),
            "milestones_min": list(FORWARD_MILESTONES_MIN),
            "milestone_capture": "FIRST_OBSERVATION_AT_OR_AFTER_TARGET_MINUTE",
            "outcome_changes_selection": False,
        },
    }
    return summary, state


FORWARD_V2_THRESHOLDS = (3.0, 5.0, 8.0, 10.0)
FORWARD_V2_MILESTONES_MIN = (15, 30, 60, 180)
FORWARD_V2_MODEL = "SPOT_V4_UNIFIED_ATTENTION_SONAR_FORWARD_V2"
FORWARD_V2_SCHEMA_VERSION = "2.0.0"


def extract_micro_sonar_market_prices(
    payload: Mapping[str, Any],
) -> tuple[dict[str, float], str | None]:
    prices: dict[str, float] = {}
    for row_raw in payload.get("rows") or []:
        row = _as_mapping(row_raw)
        symbol = str(row.get("symbol") or "")
        price = _as_float(row.get("price"))
        if symbol and price is not None and price > 0:
            prices[symbol] = price
    observed_at = payload.get("evaluated_at") or None
    return prices, str(observed_at) if observed_at else None


def _forward_v2_source(
    *,
    symbol: str,
    pulse_at: datetime,
    micro_prices: Mapping[str, Any],
    micro_price_observed_at: str | None,
    market_prices: Mapping[str, Any],
    market_price_observed_at: str | None,
    after: datetime | None = None,
) -> tuple[float, datetime, str] | None:
    candidates = (
        (
            "MICRO_SONAR_1M_SNAPSHOT",
            micro_prices,
            micro_price_observed_at,
        ),
        (
            "FRESH_ROTATION_MARKET_MOVERS_RANK_INDEX",
            market_prices,
            market_price_observed_at,
        ),
    )
    for source_name, board, observed_raw in candidates:
        observed = _parse_iso(observed_raw)
        price = _as_float(board.get(symbol))
        if observed is None or price is None or price <= 0:
            continue
        if observed < pulse_at:
            continue
        if after is not None and observed <= after:
            continue
        return price, observed, source_name
    return None


def update_forward_tracker_v2(
    snapshot: Mapping[str, Any],
    pulse_events: Iterable[Mapping[str, Any]],
    *,
    prior_state: Mapping[str, Any] | None = None,
    micro_prices: Mapping[str, Any] | None = None,
    micro_price_observed_at: str | None = None,
    market_prices: Mapping[str, Any] | None = None,
    market_price_observed_at: str | None = None,
    activation_git_sha: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Causal, forward-only Sonar pulse tracker.

    V2 is intentionally additive. It never imports/backfills V1 registrations and
    it never uses Unified Opportunity provenance as a market-price anchor.
    """
    evaluated_at = str(snapshot.get("evaluated_at") or _now_iso())
    pulse_rows = [dict(event) for event in pulse_events]
    state = deepcopy(dict(prior_state or {}))
    state.setdefault("model", f"{FORWARD_V2_MODEL}_STATE")
    state["schema_version"] = FORWARD_V2_SCHEMA_VERSION
    state.setdefault("activation_at", evaluated_at)
    state.setdefault("activation_git_sha", activation_git_sha)
    state["historical_backfill"] = False
    registrations = state.setdefault("registrations", {})

    activation_at = _parse_iso(state.get("activation_at"))
    micro_board = {
        str(symbol): price
        for symbol, raw_price in (micro_prices or {}).items()
        if (price := _as_float(raw_price)) is not None and price > 0
    }
    market_board = {
        str(symbol): price
        for symbol, raw_price in (market_prices or {}).items()
        if (price := _as_float(raw_price)) is not None and price > 0
    }

    newly_registered: set[str] = set()
    retroactive_rejected = 0
    duplicate_pulses = 0

    for event_raw in pulse_rows:
        event = _as_mapping(event_raw)
        opportunity_id = str(event.get("opportunity_id") or "")
        sequence = int(event.get("pulse_sequence") or 0)
        pulse_raw = event.get("observed_at")
        pulse_at = _parse_iso(pulse_raw)
        if not opportunity_id or sequence <= 0 or pulse_at is None:
            continue
        if activation_at is not None and pulse_at < activation_at:
            retroactive_rejected += 1
            continue

        pulse_id = f"{opportunity_id}:P{sequence}"
        if pulse_id in registrations:
            duplicate_pulses += 1
            continue

        registrations[pulse_id] = {
            "pulse_id": pulse_id,
            "opportunity_id": opportunity_id,
            "decision_id": event.get("decision_id"),
            "symbol": event.get("symbol"),
            "pulse_sequence": sequence,
            "pulse_at": pulse_at.isoformat(),
            "anchor_price": None,
            "anchor_price_observed_at": None,
            "anchor_price_source": None,
            "anchor_source_age_sec": None,
            "source_valid_at_registration": False,
            "anchor_attention_score": event.get("attention_score"),
            "anchor_sonar_state": event.get("sonar_state"),
            "pulse_reason_keys": list(event.get("pulse_reason_keys") or []),
            "evidence_flags": list(event.get("evidence_flags") or []),
            "observation_count": 0,
            "max_return_pct": 0.0,
            "min_return_pct": 0.0,
            "current_return_pct": 0.0,
            "milestones": {},
            "status": "WAIT_SOURCE_CURRENT",
        }
        for threshold in FORWARD_V2_THRESHOLDS:
            suffix = int(threshold)
            registrations[pulse_id][f"first_{suffix}pct_at"] = None
            registrations[pulse_id][f"time_to_{suffix}pct_min"] = None
        newly_registered.add(pulse_id)

    for pulse_id, registration in registrations.items():
        pulse_at = _parse_iso(registration.get("pulse_at"))
        symbol = str(registration.get("symbol") or "")
        if pulse_at is None or not symbol:
            registration["status"] = "INVALID_REGISTRATION"
            continue

        anchor = _as_float(registration.get("anchor_price"))
        if anchor is None or anchor <= 0:
            source = _forward_v2_source(
                symbol=symbol,
                pulse_at=pulse_at,
                micro_prices=micro_board,
                micro_price_observed_at=micro_price_observed_at,
                market_prices=market_board,
                market_price_observed_at=market_price_observed_at,
            )
            if source is None:
                registration["status"] = "WAIT_SOURCE_CURRENT"
                continue
            anchor, anchor_at, anchor_source = source
            registration["anchor_price"] = anchor
            registration["anchor_price_observed_at"] = anchor_at.isoformat()
            registration["anchor_price_source"] = anchor_source
            registration["anchor_source_age_sec"] = round(
                max(0.0, (anchor_at - pulse_at).total_seconds()), 6
            )
            registration["source_valid_at_registration"] = pulse_id in newly_registered
            last_source_at = None
        else:
            last_source_at = _parse_iso(registration.get("last_source_observed_at"))

        source = _forward_v2_source(
            symbol=symbol,
            pulse_at=pulse_at,
            micro_prices=micro_board,
            micro_price_observed_at=micro_price_observed_at,
            market_prices=market_board,
            market_price_observed_at=market_price_observed_at,
            after=last_source_at,
        )
        if source is None:
            if registration.get("observation_count"):
                registration["status"] = (
                    "RESOLVED_180M"
                    if "180m" in (registration.get("milestones") or {})
                    else "TRACKING"
                )
            else:
                registration["status"] = "WAIT_SOURCE_CURRENT"
            continue

        price, source_at, source_name = source
        anchor = _as_float(registration.get("anchor_price"))
        anchor_at = _parse_iso(registration.get("anchor_price_observed_at"))
        if (
            anchor is None
            or anchor <= 0
            or anchor_at is None
            or source_at < pulse_at
            or source_at < anchor_at
        ):
            registration["status"] = "WAIT_SOURCE_CURRENT"
            continue

        return_pct = (price / anchor - 1.0) * 100.0
        age_min = max(0.0, (source_at - pulse_at).total_seconds() / 60.0)
        registration["last_source_observed_at"] = source_at.isoformat()
        registration["last_price_source"] = source_name
        registration["last_price"] = price
        registration["last_observed_at"] = source_at.isoformat()
        registration["age_min"] = round(age_min, 6)
        registration["current_return_pct"] = round(return_pct, 6)
        registration["max_return_pct"] = round(
            max(float(registration.get("max_return_pct") or 0.0), return_pct), 6
        )
        registration["min_return_pct"] = round(
            min(float(registration.get("min_return_pct") or 0.0), return_pct), 6
        )
        registration["observation_count"] = int(
            registration.get("observation_count") or 0
        ) + 1

        for threshold in FORWARD_V2_THRESHOLDS:
            suffix = int(threshold)
            first_key = f"first_{suffix}pct_at"
            time_key = f"time_to_{suffix}pct_min"
            if registration.get(first_key) is None and return_pct >= threshold:
                registration[first_key] = source_at.isoformat()
                registration[time_key] = round(age_min, 6)

        milestones = registration.setdefault("milestones", {})
        for target_min in FORWARD_V2_MILESTONES_MIN:
            milestone_key = f"{target_min}m"
            if age_min < target_min or milestone_key in milestones:
                continue
            milestones[milestone_key] = {
                "target_min": target_min,
                "captured_at": source_at.isoformat(),
                "captured_age_min": round(age_min, 6),
                "late_by_min": round(max(0.0, age_min - target_min), 6),
                "price": price,
                "return_pct": round(return_pct, 6),
                "mfe_pct": registration["max_return_pct"],
                "mae_pct": registration["min_return_pct"],
                **{
                    f"hit_{int(threshold)}pct": bool(
                        registration.get(f"first_{int(threshold)}pct_at")
                    )
                    for threshold in FORWARD_V2_THRESHOLDS
                },
            }
        registration["status"] = (
            "RESOLVED_180M" if "180m" in milestones else "TRACKING"
        )

    state["last_evaluated_at"] = evaluated_at
    state["registrations"] = registrations
    rows = list(registrations.values())
    rows.sort(key=lambda row: str(row.get("pulse_at") or ""), reverse=True)

    counts = {
        "pulse_registrations": len(rows),
        "unique_opportunities": len(
            {str(row.get("opportunity_id")) for row in rows if row.get("opportunity_id")}
        ),
        "unique_symbols": len(
            {str(row.get("symbol")) for row in rows if row.get("symbol")}
        ),
        "unique_decision_ids": len(
            {str(row.get("decision_id")) for row in rows if row.get("decision_id")}
        ),
        "tracked": sum(bool(row.get("observation_count")) for row in rows),
        "wait_source_current": sum(
            row.get("status") == "WAIT_SOURCE_CURRENT" for row in rows
        ),
        "resolved_15m": sum("15m" in (row.get("milestones") or {}) for row in rows),
        "resolved_30m": sum("30m" in (row.get("milestones") or {}) for row in rows),
        "resolved_60m": sum("60m" in (row.get("milestones") or {}) for row in rows),
        "resolved_180m": sum("180m" in (row.get("milestones") or {}) for row in rows),
    }
    for threshold in FORWARD_V2_THRESHOLDS:
        suffix = int(threshold)
        counts[f"hit_{suffix}pct"] = sum(
            bool(row.get(f"first_{suffix}pct_at")) for row in rows
        )

    snapshot_v2 = {
        "model": FORWARD_V2_MODEL,
        "schema_version": FORWARD_V2_SCHEMA_VERSION,
        "evaluated_at": evaluated_at,
        "activation_at": state.get("activation_at"),
        "activation_git_sha": state.get("activation_git_sha"),
        "historical_backfill": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "selection_uses_outcome": False,
        "new_pulse_registrations": len(newly_registered),
        "retroactive_registration_rejected": retroactive_rejected,
        "duplicate_pulse_registration_attempts": duplicate_pulses,
        "counts": counts,
        "rows": rows,
        "policy": {
            "anchor": "FIRST_TIMESTAMP_VALID_MARKET_PRICE_AT_OR_AFTER_PULSE",
            "anchor_source_priority": [
                "MICRO_SONAR_1M_SNAPSHOT",
                "FRESH_ROTATION_MARKET_MOVERS_RANK_INDEX",
            ],
            "stale_provenance_anchor_allowed": False,
            "pre_pulse_outcome_update_allowed": False,
            "historical_backfill": False,
            "continues_after_opportunity_exit": True,
            "new_binance_request": False,
            "thresholds_pct": list(FORWARD_V2_THRESHOLDS),
            "milestones_min": list(FORWARD_V2_MILESTONES_MIN),
            "outcome_changes_selection": False,
        },
    }
    return snapshot_v2, state


def summarize_legacy_monitoring(events: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    by_symbol: dict[str, Counter[str]] = defaultdict(Counter)
    total = Counter()
    for event_raw in events:
        event = _as_mapping(event_raw)
        if event.get("event") != "V4_STAGE_CHANGE":
            continue
        state = str(event.get("state") or "")
        symbol = str(event.get("symbol") or "")
        if not symbol or state not in LEGACY_MONITORING_STATES | LEGACY_PROGRESS_STATES:
            continue
        total[state] += 1
        by_symbol[symbol][state] += 1

    rows = []
    for symbol, counts in by_symbol.items():
        monitoring = counts["V4_WATCH"] + counts["V4_ARMED"]
        if monitoring <= 0:
            continue
        rows.append({
            "symbol": symbol,
            "monitoring_events": monitoring,
            "watch_events": counts["V4_WATCH"],
            "armed_events": counts["V4_ARMED"],
            "ready_events": counts["V4_SHADOW_READY"],
            "position_events": counts["V4_POSITION_ACTIVE_SHADOW"],
        })
    rows.sort(key=lambda row: (-row["monitoring_events"], row["symbol"]))
    return {
        "source_class": "LEGACY_EVIDENCE_ONLY",
        "current_architecture_authority": "NONE",
        "event_counts": dict(total),
        "symbol_count": len(rows),
        "top_recurrence": rows[:100],
        "limitation": "LEGACY_STAGE_EVENTS_DO_NOT_CONTAIN_FORWARD_10PCT_20PCT_MAGNITUDE_FIELDS",
    }


def summarize_mover_registrations(payload: Mapping[str, Any]) -> dict[str, Any]:
    registrations = _as_mapping(payload.get("registrations"))
    by_tag: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for registration_raw in registrations.values():
        registration = _as_mapping(registration_raw)
        for tag in registration.get("category_tags") or []:
            by_tag[str(tag)].append(registration)

    summary: dict[str, Any] = {}
    for tag, rows in sorted(by_tag.items()):
        decisive = []
        tp1 = 0
        invalid = 0
        mfe: list[float] = []
        mae: list[float] = []
        tt: list[float] = []
        for row in rows:
            outcome = _as_mapping(row.get("outcome"))
            if outcome.get("decisive"):
                decisive.append(row)
            outcome_name = str(outcome.get("outcome") or "")
            if outcome_name == "TP1_FIRST":
                tp1 += 1
            if outcome_name == "INVALID_FIRST":
                invalid += 1
            for source, target in (
                (outcome.get("mfe_pct"), mfe),
                (outcome.get("mae_pct"), mae),
                (outcome.get("time_to_tp1_min"), tt),
            ):
                value = _as_float(source)
                if value is not None:
                    target.append(value)
        summary[tag] = {
            "sample_count": len(rows),
            "decisive_count": len(decisive),
            "tp1_first": tp1,
            "invalid_first": invalid,
            "tp1_rate_decisive_pct": (
                round(100.0 * tp1 / len(decisive), 4) if decisive else None
            ),
            "median_mfe_pct": median(mfe) if mfe else None,
            "median_mae_pct": median(mae) if mae else None,
            "median_time_to_tp1_min": median(tt) if tt else None,
        }
    return {
        "source_model": payload.get("model"),
        "category_summary": summary,
        "selection_uses_outcome": False,
        "automatic_promotion": False,
    }
