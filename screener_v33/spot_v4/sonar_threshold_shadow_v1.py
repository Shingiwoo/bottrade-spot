from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from itertools import product
from typing import Any, Mapping

MODEL = "SPOT_V4_SONAR_THRESHOLD_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

THRESHOLDS = (10.0, 12.5, 15.0, 20.0)
FORWARD_HITS = (3.0, 5.0, 8.0)
MILESTONES_MIN = (15, 30, 60, 180)
EMA_CACHE_TTL_MIN = 360.0
MICRO_MAX_AGE_MIN = 3.0
MAX_EMA_FETCH_PER_CYCLE = 20


def _as_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _as_float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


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


def _iso(value: datetime | None = None) -> str:
    stamp = value or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc).isoformat()


def _age_min(observed_at: Any, now: datetime) -> float | None:
    stamp = _parse_iso(observed_at)
    if stamp is None:
        return None
    return (now - stamp).total_seconds() / 60.0


def _threshold_label(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else str(value).replace(".", "p")


def cell_key(ema_threshold: float, change24_threshold: float) -> str:
    return (
        f"EMA{_threshold_label(ema_threshold)}_"
        f"CHANGE24_{_threshold_label(change24_threshold)}"
    )


def _ema_from_distance(price: float | None, distance_pct: float | None) -> float | None:
    if price is None or price <= 0 or distance_pct is None:
        return None
    denominator = 1.0 + distance_pct / 100.0
    if denominator <= 0:
        return None
    return price / denominator


def _distance_from_ema(price: float | None, ema50: float | None) -> float | None:
    if price is None or price <= 0 or ema50 is None or ema50 <= 0:
        return None
    return 100.0 * (price / ema50 - 1.0)


def fresh_rotation_index(payload: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}

    def add(symbol: Any, source: str, row: Mapping[str, Any]) -> None:
        sym = str(symbol or "").upper()
        if not sym:
            return
        current = result.setdefault(sym, {"symbol": sym, "sources": []})
        current["sources"] = sorted(set([*current.get("sources", []), source]))
        price = _as_float(row.get("price"))
        change24 = _as_float(row.get("change_24h_pct"))
        ema_dist = _as_float(row.get("ema50_d1_distance_pct"))
        if price is not None and price > 0:
            current["price"] = price
        if change24 is not None:
            current["change_24h_pct"] = change24
        if ema_dist is not None:
            current["ema50_d1_distance_pct"] = ema_dist
        if row.get("reason_codes"):
            current["reason_codes"] = sorted(
                set(
                    [
                        *current.get("reason_codes", []),
                        *[str(x) for x in row.get("reason_codes") or []],
                    ]
                )
            )

    for row_raw in payload.get("candidate_pool") or []:
        row = _as_mapping(row_raw)
        add(row.get("symbol"), "CANDIDATE_POOL", row)
    for row_raw in payload.get("candidates") or []:
        row = _as_mapping(row_raw)
        add(row.get("symbol"), "CANDIDATES", row)

    funnel = _as_mapping(payload.get("funnel_evidence"))
    for name in ("stage1_rejections", "prefilter_rejections", "flow_rejections"):
        for row_raw in funnel.get(name) or []:
            row = _as_mapping(row_raw)
            metrics = _as_mapping(row.get("metrics"))
            merged = {
                **dict(metrics),
                "price": row.get("price"),
                "reason_codes": row.get("reason_codes") or [],
            }
            add(row.get("symbol"), name.upper(), merged)

    movers = _as_mapping(_as_mapping(payload.get("market_movers")).get("rank_index"))
    for symbol_raw, row_raw in movers.items():
        row = _as_mapping(row_raw)
        add(
            symbol_raw,
            "MARKET_MOVER",
            {
                "price": row.get("price"),
                "change_24h_pct": row.get("change_24h_pct"),
            },
        )
    return result


def _micro_is_fresh(
    payload: Mapping[str, Any],
    now: datetime,
    max_age_min: float = MICRO_MAX_AGE_MIN,
) -> bool:
    age = _age_min(payload.get("evaluated_at"), now)
    return age is not None and 0.0 <= age <= max_age_min


def micro_index(
    payload: Mapping[str, Any],
    *,
    now: datetime,
) -> dict[str, Mapping[str, Any]]:
    if not _micro_is_fresh(payload, now):
        return {}
    result: dict[str, Mapping[str, Any]] = {}
    for row_raw in payload.get("rows") or []:
        row = _as_mapping(row_raw)
        symbol = str(row.get("symbol") or "").upper()
        if symbol:
            result[symbol] = row
    return result


def sonar_detected_rows(payload: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    rows: list[Mapping[str, Any]] = []
    for row_raw in payload.get("rows") or []:
        row = _as_mapping(row_raw)
        symbol = str(row.get("symbol") or "").upper()
        if not symbol:
            continue
        state = str(row.get("sonar_state") or "NORMAL")
        active60 = int(row.get("active_pulse_60m") or 0)
        pulse_qualified = bool(row.get("pulse_qualified"))
        if state != "NORMAL" or active60 > 0 or pulse_qualified:
            rows.append(row)
    return rows


def _price_for_symbol(
    symbol: str,
    *,
    sonar_row: Mapping[str, Any] | None,
    fresh_row: Mapping[str, Any] | None,
    micro_row: Mapping[str, Any] | None,
) -> tuple[float | None, str | None]:
    micro_price = _as_float(_as_mapping(micro_row).get("price"))
    if micro_price is not None and micro_price > 0:
        return micro_price, "MICRO_SONAR_1M"
    fresh_price = _as_float(_as_mapping(fresh_row).get("price"))
    if fresh_price is not None and fresh_price > 0:
        return fresh_price, "FRESH_ROTATION"
    sonar_price = _as_float(_as_mapping(sonar_row).get("current_price"))
    if sonar_price is not None and sonar_price > 0:
        return sonar_price, str(_as_mapping(sonar_row).get("price_source") or "SONAR")
    return None, None


def _cache_ema(
    cache: dict[str, Any],
    *,
    symbol: str,
    ema50: float,
    observed_at: str,
    source: str,
) -> None:
    if ema50 <= 0:
        return
    cache[symbol] = {
        "ema50_d1": float(ema50),
        "observed_at": observed_at,
        "source": source,
    }


def _cached_ema(
    cache: Mapping[str, Any],
    *,
    symbol: str,
    now: datetime,
) -> tuple[float | None, str | None]:
    row = _as_mapping(cache.get(symbol))
    ema50 = _as_float(row.get("ema50_d1"))
    age = _age_min(row.get("observed_at"), now)
    if ema50 is None or ema50 <= 0 or age is None or age < 0 or age > EMA_CACHE_TTL_MIN:
        return None, None
    return ema50, str(row.get("source") or "EMA_CACHE")


def symbols_requiring_ema(
    sonar_payload: Mapping[str, Any],
    fresh_rotation_payload: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    micro_payload: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> list[str]:
    stamp = now or datetime.now(timezone.utc)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    fresh_idx = fresh_rotation_index(fresh_rotation_payload)
    micro_idx = micro_index(micro_payload or {}, now=stamp)
    state = _as_mapping(prior_state)
    cache = _as_mapping(state.get("ema_cache"))
    missing: list[str] = []

    for row in sonar_detected_rows(sonar_payload):
        symbol = str(row.get("symbol") or "").upper()
        fresh_row = _as_mapping(fresh_idx.get(symbol))
        change24 = _as_float(fresh_row.get("change_24h_pct"))
        if change24 is None or change24 > max(THRESHOLDS):
            continue
        price, _ = _price_for_symbol(
            symbol,
            sonar_row=row,
            fresh_row=fresh_row,
            micro_row=micro_idx.get(symbol),
        )
        ema_dist = _as_float(fresh_row.get("ema50_d1_distance_pct"))
        ema50 = _ema_from_distance(_as_float(fresh_row.get("price")), ema_dist)
        if ema50 is not None:
            continue
        cached, _ = _cached_ema(cache, symbol=symbol, now=stamp)
        if cached is not None:
            continue
        if price is not None and price > 0:
            missing.append(symbol)
    return sorted(set(missing))


def _milestone_state() -> dict[str, Any]:
    return {str(value): None for value in MILESTONES_MIN}


def _update_registration(
    registration: dict[str, Any],
    *,
    price: float | None,
    observed_at: str,
) -> None:
    anchor = _as_float(registration.get("anchor_price"))
    start = _parse_iso(registration.get("registered_at"))
    now = _parse_iso(observed_at)
    if anchor is None or anchor <= 0 or price is None or price <= 0 or start is None or now is None:
        return

    age_min = max(0.0, (now - start).total_seconds() / 60.0)
    ret = 100.0 * (price / anchor - 1.0)
    registration["last_observed_at"] = observed_at
    registration["last_price"] = price
    registration["age_min"] = round(age_min, 4)
    registration["current_return_pct"] = round(ret, 6)
    registration["max_return_pct"] = round(
        max(_as_float(registration.get("max_return_pct")) or 0.0, ret), 6
    )
    registration["min_return_pct"] = round(
        min(_as_float(registration.get("min_return_pct")) or 0.0, ret), 6
    )

    for hit in FORWARD_HITS:
        key = f"first_{_threshold_label(hit)}pct_at"
        time_key = f"time_to_{_threshold_label(hit)}pct_min"
        if registration.get(key) is None and ret >= hit:
            registration[key] = observed_at
            registration[time_key] = round(age_min, 4)

    milestones = registration.setdefault("milestones", _milestone_state())
    for minute in MILESTONES_MIN:
        key = str(minute)
        if milestones.get(key) is None and age_min >= minute:
            milestones[key] = {
                "observed_at": observed_at,
                "age_min": round(age_min, 4),
                "return_pct": round(ret, 6),
                "mfe_pct": registration["max_return_pct"],
                "mae_pct": registration["min_return_pct"],
            }

    registration["matured_60m"] = age_min >= 60.0
    registration["noise_proxy_60m"] = bool(
        registration["matured_60m"] and registration.get("first_3pct_at") is None
    )
    registration["chase_proxy_60m"] = bool(
        registration["noise_proxy_60m"]
        and (_as_float(registration.get("min_return_pct")) or 0.0) <= -3.0
    )


def _matrix_cells() -> list[tuple[float, float, str]]:
    return [
        (ema, change24, cell_key(ema, change24))
        for ema, change24 in product(THRESHOLDS, THRESHOLDS)
    ]


def build_snapshot(
    sonar_payload: Mapping[str, Any],
    fresh_rotation_payload: Mapping[str, Any],
    *,
    prior_state: Mapping[str, Any] | None = None,
    micro_payload: Mapping[str, Any] | None = None,
    ema50_overrides: Mapping[str, Any] | None = None,
    now: datetime | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    stamp_dt = now or datetime.now(timezone.utc)
    if stamp_dt.tzinfo is None:
        stamp_dt = stamp_dt.replace(tzinfo=timezone.utc)
    stamp_dt = stamp_dt.astimezone(timezone.utc)
    observed_at = _iso(stamp_dt)

    state = deepcopy(dict(prior_state or {}))
    state.setdefault("model", f"{MODEL}_STATE")
    state["schema_version"] = SCHEMA_VERSION
    state.setdefault("activated_at", observed_at)
    ema_cache = state.setdefault("ema_cache", {})
    registrations = state.setdefault("registrations", {})

    for symbol_raw, ema_raw in (ema50_overrides or {}).items():
        ema50 = _as_float(ema_raw)
        if ema50 is not None and ema50 > 0:
            _cache_ema(
                ema_cache,
                symbol=str(symbol_raw).upper(),
                ema50=ema50,
                observed_at=observed_at,
                source="BINANCE_D1_DETECTED_SYMBOL",
            )

    fresh_idx = fresh_rotation_index(fresh_rotation_payload)
    micro_idx = micro_index(micro_payload or {}, now=stamp_dt)
    detected_rows = sonar_detected_rows(sonar_payload)
    sonar_by_symbol = {
        str(row.get("symbol") or "").upper(): row
        for row in detected_rows
    }

    price_board: dict[str, tuple[float, str]] = {}
    all_symbols = set(fresh_idx) | set(micro_idx) | set(sonar_by_symbol)
    for symbol in all_symbols:
        price, source = _price_for_symbol(
            symbol,
            sonar_row=sonar_by_symbol.get(symbol),
            fresh_row=fresh_idx.get(symbol),
            micro_row=micro_idx.get(symbol),
        )
        if price is not None and price > 0 and source:
            price_board[symbol] = (price, source)

    observations: list[dict[str, Any]] = []
    baseline_key = cell_key(10.0, 10.0)

    for row in detected_rows:
        symbol = str(row.get("symbol") or "").upper()
        opportunity_id = str(row.get("opportunity_id") or symbol)
        fresh_row = _as_mapping(fresh_idx.get(symbol))
        current_price, price_source = price_board.get(symbol, (None, None))
        change24 = _as_float(fresh_row.get("change_24h_pct"))

        ema_dist_fresh = _as_float(fresh_row.get("ema50_d1_distance_pct"))
        fresh_price = _as_float(fresh_row.get("price"))
        ema50 = _ema_from_distance(fresh_price, ema_dist_fresh)
        ema_source = None
        if ema50 is not None:
            ema_source = "FRESH_ROTATION_DERIVED_EMA50"
            _cache_ema(
                ema_cache,
                symbol=symbol,
                ema50=ema50,
                observed_at=observed_at,
                source=ema_source,
            )
        else:
            ema50, ema_source = _cached_ema(ema_cache, symbol=symbol, now=stamp_dt)

        ema_distance = _distance_from_ema(current_price, ema50)
        baseline_eligible = bool(
            ema_distance is not None
            and change24 is not None
            and ema_distance <= 10.0
            and change24 <= 10.0
        )

        eligible_cells: list[str] = []
        for ema_threshold, change24_threshold, key in _matrix_cells():
            eligible = bool(
                ema_distance is not None
                and change24 is not None
                and ema_distance <= ema_threshold
                and change24 <= change24_threshold
            )
            if not eligible:
                continue
            eligible_cells.append(key)
            if current_price is None or current_price <= 0:
                continue
            registration_id = f"{opportunity_id}:{key}"
            registration = registrations.get(registration_id)
            if not isinstance(registration, Mapping):
                registration = {
                    "registration_id": registration_id,
                    "opportunity_id": opportunity_id,
                    "symbol": symbol,
                    "cell": key,
                    "ema50_threshold_pct": ema_threshold,
                    "change24_threshold_pct": change24_threshold,
                    "registered_at": observed_at,
                    "anchor_price": current_price,
                    "anchor_price_source": price_source,
                    "anchor_ema50_d1_distance_pct": ema_distance,
                    "anchor_change_24h_pct": change24,
                    "anchor_sonar_state": row.get("sonar_state"),
                    "anchor_attention_score": row.get("attention_score"),
                    "anchor_activity_state": row.get("activity_state"),
                    "recaptured_vs_10_10": not baseline_eligible,
                    "max_return_pct": 0.0,
                    "min_return_pct": 0.0,
                    "current_return_pct": 0.0,
                    "milestones": _milestone_state(),
                    "matured_60m": False,
                    "noise_proxy_60m": False,
                    "chase_proxy_60m": False,
                }
                for hit in FORWARD_HITS:
                    registration[f"first_{_threshold_label(hit)}pct_at"] = None
                    registration[f"time_to_{_threshold_label(hit)}pct_min"] = None
                registrations[registration_id] = registration

        observations.append(
            {
                "symbol": symbol,
                "opportunity_id": opportunity_id,
                "sonar_state": row.get("sonar_state"),
                "activity_state": row.get("activity_state"),
                "attention_score": row.get("attention_score"),
                "current_price": current_price,
                "price_source": price_source,
                "ema50_d1": ema50,
                "ema50_source": ema_source,
                "ema50_d1_distance_pct": ema_distance,
                "change_24h_pct": change24,
                "baseline_10_10_eligible": baseline_eligible,
                "eligible_cells": eligible_cells,
                "fresh_sources": list(fresh_row.get("sources") or []),
                "fresh_reason_codes": list(fresh_row.get("reason_codes") or []),
                "metrics_complete": ema_distance is not None and change24 is not None,
            }
        )

    for registration_raw in registrations.values():
        if not isinstance(registration_raw, dict):
            continue
        symbol = str(registration_raw.get("symbol") or "").upper()
        price_tuple = price_board.get(symbol)
        _update_registration(
            registration_raw,
            price=price_tuple[0] if price_tuple else None,
            observed_at=observed_at,
        )

    matrix: dict[str, Any] = {}
    for ema_threshold, change24_threshold, key in _matrix_cells():
        eligible_now = [
            row for row in observations if key in (row.get("eligible_cells") or [])
        ]
        recaptured_now = [
            row for row in eligible_now if not bool(row.get("baseline_10_10_eligible"))
        ]
        regs = [
            row
            for row in registrations.values()
            if isinstance(row, Mapping) and row.get("cell") == key
        ]
        recaptured_regs = [row for row in regs if bool(row.get("recaptured_vs_10_10"))]
        matured = [row for row in regs if bool(row.get("matured_60m"))]
        recaptured_matured = [
            row for row in recaptured_regs if bool(row.get("matured_60m"))
        ]

        def hits(rows: list[Mapping[str, Any]], value: float) -> int:
            field = f"first_{_threshold_label(value)}pct_at"
            return sum(row.get(field) is not None for row in rows)

        matrix[key] = {
            "ema50_threshold_pct": ema_threshold,
            "change24_threshold_pct": change24_threshold,
            "eligible_now": len(eligible_now),
            "recaptured_vs_10_10_now": len(recaptured_now),
            "registrations_total": len(regs),
            "matured_60m": len(matured),
            "hit_3pct": hits(regs, 3.0),
            "hit_5pct": hits(regs, 5.0),
            "hit_8pct": hits(regs, 8.0),
            "noise_proxy_60m": sum(bool(row.get("noise_proxy_60m")) for row in matured),
            "chase_proxy_60m": sum(bool(row.get("chase_proxy_60m")) for row in matured),
            "recaptured_registrations": len(recaptured_regs),
            "recaptured_matured_60m": len(recaptured_matured),
            "recaptured_hit_3pct": hits(recaptured_regs, 3.0),
            "recaptured_hit_5pct": hits(recaptured_regs, 5.0),
            "recaptured_hit_8pct": hits(recaptured_regs, 8.0),
            "recaptured_noise_proxy_60m": sum(
                bool(row.get("noise_proxy_60m")) for row in recaptured_matured
            ),
            "recaptured_chase_proxy_60m": sum(
                bool(row.get("chase_proxy_60m")) for row in recaptured_matured
            ),
        }

    state["last_evaluated_at"] = observed_at
    state["ema_cache"] = ema_cache
    state["registrations"] = registrations

    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": observed_at,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "changes_admission": False,
        "changes_score": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "policy": {
            "scope": "SONAR_DETECTED_TWO_AXIS_SHADOW_ONLY",
            "ema50_thresholds_pct": list(THRESHOLDS),
            "change24_thresholds_pct": list(THRESHOLDS),
            "baseline_cell": baseline_key,
            "forward_hits_pct": list(FORWARD_HITS),
            "maturity_min": 60,
            "noise_proxy": "MATURED_60M_AND_NO_PLUS_3PCT",
            "chase_proxy": "NO_PLUS_3PCT_AND_MAE_LE_NEG_3PCT_BY_60M",
            "ema_cache_ttl_min": EMA_CACHE_TTL_MIN,
            "max_ema_fetch_per_cycle": MAX_EMA_FETCH_PER_CYCLE,
            "room_le_4pct_is_hard_blocker": False,
            "automatic_promotion": False,
        },
        "source": {
            "sonar_model": sonar_payload.get("model"),
            "sonar_evaluated_at": sonar_payload.get("evaluated_at"),
            "fresh_rotation_model": fresh_rotation_payload.get("model")
            or _as_mapping(fresh_rotation_payload.get("metadata")).get("model"),
            "fresh_rotation_captured_at": _as_mapping(
                fresh_rotation_payload.get("market_movers")
            ).get("captured_at_utc"),
            "micro_model": (micro_payload or {}).get("model"),
            "micro_evaluated_at": (micro_payload or {}).get("evaluated_at"),
            "micro_fresh": bool(micro_idx),
        },
        "counts": {
            "sonar_detected": len(detected_rows),
            "metrics_complete": sum(bool(row["metrics_complete"]) for row in observations),
            "metrics_incomplete": sum(not bool(row["metrics_complete"]) for row in observations),
            "registrations_total": len(registrations),
            "ema_cache_rows": len(ema_cache),
        },
        "observations": observations,
        "matrix": matrix,
    }
    return snapshot, state
