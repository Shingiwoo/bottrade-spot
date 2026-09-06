from __future__ import annotations

"""Research-only noise overlay for Spot V4 Rise Profile V3.1.

The overlay exists to refine noise around an already-valid PROD READY signal.
It is deliberately not an execution gate:

- PROD READY remains authoritative.
- Existing V3 profiles remain unchanged and reproducible.
- BTC-relative strength is context/ranking evidence only; it cannot veto READY.
- A V3 NO_EDGE row becomes a noise candidate only when independent absolute
  weakness evidence is present.
- Even a high-noise candidate remains shadow-only until forward evidence
  explicitly promotes a future policy.

No outcome, MFE, MAE, settlement, or future-bar field is consumed here.
"""

import math
from typing import Any, Mapping

from screener_v33.spot_v4.rise_profile_shadow_v3 import classify_decision_profile_v3

MODEL = "SPOT_V4_RISE_PROFILE_NOISE_OVERLAY_V31"
SCHEMA_VERSION = "3.1.0"
EXECUTION_EFFECT = "NONE"
POLICY_BASIS = "PROD_READY_AUTHORITY_PLUS_V3_CONTEXT_WITH_INDEPENDENT_NEGATIVE_CONFIRMATION_V31"
PROMOTION_STATUS = "QUARANTINE_FROM_HARD_GATE"
RS_ROLE = "CONTEXT_ONLY"

# Historical paired-research seed only. These are intentionally narrow and
# must not be treated as canonical thresholds without forward validation.
WEAK_RET1H_MAX_PCT = 0.5
WEAK_EMA5_HOLD_EXCLUSIVE = 4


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


def _overlay_payload(
    base: Mapping[str, Any],
    *,
    state: str,
    noise_candidate: bool,
    reasons: list[str],
    evidence_complete: bool,
    prod_ready: bool,
) -> dict[str, Any]:
    result = dict(base)
    result.update(
        {
            "noise_overlay_model": MODEL,
            "noise_overlay_schema_version": SCHEMA_VERSION,
            "noise_overlay_policy_basis": POLICY_BASIS,
            "noise_overlay_state": state,
            "noise_candidate": bool(noise_candidate),
            "noise_reasons": sorted(set(reasons)),
            "noise_evidence_complete": bool(evidence_complete),
            "prod_ready_authority": bool(prod_ready),
            "rs_role": RS_ROLE,
            "hard_reject": False,
            "promotion_status": PROMOTION_STATUS,
            "execution_effect": EXECUTION_EFFECT,
            "selection_uses_outcome": False,
            "outcome_feedback": "FORBIDDEN",
        }
    )
    return result


def classify_decision_profile_v31(
    facts: Mapping[str, Any],
    *,
    prod_ready: bool = True,
) -> dict[str, Any]:
    """Apply a fail-open noise overlay on top of immutable V3 classification.

    A high-noise candidate requires all of the following:
      1. V3 still reports NO_EDGE_UNCLASSIFIED;
      2. absolute 1H return is weak (<= 0.5%); and
      3. 5m EMA13 persistence is weak (< 4 closed bars).

    Relative strength is deliberately excluded from the veto condition. It is
    preserved in the upstream facts/profile for context and ranking only.

    The function never returns ``hard_reject=True``. A future hard gate would
    require a separately versioned policy after forward/out-of-sample evidence.
    """

    base = classify_decision_profile_v3(facts)
    primary = str(base.get("primary_profile") or "NO_EDGE_UNCLASSIFIED")

    if primary == "DATA_INCOMPLETE":
        return _overlay_payload(
            base,
            state="INSUFFICIENT_EVIDENCE",
            noise_candidate=False,
            reasons=["BASE_V3_DATA_INCOMPLETE", "FAIL_OPEN_KEEP_PROD_READY"],
            evidence_complete=False,
            prod_ready=prod_ready,
        )

    if primary != "NO_EDGE_UNCLASSIFIED":
        return _overlay_payload(
            base,
            state="KEEP",
            noise_candidate=False,
            reasons=["BASE_V3_PROFILE_PRESENT"],
            evidence_complete=True,
            prod_ready=prod_ready,
        )

    ret1 = _float(facts.get("coin_ret_1h_pct"))
    ema5 = _int(facts.get("ema5_hold"))
    evidence_complete = ret1 is not None and ema5 is not None

    if not evidence_complete:
        return _overlay_payload(
            base,
            state="NOISE_WATCH",
            noise_candidate=False,
            reasons=["V3_NO_EDGE", "NEGATIVE_CONFIRMATION_INCOMPLETE", "FAIL_OPEN_KEEP_PROD_READY"],
            evidence_complete=False,
            prod_ready=prod_ready,
        )

    weak_ret1 = ret1 <= WEAK_RET1H_MAX_PCT
    weak_ema5 = ema5 < WEAK_EMA5_HOLD_EXCLUSIVE

    if weak_ret1 and weak_ema5:
        return _overlay_payload(
            base,
            state="NOISE_HIGH_CANDIDATE",
            noise_candidate=True,
            reasons=[
                "V3_NO_EDGE",
                f"ABS_RET1H_LE_{WEAK_RET1H_MAX_PCT:g}PCT",
                f"EMA5_HOLD_LT_{WEAK_EMA5_HOLD_EXCLUSIVE}",
                "INDEPENDENT_NEGATIVE_CONFIRMATION_PAIR",
                "SHADOW_ONLY_NOT_EXECUTION_VETO",
            ],
            evidence_complete=True,
            prod_ready=prod_ready,
        )

    reasons = ["V3_NO_EDGE", "NEGATIVE_CONFIRMATION_NOT_CONCLUSIVE", "FAIL_OPEN_KEEP_PROD_READY"]
    if not weak_ret1:
        reasons.append("ABS_RET1H_NOT_WEAK")
    if not weak_ema5:
        reasons.append("EMA5_PERSISTENCE_NOT_WEAK")
    return _overlay_payload(
        base,
        state="NOISE_WATCH",
        noise_candidate=False,
        reasons=reasons,
        evidence_complete=True,
        prod_ready=prod_ready,
    )


def noise_overlay_contract_v31() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "policy_basis": POLICY_BASIS,
        "promotion_status": PROMOTION_STATUS,
        "prod_ready_authority": True,
        "base_v3_mutation": False,
        "base_v3_profile_preserved": True,
        "rs_role": RS_ROLE,
        "relative_strength_can_hard_veto": False,
        "candidate_scope": "BASE_V3_NO_EDGE_ONLY",
        "candidate_rule": {
            "coin_ret_1h_pct_lte": WEAK_RET1H_MAX_PCT,
            "ema5_hold_lt": WEAK_EMA5_HOLD_EXCLUSIVE,
            "logic": "AND",
            "status": "HISTORICAL_RESEARCH_SEED_FORWARD_VALIDATION_REQUIRED",
        },
        "noise_candidate_is_hard_reject": False,
        "fail_open_on_incomplete_evidence": True,
        "profile_assignment_uses_outcome": False,
        "outcome_feedback": "FORBIDDEN",
        "historical_backfill_for_promotion": False,
        "forward_validation_required": True,
        "ready_mutation": False,
        "strategy_mutation": False,
        "paper_mutation": False,
        "executor_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }


__all__ = [
    "EXECUTION_EFFECT",
    "MODEL",
    "POLICY_BASIS",
    "PROMOTION_STATUS",
    "RS_ROLE",
    "SCHEMA_VERSION",
    "WEAK_EMA5_HOLD_EXCLUSIVE",
    "WEAK_RET1H_MAX_PCT",
    "classify_decision_profile_v31",
    "noise_overlay_contract_v31",
]
