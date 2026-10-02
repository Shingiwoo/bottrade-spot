from __future__ import annotations

"""P5 bounded Market Intelligence capability V1.

Research-only and read-only. Reuses existing BOTTRADE-SPOT snapshots:
Fresh Rotation market-mover cross section + Unified BS Opportunity/Market
Context. It performs no market fetch and never mutates trading authority.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import math
import statistics
from typing import Any, Mapping

MODEL = "SPOT_V4_P5_BOUNDED_MARKET_INTELLIGENCE_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

WINDOWS = ("1h", "4h", "24h")
MAX_MI_SOURCE_AGE_SECONDS = 30.0 * 60.0

SAFETY = {
    "automatic_promotion": False,
    "production_mutation": False,
    "opportunity_mutation": False,
    "market_context_mutation": False,
    "lane_mutation": False,
    "strategy_mutation": False,
    "profile_mutation": False,
    "entry_mutation": False,
    "qualification_mutation": False,
    "target_mutation": False,
    "exit_mutation": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "new_scheduler": False,
    "new_market_request": False,
    "legacy_mi_stack_reactivated": False,
    "dynamic_market_window_enabled": False,
}


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _num(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if out.tzinfo is None:
        out = out.replace(tzinfo=UTC)
    return out.astimezone(UTC)


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _median(values: list[float]) -> float | None:
    clean = [float(x) for x in values if math.isfinite(float(x))]
    return round(statistics.median(clean), 8) if clean else None


def _percentile(values: list[float], p: float) -> float | None:
    clean = sorted(float(x) for x in values if math.isfinite(float(x)))
    if not clean:
        return None
    if len(clean) == 1:
        return clean[0]
    pos = (len(clean) - 1) * p
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return round(clean[lo], 8)
    frac = pos - lo
    return round(clean[lo] * (1.0 - frac) + clean[hi] * frac, 8)


def _validate_sources(
    fresh: Mapping[str, Any],
    opportunity: Mapping[str, Any],
    context: Mapping[str, Any],
) -> list[str]:
    failures: list[str] = []
    meta = _map(fresh.get("metadata"))
    movers = _map(fresh.get("market_movers"))
    if str(meta.get("source") or "") != "BINANCE_SPOT_PUBLIC":
        failures.append("FRESH_SOURCE_NOT_BINANCE_SPOT_PUBLIC")
    if str(movers.get("model") or "") != "SPOT_V4_MARKET_MOVER_ROTATION_V2":
        failures.append("MARKET_MOVER_MODEL_MISMATCH")
    if movers.get("changes_admission") is not False:
        failures.append("MARKET_MOVER_ADMISSION_BOUNDARY_INVALID")
    if movers.get("changes_score") is not False:
        failures.append("MARKET_MOVER_SCORE_BOUNDARY_INVALID")
    if str(opportunity.get("model") or "") != "SPOT_V4_UNIFIED_OPPORTUNITY_V1":
        failures.append("UNIFIED_OPPORTUNITY_MODEL_MISMATCH")
    if str(context.get("model") or "") != "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1":
        failures.append("UNIFIED_MARKET_CONTEXT_MODEL_MISMATCH")
    if context.get("decision_authority") != "NONE":
        failures.append("MARKET_CONTEXT_DECISION_AUTHORITY_INVALID")
    return sorted(set(failures))


def _breadth(rank_index: Mapping[str, Any]) -> dict[str, Any]:
    by_window: dict[str, Any] = {}
    for window in WINDOWS:
        field = f"change_{window}_pct"
        vals = [
            value
            for row in rank_index.values()
            if isinstance(row, Mapping)
            for value in [_num(row.get(field))]
            if value is not None
        ]
        positive = sum(x > 0 for x in vals)
        negative = sum(x < 0 for x in vals)
        flat = len(vals) - positive - negative
        by_window[window] = {
            "available_count": len(vals),
            "positive_count": positive,
            "negative_count": negative,
            "flat_count": flat,
            "positive_rate_pct": round(100.0 * positive / len(vals), 6) if vals else None,
            "negative_rate_pct": round(100.0 * negative / len(vals), 6) if vals else None,
            "above_plus_1pct_count": sum(x >= 1.0 for x in vals),
            "below_minus_1pct_count": sum(x <= -1.0 for x in vals),
            "median_change_pct": _median(vals),
            "q25_change_pct": _percentile(vals, 0.25),
            "q75_change_pct": _percentile(vals, 0.75),
        }

    alignment = Counter()
    for row in rank_index.values():
        if not isinstance(row, Mapping):
            continue
        vals = [_num(row.get(f"change_{w}_pct")) for w in WINDOWS]
        if any(x is None for x in vals):
            alignment["INCOMPLETE"] += 1
        elif all(float(x) > 0 for x in vals):
            alignment["UP_1H_4H_24H"] += 1
        elif all(float(x) < 0 for x in vals):
            alignment["DOWN_1H_4H_24H"] += 1
        else:
            alignment["MIXED"] += 1

    return {
        "eligible_symbol_count": len(rank_index),
        "by_window": by_window,
        "multi_window_alignment_counts": dict(sorted(alignment.items())),
        "interpretation_authority": "DESCRIPTIVE_ONLY",
    }


def _cross_section(
    rank_index: Mapping[str, Any],
    contexts: list[Mapping[str, Any]],
    *,
    mi_captured_at: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    medians: dict[str, float | None] = {}
    n_by_window: dict[str, int] = {}
    for window in WINDOWS:
        vals = [
            v
            for row in rank_index.values()
            if isinstance(row, Mapping)
            for v in [_num(row.get(f"change_{window}_pct"))]
            if v is not None
        ]
        medians[window] = _median(vals)
        n_by_window[window] = len(vals)

    overlays: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for context in contexts:
        if not isinstance(context, Mapping):
            continue
        symbol = str(context.get("symbol") or "")
        opportunity_id = str(context.get("opportunity_id") or "")
        market_context_id = str(context.get("market_context_id") or "")
        observed_at = _dt(context.get("observed_at"))
        if not symbol or not opportunity_id or not market_context_id or observed_at is None:
            failures.append({
                "symbol": symbol,
                "opportunity_id": opportunity_id,
                "failure": "EXACT_BS_IDENTITY_INCOMPLETE",
            })
            continue
        row = rank_index.get(symbol)
        if not isinstance(row, Mapping):
            failures.append({
                "symbol": symbol,
                "opportunity_id": opportunity_id,
                "market_context_id": market_context_id,
                "failure": "MI_SYMBOL_NOT_IN_CURRENT_CROSS_SECTION",
            })
            continue
        age = (observed_at - mi_captured_at).total_seconds()
        if age < -1.0 or age > MAX_MI_SOURCE_AGE_SECONDS:
            failures.append({
                "symbol": symbol,
                "opportunity_id": opportunity_id,
                "market_context_id": market_context_id,
                "failure": "MI_SOURCE_OUTSIDE_POINT_IN_TIME_FRESHNESS",
                "mi_source_age_seconds_at_context": round(age, 6),
            })
            continue

        windows: dict[str, Any] = {}
        signs: list[int] = []
        for window in WINDOWS:
            change = _num(row.get(f"change_{window}_pct"))
            rank = row.get(f"gainer_rank_{window}")
            n = n_by_window[window]
            percentile = None
            if isinstance(rank, int) and rank >= 1 and n >= rank:
                percentile = round(100.0 * (n - rank + 1) / n, 6)
            median = medians[window]
            windows[window] = {
                "change_pct": change,
                "gainer_rank": rank,
                "cross_section_size": n,
                "gainer_percentile_pct": percentile,
                "market_median_change_pct": median,
                "change_minus_market_median_pp": (
                    round(change - median, 8)
                    if change is not None and median is not None
                    else None
                ),
            }
            if change is not None:
                signs.append(1 if change > 0 else -1 if change < 0 else 0)

        if len(signs) != len(WINDOWS):
            alignment = "INCOMPLETE"
        elif all(x > 0 for x in signs):
            alignment = "UP_1H_4H_24H"
        elif all(x < 0 for x in signs):
            alignment = "DOWN_1H_4H_24H"
        else:
            alignment = "MIXED"

        rs = _map(context.get("relative_strength"))
        pressure = _map(context.get("market_pressure_resilience"))
        overlay = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "identity": {
                "opportunity_id": opportunity_id,
                "market_context_id": market_context_id,
                "symbol": symbol,
            },
            "mi_source": {
                "source": "BOTTRADE_SPOT_INTERNAL_FRESH_ROTATION_MARKET_MOVERS",
                "captured_at": _iso(mi_captured_at),
                "context_observed_at": _iso(observed_at),
                "source_age_seconds_at_context": round(age, 6),
                "join_scope": "CURRENT_POINT_IN_TIME_SNAPSHOT_ONLY",
                "historical_symbol_only_join_forbidden": True,
                "time_window_only_join_forbidden": True,
            },
            "cross_section": {
                "window_alignment": alignment,
                "windows": windows,
            },
            "bs_context": {
                "source_class": context.get("source_class"),
                "macro_regime": context.get("macro_regime"),
                "resilience_class": pressure.get("resilience_class"),
                "coin_vs_btc_15m_pp": _num(rs.get("coin_vs_btc_15m_pct_points")),
                "coin_vs_btc_1h_pp": _num(rs.get("coin_vs_btc_1h_pct_points")),
                "coin_vs_btc_4h_pp": _num(rs.get("coin_vs_btc_4h_pct_points")),
            },
            "used_for_decision": False,
            "used_for_ranking": False,
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
            **SAFETY,
        }
        overlay["row_sha256"] = _sha(overlay)
        overlays.append(overlay)

    return overlays, failures


def build_snapshot(
    *,
    fresh_rotation: Mapping[str, Any],
    unified_opportunity: Mapping[str, Any],
    unified_market_context: Mapping[str, Any],
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = evaluated_at or datetime.now(UTC)
    failures = _validate_sources(
        fresh_rotation,
        unified_opportunity,
        unified_market_context,
    )
    movers = _map(fresh_rotation.get("market_movers"))
    rank_index = _map(movers.get("rank_index"))
    mi_captured_at = _dt(movers.get("captured_at_utc"))
    contexts = [
        x for x in unified_market_context.get("contexts") or []
        if isinstance(x, Mapping)
    ]
    if mi_captured_at is None:
        failures.append("MI_CAPTURED_AT_INVALID")
        mi_captured_at = now

    breadth = _breadth(rank_index)
    overlays, overlay_failures = _cross_section(
        rank_index,
        contexts,
        mi_captured_at=mi_captured_at,
    )

    source_classes = Counter(
        str(_map(x.get("bs_context")).get("source_class") or "UNKNOWN")
        for x in overlays
    )
    alignment = Counter(
        str(_map(x.get("cross_section")).get("window_alignment") or "UNKNOWN")
        for x in overlays
    )
    resilience = Counter(
        str(_map(x.get("bs_context")).get("resilience_class") or "UNKNOWN")
        for x in overlays
    )
    opportunity_count = len(unified_opportunity.get("opportunities") or [])

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": (
            "PASS_P5_BOUNDED_MI"
            if not failures
            else "P5_FAIL_CLOSED_SOURCE_CONTRACT"
        ),
        "evaluated_at": _iso(now),
        "mi_r0_source_audit": {
            "legacy_cqmi_required": False,
            "legacy_mi_stack_reactivation": False,
            "fresh_rotation_market_movers_available": bool(rank_index),
            "unified_opportunity_available": opportunity_count > 0,
            "unified_market_context_available": bool(contexts),
            "new_market_request_required": False,
        },
        "mi_r1_breadth_participation": {
            "market_breadth": breadth,
            "bs_opportunity_count": opportunity_count,
            "exact_cross_section_overlay_count": len(overlays),
            "source_class_counts": dict(sorted(source_classes.items())),
            "window_alignment_counts": dict(sorted(alignment.items())),
            "resilience_class_counts": dict(sorted(resilience.items())),
            "decision_authority": DECISION_AUTHORITY,
        },
        "mi_r2_cross_sectional": {
            "overlay_count": len(overlays),
            "current_snapshot_only": True,
            "rank_percentiles_available": True,
            "market_median_relative_change_available": True,
            "overlay_failures": overlay_failures,
        },
        "mi_r4_exact_mi_to_bs_contract": {
            "required_bs_identity": [
                "opportunity_id",
                "market_context_id",
                "symbol",
            ],
            "mi_lookup_key_within_current_snapshot": "symbol",
            "historical_symbol_only_join_forbidden": True,
            "time_window_only_join_forbidden": True,
            "max_mi_source_age_seconds_at_context": MAX_MI_SOURCE_AGE_SECONDS,
            "read_only": True,
            "used_for_decision": False,
            "used_for_ranking": False,
        },
        "dynamic_market_window": {
            "status": "DEFERRED_UNTIL_FORWARD_EVIDENCE",
            "enabled": False,
            "reason": "P5_V1_ESTABLISHES_MEASUREMENT_CONTRACT_ONLY",
        },
        "source_contract_failure_count": len(failures),
        "source_contract_failures": sorted(set(failures)),
        "overlay_failure_count": len(overlay_failures),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        **SAFETY,
    }
    return {"summary": summary, "overlays": overlays}


__all__ = ["MODEL", "SCHEMA_VERSION", "build_snapshot"]
