from __future__ import annotations

from copy import deepcopy

MODEL = "SPOT_V4_FOCUSED_POSITION_WATCH_CONTRACT_V1"
SCHEMA_VERSION = "1.0.0"
POSITION_TYPE = "WATCH_ONLY"
SEMANTICS = "MARKET_OPPORTUNITY_OBSERVATION_NOT_EXISTING_HOLDER"

WATCH_ONLY_STATES = (
    "WATCHING",
    "SETUP_BUILDING",
    "IGNITION_READY",
    "IGNITION_ACTIVE",
    "SETUP_DEGRADED",
    "DATA_STALE",
)

WATCH_ONLY_MATERIAL_EVENTS = (
    "FOCUSED_WATCH_IGNITION_READY",
    "FOCUSED_WATCH_IGNITION_ACTIVE",
    "FOCUSED_WATCH_SETUP_DEGRADED",
    "FOCUSED_WATCH_DATA_STALE",
)

EXISTING_HOLDER_ONLY_STATES = (
    "HOLD_HEALTHY",
    "HOLD_STALLED",
    "CONTINUATION_READY",
    "CONTINUATION_ACTIVE",
    "SECOND_IGNITION_READY",
    "SECOND_IGNITION_ACTIVE",
    "PROFIT_PROTECTION",
    "HOLD_DEGRADED",
    "EXIT_WARNING",
    "INVALID",
)

WATCH_ONLY_PROHIBITED_TRADE_FIELDS = (
    "actual_entry",
    "entry_at",
    "mode",
    "quantity",
    "initial_invalidation",
    "targets",
)

WATCH_ONLY_PROHIBITED_POSITION_METRICS = (
    "current_return_pct",
    "mfe_pct",
    "mae_pct",
    "profit_giveback_pp",
    "highest_price_since_entry",
    "lowest_price_since_entry",
    "position_age",
)

AUTHORITY = {
    "authority": "USER_MANUAL_WATCH_ADVISORY",
    "decision_authority": "NONE_CANONICAL",
    "execution_effect": "NONE",
    "automatic_promotion": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "canonical_telegram_signal_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def watch_only_contract_snapshot() -> dict:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "position_type": POSITION_TYPE,
        "semantics": SEMANTICS,
        "states": list(WATCH_ONLY_STATES),
        "material_events": list(WATCH_ONLY_MATERIAL_EVENTS),
        "existing_holder_only_states": list(EXISTING_HOLDER_ONLY_STATES),
        "prohibited_trade_fields": list(WATCH_ONLY_PROHIBITED_TRADE_FIELDS),
        "prohibited_position_metrics": list(WATCH_ONLY_PROHIBITED_POSITION_METRICS),
        **deepcopy(AUTHORITY),
    }
