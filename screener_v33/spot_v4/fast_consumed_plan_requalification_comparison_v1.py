from __future__ import annotations

"""Research-only comparison for consumed-plan requalification evidence.

The source shadow intentionally keeps every frozen retry.  This module derives a
non-mutating comparison view whose canonical comparison unit is one immutable
suppressed baseline plan (signal_id + generation_id + plan_hash).  The earliest
frozen shadow plan is the PRIMARY_REQUALIFICATION; later frozen shadows tied to
that same immutable baseline are REPEAT_REQUALIFICATION observations.

No row is deleted or rewritten.  The comparison is descriptive evidence only.
"""

from collections import Counter, defaultdict
from datetime import UTC, datetime
from statistics import median
from typing import Any, Mapping

MODEL = "SPOT_V4_FAST_CONSUMED_PLAN_REQUALIFICATION_COMPARISON_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"
DECISIVE_STATES = {"TP1_FIRST", "STOP_FIRST"}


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
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _pct(numerator: int, denominator: int) -> float | None:
    return round(100.0 * numerator / denominator, 4) if denominator else None


def _median(rows: list[dict[str, Any]], key: str) -> float | None:
    vals = [float(row[key]) for row in rows if isinstance(row.get(key), (int, float))]
    return round(float(median(vals)), 6) if vals else None


def _baseline_key(row: Mapping[str, Any]) -> str | None:
    baseline = _map(row.get("baseline_plan"))
    signal = str(baseline.get("signal_id") or "")
    generation = str(baseline.get("generation_id") or row.get("generation_id") or "")
    plan_hash = str(baseline.get("plan_hash") or "")
    if not signal or not generation or not plan_hash:
        return None
    return f"{signal}|{generation}|{plan_hash}"


def _row_view(
    row: Mapping[str, Any],
    *,
    baseline_key: str,
    ordinal: int,
) -> dict[str, Any]:
    baseline = _map(row.get("baseline_plan"))
    shadow = _map(row.get("shadow_plan"))
    outcome = _map(row.get("forward_outcome"))
    geometry = _map(shadow.get("geometry"))
    decision_snapshot = _map(geometry.get("decision_snapshot"))
    rs = _map(geometry.get("relative_strength"))
    flow = _map(geometry.get("flow"))
    btc = _map(geometry.get("btc_context"))

    old_entry = _float(baseline.get("entry_reference"))
    old_tp1 = _float(baseline.get("tp1"))
    fresh_entry = _float(shadow.get("entry_reference"))
    old_decision = _parse(baseline.get("decision_at"))
    frozen_at = _parse(shadow.get("frozen_at"))

    entry_markup_pct = None
    if old_entry and fresh_entry:
        entry_markup_pct = (fresh_entry / old_entry - 1.0) * 100.0

    old_tp1_vs_fresh_pct = None
    baseline_tp1_consumed = None
    if old_tp1 and fresh_entry:
        old_tp1_vs_fresh_pct = (old_tp1 / fresh_entry - 1.0) * 100.0
        baseline_tp1_consumed = fresh_entry >= old_tp1

    hours_since_baseline_decision = None
    if old_decision and frozen_at:
        hours_since_baseline_decision = max(
            0.0, (frozen_at - old_decision).total_seconds() / 3600.0
        )

    state = str(outcome.get("state") or "OPEN")
    return {
        "baseline_key": baseline_key,
        "requalification_ordinal": ordinal,
        "comparison_class": (
            "PRIMARY_REQUALIFICATION" if ordinal == 1 else "REPEAT_REQUALIFICATION"
        ),
        "registration_id": row.get("registration_id"),
        "symbol": row.get("symbol"),
        "signal_id": baseline.get("signal_id"),
        "generation_id": baseline.get("generation_id") or row.get("generation_id"),
        "baseline_plan_hash": baseline.get("plan_hash"),
        "baseline_disposition": baseline.get("disposition"),
        "baseline_scored_as_trade": baseline.get("scored_as_trade") is True,
        "baseline_entry_reference": old_entry,
        "baseline_tp1": old_tp1,
        "fresh_entry_reference": fresh_entry,
        "fresh_frozen_at": shadow.get("frozen_at"),
        "entry_markup_from_baseline_pct": (
            round(entry_markup_pct, 6) if entry_markup_pct is not None else None
        ),
        "baseline_tp1_vs_fresh_entry_pct": (
            round(old_tp1_vs_fresh_pct, 6)
            if old_tp1_vs_fresh_pct is not None
            else None
        ),
        "baseline_tp1_consumed_at_fresh_freeze": baseline_tp1_consumed,
        "hours_since_baseline_decision": (
            round(hours_since_baseline_decision, 6)
            if hours_since_baseline_decision is not None
            else None
        ),
        "decision_action": shadow.get("decision_action"),
        "qualification_status": shadow.get("qualification_status"),
        "structural_risk_pct": _float(shadow.get("structural_risk_pct")),
        "target_edge_pct": _float(shadow.get("target_edge_pct")),
        "nearest_resistance_room_pct": _float(
            shadow.get("nearest_resistance_room_pct")
        ),
        "ema13_15m_extension_pct": _float(
            decision_snapshot.get("ema13_15m_extension_pct")
        ),
        "drawdown_from_high_pct": _float(
            decision_snapshot.get("drawdown_from_high_pct")
        ),
        "recovery_lane": decision_snapshot.get("recovery_lane"),
        "btc_verdict": btc.get("verdict"),
        "rs_slope_15m_pp": _float(rs.get("rs_slope_15m_pp")),
        "rs_slope_1h_pp": _float(rs.get("rs_slope_1h_pp")),
        "volume_ratio_15m": _float(flow.get("volume_ratio_15m")),
        "volume_ratio_5m": _float(flow.get("volume_ratio_5m")),
        "taker_buy_ratio_15m_2bar": _float(flow.get("taker_buy_ratio_15m_2bar")),
        "taker_buy_ratio_5m_3bar": _float(flow.get("taker_buy_ratio_5m_3bar")),
        "forward_outcome_state": state,
        "decisive": state in DECISIVE_STATES,
        "mfe_pct": _float(outcome.get("mfe_pct")),
        "mae_pct": _float(outcome.get("mae_pct")),
        "snapshot_120m": dict(_map(outcome.get("snapshot_120m"))),
        "snapshot_360m": dict(_map(outcome.get("snapshot_360m"))),
        "snapshot_720m": dict(_map(outcome.get("snapshot_720m"))),
    }


def _outcome_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    decisive = [row for row in rows if row["decisive"]]
    states = Counter(str(row["forward_outcome_state"]) for row in rows)
    tp1 = sum(row["forward_outcome_state"] == "TP1_FIRST" for row in decisive)
    stop = sum(row["forward_outcome_state"] == "STOP_FIRST" for row in decisive)
    return {
        "frozen_count": len(rows),
        "decisive_count": len(decisive),
        "tp1_first": tp1,
        "stop_first": stop,
        "open_count": states.get("OPEN", 0),
        "ambiguous_count": states.get("AMBIGUOUS", 0),
        "tp1_first_rate_pct": _pct(tp1, len(decisive)),
        "median_mfe_pct_decisive": _median(decisive, "mfe_pct"),
        "median_mae_pct_decisive": _median(decisive, "mae_pct"),
        "median_entry_markup_pct_decisive": _median(
            decisive, "entry_markup_from_baseline_pct"
        ),
        "median_hours_since_baseline_decision_decisive": _median(
            decisive, "hours_since_baseline_decision"
        ),
    }


def build_consumed_plan_comparison(
    consumed_snapshot: Mapping[str, Any],
    *,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    excluded_missing_identity = 0
    frozen_source_count = 0

    for raw in consumed_snapshot.get("rows") or []:
        if not isinstance(raw, Mapping):
            continue
        if not isinstance(raw.get("shadow_plan"), Mapping):
            continue
        frozen_source_count += 1
        key = _baseline_key(raw)
        if key is None:
            excluded_missing_identity += 1
            continue
        grouped[key].append(raw)

    rows: list[dict[str, Any]] = []
    for key, group in sorted(grouped.items()):
        ordered = sorted(
            group,
            key=lambda row: (
                str(_map(row.get("shadow_plan")).get("frozen_at") or ""),
                str(row.get("registration_id") or ""),
            ),
        )
        for ordinal, raw in enumerate(ordered, 1):
            rows.append(_row_view(raw, baseline_key=key, ordinal=ordinal))

    primary = [row for row in rows if row["comparison_class"] == "PRIMARY_REQUALIFICATION"]
    repeat = [row for row in rows if row["comparison_class"] == "REPEAT_REQUALIFICATION"]
    primary_summary = _outcome_summary(primary)
    repeat_summary = _outcome_summary(repeat)
    all_summary = _outcome_summary(rows)

    baseline_consumed_count = sum(
        row.get("baseline_tp1_consumed_at_fresh_freeze") is True for row in rows
    )
    decisive_repeat = repeat_summary["decisive_count"]
    decisive_primary = primary_summary["decisive_count"]
    rate_delta = None
    if (
        primary_summary["tp1_first_rate_pct"] is not None
        and repeat_summary["tp1_first_rate_pct"] is not None
    ):
        rate_delta = round(
            primary_summary["tp1_first_rate_pct"]
            - repeat_summary["tp1_first_rate_pct"],
            4,
        )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "source_model": consumed_snapshot.get("model"),
        "source_schema_version": consumed_snapshot.get("schema_version"),
        "comparison_unit": "IMMUTABLE_SUPPRESSED_BASELINE_PLAN",
        "primary_definition": "EARLIEST_FROZEN_SHADOW_PLAN_PER_BASELINE_KEY",
        "repeat_definition": "LATER_FROZEN_SHADOW_PLAN_SAME_BASELINE_KEY",
        "baseline_key_fields": ["signal_id", "generation_id", "plan_hash"],
        "summary": {
            "source_frozen_count": frozen_source_count,
            "comparison_row_count": len(rows),
            "unique_baseline_plan_count": len(grouped),
            "excluded_missing_baseline_identity": excluded_missing_identity,
            "baseline_scored_as_trade_count": sum(
                row.get("baseline_scored_as_trade") is True for row in rows
            ),
            "baseline_tp1_consumed_at_fresh_freeze_count": baseline_consumed_count,
            "primary": primary_summary,
            "repeat": repeat_summary,
            "all_raw_frozen": all_summary,
            "primary_minus_repeat_tp1_rate_pp": rate_delta,
            "decisive_primary_plus_repeat": decisive_primary + decisive_repeat,
        },
        "rows": rows,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "automatic_promotion": False,
        "outcome_feedback_to_selection": False,
        "admission_change": False,
        "quality_threshold_change": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "new_scheduler": False,
        "new_market_request": False,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_consumed_plan_comparison",
]
