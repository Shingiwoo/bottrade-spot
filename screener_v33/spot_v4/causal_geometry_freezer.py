from __future__ import annotations

"""Exact detection-time causal geometry freezer for Spot V4 research.

This module is research-only. It reconstructs market structure from Binance
historical candles explicitly bounded to the detection timestamp, then delegates
S/R and target/risk geometry to existing Spot V4 owners. It never uses outcome
fields, READY state, Telegram state, paper execution, or live orders.
"""

from datetime import UTC, datetime
import hashlib
import json
import math
from typing import Any, Callable, Mapping

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.indicators import structural_trade_reference
from screener_v33.support_resistance import extract_support_resistance
from screener_v33.spot_v4.entry_planner_shadow import build_entry_plan

MODEL = "SPOT_V4_CAUSAL_GEOMETRY_FREEZER_ADAPTER_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
PRODUCTION_MUTATION = False
STRATEGY_MUTATION = False
READY_MUTATION = False
TELEGRAM_MUTATION = False
PAPER_MUTATION = False
LIVE_ORDER_CHANGE = False
SELECTION_USES_OUTCOME = False
HISTORICAL_BACKFILL = False

FORBIDDEN_OUTCOME_FIELDS = frozenset({
    "mfe_pct", "mae_pct", "max_price", "min_price", "current_return_pct",
    "up_hits", "down_hits", "horizon_returns_pct", "highest_tp_hit", "first_hit_at",
})

# Geometry-owner mapping only; this does not claim strategy equivalence.
GEOMETRY_OWNER_MODE_BY_CELL = {
    "FAST_BREAKOUT": "BREAKOUT",
    "MEDIUM_BREAKOUT": "BREAKOUT",
    "SWING_BREAKOUT": "BREAKOUT",
    "MEDIUM_PULLBACK": "PULLBACK",
    "SWING_PULLBACK": "PULLBACK",
    "FAST_MOMENTUM": "INITIAL_IMPULSE_15M",
    "SWING_REVERSAL_RECLAIM": "CONTINUATION_RECLAIM",
}

FRAME_LIMITS = {"5m": 120, "15m": 120, "1h": 160, "4h": 160, "1d": 120}
REQUIRED_GEOMETRY_TIMEFRAMES = ("15m", "1h", "4h", "1d")


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def utc_iso(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def _base_asset(symbol: str) -> str:
    value = str(symbol or "").upper()
    for quote in ("USDT", "FDUSD", "USDC", "BTC", "ETH", "BNB"):
        if value.endswith(quote) and len(value) > len(quote):
            return value[:-len(quote)]
    return value


def market_cutoff_at(early_registration: Mapping[str, Any]) -> datetime:
    value = early_registration.get("detection_executable_fill_at") or early_registration.get("first_discovered_at")
    cutoff = _ts(value)
    if cutoff is None:
        raise ValueError("DETECTION_MARKET_CUTOFF_MISSING")
    return cutoff


def contains_forbidden_outcome_fields(value: Any) -> list[str]:
    found: set[str] = set()

    def walk(item: Any) -> None:
        if isinstance(item, Mapping):
            for key, child in item.items():
                if str(key).lower() in FORBIDDEN_OUTCOME_FIELDS:
                    found.add(str(key))
                walk(child)
        elif isinstance(item, list):
            for child in item:
                walk(child)

    walk(value)
    return sorted(found)


def fetch_detection_frames(client: BinancePublicClient, *, symbol: str, cutoff_at: Any) -> dict[str, pd.DataFrame]:
    cutoff = _ts(cutoff_at)
    if cutoff is None:
        raise ValueError("FRAME_CUTOFF_INVALID")
    as_of = pd.Timestamp(cutoff)
    frames: dict[str, pd.DataFrame] = {}
    for timeframe, limit in FRAME_LIMITS.items():
        frame = client.get_klines(symbol, timeframe, limit, as_of=as_of)
        if not frame.empty and "close_time" in frame.columns:
            frame = frame[frame["close_time"] <= as_of].copy().reset_index(drop=True)
        frames[timeframe] = frame
    return frames


def frame_causality(frames: Mapping[str, pd.DataFrame], *, cutoff_at: Any) -> tuple[bool, dict[str, str | None], list[str]]:
    cutoff = _ts(cutoff_at)
    if cutoff is None:
        return False, {}, ["FRAME_CUTOFF_INVALID"]
    latest: dict[str, str | None] = {}
    reasons: list[str] = []
    for timeframe, frame in frames.items():
        if frame is None or frame.empty:
            latest[str(timeframe)] = None
            continue
        if "close_time" not in frame.columns:
            reasons.append(f"FRAME_CLOSE_TIME_MISSING:{timeframe}")
            latest[str(timeframe)] = None
            continue
        stamp = pd.Timestamp(frame["close_time"].iloc[-1]).to_pydatetime()
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=UTC)
        stamp = stamp.astimezone(UTC)
        latest[str(timeframe)] = utc_iso(stamp)
        if stamp > cutoff:
            reasons.append(f"LOOKAHEAD_BLOCKED:{timeframe}")
    return not reasons, latest, reasons


def _room_state(snr: Mapping[str, Any]) -> str:
    if not snr or not bool(snr.get("available")):
        return "UNKNOWN"
    if snr.get("nearest_resistance") is None:
        return "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    return "PASS" if bool(snr.get("room_gate_pass")) else "BLOCKED"


def _normalized_targets(plan: Mapping[str, Any], *, entry: float) -> list[dict[str, Any]]:
    raw = plan.get("targets")
    if not isinstance(raw, list):
        return []
    targets: list[dict[str, Any]] = []
    previous = entry
    for item in raw:
        if not isinstance(item, Mapping):
            continue
        price = _float(item.get("price"))
        if price is None or price <= previous:
            continue
        targets.append({
            "price": round(price, 12),
            "source": str(item.get("source") or "STRUCTURAL_TRADE_REFERENCE"),
            "kind": "EXISTING_STRUCTURAL_TARGET_OWNER",
        })
        previous = price
    return targets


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
    frozen = _ts(frozen_at)
    if frozen is None:
        raise ValueError("GEOMETRY_FROZEN_AT_INVALID")
    cell = str(matrix_cell or "").upper()
    cutoff = market_cutoff_at(early_registration)
    _, latest_by_tf, causal_reasons = frame_causality(frames, cutoff_at=cutoff)
    missing_frames = [tf for tf in REQUIRED_GEOMETRY_TIMEFRAMES if tf not in frames or frames[tf] is None or frames[tf].empty]

    preliminary = build_entry_plan(
        early_registration=early_registration,
        macro_registration=macro_registration,
        matrix_cell=cell,
        decision_at=frozen,
        causal_geometry={},
    )
    entry = _float(preliminary.get("entry_reference_price"))
    entry_type = str(preliminary.get("entry_type") or "EVIDENCE_MISSING")
    owner_mode = GEOMETRY_OWNER_MODE_BY_CELL.get(cell)
    reasons: list[str] = list(causal_reasons)
    if missing_frames:
        reasons.extend(f"POINT_IN_TIME_FRAME_MISSING:{tf}" for tf in missing_frames)
    if entry is None or entry <= 0:
        reasons.append("ENTRY_REFERENCE_MISSING")
    if entry_type == "EVIDENCE_MISSING":
        reasons.append("ENTRY_POLICY_UNDER_SPECIFIED")
    if owner_mode is None:
        reasons.append("GEOMETRY_OWNER_MODE_UNMAPPED")

    snr: dict[str, Any] = {}
    trade: dict[str, Any] = {}
    execution_invalid = None
    invalidation_source = None
    targets: list[dict[str, Any]] = []

    if not reasons:
        snr = support_resistance_fn(dict(frames), entry_reference=float(entry))
        trade = trade_reference_fn(
            float(entry),
            _base_asset(str(early_registration.get("symbol") or "")),
            frames["1h"], frames["4h"], frames["1d"],
            df_15m=frames.get("15m"), breakout_level=None,
            mode=owner_mode, support_resistance=snr,
        )
        execution_invalid = _float(trade.get("invalid_below"))
        invalidation_source = str(trade.get("invalid_source") or "")
        targets = _normalized_targets(trade, entry=float(entry))
        if execution_invalid is None or not (0 < execution_invalid < float(entry)):
            reasons.append("EXECUTION_INVALIDATION_EVIDENCE_MISSING")
        if "FIXED_PERCENT_FALLBACK" in invalidation_source.upper():
            reasons.append("NON_STRUCTURAL_INVALIDATION_FALLBACK_BLOCKED")
        if not targets:
            reasons.append("TARGET_OWNER_EVIDENCE_MISSING")
        if trade.get("complete") is False:
            owner_blockers = trade.get("plan_blockers")
            if isinstance(owner_blockers, list) and owner_blockers:
                reasons.extend(
                    f"TARGET_RISK_OWNER_BLOCKED:{str(item)}"
                    for item in owner_blockers
                )
            else:
                reasons.append("STRUCTURAL_TRADE_REFERENCE_INCOMPLETE")

    payload: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_mutation": PRODUCTION_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "ready_mutation": READY_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "paper_mutation": PAPER_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "selection_uses_outcome": SELECTION_USES_OUTCOME,
        "historical_backfill": HISTORICAL_BACKFILL,
        "market_fetch": True,
        "market_fetch_scope": "BINANCE_HISTORICAL_CLOSED_BARS_BOUNDED_TO_DETECTION",
        "current_market_fetch": False,
        "immutable_snapshot": True,
        "detection_id": early_registration.get("detection_id"),
        "symbol": str(early_registration.get("symbol") or "").upper(),
        "matrix_cell": cell,
        "entry_type": entry_type,
        "geometry_owner_mode": owner_mode,
        "geometry_owner_mapping_is_strategy_equivalence": False,
        "observed_at": utc_iso(frozen),
        "snapshot_as_of": utc_iso(frozen),
        "market_cutoff_at": utc_iso(cutoff),
        "latest_closed_at_by_timeframe": latest_by_tf,
        "entry_reference": entry,
        "entry_reference_source": preliminary.get("entry_reference_source"),
        "entry_condition": preliminary.get("entry_condition"),
        "support_resistance": snr,
        "execution_invalid": execution_invalid,
        "invalidation_price": execution_invalid,
        "invalidation_source": invalidation_source or None,
        "early_failure_invalid": None,
        "thesis_invalid": None,
        "thesis_invalidation_source": None,
        "targets": targets,
        "room_state": _room_state(snr),
        "remaining_room_pct": _float(snr.get("nearest_resistance_room_pct")),
        "status": "READY_FOR_PLANNER" if not reasons else "EVIDENCE_MISSING",
        "evidence_missing": sorted(set(reasons)),
        "snapshot_sha256": None,
    }
    forbidden = contains_forbidden_outcome_fields(payload)
    if forbidden:
        raise ValueError("OUTCOME_FIELD_LEAK:" + ",".join(forbidden))
    payload["snapshot_sha256"] = sha256_json({key: value for key, value in payload.items() if key != "snapshot_sha256"})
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
    frozen = _ts(frozen_at)
    if frozen is None:
        raise ValueError("GEOMETRY_FROZEN_AT_INVALID")
    cutoff = market_cutoff_at(early_registration)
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
        "observed_at": utc_iso(frozen),
        "market_cutoff_at": utc_iso(cutoff),
        "by_matrix_cell": by_cell,
        "snapshot_sha256": None,
    }
    forbidden = contains_forbidden_outcome_fields(payload)
    if forbidden:
        raise ValueError("OUTCOME_FIELD_LEAK:" + ",".join(forbidden))
    payload["snapshot_sha256"] = sha256_json({key: value for key, value in payload.items() if key != "snapshot_sha256"})
    return payload


def geometry_contract() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "forward_only": True,
        "historical_backfill": False,
        "immutable_snapshot": True,
        "exact_detection_id_binding": True,
        "cell_specific_geometry": True,
        "selection_uses_outcome": False,
        "forbidden_outcome_fields": sorted(FORBIDDEN_OUTCOME_FIELDS),
        "market_fetch": True,
        "market_fetch_scope": "HISTORICAL_CLOSED_BARS_AT_OR_BEFORE_DETECTION_ONLY",
        "current_market_fetch": False,
        "support_resistance_owner": "screener_v33.support_resistance.extract_support_resistance",
        "target_risk_owner": "screener_v33.indicators.structural_trade_reference",
        "geometry_owner_mode_by_cell": dict(GEOMETRY_OWNER_MODE_BY_CELL),
        "geometry_owner_mapping_is_strategy_equivalence": False,
        "non_structural_fixed_percent_fallback_blocked": True,
        "ready_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
    }


__all__ = [
    "MODEL", "SCHEMA_VERSION", "EXECUTION_EFFECT", "GEOMETRY_OWNER_MODE_BY_CELL",
    "FRAME_LIMITS", "fetch_detection_frames", "frame_causality", "freeze_cell_geometry",
    "freeze_detection_geometry", "contains_forbidden_outcome_fields", "geometry_contract",
]
