from __future__ import annotations

"""Common forward-only Spot V4 multi-strategy paper lifecycle.

This module is deliberately strategy-agnostic.  Strategy adapters must freeze a
valid causal plan before this lifecycle may observe a market bar.  It never
creates Binance orders, recalculates a frozen target ladder, or deduplicates by
symbol alone.
"""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP
import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from screener_v33.spot_v4.structure_provenance_observability_v1 import (
    build_structure_provenance,
)


MODEL = "SPOT_V4_MULTI_STRATEGY_PAPER_LIFECYCLE_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "PAPER_ONLY"
MAX_TARGETS = 10

STRATEGY_REGISTRY: dict[str, dict[str, str]] = {
    "CONTINUATION_V4": {
        "status": "ACTIVE_PAPER",
        "version": "4.0.0-rc1-paper",
    },
    "MACRO_SCALP_V1": {
        "status": "APPROVED_FOR_MULTI_STRATEGY_INTEGRATION",
        "version": "1.2.1-paper",
    },
    "EARLY_ENTRY_V1": {"status": "SHADOW", "version": "1.0.0-shadow"},
    "DETECTION_LIMIT_RETRACE_V1": {
        "status": "SHADOW",
        "version": "1.0.0-shadow",
    },
}

TERMINAL_STATES = frozenset({"INVALID", "TARGETS_REACHED", "WINDOW_COMPLETE"})
READY_STATES = frozenset({"V4_SHADOW_READY", "READY_SIGNAL", "PAPER_READY"})
MACRO_SCALP_REGIME = "BTC_NEUTRAL_USDTD_FALLING"

DECISION_SNAPSHOT_MODEL = "SPOT_V4_MULTI_STRATEGY_DECISION_SNAPSHOT_V1"
DECISION_SNAPSHOT_SCHEMA_VERSION = "1.1.0"
DECISION_LIFECYCLE_ONLY_FIELDS = frozenset({
    "state",
    "observed_at",
    "fill_price",
    "fill_at",
    "paper_fill_model",
    "highest_tp_hit",
    "first_hit_at",
    "invalid_at",
    "mfe_pct",
    "mae_pct",
    "same_bar_ambiguity",
    "telegram_message_id",
    "window_completed_at",
})
DECISION_FORBIDDEN_CONTEXT_KEYS = frozenset({
    "fill_price",
    "fill_at",
    "paper_fill_model",
    "highest_tp_hit",
    "first_hit_at",
    "invalid_at",
    "mfe_pct",
    "mae_pct",
    "same_bar_ambiguity",
    "window_completed_at",
    "terminal_at",
    "current_return_pct",
    "horizon_returns_pct",
    "max_price",
    "min_price",
    "down_hits",
    "up_hits",
})

STRATEGY_EXECUTION_POLICIES: dict[str, dict[str, Any]] = {
    "MACRO_SCALP_V1": {
        "policy_id": "MACRO_SCALP_QUALIFICATION_INVALIDATION_V2",
        "policy_version": "2.1.0",
        "strategy_version": "1.2.1-paper",

        # Strategy-specific execution geometry.
        "min_tp1_edge_pct": 4.0,
        "min_rr": 2.0,
        "max_tp1_edge_pct": 4.0,
        "max_risk_pct": 2.0,
        "max_chase_pct": 1.5,

        "room_model": "RESISTANCE_OBSERVATIONAL_TP1_MIN_4PCT",

        # Directional SMC remains quality evidence, but the causal 15m setup
        # CHoCH->BOS sequence is mandatory for CURRENT_PRICE qualification.
        "smc_role": "QUALITY_OVERLAY_NOT_HARD_GATE",
        "require_setup_structure_sequence": True,
        "support_maturity_hard_gate": True,
        "invalidation_model": "MIN_LOCAL_STOP_AND_15M_SETUP_BOS_THESIS_ANCHOR",
    },
}


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _price_tick(value: Any) -> Decimal:
    try:
        tick = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("PRICE_TICK_SIZE_INVALID") from exc
    if not tick.is_finite() or tick <= 0:
        raise ValueError("PRICE_TICK_SIZE_INVALID")
    return tick


def normalize_price_to_tick(value: Any, tick_size: Any, *, role: str) -> float:
    """Normalize LONG Spot geometry to Binance PRICE_FILTER tickSize."""
    try:
        price = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("PRICE_NORMALIZATION_VALUE_INVALID") from exc
    if not price.is_finite() or price <= 0:
        raise ValueError("PRICE_NORMALIZATION_VALUE_INVALID")
    tick = _price_tick(tick_size)
    normalized_role = str(role).upper()
    if normalized_role == "ENTRY":
        rounding = ROUND_HALF_UP
    elif normalized_role == "TARGET_MINIMUM":
        # A LONG minimum target is a lower bound. Flooring can move the
        # exchange-valid target below the already-approved TP1 edge.
        rounding = ROUND_CEILING
    else:
        rounding = ROUND_FLOOR
    units = (price / tick).to_integral_value(rounding=rounding)
    normalized = units * tick
    if normalized <= 0:
        raise ValueError("PRICE_NORMALIZATION_RESULT_INVALID")
    return float(normalized)


def normalize_long_signal_geometry(
    *, entry: Any, invalid: Any, targets: Iterable[Any], tick_size: Any
) -> dict[str, Any]:
    raw_entry = _float(entry)
    raw_invalid = _float(invalid)
    if raw_entry is None or raw_invalid is None:
        raise ValueError("PRICE_NORMALIZATION_GEOMETRY_INVALID")
    normalized_entry = normalize_price_to_tick(raw_entry, tick_size, role="ENTRY")
    normalized_invalid = normalize_price_to_tick(raw_invalid, tick_size, role="STOP")
    if not (0 < normalized_invalid < normalized_entry):
        raise ValueError("PRICE_NORMALIZATION_GEOMETRY_INVALID")
    risk = normalized_entry - normalized_invalid
    normalized_targets: list[dict[str, Any]] = []
    previous = normalized_entry
    for raw in targets:
        raw_item = dict(raw) if isinstance(raw, Mapping) else {"price": raw}
        raw_price = _target_price(raw_item)
        if raw_price is None:
            continue
        price = normalize_price_to_tick(raw_price, tick_size, role="TARGET")
        if price <= previous:
            continue
        item = dict(raw_item)
        item["raw_price"] = raw_price
        item["price"] = price
        item["return_pct"] = round((price / normalized_entry - 1.0) * 100.0, 6)
        item["rr"] = round((price - normalized_entry) / risk, 6)
        normalized_targets.append(item)
        previous = price
    if not normalized_targets:
        raise ValueError("PRICE_NORMALIZATION_TARGETS_EMPTY")
    return {
        "entry_reference": normalized_entry,
        "invalid_below": normalized_invalid,
        "targets": normalized_targets,
        "raw_entry_reference": raw_entry,
        "raw_invalid_below": raw_invalid,
        "price_tick_size": str(_price_tick(tick_size)),
        "price_normalization_policy": "LONG_ENTRY_NEAREST_STOP_TARGET_FLOOR_V1",
    }


def parse_timestamp(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def parse_epoch_milliseconds(value: Any) -> datetime | None:
    try:
        milliseconds = int(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if milliseconds <= 0:
        return None
    try:
        return datetime.fromtimestamp(milliseconds / 1000.0, UTC)
    except (OSError, OverflowError, ValueError):
        return None


def current_observer_price(
    row: Mapping[str, Any],
    *,
    now: datetime,
    max_age_seconds: float,
) -> float:
    """Read the latest causal observer price across Early Entry schema versions."""

    observed_at = parse_timestamp(
        row.get("observer_market_price_at")
        or row.get("market_price_at")
        or row.get("observed_at")
        or row.get("updated_at")
        or row.get("last_settled_at")
        or row.get("observer_registered_at")
    )
    if observed_at is None:
        observed_at = parse_epoch_milliseconds(row.get("last_kline_open_ms"))
    if observed_at is None:
        raise ValueError("CURRENT_OBSERVER_PRICE_TIMESTAMP_MISSING")

    reference_now = parse_timestamp(now)
    if reference_now is None:
        raise ValueError("CURRENT_OBSERVER_REFERENCE_TIMESTAMP_INVALID")
    age = (reference_now - observed_at).total_seconds()
    if age < -1 or age > float(max_age_seconds):
        raise ValueError("CURRENT_OBSERVER_PRICE_STALE")

    for field in (
        "observer_market_price",
        "market_price",
        "current_price",
        "last_price",
    ):
        price = _float(row.get(field))
        if price is not None and price > 0:
            return price
    raise ValueError("CURRENT_OBSERVER_PRICE_MISSING")


def utc_iso(value: Any) -> str:
    parsed = parse_timestamp(value)
    if parsed is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return parsed.isoformat().replace("+00:00", "Z")


def canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def stable_signal_id(
    *, strategy_id: str, strategy_version: str, symbol: str, source_identity: str
) -> str:
    raw = "|".join(
        (
            str(strategy_id).upper(),
            str(strategy_version),
            str(symbol).upper(),
            str(source_identity),
        )
    )
    return "MSP-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def strategy_signal_key(
    *, strategy_id: str, symbol: str, source_identity: str
) -> str:
    return "|".join(
        (str(strategy_id).upper(), str(symbol).upper(), str(source_identity))
    )


def _assert_decision_context_safe(value: Any, path: str = "$") -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            name = str(key)
            if name.lower() in DECISION_FORBIDDEN_CONTEXT_KEYS:
                raise ValueError(f"DECISION_CONTEXT_OUTCOME_FIELD:{path}.{name}")
            _assert_decision_context_safe(child, f"{path}.{name}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _assert_decision_context_safe(child, f"{path}[{index}]")


def build_continuation_decision_context(
    row: Mapping[str, Any],
    *,
    market_context: Mapping[str, Any] | None = None,
    market_context_error: str | None = None,
) -> dict[str, Any]:
    """Freeze the exact Continuation READY inputs and causal market context.

    The market context is optional only for fail-closed compatibility.  When
    present, it must be generation-identity matched and point-in-time bounded
    before the immutable decision snapshot is written.
    """

    ready_row = deepcopy(dict(row))
    _assert_decision_context_safe(ready_row, "$.continuation_ready")

    generation_id = str(
        ready_row.get("generation_id")
        or ready_row.get("rearm_generation_id")
        or ""
    ).strip()
    symbol = str(ready_row.get("symbol") or "").upper().strip()
    ready_decision_at = parse_timestamp(
        ready_row.get("ready_at")
        or ready_row.get("trigger_at")
        or ready_row.get("observed_at")
    )

    frozen_market: dict[str, Any] | None = None
    market_status = "NOT_AVAILABLE_NOT_CAPTURED"
    if isinstance(market_context, Mapping):
        frozen_market = deepcopy(dict(market_context))
        if str(frozen_market.get("source_identity_type") or "") != "generation_id":
            raise ValueError("CONTINUATION_MARKET_CONTEXT_IDENTITY_TYPE_MISMATCH")
        if str(frozen_market.get("source_identity") or "") != generation_id:
            raise ValueError("CONTINUATION_MARKET_CONTEXT_IDENTITY_MISMATCH")
        if str(frozen_market.get("symbol") or "").upper() != symbol:
            raise ValueError("CONTINUATION_MARKET_CONTEXT_SYMBOL_MISMATCH")
        market_decision_at = parse_timestamp(frozen_market.get("decision_at"))
        if (
            ready_decision_at is None
            or market_decision_at is None
            or market_decision_at != ready_decision_at
        ):
            raise ValueError("CONTINUATION_MARKET_CONTEXT_DECISION_AT_MISMATCH")
        if frozen_market.get("causal_boundary_verified") is not True:
            raise ValueError("CONTINUATION_MARKET_CONTEXT_CAUSAL_BOUNDARY_UNVERIFIED")
        if frozen_market.get("retrospective_join") is not False:
            raise ValueError("CONTINUATION_MARKET_CONTEXT_RETROSPECTIVE_JOIN_FORBIDDEN")
        if frozen_market.get("future_source_read") is not False:
            raise ValueError("CONTINUATION_MARKET_CONTEXT_FUTURE_SOURCE_FORBIDDEN")
        if frozen_market.get("outcome_source_read") is not False:
            raise ValueError("CONTINUATION_MARKET_CONTEXT_OUTCOME_SOURCE_FORBIDDEN")
        market_status = (
            "AVAILABLE_CAUSAL_SOURCE_JOIN"
            if frozen_market.get("context_complete") is True
            else "AVAILABLE_CAUSAL_SOURCE_JOIN_PARTIAL"
        )
    elif market_context_error:
        market_status = "NOT_AVAILABLE_CAPTURE_ERROR"

    context = {
        "context_model": "SPOT_V4_CONTINUATION_DECISION_CONTEXT_V2",
        "context_schema_version": "2.0.0",
        "source_kind": "CANONICAL_V4_READY_ROW_PLUS_CAUSAL_MARKET_CONTEXT",
        "ready_row": ready_row,
        "market_context": frozen_market,
        "market_context_status": market_status,
        "market_context_error": str(market_context_error) if market_context_error else None,
        "market_context_capture_required_prospectively": True,
        "retrospective_market_join_allowed": False,
    }
    _assert_decision_context_safe(context, "$.continuation_decision")
    return context


def build_macro_decision_context(
    *,
    early_registration: Mapping[str, Any],
    macro_context: Mapping[str, Any],
    geometry: Mapping[str, Any],
    observer_price: Any,
    observer_at: Any,
) -> dict[str, Any]:
    """Freeze all causal Macro Scalp inputs available at strategy decision."""

    context = {
        "context_model": "SPOT_V4_MACRO_SCALP_DECISION_CONTEXT_V1",
        "context_schema_version": "1.0.0",
        "source_kind": "MACRO_SCALP_EXACT_DECISION_INPUTS",
        "early_detection": deepcopy(dict(early_registration)),
        "macro_context": deepcopy(dict(macro_context)),
        "decision_observer": {
            "price": _float(observer_price),
            "observed_at": (
                utc_iso(observer_at)
                if parse_timestamp(observer_at) is not None
                else None
            ),
        },
        "causal_geometry": deepcopy(dict(geometry)),
    }
    _assert_decision_context_safe(context, "$.macro_decision")
    return context


def build_multi_strategy_decision_snapshot(
    signal: Mapping[str, Any],
    *,
    decision_context: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build an immutable pre-lifecycle decision artifact.

    Lifecycle fields are absent, not merely set to null.  The signal must still
    be in its pristine pre-fill form so a post-decision file can never be
    laundered back into a Decision Packet.
    """

    row = deepcopy(dict(signal))
    if str(row.get("state") or "") != "OPEN_PENDING_FILL":
        raise ValueError("DECISION_SNAPSHOT_REQUIRES_PRISTINE_SIGNAL")
    if row.get("fill_price") is not None or row.get("fill_at") is not None:
        raise ValueError("DECISION_SNAPSHOT_POST_FILL_FORBIDDEN")
    if int(row.get("highest_tp_hit") or 0) != 0:
        raise ValueError("DECISION_SNAPSHOT_OUTCOME_PRESENT")
    first_hits = row.get("first_hit_at")
    if isinstance(first_hits, Mapping) and any(v is not None for v in first_hits.values()):
        raise ValueError("DECISION_SNAPSHOT_OUTCOME_PRESENT")
    for key in ("invalid_at", "mfe_pct", "mae_pct", "same_bar_ambiguity"):
        if row.get(key) is not None:
            raise ValueError(f"DECISION_SNAPSHOT_OUTCOME_PRESENT:{key}")

    causal_signal = {
        key: deepcopy(value)
        for key, value in row.items()
        if key not in DECISION_LIFECYCLE_ONLY_FIELDS
    }
    context = deepcopy(dict(decision_context or {}))
    _assert_decision_context_safe(context, "$.decision_context")
    _assert_decision_context_safe(causal_signal, "$.causal_signal")

    signal_id = str(row.get("signal_id") or "").strip()
    strategy_id = str(row.get("strategy_id") or "").strip().upper()
    decision_at = row.get("decision_at")
    if not signal_id or not strategy_id or parse_timestamp(decision_at) is None:
        raise ValueError("DECISION_SNAPSHOT_IDENTITY_INCOMPLETE")

    snapshot: dict[str, Any] = {
        "model": DECISION_SNAPSHOT_MODEL,
        "schema_version": DECISION_SNAPSHOT_SCHEMA_VERSION,
        "execution_effect": "NONE",
        "immutable": True,
        "historical_reconstruction": False,
        "signal_id": signal_id,
        "symbol": str(row.get("symbol") or "").upper(),
        "strategy_id": strategy_id,
        "strategy_version": row.get("strategy_version"),
        "source_identity_type": row.get("source_identity_type"),
        "source_identity": row.get("source_identity"),
        "generation_id": row.get("generation_id"),
        "detection_id": row.get("detection_id"),
        "decision_at": utc_iso(decision_at),
        "decision_state": "AUTHORITATIVE_READY",
        "authoritative_ready": True,
        "ready_source": "MULTI_STRATEGY_PAPER",
        "ready_owner_contract": strategy_id,
        "canonical_ready": None,
        "canonical_ready_applicability": "NOT_APPLICABLE_MULTI_STRATEGY_OWNER",
        "causal_signal": causal_signal,
        "decision_context": context,
        "outcome_fields_present": [],
    }
    snapshot["snapshot_sha256"] = sha256_json(snapshot)
    return snapshot


def _target_price(item: Any) -> float | None:
    return _float(item.get("price")) if isinstance(item, Mapping) else _float(item)


def normalize_frozen_targets(
    targets: Iterable[Any],
    *,
    entry_reference: float,
    canonical_tp1: float | None = None,
) -> list[dict[str, Any]]:
    entry = _float(entry_reference)
    if entry is None or entry <= 0:
        raise ValueError("ENTRY_REFERENCE_INVALID")

    result: list[dict[str, Any]] = []
    previous = entry
    for raw in list(targets)[:MAX_TARGETS]:
        price = _target_price(raw)
        if price is None or price <= previous:
            raise ValueError("TARGET_LADDER_NOT_STRICTLY_ASCENDING")
        level = len(result) + 1
        item = dict(raw) if isinstance(raw, Mapping) else {"price": price}
        item["level"] = level
        item["label"] = f"TP{level}"
        item["price"] = price
        item.setdefault("source", f"CANONICAL_TP{level}")
        item.setdefault("kind", "CANONICAL" if level == 1 else "TARGET")
        result.append(item)
        previous = price

    if not result:
        raise ValueError("TARGET_LADDER_MISSING")
    if canonical_tp1 is not None:
        tp1 = _float(canonical_tp1)
        if tp1 is None or abs(result[0]["price"] - tp1) > 1e-9:
            raise ValueError("CANONICAL_TP1_DRIFT")
    return result


def build_frozen_signal(
    *,
    strategy_id: str,
    strategy_version: str,
    symbol: str,
    source_identity_type: str,
    source_identity: str,
    decision_at: Any,
    entry_reference: Any,
    invalid_below: Any,
    targets: Iterable[Any],
    canonical_tp1: Any = None,
    entry_model: str,
    provenance: Mapping[str, Any] | None = None,
    structure_provenance: Mapping[str, Any] | None = None,
    lane: str | None = None,
    lane_source: str | None = None,
    lane_native: bool | None = None,
    entry_type: str | None = None,
    entry_type_source: str | None = None,
    entry_type_native: bool | None = None,
) -> dict[str, Any]:
    sid = str(strategy_id).upper()
    registry = STRATEGY_REGISTRY.get(sid)
    if registry is None:
        raise ValueError(f"STRATEGY_NOT_REGISTERED:{sid}")
    if registry["status"] == "SHADOW":
        raise ValueError(f"STRATEGY_NOT_ADMITTED:{sid}")
    if not source_identity:
        raise ValueError("SOURCE_IDENTITY_MISSING")

    symbol = str(symbol).upper()
    entry = _float(entry_reference)
    invalid = _float(invalid_below)
    tp1 = _float(canonical_tp1)
    if entry is None or invalid is None or not (0 < invalid < entry):
        raise ValueError("CANONICAL_GEOMETRY_INVALID")
    frozen_targets = normalize_frozen_targets(
        targets, entry_reference=entry, canonical_tp1=tp1
    )
    signal_id = stable_signal_id(
        strategy_id=sid,
        strategy_version=strategy_version,
        symbol=symbol,
        source_identity=str(source_identity),
    )
    decision = utc_iso(decision_at)
    first_hit_at = {f"TP{n}": None for n in range(1, len(frozen_targets) + 1)}

    signal: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "live_order_eligible": False,
        "historical_backfill": False,
        "outcome_used_for_selection": False,
        "strategy_id": sid,
        "strategy_version": str(strategy_version),
        "signal_id": signal_id,
        "strategy_signal_key": strategy_signal_key(
            strategy_id=sid,
            symbol=symbol,
            source_identity=str(source_identity),
        ),
        "symbol": symbol,
        "source_identity_type": str(source_identity_type),
        "source_identity": str(source_identity),
        "generation_id": str(source_identity) if source_identity_type == "generation_id" else None,
        "detection_id": str(source_identity) if source_identity_type == "detection_id" else None,
        "decision_at": decision,
        "observed_at": decision,
        "entry_model": str(entry_model),
        "lane": str(lane).upper() if lane else None,
        "lane_source": str(lane_source) if lane_source else None,
        "lane_native": lane_native,
        "entry_type": str(entry_type).upper() if entry_type else None,
        "entry_type_source": str(entry_type_source) if entry_type_source else None,
        "entry_type_native": entry_type_native,
        "entry_reference": entry,
        "fill_price": None,
        "fill_at": None,
        "invalid_below": invalid,
        "targets": frozen_targets,
        "target_count": len(frozen_targets),
        "targets_frozen_at": decision,
        "targets_sha256": sha256_json(frozen_targets),
        "highest_tp_hit": 0,
        "first_hit_at": first_hit_at,
        "invalid_at": None,
        "mfe_pct": None,
        "mae_pct": None,
        "state": "OPEN_PENDING_FILL",
        "same_bar_ambiguity": None,
        "telegram_message_id": None,
        "provenance": dict(provenance or {}),
        # Additive observability only.  This payload is not read by admission,
        # fill, TP, invalidation, Telegram, or live-order paths.
        "structure_provenance": (
            deepcopy(dict(structure_provenance))
            if isinstance(structure_provenance, Mapping)
            else None
        ),
    }
    return signal


def adapt_continuation_ready(row: Mapping[str, Any]) -> dict[str, Any]:
    state = str(row.get("state") or row.get("status") or "").upper()
    if state not in READY_STATES:
        raise ValueError(f"CONTINUATION_NOT_READY:{state}")
    generation_id = str(
        row.get("generation_id") or row.get("rearm_generation_id") or ""
    )
    targets = row.get("targets") if isinstance(row.get("targets"), list) else []
    if not targets and row.get("tp1") is not None:
        targets = [{"price": row.get("tp1"), "source": "CANONICAL_TP1"}]
    return build_frozen_signal(
        strategy_id="CONTINUATION_V4",
        strategy_version="4.0.0-rc1-paper",
        symbol=str(row.get("symbol") or ""),
        source_identity_type="generation_id",
        source_identity=generation_id,
        decision_at=row.get("ready_at") or row.get("trigger_at") or row.get("observed_at"),
        entry_reference=row.get("entry_reference"),
        invalid_below=row.get("invalid_below"),
        targets=targets,
        canonical_tp1=row.get("tp1"),
        entry_model="CONTINUATION_V4_EXISTING_CANONICAL_PAPER_ENTRY",
        provenance={
            "adapter": "CONTINUATION_V4_BACKWARD_COMPATIBLE_ADAPTER_V1",
            "source_model": row.get("model"),
            "qualification_behavior_changed": False,
        },
        structure_provenance=(
            row.get("structure_provenance")
            if isinstance(row.get("structure_provenance"), Mapping)
            else None
        ),
        lane=row.get("lane") or "FAST",
        lane_source=row.get("lane_source") or "LEGACY_CONTINUATION_TF_CONTRACT_BRIDGE_V1",
        lane_native=bool(row.get("lane_native", False)),
        entry_type=row.get("entry_type") or "CURRENT_PRICE",
        entry_type_source=row.get("entry_type_source") or "LEGACY_CONTINUATION_ACCEPTANCE_BRIDGE_V1",
        entry_type_native=bool(row.get("entry_type_native", False)),
    )


def _geometry_plan(geometry: Mapping[str, Any]) -> Mapping[str, Any]:
    plan = geometry.get("plan")
    return plan if isinstance(plan, Mapping) else geometry



def _macro_setup_bos_anchor(geometry: Mapping[str, Any]) -> float | None:
    """Return the causal 15m setup BOS level used as thesis invalidation anchor.

    Macro Scalp may use a tighter local execution support for timing, but a
    CURRENT_PRICE plan must not call that micro stop the structural thesis
    invalidation when the causal 15m BOS sits materially lower.
    """
    smc = geometry.get("smc")
    smc = smc if isinstance(smc, Mapping) else {}
    setup = smc.get("setup_structure")
    setup = setup if isinstance(setup, Mapping) else {}
    if not bool(setup.get("fresh_bullish_choch_then_bos", False)):
        return None
    choch = setup.get("bullish_choch")
    bos = setup.get("bullish_bos_after_choch")
    if not isinstance(choch, Mapping) or not isinstance(bos, Mapping):
        return None
    level = _float(bos.get("level"))
    return level if level is not None and level > 0 else None

def build_macro_scalp_execution_plan(
    geometry: Mapping[str, Any],
    *,
    policy: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate raw causal geometry with Macro Scalp-specific policy."""

    cfg = dict(
        policy
        or STRATEGY_EXECUTION_POLICIES["MACRO_SCALP_V1"]
    )

    failures: list[str] = []

    entry = _float(geometry.get("entry"))

    if entry is None:
        source_plan = _geometry_plan(geometry)
        entry = _float(
            source_plan.get("entry_reference")
            or source_plan.get("entry")
        )

    sr = geometry.get("support_resistance")
    sr = sr if isinstance(sr, Mapping) else {}

    local_invalid = _float(
        geometry.get("fresh_structural_invalid")
    )

    if local_invalid is None:
        local_invalid = _float(sr.get("structural_invalid"))

    setup_bos_anchor = _macro_setup_bos_anchor(geometry)
    require_setup_sequence = bool(cfg.get("require_setup_structure_sequence", True))
    if require_setup_sequence and setup_bos_anchor is None:
        failures.append("SCALP_SETUP_STRUCTURE_SEQUENCE_REQUIRED")

    # The qualification/canonical invalidation may never be tighter than the
    # causal 15m setup BOS thesis anchor. A micro support can time execution,
    # but it must not manufacture an artificially tiny structural risk.
    invalid = local_invalid
    if invalid is not None and setup_bos_anchor is not None:
        invalid = min(invalid, setup_bos_anchor)

    risk_pct = None

    if entry is None or entry <= 0:
        failures.append("SCALP_ENTRY_UNAVAILABLE")

    if (
        invalid is None
        or invalid <= 0
        or entry is None
        or invalid >= entry
    ):
        failures.append(
            "SCALP_STRUCTURAL_INVALIDATION_INVALID"
        )
    else:
        risk_pct = (
            (entry - invalid)
            / entry
            * 100.0
        )

    max_risk_pct = float(cfg["max_risk_pct"])

    if (
        risk_pct is not None
        and risk_pct > max_risk_pct + 1e-9
    ):
        failures.append(
            "SCALP_RISK_CAP_EXCEEDED"
        )

    min_edge = float(cfg["min_tp1_edge_pct"])
    min_rr = float(cfg["min_rr"])
    max_edge = float(cfg["max_tp1_edge_pct"])

    required_edge = None
    tp1 = None
    rr_tp1 = None

    if entry is not None and risk_pct is not None:
        required_edge = max(
            min_edge,
            min_rr * risk_pct,
        )

        if required_edge > max_edge + 1e-9:
            failures.append(
                "SCALP_REQUIRED_TP1_ABOVE_CAP"
            )
        else:
            tp1 = entry * (
                1.0 + required_edge / 100.0
            )

            risk_abs = entry - float(invalid)

            if risk_abs > 0:
                rr_tp1 = (
                    (tp1 - entry)
                    / risk_abs
                )

    chase = _float(
        geometry.get(
            "fresh_local_chase_pct"
        )
    )

    max_chase = float(
        cfg["max_chase_pct"]
    )

    if chase is None:
        failures.append(
            "SCALP_LOCAL_CHASE_REFERENCE_UNAVAILABLE"
        )
    elif chase > max_chase + 1e-9:
        failures.append(
            "SCALP_LOCAL_CHASE_EXCEEDED"
        )

    nearest_resistance = sr.get(
        "nearest_resistance"
    )

    has_resistance = isinstance(
        nearest_resistance,
        Mapping,
    )

    room_pct = _float(
        sr.get(
            "nearest_resistance_room_pct"
        )
    )

    inside_resistance = bool(
        sr.get(
            "inside_active_resistance",
            False,
        )
    )

    # Finite room to the nearest resistance is context, not an eligibility floor.
    # A resistance may be an intermediate obstacle before canonical TP1.
    room_pass = not inside_resistance

    if inside_resistance:
        failures.append(
            "SCALP_INSIDE_ACTIVE_RESISTANCE"
        )

    trigger_fresh = geometry.get(
        "trigger_frame_freshness"
    )

    setup_fresh = geometry.get(
        "setup_frame_freshness"
    )

    trigger_fresh_pass = (
        bool(trigger_fresh.get("passed", False))
        if isinstance(trigger_fresh, Mapping)
        else False
    )

    setup_fresh_pass = (
        bool(setup_fresh.get("passed", False))
        if isinstance(setup_fresh, Mapping)
        else False
    )

    market_freshness_pass = (
        trigger_fresh_pass
        and setup_fresh_pass
    )

    if not market_freshness_pass:
        failures.append(
            "SCALP_MARKET_FRESHNESS_FAIL"
        )

    market_guard_pass = bool(
        geometry.get(
            "market_guard_pass",
            False,
        )
    )

    if not market_guard_pass:
        failures.append(
            "SCALP_MARKET_GUARD_FAIL"
        )

    # Explicitly observational for Macro Scalp V1.
    smc_direction_pass = bool(
        geometry.get(
            "smc_direction_pass",
            False,
        )
    )

    support_maturity_pass = bool(
        sr.get(
            "support_maturity_gate_pass",
            False,
        )
    )

    if bool(cfg.get("support_maturity_hard_gate", True)) and not support_maturity_pass:
        failures.append("SCALP_SUPPORT_MATURITY_REQUIRED")

    failures = sorted(set(failures))

    state = (
        "MACRO_SCALP_POLICY_READY"
        if not failures
        else "MACRO_SCALP_POLICY_BLOCKED"
    )

    return {
        "policy_id": cfg["policy_id"],
        "policy_version": cfg["policy_version"],
        "strategy_version": cfg[
            "strategy_version"
        ],

        "state": state,
        "failures": failures,

        "entry_reference": (
            round(entry, 10)
            if entry is not None
            else None
        ),

        "invalid_below": (
            round(invalid, 10)
            if invalid is not None
            else None
        ),

        "local_execution_invalid_below": (
            round(local_invalid, 10)
            if local_invalid is not None
            else None
        ),

        "setup_bos_thesis_anchor": (
            round(setup_bos_anchor, 10)
            if setup_bos_anchor is not None
            else None
        ),

        "invalidation_model": cfg.get("invalidation_model"),

        "risk_pct": (
            round(risk_pct, 6)
            if risk_pct is not None
            else None
        ),

        "max_risk_pct": max_risk_pct,

        "min_tp1_edge_pct": min_edge,
        "min_rr": min_rr,
        "max_tp1_edge_pct": max_edge,

        "required_tp1_edge_pct": (
            round(required_edge, 6)
            if required_edge is not None
            else None
        ),

        "tp1": (
            round(tp1, 10)
            if tp1 is not None
            else None
        ),

        "rr_tp1": (
            round(rr_tp1, 6)
            if rr_tp1 is not None
            else None
        ),

        "room_model": cfg["room_model"],

        "room_available_pct": (
            round(room_pct, 6)
            if room_pct is not None
            else None
        ),

        # Compatibility field retained but there is no finite room requirement.
        "room_required_pct": None,
        "room_distance_hard_gate": False,
        "nearest_resistance_before_tp1": bool(
            room_pct is not None
            and required_edge is not None
            and room_pct + 1e-9 < required_edge
        ),

        "room_pass": room_pass,

        "inside_active_resistance":
            inside_resistance,

        "active_resistance_present":
            has_resistance,

        "local_chase_pct_at_trigger": (
            round(chase, 6)
            if chase is not None
            else None
        ),

        "local_chase_limit_pct":
            max_chase,

        "smc_direction_pass":
            smc_direction_pass,

        "smc_role":
            cfg["smc_role"],

        "support_maturity_pass":
            support_maturity_pass,

        "market_freshness_pass":
            market_freshness_pass,

        "market_guard_pass":
            market_guard_pass,

        # Critical separation contract.
        "global_snr_room_gate_used_for_admission":
            False,

        "continuation_counterfactual_plan_used_for_admission":
            False,
    }


def adapt_macro_scalp(
    *,
    early_registration: Mapping[str, Any],
    macro_context: Mapping[str, Any],
    geometry: Mapping[str, Any],
    decision_at: Any,
    target_builder: Callable[[Mapping[str, Any]], Mapping[str, Any]],
    price_tick_size: Any,
) -> dict[str, Any]:
    early_detection = str(early_registration.get("detection_id") or "")
    macro_detection = str(macro_context.get("detection_id") or "")
    if not early_detection or early_detection != macro_detection:
        raise ValueError("MACRO_EXACT_DETECTION_ID_JOIN_REQUIRED")
    regime = str(
        macro_context.get("macro_regime")
        or macro_context.get("regime")
        or macro_context.get("combined_regime")
        or ""
    ).upper()
    if regime != MACRO_SCALP_REGIME:
        raise ValueError(f"MACRO_REGIME_NOT_ADMITTED:{regime}")

    plan = _geometry_plan(geometry)
    state = str(plan.get("state") or geometry.get("state") or "").upper()
    if state not in {
        "MACRO_SCALP_POLICY_READY",
        "COUNTERFACTUAL_READY",
        "TRIGGER_TIME_GEOMETRY_READY",
        "GEOMETRY_READY",
        "READY",
    }:
        raise ValueError(f"CAUSAL_GEOMETRY_NOT_READY:{state}")
    entry = plan.get("entry_reference") or plan.get("entry")
    invalid = plan.get("invalid_below") or geometry.get("fresh_structural_invalid")
    tp1 = plan.get("tp1")
    if any(_float(value) is None for value in (entry, invalid, tp1)):
        raise ValueError("MACRO_CANONICAL_GEOMETRY_MISSING")

    raw_entry = float(entry)
    raw_invalid = float(invalid)
    raw_tp1 = float(tp1)
    normalized_entry = normalize_price_to_tick(raw_entry, price_tick_size, role="ENTRY")
    normalized_invalid = normalize_price_to_tick(raw_invalid, price_tick_size, role="STOP")
    normalized_tp1 = normalize_price_to_tick(raw_tp1, price_tick_size, role="TARGET_MINIMUM")
    if not (0 < normalized_invalid < normalized_entry < normalized_tp1):
        raise ValueError("MACRO_TICK_NORMALIZED_GEOMETRY_INVALID")

    ladder_input = {
        "symbol": early_registration.get("symbol"),
        "best_mode": "MACRO_SCALP_STRUCTURAL_CONTINUATION",
        "support_resistance": geometry.get("support_resistance"),
        "canonical_signal": {
            "entry_reference": normalized_entry,
            "invalid_below": normalized_invalid,
            "targets": [{"price": normalized_tp1, "source": "MACRO_SCALP_CANONICAL_TP1"}],
        },
    }
    ladder = target_builder(ladder_input)
    if not bool(ladder.get("valid")) or not isinstance(ladder.get("targets"), list):
        raise ValueError(f"TP_LEADER_REJECTED:{ladder.get('reason')}")
    normalized = normalize_long_signal_geometry(
        entry=normalized_entry,
        invalid=normalized_invalid,
        targets=ladder["targets"],
        tick_size=price_tick_size,
    )

    structure_provenance = build_structure_provenance(
        smc_confluence=(geometry.get("smc") if isinstance(geometry.get("smc"), Mapping) else {}),
        decision_at=decision_at,
        execution_tf="5m",
        setup_tf="15m",
        entry_trigger_tf="5m",
        secondary_configured_tf="15m",
        secondary_confirmation_confirmed=False,
        waited_for_secondary_confirmation=False,
        identity={
            "detection_id": early_detection,
            "symbol": str(early_registration.get("symbol") or "").upper(),
            "strategy_id": "MACRO_SCALP_V1",
            "geometry_model": geometry.get("model"),
        },
    )
    if not bool(structure_provenance.get("structure_provenance_complete", False)):
        raise ValueError("MACRO_STRUCTURE_PROVENANCE_INCOMPLETE")

    return build_frozen_signal(
        strategy_id="MACRO_SCALP_V1",
        strategy_version=str(
            plan.get("strategy_version")
            or STRATEGY_REGISTRY["MACRO_SCALP_V1"]["version"]
        ),
        symbol=str(early_registration.get("symbol") or ""),
        source_identity_type="detection_id",
        source_identity=early_detection,
        decision_at=decision_at,
        entry_reference=normalized["entry_reference"],
        invalid_below=normalized["invalid_below"],
        targets=normalized["targets"],
        canonical_tp1=normalized_tp1,
        entry_model="FIRST_FORWARD_1M_OPEN_AT_OR_AFTER_STRATEGY_DECISION",
        provenance={
            "adapter": "MACRO_SCALP_V1_ADAPTER_V2",
            "macro_regime": regime,
            "macro_exact_join": "detection_id",
            "geometry_model": geometry.get("model"),
            "execution_policy_id": (
                plan.get("policy_id")
                or geometry.get("strategy_policy_id")
            ),
            "execution_policy_version": plan.get(
                "policy_version"
            ),
            "smc_role": plan.get("smc_role"),
            "tp_leader_model": ladder.get("model"),
            "price_tick_size": normalized["price_tick_size"],
            "price_normalization_policy": (
                "LONG_ENTRY_NEAREST_STOP_FLOOR_"
                "TP1_MIN_CEIL_LATER_TARGET_FLOOR_V2"
            ),
            "canonical_tp1_normalization_policy": (
                "LONG_MINIMUM_TARGET_CEIL_TO_TICK_V1"
            ),
            "raw_entry_reference": raw_entry,
            "raw_invalid_below": raw_invalid,
            "raw_tp1": raw_tp1,
            "detection_reference_fill_price": early_registration.get(
                "detection_executable_fill_price"
            ),
            "detection_reference_fill_at": early_registration.get(
                "detection_executable_fill_at"
            ),
            "detection_reference_is_paper_fill": False,
        },
        structure_provenance=structure_provenance,
        lane="FAST",
        lane_source="MACRO_SCALP_STRATEGY_CONTRACT_V1",
        lane_native=True,
        entry_type="CURRENT_PRICE",
        entry_type_source="MACRO_SCALP_FORWARD_FILL_CONTRACT_V1",
        entry_type_native=True,
    )


def apply_fill(
    signal: Mapping[str, Any], *, price: Any, filled_at: Any, model: str
) -> dict[str, Any]:
    result = deepcopy(dict(signal))
    if result.get("fill_at") is not None:
        return result
    fill_price = _float(price)
    fill_at = parse_timestamp(filled_at)
    decision_at = parse_timestamp(result.get("decision_at"))
    if fill_price is None or fill_price <= 0 or fill_at is None:
        raise ValueError("PAPER_FILL_INVALID")
    if decision_at is None or fill_at < decision_at:
        raise ValueError("PAPER_FILL_BACKDATED")
    result["fill_price"] = fill_price
    result["fill_at"] = utc_iso(fill_at)
    result["paper_fill_model"] = str(model)
    result["current_price"] = fill_price
    result["current_move_pct"] = 0.0
    result["state"] = "OPEN"
    result["observed_at"] = utc_iso(fill_at)
    return result


def _bar_timestamp(bar: Mapping[str, Any]) -> datetime | None:
    return parse_timestamp(
        bar.get("open_time")
        or bar.get("timestamp")
        or bar.get("time")
        or bar.get("close_time")
    )


def apply_1m_bar(signal: Mapping[str, Any], bar: Mapping[str, Any]) -> dict[str, Any]:
    result = deepcopy(dict(signal))
    if str(result.get("state")) in TERMINAL_STATES:
        return result
    bar_at = _bar_timestamp(bar)
    if bar_at is None:
        raise ValueError("BAR_TIMESTAMP_INVALID")

    if result.get("fill_at") is None:
        decision = parse_timestamp(result.get("decision_at"))
        if decision is None or bar_at < decision:
            return result
        open_price = _float(bar.get("open"))
        if open_price is None:
            raise ValueError("BAR_OPEN_INVALID")
        result = apply_fill(
            result,
            price=open_price,
            filled_at=bar_at,
            model="FIRST_FORWARD_1M_OPEN_AT_OR_AFTER_STRATEGY_DECISION",
        )
        return result

    fill_at = parse_timestamp(result.get("fill_at"))
    if fill_at is None or bar_at <= fill_at:
        return result
    low = _float(bar.get("low"))
    high = _float(bar.get("high"))
    close = _float(bar.get("close"))
    fill_price = _float(result.get("fill_price"))
    invalid = _float(result.get("invalid_below"))
    if any(value is None for value in (low, high, close, fill_price, invalid)):
        raise ValueError("BAR_OR_SIGNAL_GEOMETRY_INVALID")
    if close <= 0 or fill_price <= 0:
        raise ValueError("BAR_CLOSE_OR_FILL_INVALID")

    # Mutable paper observability only. This does not change the immutable BS
    # plan; it exposes the latest closed 1m price already consumed by this
    # lifecycle evaluator so the presentation layer never needs its own market
    # fetch.
    result["current_price"] = close
    result["current_move_pct"] = (close - fill_price) / fill_price * 100.0

    result["mfe_pct"] = max(
        _float(result.get("mfe_pct")) or 0.0,
        (high - fill_price) / fill_price * 100.0,
    )
    result["mae_pct"] = min(
        _float(result.get("mae_pct")) or 0.0,
        (low - fill_price) / fill_price * 100.0,
    )
    pending = [
        item
        for item in result.get("targets", [])
        if isinstance(item, Mapping)
        and result.get("first_hit_at", {}).get(str(item.get("label"))) is None
        and high >= float(item["price"])
    ]
    invalid_touched = low <= invalid
    stamp = utc_iso(bar_at)

    if invalid_touched and pending:
        result["same_bar_ambiguity"] = {
            "at": stamp,
            "resolution": "CONSERVATIVE_INVALID_FIRST",
            "uncredited_targets": [str(item.get("label")) for item in pending],
        }
        result["invalid_at"] = stamp
        result["state"] = "INVALID"
    elif invalid_touched:
        result["invalid_at"] = stamp
        result["state"] = "INVALID"
    else:
        for item in pending:
            label = str(item["label"])
            result["first_hit_at"][label] = stamp
            result["highest_tp_hit"] = max(
                int(result.get("highest_tp_hit") or 0), int(item["level"])
            )
        if int(result.get("highest_tp_hit") or 0) >= int(result.get("target_count") or 0):
            result["state"] = "TARGETS_REACHED"
        elif int(result.get("highest_tp_hit") or 0) > 0:
            result["state"] = f"TP{int(result['highest_tp_hit'])}_HIT"
        else:
            result["state"] = "OPEN"
    result["observed_at"] = stamp
    return result


def mark_window_complete(signal: Mapping[str, Any], *, completed_at: Any) -> dict[str, Any]:
    result = deepcopy(dict(signal))
    if str(result.get("state")) not in TERMINAL_STATES:
        result["state"] = "WINDOW_COMPLETE"
        result["window_completed_at"] = utc_iso(completed_at)
        result["observed_at"] = utc_iso(completed_at)
    return result


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, sort_keys=True, indent=2, default=str)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return deepcopy(default)
    return json.loads(path.read_text(encoding="utf-8"))


class SignalStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.signals_dir = self.root / "signals"
        self.decisions_dir = self.root / "decisions"
        self.index_path = self.root / "strategy_signal_index.json"

    def _index(self) -> dict[str, str]:
        raw = _load_json(self.index_path, {})
        return dict(raw) if isinstance(raw, Mapping) else {}

    def get(self, signal_id: str) -> dict[str, Any] | None:
        raw = _load_json(self.signals_dir / f"{signal_id}.json", None)
        return dict(raw) if isinstance(raw, Mapping) else None

    def get_decision(self, signal_id: str) -> dict[str, Any] | None:
        raw = _load_json(self.decisions_dir / f"{signal_id}.json", None)
        return dict(raw) if isinstance(raw, Mapping) else None

    def freeze_decision_snapshot(
        self,
        signal: Mapping[str, Any],
        *,
        decision_context: Mapping[str, Any] | None = None,
    ) -> tuple[dict[str, Any], bool]:
        snapshot = build_multi_strategy_decision_snapshot(
            signal,
            decision_context=decision_context,
        )
        signal_id = str(snapshot["signal_id"])
        path = self.decisions_dir / f"{signal_id}.json"
        existing = self.get_decision(signal_id)
        if existing is not None:
            if existing.get("snapshot_sha256") != snapshot.get("snapshot_sha256"):
                raise RuntimeError("DECISION_SNAPSHOT_IMMUTABILITY_VIOLATION")
            return existing, False
        _atomic_json(path, snapshot)
        return snapshot, True

    def all(self) -> list[dict[str, Any]]:
        if not self.signals_dir.is_dir():
            return []
        rows: list[dict[str, Any]] = []
        for path in sorted(self.signals_dir.glob("MSP-*.json")):
            raw = _load_json(path, None)
            if isinstance(raw, Mapping):
                rows.append(dict(raw))
        return rows

    def freeze(self, signal: Mapping[str, Any]) -> tuple[dict[str, Any], bool]:
        row = deepcopy(dict(signal))
        signal_id = str(row.get("signal_id") or "")
        key = str(row.get("strategy_signal_key") or "")
        if not signal_id or not key:
            raise ValueError("SIGNAL_IDENTITY_INCOMPLETE")
        index = self._index()
        existing_id = index.get(key)
        if existing_id:
            existing = self.get(existing_id)
            if existing is None:
                raise RuntimeError("SIGNAL_INDEX_DANGLING")
            return existing, False
        if self.get(signal_id) is not None:
            raise RuntimeError("SIGNAL_ID_COLLISION")
        _atomic_json(self.signals_dir / f"{signal_id}.json", row)
        index[key] = signal_id
        _atomic_json(self.index_path, index)
        return row, True

    def save_lifecycle(self, signal: Mapping[str, Any]) -> None:
        row = deepcopy(dict(signal))
        signal_id = str(row.get("signal_id") or "")
        existing = self.get(signal_id)
        if existing is None:
            raise RuntimeError("SIGNAL_NOT_FROZEN")
        if existing.get("targets_sha256") != row.get("targets_sha256"):
            raise RuntimeError("FROZEN_TARGET_MUTATION_FORBIDDEN")
        if sha256_json(existing.get("targets")) != sha256_json(row.get("targets")):
            raise RuntimeError("FROZEN_TARGET_MUTATION_FORBIDDEN")
        for field in (
            "strategy_id",
            "strategy_version",
            "strategy_signal_key",
            "source_identity",
            "entry_reference",
            "invalid_below",
        ):
            if existing.get(field) != row.get(field):
                raise RuntimeError(f"FROZEN_SIGNAL_MUTATION_FORBIDDEN:{field}")
        _atomic_json(self.signals_dir / f"{signal_id}.json", row)


class TelegramMessageStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def _mapping(self) -> dict[str, dict[str, Any]]:
        raw = _load_json(self.path, {})
        return {
            str(key): dict(value)
            for key, value in raw.items()
            if isinstance(value, Mapping)
        } if isinstance(raw, Mapping) else {}

    def get(self, signal_id: str) -> dict[str, Any] | None:
        value = self._mapping().get(str(signal_id))
        return dict(value) if isinstance(value, Mapping) else None

    def put(
        self,
        *,
        signal_id: str,
        chat_id: str,
        message_id: int,
        thread_id: int | None,
    ) -> dict[str, Any]:
        mapping = self._mapping()
        existing = mapping.get(signal_id)
        if existing is not None:
            if int(existing.get("message_id")) != int(message_id):
                raise RuntimeError("TELEGRAM_MESSAGE_ID_REPLACEMENT_FORBIDDEN")
            return dict(existing)
        value = {
            "chat_id": str(chat_id),
            "message_id": int(message_id),
            "thread_id": int(thread_id) if thread_id is not None else None,
        }
        mapping[str(signal_id)] = value
        _atomic_json(self.path, mapping)
        return value


def _wib(value: Any) -> datetime | None:
    parsed = parse_timestamp(value)
    return parsed + timedelta(hours=7) if parsed is not None else None


def _display_event_time(value: Any, *, include_date: bool) -> str:
    stamp = _wib(value)
    if stamp is None:
        return "-"
    return stamp.strftime("%d-%m-%Y %H:%M WIB" if include_date else "%H:%M WIB")


def format_telegram_lifecycle(signal: Mapping[str, Any], *, rendered_at: Any) -> str:
    strategy = str(signal.get("strategy_id") or "UNKNOWN")
    symbol = str(signal.get("symbol") or "")
    display = symbol[:-4] if symbol.endswith("USDT") else symbol
    fill_at = parse_timestamp(signal.get("fill_at"))
    render_at = parse_timestamp(rendered_at) or datetime.now(UTC)
    include_date = bool(fill_at is not None and render_at - fill_at > timedelta(hours=24))
    lines = [
        "📙 SPOT V4 PAPER SIGNAL",
        "",
        f"Strategy: {strategy}",
        f"Symbol: ${display}/USDT",
        f"Signal: {signal.get('signal_id')}",
        f"Status: {signal.get('state')}",
        f"Entry: {signal.get('fill_price') or signal.get('entry_reference')}",
        f"Invalid: {signal.get('invalid_below')}",
    ]
    hits = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    for item in signal.get("targets", [])[:MAX_TARGETS]:
        if not isinstance(item, Mapping):
            continue
        label = str(item.get("label") or f"TP{item.get('level')}")
        hit = hits.get(label)
        suffix = f" ✅ {_display_event_time(hit, include_date=include_date)}" if hit else ""
        lines.append(f"{label}: {item.get('price')}{suffix}")
    if signal.get("invalid_at"):
        lines.append(
            "INVALID ❌ "
            + _display_event_time(signal.get("invalid_at"), include_date=include_date)
        )
    lines.extend(("", "Paper only — live Binance order tetap diblokir."))
    return "\n".join(lines)[:4096]


def telegram_send_or_edit(
    *,
    signal: Mapping[str, Any],
    mapping_store: TelegramMessageStore,
    token: str,
    chat_id: str,
    thread_id: int | None,
    post: Callable[..., Any],
    rendered_at: Any,
) -> dict[str, Any]:
    signal_id = str(signal.get("signal_id") or "")
    mapping = mapping_store.get(signal_id)
    text = format_telegram_lifecycle(signal, rendered_at=rendered_at)
    if mapping is None:
        payload: dict[str, Any] = {
            "chat_id": str(chat_id),
            "text": text,
            "disable_web_page_preview": True,
        }
        if thread_id is not None:
            payload["message_thread_id"] = int(thread_id)
        response = post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json=payload,
            timeout=10,
        )
        body = response.json() if getattr(response, "content", True) else {}
        if not getattr(response, "ok", False) or not bool(body.get("ok")):
            raise RuntimeError(str(body.get("description") or "TELEGRAM_SEND_FAILED"))
        result = body.get("result") if isinstance(body.get("result"), Mapping) else {}
        message_id = result.get("message_id")
        if message_id is None:
            raise RuntimeError("TELEGRAM_MESSAGE_ID_MISSING")
        mapping_store.put(
            signal_id=signal_id,
            chat_id=str(chat_id),
            message_id=int(message_id),
            thread_id=thread_id,
        )
        return {"action": "sendMessage", "message_id": int(message_id)}

    payload = {
        "chat_id": mapping["chat_id"],
        "message_id": int(mapping["message_id"]),
        "text": text,
        "disable_web_page_preview": True,
    }
    response = post(
        f"https://api.telegram.org/bot{token}/editMessageText",
        json=payload,
        timeout=10,
    )
    body = response.json() if getattr(response, "content", True) else {}
    description = str(body.get("description") or "")
    if (
        not getattr(response, "ok", False)
        or not bool(body.get("ok"))
    ) and "message is not modified" not in description.lower():
        raise RuntimeError(description or "TELEGRAM_EDIT_FAILED")
    return {
        "action": "editMessageText",
        "message_id": int(mapping["message_id"]),
        "not_modified": "message is not modified" in description.lower(),
    }
