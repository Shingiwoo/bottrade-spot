from __future__ import annotations

"""F1 A3.0 causal feature snapshot.

Pure/data-only builder. Every market bar and carried canonical observation must
be at or before decision_at. No outcome, PAPER lifecycle, current-market
replacement, expected-move prediction, or trading decision is allowed here.
"""

from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
import math
from typing import Any, Iterable, Mapping

try:
    from . import binance_spot_taker_flow_evidence_v1 as TAKER_FLOW
except ImportError:
    import importlib.util
    from pathlib import Path
    import sys

    _flow_path = Path(__file__).with_name("binance_spot_taker_flow_evidence_v1.py")
    _flow_spec = importlib.util.spec_from_file_location(
        "spot_v4_binance_spot_taker_flow_evidence_v1_for_causal_snapshot",
        _flow_path,
    )
    if _flow_spec is None or _flow_spec.loader is None:
        raise RuntimeError("TAKER_FLOW_MODULE_LOAD_FAILED")
    TAKER_FLOW = importlib.util.module_from_spec(_flow_spec)
    sys.modules[_flow_spec.name] = TAKER_FLOW
    _flow_spec.loader.exec_module(TAKER_FLOW)

MODEL = "SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1"
SCHEMA_VERSION = "1.1.0"
SOP_COMPATIBLE_PACKET = "SOP_ANALYSIS_DATA_PACKET_V2@2.2.0"
LANES = {"FAST", "MEDIUM", "SWING"}
TF_ORDER = ("W1", "D1", "12H", "8H", "6H", "4H", "1H", "15M", "5M")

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


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _float(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _canonical_hash(value: Mapping[str, Any]) -> str:
    raw = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _pct(start: float | None, end: float | None) -> float | None:
    if start in (None, 0) or end is None:
        return None
    return round((end / start - 1.0) * 100.0, 8)


def _ema(values: list[float], period: int) -> float | None:
    if not values:
        return None
    k = 2.0 / (period + 1.0)
    out = values[0]
    for value in values[1:]:
        out = value * k + out * (1.0 - k)
    return out


def _rsi(values: list[float], period: int = 14) -> float | None:
    if len(values) < period + 1:
        return None
    gains = losses = 0.0
    for idx in range(len(values) - period, len(values)):
        delta = values[idx] - values[idx - 1]
        if delta >= 0:
            gains += delta
        else:
            losses -= delta
    if losses == 0:
        return 100.0
    rs = (gains / period) / (losses / period)
    return 100.0 - (100.0 / (1.0 + rs))


def _atr(bars: list[Mapping[str, Any]], period: int = 14) -> float | None:
    if len(bars) < period + 1:
        return None
    trs: list[float] = []
    for idx in range(1, len(bars)):
        row = bars[idx]
        prev = bars[idx - 1]
        trs.append(
            max(
                float(row["high"]) - float(row["low"]),
                abs(float(row["high"]) - float(prev["close"])),
                abs(float(row["low"]) - float(prev["close"])),
            )
        )
    use = trs[-period:]
    return sum(use) / len(use) if use else None


def _sum(rows: list[Mapping[str, Any]], key: str) -> float:
    return sum(float(row.get(key) or 0.0) for row in rows)


def _volume_ratio(bars: list[Mapping[str, Any]], recent: int, prior: int) -> float | None:
    if len(bars) < recent + prior:
        return None
    current = _sum(bars[-recent:], "quote_volume")
    previous = _sum(bars[-recent - prior : -recent], "quote_volume")
    if previous <= 0:
        return None
    return round(current / (previous / prior * recent), 8)


def _return_n(bars: list[Mapping[str, Any]], n: int) -> float | None:
    if len(bars) <= n:
        return None
    return _pct(float(bars[-n - 1]["close"]), float(bars[-1]["close"]))


def _bar_close_dt(row: Mapping[str, Any]) -> datetime:
    return datetime.fromtimestamp(int(row["close_time"]) / 1000.0, tz=UTC)


def closed_bars_at(
    rows: Iterable[Mapping[str, Any]], decision_at: datetime
) -> list[dict[str, Any]]:
    """Return only bars fully closed at/before decision_at."""
    cutoff_ms = int(decision_at.timestamp() * 1000)
    out = [
        dict(row)
        for row in rows
        if row.get("close_time") is not None and int(row["close_time"]) <= cutoff_ms
    ]
    out.sort(key=lambda row: int(row.get("open_time") or 0))
    return out


def _tf_snapshot(label: str, rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"status": "UNAVAILABLE", "timeframe": label, "bar_count": 0}
    closes = [float(row["close"]) for row in rows]
    current = closes[-1]
    recent20 = rows[-20:]
    prior20 = rows[-40:-20] if len(rows) >= 40 else rows[:-20]
    prior_high = max((float(x["high"]) for x in prior20), default=None)
    prior_low = min((float(x["low"]) for x in prior20), default=None)
    current_high = max((float(x["high"]) for x in recent20), default=current)
    current_low = min((float(x["low"]) for x in recent20), default=current)
    ema13 = _ema(closes[-100:], 13)
    ema21 = _ema(closes[-100:], 21)
    ema50 = _ema(closes[-120:], 50)
    atr14 = _atr(rows, 14)
    last6 = rows[-6:]
    ema13_accept = sum(
        1 for row in last6 if ema13 is not None and float(row["close"]) >= ema13
    )
    recent_range = current_high - current_low
    atr_range_ratio = recent_range / atr14 if atr14 and atr14 > 0 else None
    return {
        "status": "COMPLETE",
        "timeframe": label,
        "bar_count": len(rows),
        "last_closed_bar_at": _iso(_bar_close_dt(rows[-1])),
        "last_close": current,
        "returns_pct": {
            "1bar": _return_n(rows, 1),
            "4bar": _return_n(rows, 4),
            "12bar": _return_n(rows, 12),
        },
        "indicators": {
            "ema13": ema13,
            "ema21": ema21,
            "ema50": ema50,
            "rsi14": _rsi(closes, 14),
            "atr14": atr14,
            "price_vs_ema13_pct": _pct(ema13, current) if ema13 else None,
            "price_vs_ema21_pct": _pct(ema21, current) if ema21 else None,
            "price_vs_ema50_pct": _pct(ema50, current) if ema50 else None,
        },
        "structure_inputs": {
            "current_20bar_high": current_high,
            "current_20bar_low": current_low,
            "prior_20bar_high": prior_high,
            "prior_20bar_low": prior_low,
            "higher_high_input": prior_high is not None and current_high > prior_high,
            "higher_low_input": prior_low is not None and current_low > prior_low,
            "lower_high_input": prior_high is not None and current_high < prior_high,
            "lower_low_input": prior_low is not None and current_low < prior_low,
            "bos_up_input": prior_high is not None and current > prior_high,
            "bos_down_input": prior_low is not None and current < prior_low,
            "choch_final": None,
            "bos_final": None,
            "reasoning_required": True,
        },
        "acceptance_inputs": {
            "ema13_acceptance_count_last6": ema13_accept,
            "ema13_acceptance_4_to_6_input": ema13_accept >= 4,
            "reclaim_prior_high_input": prior_high is not None and current >= prior_high,
        },
        "volatility_inputs": {
            "recent_20bar_range": recent_range,
            "recent_20bar_range_pct": _pct(current_low, current_high),
            "range_to_atr14": round(atr_range_ratio, 8)
            if atr_range_ratio is not None
            else None,
        },
        "flow_inputs": {
            "quote_volume_last_bar": float(rows[-1].get("quote_volume") or 0.0),
            "rvol_last4_vs_prior12": _volume_ratio(rows, 4, 12),
            "taker_buy_ratio_last_bar": (
                float(rows[-1].get("taker_buy_quote") or 0.0)
                / float(rows[-1].get("quote_volume") or 1.0)
                if float(rows[-1].get("quote_volume") or 0.0) > 0
                else None
            ),
        },
    }


def _validate_causal_timestamp(value: Any, decision_at: datetime, field: str) -> datetime | None:
    parsed = _parse_dt(value)
    if parsed is None:
        return None
    if parsed > decision_at:
        raise ValueError(f"FUTURE_CAUSAL_SOURCE:{field}:{_iso(parsed)}>{_iso(decision_at)}")
    return parsed


def _canonical_source_cutoffs(plan: Mapping[str, Any], decision_at: datetime) -> list[datetime]:
    cutoffs: list[datetime] = []
    market = plan.get("market_context") if isinstance(plan.get("market_context"), Mapping) else {}
    for field in ("observed_at", "market_data_as_of"):
        parsed = _validate_causal_timestamp(market.get(field), decision_at, f"market_context.{field}")
        if parsed:
            cutoffs.append(parsed)
    source_cutoffs = market.get("source_cutoffs") if isinstance(market.get("source_cutoffs"), Mapping) else {}
    for field, value in source_cutoffs.items():
        parsed = _validate_causal_timestamp(value, decision_at, f"market_context.source_cutoffs.{field}")
        if parsed:
            cutoffs.append(parsed)
    qualification = plan.get("qualification") if isinstance(plan.get("qualification"), Mapping) else {}
    liquidity = qualification.get("liquidity") if isinstance(qualification.get("liquidity"), Mapping) else {}
    parsed = _validate_causal_timestamp(liquidity.get("observed_at"), decision_at, "qualification.liquidity.observed_at")
    if parsed:
        cutoffs.append(parsed)
    provenance = plan.get("source_provenance") if isinstance(plan.get("source_provenance"), Mapping) else {}
    parsed = _validate_causal_timestamp(provenance.get("first_seen_at"), decision_at, "source_provenance.first_seen_at")
    if parsed:
        cutoffs.append(parsed)
    return cutoffs


def build_feature_snapshot(
    *,
    anchor: Mapping[str, Any],
    plan: Mapping[str, Any],
    coin_bars: Mapping[str, Iterable[Mapping[str, Any]]],
    btc_bars: Mapping[str, Iterable[Mapping[str, Any]]],
    source_errors: list[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    decision_at = _parse_dt(anchor.get("decision_at"))
    if decision_at is None:
        raise ValueError("DECISION_AT_INVALID")
    lane = str(anchor.get("lane") or "").upper()
    if lane not in LANES:
        raise ValueError("LANE_INVALID")
    if str(anchor.get("signal_id") or "").startswith("BSP-") is False:
        raise ValueError("SIGNAL_ID_INVALID")

    coin_closed: dict[str, list[dict[str, Any]]] = {}
    tf_snapshots: dict[str, dict[str, Any]] = {}
    cutoff_candidates = _canonical_source_cutoffs(plan, decision_at)
    for tf in TF_ORDER:
        rows = closed_bars_at(coin_bars.get(tf, []), decision_at)
        coin_closed[tf] = rows
        tf_snapshots[tf] = _tf_snapshot(tf, rows)
        if rows:
            cutoff_candidates.append(_bar_close_dt(rows[-1]))
            if _bar_close_dt(rows[-1]) > decision_at:
                raise ValueError(f"FUTURE_BAR_READ:{tf}")

    required_core = ("1H", "15M", "5M")
    if any(not coin_closed.get(tf) for tf in required_core):
        raise ValueError("CORE_TIMEFRAME_UNAVAILABLE")

    spot_taker_flow = TAKER_FLOW.build_symbol_evidence(
        symbol=str(anchor.get("symbol") or ""),
        bars_5m=coin_closed["5M"],
        decision_at=decision_at,
        observed_at=decision_at,
        source_snapshot_id=(
            f"CAUSAL_FEATURE_SNAPSHOT:{anchor.get('signal_id')}:"
            f"{anchor.get('generation_id')}:{_iso(decision_at)}"
        ),
    )
    TAKER_FLOW.validate_symbol_evidence(spot_taker_flow)

    btc_closed = {
        tf: closed_bars_at(btc_bars.get(tf, []), decision_at)
        for tf in ("4H", "1H", "15M")
    }
    for rows in btc_closed.values():
        if rows:
            cutoff_candidates.append(_bar_close_dt(rows[-1]))

    one_h = coin_closed["1H"]
    btc_1h = btc_closed.get("1H", [])
    candidate_returns = {
        "15m": _return_n(coin_closed["15M"], 1),
        "1h": _return_n(one_h, 1),
        "4h": _return_n(one_h, 4),
        "24h": _return_n(one_h, 24),
    }
    btc_returns = {
        "15m": _return_n(btc_closed.get("15M", []), 1),
        "1h": _return_n(btc_1h, 1),
        "4h": _return_n(btc_1h, 4),
        "24h": _return_n(btc_1h, 24),
    }
    rs = {
        key: (
            round(candidate_returns[key] - btc_returns[key], 8)
            if candidate_returns[key] is not None and btc_returns[key] is not None
            else None
        )
        for key in candidate_returns
    }

    current = float(one_h[-1]["close"])
    high24 = max((float(x["high"]) for x in one_h[-24:]), default=None)
    high7d = max((float(x["high"]) for x in coin_closed.get("D1", [])[-7:]), default=None)
    high30d = max((float(x["high"]) for x in coin_closed.get("D1", [])[-30:]), default=None)

    provenance = plan.get("source_provenance") if isinstance(plan.get("source_provenance"), Mapping) else {}
    sources = [str(x) for x in provenance.get("sources", [])] if isinstance(provenance.get("sources"), list) else []
    qualification = plan.get("qualification") if isinstance(plan.get("qualification"), Mapping) else {}
    market_context = plan.get("market_context") if isinstance(plan.get("market_context"), Mapping) else {}

    feature_cutoff_at = max(cutoff_candidates) if cutoff_candidates else decision_at
    if feature_cutoff_at > decision_at:
        raise ValueError("FEATURE_CUTOFF_AFTER_DECISION")

    snapshot: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "identity": {
            "signal_id": anchor.get("signal_id"),
            "opportunity_id": anchor.get("opportunity_id"),
            "generation_id": anchor.get("generation_id"),
            "plan_hash": anchor.get("plan_hash"),
            "symbol": anchor.get("symbol"),
        },
        "decision": {
            "decision_at": _iso(decision_at),
            "feature_cutoff_at": _iso(feature_cutoff_at),
            "feature_cutoff_policy": "CLOSED_BAR_AND_CAUSAL_SOURCE_AT_OR_BEFORE_DECISION_V1",
            "lane": lane,
            "entry_reference": anchor.get("entry_reference"),
            "strategy": plan.get("strategy"),
            "profile": plan.get("profile"),
        },
        "authority": {
            **MUTATION_CONTRACT,
            "research_only": True,
            "future_data_read": False,
            "outcome_source_read": False,
            "paper_lifecycle_read": False,
            "current_market_replacement_for_history": False,
        },
        "technical_smc": {
            "status": (
                "COMPLETE"
                if all(tf_snapshots[tf].get("status") == "COMPLETE" for tf in TF_ORDER)
                else "PARTIAL"
            ),
            "required_order_sop_v2": ["D1", "12H", "8H", "6H", "4H", "1H", "15M", "5M"],
            "additional_research_timeframes": ["W1"],
            "timeframes": tf_snapshots,
            "setup_authority_tf": "1H",
            "entry_structure_tf": "15M",
            "precision_execution_tf": "5M",
            "structure_labels_are_inputs_not_final_reasoning": True,
        },
        "candidate_stage_inputs": {
            "status": "COMPLETE",
            "current_price": current,
            "return_15m_pct": candidate_returns["15m"],
            "return_1h_pct": candidate_returns["1h"],
            "return_4h_pct": candidate_returns["4h"],
            "return_24h_pct": candidate_returns["24h"],
            "distance_to_24h_high_pct": _pct(current, high24),
            "volume_acceleration_1h": _volume_ratio(one_h, 1, 8),
            "classification": None,
            "reasoning_required": True,
        },
        "relative_strength_vs_btc": {
            "status": "COMPLETE" if btc_1h else "PARTIAL",
            "coin_returns_pct": candidate_returns,
            "btc_returns_pct": btc_returns,
            "rs_coin_minus_btc_pct": rs,
            "verdict": None,
            "reasoning_required": True,
        },
        "spot_taker_flow_evidence": spot_taker_flow,
        "market_context": {
            "canonical_decision_snapshot": deepcopy(dict(market_context)),
            "historical_market_breadth": {
                "status": "UNAVAILABLE",
                "reason": "F1_NO_CAUSAL_HISTORICAL_BREADTH_SOURCE_YET",
            },
        },
        "structural_capacity": {
            "status": "PARTIAL",
            "current_price": current,
            "prior_highs": {
                "24h": high24,
                "7d": high7d,
                "30d": high30d,
                "1h_prior_20bar": tf_snapshots["1H"].get("structure_inputs", {}).get("prior_20bar_high"),
                "4h_prior_20bar": tf_snapshots["4H"].get("structure_inputs", {}).get("prior_20bar_high"),
            },
            "room_pct": {
                "to_24h_high": _pct(current, high24),
                "to_7d_high": _pct(current, high7d),
                "to_30d_high": _pct(current, high30d),
            },
            "historical_orderbook_liquidity": {
                "status": "UNAVAILABLE",
                "reason": "BINANCE_SPOT_REST_DOES_NOT_PROVIDE_HISTORICAL_ORDERBOOK_SNAPSHOT_FOR_DECISION_TIME",
            },
            "canonical_decision_liquidity": deepcopy(dict(qualification.get("liquidity") or {})),
        },
        "provenance_evidence": {
            "canonical_source_provenance": deepcopy(dict(provenance)),
            "fresh_rotation_present": "FRESH_ROTATION" in sources,
            "early_expansion_present": any("EARLY" in item and "EXPANSION" in item for item in sources),
            "strategy_research_evidence": {
                "status": "UNAVAILABLE_IN_CANONICAL_READY_ROW",
                "canonical_strategy": plan.get("strategy"),
            },
            "profile_research_evidence": {
                "status": "UNAVAILABLE_IN_CANONICAL_READY_ROW",
                "canonical_profile": plan.get("profile"),
            },
            "contract_versions": deepcopy(dict(plan.get("contract_versions") or {})),
        },
        "sop_analysis_data_packet_v2_compatibility": {
            "contract": SOP_COMPATIBLE_PACKET,
            "candidate_stage_inputs": "candidate_stage_inputs",
            "technical_smc": "technical_smc",
            "relative_strength_vs_btc": "relative_strength_vs_btc",
            "flow_positioning.spot.taker_flow_v1": "spot_taker_flow_evidence",
            "magnitude_inputs": "structural_capacity",
            "target_inputs": "structural_capacity.prior_highs",
            "packet_reasoning_authority_unchanged": True,
            "final_stage_not_set": True,
            "final_magnitude_not_set": True,
            "final_target_not_set": True,
        },
        "source_errors": [deepcopy(dict(x)) for x in (source_errors or []) if isinstance(x, Mapping)],
    }
    snapshot["feature_snapshot_sha256"] = _canonical_hash(snapshot)
    return snapshot


def validate_feature_snapshot(snapshot: Mapping[str, Any]) -> None:
    if snapshot.get("model") != MODEL or snapshot.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("F1_SCHEMA_INVALID")
    authority = snapshot.get("authority") if isinstance(snapshot.get("authority"), Mapping) else {}
    if authority.get("decision_authority") != "NONE":
        raise ValueError("F1_DECISION_AUTHORITY_INVALID")
    if authority.get("future_data_read") is not False or authority.get("outcome_source_read") is not False:
        raise ValueError("F1_CAUSALITY_FLAGS_INVALID")
    decision = snapshot.get("decision") if isinstance(snapshot.get("decision"), Mapping) else {}
    decision_at = _parse_dt(decision.get("decision_at"))
    feature_cutoff = _parse_dt(decision.get("feature_cutoff_at"))
    if decision_at is None or feature_cutoff is None or feature_cutoff > decision_at:
        raise ValueError("F1_FEATURE_CUTOFF_INVALID")

    flow = (
        snapshot.get("spot_taker_flow_evidence")
        if isinstance(snapshot.get("spot_taker_flow_evidence"), Mapping)
        else {}
    )
    if not flow:
        raise ValueError("F1_TAKER_FLOW_EVIDENCE_MISSING")
    TAKER_FLOW.validate_symbol_evidence(flow)

    identity = snapshot.get("identity") if isinstance(snapshot.get("identity"), Mapping) else {}
    flow_provenance = (
        flow.get("provenance") if isinstance(flow.get("provenance"), Mapping) else {}
    )
    if str(flow.get("symbol") or "") != str(identity.get("symbol") or ""):
        raise ValueError("F1_TAKER_FLOW_SYMBOL_MISMATCH")
    if _parse_dt(flow_provenance.get("decision_at")) != decision_at:
        raise ValueError("F1_TAKER_FLOW_DECISION_CUTOFF_MISMATCH")
    if _parse_dt(flow_provenance.get("observed_at")) != decision_at:
        raise ValueError("F1_TAKER_FLOW_OBSERVED_AT_NOT_DECISION_BOUND")
    if flow.get("decision_authority") != "NONE":
        raise ValueError("F1_TAKER_FLOW_AUTHORITY_INVALID")
    if flow.get("new_market_request") is not False:
        raise ValueError("F1_TAKER_FLOW_RESOURCE_BOUNDARY_INVALID")

    if not isinstance(snapshot.get("feature_snapshot_sha256"), str) or len(str(snapshot.get("feature_snapshot_sha256"))) != 64:
        raise ValueError("F1_HASH_INVALID")


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "TF_ORDER",
    "MUTATION_CONTRACT",
    "build_feature_snapshot",
    "closed_bars_at",
    "validate_feature_snapshot",
]
