from __future__ import annotations

"""Research-only Spot V4 strategy-matrix classifier.

The classifier consumes only point-in-time Early Entry and Macro Context
features.  It does not create entries, stops, targets, READY states, Telegram
messages, or orders.  Outcome fields are deliberately absent from the policy
API so forward outcomes cannot influence eligibility.
"""

from dataclasses import dataclass
import math
from typing import Any, Mapping


MODEL = "SPOT_V4_STRATEGY_MATRIX_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
POLICY_BASIS = "BUY_ALL_FORWARD_EVIDENCE_HYPOTHESIS_V1"

LANES = ("FAST", "MEDIUM", "SWING")

MATRIX_CELLS = (
    "FAST_BREAKOUT",
    "FAST_PULLBACK",
    "FAST_MOMENTUM",
    "FAST_REVERSAL_EXHAUSTION",
    "MEDIUM_BREAKOUT",
    "MEDIUM_PULLBACK",
    "MEDIUM_MOMENTUM",
    "MEDIUM_TREND_FOLLOWING",
    "MEDIUM_REVERSAL_EXHAUSTION",
    "SWING_BREAKOUT",
    "SWING_PULLBACK",
    "SWING_MOMENTUM",
    "SWING_TREND_FOLLOWING",
    "SWING_REVERSAL_RECLAIM",
)

UNDER_SPECIFIED_CELLS = {
    "FAST_REVERSAL_EXHAUSTION": (
        "explicit_exhaustion_or_reversal_event",
        "reclaim_or_choch_confirmation",
    ),
    "MEDIUM_REVERSAL_EXHAUSTION": (
        "explicit_exhaustion_or_reversal_event",
        "medium_tf_reclaim_or_choch_confirmation",
    ),
    "SWING_REVERSAL_RECLAIM": (
        "swing_reclaim_level",
        "higher_tf_reversal_confirmation",
    ),
}


@dataclass(frozen=True)
class Rule:
    key: str
    op: str
    value: Any


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def extract_facts(
    early_registration: Mapping[str, Any],
    macro_registration: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Freeze the causal facts available at detection time."""

    features = early_registration.get("features_at_detection")
    features = features if isinstance(features, Mapping) else {}

    macro = macro_registration if isinstance(macro_registration, Mapping) else {}
    rs = macro.get("relative_strength")
    rs = rs if isinstance(rs, Mapping) else {}
    btc = macro.get("btc")
    btc = btc if isinstance(btc, Mapping) else {}
    usdt_d = macro.get("usdt_d")
    usdt_d = usdt_d if isinstance(usdt_d, Mapping) else {}

    return {
        "detection_id": early_registration.get("detection_id"),
        "symbol": str(early_registration.get("symbol") or "").upper(),
        "detection_at": early_registration.get("detection_executable_fill_at"),
        "observer_detection_age_min": _float(
            early_registration.get("observer_detection_age_min")
        ),
        "fill_move_pct": _float(
            early_registration.get("detection_fill_move_from_checkpoint_pct")
        ),
        "ema5_hold": _int(features.get("ema13_hold_5m_closed")),
        "ema15_hold": _int(features.get("ema13_hold_15m_closed")),
        "higher_low_5m": features.get("higher_low_5m_proxy"),
        "above_ema13_5m": features.get("latest_closed_5m_above_ema13"),
        "dist_ema13_5m_pct": _float(features.get("cp_dist_ema13_5m_pct")),
        "vs_prev1h_high_pct": _float(features.get("cp_vs_prev1h_high_pct")),
        "vs_prev4h_high_pct": _float(features.get("cp_vs_prev4h_high_pct")),
        "macro_available": bool(macro),
        "macro_regime": macro.get("macro_regime"),
        "btc_stress_state": btc.get("btc_stress_state"),
        "coin_ret_15m_pct": _float(rs.get("coin_ret_15m_pct")),
        "coin_ret_1h_pct": _float(rs.get("coin_ret_1h_pct")),
        "coin_ret_4h_pct": _float(rs.get("coin_ret_4h_pct")),
        "rs_15m_vs_btc_pp": _float(rs.get("coin_vs_btc_15m_pct_points")),
        "rs_1h_vs_btc_pp": _float(rs.get("coin_vs_btc_1h_pct_points")),
        "rs_4h_vs_btc_pp": _float(rs.get("coin_vs_btc_4h_pct_points")),
        "usdt_d_delta_1h_pp": _float(usdt_d.get("usdt_d_delta_1h_pct_points")),
        "usdt_d_delta_4h_pp": _float(usdt_d.get("usdt_d_delta_4h_pct_points")),
    }


CELL_RULES: dict[str, tuple[Rule, ...]] = {
    # FAST deliberately does not require long EMA15 persistence.  BUY_ALL
    # produced major movers with very short 15m holds, so FAST focuses on
    # fresh pressure and relative strength instead of continuation maturity.
    "FAST_BREAKOUT": (
        Rule("above_ema13_5m", "is", True),
        Rule("vs_prev1h_high_pct", ">=", -1.5),
        Rule("rs_1h_vs_btc_pp", ">=", 2.0),
    ),
    "FAST_PULLBACK": (
        Rule("above_ema13_5m", "is", True),
        Rule("ema5_hold", ">=", 4),
        Rule("dist_ema13_5m_pct", "between", (-2.0, 0.75)),
        Rule("rs_1h_vs_btc_pp", ">=", 1.0),
    ),
    "FAST_MOMENTUM": (
        Rule("above_ema13_5m", "is", True),
        Rule("rs_1h_vs_btc_pp", ">=", 3.0),
        Rule("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "MEDIUM_BREAKOUT": (
        Rule("above_ema13_5m", "is", True),
        Rule("ema15_hold", ">=", 4),
        Rule("vs_prev4h_high_pct", ">=", -2.0),
        Rule("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "MEDIUM_PULLBACK": (
        Rule("above_ema13_5m", "is", True),
        Rule("ema15_hold", ">=", 4),
        Rule("dist_ema13_5m_pct", "between", (-2.5, 0.75)),
        Rule("rs_4h_vs_btc_pp", ">=", 2.0),
    ),
    "MEDIUM_MOMENTUM": (
        Rule("rs_1h_vs_btc_pp", ">=", 2.0),
        Rule("rs_4h_vs_btc_pp", ">=", 3.0),
        Rule("coin_ret_1h_pct", ">", 0.0),
    ),
    "MEDIUM_TREND_FOLLOWING": (
        Rule("above_ema13_5m", "is", True),
        Rule("ema15_hold", ">=", 8),
        Rule("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "SWING_BREAKOUT": (
        Rule("above_ema13_5m", "is", True),
        Rule("ema15_hold", ">=", 8),
        Rule("vs_prev4h_high_pct", ">=", -3.0),
        Rule("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "SWING_PULLBACK": (
        Rule("above_ema13_5m", "is", True),
        Rule("ema15_hold", ">=", 8),
        Rule("dist_ema13_5m_pct", "between", (-3.0, 1.0)),
        Rule("rs_4h_vs_btc_pp", ">=", 3.0),
    ),
    "SWING_MOMENTUM": (
        Rule("ema15_hold", ">=", 4),
        Rule("rs_4h_vs_btc_pp", ">=", 4.0),
        Rule("coin_ret_4h_pct", ">", 0.0),
    ),
    "SWING_TREND_FOLLOWING": (
        Rule("above_ema13_5m", "is", True),
        Rule("ema15_hold", ">=", 10),
        Rule("rs_4h_vs_btc_pp", ">=", 3.0),
        Rule("coin_ret_4h_pct", ">", 0.0),
    ),
}


def _rule_passes(rule: Rule, facts: Mapping[str, Any]) -> tuple[bool, str | None]:
    actual = facts.get(rule.key)
    if actual is None:
        return False, f"MISSING:{rule.key}"

    if rule.op == "is":
        passed = actual is rule.value
    elif rule.op == ">=":
        passed = float(actual) >= float(rule.value)
    elif rule.op == ">":
        passed = float(actual) > float(rule.value)
    elif rule.op == "<=":
        passed = float(actual) <= float(rule.value)
    elif rule.op == "between":
        low, high = rule.value
        passed = float(low) <= float(actual) <= float(high)
    else:
        raise ValueError(f"RULE_OPERATOR_UNSUPPORTED:{rule.op}")

    return passed, None if passed else f"FAIL:{rule.key}:{rule.op}:{rule.value}"


def evaluate_cell(cell: str, facts: Mapping[str, Any]) -> dict[str, Any]:
    cell = str(cell).upper()
    if cell not in MATRIX_CELLS:
        raise ValueError(f"MATRIX_CELL_UNKNOWN:{cell}")

    if cell in UNDER_SPECIFIED_CELLS:
        return {
            "cell": cell,
            "state": "EVIDENCE_MISSING",
            "matched": False,
            "reasons": [f"MISSING:{name}" for name in UNDER_SPECIFIED_CELLS[cell]],
            "policy_basis": POLICY_BASIS,
        }

    rules = CELL_RULES[cell]
    reasons: list[str] = []
    for rule in rules:
        passed, reason = _rule_passes(rule, facts)
        if not passed and reason:
            reasons.append(reason)

    matched = not reasons
    overlays: list[str] = []
    if facts.get("macro_regime") == "BTC_NEUTRAL_USDTD_FALLING":
        overlays.append("MACRO_FAVORABLE_USDTD_FALLING")
    if (_float(facts.get("rs_4h_vs_btc_pp")) or -999.0) >= 3.0:
        overlays.append("RS4H_STRONG")
    if (_int(facts.get("ema15_hold")) or 0) >= 8:
        overlays.append("EMA15_PERSISTENT")
    if facts.get("higher_low_5m") is True:
        overlays.append("HIGHER_LOW_SUPPORTIVE_ONLY")

    return {
        "cell": cell,
        "state": "MATCH" if matched else "NO_MATCH",
        "matched": matched,
        "reasons": reasons,
        "overlays": overlays,
        "policy_basis": POLICY_BASIS,
    }


def evaluate_matrix(facts: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {cell: evaluate_cell(cell, facts) for cell in MATRIX_CELLS}


def matrix_contract() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "policy_basis": POLICY_BASIS,
        "lanes": {
            "FAST": [
                "BREAKOUT",
                "PULLBACK",
                "MOMENTUM",
                "REVERSAL_EXHAUSTION",
            ],
            "MEDIUM": [
                "BREAKOUT",
                "PULLBACK",
                "MOMENTUM",
                "TREND_FOLLOWING",
                "REVERSAL_EXHAUSTION",
            ],
            "SWING": [
                "BREAKOUT",
                "PULLBACK",
                "MOMENTUM",
                "TREND_FOLLOWING",
                "REVERSAL_RECLAIM",
            ],
        },
        "under_specified_cells": dict(UNDER_SPECIFIED_CELLS),
        "outcome_used_for_selection": False,
        "ready_mutation": False,
        "strategy_mutation": False,
        "live_order_change": False,
    }
