from __future__ import annotations

"""Lane-specific causal geometry extension for Entry Planner Shadow V1.1.

V1 remains the baseline.  This module only adds geometry ownership for four
Strategy Matrix cells with the strongest current forward/historical separation.
All market data is bounded to detection time; no outcome field is consumed.
"""

from copy import deepcopy
from typing import Any, Callable, Mapping

import pandas as pd

from screener_v33.indicators import structural_trade_reference
from screener_v33.support_resistance import extract_support_resistance
from screener_v33.spot_v4 import causal_geometry_freezer as v1

MODEL = "SPOT_V4_CAUSAL_GEOMETRY_FREEZER_ADAPTER_V1_1"
SCHEMA_VERSION = "1.1.0"
EXECUTION_EFFECT = "NONE"
PRODUCTION_MUTATION = False
STRATEGY_MUTATION = False
READY_MUTATION = False
TELEGRAM_MUTATION = False
PAPER_MUTATION = False
LIVE_ORDER_CHANGE = False
SELECTION_USES_OUTCOME = False
HISTORICAL_BACKFILL = False

V11_CELL_POLICY: dict[str, dict[str, Any]] = {
    "MEDIUM_MOMENTUM": {
        "entry_type": "PENDING_RETEST",
        "timeframes": ("15m", "1h"),
        "owner_mode": "INITIAL_IMPULSE_15M",
        "prefer_role_reversal": True,
    },
    "SWING_MOMENTUM": {
        "entry_type": "PENDING_RETEST",
        "timeframes": ("1h", "4h"),
        "owner_mode": "BREAKOUT",
        "prefer_role_reversal": True,
    },
    "MEDIUM_TREND_FOLLOWING": {
        "entry_type": "PENDING_PULLBACK",
        "timeframes": ("15m", "1h"),
        "owner_mode": "PULLBACK",
        "prefer_role_reversal": False,
    },
    "SWING_TREND_FOLLOWING": {
        "entry_type": "PENDING_PULLBACK",
        "timeframes": ("1h", "4h"),
        "owner_mode": "PULLBACK",
        "prefer_role_reversal": False,
    },
}


def _float(value: Any) -> float | None:
    return v1._float(value)


def _active_lane_supports(
    snr: Mapping[str, Any], *, price: float, timeframes: tuple[str, ...]
) -> list[dict[str, Any]]:
    by_tf = snr.get("by_timeframe")
    if not isinstance(by_tf, Mapping):
        return []
    rows: list[dict[str, Any]] = []
    for timeframe in timeframes:
        tf_payload = by_tf.get(timeframe)
        if not isinstance(tf_payload, Mapping):
            continue
        zones = tf_payload.get("zones")
        if not isinstance(zones, list):
            continue
        for raw in zones:
            if not isinstance(raw, Mapping):
                continue
            zone = dict(raw)
            if str(zone.get("state") or "").upper() != "ACTIVE":
                continue
            if str(zone.get("direction") or "").upper() != "SUPPORT":
                continue
            if not bool(zone.get("maturity_pass", True)):
                continue
            top = _float(zone.get("top"))
            bottom = _float(zone.get("bottom"))
            if top is None or bottom is None or bottom <= 0 or top <= 0:
                continue
            if bottom >= price:
                continue
            zone["timeframe"] = str(zone.get("timeframe") or timeframe)
            rows.append(zone)
    rows.sort(
        key=lambda row: (
            -min(float(row.get("top") or 0.0), price),
            -float(row.get("strength_score") or 0.0),
        )
    )
    return rows


def _select_entry_support(
    snr: Mapping[str, Any], *, price: float, policy: Mapping[str, Any]
) -> tuple[dict[str, Any] | None, str | None]:
    supports = _active_lane_supports(
        snr,
        price=price,
        timeframes=tuple(str(x) for x in policy["timeframes"]),
    )
    if not supports:
        return None, None
    if bool(policy.get("prefer_role_reversal")):
        preferred = [
            row
            for row in supports
            if bool(row.get("role_reversal")) and bool(row.get("accepted_retest"))
        ]
        if preferred:
            return preferred[0], "MATURE_ROLE_REVERSAL_ACCEPTED_RETEST"
        role_reversal = [row for row in supports if bool(row.get("role_reversal"))]
        if role_reversal:
            return role_reversal[0], "MATURE_ROLE_REVERSAL"
    return supports[0], "NEAREST_MATURE_LANE_SUPPORT"


def _lane_snr(
    snr: Mapping[str, Any], *, support: Mapping[str, Any], entry: float
) -> dict[str, Any]:
    result = deepcopy(dict(snr))
    timeframe = str(support.get("timeframe") or "15m")
    by_tf = result.get("by_timeframe") if isinstance(result.get("by_timeframe"), Mapping) else {}
    tf_payload = by_tf.get(timeframe) if isinstance(by_tf, Mapping) else {}
    atr = _float((tf_payload or {}).get("atr")) or 0.0
    invalidation_buffer = atr * 0.25
    bottom = _float(support.get("bottom"))
    structural_invalid = (
        float(bottom) - invalidation_buffer
        if bottom is not None and bottom > 0
        else None
    )
    result["entry_reference"] = round(entry, 12)
    result["nearest_support"] = dict(support)
    result["nearest_support_candidate"] = dict(support)
    result["support_maturity_gate_pass"] = True
    result["support_maturity_required"] = True
    result["structural_invalid"] = (
        round(structural_invalid, 12) if structural_invalid is not None else None
    )
    result["invalidation_buffer"] = round(invalidation_buffer, 12)
    return result


def freeze_cell_geometry(
    *,
    early_registration: Mapping[str, Any],
    macro_registration: Mapping[str, Any] | None,
    matrix_cell: str,
    frames: Mapping[str, pd.DataFrame],
    frozen_at: Any,
    support_resistance_fn: Callable[..., dict[str, Any]] = extract_support_resistance,
    trade_reference_fn: Callable[..., dict[str, Any]] = structural_trade_reference,
) -> dict[str, Any]:
    cell = str(matrix_cell or "").upper()
    policy = V11_CELL_POLICY.get(cell)
    if policy is None:
        return v1.freeze_cell_geometry(
            early_registration=early_registration,
            macro_registration=macro_registration,
            matrix_cell=cell,
            frames=frames,
            frozen_at=frozen_at,
            support_resistance_fn=support_resistance_fn,
            trade_reference_fn=trade_reference_fn,
        )

    frozen = v1._ts(frozen_at)
    if frozen is None:
        raise ValueError("GEOMETRY_FROZEN_AT_INVALID")
    cutoff = v1.market_cutoff_at(early_registration)
    _, latest_by_tf, causal_reasons = v1.frame_causality(frames, cutoff_at=cutoff)
    missing_frames = [
        tf
        for tf in v1.REQUIRED_GEOMETRY_TIMEFRAMES
        if tf not in frames or frames[tf] is None or frames[tf].empty
    ]
    reasons = list(causal_reasons)
    reasons.extend(f"POINT_IN_TIME_FRAME_MISSING:{tf}" for tf in missing_frames)

    detection_price = _float(
        early_registration.get("detection_executable_fill_price")
        or early_registration.get("checkpoint_price")
    )
    if detection_price is None or detection_price <= 0:
        reasons.append("DETECTION_REFERENCE_PRICE_MISSING")

    snr: dict[str, Any] = {}
    selected_support: dict[str, Any] | None = None
    selection_reason: str | None = None
    entry: float | None = None
    trade: dict[str, Any] = {}
    execution_invalid: float | None = None
    invalidation_source: str | None = None
    targets: list[dict[str, Any]] = []

    if not reasons and detection_price is not None:
        snr = support_resistance_fn(dict(frames), entry_reference=float(detection_price))
        selected_support, selection_reason = _select_entry_support(
            snr, price=float(detection_price), policy=policy
        )
        if selected_support is None:
            reasons.append("LANE_MATURE_SUPPORT_MISSING")
        else:
            top = _float(selected_support.get("top"))
            bottom = _float(selected_support.get("bottom"))
            if top is None or bottom is None or top <= 0 or bottom <= 0:
                reasons.append("LANE_SUPPORT_GEOMETRY_INVALID")
            else:
                entry = min(float(detection_price), float(top))
                if entry <= float(bottom):
                    entry = max(float(bottom), float(top))
                lane_snr = _lane_snr(snr, support=selected_support, entry=entry)
                trade = trade_reference_fn(
                    float(entry),
                    v1._base_asset(str(early_registration.get("symbol") or "")),
                    frames["1h"],
                    frames["4h"],
                    frames["1d"],
                    df_15m=frames.get("15m"),
                    breakout_level=None,
                    mode=str(policy["owner_mode"]),
                    support_resistance=lane_snr,
                )
                execution_invalid = _float(trade.get("invalid_below"))
                invalidation_source = str(trade.get("invalid_source") or "") or None
                targets = v1._normalized_targets(trade, entry=float(entry))
                if execution_invalid is None or not (0 < execution_invalid < float(entry)):
                    reasons.append("EXECUTION_INVALIDATION_EVIDENCE_MISSING")
                if invalidation_source and "FIXED_PERCENT_FALLBACK" in invalidation_source.upper():
                    reasons.append("NON_STRUCTURAL_INVALIDATION_FALLBACK_BLOCKED")
                if not targets:
                    reasons.append("TARGET_OWNER_EVIDENCE_MISSING")
                if trade.get("complete") is False:
                    blockers = trade.get("plan_blockers")
                    if isinstance(blockers, list) and blockers:
                        reasons.extend(
                            f"TARGET_RISK_OWNER_BLOCKED:{str(item)}" for item in blockers
                        )
                    else:
                        reasons.append("STRUCTURAL_TRADE_REFERENCE_INCOMPLETE")
                snr = lane_snr

    payload: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "historical_backfill": False,
        "market_fetch": True,
        "market_fetch_scope": "BINANCE_HISTORICAL_CLOSED_BARS_BOUNDED_TO_DETECTION",
        "current_market_fetch": False,
        "immutable_snapshot": True,
        "detection_id": early_registration.get("detection_id"),
        "symbol": str(early_registration.get("symbol") or "").upper(),
        "matrix_cell": cell,
        "entry_type": str(policy["entry_type"]),
        "geometry_owner_mode": str(policy["owner_mode"]),
        "geometry_owner_mapping_is_strategy_equivalence": False,
        "lane_geometry_timeframes": list(policy["timeframes"]),
        "observed_at": v1.utc_iso(frozen),
        "snapshot_as_of": v1.utc_iso(frozen),
        "market_cutoff_at": v1.utc_iso(cutoff),
        "latest_closed_at_by_timeframe": latest_by_tf,
        "entry_reference": entry,
        "entry_reference_source": (
            f"V11_{selection_reason}_{selected_support.get('timeframe')}"
            if selected_support is not None and selection_reason
            else None
        ),
        "entry_condition": (
            "FIRST_POST_PLAN_RETEST_OF_FROZEN_LANE_SUPPORT"
            if str(policy["entry_type"]) == "PENDING_RETEST"
            else "FIRST_POST_PLAN_TOUCH_OF_FROZEN_LANE_SUPPORT"
        ),
        "selected_entry_support": selected_support,
        "support_selection_reason": selection_reason,
        "support_resistance": snr,
        "execution_invalid": execution_invalid,
        "invalidation_price": execution_invalid,
        "invalidation_source": invalidation_source,
        "early_failure_invalid": None,
        "thesis_invalid": None,
        "thesis_invalidation_source": None,
        "targets": targets,
        "room_state": v1._room_state(snr),
        "remaining_room_pct": _float(snr.get("nearest_resistance_room_pct")),
        "status": "READY_FOR_PLANNER" if not reasons else "EVIDENCE_MISSING",
        "evidence_missing": sorted(set(reasons)),
        "snapshot_sha256": None,
    }
    forbidden = v1.contains_forbidden_outcome_fields(payload)
    if forbidden:
        raise ValueError("OUTCOME_FIELD_LEAK:" + ",".join(forbidden))
    payload["snapshot_sha256"] = v1.sha256_json(
        {key: value for key, value in payload.items() if key != "snapshot_sha256"}
    )
    return payload


def freeze_detection_geometry(
    *,
    early_registration: Mapping[str, Any],
    macro_registration: Mapping[str, Any] | None,
    matched_cells: list[str],
    frames: Mapping[str, pd.DataFrame],
    frozen_at: Any,
    support_resistance_fn: Callable[..., dict[str, Any]] = extract_support_resistance,
    trade_reference_fn: Callable[..., dict[str, Any]] = structural_trade_reference,
) -> dict[str, Any]:
    frozen = v1._ts(frozen_at)
    if frozen is None:
        raise ValueError("GEOMETRY_FROZEN_AT_INVALID")
    cutoff = v1.market_cutoff_at(early_registration)
    by_cell = {
        str(cell).upper(): freeze_cell_geometry(
            early_registration=early_registration,
            macro_registration=macro_registration,
            matrix_cell=str(cell).upper(),
            frames=frames,
            frozen_at=frozen,
            support_resistance_fn=support_resistance_fn,
            trade_reference_fn=trade_reference_fn,
        )
        for cell in sorted(set(matched_cells))
    }
    payload: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "historical_backfill": False,
        "market_fetch": True,
        "market_fetch_scope": "BINANCE_HISTORICAL_CLOSED_BARS_BOUNDED_TO_DETECTION",
        "current_market_fetch": False,
        "immutable_snapshot": True,
        "detection_id": early_registration.get("detection_id"),
        "symbol": str(early_registration.get("symbol") or "").upper(),
        "observed_at": v1.utc_iso(frozen),
        "market_cutoff_at": v1.utc_iso(cutoff),
        "by_matrix_cell": by_cell,
        "snapshot_sha256": None,
    }
    forbidden = v1.contains_forbidden_outcome_fields(payload)
    if forbidden:
        raise ValueError("OUTCOME_FIELD_LEAK:" + ",".join(forbidden))
    payload["snapshot_sha256"] = v1.sha256_json(
        {key: value for key, value in payload.items() if key != "snapshot_sha256"}
    )
    return payload


def geometry_contract() -> dict[str, Any]:
    contract = dict(v1.geometry_contract())
    contract.update(
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "baseline_v1_mutation": False,
            "v11_cell_policy": deepcopy(V11_CELL_POLICY),
            "lane_specific_geometry": True,
            "targeted_cells_only": sorted(V11_CELL_POLICY),
        }
    )
    return contract


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "EXECUTION_EFFECT",
    "V11_CELL_POLICY",
    "freeze_cell_geometry",
    "freeze_detection_geometry",
    "geometry_contract",
]
