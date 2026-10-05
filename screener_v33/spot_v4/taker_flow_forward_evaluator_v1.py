from __future__ import annotations

"""Research-only forward evaluator for Binance Spot taker-flow evidence.

This module joins frozen Causal Feature Snapshot V1.1 rows to the existing
multi-horizon outcome dataset and optional R4 exact TP1/STOP outcomes.

It never creates market data, trading decisions, thresholds, READY plans, PAPER
state, Telegram output, BE instructions, or live orders.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import math
import statistics
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_TAKER_FLOW_FORWARD_EVALUATOR_V1"
SCHEMA_VERSION = "1.0.0"

CAUSAL_MODEL = "SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1"
CAUSAL_SCHEMA = "1.1.0"
FLOW_MODEL = "BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1"
A2_MODEL = "SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1"
A2_SCHEMA = "1.0.0"
R4_MODEL = "SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1"

HORIZONS = ("1h", "3h", "6h", "12h")
HIT_THRESHOLDS_PCT = (4.0, 8.0, 10.0)
PRIMARY_REVIEW_HORIZON = "6h"
MIN_REVIEW_ROWS_PER_ARM = 30

TURNING_BUY = "TURNING_BUY_AGGRESSION"
CONTROL_LABEL = "NON_TURNING_BUY_CONTROL"

SAFETY = {
    "research_only": True,
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "automatic_promotion": False,
    "same_cohort_threshold_tuning": False,
    "new_scheduler": False,
    "new_market_request": False,
    "changes_discovery": False,
    "changes_opportunity": False,
    "changes_lane": False,
    "changes_strategy": False,
    "changes_profile": False,
    "changes_entry": False,
    "changes_qualification": False,
    "changes_target_exit": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        out = value
    else:
        try:
            out = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if out.tzinfo is None:
        out = out.replace(tzinfo=UTC)
    return out.astimezone(UTC)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _num(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _canonical(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _median(values: Iterable[Any]) -> float | None:
    nums = [x for raw in values if (x := _num(raw)) is not None]
    return round(float(statistics.median(nums)), 8) if nums else None


def _mean(values: Iterable[Any]) -> float | None:
    nums = [x for raw in values if (x := _num(raw)) is not None]
    return round(sum(nums) / len(nums), 8) if nums else None


def _rate(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round(100.0 * numerator / denominator, 6)


def _identity_from_snapshot(row: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    identity = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
    return tuple(
        str(identity.get(key) or "")
        for key in ("signal_id", "opportunity_id", "generation_id", "plan_hash", "symbol")
    )  # type: ignore[return-value]


def _identity_from_a2(row: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    identity = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
    return tuple(
        str(identity.get(key) or "")
        for key in ("signal_id", "opportunity_id", "generation_id", "plan_hash", "symbol")
    )  # type: ignore[return-value]


def _identity_complete(identity: tuple[str, str, str, str, str]) -> bool:
    return all(identity) and identity[0].startswith("BSP-") and identity[4].endswith("USDT")


def _snapshot_decision_at(row: Mapping[str, Any]) -> datetime | None:
    decision = row.get("decision") if isinstance(row.get("decision"), Mapping) else {}
    return _parse_dt(decision.get("decision_at"))


def _a2_decision_at(row: Mapping[str, Any]) -> datetime | None:
    decision = row.get("decision") if isinstance(row.get("decision"), Mapping) else {}
    return _parse_dt(decision.get("ready_at"))


def _flow_state(row: Mapping[str, Any]) -> str:
    flow = (
        row.get("spot_taker_flow_evidence")
        if isinstance(row.get("spot_taker_flow_evidence"), Mapping)
        else {}
    )
    transition = flow.get("transition") if isinstance(flow.get("transition"), Mapping) else {}
    return str(transition.get("flow_state_research") or "UNKNOWN")


def _exact_index(
    rows: Iterable[Mapping[str, Any]],
    *,
    identity_fn: Any,
    source_name: str,
) -> dict[tuple[str, str, str, str, str], dict[str, Any]]:
    out: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
    for raw in rows:
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        identity = identity_fn(row)
        if not _identity_complete(identity):
            continue
        if identity in out:
            if _sha(out[identity]) != _sha(row):
                raise ValueError(f"{source_name}_CONFLICTING_EXACT_IDENTITY:{identity[0]}")
            continue
        out[identity] = row
    return out


def _validate_snapshot(row: Mapping[str, Any]) -> None:
    if row.get("model") != CAUSAL_MODEL or row.get("schema_version") != CAUSAL_SCHEMA:
        raise ValueError("FLOW_EVALUATOR_CAUSAL_SCHEMA_INVALID")
    identity = _identity_from_snapshot(row)
    if not _identity_complete(identity):
        raise ValueError("FLOW_EVALUATOR_CAUSAL_IDENTITY_INVALID")
    decision_at = _snapshot_decision_at(row)
    if decision_at is None:
        raise ValueError("FLOW_EVALUATOR_DECISION_AT_INVALID")
    authority = row.get("authority") if isinstance(row.get("authority"), Mapping) else {}
    if authority.get("decision_authority") != "NONE":
        raise ValueError("FLOW_EVALUATOR_CAUSAL_AUTHORITY_INVALID")
    if authority.get("future_data_read") is not False or authority.get("outcome_source_read") is not False:
        raise ValueError("FLOW_EVALUATOR_CAUSAL_LEAKAGE_FLAG_INVALID")

    flow = (
        row.get("spot_taker_flow_evidence")
        if isinstance(row.get("spot_taker_flow_evidence"), Mapping)
        else {}
    )
    if flow.get("model") != FLOW_MODEL:
        raise ValueError("FLOW_EVALUATOR_FLOW_MODEL_INVALID")
    if flow.get("symbol") != identity[4]:
        raise ValueError("FLOW_EVALUATOR_FLOW_SYMBOL_MISMATCH")
    provenance = flow.get("provenance") if isinstance(flow.get("provenance"), Mapping) else {}
    if _parse_dt(provenance.get("decision_at")) != decision_at:
        raise ValueError("FLOW_EVALUATOR_FLOW_CUTOFF_MISMATCH")
    if provenance.get("future_data_read") is not False:
        raise ValueError("FLOW_EVALUATOR_FLOW_FUTURE_READ_INVALID")
    if flow.get("decision_authority") != "NONE":
        raise ValueError("FLOW_EVALUATOR_FLOW_AUTHORITY_INVALID")


def _validate_a2(row: Mapping[str, Any]) -> None:
    if row.get("model") != A2_MODEL or row.get("schema_version") != A2_SCHEMA:
        raise ValueError("FLOW_EVALUATOR_A2_SCHEMA_INVALID")
    if not _identity_complete(_identity_from_a2(row)):
        raise ValueError("FLOW_EVALUATOR_A2_IDENTITY_INVALID")
    decision = row.get("decision") if isinstance(row.get("decision"), Mapping) else {}
    if str(decision.get("side") or "").upper() != "LONG":
        raise ValueError("FLOW_EVALUATOR_A2_SIDE_INVALID")
    if _a2_decision_at(row) is None:
        raise ValueError("FLOW_EVALUATOR_A2_READY_AT_INVALID")


def _r4_key(row: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        str(row.get("signal_id") or ""),
        str(row.get("opportunity_id") or ""),
        str(row.get("generation_id") or ""),
        str(row.get("signal_plan_hash") or ""),
        str(row.get("decision_at") or ""),
    )


def _r4_index(rows: Iterable[Mapping[str, Any]]) -> dict[tuple[str, str, str, str, str], dict[str, Any]]:
    out: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
    for raw in rows:
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        if row.get("model") != R4_MODEL:
            continue
        key = _r4_key(row)
        if not all(key):
            continue
        if key in out and _sha(out[key]) != _sha(row):
            raise ValueError(f"FLOW_EVALUATOR_R4_CONFLICTING_EXACT_IDENTITY:{key[0]}")
        out[key] = row
    return out


def _a2_horizon(row: Mapping[str, Any], label: str) -> Mapping[str, Any]:
    horizons = row.get("horizons") if isinstance(row.get("horizons"), Mapping) else {}
    value = horizons.get(label)
    return value if isinstance(value, Mapping) else {}


def _threshold(row: Mapping[str, Any], pct: int) -> Mapping[str, Any]:
    thresholds = row.get("thresholds") if isinstance(row.get("thresholds"), Mapping) else {}
    value = thresholds.get(f"plus_{pct}pct")
    return value if isinstance(value, Mapping) else {}


def _extract_interactions(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    rs_block = (
        snapshot.get("relative_strength_vs_btc")
        if isinstance(snapshot.get("relative_strength_vs_btc"), Mapping)
        else {}
    )
    rs = rs_block.get("rs_coin_minus_btc_pct") if isinstance(rs_block.get("rs_coin_minus_btc_pct"), Mapping) else {}

    technical = (
        snapshot.get("technical_smc")
        if isinstance(snapshot.get("technical_smc"), Mapping)
        else {}
    )
    timeframes = technical.get("timeframes") if isinstance(technical.get("timeframes"), Mapping) else {}
    tf15 = timeframes.get("15M") if isinstance(timeframes.get("15M"), Mapping) else {}
    structure = tf15.get("structure_inputs") if isinstance(tf15.get("structure_inputs"), Mapping) else {}
    acceptance = tf15.get("acceptance_inputs") if isinstance(tf15.get("acceptance_inputs"), Mapping) else {}

    capacity = (
        snapshot.get("structural_capacity")
        if isinstance(snapshot.get("structural_capacity"), Mapping)
        else {}
    )
    room = capacity.get("room_pct") if isinstance(capacity.get("room_pct"), Mapping) else {}
    liquidity = (
        capacity.get("canonical_decision_liquidity")
        if isinstance(capacity.get("canonical_decision_liquidity"), Mapping)
        else {}
    )

    rs15 = _num(rs.get("15m"))
    rs1h = _num(rs.get("1h"))
    spread = _num(liquidity.get("spread_pct"))

    return {
        "rs_15m_pp": rs15,
        "rs_1h_pp": rs1h,
        "rs_15m_positive": rs15 is not None and rs15 > 0,
        "rs_1h_positive": rs1h is not None and rs1h > 0,
        "bos_up_15m_input": structure.get("bos_up_input") is True,
        "ema13_acceptance_15m_4_to_6_input": (
            acceptance.get("ema13_acceptance_4_to_6_input") is True
        ),
        "room_to_24h_high_pct": _num(room.get("to_24h_high")),
        "spread_pct": spread,
    }


def _make_joined_row(
    snapshot: Mapping[str, Any],
    a2: Mapping[str, Any],
    r4: Mapping[str, Any] | None,
) -> dict[str, Any]:
    identity = _identity_from_snapshot(snapshot)
    decision_at = _snapshot_decision_at(snapshot)
    assert decision_at is not None

    if _identity_from_a2(a2) != identity:
        raise ValueError("FLOW_EVALUATOR_A2_EXACT_IDENTITY_MISMATCH")
    if _a2_decision_at(a2) != decision_at:
        raise ValueError(f"FLOW_EVALUATOR_A2_DECISION_AT_MISMATCH:{identity[0]}")

    decision = snapshot.get("decision") if isinstance(snapshot.get("decision"), Mapping) else {}
    flow = snapshot.get("spot_taker_flow_evidence")
    assert isinstance(flow, Mapping)

    r4_state = None
    r4_decisive = None
    r4_event_at = None
    if r4 is not None:
        r4_state = str(r4.get("outcome_state") or "")
        r4_decisive = r4.get("decisive") is True
        r4_event_at = r4.get("event_at")

    horizons: dict[str, Any] = {}
    for label in HORIZONS:
        source = _a2_horizon(a2, label)
        mfe = _num(source.get("mfe_pct"))
        mae = _num(source.get("mae_pct"))
        complete = source.get("data_complete") is True
        horizons[label] = {
            "state": source.get("state"),
            "mature": source.get("mature") is True,
            "data_complete": complete,
            "mfe_pct": mfe,
            "mae_pct": mae,
            "hit_plus_4pct": complete and mfe is not None and mfe >= 4.0,
            "hit_plus_8pct": complete and mfe is not None and mfe >= 8.0,
            "hit_plus_10pct": complete and mfe is not None and mfe >= 10.0,
        }

    plus4 = _threshold(a2, 4)
    return {
        "identity": {
            "signal_id": identity[0],
            "opportunity_id": identity[1],
            "generation_id": identity[2],
            "plan_hash": identity[3],
            "symbol": identity[4],
        },
        "decision_at": _iso(decision_at),
        "lane": str(decision.get("lane") or "").upper(),
        "strategy": decision.get("strategy"),
        "profile": decision.get("profile"),
        "flow_state": _flow_state(snapshot),
        "turning_buy_aggression": _flow_state(snapshot) == TURNING_BUY,
        "flow_evidence_sha256": flow.get("evidence_sha256"),
        "feature_snapshot_sha256": snapshot.get("feature_snapshot_sha256"),
        "interactions": _extract_interactions(snapshot),
        "horizons": horizons,
        "plus_4pct": {
            "status": plus4.get("status"),
            "first_hit_at": plus4.get("first_hit_bar_close_at"),
            "time_to_hit_min": _num(plus4.get("time_to_hit_bar_close_min")),
        },
        "r4": {
            "available": r4 is not None,
            "outcome_state": r4_state,
            "decisive": r4_decisive,
            "event_at": r4_event_at,
        },
    }


def _summarize_rows(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    horizon_summary: dict[str, Any] = {}
    for label in HORIZONS:
        complete = [
            row for row in rows
            if isinstance(row.get("horizons"), Mapping)
            and isinstance(row["horizons"].get(label), Mapping)
            and row["horizons"][label].get("data_complete") is True
        ]
        horizon_summary[label] = {
            "mature_complete": len(complete),
            "median_mfe_pct": _median(row["horizons"][label].get("mfe_pct") for row in complete),
            "median_mae_pct": _median(row["horizons"][label].get("mae_pct") for row in complete),
            "plus_4pct_hits": sum(row["horizons"][label].get("hit_plus_4pct") is True for row in complete),
            "plus_4pct_hit_rate": _rate(
                sum(row["horizons"][label].get("hit_plus_4pct") is True for row in complete),
                len(complete),
            ),
            "plus_8pct_hits": sum(row["horizons"][label].get("hit_plus_8pct") is True for row in complete),
            "plus_8pct_hit_rate": _rate(
                sum(row["horizons"][label].get("hit_plus_8pct") is True for row in complete),
                len(complete),
            ),
            "plus_10pct_hits": sum(row["horizons"][label].get("hit_plus_10pct") is True for row in complete),
            "plus_10pct_hit_rate": _rate(
                sum(row["horizons"][label].get("hit_plus_10pct") is True for row in complete),
                len(complete),
            ),
        }

    r4_rows = [
        row for row in rows
        if isinstance(row.get("r4"), Mapping) and row["r4"].get("available") is True
    ]
    r4_counts = Counter(
        str(row["r4"].get("outcome_state") or "UNKNOWN") for row in r4_rows
    )
    r4_decisive = r4_counts["TP1_FIRST"] + r4_counts["STOP_FIRST"]

    plus4_times = [
        row["plus_4pct"].get("time_to_hit_min")
        for row in rows
        if isinstance(row.get("plus_4pct"), Mapping)
        and row["plus_4pct"].get("status") == "HIT"
    ]

    interactions = [
        row.get("interactions") if isinstance(row.get("interactions"), Mapping) else {}
        for row in rows
    ]

    return {
        "row_count": len(rows),
        "horizons": horizon_summary,
        "plus_4pct": {
            "hit_count": sum(
                isinstance(row.get("plus_4pct"), Mapping)
                and row["plus_4pct"].get("status") == "HIT"
                for row in rows
            ),
            "median_time_to_hit_min": _median(plus4_times),
        },
        "r4": {
            "available_rows": len(r4_rows),
            "TP1_FIRST": r4_counts["TP1_FIRST"],
            "STOP_FIRST": r4_counts["STOP_FIRST"],
            "AMBIGUOUS": r4_counts["AMBIGUOUS"],
            "WAIT_MATURITY": r4_counts["WAIT_MATURITY"],
            "decisive": r4_decisive,
            "tp1_first_rate": _rate(r4_counts["TP1_FIRST"], r4_decisive),
        },
        "interactions": {
            "rs_1h_positive_count": sum(x.get("rs_1h_positive") is True for x in interactions),
            "rs_15m_positive_count": sum(x.get("rs_15m_positive") is True for x in interactions),
            "bos_up_15m_count": sum(x.get("bos_up_15m_input") is True for x in interactions),
            "ema13_acceptance_15m_count": sum(
                x.get("ema13_acceptance_15m_4_to_6_input") is True for x in interactions
            ),
            "turning_buy_rs1h_positive_count": sum(
                row.get("turning_buy_aggression") is True
                and isinstance(row.get("interactions"), Mapping)
                and row["interactions"].get("rs_1h_positive") is True
                for row in rows
            ),
            "turning_buy_rs1h_positive_bos15_count": sum(
                row.get("turning_buy_aggression") is True
                and isinstance(row.get("interactions"), Mapping)
                and row["interactions"].get("rs_1h_positive") is True
                and row["interactions"].get("bos_up_15m_input") is True
                for row in rows
            ),
            "median_spread_pct": _median(x.get("spread_pct") for x in interactions),
            "median_room_to_24h_high_pct": _median(
                x.get("room_to_24h_high_pct") for x in interactions
            ),
        },
    }


def _group_summary(
    rows: list[Mapping[str, Any]],
    key_fn: Any,
) -> dict[str, Any]:
    groups: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        key = str(key_fn(row))
        groups.setdefault(key, []).append(row)
    return {key: _summarize_rows(value) for key, value in sorted(groups.items())}


def evaluate_forward_cohort(
    *,
    causal_snapshots: Iterable[Mapping[str, Any]],
    a2_outcomes: Iterable[Mapping[str, Any]],
    r4_outcomes: Iterable[Mapping[str, Any]] = (),
    activation_at: datetime,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    """Evaluate a preregistered post-activation flow cohort without tuning."""
    if activation_at.tzinfo is None:
        activation_at = activation_at.replace(tzinfo=UTC)
    activation_at = activation_at.astimezone(UTC)
    evaluated = evaluated_at or datetime.now(UTC)
    if evaluated.tzinfo is None:
        evaluated = evaluated.replace(tzinfo=UTC)
    evaluated = evaluated.astimezone(UTC)
    if evaluated < activation_at:
        raise ValueError("FLOW_EVALUATOR_EVALUATED_BEFORE_ACTIVATION")

    snapshots = [dict(row) for row in causal_snapshots if isinstance(row, Mapping)]
    for row in snapshots:
        _validate_snapshot(row)

    snapshot_index = _exact_index(
        snapshots,
        identity_fn=_identity_from_snapshot,
        source_name="FLOW_EVALUATOR_CAUSAL",
    )

    a2_rows = [dict(row) for row in a2_outcomes if isinstance(row, Mapping)]
    for row in a2_rows:
        _validate_a2(row)
    a2_index = _exact_index(
        a2_rows,
        identity_fn=_identity_from_a2,
        source_name="FLOW_EVALUATOR_A2",
    )
    r4_index = _r4_index(r4_outcomes)

    joined: list[dict[str, Any]] = []
    exclusions = Counter()
    for identity, snapshot in sorted(snapshot_index.items(), key=lambda item: item[0]):
        decision_at = _snapshot_decision_at(snapshot)
        assert decision_at is not None
        if decision_at <= activation_at:
            exclusions["PRE_ACTIVATION"] += 1
            continue
        if decision_at > evaluated:
            exclusions["SNAPSHOT_AFTER_EVALUATION"] += 1
            continue

        a2 = a2_index.get(identity)
        if a2 is None:
            exclusions["A2_EXACT_OUTCOME_MISSING"] += 1
            continue

        if _a2_decision_at(a2) != decision_at:
            raise ValueError(f"FLOW_EVALUATOR_A2_DECISION_AT_MISMATCH:{identity[0]}")

        r4_key = (
            identity[0],
            identity[1],
            identity[2],
            identity[3],
            _iso(decision_at) or "",
        )
        r4 = r4_index.get(r4_key)
        joined.append(_make_joined_row(snapshot, a2, r4))

    flow_groups = _group_summary(joined, lambda row: row.get("flow_state") or "UNKNOWN")
    turning_rows = [row for row in joined if row.get("turning_buy_aggression") is True]
    control_rows = [row for row in joined if row.get("turning_buy_aggression") is not True]

    comparison = {
        TURNING_BUY: _summarize_rows(turning_rows),
        CONTROL_LABEL: _summarize_rows(control_rows),
    }
    turning_6h = comparison[TURNING_BUY]["horizons"][PRIMARY_REVIEW_HORIZON]["mature_complete"]
    control_6h = comparison[CONTROL_LABEL]["horizons"][PRIMARY_REVIEW_HORIZON]["mature_complete"]
    review_gate_met = (
        turning_6h >= MIN_REVIEW_ROWS_PER_ARM
        and control_6h >= MIN_REVIEW_ROWS_PER_ARM
    )

    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": (
            "READY_FOR_RESEARCH_REVIEW"
            if review_gate_met
            else "KEEP_COLLECTING_FORWARD_EVIDENCE"
        ),
        "activation_at": _iso(activation_at),
        "evaluated_at": _iso(evaluated),
        "input_counts": {
            "causal_snapshot_rows": len(snapshots),
            "unique_causal_identities": len(snapshot_index),
            "a2_outcome_rows": len(a2_rows),
            "unique_a2_identities": len(a2_index),
            "r4_outcome_rows": len(r4_index),
        },
        "joined_row_count": len(joined),
        "exclusions": dict(exclusions),
        "horizon_contract": {
            "available_reuse_first": list(HORIZONS),
            "requested_but_not_existing_a2": ["2h"],
            "new_2h_market_fetch_added": False,
            "primary_review_horizon": PRIMARY_REVIEW_HORIZON,
        },
        "flow_state_counts": dict(Counter(str(row.get("flow_state") or "UNKNOWN") for row in joined)),
        "overall": _summarize_rows(joined),
        "flow_state_summary": flow_groups,
        "turning_buy_vs_control": comparison,
        "lane_summary": _group_summary(joined, lambda row: row.get("lane") or "UNMAPPED"),
        "strategy_summary": _group_summary(
            joined, lambda row: row.get("strategy") or "UNMAPPED"
        ),
        "lane_strategy_summary": _group_summary(
            joined,
            lambda row: (
                f"{row.get('lane') or 'UNMAPPED'}::"
                f"{row.get('strategy') or 'UNMAPPED'}"
            ),
        ),
        "review_gate": {
            "metric": "6H_MATURE_COMPLETE_ROWS",
            "minimum_rows_per_arm": MIN_REVIEW_ROWS_PER_ARM,
            "turning_buy_rows": turning_6h,
            "control_rows": control_6h,
            "met": review_gate_met,
            "promotion_authorized": False,
        },
        "interpretation": {
            "flow_is_incremental_evidence_hypothesis": True,
            "literal_capital_flow_claim": False,
            "same_cohort_threshold_tuning_allowed": False,
            "automatic_buy_sell_signal": False,
            "promotion_requires_separate_review": True,
        },
        "rows": joined,
        **SAFETY,
    }
    result["evaluation_sha256"] = _sha(result)
    return result


def validate_evaluation(row: Mapping[str, Any]) -> None:
    if row.get("model") != MODEL or row.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("FLOW_EVALUATOR_SCHEMA_INVALID")
    if row.get("decision_authority") != "NONE":
        raise ValueError("FLOW_EVALUATOR_AUTHORITY_INVALID")
    if row.get("new_scheduler") is not False or row.get("new_market_request") is not False:
        raise ValueError("FLOW_EVALUATOR_RESOURCE_BOUNDARY_INVALID")
    if row.get("automatic_promotion") is not False:
        raise ValueError("FLOW_EVALUATOR_PROMOTION_INVALID")
    gate = row.get("review_gate") if isinstance(row.get("review_gate"), Mapping) else {}
    if gate.get("promotion_authorized") is not False:
        raise ValueError("FLOW_EVALUATOR_GATE_PROMOTION_INVALID")
    if not isinstance(row.get("evaluation_sha256"), str) or len(str(row.get("evaluation_sha256"))) != 64:
        raise ValueError("FLOW_EVALUATOR_HASH_INVALID")


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "HORIZONS",
    "HIT_THRESHOLDS_PCT",
    "PRIMARY_REVIEW_HORIZON",
    "MIN_REVIEW_ROWS_PER_ARM",
    "TURNING_BUY",
    "CONTROL_LABEL",
    "SAFETY",
    "evaluate_forward_cohort",
    "validate_evaluation",
]
