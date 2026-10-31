from __future__ import annotations

"""Canonical BS READY -> Signal Dev PAPER adapter.

This module contains no Telegram network calls and no trading-decision logic.
It only validates an immutable Canonical BS READY plan, creates a paper
lifecycle representation, and formats the existing Telegram Presentation V2
decision/update packets.
"""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import hashlib
import json
from typing import Any, Mapping
from zoneinfo import ZoneInfo

from screener_v33.spot_v4.unified_generation_requalification_v1 import (
    REENTRY_PREMIUM_WATCH_PCT,
)

from screener_v33.spot_v4.multi_strategy_paper import apply_1m_bar

MODEL = "SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1"
SCHEMA_VERSION = "4.1.0"
EXPECTED_READY_OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
SUPPORTED_EXIT_POLICIES = {"FULL_TP1_V1", "STANDARD_60_20_20_REFERENCE_V1"}
TERMINAL_STATES = {"INVALID", "TARGETS_REACHED", "RUNNER_CLOSED", "CLOSED", "WINDOW_COMPLETE", "EXECUTION_REJECTED"}
POSITION_TERMINAL_STATES = {
    "CLOSED_TP1",
    "CLOSED_INVALID",
    "CLOSED",
    "CLOSED_PRE_TP1_FAILURE",
    "CLOSED_DUPLICATE_OWNER_RECONCILIATION",
    "CLOSED_EXECUTION_REJECTED",
    "CLOSED_RUNNER",
}

PAPER_POSITION_MANAGEMENT_POLICY_ID = "PRE_TP1_FAILURE_V2"
PAPER_POSITION_MANAGEMENT_POLICY = {
    "policy_id": PAPER_POSITION_MANAGEMENT_POLICY_ID,
    "activation_scope": "OPEN_POSITION_MIGRATION_PLUS_NEW_SIGNAL",
    "authority": "PAPER_EXECUTION",
    "tp1_required_before_exit": False,
    "checkpoints": [
        {"minutes": 30, "max_mfe_pct_exclusive": 0.30},
        {"minutes": 60, "max_mfe_pct_exclusive": 1.00},
        {
            "minutes": 180,
            "mode": "STALL_AFTER_PROGRESS",
            "min_mfe_pct_inclusive": 1.00,
            "max_mfe_pct_exclusive": 2.00,
            "max_current_move_pct_inclusive": 0.50,
            "min_giveback_pct_inclusive": 0.75,
        },
    ],
    "same_symbol_trigger_role": "SUPPORTING_EVIDENCE_ONLY",
    "additional_position_allowed": False,
    "observation_continues_after_position_close": True,
    "live_order_change": False,
}


def economic_close_event(signal: Mapping[str, Any]) -> dict[str, Any] | None:
    """Return the first causal PAPER economic-close event.

    Observation may continue after economic exposure has closed. Later TP/SL
    observations must never overwrite the event that actually closed capital.
    """
    candidates: list[tuple[datetime, int, str, str]] = []

    def add(value: Any, priority: int, position: str, reason: str) -> None:
        stamp = _parse_ts(value)
        if stamp is not None:
            candidates.append((stamp, priority, position, reason))

    add(
        signal.get("execution_rejected_at"),
        0,
        "CLOSED_EXECUTION_REJECTED",
        "EXECUTION_REJECTED",
    )
    add(
        signal.get("duplicate_owner_reconciliation_at"),
        1,
        "CLOSED_DUPLICATE_OWNER_RECONCILIATION",
        "DUPLICATE_OWNER_RECONCILIATION",
    )
    add(
        signal.get("pre_tp1_failure_exit_at"),
        2,
        "CLOSED_PRE_TP1_FAILURE",
        "PRE_TP1_FAILURE_EXIT",
    )
    add(signal.get("invalid_at"), 3, "CLOSED_INVALID", "STRUCTURAL_INVALIDATION")
    add(
        signal.get("runner_closed_at"),
        4,
        "CLOSED_RUNNER",
        str(signal.get("runner_exit_reason") or "RUNNER_EXIT"),
    )
    state = str(signal.get("state") or "")
    if state == "EXECUTION_REJECTED" and not signal.get("execution_rejected_at"):
        add(signal.get("observed_at"), 0, "CLOSED_EXECUTION_REJECTED", "EXECUTION_REJECTED_STATE_FALLBACK")
    if state == "INVALID" and not signal.get("invalid_at"):
        add(signal.get("observed_at"), 3, "CLOSED_INVALID", "INVALID_STATE_FALLBACK")

    exit_plan = (
        signal.get("exit_plan")
        if isinstance(signal.get("exit_plan"), Mapping)
        else {}
    )
    first_hit = (
        signal.get("first_hit_at")
        if isinstance(signal.get("first_hit_at"), Mapping)
        else {}
    )
    if str(exit_plan.get("exit_policy_id") or "") == "FULL_TP1_V1":
        add(first_hit.get("TP1"), 4, "CLOSED_TP1", "FULL_TP1_V1")

    if not candidates:
        if state in {"CLOSED", "WINDOW_COMPLETE"}:
            add(
                signal.get("position_closed_at") or signal.get("observed_at"),
                5,
                "CLOSED",
                state,
            )

    if not candidates:
        return None

    # Timestamp is primary. Priority is only a deterministic same-timestamp
    # tiebreaker; invalidation precedes TP1 for conservative same-bar handling.
    stamp, _priority, position, reason = min(
        candidates, key=lambda item: (item[0], item[1])
    )
    return {
        "position_state": position,
        "position_closed_at": stamp.isoformat().replace("+00:00", "Z"),
        "reason": reason,
    }


def position_state(signal: Mapping[str, Any]) -> str:
    """Derive PAPER exposure from causal economic-close and partial-exit state."""
    close_event = economic_close_event(signal)
    if close_event is not None:
        return str(close_event["position_state"])
    if not signal.get("fill_at"):
        return "READY"

    exit_plan = signal.get("exit_plan") if isinstance(signal.get("exit_plan"), Mapping) else {}
    policy = str(exit_plan.get("exit_policy_id") or "")
    first_hit = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    if policy == STANDARD_EXIT_POLICY_ID:
        if first_hit.get("TP2"):
            return "RUNNER_ACTIVE_20"
        if first_hit.get("TP1"):
            return "PARTIAL_TP1_60"
    return "OPEN"


def position_is_active(signal: Mapping[str, Any]) -> bool:
    return position_state(signal) not in POSITION_TERMINAL_STATES


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


MIN_EXECUTION_TP1_EDGE_PCT = 0.0
MIN_EXECUTION_TP1_RR = 0.0
MIN_EXECUTION_NET_TP1_RETURN_PCT = 1.0
MARKET_BUY_TAKER_FEE_RATE = 0.001
MARKET_SELL_TAKER_FEE_RATE = 0.001
STANDARD_EXIT_POLICY_ID = "STANDARD_60_20_20_REFERENCE_V1"
STANDARD_TP1_FRACTION = 0.60
STANDARD_TP2_FRACTION = 0.20
STANDARD_RUNNER_FRACTION = 0.20
STANDARD_RUNNER_ACTIVATION_LEVEL = 2
LEGACY_STANDARD_RUNNER_EXIT_POLICY_ID = "STRUCTURAL_INVALIDATION_ONLY_V1"
STANDARD_RUNNER_EXIT_POLICY_ID = "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2"
SUPPORTED_STANDARD_RUNNER_EXIT_POLICIES = {
    LEGACY_STANDARD_RUNNER_EXIT_POLICY_ID,
    STANDARD_RUNNER_EXIT_POLICY_ID,
}
RUNNER_TIMEZONE = ZoneInfo("Asia/Jakarta")
RUNNER_LANE_DEFAULTS = {
    "FAST": {
        "structure_timeframe": "5m",
        "higher_timeframe_guard": None,
        "max_hold_mode": "ELAPSED",
        "max_hold_seconds": 4 * 60 * 60,
    },
    "MEDIUM": {
        "structure_timeframe": "1h",
        "higher_timeframe_guard": None,
        "max_hold_mode": "SAME_WIB_DAY",
        "max_hold_seconds": None,
    },
    "SWING": {
        "structure_timeframe": "4h",
        "higher_timeframe_guard": "1d",
        "max_hold_mode": "ELAPSED",
        "max_hold_seconds": 30 * 24 * 60 * 60,
    },
}
MAX_EXECUTION_ENTRY_DRIFT_PCT = float(REENTRY_PREMIUM_WATCH_PCT)


def evaluate_execution_geometry(
    *,
    execution_price: Any,
    entry_reference: Any,
    invalid_below: Any,
    targets: Any,
    min_tp1_edge_pct: float = MIN_EXECUTION_TP1_EDGE_PCT,
    min_tp1_rr: float = MIN_EXECUTION_TP1_RR,
    min_net_tp1_return_pct: float = MIN_EXECUTION_NET_TP1_RETURN_PCT,
    market_buy_fee_rate: float = MARKET_BUY_TAKER_FEE_RATE,
    market_sell_fee_rate: float = MARKET_SELL_TAKER_FEE_RATE,
    max_entry_drift_pct: float = MAX_EXECUTION_ENTRY_DRIFT_PCT,
) -> dict[str, Any]:
    """Fail-closed PAPER execution geometry from the price actually actionable now.

    The immutable BS plan remains unchanged. This gate only decides whether the
    old frozen geometry is still executable at the current/fill price.
    """
    price = _float(execution_price)
    entry = _float(entry_reference)
    invalid = _float(invalid_below)
    target_rows = targets if isinstance(targets, list) else []
    tp1 = _float(target_rows[0].get("price")) if target_rows and isinstance(target_rows[0], Mapping) else None

    reasons: list[str] = []
    if price is None or price <= 0:
        reasons.append("EXECUTION_PRICE_INVALID")
    if entry is None or entry <= 0:
        reasons.append("EXECUTION_ENTRY_REFERENCE_INVALID")
    if invalid is None or invalid <= 0:
        reasons.append("EXECUTION_INVALIDATION_INVALID")
    if tp1 is None or tp1 <= 0:
        reasons.append("EXECUTION_TP1_INVALID")

    edge_pct = None
    risk_pct = None
    rr = None
    drift_pct = None
    planned_edge_pct = None
    planned_risk_pct = None
    planned_rr = None
    reward_retention_pct = None
    risk_expansion_ratio = None
    net_tp1_return_pct = None
    estimated_total_market_fee_pct = None
    buy_fee = _float(market_buy_fee_rate)
    sell_fee = _float(market_sell_fee_rate)
    min_net = _float(min_net_tp1_return_pct)
    if (
        buy_fee is None or buy_fee < 0 or buy_fee >= 1
        or sell_fee is None or sell_fee < 0 or sell_fee >= 1
        or min_net is None or min_net < 0
    ):
        reasons.append("EXECUTION_FEE_POLICY_INVALID")
    if not reasons and price is not None and entry is not None and invalid is not None and tp1 is not None:
        drift_pct = (price / entry - 1.0) * 100.0
        if entry > invalid and tp1 > entry:
            planned_edge_pct = (tp1 / entry - 1.0) * 100.0
            planned_risk_pct = (entry - invalid) / entry * 100.0
            planned_rr = (tp1 - entry) / (entry - invalid)
        if price <= invalid:
            reasons.append("EXECUTION_INVALIDATION_ALREADY_BREACHED")
        if price >= tp1:
            reasons.append("EXECUTION_TP1_CONSUMED")
        if price > invalid and price < tp1:
            if drift_pct >= float(max_entry_drift_pct) - 1e-9:
                reasons.append("EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED")
            gross_ratio = tp1 / price
            edge_pct = (gross_ratio - 1.0) * 100.0
            risk_pct = (price - invalid) / price * 100.0
            rr = (tp1 - price) / (price - invalid)
            # Existing Spot V4 fee semantics: market BUY incurs taker fee on
            # entry notional and market SELL incurs taker fee on TP proceeds.
            # This intentionally uses the existing conservative 0.1%/side
            # policy rather than inventing a new authenticated commission path.
            net_tp1_return_pct = (
                gross_ratio * (1.0 - sell_fee) - 1.0 - buy_fee
            ) * 100.0
            estimated_total_market_fee_pct = (
                buy_fee + gross_ratio * sell_fee
            ) * 100.0
            if edge_pct + 1e-9 < float(min_tp1_edge_pct):
                reasons.append("EXECUTION_TP1_EDGE_BELOW_MINIMUM")
            if rr + 1e-9 < float(min_tp1_rr):
                reasons.append("EXECUTION_TP1_RR_BELOW_MINIMUM")
            if net_tp1_return_pct + 1e-9 < float(min_net):
                reasons.append("EXECUTION_TP1_NET_BELOW_MINIMUM")
            if planned_edge_pct not in (None, 0):
                reward_retention_pct = edge_pct / planned_edge_pct * 100.0
            if planned_risk_pct not in (None, 0):
                risk_expansion_ratio = risk_pct / planned_risk_pct

    entry_distance_ok = bool(
        drift_pct is not None
        and drift_pct < float(max_entry_drift_pct) - 1e-9
        and price is not None
        and invalid is not None
        and price > invalid
    )
    tp1_edge_ok = bool(
        edge_pct is not None
        and edge_pct + 1e-9 >= float(min_tp1_edge_pct)
    )
    effective_rr_ok = bool(
        rr is not None
        and rr + 1e-9 >= float(min_tp1_rr)
    )
    tp1_net_ok = bool(
        net_tp1_return_pct is not None
        and net_tp1_return_pct + 1e-9 >= float(min_net or 0.0)
    )
    anti_chase_ok = entry_distance_ok
    current_resistance_ok = bool(
        price is not None
        and tp1 is not None
        and price < tp1
        and tp1_net_ok
    )
    slippage_allowance_pct = None
    if drift_pct is not None:
        slippage_allowance_pct = max(
            0.0,
            float(max_entry_drift_pct) - max(0.0, drift_pct),
        )

    return {
        "passed": not reasons,
        "reasons": sorted(set(reasons)),
        "execution_price": price,
        "entry_reference": entry,
        "invalidation": invalid,
        "tp1": tp1,
        "entry_drift_pct": drift_pct,
        "entry_distance_pct": drift_pct,
        "planned_tp1_return_pct": planned_edge_pct,
        "planned_risk_pct": planned_risk_pct,
        "planned_tp1_rr": planned_rr,
        "effective_tp1_return_pct": edge_pct,
        "gross_tp1_return_pct": edge_pct,
        "net_tp1_return_pct": net_tp1_return_pct,
        "effective_risk_pct": risk_pct,
        "effective_tp1_rr": rr,
        "current_resistance_room_pct": edge_pct,
        "estimated_total_market_fee_pct": estimated_total_market_fee_pct,
        "market_buy_fee_rate": buy_fee,
        "market_sell_fee_rate": sell_fee,
        "fee_policy": "EXISTING_CONSERVATIVE_MARKET_TAKER_0_1PCT_PER_SIDE_V1",
        "reward_retention_pct": reward_retention_pct,
        "risk_expansion_ratio": risk_expansion_ratio,
        "maximum_entry_drift_pct": float(max_entry_drift_pct),
        "minimum_tp1_edge_pct": float(min_tp1_edge_pct),
        "minimum_tp1_rr": float(min_tp1_rr),
        "minimum_net_tp1_return_pct": float(min_net or 0.0),
        "gross_edge_hard_gate": bool(float(min_tp1_edge_pct) > 0),
        "effective_rr_hard_gate": bool(float(min_tp1_rr) > 0),
        "slippage_allowance_pct": slippage_allowance_pct,
        "acceptance_checks": {
            "ENTRY_DISTANCE_OK": entry_distance_ok,
            "TP1_NET_OK": tp1_net_ok,
            "TP1_EDGE_OK": tp1_edge_ok,
            "EFFECTIVE_RR_OK": effective_rr_ok,
            "ANTI_CHASE_OK": anti_chase_ok,
            "CURRENT_RESISTANCE_OK": current_resistance_ok,
        },
        "authority": "PAPER_EXECUTION",
        "canonical_plan_mutation": False,
        "live_order_change": False,
    }


def _parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _net_return_pct(
    *,
    entry_price: float,
    exit_price: float,
    buy_fee_rate: float = MARKET_BUY_TAKER_FEE_RATE,
    sell_fee_rate: float = MARKET_SELL_TAKER_FEE_RATE,
) -> float:
    return (
        (exit_price / entry_price) * (1.0 - sell_fee_rate)
        - 1.0
        - buy_fee_rate
    ) * 100.0


def _target_price(signal: Mapping[str, Any], level: int) -> float | None:
    for item in signal.get("targets") or []:
        if not isinstance(item, Mapping):
            continue
        if int(item.get("level") or 0) == int(level):
            return _float(item.get("price"))
    return None


def _hit_is_causal_before_close(
    signal: Mapping[str, Any],
    label: str,
    close_at: datetime | None,
) -> bool:
    first_hit = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    hit_at = _parse_ts(first_hit.get(label))
    if hit_at is None:
        return False
    return close_at is None or hit_at <= close_at


def paper_position_accounting(signal: Mapping[str, Any]) -> dict[str, Any]:
    """Normalized PAPER accounting from original filled quantity = 1.0.

    Each partial allocation receives its proportional BUY fee basis and its own
    SELL market fee. This yields contribution-to-initial-notional PnL without
    inventing a paper capital amount that the current runtime does not own.
    """
    exit_plan = signal.get("exit_plan") if isinstance(signal.get("exit_plan"), Mapping) else {}
    policy = str(exit_plan.get("exit_policy_id") or "")
    fill = _float(signal.get("fill_price"))
    current = _float(signal.get("current_price"))
    close_event = economic_close_event(signal)
    close_at = _parse_ts(close_event.get("position_closed_at")) if close_event else None

    runner_fraction = (
        _float(exit_plan.get("runner_fraction"))
        if policy == STANDARD_EXIT_POLICY_ID
        else 0.0
    ) or 0.0
    target_allocations = [
        dict(x)
        for x in (exit_plan.get("allocations") or [])
        if isinstance(x, Mapping)
    ]

    base = {
        "accounting_model": "NORMALIZED_ORIGINAL_FILLED_QUANTITY_V1",
        "normalized_original_quantity": 1.0,
        "exit_policy_id": policy or None,
        "market_buy_fee_rate": MARKET_BUY_TAKER_FEE_RATE,
        "market_sell_fee_rate": MARKET_SELL_TAKER_FEE_RATE,
        "tp1_fraction": 0.0,
        "tp2_fraction": 0.0,
        "runner_fraction": runner_fraction,
        "realized_fraction": 0.0,
        "remaining_fraction": 0.0 if close_event else (1.0 if fill is not None else 0.0),
        "realized_net_return_pct_on_initial_notional": 0.0,
        "unrealized_remaining_net_return_pct_on_initial_notional": None,
        "economic_net_return_pct_on_initial_notional": None,
        "runner_active": False,
        "runner_unrealized_net_return_pct": None,
        "runner_unrealized_contribution_pct": None,
        "legs": [],
    }
    if fill is None or fill <= 0:
        return base

    legs: list[dict[str, Any]] = []
    realized_fraction = 0.0
    realized_contribution = 0.0

    if policy == STANDARD_EXIT_POLICY_ID:
        for allocation in target_allocations:
            level = int(allocation.get("target_level") or 0)
            fraction = _float(allocation.get("fraction")) or 0.0
            if level not in (1, 2) or fraction <= 0:
                continue
            if not _hit_is_causal_before_close(signal, f"TP{level}", close_at):
                continue
            price = _target_price(signal, level)
            if price is None or price <= 0:
                continue
            leg_return = _net_return_pct(entry_price=fill, exit_price=price)
            contribution = fraction * leg_return
            realized_fraction += fraction
            realized_contribution += contribution
            base[f"tp{level}_fraction"] = fraction
            legs.append({
                "role": f"TP{level}",
                "fraction_of_original": fraction,
                "exit_price": price,
                "net_return_pct": round(leg_return, 9),
                "contribution_pct_on_initial_notional": round(contribution, 9),
            })
    elif policy == "FULL_TP1_V1" and _hit_is_causal_before_close(signal, "TP1", close_at):
        price = _target_price(signal, 1)
        if price is not None and price > 0:
            leg_return = _net_return_pct(entry_price=fill, exit_price=price)
            realized_fraction = 1.0
            realized_contribution = leg_return
            base["tp1_fraction"] = 1.0
            legs.append({
                "role": "TP1_FULL_EXIT",
                "fraction_of_original": 1.0,
                "exit_price": price,
                "net_return_pct": round(leg_return, 9),
                "contribution_pct_on_initial_notional": round(leg_return, 9),
            })

    remaining = max(0.0, 1.0 - realized_fraction)
    if close_event is not None and remaining > 1e-12:
        reason = str(close_event.get("reason") or "")
        if reason == "PRE_TP1_FAILURE_EXIT":
            residual_price = _float(signal.get("pre_tp1_failure_exit_price"))
        elif reason in {"STRUCTURAL_INVALIDATION", "INVALID_STATE_FALLBACK"}:
            residual_price = (
                _float(signal.get("invalidation_exit_price"))
                or _float(signal.get("invalid_below"))
            )
        elif reason.startswith("RUNNER_"):
            residual_price = _float(signal.get("runner_exit_price"))
        else:
            residual_price = _float(signal.get("current_price")) or fill
        if residual_price is not None and residual_price > 0:
            leg_return = _net_return_pct(entry_price=fill, exit_price=residual_price)
            contribution = remaining * leg_return
            realized_contribution += contribution
            legs.append({
                "role": "RESIDUAL_CLOSE",
                "fraction_of_original": round(remaining, 12),
                "exit_price": residual_price,
                "net_return_pct": round(leg_return, 9),
                "contribution_pct_on_initial_notional": round(contribution, 9),
                "reason": reason,
            })
            realized_fraction += remaining
            remaining = 0.0

    runner_active = (
        policy == STANDARD_EXIT_POLICY_ID
        and close_event is None
        and _hit_is_causal_before_close(signal, "TP2", None)
        and remaining > 1e-12
    )
    unrealized_contribution = None
    runner_unrealized = None
    runner_contribution = None
    if close_event is None and remaining > 1e-12 and current is not None and current > 0:
        current_return = _net_return_pct(entry_price=fill, exit_price=current)
        unrealized_contribution = remaining * current_return
        if runner_active:
            runner_unrealized = current_return
            runner_contribution = remaining * current_return

    base.update({
        "realized_fraction": round(realized_fraction, 12),
        "remaining_fraction": round(remaining, 12),
        "realized_net_return_pct_on_initial_notional": round(realized_contribution, 9),
        "unrealized_remaining_net_return_pct_on_initial_notional": (
            round(unrealized_contribution, 9)
            if unrealized_contribution is not None
            else None
        ),
        "economic_net_return_pct_on_initial_notional": (
            round(realized_contribution + (unrealized_contribution or 0.0), 9)
            if close_event is None
            else round(realized_contribution, 9)
        ),
        "runner_active": runner_active,
        "runner_unrealized_net_return_pct": (
            round(runner_unrealized, 9)
            if runner_unrealized is not None
            else None
        ),
        "runner_unrealized_contribution_pct": (
            round(runner_contribution, 9)
            if runner_contribution is not None
            else None
        ),
        "legs": legs,
    })
    return base


def _sha256_json(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def validate_ready_feed(feed: Mapping[str, Any]) -> tuple[bool, list[str]]:
    failures: list[str] = []
    if str(feed.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        failures.append("READY_OWNER_MISMATCH")
    if str(feed.get("authority_mode") or "") != "CANONICAL_ACTIVE":
        failures.append("READY_AUTHORITY_NOT_CANONICAL_ACTIVE")
    if feed.get("paper_consumer_connected") is True:
        if str(feed.get("paper_consumer_owner") or "") != MODEL:
            failures.append("PAPER_CONSUMER_OWNER_MISMATCH")
    if not isinstance(feed.get("signals"), list):
        failures.append("READY_SIGNALS_MISSING")
    return not failures, failures


def validate_ready_row(row: Mapping[str, Any]) -> tuple[bool, list[str]]:
    failures: list[str] = []
    plan = row.get("plan") if isinstance(row.get("plan"), Mapping) else {}
    signal_id = str(row.get("signal_id") or "")
    plan_hash = str(row.get("plan_hash") or "")
    ready_at = _parse_ts(row.get("ready_at"))
    entry_plan = plan.get("entry_plan") if isinstance(plan.get("entry_plan"), Mapping) else {}
    invalidation = plan.get("invalidation") if isinstance(plan.get("invalidation"), Mapping) else {}
    exit_plan = plan.get("exit_plan") if isinstance(plan.get("exit_plan"), Mapping) else {}
    targets = plan.get("targets") if isinstance(plan.get("targets"), list) else []

    if not signal_id.startswith("BSP-"):
        failures.append("CANONICAL_SIGNAL_ID_INVALID")
    if not plan_hash:
        failures.append("PLAN_HASH_MISSING")
    if ready_at is None:
        failures.append("READY_AT_INVALID")
    if row.get("canonical_ready") is not True or plan.get("canonical_ready") is not True:
        failures.append("NOT_CANONICAL_READY")
    if row.get("immutable") is not True or plan.get("immutable") is not True:
        failures.append("PLAN_NOT_IMMUTABLE")
    if str(row.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        failures.append("ROW_READY_OWNER_MISMATCH")
    if str(plan.get("ready_owner") or "") != EXPECTED_READY_OWNER:
        failures.append("PLAN_READY_OWNER_MISMATCH")
    if str(row.get("symbol") or "") != str(plan.get("symbol") or ""):
        failures.append("SYMBOL_MISMATCH")
    if str(row.get("side") or "") != str(plan.get("side") or ""):
        failures.append("SIDE_MISMATCH")
    if str(plan.get("side") or "").upper() != "LONG":
        failures.append("UNSUPPORTED_SIDE")

    entry = _float(entry_plan.get("entry_reference"))
    invalid = _float(invalidation.get("structural_price"))
    if entry is None or entry <= 0:
        failures.append("ENTRY_REFERENCE_INVALID")
    if invalid is None or invalid <= 0 or (entry is not None and invalid >= entry):
        failures.append("STRUCTURAL_INVALIDATION_INVALID")

    if not targets:
        failures.append("TARGETS_EMPTY")
    else:
        last = entry or 0.0
        for expected_level, target in enumerate(targets, start=1):
            if not isinstance(target, Mapping):
                failures.append("TARGET_ROW_INVALID")
                continue
            price = _float(target.get("price"))
            if int(target.get("level") or 0) != expected_level:
                failures.append("TARGET_LEVEL_SEQUENCE_INVALID")
            if price is None or price <= last:
                failures.append("TARGET_PRICE_SEQUENCE_INVALID")
            if str(target.get("source") or "").startswith((
                "MAX_4PCT_OR_2R_", "DEFAULT_LANE_LADDER_",
            )) or str(target.get("kind") or "") in (
                "MINIMUM_EDGE_AND_RISK_TARGET", "DEFAULT_LANE_RISK_SPACING_TARGET",
            ):
                failures.append("LEGACY_SYNTHETIC_TP_PLAN_NOT_ELIGIBLE")
            if price is not None:
                last = price

    policy = str(exit_plan.get("exit_policy_id") or "")
    if policy not in SUPPORTED_EXIT_POLICIES:
        failures.append("UNSUPPORTED_EXIT_POLICY")
    allocations = exit_plan.get("allocations")
    if policy == "FULL_TP1_V1":
        if exit_plan.get("runner_allowed") is not False:
            failures.append("UNSUPPORTED_RUNNER_POLICY")
        if not isinstance(allocations, list) or allocations != [{"fraction": 1.0, "target_level": 1}]:
            failures.append("UNSUPPORTED_EXIT_ALLOCATION")
    elif policy == STANDARD_EXIT_POLICY_ID:
        if len(targets) < 2:
            failures.append("STANDARD_EXIT_TP2_MISSING")
        expected = [
            {"target_level": 1, "fraction": STANDARD_TP1_FRACTION},
            {"target_level": 2, "fraction": STANDARD_TP2_FRACTION},
        ]
        if not isinstance(allocations, list) or allocations != expected:
            failures.append("STANDARD_EXIT_ALLOCATION_INVALID")
        if exit_plan.get("runner_allowed") is not True:
            failures.append("STANDARD_RUNNER_NOT_ENABLED")
        if abs((_float(exit_plan.get("runner_fraction")) or 0.0) - STANDARD_RUNNER_FRACTION) > 1e-12:
            failures.append("STANDARD_RUNNER_FRACTION_INVALID")
        if int(exit_plan.get("runner_activation_after_target_level") or 0) != STANDARD_RUNNER_ACTIVATION_LEVEL:
            failures.append("STANDARD_RUNNER_ACTIVATION_INVALID")
        runner_exit_policy = str(exit_plan.get("runner_exit_policy_id") or "")
        if runner_exit_policy not in SUPPORTED_STANDARD_RUNNER_EXIT_POLICIES:
            failures.append("STANDARD_RUNNER_EXIT_POLICY_INVALID")
        if runner_exit_policy == STANDARD_RUNNER_EXIT_POLICY_ID:
            lane = str(plan.get("lane") or "").upper()
            expected_rule = RUNNER_LANE_DEFAULTS.get(lane)
            if expected_rule is None:
                failures.append("STANDARD_RUNNER_LANE_INVALID")
            else:
                if str(exit_plan.get("runner_structure_timeframe") or "") != expected_rule["structure_timeframe"]:
                    failures.append("STANDARD_RUNNER_STRUCTURE_TIMEFRAME_INVALID")
                if exit_plan.get("runner_higher_timeframe_guard") != expected_rule["higher_timeframe_guard"]:
                    failures.append("STANDARD_RUNNER_HTF_GUARD_INVALID")
                if int(exit_plan.get("runner_invalidation_floor_target_level") or 0) != 2:
                    failures.append("STANDARD_RUNNER_FLOOR_INVALID")
                if exit_plan.get("runner_invalidation_fresh_after_activation") is not True:
                    failures.append("STANDARD_RUNNER_FRESHNESS_GUARD_MISSING")
                if str(exit_plan.get("runner_invalidation_ratchet") or "") != "NON_DECREASING_LONG":
                    failures.append("STANDARD_RUNNER_RATCHET_INVALID")
                if str(exit_plan.get("runner_close_confirmation") or "") != "CLOSED_RUNNER_TIMEFRAME_BAR":
                    failures.append("STANDARD_RUNNER_CLOSE_CONFIRMATION_INVALID")
                if str(exit_plan.get("runner_max_hold_mode") or "") != expected_rule["max_hold_mode"]:
                    failures.append("STANDARD_RUNNER_MAX_HOLD_MODE_INVALID")
                if exit_plan.get("runner_max_hold_seconds") != expected_rule["max_hold_seconds"]:
                    failures.append("STANDARD_RUNNER_MAX_HOLD_INVALID")
                if str(exit_plan.get("runner_timezone") or "") != "Asia/Jakarta":
                    failures.append("STANDARD_RUNNER_TIMEZONE_INVALID")
        if exit_plan.get("break_even_auto_move_allowed") is not False:
            failures.append("STANDARD_BREAK_EVEN_AUTO_MOVE_FORBIDDEN")
    if exit_plan.get("trailing_allowed") is not False:
        failures.append("UNSUPPORTED_TRAILING_POLICY")
    if exit_plan.get("forbidden_auto_stop_widening") is not True:
        failures.append("STOP_WIDENING_GUARD_MISSING")

    # Recompute plan hash from immutable plan payload. This must exactly match
    # Phase-8's canonical hashing contract for admission.
    if plan and _sha256_json(plan) != plan_hash:
        failures.append("PLAN_HASH_MISMATCH")

    return not failures, sorted(set(failures))


def baseline_activation(feed: Mapping[str, Any], *, activated_at: datetime) -> dict[str, Any]:
    ok, failures = validate_ready_feed(feed)
    if not ok:
        raise ValueError("READY_FEED_INVALID:" + ",".join(failures))
    baseline = {}
    for row in feed.get("signals") or []:
        if not isinstance(row, Mapping):
            continue
        signal_id = str(row.get("signal_id") or "")
        plan_hash = str(row.get("plan_hash") or "")
        if signal_id and plan_hash:
            baseline[signal_id] = plan_hash
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "activated_at": activated_at.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "ready_owner": EXPECTED_READY_OWNER,
        "baseline_signal_count": len(baseline),
        "baseline_signals": baseline,
        "retroactive_admission": False,
    }


def post_activation_rows(
    feed: Mapping[str, Any],
    activation: Mapping[str, Any],
    *,
    already_admitted: set[str],
) -> list[dict[str, Any]]:
    activated_at = _parse_ts(activation.get("activated_at"))
    if activated_at is None:
        raise ValueError("ACTIVATION_TIMESTAMP_INVALID")
    baseline = activation.get("baseline_signals")
    baseline = baseline if isinstance(baseline, Mapping) else {}

    rows: list[dict[str, Any]] = []
    for raw in feed.get("signals") or []:
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        signal_id = str(row.get("signal_id") or "")
        ready_at = _parse_ts(row.get("ready_at"))
        if not signal_id or ready_at is None:
            continue
        if signal_id in baseline or signal_id in already_admitted:
            continue
        if ready_at <= activated_at:
            continue
        rows.append(row)
    rows.sort(key=lambda row: (str(row.get("ready_at") or ""), str(row.get("signal_id") or "")))
    return rows


def make_paper_signal(row: Mapping[str, Any], *, admitted_at: datetime) -> dict[str, Any]:
    ok, failures = validate_ready_row(row)
    if not ok:
        raise ValueError("CANONICAL_READY_ROW_INVALID:" + ",".join(failures))

    plan = deepcopy(dict(row["plan"]))
    admitted_iso = admitted_at.astimezone(UTC).isoformat().replace("+00:00", "Z")
    entry_plan = plan["entry_plan"]
    invalidation = plan["invalidation"]
    raw_targets = plan["targets"]
    targets = []
    first_hit: dict[str, Any] = {}
    for raw in raw_targets:
        target = dict(raw)
        level = int(target["level"])
        label = f"TP{level}"
        target["label"] = label
        targets.append(target)
        first_hit[label] = None

    signal = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "environment": "DEV_PAPER_ONLY",
        "decision_owner": EXPECTED_READY_OWNER,
        "signal_id": str(row["signal_id"]),
        "canonical_signal_id": str(row["signal_id"]),
        "plan_hash": str(row["plan_hash"]),
        "opportunity_id": row.get("opportunity_id"),
        "generation_id": row.get("generation_id"),
        "symbol": str(row["symbol"]).upper(),
        "side": str(row.get("side") or "LONG").upper(),
        "decision_at": str(row["ready_at"]),
        "ready_at": str(row["ready_at"]),
        "admitted_at": admitted_iso,
        "execution_eligible_at": admitted_iso,
        "execution_eligibility_policy": "FIRST_FORWARD_1M_OPEN_AT_OR_AFTER_PAPER_ADMISSION_V1",
        "strategy_id": plan.get("strategy"),
        "lane": plan.get("lane"),
        "profile_id": plan.get("profile"),
        "entry_policy_id": entry_plan.get("entry_policy_id"),
        "entry_reference": float(entry_plan["entry_reference"]),
        "invalid_below": float(invalidation["structural_price"]),
        "targets": targets,
        "targets_sha256": _sha256_json(targets),
        "target_count": len(targets),
        "first_hit_at": first_hit,
        "highest_tp_hit": 0,
        "fill_at": None,
        "fill_price": None,
        "paper_fill_model": None,
        "execution_rejected_at": None,
        "execution_rejected_price": None,
        "execution_rejection_reasons": [],
        "execution_geometry_at_fill": None,
        "mfe_pct": 0.0,
        "mae_pct": 0.0,
        "current_price": None,
        "current_move_pct": None,
        "invalid_at": None,
        "state": "READY",
        "observation_state": "READY",
        "position_state": "READY",
        "position_closed_at": None,
        "paper_position_management_policy": deepcopy(PAPER_POSITION_MANAGEMENT_POLICY),
        "pre_tp1_failure_exit_at": None,
        "pre_tp1_failure_exit_price": None,
        "pre_tp1_failure_exit_reason": None,
        "pre_tp1_failure_exit_checkpoint_minutes": None,
        "pre_tp1_failure_exit_elapsed_minutes": None,
        "pre_tp1_failure_exit_mfe_pct": None,
        "pre_tp1_failure_exit_mae_pct": None,
        "pre_tp1_failure_exit_current_move_pct": None,
        "pre_tp1_failure_exit_giveback_pct": None,
        "pre_tp1_failure_exit_mode": None,
        "pre_tp1_failure_exit_trigger_count": 0,
        "pre_tp1_failure_exit_trigger_signal_ids": [],
        "pre_tp1_failure_exit_same_symbol_trigger": False,
        "trigger_count": 0,
        "trigger_signal_ids": [],
        "last_trigger_at": None,
        "duplicate_owner_reconciliation_at": None,
        "duplicate_owner_reconciliation_reason": None,
        "duplicate_owner_signal_ids": [],
        "runner_management_policy_id": None,
        "runner_activated_at": None,
        "runner_invalidation_price": None,
        "runner_invalidation_previous_price": None,
        "runner_invalidation_source": None,
        "runner_invalidation_source_available_at": None,
        "runner_structure_timeframe": None,
        "runner_higher_timeframe_guard": None,
        "runner_structure_last_closed_at": None,
        "runner_max_hold_mode": None,
        "runner_max_hold_until": None,
        "runner_closed_at": None,
        "runner_exit_price": None,
        "runner_exit_reason": None,
        "runner_exit_source_timeframe": None,
        "observed_at": str(row["ready_at"]),
        "exit_profile": plan.get("exit_profile"),
        "exit_plan": deepcopy(plan.get("exit_plan") or {}),
        "market_context": deepcopy(plan.get("market_context") or {}),
        "source_provenance": deepcopy(plan.get("source_provenance") or {}),
        "sector_authority": deepcopy(plan.get("sector_authority") or {}),
        "canonical_plan": plan,
        "canonical_ready": True,
        "immutable_plan": True,
        "retroactive_admission": False,
        "execution_effect": "PAPER_ONLY",
        "live_order_change": False,
    }
    signal["paper_position_accounting"] = paper_position_accounting(signal)
    return signal


def _apply_pre_tp1_failure_policy(
    signal: Mapping[str, Any],
    bar: Mapping[str, Any],
) -> dict[str, Any]:
    """Close PAPER exposure on proven no-follow-through while preserving observation."""
    updated = dict(signal)
    policy = (
        updated.get("paper_position_management_policy")
        if isinstance(updated.get("paper_position_management_policy"), Mapping)
        else {}
    )
    if str(policy.get("policy_id") or "") != PAPER_POSITION_MANAGEMENT_POLICY_ID:
        return updated
    if updated.get("pre_tp1_failure_exit_at"):
        return updated
    if updated.get("invalid_at") or int(updated.get("highest_tp_hit") or 0) > 0:
        return updated
    if position_state(updated) != "OPEN":
        return updated

    fill_at = _parse_ts(updated.get("fill_at"))
    bar_at = _parse_ts(
        bar.get("open_time")
        or bar.get("timestamp")
        or bar.get("time")
        or bar.get("close_time")
        or updated.get("observed_at")
    )
    if fill_at is None or bar_at is None or bar_at < fill_at:
        return updated

    elapsed_minutes = (bar_at - fill_at).total_seconds() / 60.0
    mfe_pct = _float(updated.get("mfe_pct"))
    if mfe_pct is None:
        return updated

    current_move_pct = _float(updated.get("current_move_pct"))
    giveback_pct = (
        mfe_pct - current_move_pct
        if current_move_pct is not None
        else None
    )

    checkpoint_minutes: int | None = None
    threshold_pct: float | None = None
    exit_mode: str | None = None
    if 30.0 <= elapsed_minutes < 60.0 and mfe_pct < 0.30:
        checkpoint_minutes = 30
        threshold_pct = 0.30
        exit_mode = "NO_FOLLOW_THROUGH"
    elif elapsed_minutes >= 60.0 and mfe_pct < 1.00:
        checkpoint_minutes = 60
        threshold_pct = 1.00
        exit_mode = "NO_FOLLOW_THROUGH"
    elif (
        elapsed_minutes >= 180.0
        and 1.00 <= mfe_pct < 2.00
        and current_move_pct is not None
        and current_move_pct <= 0.50
        and giveback_pct is not None
        and giveback_pct >= 0.75
    ):
        checkpoint_minutes = 180
        threshold_pct = 2.00
        exit_mode = "STALL_AFTER_PROGRESS"

    if checkpoint_minutes is None or threshold_pct is None or exit_mode is None:
        return updated

    close_price = _float(bar.get("close"))
    if close_price is None:
        close_price = _float(updated.get("current_price"))
    trigger_ids = [
        str(value)
        for value in (updated.get("trigger_signal_ids") or [])
        if str(value or "")
    ]
    trigger_count = int(updated.get("trigger_count") or len(trigger_ids))
    reason = (
        f"PRE_TP1_STALL_AFTER_PROGRESS_{checkpoint_minutes}M"
        if exit_mode == "STALL_AFTER_PROGRESS"
        else f"PRE_TP1_NO_FOLLOW_THROUGH_{checkpoint_minutes}M"
    )

    updated["pre_tp1_failure_exit_at"] = bar_at.isoformat().replace("+00:00", "Z")
    updated["pre_tp1_failure_exit_price"] = close_price
    updated["pre_tp1_failure_exit_reason"] = reason
    updated["pre_tp1_failure_exit_checkpoint_minutes"] = checkpoint_minutes
    updated["pre_tp1_failure_exit_elapsed_minutes"] = round(elapsed_minutes, 6)
    updated["pre_tp1_failure_exit_mfe_pct"] = mfe_pct
    updated["pre_tp1_failure_exit_mae_pct"] = _float(updated.get("mae_pct"))
    updated["pre_tp1_failure_exit_current_move_pct"] = current_move_pct
    updated["pre_tp1_failure_exit_giveback_pct"] = giveback_pct
    updated["pre_tp1_failure_exit_mode"] = exit_mode
    updated["pre_tp1_failure_exit_trigger_count"] = trigger_count
    updated["pre_tp1_failure_exit_trigger_signal_ids"] = trigger_ids
    updated["pre_tp1_failure_exit_same_symbol_trigger"] = trigger_count > 0
    updated["pre_tp1_failure_exit_threshold_mfe_pct"] = threshold_pct
    updated["position_closed_at"] = updated["pre_tp1_failure_exit_at"]
    updated["position_state"] = "CLOSED_PRE_TP1_FAILURE"
    return updated


def _runner_rule(signal: Mapping[str, Any]) -> dict[str, Any] | None:
    exit_plan = signal.get("exit_plan") if isinstance(signal.get("exit_plan"), Mapping) else {}
    if str(exit_plan.get("exit_policy_id") or "") != STANDARD_EXIT_POLICY_ID:
        return None
    lane = str(signal.get("lane") or "").upper()
    default = RUNNER_LANE_DEFAULTS.get(lane)
    if default is None:
        return None

    policy_id = str(exit_plan.get("runner_exit_policy_id") or "")
    if policy_id == STANDARD_RUNNER_EXIT_POLICY_ID:
        return {
            "policy_id": STANDARD_RUNNER_EXIT_POLICY_ID,
            "structure_timeframe": str(exit_plan.get("runner_structure_timeframe") or default["structure_timeframe"]),
            "higher_timeframe_guard": exit_plan.get("runner_higher_timeframe_guard"),
            "max_hold_mode": str(exit_plan.get("runner_max_hold_mode") or default["max_hold_mode"]),
            "max_hold_seconds": exit_plan.get("runner_max_hold_seconds"),
        }
    if policy_id == LEGACY_STANDARD_RUNNER_EXIT_POLICY_ID:
        # Forward-only PAPER management upgrade. The immutable M21 plan/hash is
        # not rewritten; only post-TP2 execution management uses the V2 rule.
        return {
            "policy_id": STANDARD_RUNNER_EXIT_POLICY_ID,
            "structure_timeframe": default["structure_timeframe"],
            "higher_timeframe_guard": default["higher_timeframe_guard"],
            "max_hold_mode": default["max_hold_mode"],
            "max_hold_seconds": default["max_hold_seconds"],
        }
    return None


def _runner_deadline(*, activated_at: datetime, rule: Mapping[str, Any]) -> datetime:
    mode = str(rule.get("max_hold_mode") or "")
    if mode == "SAME_WIB_DAY":
        local = activated_at.astimezone(RUNNER_TIMEZONE)
        next_midnight = (local + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        return next_midnight.astimezone(UTC)
    seconds = int(rule.get("max_hold_seconds") or 0)
    if seconds <= 0:
        raise ValueError("RUNNER_MAX_HOLD_INVALID")
    return activated_at + timedelta(seconds=seconds)


def initialize_runner_management(signal: Mapping[str, Any]) -> dict[str, Any]:
    updated = deepcopy(dict(signal))
    rule = _runner_rule(updated)
    first_hit = updated.get("first_hit_at") if isinstance(updated.get("first_hit_at"), Mapping) else {}
    activated_at = _parse_ts(first_hit.get("TP2"))
    if rule is None or activated_at is None:
        return updated

    tp2 = _target_price(updated, 2)
    if tp2 is None or tp2 <= 0:
        raise ValueError("RUNNER_TP2_FLOOR_MISSING")

    existing = _float(updated.get("runner_invalidation_price"))
    floor = float(tp2)
    current = max(floor, existing or floor)
    deadline = _parse_ts(updated.get("runner_max_hold_until"))
    if deadline is None:
        deadline = _runner_deadline(activated_at=activated_at, rule=rule)

    updated["runner_management_policy_id"] = STANDARD_RUNNER_EXIT_POLICY_ID
    updated["runner_activated_at"] = activated_at.isoformat().replace("+00:00", "Z")
    updated["runner_invalidation_price"] = current
    updated["runner_invalidation_source"] = (
        updated.get("runner_invalidation_source") or "TP2_LOCK"
    )
    updated["runner_invalidation_source_available_at"] = (
        updated.get("runner_invalidation_source_available_at")
        or updated["runner_activated_at"]
    )
    updated["runner_structure_timeframe"] = rule["structure_timeframe"]
    updated["runner_higher_timeframe_guard"] = rule["higher_timeframe_guard"]
    updated["runner_max_hold_mode"] = rule["max_hold_mode"]
    updated["runner_max_hold_until"] = deadline.isoformat().replace("+00:00", "Z")
    return updated


def apply_runner_structure(
    signal: Mapping[str, Any],
    evidence: Mapping[str, Any],
) -> dict[str, Any]:
    updated = initialize_runner_management(signal)
    if position_state(updated) != "RUNNER_ACTIVE_20":
        return updated
    if updated.get("runner_closed_at"):
        return updated

    activated_at = _parse_ts(updated.get("runner_activated_at"))
    if activated_at is None:
        return updated
    expected_tf = str(updated.get("runner_structure_timeframe") or "")
    timeframe = str(evidence.get("timeframe") or "")
    if timeframe != expected_tf:
        return updated

    closed_at = _parse_ts(evidence.get("closed_bar_at"))
    latest_close = _float(evidence.get("close"))
    if closed_at is None or latest_close is None or closed_at <= activated_at:
        return updated

    tp2 = _target_price(updated, 2)
    if tp2 is None:
        return updated
    previous = _float(updated.get("runner_invalidation_price")) or float(tp2)
    candidate = float(tp2)
    source = "TP2_LOCK"
    source_available_at = updated.get("runner_activated_at")

    structural = _float(evidence.get("structural_invalid_long"))
    support_available_at = _parse_ts(evidence.get("support_available_at"))
    if (
        structural is not None
        and structural > candidate
        and support_available_at is not None
        and support_available_at > activated_at
    ):
        candidate = structural
        source = "FRESH_CONFIRMED_STRUCTURE"
        source_available_at = support_available_at.isoformat().replace("+00:00", "Z")

    ratcheted = max(previous, candidate)
    if ratcheted > previous + 1e-12:
        updated["runner_invalidation_previous_price"] = previous
        updated["runner_invalidation_price"] = ratcheted
        updated["runner_invalidation_source"] = source
        updated["runner_invalidation_source_available_at"] = source_available_at
    else:
        updated["runner_invalidation_price"] = previous

    updated["runner_structure_last_closed_at"] = closed_at.isoformat().replace("+00:00", "Z")

    if latest_close <= float(updated["runner_invalidation_price"]):
        updated["runner_closed_at"] = updated["runner_structure_last_closed_at"]
        updated["runner_exit_price"] = latest_close
        updated["runner_exit_reason"] = "RUNNER_STRUCTURAL_INVALIDATION"
        updated["runner_exit_source_timeframe"] = expected_tf
        updated["state"] = "RUNNER_CLOSED"
        updated["observation_state"] = "RUNNER_CLOSED"
        updated["position_state"] = "CLOSED_RUNNER"
        updated["position_closed_at"] = updated["runner_closed_at"]
        updated["paper_position_accounting"] = paper_position_accounting(updated)
        return updated

    guard = evidence.get("higher_timeframe_guard")
    expected_guard = str(updated.get("runner_higher_timeframe_guard") or "")
    if expected_guard and isinstance(guard, Mapping):
        guard_tf = str(guard.get("timeframe") or "")
        guard_at = _parse_ts(guard.get("closed_bar_at"))
        guard_close = _float(guard.get("close"))
        if (
            guard_tf == expected_guard
            and guard_at is not None
            and guard_at > activated_at
            and guard_close is not None
            and guard_close <= float(updated["runner_invalidation_price"])
        ):
            updated["runner_closed_at"] = guard_at.isoformat().replace("+00:00", "Z")
            updated["runner_exit_price"] = guard_close
            updated["runner_exit_reason"] = "RUNNER_HTF_GUARD_INVALIDATION"
            updated["runner_exit_source_timeframe"] = expected_guard
            updated["state"] = "RUNNER_CLOSED"
            updated["observation_state"] = "RUNNER_CLOSED"
            updated["position_state"] = "CLOSED_RUNNER"
            updated["position_closed_at"] = updated["runner_closed_at"]
            updated["paper_position_accounting"] = paper_position_accounting(updated)
    return updated


def _apply_runner_max_hold(
    signal: Mapping[str, Any],
    bar: Mapping[str, Any],
) -> dict[str, Any]:
    updated = initialize_runner_management(signal)
    if position_state(updated) != "RUNNER_ACTIVE_20" or updated.get("runner_closed_at"):
        return updated
    deadline = _parse_ts(updated.get("runner_max_hold_until"))
    bar_at = _parse_ts(
        bar.get("open_time") or bar.get("timestamp") or bar.get("time") or bar.get("close_time")
    )
    if deadline is None or bar_at is None or bar_at < deadline:
        return updated
    close = _float(bar.get("close")) or _float(updated.get("current_price"))
    if close is None:
        return updated
    updated["runner_closed_at"] = bar_at.isoformat().replace("+00:00", "Z")
    updated["runner_exit_price"] = close
    updated["runner_exit_reason"] = "RUNNER_MAX_HOLD_EXPIRED"
    updated["runner_exit_source_timeframe"] = "1m"
    updated["state"] = "RUNNER_CLOSED"
    updated["observation_state"] = "RUNNER_CLOSED"
    return updated


def apply_bar(signal: Mapping[str, Any], bar: Mapping[str, Any]) -> dict[str, Any]:
    before_plan_hash = str(signal.get("plan_hash") or "")
    before_targets_hash = str(signal.get("targets_sha256") or "")
    prior_fill_at = signal.get("fill_at")
    bar_at = _parse_ts(
        bar.get("open_time")
        or bar.get("timestamp")
        or bar.get("time")
        or bar.get("close_time")
    )
    execution_eligible_at = _parse_ts(
        signal.get("execution_eligible_at")
        or signal.get("admitted_at")
        or signal.get("decision_at")
    )
    if (
        prior_fill_at is None
        and execution_eligible_at is not None
        and bar_at is not None
        and bar_at < execution_eligible_at
    ):
        return deepcopy(dict(signal))

    if prior_fill_at is None:
        open_price = _float(bar.get("open"))
        geometry = evaluate_execution_geometry(
            execution_price=open_price,
            entry_reference=signal.get("entry_reference"),
            invalid_below=signal.get("invalid_below"),
            targets=signal.get("targets"),
        )
        if not geometry["passed"]:
            updated = deepcopy(dict(signal))
            rejected_at = (
                bar_at.isoformat().replace("+00:00", "Z")
                if bar_at is not None
                else str(signal.get("observed_at") or "")
            )
            updated["state"] = "EXECUTION_REJECTED"
            updated["observation_state"] = "EXECUTION_REJECTED"
            updated["execution_rejected_at"] = rejected_at
            updated["execution_rejected_price"] = open_price
            updated["execution_rejection_reasons"] = list(geometry["reasons"])
            updated["execution_geometry_at_fill"] = geometry
            updated["observed_at"] = rejected_at
            updated["position_state"] = "CLOSED_EXECUTION_REJECTED"
            updated["position_closed_at"] = rejected_at
            updated["schema_version"] = SCHEMA_VERSION
            if str(updated.get("plan_hash") or "") != before_plan_hash:
                raise RuntimeError("CANONICAL_PLAN_HASH_MUTATION_FORBIDDEN")
            if str(updated.get("targets_sha256") or "") != before_targets_hash:
                raise RuntimeError("TARGET_HASH_MUTATION_FORBIDDEN")
            if _sha256_json(updated.get("targets")) != before_targets_hash:
                raise RuntimeError("TARGET_MUTATION_FORBIDDEN")
            return updated

    working_signal = signal
    runner_was_active = (
        str((signal.get("exit_plan") or {}).get("exit_policy_id") or "")
        == STANDARD_EXIT_POLICY_ID
        and bool((signal.get("first_hit_at") or {}).get("TP2"))
        and _runner_rule(signal) is not None
    )
    if runner_was_active:
        working_signal = initialize_runner_management(signal)
        if str(working_signal.get("state") or "") == "TARGETS_REACHED":
            working_signal["state"] = "RUNNER_ACTIVE"
        # The immutable entry invalidation remains stored in invalid_below and
        # the M21 plan. It is not an active runner stop after TP2.
        working_signal = deepcopy(dict(working_signal))
        working_signal["invalid_below"] = -1.0
    prior_invalid_at = signal.get("invalid_at")
    updated = apply_1m_bar(working_signal, bar)
    if runner_was_active:
        updated["invalid_below"] = signal.get("invalid_below")
    raw_observation_state = str(updated.get("state") or "")
    if prior_fill_at is None and updated.get("fill_at") is not None:
        updated["paper_fill_model"] = "FIRST_FORWARD_1M_OPEN_AT_OR_AFTER_PAPER_ADMISSION"
        updated["execution_geometry_at_fill"] = evaluate_execution_geometry(
            execution_price=updated.get("fill_price"),
            entry_reference=updated.get("entry_reference"),
            invalid_below=updated.get("invalid_below"),
            targets=updated.get("targets"),
        )
    updated["schema_version"] = SCHEMA_VERSION
    updated["observation_state"] = raw_observation_state
    if (
        prior_invalid_at is None
        and updated.get("invalid_at") is not None
    ):
        close_price = _float(bar.get("close"))
        invalid_price = _float(updated.get("invalid_below"))
        candidates = [
            value for value in (close_price, invalid_price)
            if value is not None and value > 0
        ]
        if candidates:
            updated["invalidation_exit_price"] = min(candidates)
            updated["invalidation_exit_price_source"] = (
                "MIN_STRUCTURAL_INVALIDATION_AND_CLOSED_1M_CLOSE_CONSERVATIVE_V1"
            )
    updated = _apply_pre_tp1_failure_policy(updated, bar)
    if (
        str((updated.get("exit_plan") or {}).get("exit_policy_id") or "")
        == STANDARD_EXIT_POLICY_ID
        and (updated.get("first_hit_at") or {}).get("TP2")
        and economic_close_event(updated) is None
    ):
        updated = initialize_runner_management(updated)
        updated = _apply_runner_max_hold(updated, bar)
    close_event = economic_close_event(updated)
    if (
        close_event is None
        and str((updated.get("exit_plan") or {}).get("exit_policy_id") or "")
        == STANDARD_EXIT_POLICY_ID
        and (updated.get("first_hit_at") or {}).get("TP2")
    ):
        updated["state"] = "RUNNER_ACTIVE"
    derived_position_state = position_state(updated)
    updated["position_state"] = derived_position_state
    if close_event is not None:
        updated["position_closed_at"] = close_event["position_closed_at"]
    updated["paper_position_accounting"] = paper_position_accounting(updated)
    if str(updated.get("plan_hash") or "") != before_plan_hash:
        raise RuntimeError("CANONICAL_PLAN_HASH_MUTATION_FORBIDDEN")
    if str(updated.get("targets_sha256") or "") != before_targets_hash:
        raise RuntimeError("TARGET_HASH_MUTATION_FORBIDDEN")
    if _sha256_json(updated.get("targets")) != before_targets_hash:
        raise RuntimeError("TARGET_MUTATION_FORBIDDEN")
    return updated


def lifecycle_signature(signal: Mapping[str, Any]) -> tuple[Any, ...]:
    return (
        signal.get("state"),
        signal.get("fill_at"),
        int(signal.get("highest_tp_hit") or 0),
        signal.get("invalid_at"),
        position_state(signal),
        signal.get("position_closed_at"),
        signal.get("pre_tp1_failure_exit_at"),
        signal.get("pre_tp1_failure_exit_reason"),
        signal.get("pre_tp1_failure_exit_mode"),
        signal.get("duplicate_owner_reconciliation_at"),
        signal.get("execution_rejected_at"),
        tuple(signal.get("execution_rejection_reasons") or []),
        round(float((signal.get("paper_position_accounting") or {}).get("realized_fraction") or 0.0), 12),
        round(float((signal.get("paper_position_accounting") or {}).get("remaining_fraction") or 0.0), 12),
        bool((signal.get("paper_position_accounting") or {}).get("runner_active")),
        signal.get("runner_activated_at"),
        signal.get("runner_invalidation_price"),
        signal.get("runner_invalidation_previous_price"),
        signal.get("runner_invalidation_source"),
        signal.get("runner_structure_timeframe"),
        signal.get("runner_higher_timeframe_guard"),
        signal.get("runner_max_hold_until"),
        signal.get("runner_closed_at"),
        signal.get("runner_exit_price"),
        signal.get("runner_exit_reason"),
        signal.get("runner_exit_source_timeframe"),
    )


def _usdt_direction(market: Mapping[str, Any]) -> str:
    regime = str(market.get("macro_regime") or "").upper()
    if regime.endswith("_USDTD_FALLING"):
        return "FALLING"
    if regime.endswith("_USDTD_RISING"):
        return "RISING"
    usdt = market.get("usdt_d") if isinstance(market.get("usdt_d"), Mapping) else {}
    delta = _float(usdt.get("usdt_d_delta_1h_pct_points"))
    if delta is None:
        return "UNKNOWN"
    if delta > 0:
        return "RISING"
    if delta < 0:
        return "FALLING"
    return "STABLE"


def _rs_label(market: Mapping[str, Any]) -> str:
    rs = market.get("relative_strength") if isinstance(market.get("relative_strength"), Mapping) else {}
    state = str(rs.get("relative_strength_1h_state") or "").upper()
    if state in {"OUTPERFORMING", "STRONGER_THAN_BTC"}:
        return "STRONGER_THAN_BTC"
    if state in {"UNDERPERFORMING", "WEAKER_THAN_BTC"}:
        return "WEAKER_THAN_BTC"
    if state in {"INLINE", "INLINE_WITH_BTC"}:
        return "INLINE_WITH_BTC"
    value = _float(rs.get("coin_vs_btc_1h_pct_points"))
    if value is None:
        return "UNKNOWN"
    if value > 0:
        return "STRONGER_THAN_BTC"
    if value < 0:
        return "WEAKER_THAN_BTC"
    return "INLINE_WITH_BTC"


def decision_packet(signal: Mapping[str, Any]) -> dict[str, Any]:
    market = signal.get("market_context") if isinstance(signal.get("market_context"), Mapping) else {}
    btc = market.get("btc") if isinstance(market.get("btc"), Mapping) else {}
    targets = [deepcopy(dict(row)) for row in signal.get("targets") or [] if isinstance(row, Mapping)]
    return {
        "identity": {
            "signal_id": signal.get("signal_id"),
            "symbol": signal.get("symbol"),
            "decision_at": signal.get("decision_at"),
        },
        "state": {
            "strategy": signal.get("strategy_id") or "N/A",
            "lane": signal.get("lane") or "N/A",
            "profile": signal.get("profile_id") or "N/A",
            "major_mover_fast": deepcopy(
                dict(signal.get("major_mover_fast"))
                if isinstance(signal.get("major_mover_fast"), Mapping)
                else {}
            ),
            "fast_strength_first": deepcopy(
                dict(signal.get("fast_strength_first"))
                if isinstance(signal.get("fast_strength_first"), Mapping)
                else {}
            ),
        },
        "price": {
            "entry_reference": signal.get("entry_reference"),
            "fill_price": signal.get("fill_price"),
        },
        "risk": {
            "invalidation": signal.get("invalid_below"),
        },
        "market": {
            "availability": "AVAILABLE_CAUSAL_SOURCE_JOIN" if market.get("context_complete") is True else "UNAVAILABLE",
            "btc_regime": {"value": btc.get("btc_stress_state") or "UNKNOWN"},
            "usdt_d_regime": {"value": _usdt_direction(market)},
            "relative_strength": {"value": _rs_label(market)},
        },
        "targets": targets,
        "canonical": {
            "ready_owner": signal.get("decision_owner"),
            "plan_hash": signal.get("plan_hash"),
            "opportunity_id": signal.get("opportunity_id"),
            "generation_id": signal.get("generation_id"),
        },
    }


def update_packet(signal: Mapping[str, Any]) -> dict[str, Any]:
    target_hits = []
    first_hit = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    for target in signal.get("targets") or []:
        if not isinstance(target, Mapping):
            continue
        label = str(target.get("label") or f"TP{int(target.get('level') or 0)}")
        hit_at = first_hit.get(label)
        target_hits.append({
            "label": label,
            "hit": hit_at is not None,
            "hit_at": hit_at,
        })
    state = str(signal.get("state") or "")
    return {
        "monitoring": {
            "state": state,
            "fill_at": signal.get("fill_at"),
            "fill_price": signal.get("fill_price"),
            "highest_tp_hit": int(signal.get("highest_tp_hit") or 0),
            "invalidated": state == "INVALID",
            "invalid_at": signal.get("invalid_at"),
            "target_hits": target_hits,
            "mfe_pct": signal.get("mfe_pct"),
            "mae_pct": signal.get("mae_pct"),
            "current_price": signal.get("current_price"),
            "current_move_pct": signal.get("current_move_pct"),
            "position_state": position_state(signal),
            "position_closed_at": signal.get("position_closed_at"),
            "paper_position_accounting": deepcopy(
                dict(signal.get("paper_position_accounting"))
                if isinstance(signal.get("paper_position_accounting"), Mapping)
                else paper_position_accounting(signal)
            ),
            "observation_state": state,
            "trigger_count": int(signal.get("trigger_count") or 0),
            "paper_position_management_policy_id": (
                (signal.get("paper_position_management_policy") or {}).get("policy_id")
                if isinstance(signal.get("paper_position_management_policy"), Mapping)
                else None
            ),
            "pre_tp1_failure_exit_at": signal.get("pre_tp1_failure_exit_at"),
            "pre_tp1_failure_exit_price": signal.get("pre_tp1_failure_exit_price"),
            "pre_tp1_failure_exit_reason": signal.get("pre_tp1_failure_exit_reason"),
            "pre_tp1_failure_exit_checkpoint_minutes": signal.get(
                "pre_tp1_failure_exit_checkpoint_minutes"
            ),
            "pre_tp1_failure_exit_elapsed_minutes": signal.get(
                "pre_tp1_failure_exit_elapsed_minutes"
            ),
            "pre_tp1_failure_exit_mfe_pct": signal.get("pre_tp1_failure_exit_mfe_pct"),
            "pre_tp1_failure_exit_mae_pct": signal.get("pre_tp1_failure_exit_mae_pct"),
            "pre_tp1_failure_exit_current_move_pct": signal.get(
                "pre_tp1_failure_exit_current_move_pct"
            ),
            "pre_tp1_failure_exit_giveback_pct": signal.get(
                "pre_tp1_failure_exit_giveback_pct"
            ),
            "pre_tp1_failure_exit_mode": signal.get("pre_tp1_failure_exit_mode"),
            "duplicate_owner_reconciliation_at": signal.get(
                "duplicate_owner_reconciliation_at"
            ),
            "duplicate_owner_reconciliation_reason": signal.get(
                "duplicate_owner_reconciliation_reason"
            ),
            "duplicate_owner_signal_ids": list(
                signal.get("duplicate_owner_signal_ids") or []
            ),
            "execution_rejected_at": signal.get("execution_rejected_at"),
            "execution_rejected_price": signal.get("execution_rejected_price"),
            "execution_rejection_reasons": list(
                signal.get("execution_rejection_reasons") or []
            ),
            "execution_geometry_at_fill": deepcopy(
                dict(signal.get("execution_geometry_at_fill"))
                if isinstance(signal.get("execution_geometry_at_fill"), Mapping)
                else {}
            ),
            "pre_tp1_failure_exit_trigger_count": int(
                signal.get("pre_tp1_failure_exit_trigger_count") or 0
            ),
            "pre_tp1_failure_exit_trigger_signal_ids": list(
                signal.get("pre_tp1_failure_exit_trigger_signal_ids") or []
            ),
            "pre_tp1_failure_exit_same_symbol_trigger": bool(
                signal.get("pre_tp1_failure_exit_same_symbol_trigger")
            ),
        }
    }
