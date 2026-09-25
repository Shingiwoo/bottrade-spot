from __future__ import annotations

"""F2 A3.1 Expected Move PRECALIBRATION.

Consumes only a frozen F1 causal feature snapshot. It does not read A2 outcomes,
PAPER lifecycle, current market data, or any post-decision source. The output is
research-only decision evidence for later calibration.
"""

from copy import deepcopy
import hashlib
import json
import math
from typing import Any, Mapping

MODEL = "SPOT_V4_EXPECTED_MOVE_RESEARCH_V1"
SCHEMA_VERSION = "1.0.0"
MODE = "PRECALIBRATION"
F1_MODEL = "SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1"
LANE_WINDOWS = {
    "FAST": "0-6H",
    "MEDIUM": "~1-2D",
    "SWING": "<=7D",
}
MINIMUM_EDGE_PCT = 4.0

MUTATION_CONTRACT = {
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "automatic_promotion": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}

MAGNITUDE_BUCKETS = (
    ("NORMAL", 5.0, 15.0),
    ("STRONG", 15.0, 30.0),
    ("MAJOR", 30.0, 50.0),
    ("EXTREME", 50.0, 100.0),
    ("PARABOLIC", 100.0, 300.0),
    ("HYPER", 300.0, 1000.0),
    ("LSK_CLASS", 1000.0, float("inf")),
)


def _canonical_hash(value: Mapping[str, Any]) -> str:
    raw = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _num(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _positive(value: Any) -> float | None:
    result = _num(value)
    return result if result is not None and result > 0 else None


def _pct(start: float | None, end: float | None) -> float | None:
    if start in (None, 0) or end is None:
        return None
    return round((end / start - 1.0) * 100.0, 8)


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    values = sorted(values)
    pos = (len(values) - 1) * p
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return values[lo]
    frac = pos - lo
    return values[lo] * (1.0 - frac) + values[hi] * frac


def _bucket(value: float | None) -> str | None:
    if value is None:
        return None
    for name, lo, hi in MAGNITUDE_BUCKETS:
        if value >= lo and value < hi:
            return name
    return None


def _tf(snapshot: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    technical = snapshot.get("technical_smc")
    if not isinstance(technical, Mapping):
        return {}
    tfs = technical.get("timeframes")
    if not isinstance(tfs, Mapping):
        return {}
    value = tfs.get(name)
    return value if isinstance(value, Mapping) else {}


def _continuation(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    evidence: list[dict[str, Any]] = []
    score = 0

    def add(code: str, value: Any, contribution: int) -> None:
        nonlocal score
        score += contribution
        evidence.append({"code": code, "value": value, "contribution": contribution})

    t15 = _tf(snapshot, "15M")
    t1h = _tf(snapshot, "1H")
    t4h = _tf(snapshot, "4H")

    accept = t15.get("acceptance_inputs") if isinstance(t15.get("acceptance_inputs"), Mapping) else {}
    if accept.get("ema13_acceptance_4_to_6_input") is True:
        add("EMA13_ACCEPTANCE_15M", True, 1)

    for name, tf in (("1H", t1h), ("4H", t4h)):
        indicators = tf.get("indicators") if isinstance(tf.get("indicators"), Mapping) else {}
        p13 = _num(indicators.get("price_vs_ema13_pct"))
        p21 = _num(indicators.get("price_vs_ema21_pct"))
        if p13 is not None:
            add(f"PRICE_VS_EMA13_{name}", p13, 1 if p13 > 0 else -1)
        if p21 is not None:
            add(f"PRICE_VS_EMA21_{name}", p21, 1 if p21 > 0 else -1)
        structure = tf.get("structure_inputs") if isinstance(tf.get("structure_inputs"), Mapping) else {}
        if structure.get("higher_high_input") is True or structure.get("higher_low_input") is True:
            add(f"UP_STRUCTURE_{name}", True, 1)
        if structure.get("bos_down_input") is True:
            add(f"BOS_DOWN_{name}", True, -2)

    rs = snapshot.get("relative_strength_vs_btc")
    rs = rs if isinstance(rs, Mapping) else {}
    rs_map = rs.get("rs_coin_minus_btc_pct")
    rs_map = rs_map if isinstance(rs_map, Mapping) else {}
    for horizon in ("1h", "4h"):
        value = _num(rs_map.get(horizon))
        if value is not None:
            add(f"RS_{horizon.upper()}", value, 1 if value > 0 else -1)

    stage = snapshot.get("candidate_stage_inputs")
    stage = stage if isinstance(stage, Mapping) else {}
    velocity = _num(stage.get("return_1h_pct"))
    if velocity is not None:
        add("VELOCITY_1H", velocity, 1 if velocity > 0 else -1)
    rvol = _num(stage.get("volume_acceleration_1h"))
    if rvol is not None and rvol > 1.0:
        add("RVOL_1H_GT_1", rvol, 1)

    if score >= 5:
        state = "STRONG"
    elif score >= 2:
        state = "POSITIVE"
    elif score >= -1:
        state = "MIXED"
    else:
        state = "WEAK"

    return {
        "model": "PRECALIBRATION_MECHANICAL_CONTINUATION_V1",
        "score": score,
        "state": state,
        "calibrated": False,
        "evidence": evidence,
    }


def _capacity(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    capacity = snapshot.get("structural_capacity")
    capacity = capacity if isinstance(capacity, Mapping) else {}
    room = capacity.get("room_pct")
    room = room if isinstance(room, Mapping) else {}

    sources: list[dict[str, Any]] = []
    for key in ("to_24h_high", "to_7d_high", "to_30d_high"):
        value = _positive(room.get(key))
        if value is not None:
            sources.append({"source": f"STRUCTURAL_ROOM:{key}", "pct": value})

    for tf_name in ("15M", "1H", "4H"):
        tf = _tf(snapshot, tf_name)
        vol = tf.get("volatility_inputs") if isinstance(tf.get("volatility_inputs"), Mapping) else {}
        value = _positive(vol.get("recent_20bar_range_pct"))
        if value is not None:
            sources.append({"source": f"RECENT_RANGE_20BAR:{tf_name}", "pct": value})

    values = [float(x["pct"]) for x in sources]
    q25 = _percentile(values, 0.25)
    q50 = _percentile(values, 0.50)
    q75 = _percentile(values, 0.75)

    if q25 is None:
        base = primary = stretch = None
    else:
        base = round(max(MINIMUM_EDGE_PCT, q25), 8)
        primary = round(max(base, q50 if q50 is not None else base), 8)
        stretch = round(max(primary, q75 if q75 is not None else primary), 8)

    d1 = _tf(snapshot, "D1")
    d1_vol = d1.get("volatility_inputs") if isinstance(d1.get("volatility_inputs"), Mapping) else {}
    d1_context = _positive(d1_vol.get("recent_20bar_range_pct"))

    return {
        "case_source_policy": "ROW_LOCAL_CAUSAL_STRUCTURAL_ROOM_PLUS_RECENT_RANGE_QUARTILES_V1",
        "sources": sources,
        "source_count": len(sources),
        "base_case_pct": base,
        "primary_case_pct": primary,
        "stretch_case_pct": stretch,
        "d1_historical_extreme_context_pct": d1_context,
        "d1_used_in_case_quantiles": False,
    }


def _structural_targets(snapshot: Mapping[str, Any]) -> list[dict[str, Any]]:
    capacity = snapshot.get("structural_capacity")
    capacity = capacity if isinstance(capacity, Mapping) else {}
    current = _num(capacity.get("current_price"))
    highs = capacity.get("prior_highs")
    highs = highs if isinstance(highs, Mapping) else {}
    out = []
    for name, price_raw in highs.items():
        price = _num(price_raw)
        room = _pct(current, price) if current is not None and price is not None else None
        out.append(
            {
                "source": str(name),
                "price": price,
                "room_pct": room,
                "above_current": bool(room is not None and room > 0),
            }
        )
    out.sort(key=lambda x: (x["room_pct"] is None, x["room_pct"] if x["room_pct"] is not None else 10**30))
    return out


def build_expected_move(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    if snapshot.get("model") != F1_MODEL:
        raise ValueError("F2_F1_MODEL_INVALID")
    authority = snapshot.get("authority")
    authority = authority if isinstance(authority, Mapping) else {}
    if authority.get("future_data_read") is not False:
        raise ValueError("F2_F1_FUTURE_DATA_FLAG_INVALID")
    if authority.get("outcome_source_read") is not False:
        raise ValueError("F2_F1_OUTCOME_FLAG_INVALID")

    decision = snapshot.get("decision")
    decision = decision if isinstance(decision, Mapping) else {}
    lane = str(decision.get("lane") or "").upper()
    if lane not in LANE_WINDOWS:
        raise ValueError("F2_LANE_INVALID")

    feature_hash = str(snapshot.get("feature_snapshot_sha256") or "")
    if len(feature_hash) != 64:
        raise ValueError("F2_FEATURE_HASH_INVALID")

    capacity = _capacity(snapshot)
    continuation = _continuation(snapshot)
    cases = [capacity.get("base_case_pct"), capacity.get("primary_case_pct"), capacity.get("stretch_case_pct")]
    magnitude_candidates = []
    for value in cases:
        name = _bucket(_num(value))
        if name and name not in magnitude_candidates:
            magnitude_candidates.append(name)

    structural_targets = _structural_targets(snapshot)
    available_categories = 0
    available_categories += int(capacity["source_count"] >= 3)
    available_categories += int(snapshot.get("technical_smc", {}).get("status") == "COMPLETE")
    available_categories += int(snapshot.get("relative_strength_vs_btc", {}).get("status") == "COMPLETE")
    available_categories += int(_num(snapshot.get("candidate_stage_inputs", {}).get("return_1h_pct")) is not None)
    available_categories += int(_num(snapshot.get("candidate_stage_inputs", {}).get("volume_acceleration_1h")) is not None)
    liquidity = snapshot.get("structural_capacity", {}).get("canonical_decision_liquidity", {})
    available_categories += int(isinstance(liquidity, Mapping) and _num(liquidity.get("spread_pct")) is not None)

    evidence_quality = "MEDIUM" if available_categories >= 5 else "LOW"

    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "mode": MODE,
        "identity": deepcopy(dict(snapshot.get("identity") or {})),
        "lane": lane,
        "expected_window": LANE_WINDOWS[lane],
        "minimum_edge_pct": MINIMUM_EDGE_PCT,
        "minimum_edge_policy": "A1_ANALYTICAL_FLOOR_ONLY_PRECALIBRATION",
        "risk_adjusted_2r_recomputed": False,
        "risk_adjusted_2r_reason": "F2_CONSUMES_F1_ONLY_AND_F1_DOES_NOT_CARRY_CANONICAL_INVALIDATION_RISK",
        "base_case_pct": capacity.get("base_case_pct"),
        "primary_case_pct": capacity.get("primary_case_pct"),
        "stretch_case_pct": capacity.get("stretch_case_pct"),
        "magnitude_candidates": magnitude_candidates,
        "structural_target_evidence": structural_targets,
        "continuation_capacity": continuation,
        "evidence_quality": evidence_quality,
        "evidence_quality_cap": "MEDIUM_UNTIL_H7_CALIBRATION",
        "capacity_evidence": capacity,
        "historical_calibration": {
            "status": "NOT_AVAILABLE_PRECALIBRATION",
            "ref": None,
            "a2_outcomes_used_for_prediction": False,
            "h7_required_for_calibrated_cases": True,
        },
        "provenance": {
            "feature_snapshot_sha256": feature_hash,
            "feature_cutoff_at": decision.get("feature_cutoff_at"),
            "decision_at": decision.get("decision_at"),
            "source_f1_model": F1_MODEL,
            "future_data_read": False,
            "outcome_source_read": False,
            "paper_lifecycle_read": False,
            "current_market_read": False,
        },
        "authority": {
            **MUTATION_CONTRACT,
            "research_only": True,
        },
    }
    result["expected_move_sha256"] = _canonical_hash(result)
    return result


def validate_expected_move(row: Mapping[str, Any]) -> None:
    if row.get("model") != MODEL or row.get("schema_version") != SCHEMA_VERSION or row.get("mode") != MODE:
        raise ValueError("F2_SCHEMA_INVALID")
    if row.get("lane") not in LANE_WINDOWS:
        raise ValueError("F2_LANE_INVALID")
    authority = row.get("authority")
    authority = authority if isinstance(authority, Mapping) else {}
    if authority.get("decision_authority") != "NONE":
        raise ValueError("F2_AUTHORITY_INVALID")
    provenance = row.get("provenance")
    provenance = provenance if isinstance(provenance, Mapping) else {}
    if provenance.get("future_data_read") is not False or provenance.get("outcome_source_read") is not False:
        raise ValueError("F2_CAUSALITY_INVALID")
    base = _num(row.get("base_case_pct"))
    primary = _num(row.get("primary_case_pct"))
    stretch = _num(row.get("stretch_case_pct"))
    if None not in (base, primary, stretch) and not (base >= MINIMUM_EDGE_PCT and base <= primary <= stretch):
        raise ValueError("F2_CASE_ORDER_INVALID")
    if len(str(row.get("expected_move_sha256") or "")) != 64:
        raise ValueError("F2_HASH_INVALID")


__all__ = [
    "MODEL", "SCHEMA_VERSION", "MODE", "LANE_WINDOWS", "MINIMUM_EDGE_PCT",
    "build_expected_move", "validate_expected_move"
]
