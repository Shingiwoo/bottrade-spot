from __future__ import annotations

"""Causal MTF ENTRY_CANDIDATE -> V4 trigger requalification bridge.

The bridge is intentionally narrow: it may satisfy only the trigger-confirmation
bit for a current-generation V4 requalification. Room >=4%, support maturity,
risk geometry, stop safety, SMC direction, persistent acceptance, data freshness,
and anti-chase remain owned by the existing V4 evaluator.

It also exposes active MTF V2 ENTRY_CANDIDATE symbols as a bounded discovery
source for the V4 shadow scan so a symbol does not need to wait for the legacy
v3.3.35 discovery lane before safety requalification can run.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, Mapping

MODEL = "SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1"
SCHEMA_VERSION = "1.0.0"
LIFECYCLE_VERSION = "MTF_LIFECYCLE_V2"
ELIGIBLE_PHASE = "ENTRY_CANDIDATE"
ELIGIBLE_STAGES = frozenset({"ENTRY_REFINEMENT_15M", "W3_ENTRY_CANDIDATE"})
TRIGGER_SOURCE = "MTF_LIFECYCLE_V2_ENTRY_CANDIDATE"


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


def _candidate_at(row: Mapping[str, Any]) -> datetime | None:
    stamp = _ts(row.get("latest_stage_at"))
    if stamp is not None:
        return stamp
    sent = row.get("sent_phases") if isinstance(row.get("sent_phases"), Mapping) else {}
    entry = sent.get(ELIGIBLE_PHASE) if isinstance(sent.get(ELIGIBLE_PHASE), Mapping) else {}
    stamp = _ts(entry.get("at"))
    if stamp is not None:
        return stamp
    return _ts(row.get("first_alerted_at") or row.get("first_candle_at"))


def active_entry_candidates(
    payload: Mapping[str, Any],
    *,
    now: datetime,
    max_age_minutes: float = 90.0,
) -> dict[str, dict[str, Any]]:
    """Return newest active, non-terminal MTF V2 ENTRY_CANDIDATE per symbol."""
    clock = now.astimezone(UTC) if now.tzinfo else now.replace(tzinfo=UTC)
    if str(payload.get("lifecycle_version") or "") != LIFECYCLE_VERSION:
        return {}
    alerts = payload.get("alerts") if isinstance(payload.get("alerts"), Mapping) else {}
    result: dict[str, dict[str, Any]] = {}
    max_age = max(1.0, float(max_age_minutes))
    for raw in alerts.values():
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper().strip()
        if not symbol:
            continue
        if str(row.get("terminal_status") or "").upper() == "INVALID":
            continue
        if str(row.get("latest_phase") or "").upper() != ELIGIBLE_PHASE:
            continue
        stage = str(row.get("latest_stage") or "").upper()
        if stage not in ELIGIBLE_STAGES:
            continue
        candidate_at = _candidate_at(row)
        if candidate_at is None:
            continue
        age_minutes = (clock - candidate_at).total_seconds() / 60.0
        if age_minutes < -1.0 or age_minutes > max_age:
            continue
        normalized = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "lifecycle_version": LIFECYCLE_VERSION,
            "symbol": symbol,
            "setup_id": str(row.get("setup_id") or ""),
            "candidate_at": candidate_at.isoformat(),
            "stage": stage,
            "phase": ELIGIBLE_PHASE,
            "confluence_score_research": row.get("confluence_score_research"),
            "fib_30m_zone": row.get("fib_30m_zone"),
            "fvg_overlaps_30m_fib": row.get("fvg_overlaps_30m_fib"),
            "demand_overlaps_30m_fib": row.get("demand_overlaps_30m_fib"),
            "volume_15m": row.get("volume_15m"),
            "entry_authority": "REQUALIFICATION_INPUT_ONLY",
        }
        prior = result.get(symbol)
        prior_at = _ts((prior or {}).get("candidate_at"))
        if prior is None or prior_at is None or candidate_at >= prior_at:
            result[symbol] = normalized
    return result


def merge_live_universe(
    base_universe: list[dict[str, Any]],
    candidates: Mapping[str, Mapping[str, Any]],
    *,
    cutover: datetime,
    max_symbols: int,
    bridge_lookback_minutes: float = 360.0,
) -> tuple[list[dict[str, Any]], int]:
    """Prioritize active MTF candidates while preserving the bounded symbol cap."""
    floor = cutover.astimezone(UTC) if cutover.tzinfo else cutover.replace(tzinfo=UTC)
    lookback = timedelta(minutes=max(30.0, float(bridge_lookback_minutes)))
    merged: dict[str, dict[str, Any]] = {}
    for raw in base_universe:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        if symbol:
            item = dict(raw)
            item.setdefault("discovery_source", "V3335_SYMBOL_DISCOVERY")
            merged[symbol] = item

    added = 0
    for symbol, raw_candidate in candidates.items():
        candidate = dict(raw_candidate)
        candidate_at = _ts(candidate.get("candidate_at"))
        if candidate_at is None or candidate_at < floor:
            continue
        anchor = max(floor, candidate_at - lookback)
        if symbol in merged:
            current = merged[symbol]
            old_anchor = _ts(current.get("scan_anchor_at"))
            if old_anchor is None or anchor < old_anchor:
                current["scan_anchor_at"] = anchor
            current["mtf_entry_candidate"] = candidate
            current["discovery_source"] = "V3335_PLUS_MTF_ENTRY_CANDIDATE"
            current["priority"] = (9, 0.0, 0.0, candidate_at.timestamp())
            continue
        merged[symbol] = {
            "symbol": symbol,
            "observation": {
                "origin_observation_id": f"MTF-V2:{candidate.get('setup_id') or symbol}",
                "first_discovered_at": candidate_at.isoformat(),
                "last_observed_at": candidate_at.isoformat(),
                "mtf_entry_bridge_only": True,
            },
            "scan_anchor_at": anchor,
            "priority": (10, 0.0, 0.0, candidate_at.timestamp()),
            "discovery_source": "MTF_ENTRY_CANDIDATE_V2",
            "mtf_entry_candidate": candidate,
        }
        added += 1

    rows = list(merged.values())
    rows.sort(key=lambda row: tuple(row.get("priority") or (0, 0, 0, 0)), reverse=True)
    return rows[: max(1, int(max_symbols))], added


def requalify_trigger(
    evaluated: Mapping[str, Any],
    candidate: Mapping[str, Any] | None,
    *,
    decision_at: Any,
    max_lead_minutes: float = 360.0,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Satisfy only trigger_valid when an MTF candidate causally precedes decision_at."""
    result = dict(evaluated)
    if not isinstance(candidate, Mapping):
        return result, None
    symbol = str(result.get("symbol") or candidate.get("symbol") or "").upper()
    candidate_symbol = str(candidate.get("symbol") or "").upper()
    if symbol and candidate_symbol and symbol != candidate_symbol:
        return result, None
    stage = str(candidate.get("stage") or "").upper()
    if stage not in ELIGIBLE_STAGES:
        return result, None
    candidate_at = _ts(candidate.get("candidate_at"))
    accepted_at = _ts(decision_at)
    if candidate_at is None or accepted_at is None:
        return result, None
    lead_minutes = (accepted_at - candidate_at).total_seconds() / 60.0
    if lead_minutes < -1e-6 or lead_minutes > max(1.0, float(max_lead_minutes)):
        return result, None

    canonical_before = bool(result.get("trigger_valid") or result.get("canonical_trigger_valid"))
    provenance = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "trigger_source": TRIGGER_SOURCE,
        "symbol": candidate_symbol or symbol,
        "setup_id": candidate.get("setup_id"),
        "candidate_at": candidate_at.isoformat(),
        "decision_at": accepted_at.isoformat(),
        "candidate_stage": stage,
        "lead_minutes": round(lead_minutes, 6),
        "causal_order_pass": True,
        "canonical_trigger_valid_before": canonical_before,
        "trigger_override_applied": not canonical_before,
        "room_policy_changed": False,
        "risk_policy_changed": False,
        "support_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "persistent_acceptance_policy_changed": False,
        "live_order_change": False,
    }
    if not canonical_before:
        result["trigger_valid"] = True
    result["mtf_entry_requalification"] = provenance
    return result, provenance
