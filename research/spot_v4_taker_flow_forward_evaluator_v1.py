#!/usr/bin/env python3
from __future__ import annotations

"""Spot V4 Taker Flow Forward Evaluator V1.

Research-only evaluator joining:
- frozen causal feature snapshots carrying BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1,
- A2 raw multi-horizon market-path outcomes,
- optional R4 exact TP1_FIRST / STOP_FIRST outcomes.

The evaluator is descriptive only. It does not tune thresholds, write READY,
or feed outcomes back into BS decisions.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
import math
from pathlib import Path
import statistics
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_TAKER_FLOW_FORWARD_EVALUATOR_V1"
SCHEMA_VERSION = "1.0.0"

EXPECTED_SNAPSHOT_MODEL = "SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1"
EXPECTED_SNAPSHOT_SCHEMA = "1.1.0"
EXPECTED_FLOW_MODEL = "BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1"
EXPECTED_FLOW_SCHEMA = "1.0.0"
EXPECTED_A2_MODEL = "SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1"
EXPECTED_A2_SCHEMA = "1.0.0"
EXPECTED_R4_MODEL = "SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1"

PRIMARY_FLOW_STATE = "TURNING_BUY_AGGRESSION"
REQUESTED_HORIZONS = ("2h", "6h", "12h")
EVALUATION_THRESHOLDS_PCT = (4.0, 8.0, 10.0)
REVIEW_GATE_PER_PRIMARY_ARM = 30

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_FEATURE_SNAPSHOTS = (
    APP_ROOT / "research/spot_v4_causal_feature_snapshot_v1/feature_snapshots.jsonl"
)
DEFAULT_A2_DATASET = (
    APP_ROOT / "research/spot_v4_multi_horizon_outcome_dataset_v1/dataset.jsonl"
)
DEFAULT_R4_TERMINAL_DIR = (
    APP_ROOT / "research/spot_v4_r4_exact_forward_outcome_adjudicator_v1/terminal"
)
DEFAULT_STATE_ROOT = APP_ROOT / "research/spot_v4_taker_flow_forward_evaluator_v1"

SAFETY = {
    "research_only": True,
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "automatic_promotion": False,
    "threshold_tuning": False,
    "outcome_feedback_to_bs": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "new_market_request": False,
    "new_scheduler": False,
}


def _dt(value: Any) -> datetime | None:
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
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _median(values: Iterable[float | None]) -> float | None:
    clean = [float(x) for x in values if x is not None and math.isfinite(float(x))]
    return round(statistics.median(clean), 8) if clean else None


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        value = json.loads(line)
        if isinstance(value, Mapping):
            rows.append(dict(value))
    return rows


def _read_json_dir(path: Path) -> list[dict[str, Any]]:
    if not path.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    for item in sorted(path.glob("*.json")):
        try:
            value = json.loads(item.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(value, Mapping):
            rows.append(dict(value))
    return rows


def _identity_tuple(row: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    identity = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
    return (
        str(identity.get("signal_id") or ""),
        str(identity.get("opportunity_id") or ""),
        str(identity.get("generation_id") or ""),
        str(identity.get("plan_hash") or ""),
        str(identity.get("symbol") or "").upper(),
    )


def _a2_identity_tuple(row: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    return _identity_tuple(row)


def _r4_identity_tuple(row: Mapping[str, Any]) -> tuple[str, str, str, str]:
    return (
        str(row.get("signal_id") or ""),
        str(row.get("opportunity_id") or ""),
        str(row.get("generation_id") or ""),
        str(row.get("signal_plan_hash") or ""),
    )


def _snapshot_r4_identity_tuple(row: Mapping[str, Any]) -> tuple[str, str, str, str]:
    identity = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
    return (
        str(identity.get("signal_id") or ""),
        str(identity.get("opportunity_id") or ""),
        str(identity.get("generation_id") or ""),
        str(identity.get("plan_hash") or ""),
    )


def validate_snapshot(snapshot: Mapping[str, Any]) -> None:
    if snapshot.get("model") != EXPECTED_SNAPSHOT_MODEL:
        raise ValueError("FLOW_EVAL_SNAPSHOT_MODEL_INVALID")
    if snapshot.get("schema_version") != EXPECTED_SNAPSHOT_SCHEMA:
        raise ValueError("FLOW_EVAL_SNAPSHOT_SCHEMA_NOT_1_1")
    identity = snapshot.get("identity") if isinstance(snapshot.get("identity"), Mapping) else {}
    if not all(str(identity.get(field) or "") for field in ("signal_id", "opportunity_id", "generation_id", "plan_hash", "symbol")):
        raise ValueError("FLOW_EVAL_SNAPSHOT_IDENTITY_INCOMPLETE")
    decision = snapshot.get("decision") if isinstance(snapshot.get("decision"), Mapping) else {}
    if _dt(decision.get("decision_at")) is None:
        raise ValueError("FLOW_EVAL_DECISION_AT_INVALID")
    authority = snapshot.get("authority") if isinstance(snapshot.get("authority"), Mapping) else {}
    if authority.get("decision_authority") != "NONE":
        raise ValueError("FLOW_EVAL_SNAPSHOT_AUTHORITY_INVALID")
    if authority.get("future_data_read") is not False:
        raise ValueError("FLOW_EVAL_SNAPSHOT_FUTURE_DATA_INVALID")

    flow = (
        snapshot.get("spot_taker_flow_evidence")
        if isinstance(snapshot.get("spot_taker_flow_evidence"), Mapping)
        else {}
    )
    if flow.get("model") != EXPECTED_FLOW_MODEL or flow.get("schema_version") != EXPECTED_FLOW_SCHEMA:
        raise ValueError("FLOW_EVAL_FLOW_CONTRACT_INVALID")
    provenance = flow.get("provenance") if isinstance(flow.get("provenance"), Mapping) else {}
    if provenance.get("closed_bar_only") is not True or provenance.get("future_data_read") is not False:
        raise ValueError("FLOW_EVAL_FLOW_CAUSALITY_INVALID")
    if flow.get("decision_authority") != "NONE":
        raise ValueError("FLOW_EVAL_FLOW_AUTHORITY_INVALID")
    if flow.get("new_market_request") is not False:
        raise ValueError("FLOW_EVAL_FLOW_RESOURCE_BOUNDARY_INVALID")
    if str(flow.get("symbol") or "").upper() != str(identity.get("symbol") or "").upper():
        raise ValueError("FLOW_EVAL_FLOW_SYMBOL_MISMATCH")
    if _dt(provenance.get("decision_at")) != _dt(decision.get("decision_at")):
        raise ValueError("FLOW_EVAL_FLOW_DECISION_MISMATCH")


def validate_a2(row: Mapping[str, Any]) -> None:
    if row.get("model") != EXPECTED_A2_MODEL or row.get("schema_version") != EXPECTED_A2_SCHEMA:
        raise ValueError("FLOW_EVAL_A2_CONTRACT_INVALID")
    identity = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
    if not all(str(identity.get(field) or "") for field in ("signal_id", "opportunity_id", "generation_id", "plan_hash", "symbol")):
        raise ValueError("FLOW_EVAL_A2_IDENTITY_INCOMPLETE")
    source = row.get("outcome_source") if isinstance(row.get("outcome_source"), Mapping) else {}
    if source.get("closed_bar_only") is not True or source.get("exit_policy_independent") is not True:
        raise ValueError("FLOW_EVAL_A2_SOURCE_INVALID")


def _unique_index(
    rows: Iterable[Mapping[str, Any]],
    key_fn,
    *,
    label: str,
) -> dict[tuple[Any, ...], dict[str, Any]]:
    out: dict[tuple[Any, ...], dict[str, Any]] = {}
    for raw in rows:
        row = dict(raw)
        key = key_fn(row)
        if not key or any(part == "" for part in key):
            continue
        if key in out:
            raise ValueError(f"FLOW_EVAL_DUPLICATE_{label}_IDENTITY")
        out[key] = row
    return out


def _flow_metric(
    flow: Mapping[str, Any],
    window: str,
    field: str,
) -> float | None:
    windows = flow.get("windows") if isinstance(flow.get("windows"), Mapping) else {}
    payload = windows.get(window) if isinstance(windows.get(window), Mapping) else {}
    return _num(payload.get(field))


def _extract_context(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    decision = snapshot.get("decision") if isinstance(snapshot.get("decision"), Mapping) else {}
    rs = (
        snapshot.get("relative_strength_vs_btc")
        if isinstance(snapshot.get("relative_strength_vs_btc"), Mapping)
        else {}
    )
    rs_values = rs.get("rs_coin_minus_btc_pct") if isinstance(rs.get("rs_coin_minus_btc_pct"), Mapping) else {}
    capacity = snapshot.get("structural_capacity") if isinstance(snapshot.get("structural_capacity"), Mapping) else {}
    room = capacity.get("room_pct") if isinstance(capacity.get("room_pct"), Mapping) else {}
    technical = snapshot.get("technical_smc") if isinstance(snapshot.get("technical_smc"), Mapping) else {}
    tfs = technical.get("timeframes") if isinstance(technical.get("timeframes"), Mapping) else {}
    tf15 = tfs.get("15M") if isinstance(tfs.get("15M"), Mapping) else {}
    tf5 = tfs.get("5M") if isinstance(tfs.get("5M"), Mapping) else {}
    tf1h = tfs.get("1H") if isinstance(tfs.get("1H"), Mapping) else {}

    return {
        "lane": str(decision.get("lane") or ""),
        "strategy": decision.get("strategy"),
        "profile": decision.get("profile"),
        "rs_15m_pct": _num(rs_values.get("15m")),
        "rs_1h_pct": _num(rs_values.get("1h")),
        "room_to_24h_high_pct": _num(room.get("to_24h_high")),
        "room_to_7d_high_pct": _num(room.get("to_7d_high")),
        "structure_15m": {
            "bos_up_input": (tf15.get("structure_inputs") or {}).get("bos_up_input")
            if isinstance(tf15.get("structure_inputs"), Mapping)
            else None,
            "reclaim_prior_high_input": (tf15.get("acceptance_inputs") or {}).get("reclaim_prior_high_input")
            if isinstance(tf15.get("acceptance_inputs"), Mapping)
            else None,
        },
        "structure_5m": {
            "bos_up_input": (tf5.get("structure_inputs") or {}).get("bos_up_input")
            if isinstance(tf5.get("structure_inputs"), Mapping)
            else None,
            "reclaim_prior_high_input": (tf5.get("acceptance_inputs") or {}).get("reclaim_prior_high_input")
            if isinstance(tf5.get("acceptance_inputs"), Mapping)
            else None,
        },
        "structure_1h": {
            "bos_up_input": (tf1h.get("structure_inputs") or {}).get("bos_up_input")
            if isinstance(tf1h.get("structure_inputs"), Mapping)
            else None,
        },
    }


def build_evaluation_rows(
    *,
    snapshots: Iterable[Mapping[str, Any]],
    a2_rows: Iterable[Mapping[str, Any]],
    r4_rows: Iterable[Mapping[str, Any]] = (),
    activation_at: datetime,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Join frozen pre-outcome flow evidence to exact post-decision outcomes."""
    if activation_at.tzinfo is None:
        activation_at = activation_at.replace(tzinfo=UTC)
    activation_at = activation_at.astimezone(UTC)

    a2_list = [dict(row) for row in a2_rows]
    for row in a2_list:
        validate_a2(row)
    a2_index = _unique_index(a2_list, _a2_identity_tuple, label="A2")

    r4_list = [
        dict(row)
        for row in r4_rows
        if row.get("model") == EXPECTED_R4_MODEL
        and row.get("terminal_immutable") is True
    ]
    r4_index = _unique_index(r4_list, _r4_identity_tuple, label="R4")
    r4_by_signal = {
        str(row.get("signal_id") or ""): row
        for row in r4_list
        if str(row.get("signal_id") or "")
    }

    exclusions: Counter[str] = Counter()
    out: list[dict[str, Any]] = []

    for raw in snapshots:
        snapshot = dict(raw)
        try:
            validate_snapshot(snapshot)
        except ValueError as exc:
            exclusions[str(exc)] += 1
            continue

        decision = snapshot.get("decision") if isinstance(snapshot.get("decision"), Mapping) else {}
        decision_at = _dt(decision.get("decision_at"))
        assert decision_at is not None
        if decision_at < activation_at:
            exclusions["PRE_ACTIVATION_SNAPSHOT"] += 1
            continue

        key = _identity_tuple(snapshot)
        a2 = a2_index.get(key)
        if a2 is None:
            exclusions["A2_EXACT_OUTCOME_MISSING"] += 1
            continue

        a2_decision = a2.get("decision") if isinstance(a2.get("decision"), Mapping) else {}
        if _dt(a2_decision.get("ready_at")) != decision_at:
            exclusions["A2_DECISION_CUTOFF_MISMATCH"] += 1
            continue

        flow = snapshot["spot_taker_flow_evidence"]
        transition = flow.get("transition") if isinstance(flow.get("transition"), Mapping) else {}
        acceleration = flow.get("acceleration") if isinstance(flow.get("acceleration"), Mapping) else {}
        persistence = flow.get("persistence") if isinstance(flow.get("persistence"), Mapping) else {}

        r4_key = _snapshot_r4_identity_tuple(snapshot)
        r4 = r4_index.get(r4_key)
        r4_state: str | None = None
        if r4 is not None:
            if _dt(r4.get("decision_at")) != decision_at:
                exclusions["R4_DECISION_CUTOFF_MISMATCH"] += 1
            elif r4.get("outcome_state") in {"TP1_FIRST", "STOP_FIRST", "AMBIGUOUS"}:
                r4_state = str(r4.get("outcome_state"))
        elif key[0] in r4_by_signal:
            exclusions["R4_SIGNAL_PRESENT_EXACT_IDENTITY_MISMATCH"] += 1

        row: dict[str, Any] = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "identity": dict(snapshot["identity"]),
            "decision_at": _iso(decision_at),
            "activation_at": _iso(activation_at),
            "flow_state": transition.get("flow_state_research"),
            "turning_buy_aggression_candidate": transition.get(
                "turning_buy_aggression_candidate"
            ),
            "flow_features": {
                "imbalance_5m": _flow_metric(flow, "5m", "taker_imbalance_pct"),
                "imbalance_15m": _flow_metric(flow, "15m", "taker_imbalance_pct"),
                "imbalance_30m": _flow_metric(flow, "30m", "taker_imbalance_pct"),
                "imbalance_1h": _flow_metric(flow, "1h", "taker_imbalance_pct"),
                "imbalance_5m_vs_15m": _num(
                    acceleration.get("imbalance_5m_vs_15m")
                ),
                "imbalance_15m_vs_30m": _num(
                    acceleration.get("imbalance_15m_vs_30m")
                ),
                "imbalance_30m_vs_1h": _num(
                    acceleration.get("imbalance_30m_vs_1h")
                ),
                "positive_flow_bars": persistence.get("positive_flow_bars"),
                "negative_flow_bars": persistence.get("negative_flow_bars"),
                "flow_sign_changes": persistence.get("flow_sign_changes"),
            },
            "context": _extract_context(snapshot),
            "a2_row_sha256": a2.get("row_sha256"),
            "a2_available_age_hours": _num(a2.get("available_age_hours")),
            "a2_horizons": a2.get("horizons") if isinstance(a2.get("horizons"), Mapping) else {},
            "a2_thresholds": a2.get("thresholds") if isinstance(a2.get("thresholds"), Mapping) else {},
            "r4_outcome_state": r4_state,
            "r4_registration_sha256": r4.get("registration_sha256") if r4 else None,
            "used_for_decision": False,
            **SAFETY,
        }
        row["evaluation_row_sha256"] = _sha(row)
        out.append(row)

    out.sort(
        key=lambda row: (
            str(row.get("decision_at") or ""),
            str((row.get("identity") or {}).get("signal_id") or ""),
        )
    )
    return out, dict(sorted(exclusions.items()))


def _horizon_summary(rows: list[Mapping[str, Any]], label: str) -> dict[str, Any]:
    has_source = any(
        isinstance(row.get("a2_horizons"), Mapping)
        and isinstance(row["a2_horizons"].get(label), Mapping)
        for row in rows
    )
    if not has_source:
        return {
            "status": "SOURCE_HORIZON_UNAVAILABLE",
            "horizon": label,
            "mature_complete_count": 0,
            "median_mfe_pct": None,
            "median_mae_pct": None,
            "threshold_hit_rate_pct": {
                "plus_4pct": None,
                "plus_8pct": None,
                "plus_10pct": None,
            },
            "note": "NO_SUBSTITUTION_WITH_NEAREST_HORIZON",
        }

    mature: list[Mapping[str, Any]] = []
    for row in rows:
        horizons = row.get("a2_horizons") if isinstance(row.get("a2_horizons"), Mapping) else {}
        payload = horizons.get(label) if isinstance(horizons.get(label), Mapping) else {}
        if payload.get("state") == "MATURE_COMPLETE" and payload.get("data_complete") is True:
            mature.append(payload)

    result = {
        "status": "READY" if mature else "WAIT_MATURITY",
        "horizon": label,
        "mature_complete_count": len(mature),
        "median_mfe_pct": _median(_num(x.get("mfe_pct")) for x in mature),
        "median_mae_pct": _median(_num(x.get("mae_pct")) for x in mature),
        "threshold_hit_rate_pct": {},
    }
    for threshold in EVALUATION_THRESHOLDS_PCT:
        mfe = [_num(x.get("mfe_pct")) for x in mature]
        eligible = [value for value in mfe if value is not None]
        hits = sum(value >= threshold for value in eligible)
        rate = round(100.0 * hits / len(eligible), 6) if eligible else None
        result["threshold_hit_rate_pct"][f"plus_{int(threshold)}pct"] = rate
    return result


def _time_to_plus4(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    values: list[float] = []
    hit_count = 0
    pending = 0
    not_hit = 0
    for row in rows:
        thresholds = row.get("a2_thresholds") if isinstance(row.get("a2_thresholds"), Mapping) else {}
        plus4 = thresholds.get("plus_4pct") if isinstance(thresholds.get("plus_4pct"), Mapping) else {}
        status = str(plus4.get("status") or "")
        if status == "HIT":
            hit_count += 1
            value = _num(plus4.get("time_to_hit_bar_close_min"))
            if value is not None:
                values.append(value)
        elif status == "NOT_HIT_7D":
            not_hit += 1
        else:
            pending += 1
    return {
        "hit_count": hit_count,
        "not_hit_7d_count": not_hit,
        "pending_or_incomplete_count": pending,
        "median_time_to_plus_4_min": _median(values),
    }


def summarize_rows(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    materialized = [dict(row) for row in rows]
    flow_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in materialized:
        flow_groups[str(row.get("flow_state") or "UNKNOWN")].append(row)

    def group_summary(name: str, members: list[dict[str, Any]]) -> dict[str, Any]:
        r4 = Counter(
            str(row.get("r4_outcome_state") or "MISSING")
            for row in members
        )
        decisive = r4["TP1_FIRST"] + r4["STOP_FIRST"]
        contexts = [
            row.get("context") if isinstance(row.get("context"), Mapping) else {}
            for row in members
        ]
        return {
            "group": name,
            "row_count": len(members),
            "review_gate_rows": REVIEW_GATE_PER_PRIMARY_ARM,
            "review_gate_met": len(members) >= REVIEW_GATE_PER_PRIMARY_ARM,
            "horizons": {
                label: _horizon_summary(members, label)
                for label in REQUESTED_HORIZONS
            },
            "time_to_plus_4": _time_to_plus4(members),
            "r4": {
                "exact_terminal_count": decisive + r4["AMBIGUOUS"],
                "tp1_first": r4["TP1_FIRST"],
                "stop_first": r4["STOP_FIRST"],
                "ambiguous": r4["AMBIGUOUS"],
                "missing": r4["MISSING"],
                "decisive_count": decisive,
                "tp1_first_rate_pct": (
                    round(100.0 * r4["TP1_FIRST"] / decisive, 6)
                    if decisive
                    else None
                ),
            },
            "context_descriptives": {
                "median_rs_15m_pct": _median(_num(x.get("rs_15m_pct")) for x in contexts),
                "median_rs_1h_pct": _median(_num(x.get("rs_1h_pct")) for x in contexts),
                "median_room_to_24h_high_pct": _median(
                    _num(x.get("room_to_24h_high_pct")) for x in contexts
                ),
                "lane_counts": dict(sorted(Counter(str(x.get("lane") or "UNKNOWN") for x in contexts).items())),
                "strategy_counts": dict(sorted(Counter(str(x.get("strategy") or "UNKNOWN") for x in contexts).items())),
            },
        }

    all_summary = group_summary("ALL_FLOW_STATES", materialized)
    groups = [
        group_summary(name, members)
        for name, members in sorted(flow_groups.items())
    ]

    turning = flow_groups.get(PRIMARY_FLOW_STATE, [])
    control = [
        row
        for row in materialized
        if str(row.get("flow_state") or "") != PRIMARY_FLOW_STATE
    ]
    turning_summary = group_summary(PRIMARY_FLOW_STATE, turning)
    control_summary = group_summary("NON_TURNING_BUY_CONTROL", control)

    comparisons: dict[str, Any] = {
        "primary_state": PRIMARY_FLOW_STATE,
        "primary_count": len(turning),
        "control_count": len(control),
        "review_gate_per_arm": REVIEW_GATE_PER_PRIMARY_ARM,
        "review_ready": (
            len(turning) >= REVIEW_GATE_PER_PRIMARY_ARM
            and len(control) >= REVIEW_GATE_PER_PRIMARY_ARM
        ),
        "same_cohort_threshold_tuning": False,
        "promotion_decision": "NOT_AUTHORIZED",
        "horizon_deltas": {},
    }
    for label in REQUESTED_HORIZONS:
        primary_h = turning_summary["horizons"][label]
        control_h = control_summary["horizons"][label]
        entry: dict[str, Any] = {
            "primary_status": primary_h["status"],
            "control_status": control_h["status"],
        }
        for field in ("median_mfe_pct", "median_mae_pct"):
            p = _num(primary_h.get(field))
            c = _num(control_h.get(field))
            entry[f"{field}_delta"] = round(p - c, 8) if p is not None and c is not None else None
        for threshold in ("plus_4pct", "plus_8pct", "plus_10pct"):
            p = _num((primary_h.get("threshold_hit_rate_pct") or {}).get(threshold))
            c = _num((control_h.get("threshold_hit_rate_pct") or {}).get(threshold))
            entry[f"{threshold}_hit_rate_pp_delta"] = (
                round(p - c, 6) if p is not None and c is not None else None
            )
        comparisons["horizon_deltas"][label] = entry

    cells: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in materialized:
        context = row.get("context") if isinstance(row.get("context"), Mapping) else {}
        cell = "|".join(
            (
                str(row.get("flow_state") or "UNKNOWN"),
                str(context.get("lane") or "UNKNOWN"),
                str(context.get("strategy") or "UNKNOWN"),
            )
        )
        cells[cell].append(row)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "row_count": len(materialized),
        "flow_state_counts": dict(
            sorted(Counter(str(row.get("flow_state") or "UNKNOWN") for row in materialized).items())
        ),
        "requested_horizons": list(REQUESTED_HORIZONS),
        "evaluation_thresholds_pct": list(EVALUATION_THRESHOLDS_PCT),
        "overall": all_summary,
        "flow_state_groups": groups,
        "primary_vs_control": comparisons,
        "lane_strategy_decomposition": [
            group_summary(cell, members)
            for cell, members in sorted(cells.items())
        ],
        "interpretation": {
            "descriptive_only": True,
            "causal_effect_claim": False,
            "statistical_significance_claim": False,
            "2h_mfe_mae_substitution_allowed": False,
            "threshold_search_performed": False,
            "outcome_feedback_to_bs": False,
        },
        **SAFETY,
    }


def evaluate(
    *,
    snapshots: Iterable[Mapping[str, Any]],
    a2_rows: Iterable[Mapping[str, Any]],
    r4_rows: Iterable[Mapping[str, Any]],
    activation_at: datetime,
) -> dict[str, Any]:
    rows, exclusions = build_evaluation_rows(
        snapshots=snapshots,
        a2_rows=a2_rows,
        r4_rows=r4_rows,
        activation_at=activation_at,
    )
    summary = summarize_rows(rows)
    if not rows:
        status = "WAIT_FORWARD_CAUSAL_SNAPSHOT_V1_1"
    elif summary["primary_vs_control"]["review_ready"]:
        status = "READY_FOR_DESCRIPTIVE_REVIEW"
    else:
        status = "KEEP_COLLECTING_FORWARD_EVIDENCE"

    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "activation_at": _iso(activation_at),
        "eligible_evaluation_rows": len(rows),
        "exclusions": exclusions,
        "summary": summary,
        "review_gate": {
            "primary_state": PRIMARY_FLOW_STATE,
            "minimum_exact_rows_per_primary_arm": REVIEW_GATE_PER_PRIMARY_ARM,
            "promotion_gate": False,
            "same_cohort_threshold_tuning": False,
        },
        **SAFETY,
    }
    result["evaluation_sha256"] = _sha(result)
    result["_rows"] = rows
    return result


def _write_outputs(root: Path, result: Mapping[str, Any]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    rows = result.get("_rows") if isinstance(result.get("_rows"), list) else []
    with (root / "evaluation_rows.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    summary = {key: value for key, value in result.items() if key != "_rows"}
    (root / "latest_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--feature-snapshots", type=Path, default=DEFAULT_FEATURE_SNAPSHOTS)
    parser.add_argument("--a2-dataset", type=Path, default=DEFAULT_A2_DATASET)
    parser.add_argument("--r4-terminal-dir", type=Path, default=DEFAULT_R4_TERMINAL_DIR)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    parser.add_argument(
        "--activation-at",
        required=True,
        help="Forward activation watermark; pre-watermark snapshots are excluded.",
    )
    args = parser.parse_args()

    activation = _dt(args.activation_at)
    if activation is None:
        raise SystemExit("ACTIVATION_AT_INVALID")

    result = evaluate(
        snapshots=_read_jsonl(args.feature_snapshots),
        a2_rows=_read_jsonl(args.a2_dataset),
        r4_rows=_read_json_dir(args.r4_terminal_dir),
        activation_at=activation,
    )
    _write_outputs(args.state_root, result)
    printable = {key: value for key, value in result.items() if key != "_rows"}
    print(json.dumps(printable, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
