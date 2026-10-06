from __future__ import annotations

"""Adapt existing causal Sonar telemetry into Capital Rotation live evidence.

Only upstream research sources are used for Capital Rotation score components:
Micro Sonar, Unified Attention Sonar, and Major-Mover Precursor.

Fast Qualification / Entry Decision are deliberately excluded from scoring to
avoid circular authority. They may be attached separately for UI observability.
"""

from datetime import UTC, datetime
import math
from typing import Any, Mapping

from .capital_rotation_scoring_v1 import clamp, percentile_map

MODEL = "SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _num(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if out.tzinfo is None:
        out = out.replace(tzinfo=UTC)
    return out.astimezone(UTC)


def _index(payload: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in (payload.get("rows") or [])
        if isinstance(row, Mapping) and str(row.get("symbol") or "")
    }


def _rank_raw(sonar: Mapping[str, Any], micro: Mapping[str, Any]) -> float | None:
    sf = _map(sonar.get("features"))
    values = [
        (0.50, _num(micro.get("rank_delta_1m"))),
        (0.30, _num(sf.get("gainer_rank_delta_1h"))),
        (0.20, _num(sf.get("gainer_rank_delta_4h"))),
    ]
    available = [(w, v) for w, v in values if v is not None]
    if not available:
        return None
    denom = sum(w for w, _ in available)
    return sum(w * float(v) for w, v in available) / denom


def _volume_raw(
    sonar: Mapping[str, Any],
    micro: Mapping[str, Any],
    precursor: Mapping[str, Any],
) -> float | None:
    sf = _map(sonar.get("features"))
    immediate = _map(precursor.get("immediate_flow"))
    values = [
        (0.50, _num(micro.get("volume_ratio_vs_prior_median"))),
        (0.25, _num(sf.get("micro_volume_ratio"))),
        (0.25, _num(immediate.get("volume_ratio"))),
    ]
    available = [(w, v) for w, v in values if v is not None]
    if not available:
        return None
    denom = sum(w for w, _ in available)
    return sum(w * float(v) for w, v in available) / denom


def _live_rs_raw(sonar: Mapping[str, Any]) -> float | None:
    features = _map(sonar.get("features"))
    return _num(features.get("rs_1h_vs_btc_pct"))


def _price_persistence_raw(micro: Mapping[str, Any]) -> float | None:
    persistence = _map(micro.get("persistence_5m"))
    value = _num(persistence.get("net_return_pct"))
    if value is None:
        value = _num(micro.get("change_1m_pct"))
    return value


def _reservoir_raw(precursor: Mapping[str, Any]) -> float | None:
    reservoir = _map(precursor.get("reservoir_flow"))
    values = [
        (0.15, _num(reservoir.get("oi_delta_1h_pct"))),
        (0.20, _num(reservoir.get("oi_delta_8h_pct"))),
        (0.30, _num(reservoir.get("oi_delta_24h_pct"))),
        (0.35, _num(reservoir.get("oi_since_base_pct"))),
    ]
    available = [(w, v) for w, v in values if v is not None]
    if not available:
        return None
    denom = sum(w for w, _ in available)
    return sum(w * float(v) for w, v in available) / denom


def _oi_impulse_raw(precursor: Mapping[str, Any]) -> float | None:
    reservoir = _map(precursor.get("reservoir_flow"))
    return _num(reservoir.get("oi_delta_1h_pct"))


def _room_score(precursor: Mapping[str, Any]) -> float | None:
    room = _map(precursor.get("room"))
    pct = _num(room.get("room_pct"))
    if pct is None:
        return None
    return clamp(pct / 20.0, 0.0, 1.0) * 100.0


def _base_structure_score(precursor: Mapping[str, Any]) -> float | None:
    availability = _map(precursor.get("availability"))
    if str(availability.get("base") or "").upper() == "UNAVAILABLE":
        return None
    base = _map(precursor.get("base"))
    if not base:
        return None
    valid = base.get("valid")
    if valid is True:
        return 100.0
    if valid is False:
        return 0.0
    return 50.0


def _flow_present_factor(
    sonar: Mapping[str, Any],
    micro: Mapping[str, Any],
    precursor: Mapping[str, Any],
) -> float:
    flags = {str(x).upper() for x in (sonar.get("evidence_flags") or [])}
    immediate = _map(precursor.get("immediate_flow"))
    persistence = _map(micro.get("persistence_5m"))
    values = [0.0]
    if "TAKER_BUY_DOMINANT" in flags:
        values.append(1.0)
    if str(immediate.get("state") or "").upper() == "ACTIVE":
        values.append(0.75)
    if persistence.get("persistent_up") is True:
        values.append(0.50)
    return max(values)


def _buy_flow_raw(sonar: Mapping[str, Any], precursor: Mapping[str, Any]) -> float | None:
    flags = {str(x).upper() for x in (sonar.get("evidence_flags") or [])}
    immediate = _map(precursor.get("immediate_flow"))
    ratio = _num(immediate.get("taker_buy_sell_ratio"))
    if ratio is not None:
        # ratio 1.0 is neutral; clip a useful research range 0..2 to 0..100.
        return clamp(ratio / 2.0, 0.0, 1.0) * 100.0
    if "TAKER_BUY_DOMINANT" in flags:
        return 75.0
    return None


def _structure_trigger_score(
    sonar: Mapping[str, Any],
    precursor: Mapping[str, Any],
) -> tuple[float | None, bool]:
    flags = {str(x).upper() for x in (sonar.get("evidence_flags") or [])}
    pstate = str(precursor.get("state") or "").upper()
    accepted = bool(
        {"BREAKOUT_HOLD", "IGNITION_ACTIVE"} & flags
        or pstate == "IGNITION_ACTIVE"
    )
    if accepted:
        return 100.0, True
    if pstate == "IGNITION_READY":
        return 85.0, False
    if pstate == "HYPER_ARMED":
        return 70.0, False
    trigger = _map(precursor.get("trigger"))
    if trigger.get("very_near") is True:
        return 65.0, False
    if trigger.get("near") is True:
        return 55.0, False
    return None, False


def _penalties(sonar: Mapping[str, Any], precursor: Mapping[str, Any]) -> list[dict[str, Any]]:
    flags = {str(x).upper() for x in (sonar.get("decay_flags") or [])}
    rows: list[dict[str, Any]] = []
    mapping = {
        "FAILED_BREAKOUT": ("FAILED_BREAKOUT", 10.0),
        "MOVER_1H_DETERIORATION": ("RS_DETERIORATION", 8.0),
        "MOVER_LOSER_TRANSITION": ("RANK_DETERIORATION", 10.0),
        "WINDOW_ALIGNED_DOWN": ("RS_DETERIORATION", 8.0),
    }
    for flag, (penalty_type, points) in mapping.items():
        if flag in flags:
            rows.append({"type": penalty_type, "points": points, "source": flag})
    room = _map(precursor.get("room"))
    if room.get("blocked") is True:
        rows.append({"type": "INSIDE_MAJOR_SUPPLY", "points": 10.0, "source": "PRECURSOR_ROOM"})
    return rows


def _age_seconds(now: datetime, *timestamps: Any) -> float | None:
    parsed = [stamp for value in timestamps for stamp in [_dt(value)] if stamp is not None]
    if not parsed:
        return None
    latest = max(parsed)
    return max(0.0, (now - latest).total_seconds())


def build_live_context(
    *,
    unified_sonar: Mapping[str, Any],
    micro_sonar: Mapping[str, Any],
    major_mover: Mapping[str, Any],
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = (evaluated_at or datetime.now(UTC)).astimezone(UTC)
    sonar_idx = _index(unified_sonar)
    micro_idx = _index(micro_sonar)
    precursor_idx = _index(major_mover)
    symbols = sorted(set(sonar_idx) | set(micro_idx) | set(precursor_idx))

    rank_raw = {}
    volume_raw = {}
    live_rs_raw = {}
    persistence_raw = {}
    reservoir_raw = {}
    oi_impulse_raw = {}
    for symbol in symbols:
        sonar = sonar_idx.get(symbol) or {}
        micro = micro_idx.get(symbol) or {}
        precursor = precursor_idx.get(symbol) or {}
        rank_raw[symbol] = _rank_raw(sonar, micro)
        volume_raw[symbol] = _volume_raw(sonar, micro, precursor)
        live_rs_raw[symbol] = _live_rs_raw(sonar)
        persistence_raw[symbol] = _price_persistence_raw(micro)
        reservoir_raw[symbol] = _reservoir_raw(precursor)
        oi_impulse_raw[symbol] = _oi_impulse_raw(precursor)

    rank_score = percentile_map(rank_raw)
    volume_score = percentile_map(volume_raw)
    live_rs_score = percentile_map(live_rs_raw)
    persistence_score = percentile_map(persistence_raw)
    reservoir_score = percentile_map(reservoir_raw)
    oi_impulse_score = percentile_map(oi_impulse_raw)

    rows: dict[str, dict[str, Any]] = {}
    for symbol in symbols:
        sonar = sonar_idx.get(symbol) or {}
        micro = micro_idx.get(symbol) or {}
        precursor = precursor_idx.get(symbol) or {}
        structure_score, trigger_accepted = _structure_trigger_score(sonar, precursor)
        buy_score = _buy_flow_raw(sonar, precursor)
        # Freshness must follow per-symbol evidence timestamps, not producer
        # evaluation timestamps. A producer can refresh an empty/unchanged row.
        age = _age_seconds(
            now,
            sonar.get("last_seen_at"),
            micro.get("observed_at"),
        )
        rows[symbol] = {
            "symbol": symbol,
            "age_seconds": age,
            "live_rs_score": live_rs_score.get(symbol),
            "rank_velocity_score": rank_score.get(symbol),
            "volume_acceleration_score": volume_score.get(symbol),
            "oi_impulse_score": oi_impulse_score.get(symbol),
            "immediate_buy_flow_score": buy_score,
            "structure_trigger_score": structure_score,
            "price_persistence_score": persistence_score.get(symbol),
            "oi_reservoir_score": reservoir_score.get(symbol),
            "room_score": _room_score(precursor),
            "base_structure_score": _base_structure_score(precursor),
            "flow_present_factor": _flow_present_factor(sonar, micro, precursor),
            "trigger_accepted": trigger_accepted,
            "leader_history": bool(
                _map(_map(sonar.get("features")).get("leader_memory")).get(
                    "reacceleration_context"
                )
            ),
            "penalties": _penalties(sonar, precursor),
            "source_states": {
                "sonar_state": sonar.get("sonar_state"),
                "micro_state": micro.get("micro_state"),
                "major_mover_state": precursor.get("state"),
            },
            "source_provenance": {
                "unified_sonar_model": unified_sonar.get("model"),
                "micro_sonar_model": micro_sonar.get("model"),
                "major_mover_model": major_mover.get("model"),
                "unified_sonar_evaluated_at": unified_sonar.get("evaluated_at"),
                "micro_sonar_evaluated_at": micro_sonar.get("evaluated_at"),
                "major_mover_evaluated_at": major_mover.get("evaluated_at"),
            },
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        }

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": now.isoformat().replace("+00:00", "Z"),
        "source_models": {
            "unified_sonar": unified_sonar.get("model"),
            "micro_sonar": micro_sonar.get("model"),
            "major_mover": major_mover.get("model"),
        },
        "symbol_count": len(rows),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "fast_qualification_used_for_scoring": False,
        "entry_decision_used_for_scoring": False,
        "rows": rows,
    }
