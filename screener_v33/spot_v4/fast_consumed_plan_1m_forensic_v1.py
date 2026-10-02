from __future__ import annotations

"""Candle-complete 1m forensic for consumed-plan requalification evidence.

This module is research-only. It does not rewrite the source shadow or change
admission/READY/PAPER/Telegram/BE/LIVE behavior. The caller supplies closed
Binance Spot 1m bars for each frozen plan. TP/STOP ordering is derived from
candle high/low; when both levels are touched in the same 1m candle, STOP_FIRST
is used conservatively.
"""

from collections import Counter
from datetime import UTC, datetime
from typing import Any, Mapping

MODEL = "SPOT_V4_FAST_CONSUMED_PLAN_1M_FORENSIC_V1"
SCHEMA_VERSION = "1.0.0"
PRIMARY_MIN_VERIFIED_DECISIVE = 30
REPEAT_MIN_VERIFIED_DECISIVE = 30
PRIMARY_MIN_NEW_HOLDOUT_DECISIVE = 30
REPEAT_MIN_NEW_HOLDOUT_DECISIVE = 30
MAX_HORIZON_MIN = 720


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse(value: Any) -> datetime | None:
    if not value:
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


def audit_row(
    comparison_row: Mapping[str, Any],
    source_registration: Mapping[str, Any],
    bars: list[Mapping[str, Any]],
) -> dict[str, Any]:
    plan = _map(source_registration.get("shadow_plan"))
    entry = _float(plan.get("entry_reference"))
    stop = _float(plan.get("structural_invalidation"))
    tp1 = _float(plan.get("tp1"))
    if not entry or not stop or not tp1:
        raise ValueError("FROZEN_PLAN_GEOMETRY_MISSING")

    ordered = sorted(
        (dict(bar) for bar in bars),
        key=lambda bar: str(bar.get("open_time") or ""),
    )
    first_tp = None
    first_stop = None
    max_high = None
    min_low = None
    for bar in ordered:
        high = _float(bar.get("high"))
        low = _float(bar.get("low"))
        opened = bar.get("open_time")
        if high is None or low is None or not opened:
            continue
        max_high = high if max_high is None else max(max_high, high)
        min_low = low if min_low is None else min(min_low, low)
        if first_tp is None and high >= tp1:
            first_tp = str(opened)
        if first_stop is None and low <= stop:
            first_stop = str(opened)

    raw_state = "OPEN"
    if first_tp is not None or first_stop is not None:
        if first_tp is not None and first_stop is not None and first_tp == first_stop:
            raw_state = "AMBIGUOUS_SAME_1M"
        elif first_stop is None or (
            first_tp is not None and first_tp < first_stop
        ):
            raw_state = "TP1_FIRST"
        else:
            raw_state = "STOP_FIRST"

    verified_state = (
        "STOP_FIRST"
        if raw_state == "AMBIGUOUS_SAME_1M"
        else raw_state
    )
    observer_state = str(
        comparison_row.get("forward_outcome_state") or "OPEN"
    )
    return {
        "comparison_class": comparison_row.get("comparison_class"),
        "baseline_key": comparison_row.get("baseline_key"),
        "registration_id": comparison_row.get("registration_id"),
        "symbol": comparison_row.get("symbol"),
        "fresh_frozen_at": comparison_row.get("fresh_frozen_at"),
        "observer_state": observer_state,
        "verified_1m_state": verified_state,
        "raw_1m_state": raw_state,
        "observer_matches_verified_1m": observer_state == verified_state,
        "first_tp1_1m_at": first_tp,
        "first_stop_1m_at": first_stop,
        "entry_reference": entry,
        "structural_invalidation": stop,
        "tp1": tp1,
        "structural_risk_pct": comparison_row.get("structural_risk_pct"),
        "target_edge_pct": comparison_row.get("target_edge_pct"),
        "decision_action": comparison_row.get("decision_action"),
        "qualification_status": comparison_row.get("qualification_status"),
        "entry_markup_from_baseline_pct": comparison_row.get(
            "entry_markup_from_baseline_pct"
        ),
        "hours_since_baseline_decision": comparison_row.get(
            "hours_since_baseline_decision"
        ),
        "nearest_resistance_room_pct": comparison_row.get(
            "nearest_resistance_room_pct"
        ),
        "rs_slope_15m_pp": comparison_row.get("rs_slope_15m_pp"),
        "rs_slope_1h_pp": comparison_row.get("rs_slope_1h_pp"),
        "volume_ratio_5m": comparison_row.get("volume_ratio_5m"),
        "volume_ratio_15m": comparison_row.get("volume_ratio_15m"),
        "taker_buy_ratio_5m_3bar": comparison_row.get(
            "taker_buy_ratio_5m_3bar"
        ),
        "taker_buy_ratio_15m_2bar": comparison_row.get(
            "taker_buy_ratio_15m_2bar"
        ),
        "ema13_15m_extension_pct": comparison_row.get(
            "ema13_15m_extension_pct"
        ),
        "drawdown_from_high_pct": comparison_row.get(
            "drawdown_from_high_pct"
        ),
        "recovery_lane": comparison_row.get("recovery_lane"),
        "btc_verdict": comparison_row.get("btc_verdict"),
        "bars_audited": len(ordered),
        "verified_1m_mfe_pct": (
            round((max_high / entry - 1.0) * 100.0, 6)
            if max_high is not None
            else None
        ),
        "verified_1m_mae_pct": (
            round((min_low / entry - 1.0) * 100.0, 6)
            if min_low is not None
            else None
        ),
    }


def _class_summary(
    rows: list[dict[str, Any]],
    *,
    minimum_decisive: int,
) -> dict[str, Any]:
    states = Counter(str(row["verified_1m_state"]) for row in rows)
    decisive = states["TP1_FIRST"] + states["STOP_FIRST"]
    return {
        "row_count": len(rows),
        "verified_decisive": decisive,
        "verified_tp1_first": states["TP1_FIRST"],
        "verified_stop_first": states["STOP_FIRST"],
        "verified_open": states["OPEN"],
        "verified_tp1_rate_pct": (
            round(100.0 * states["TP1_FIRST"] / decisive, 4)
            if decisive
            else None
        ),
        "observer_mismatch_count": sum(
            row["observer_matches_verified_1m"] is False for row in rows
        ),
        "minimum_verified_decisive": minimum_decisive,
        "additional_verified_decisive_required": max(
            0, minimum_decisive - decisive
        ),
        "closure_gate_state": (
            "READY_FOR_INDEPENDENT_REVIEW"
            if decisive >= minimum_decisive
            else "KEEP_COLLECTING_VERIFIED_1M"
        ),
    }


def build_forensic_snapshot(
    comparison_snapshot: Mapping[str, Any],
    source_snapshot: Mapping[str, Any],
    audited_rows: list[dict[str, Any]],
    *,
    evaluated_at: datetime | None = None,
    holdout_watermark: datetime | None = None,
) -> dict[str, Any]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    primary = [
        row for row in audited_rows
        if row.get("comparison_class") == "PRIMARY_REQUALIFICATION"
    ]
    repeat = [
        row for row in audited_rows
        if row.get("comparison_class") == "REPEAT_REQUALIFICATION"
    ]

    watermark = holdout_watermark
    if watermark is not None and watermark.tzinfo is None:
        watermark = watermark.replace(tzinfo=UTC)
    if watermark is not None:
        watermark = watermark.astimezone(UTC)

    def _is_holdout(row: Mapping[str, Any]) -> bool:
        if watermark is None:
            return False
        frozen = _parse(row.get("fresh_frozen_at"))
        return frozen is not None and frozen > watermark

    primary_holdout = [row for row in primary if _is_holdout(row)]
    repeat_holdout = [row for row in repeat if _is_holdout(row)]
    primary_holdout_summary = _class_summary(
        primary_holdout,
        minimum_decisive=PRIMARY_MIN_NEW_HOLDOUT_DECISIVE,
    )
    repeat_holdout_summary = _class_summary(
        repeat_holdout,
        minimum_decisive=REPEAT_MIN_NEW_HOLDOUT_DECISIVE,
    )
    policy_gate_ready = bool(
        watermark is not None
        and primary_holdout_summary["verified_decisive"]
        >= PRIMARY_MIN_NEW_HOLDOUT_DECISIVE
        and repeat_holdout_summary["verified_decisive"]
        >= REPEAT_MIN_NEW_HOLDOUT_DECISIVE
    )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "source_comparison_model": comparison_snapshot.get("model"),
        "source_comparison_schema_version": comparison_snapshot.get(
            "schema_version"
        ),
        "source_shadow_model": source_snapshot.get("model"),
        "source_shadow_schema_version": source_snapshot.get("schema_version"),
        "measurement_contract": {
            "market_source": "BINANCE_SPOT_1M_KLINES",
            "horizon_min": MAX_HORIZON_MIN,
            "tp_touch": "CANDLE_HIGH_GTE_TP1",
            "stop_touch": "CANDLE_LOW_LTE_STRUCTURAL_INVALIDATION",
            "same_1m_touch_policy": "STOP_FIRST_CONSERVATIVE",
            "historical_backfill": "FORENSIC_ONLY_NOT_FORWARD_EVIDENCE",
            "source_shadow_rewritten": False,
        },
        "holdout_contract": {
            "watermark": _iso(watermark) if watermark is not None else None,
            "only_rows_frozen_after_watermark_count": True,
            "primary_min_new_verified_decisive": PRIMARY_MIN_NEW_HOLDOUT_DECISIVE,
            "repeat_min_new_verified_decisive": REPEAT_MIN_NEW_HOLDOUT_DECISIVE,
            "same_development_cohort_cannot_close_policy_gate": True,
            "policy_gate_state": (
                "READY_FOR_INDEPENDENT_POLICY_REVIEW"
                if policy_gate_ready
                else "KEEP_COLLECTING_INDEPENDENT_FORWARD_HOLDOUT"
            ),
        },
        "summary": {
            "primary": _class_summary(
                primary,
                minimum_decisive=PRIMARY_MIN_VERIFIED_DECISIVE,
            ),
            "repeat": _class_summary(
                repeat,
                minimum_decisive=REPEAT_MIN_VERIFIED_DECISIVE,
            ),
            "primary_independent_holdout": primary_holdout_summary,
            "repeat_independent_holdout": repeat_holdout_summary,
            "total_rows_audited": len(audited_rows),
            "total_observer_mismatch_count": sum(
                row["observer_matches_verified_1m"] is False
                for row in audited_rows
            ),
        },
        "rows": audited_rows,
        "p1_3_policy_verdict": "PREREGISTER_FORWARD_HOLDOUT_NO_CANONICAL_RETRY_RULE",
        "candidate_hypotheses_from_forensic_are_not_promoted": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "automatic_promotion": False,
        "admission_change": False,
        "quality_threshold_change": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "new_scheduler": False,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "PRIMARY_MIN_VERIFIED_DECISIVE",
    "REPEAT_MIN_VERIFIED_DECISIVE",
    "PRIMARY_MIN_NEW_HOLDOUT_DECISIVE",
    "REPEAT_MIN_NEW_HOLDOUT_DECISIVE",
    "audit_row",
    "build_forensic_snapshot",
]
