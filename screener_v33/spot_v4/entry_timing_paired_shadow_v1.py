from __future__ import annotations

"""Causal paired shadow for Spot V4 entry timing research.

This module compares the factual production entry timing with a strictly
point-in-time alternative that treats 15m structure as the owner and 5m
structure/trigger as execution refinement. It never mutates strategy, READY,
paper execution, Telegram, or live orders.

The module does not detect CHoCH/BOS. It consumes
SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1 output so structural evidence
cannot be reconstructed with future candles.
"""

from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

MODEL = "SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
PRODUCTION_MUTATION = False
STRATEGY_MUTATION = False
READY_MUTATION = False
PAPER_EXECUTION_MUTATION = False
TELEGRAM_MUTATION = False
LIVE_ORDER_CHANGE = False
SELECTION_USES_OUTCOME = False

ELIGIBLE_LANES = frozenset({"FAST", "MEDIUM"})
BASELINE_CONTRACT = "FACTUAL_PRODUCTION_ENTRY"
ALTERNATIVE_CONTRACT = "15M_STRUCTURE_OWNER__5M_EXECUTION_REFINEMENT__1H_CONTEXT_NON_BLOCKING"


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp is not None else None


def _float(value: Any) -> float | None:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _event_at_or_before(event: Any, cutoff: datetime) -> dict[str, Any] | None:
    if not isinstance(event, Mapping):
        return None
    at = _ts(event.get("event_at"))
    if at is None or at > cutoff:
        return None
    return deepcopy(dict(event))


def _channel(provenance: Mapping[str, Any], timeframe: str) -> dict[str, Any] | None:
    tf = str(timeframe).lower()
    for raw in provenance.get("channels") or []:
        if not isinstance(raw, Mapping):
            continue
        if str(raw.get("timeframe") or "").lower() == tf:
            return deepcopy(dict(raw))
    return None


def _fifteen_minute_structure(
    provenance: Mapping[str, Any], cutoff: datetime
) -> tuple[dict[str, Any] | None, list[str]]:
    reasons: list[str] = []
    channel = _channel(provenance, "15m")
    if channel is None:
        return None, ["MISSING_15M_STRUCTURE_CHANNEL"]

    choch = _event_at_or_before(channel.get("bullish_choch"), cutoff)
    bos = _event_at_or_before(channel.get("bullish_bos_after_choch"), cutoff)
    if choch is None:
        reasons.append("MISSING_CAUSAL_15M_CHOCH")
    if bos is None:
        reasons.append("MISSING_CAUSAL_15M_BOS")
    if reasons:
        return None, reasons

    choch_at = _ts(choch.get("event_at"))
    bos_at = _ts(bos.get("event_at"))
    if choch_at is None or bos_at is None or bos_at <= choch_at:
        return None, ["INVALID_15M_CHOCH_BOS_ORDER"]

    return {
        "owner_tf": "15m",
        "structure_type": "BULLISH_CHOCH_THEN_BOS",
        "choch": choch,
        "bos": bos,
        "structure_valid_at": _iso(bos_at),
        "structure_price": bos.get("price"),
    }, []


def _five_minute_refinement(
    provenance: Mapping[str, Any],
    *,
    structure_at: datetime,
    cutoff: datetime,
    factual_trigger_at: Any = None,
    factual_trigger_price: Any = None,
) -> tuple[dict[str, Any] | None, list[str]]:
    """Pick causal 5m refinement at/after 15m structure.

    Preference is already-owned 5m structural evidence. If it precedes the
    15m structure, an explicitly supplied factual 5m production trigger may
    serve as refinement. No timestamp is inferred.
    """
    channel = _channel(provenance, "5m")
    candidates: list[dict[str, Any]] = []
    if channel is not None:
        for key in ("bullish_choch", "bullish_bos_after_choch"):
            event = _event_at_or_before(channel.get(key), cutoff)
            if event is None:
                continue
            at = _ts(event.get("event_at"))
            if at is not None and at >= structure_at:
                candidates.append(
                    {
                        "source": "STRUCTURE_PROVENANCE_5M",
                        "event_kind": str(event.get("kind") or key).upper(),
                        "event_at": _iso(at),
                        "price": event.get("price"),
                        "event_id": event.get("event_id"),
                    }
                )

    trigger_at = _ts(factual_trigger_at)
    if trigger_at is not None and structure_at <= trigger_at <= cutoff:
        candidates.append(
            {
                "source": "FACTUAL_PRODUCTION_5M_TRIGGER",
                "event_kind": str(provenance.get("entry_trigger_type") or "5M_TRIGGER"),
                "event_at": _iso(trigger_at),
                "price": factual_trigger_price,
                "event_id": None,
            }
        )

    if not candidates:
        return None, ["MISSING_CAUSAL_5M_REFINEMENT_AFTER_15M_STRUCTURE"]
    return min(candidates, key=lambda row: _ts(row.get("event_at")) or cutoff), []


def _pct_improvement(baseline_price: Any, alternative_price: Any) -> float | None:
    base = _float(baseline_price)
    alt = _float(alternative_price)
    if base is None or alt is None:
        return None
    return ((base - alt) / base) * 100.0


def build_entry_timing_pair(
    *,
    lane: str,
    decision_at: Any,
    structure_provenance: Mapping[str, Any],
    factual_entry_at: Any = None,
    factual_entry_price: Any = None,
    factual_trigger_at: Any = None,
    factual_trigger_price: Any = None,
    factual_secondary_at: Any = None,
    factual_secondary_price: Any = None,
    factual_ready_at: Any = None,
    factual_fill_at: Any = None,
    factual_fill_price: Any = None,
    context_1h: Mapping[str, Any] | None = None,
    identity: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one immutable factual-vs-alternative timing observation."""
    decision = _ts(decision_at)
    if decision is None:
        raise ValueError("DECISION_TIMESTAMP_INVALID")

    lane_norm = str(lane or "").upper()
    provenance = deepcopy(dict(structure_provenance or {}))
    identity_copy = deepcopy(dict(identity or {}))
    context_copy = deepcopy(dict(context_1h or {}))

    errors: list[str] = []
    if provenance.get("model") != "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1":
        errors.append("UNSUPPORTED_STRUCTURE_PROVENANCE_MODEL")

    prov_decision = _ts(provenance.get("decision_at"))
    if prov_decision is None:
        errors.append("PROVENANCE_DECISION_TIMESTAMP_INVALID")
    elif prov_decision > decision:
        errors.append("PROVENANCE_AFTER_PAIR_DECISION")

    eligible = lane_norm in ELIGIBLE_LANES
    exclusion_reason = None if eligible else "LANE_OUT_OF_SCOPE"

    factual = {
        "contract": BASELINE_CONTRACT,
        "entry_trigger_tf": provenance.get("entry_trigger_tf"),
        "entry_trigger_type": provenance.get("entry_trigger_type"),
        "trigger_at": _iso(factual_trigger_at),
        "trigger_price": factual_trigger_price,
        "secondary_configured_tf": provenance.get("secondary_configured_tf"),
        "secondary_confirmation_tf": provenance.get("secondary_confirmation_tf"),
        "secondary_confirmation_type": provenance.get("secondary_confirmation_type"),
        "secondary_at": _iso(factual_secondary_at or provenance.get("secondary_confirmation_at")),
        "secondary_price": factual_secondary_price if factual_secondary_price is not None else provenance.get("secondary_confirmation_price"),
        "entry_at": _iso(factual_entry_at),
        "entry_price": factual_entry_price,
        "ready_at": _iso(factual_ready_at),
        "fill_at": _iso(factual_fill_at),
        "fill_price": factual_fill_price,
    }

    alternative: dict[str, Any] = {
        "contract": ALTERNATIVE_CONTRACT,
        "eligible": eligible,
        "state": "OUT_OF_SCOPE" if not eligible else "EVIDENCE_MISSING",
        "15m_structure": None,
        "5m_refinement": None,
        "context_1h": {"blocking": False, "observed": bool(context_copy), "payload": context_copy},
        "candidate_entry_at": None,
        "candidate_entry_price": None,
        "candidate_entry_source": None,
        "reasons": [],
    }

    if eligible and not errors:
        structure, reasons = _fifteen_minute_structure(provenance, decision)
        alternative["15m_structure"] = structure
        alternative["reasons"].extend(reasons)
        if structure is not None:
            structure_at = _ts(structure.get("structure_valid_at"))
            assert structure_at is not None
            refinement, reasons = _five_minute_refinement(
                provenance,
                structure_at=structure_at,
                cutoff=decision,
                factual_trigger_at=factual_trigger_at,
                factual_trigger_price=factual_trigger_price,
            )
            alternative["5m_refinement"] = refinement
            alternative["reasons"].extend(reasons)
            if refinement is not None:
                alt_at = _ts(refinement.get("event_at"))
                if alt_at is not None:
                    alternative["candidate_entry_at"] = _iso(alt_at)
                    alternative["candidate_entry_price"] = refinement.get("price")
                    alternative["candidate_entry_source"] = refinement.get("source")
                    alternative["state"] = "ENTRY_WINDOW_OPEN"
    elif eligible:
        alternative["reasons"].extend(errors)

    baseline_compare_price = factual_fill_price if factual_fill_price is not None else factual_entry_price if factual_entry_price is not None else factual_secondary_price
    alt_price = alternative.get("candidate_entry_price")
    improvement = _pct_improvement(baseline_compare_price, alt_price)

    baseline_compare_at = _ts(
        factual_fill_at or factual_entry_at or factual_secondary_at or provenance.get("secondary_confirmation_at") or decision
    )
    alt_at = _ts(alternative.get("candidate_entry_at"))
    lead_seconds = (baseline_compare_at - alt_at).total_seconds() if baseline_compare_at is not None and alt_at is not None else None

    output = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "production_mutation": PRODUCTION_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "ready_mutation": READY_MUTATION,
        "paper_execution_mutation": PAPER_EXECUTION_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "selection_uses_outcome": SELECTION_USES_OUTCOME,
        "decision_at": _iso(decision),
        "identity": identity_copy,
        "lane": lane_norm,
        "eligible_lanes": sorted(ELIGIBLE_LANES),
        "eligible": eligible,
        "exclusion_reason": exclusion_reason,
        "provenance_sha256": provenance.get("provenance_sha256"),
        "factual": factual,
        "alternative": alternative,
        "comparison": {
            "baseline_compare_price": baseline_compare_price,
            "alternative_candidate_price": alt_price,
            "entry_improvement_pct_long": improvement,
            "baseline_compare_at": _iso(baseline_compare_at),
            "alternative_candidate_at": _iso(alt_at),
            "timing_lead_seconds": lead_seconds,
            "alternative_is_earlier": bool(lead_seconds is not None and lead_seconds > 0),
        },
        "errors": sorted(set(errors)),
    }
    output["shadow_sha256"] = _sha(output)
    return output


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "EXECUTION_EFFECT",
    "ELIGIBLE_LANES",
    "build_entry_timing_pair",
]
