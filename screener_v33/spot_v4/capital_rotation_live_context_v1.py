from __future__ import annotations

"""Adapt existing causal Sonar telemetry into Capital Rotation live evidence.

Capital Rotation score components reuse existing upstream research evidence.
B2 activates the research-only structure adapter built from Fast Qualification
and explicit Unified Sonar failure evidence. Entry Decision remains excluded
from scoring and no downstream trading authority is introduced.
"""

from datetime import UTC, datetime
import math
from typing import Any, Mapping

from .capital_rotation_scoring_v1 import clamp, percentile_map

MODEL = "SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1"
SCHEMA_VERSION = "1.7.0"
RS_SOURCE_MAX_AGE_SECONDS = 900.0
STRUCTURE_SOURCE_MAX_AGE_SECONDS = 900.0
ROOM_SOURCE_MAX_AGE_SECONDS = 900.0
BASE_SOURCE_MAX_AGE_SECONDS = 900.0
OI_SOURCE_MAX_AGE_SECONDS = 900.0
FLOW_SOURCE_MAX_AGE_SECONDS = 900.0
RS_SEMANTICS = "COIN_RETURN_MINUS_BTC_RETURN_1H_PCT_POINTS"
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
    raw = payload.get("rows") or []
    rows = raw.values() if isinstance(raw, Mapping) else raw
    return {
        str(row.get("symbol") or "").upper(): row
        for row in rows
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


def _rs_source_row(
    row: Mapping[str, Any] | None,
    *,
    source_model: Any,
    source_schema_version: Any,
    now: datetime,
) -> dict[str, Any]:
    base = {
        "status": "MISSING",
        "value": None,
        "source_model": source_model,
        "source_schema_version": source_schema_version,
        "opportunity_id": None,
        "market_context_id": None,
        "observed_at": None,
        "market_data_as_of": None,
        "coin_closed_bar_cutoff_at": None,
        "btc_closed_bar_cutoff_at": None,
        "age_seconds": None,
        "semantics": RS_SEMANTICS,
        "projection": {
            "rs_15m_vs_btc_pct": None,
            "rs_1h_vs_btc_pct": None,
            "rs_4h_vs_btc_pct": None,
            "rs_24h_vs_btc_pct": None,
            "rs_15m_slope": None,
            "rs_1h_slope": None,
            "rs_4h_slope": None,
        },
        "projection_complete": False,
    }
    if not row:
        return base

    base["opportunity_id"] = row.get("opportunity_id")
    base["market_context_id"] = row.get("market_context_id")
    base["observed_at"] = row.get("observed_at")
    base["market_data_as_of"] = row.get("market_data_as_of")
    cutoffs = _map(row.get("source_cutoffs"))
    base["coin_closed_bar_cutoff_at"] = cutoffs.get("coin_closed_bar_cutoff_at")
    base["btc_closed_bar_cutoff_at"] = cutoffs.get("btc_closed_bar_cutoff_at")

    observed_at = _dt(row.get("observed_at"))
    market_data_as_of = _dt(row.get("market_data_as_of"))
    if observed_at is None or market_data_as_of is None:
        base["status"] = "TIMESTAMP_INVALID"
        return base
    if observed_at > now or market_data_as_of > now:
        base["status"] = "FUTURE_REJECTED"
        return base

    age = max(0.0, (now - market_data_as_of).total_seconds())
    base["age_seconds"] = age
    if age > RS_SOURCE_MAX_AGE_SECONDS:
        base["status"] = "STALE_REJECTED"
        return base
    if row.get("causal_boundary_verified") is not True:
        base["status"] = "CAUSAL_BOUNDARY_UNVERIFIED"
        return base

    for key in ("coin_closed_bar_cutoff_at", "btc_closed_bar_cutoff_at"):
        stamp = _dt(base[key])
        if stamp is None:
            base["status"] = f"{key.upper()}_INVALID"
            return base
        if stamp > market_data_as_of or stamp > now:
            base["status"] = "FUTURE_CUTOFF_REJECTED"
            return base

    strength = _map(row.get("relative_strength"))
    projection = {
        "rs_15m_vs_btc_pct": _num(strength.get("coin_vs_btc_15m_pct_points")),
        "rs_1h_vs_btc_pct": _num(strength.get("coin_vs_btc_1h_pct_points")),
        "rs_4h_vs_btc_pct": _num(strength.get("coin_vs_btc_4h_pct_points")),
        "rs_24h_vs_btc_pct": _num(strength.get("coin_vs_btc_24h_pct_points")),
        "rs_15m_slope": _num(strength.get("rs_slope_15m_pp")),
        "rs_1h_slope": _num(strength.get("rs_slope_1h_pp")),
        "rs_4h_slope": _num(strength.get("rs_slope_4h_pp")),
    }
    value = projection["rs_1h_vs_btc_pct"]
    if value is None:
        base["status"] = "RS_VALUE_MISSING"
        return base

    base["status"] = "AVAILABLE"
    base["value"] = value
    base["projection"] = projection
    base["projection_complete"] = all(
        item is not None for item in projection.values()
    )
    return base


def _index_rs_sources(
    payload: Mapping[str, Any],
    *,
    now: datetime,
) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[Mapping[str, Any]]] = {}
    for row in payload.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        symbol = str(row.get("symbol") or "").upper().strip()
        if symbol:
            grouped.setdefault(symbol, []).append(row)

    result: dict[str, dict[str, Any]] = {}
    for symbol, rows in grouped.items():
        evaluated = [
            _rs_source_row(
                row,
                source_model=payload.get("model"),
                source_schema_version=payload.get("schema_version"),
                now=now,
            )
            for row in rows
        ]
        available = [item for item in evaluated if item["status"] == "AVAILABLE"]
        pool = available or evaluated
        pool.sort(
            key=lambda item: (
                _dt(item.get("observed_at")) or datetime.min.replace(tzinfo=UTC),
                str(item.get("opportunity_id") or ""),
            ),
            reverse=True,
        )
        result[symbol] = pool[0]
    return result


def _price_persistence_raw(micro: Mapping[str, Any]) -> float | None:
    persistence = _map(micro.get("persistence_5m"))
    value = _num(persistence.get("net_return_pct"))
    if value is None:
        value = _num(micro.get("change_1m_pct"))
    return value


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


def _persistent_buy_flow_score(flow: Mapping[str, Any]) -> float | None:
    latest = _num(flow.get("taker_ratio_latest"))
    status = str(flow.get("taker_sequence_status") or "").upper()
    if latest is None or status != "COMPLETE":
        return None
    if str(flow.get("buy_flow_state") or "").upper() != "PERSISTENT_BUY":
        return 0.0
    return clamp(latest / 2.0, 0.0, 1.0) * 100.0


def _structure_source_row(
    row: Mapping[str, Any] | None,
    *,
    now: datetime,
) -> dict[str, Any]:
    base = {
        "status": "MISSING",
        "score": None,
        "trigger_accepted": None,
        "age_seconds": None,
        "row": {},
    }
    if not row:
        return base

    observed_at = _dt(row.get("source_evaluated_at"))
    if observed_at is None:
        base["status"] = "TIMESTAMP_INVALID"
        return base
    if observed_at > now:
        base["status"] = "FUTURE_REJECTED"
        return base
    age = max(0.0, (now - observed_at).total_seconds())
    base["age_seconds"] = age
    if age > STRUCTURE_SOURCE_MAX_AGE_SECONDS:
        base["status"] = "STALE_REJECTED"
        return base

    failed_breakout = row.get("failed_breakout")
    failed_reclaim = row.get("failed_reclaim")
    accepted = row.get("trigger_accepted")
    base["status"] = "AVAILABLE"
    base["row"] = dict(row)
    if failed_breakout is True or failed_reclaim is True:
        base["score"] = 0.0
        base["trigger_accepted"] = False
    elif accepted is True:
        base["score"] = 100.0
        base["trigger_accepted"] = True
    elif accepted is False:
        base["trigger_accepted"] = False
    else:
        base["trigger_accepted"] = None
    return base


def _flow_source_row(
    row: Mapping[str, Any] | None,
    *,
    now: datetime,
) -> dict[str, Any]:
    base = {"status": "MISSING", "age_seconds": None, "row": {}}
    if not row:
        return base
    observed_at = _dt(row.get("source_observed_at"))
    if observed_at is None:
        base["status"] = "TIMESTAMP_INVALID"
        return base
    if observed_at > now:
        base["status"] = "FUTURE_REJECTED"
        return base
    age = max(0.0, (now - observed_at).total_seconds())
    base["age_seconds"] = age
    if age > FLOW_SOURCE_MAX_AGE_SECONDS:
        base["status"] = "STALE_REJECTED"
        return base
    status = str(row.get("source_status") or "MISSING").upper()
    base["status"] = status
    if status in {"AVAILABLE", "PARTIAL", "UNAVAILABLE_FUTURES"}:
        base["row"] = dict(row)
    return base


def _oi_source_row(
    row: Mapping[str, Any] | None,
    *,
    now: datetime,
) -> dict[str, Any]:
    base = {
        "status": "MISSING",
        "age_seconds": None,
        "row": {},
    }
    if not row:
        return base

    observed_at = _dt(row.get("source_observed_at"))
    if observed_at is None:
        base["status"] = "TIMESTAMP_INVALID"
        return base
    if observed_at > now:
        base["status"] = "FUTURE_REJECTED"
        return base

    age = max(0.0, (now - observed_at).total_seconds())
    base["age_seconds"] = age
    if age > OI_SOURCE_MAX_AGE_SECONDS:
        base["status"] = "STALE_REJECTED"
        return base

    status = str(row.get("source_status") or "MISSING").upper()
    base["status"] = status
    if status in {"AVAILABLE", "UNAVAILABLE_FUTURES"}:
        base["row"] = dict(row)
    return base


def _base_source_row(
    row: Mapping[str, Any] | None,
    *,
    now: datetime,
) -> dict[str, Any]:
    base = {
        "status": "MISSING",
        "score": None,
        "age_seconds": None,
        "row": {},
    }
    if not row:
        return base

    observed_at = _dt(row.get("source_evaluated_at"))
    if observed_at is None:
        base["status"] = "TIMESTAMP_INVALID"
        return base
    if observed_at > now:
        base["status"] = "FUTURE_REJECTED"
        return base

    age = max(0.0, (now - observed_at).total_seconds())
    base["age_seconds"] = age
    if age > BASE_SOURCE_MAX_AGE_SECONDS:
        base["status"] = "STALE_REJECTED"
        return base

    status = str(row.get("source_status") or "AVAILABLE").upper()
    base["status"] = status
    if status != "AVAILABLE":
        return base

    base["row"] = dict(row)
    valid = row.get("base_valid")
    if valid is True:
        base["score"] = 100.0
    elif valid is False:
        base["score"] = 0.0
    return base


def _room_source_row(
    row: Mapping[str, Any] | None,
    *,
    now: datetime,
) -> dict[str, Any]:
    base = {
        "status": "MISSING",
        "score": None,
        "age_seconds": None,
        "row": {},
    }
    if not row:
        return base

    observed_at = _dt(row.get("source_evaluated_at"))
    if observed_at is None:
        base["status"] = "TIMESTAMP_INVALID"
        return base
    if observed_at > now:
        base["status"] = "FUTURE_REJECTED"
        return base

    age = max(0.0, (now - observed_at).total_seconds())
    base["age_seconds"] = age
    if age > ROOM_SOURCE_MAX_AGE_SECONDS:
        base["status"] = "STALE_REJECTED"
        return base

    base["status"] = str(row.get("source_status") or "AVAILABLE").upper()
    if base["status"] != "AVAILABLE":
        return base

    base["row"] = dict(row)
    room_pct = _num(row.get("room_pct"))
    if row.get("hard_block") is True:
        base["score"] = 0.0
    elif room_pct is not None:
        base["score"] = clamp(room_pct / 20.0, 0.0, 1.0) * 100.0
    elif row.get("open_room_no_active_resistance") is True:
        base["score"] = 100.0
    return base


def _penalties(
    sonar: Mapping[str, Any],
    structure: Mapping[str, Any],
    room: Mapping[str, Any],
) -> list[dict[str, Any]]:
    flags = {str(x).upper() for x in (sonar.get("decay_flags") or [])}
    rows: list[dict[str, Any]] = []
    mapping = {
        "MOVER_1H_DETERIORATION": ("RS_DETERIORATION", 8.0),
        "MOVER_LOSER_TRANSITION": ("RANK_DETERIORATION", 10.0),
        "WINDOW_ALIGNED_DOWN": ("RS_DETERIORATION", 8.0),
    }
    for flag, (penalty_type, points) in mapping.items():
        if flag in flags:
            rows.append({"type": penalty_type, "points": points, "source": flag})
    if structure.get("failed_breakout") is True:
        rows.append({
            "type": "FAILED_BREAKOUT",
            "points": 10.0,
            "source": "STRUCTURE_ADAPTER",
        })
    if structure.get("failed_reclaim") is True:
        rows.append({
            "type": "FAILED_RECLAIM",
            "points": 10.0,
            "source": "STRUCTURE_ADAPTER",
        })
    if room.get("hard_block") is True:
        rows.append({
            "type": "INSIDE_MAJOR_SUPPLY",
            "points": 10.0,
            "source": "ROOM_ADAPTER",
        })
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
    unified_market_context: Mapping[str, Any] | None = None,
    structure_adapter: Mapping[str, Any] | None = None,
    room_adapter: Mapping[str, Any] | None = None,
    base_adapter: Mapping[str, Any] | None = None,
    oi_adapter: Mapping[str, Any] | None = None,
    flow_adapter: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = (evaluated_at or datetime.now(UTC)).astimezone(UTC)
    sonar_idx = _index(unified_sonar)
    micro_idx = _index(micro_sonar)
    precursor_idx = _index(major_mover)
    market_context = unified_market_context or {}
    structure_payload = structure_adapter or {}
    structure_adapter_active = bool(structure_payload.get("model"))
    structure_idx = _index(structure_payload)
    room_payload = room_adapter or {}
    room_adapter_active = bool(room_payload.get("model"))
    room_idx = _index(room_payload)
    base_payload = base_adapter or {}
    base_adapter_active = bool(base_payload.get("model"))
    base_idx = _index(base_payload)
    oi_payload = oi_adapter or {}
    oi_adapter_active = bool(oi_payload.get("model"))
    oi_idx = _index(oi_payload)
    flow_payload = flow_adapter or {}
    flow_adapter_active = bool(flow_payload.get("model"))
    flow_idx = _index(flow_payload)
    rs_sources = _index_rs_sources(market_context, now=now)
    symbols = sorted(
        set(sonar_idx)
        | set(micro_idx)
        | set(precursor_idx)
        | set(rs_sources)
        | set(structure_idx)
        | set(room_idx)
        | set(base_idx)
        | set(oi_idx)
        | set(flow_idx)
    )

    rank_raw = {}
    volume_raw = {}
    live_rs_raw = {}
    persistence_raw = {}
    oi_sources = {
        symbol: _oi_source_row(oi_idx.get(symbol), now=now)
        for symbol in symbols
    }
    flow_sources = {
        symbol: _flow_source_row(flow_idx.get(symbol), now=now)
        for symbol in symbols
    }
    reservoir_raw = {}
    oi_impulse_raw = {}
    for symbol in symbols:
        sonar = sonar_idx.get(symbol) or {}
        micro = micro_idx.get(symbol) or {}
        precursor = precursor_idx.get(symbol) or {}
        oi_row = _map((oi_sources.get(symbol) or {}).get("row"))
        rank_raw[symbol] = _rank_raw(sonar, micro)
        volume_raw[symbol] = _volume_raw(sonar, micro, precursor)
        live_rs_raw[symbol] = (rs_sources.get(symbol) or {}).get("value")
        persistence_raw[symbol] = _price_persistence_raw(micro)
        reservoir_raw[symbol] = _num(oi_row.get("oi_reservoir_raw"))
        oi_impulse_raw[symbol] = _num(oi_row.get("oi_impulse_raw"))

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
        structure_source = _structure_source_row(
            structure_idx.get(symbol),
            now=now,
        )
        structure_row = _map(structure_source.get("row"))
        structure_score = structure_source.get("score")
        trigger_accepted = structure_source.get("trigger_accepted")
        room_source = _room_source_row(
            room_idx.get(symbol),
            now=now,
        )
        room_row = _map(room_source.get("row"))
        base_source = _base_source_row(
            base_idx.get(symbol),
            now=now,
        )
        base_row = _map(base_source.get("row"))
        oi_source = oi_sources.get(symbol) or _oi_source_row(None, now=now)
        oi_row = _map(oi_source.get("row"))
        flow_source = flow_sources.get(symbol) or _flow_source_row(None, now=now)
        flow_row = _map(flow_source.get("row"))
        buy_score = _persistent_buy_flow_score(flow_row)
        rs_source = rs_sources.get(symbol) or _rs_source_row(
            None,
            source_model=market_context.get("model"),
            source_schema_version=market_context.get("schema_version"),
            now=now,
        )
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
            "live_rs_1h_pct_points": rs_source.get("value"),
            "live_rs_projection": dict(_map(rs_source.get("projection"))),
            "rank_velocity_score": rank_score.get(symbol),
            "volume_acceleration_score": volume_score.get(symbol),
            "oi_impulse_score": oi_impulse_score.get(symbol),
            "oi_impulse_raw": oi_row.get("oi_impulse_raw"),
            "immediate_buy_flow_score": buy_score,
            "flow_evidence": dict(flow_row),
            "flow_source_status": flow_source.get("status"),
            "flow_source_age_seconds": flow_source.get("age_seconds"),
            "taker_ratio_latest": flow_row.get("taker_ratio_latest"),
            "taker_ratio_previous": flow_row.get("taker_ratio_previous"),
            "taker_ratio_persistence": flow_row.get("taker_ratio_persistence"),
            "taker_sequence_status": flow_row.get("taker_sequence_status"),
            "buy_flow_state": flow_row.get("buy_flow_state"),
            "persistent_buy_confirmed": flow_row.get("persistent_buy_confirmed"),
            "funding_rate_pct": flow_row.get("funding_rate_pct"),
            "funding_context": flow_row.get("funding_context"),
            "global_long_short_ratio": flow_row.get("global_long_short_ratio"),
            "top_account_long_short_ratio": flow_row.get("top_account_long_short_ratio"),
            "top_position_long_short_ratio": flow_row.get("top_position_long_short_ratio"),
            "structure_trigger_score": structure_score,
            "price_persistence_score": persistence_score.get(symbol),
            "oi_reservoir_score": reservoir_score.get(symbol),
            "oi_reservoir_raw": oi_row.get("oi_reservoir_raw"),
            "oi_reservoir_evidence": dict(oi_row),
            "oi_source_status": oi_source.get("status"),
            "oi_source_age_seconds": oi_source.get("age_seconds"),
            "derivatives_availability": oi_row.get("derivatives_availability"),
            "oi_delta_1h_pct": oi_row.get("oi_delta_1h_pct"),
            "oi_delta_8h_pct": oi_row.get("oi_delta_8h_pct"),
            "oi_delta_24h_pct": oi_row.get("oi_delta_24h_pct"),
            "oi_since_base_pct": oi_row.get("oi_since_base_pct"),
            "open_interest_value": oi_row.get("open_interest_value"),
            "room_score": room_source.get("score"),
            "room_evidence": dict(room_row),
            "room_source_status": room_source.get("status"),
            "room_source_age_seconds": room_source.get("age_seconds"),
            "nearest_supply": room_row.get("nearest_supply"),
            "major_htf_supply": room_row.get("major_htf_supply"),
            "room_pct": room_row.get("room_pct"),
            "base_structure_score": base_source.get("score"),
            "base_evidence": dict(base_row),
            "base_source_status": base_source.get("status"),
            "base_source_age_seconds": base_source.get("age_seconds"),
            "base_type": base_row.get("base_type"),
            "base_timestamp": base_row.get("base_timestamp"),
            "base_valid": base_row.get("base_valid"),
            "reaccumulation_state": base_row.get("reaccumulation_state"),
            "flow_present_factor": _flow_present_factor(sonar, micro, precursor),
            "trigger_accepted": trigger_accepted,
            "structure_trigger_evidence": dict(structure_row),
            "structure_source_status": structure_source.get("status"),
            "structure_source_age_seconds": structure_source.get("age_seconds"),
            "leader_history": bool(
                _map(_map(sonar.get("features")).get("leader_memory")).get(
                    "reacceleration_context"
                )
            ),
            "penalties": _penalties(sonar, structure_row, room_row),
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
                "structure_adapter_model": structure_payload.get("model"),
                "structure_adapter_schema_version": structure_payload.get("schema_version"),
                "structure_adapter_source_evaluated_at": structure_payload.get("source_evaluated_at"),
                "structure_source_status": structure_source.get("status"),
                "structure_source_age_seconds": structure_source.get("age_seconds"),
                "structure_source_max_age_seconds": STRUCTURE_SOURCE_MAX_AGE_SECONDS,
                "room_adapter_model": room_payload.get("model"),
                "room_adapter_schema_version": room_payload.get("schema_version"),
                "room_adapter_source_evaluated_at": room_payload.get("source_evaluated_at"),
                "room_source_status": room_source.get("status"),
                "room_source_age_seconds": room_source.get("age_seconds"),
                "room_source_max_age_seconds": ROOM_SOURCE_MAX_AGE_SECONDS,
                "room_source_semantics": "FAST_QUALIFICATION_SNR_NEAREST_RESISTANCE",
                "base_adapter_model": base_payload.get("model"),
                "base_adapter_schema_version": base_payload.get("schema_version"),
                "base_adapter_source_evaluated_at": base_payload.get("source_evaluated_at"),
                "base_source_status": base_source.get("status"),
                "base_source_age_seconds": base_source.get("age_seconds"),
                "base_source_max_age_seconds": BASE_SOURCE_MAX_AGE_SECONDS,
                "base_source_semantics": "FAST_QUALIFICATION_ACCEPTED_SUPPORT_RETEST_PLUS_STRUCTURE",
                "oi_adapter_model": oi_payload.get("model"),
                "oi_adapter_schema_version": oi_payload.get("schema_version"),
                "oi_adapter_source_model": oi_payload.get("source_model"),
                "oi_adapter_source_schema_version": oi_payload.get("source_schema_version"),
                "oi_adapter_source_observed_at": oi_payload.get("source_observed_at"),
                "oi_source_status": oi_source.get("status"),
                "oi_source_age_seconds": oi_source.get("age_seconds"),
                "oi_source_max_age_seconds": OI_SOURCE_MAX_AGE_SECONDS,
                "oi_reservoir_semantics": "WEIGHTED_OI_1H_8H_24H_SINCE_BASE_AVAILABLE_COMPONENTS",
                "oi_impulse_semantics": "OI_DELTA_1H_ONLY",
                "oi_reservoir_equals_oi_impulse": False,
                "flow_adapter_model": flow_payload.get("model"),
                "flow_adapter_schema_version": flow_payload.get("schema_version"),
                "flow_adapter_source_model": flow_payload.get("source_model"),
                "flow_adapter_source_schema_version": flow_payload.get("source_schema_version"),
                "flow_adapter_source_observed_at": flow_payload.get("source_observed_at"),
                "flow_source_status": flow_source.get("status"),
                "flow_source_age_seconds": flow_source.get("age_seconds"),
                "flow_source_max_age_seconds": FLOW_SOURCE_MAX_AGE_SECONDS,
                "single_taker_print_is_confirmation": False,
                "taker_persistence_semantics": "TWO_CONSECUTIVE_1H_TAKER_RATIOS_ABOVE_ONE",
                "rs_source_model": rs_source.get("source_model"),
                "rs_source_schema_version": rs_source.get("source_schema_version"),
                "rs_source_status": rs_source.get("status"),
                "rs_source_opportunity_id": rs_source.get("opportunity_id"),
                "rs_source_market_context_id": rs_source.get("market_context_id"),
                "rs_observed_at": rs_source.get("observed_at"),
                "rs_market_data_as_of": rs_source.get("market_data_as_of"),
                "rs_coin_closed_bar_cutoff_at": rs_source.get("coin_closed_bar_cutoff_at"),
                "rs_btc_closed_bar_cutoff_at": rs_source.get("btc_closed_bar_cutoff_at"),
                "rs_source_age_seconds": rs_source.get("age_seconds"),
                "rs_source_max_age_seconds": RS_SOURCE_MAX_AGE_SECONDS,
                "rs_semantics": rs_source.get("semantics"),
                "rs_value_1h_pct_points": rs_source.get("value"),
                "rs_projection_complete": rs_source.get("projection_complete"),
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
            "unified_market_context": market_context.get("model"),
            "structure_adapter": structure_payload.get("model"),
            "room_adapter": room_payload.get("model"),
            "base_adapter": base_payload.get("model"),
            "oi_adapter": oi_payload.get("model"),
            "flow_adapter": flow_payload.get("model"),
        },
        "symbol_count": len(rows),
        "rs_projection_fields": [
            "rs_15m_vs_btc_pct",
            "rs_1h_vs_btc_pct",
            "rs_4h_vs_btc_pct",
            "rs_24h_vs_btc_pct",
            "rs_15m_slope",
            "rs_1h_slope",
            "rs_4h_slope",
        ],
        "flow_source_counts": {
            status: sum(
                1 for row in rows.values()
                if str(row.get("flow_source_status") or "MISSING") == status
            )
            for status in sorted(
                {str(row.get("flow_source_status") or "MISSING") for row in rows.values()}
            )
        },
        "oi_source_counts": {
            status: sum(
                1
                for row in rows.values()
                if str(row.get("oi_source_status") or "MISSING") == status
            )
            for status in sorted(
                {str(row.get("oi_source_status") or "MISSING") for row in rows.values()}
            )
        },
        "rs_source_counts": {
            status: sum(
                1
                for row in rows.values()
                if str(_map(row.get("source_provenance")).get("rs_source_status") or "MISSING")
                == status
            )
            for status in sorted(
                {
                    str(
                        _map(row.get("source_provenance")).get("rs_source_status")
                        or "MISSING"
                    )
                    for row in rows.values()
                }
            )
        },
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "fast_qualification_used_for_scoring": (
            structure_adapter_active
            or room_adapter_active
            or base_adapter_active
        ),
        "structure_adapter_used_for_scoring": structure_adapter_active,
        "room_adapter_used_for_scoring": room_adapter_active,
        "major_mover_room_used_for_scoring": False,
        "base_adapter_used_for_scoring": base_adapter_active,
        "major_mover_base_used_for_scoring": False,
        "oi_adapter_used_for_scoring": oi_adapter_active,
        "major_mover_precursor_oi_used_for_scoring": False,
        "flow_adapter_used_for_scoring": flow_adapter_active,
        "major_mover_precursor_taker_used_for_scoring": False,
        "unified_sonar_taker_fallback_used_for_scoring": False,
        "entry_decision_used_for_scoring": False,
        "rows": rows,
    }
