from __future__ import annotations

"""Binance Spot taker-flow evidence V1.

Research-only evidence derived from existing closed Binance Spot kline bars.
It standardizes taker-aggression / imbalance semantics without creating trading
authority, a new scheduler, or a new market-data request owner.

This is a kline taker-flow proxy, not literal net capital inflow/outflow and not
trade-level CVD.
"""

from datetime import UTC, datetime
import hashlib
import json
import math
from typing import Any, Iterable, Mapping

MODEL = "BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1"
SCHEMA_VERSION = "1.0.0"
PROXY_TYPE = "KLINE_TAKER_FLOW"

WINDOW_BARS = {
    "5m": 1,
    "15m": 3,
    "30m": 6,
    "1h": 12,
}

SAFETY = {
    "research_only": True,
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "automatic_promotion": False,
    "changes_admission": False,
    "changes_score": False,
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
    "new_scheduler": False,
    "new_market_request": False,
}


def _num(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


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


def _iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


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


def _close_dt(row: Mapping[str, Any]) -> datetime:
    close_time = row.get("close_time")
    if close_time is None:
        raise ValueError("TAKER_FLOW_BAR_CLOSE_TIME_MISSING")
    try:
        return datetime.fromtimestamp(int(close_time) / 1000.0, tz=UTC)
    except (TypeError, ValueError, OSError, OverflowError) as exc:
        raise ValueError("TAKER_FLOW_BAR_CLOSE_TIME_INVALID") from exc


def _validate_bar(row: Mapping[str, Any]) -> dict[str, Any]:
    quote = _num(row.get("quote_volume"))
    buy = _num(row.get("taker_buy_quote"))
    if quote is None or quote < 0:
        raise ValueError("TAKER_FLOW_QUOTE_VOLUME_INVALID")
    if buy is None or buy < 0:
        raise ValueError("TAKER_FLOW_TAKER_BUY_QUOTE_INVALID")
    tolerance = max(1e-9, abs(quote) * 1e-9)
    if buy > quote + tolerance:
        raise ValueError("TAKER_FLOW_TAKER_BUY_EXCEEDS_QUOTE_VOLUME")
    out = dict(row)
    out["quote_volume"] = quote
    out["taker_buy_quote"] = min(buy, quote)
    return out


def closed_bars_at(
    rows: Iterable[Mapping[str, Any]],
    decision_at: datetime,
) -> list[dict[str, Any]]:
    """Return validated bars fully closed at/before the causal decision cutoff."""
    if decision_at.tzinfo is None:
        decision_at = decision_at.replace(tzinfo=UTC)
    decision_at = decision_at.astimezone(UTC)
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        close_at = _close_dt(row)
        if close_at <= decision_at:
            out.append(_validate_bar(row))
    out.sort(key=lambda row: int(row.get("open_time") or row.get("close_time") or 0))
    return out


def _sum(rows: list[Mapping[str, Any]], key: str) -> float:
    return sum(float(row[key]) for row in rows)


def _rvol_vs_prior3_windows(
    rows: list[Mapping[str, Any]],
    bars: int,
) -> float | None:
    required = bars * 4
    if len(rows) < required:
        return None
    recent = rows[-bars:]
    prior = rows[-required:-bars]
    current_per_bar = _sum(recent, "quote_volume") / bars
    prior_per_bar = _sum(prior, "quote_volume") / len(prior)
    if prior_per_bar <= 0:
        return None
    return round(current_per_bar / prior_per_bar, 8)


def _window_payload(
    rows: list[Mapping[str, Any]],
    bars: int,
) -> dict[str, Any]:
    if len(rows) < bars:
        return {
            "status": "UNAVAILABLE",
            "required_bar_count": bars,
            "available_bar_count": len(rows),
        }

    sample = rows[-bars:]
    quote = _sum(sample, "quote_volume")
    buy = _sum(sample, "taker_buy_quote")
    sell = max(0.0, quote - buy)
    delta = buy - sell
    buy_ratio = buy / quote if quote > 0 else None
    imbalance = (2.0 * buy_ratio - 1.0) if buy_ratio is not None else None

    return {
        "status": "COMPLETE",
        "bar_count": bars,
        "window_start_at": _iso(
            datetime.fromtimestamp(
                int(sample[0].get("open_time") or sample[0]["close_time"]) / 1000.0,
                tz=UTC,
            )
        ),
        "window_end_at": _iso(_close_dt(sample[-1])),
        "quote_volume_usdt": round(quote, 8),
        "taker_buy_quote_usdt": round(buy, 8),
        "taker_sell_quote_usdt": round(sell, 8),
        "taker_delta_quote_usdt": round(delta, 8),
        "taker_buy_ratio": round(buy_ratio, 8) if buy_ratio is not None else None,
        "taker_imbalance_pct": round(imbalance, 8) if imbalance is not None else None,
        "rvol_vs_prior3_windows": _rvol_vs_prior3_windows(rows, bars),
    }


def _metric(windows: Mapping[str, Any], window: str, field: str) -> float | None:
    payload = windows.get(window)
    if not isinstance(payload, Mapping):
        return None
    return _num(payload.get(field))


def _slope(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    n = float(len(values))
    sx = sum(range(len(values)))
    sy = sum(values)
    sxx = sum(float(x * x) for x in range(len(values)))
    sxy = sum(float(x) * y for x, y in enumerate(values))
    denom = n * sxx - float(sx * sx)
    if denom == 0:
        return None
    return (n * sxy - float(sx) * sy) / denom


def _bar_imbalance(row: Mapping[str, Any]) -> float | None:
    quote = _num(row.get("quote_volume"))
    buy = _num(row.get("taker_buy_quote"))
    if quote is None or quote <= 0 or buy is None:
        return None
    return 2.0 * (buy / quote) - 1.0


def _transition(
    windows: Mapping[str, Any],
) -> dict[str, Any]:
    i5 = _metric(windows, "5m", "taker_imbalance_pct")
    i15 = _metric(windows, "15m", "taker_imbalance_pct")
    i30 = _metric(windows, "30m", "taker_imbalance_pct")
    i1h = _metric(windows, "1h", "taker_imbalance_pct")

    turning_buy = (
        i1h is not None
        and i15 is not None
        and i5 is not None
        and i1h < 0
        and i15 > 0
        and i5 > i15
    )
    turning_sell = (
        i1h is not None
        and i15 is not None
        and i5 is not None
        and i1h > 0
        and i15 < 0
        and i5 < i15
    )

    available = [x for x in (i5, i15, i30, i1h) if x is not None]
    if turning_buy:
        state = "TURNING_BUY_AGGRESSION"
    elif turning_sell:
        state = "TURNING_SELL_AGGRESSION"
    elif available and all(x > 0 for x in available):
        state = "BUY_AGGRESSION"
    elif available and all(x < 0 for x in available):
        state = "SELL_AGGRESSION"
    elif available and all(x == 0 for x in available):
        state = "NEUTRAL"
    else:
        state = "MIXED_UNCALIBRATED"

    return {
        "flow_state_research": state,
        "strength_classification": "NOT_CALIBRATED",
        "turning_buy_aggression_candidate": turning_buy,
        "turning_sell_aggression_candidate": turning_sell,
        "rule_authority": "RESEARCH_FEATURE_ONLY",
        "strong_state_thresholds_frozen": False,
    }


def build_symbol_evidence(
    *,
    symbol: str,
    bars_5m: Iterable[Mapping[str, Any]],
    decision_at: datetime,
    source_snapshot_id: str | None = None,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    """Build causal multi-window taker-flow evidence from existing 5m bars."""
    if decision_at.tzinfo is None:
        decision_at = decision_at.replace(tzinfo=UTC)
    decision_at = decision_at.astimezone(UTC)
    observed = observed_at or datetime.now(UTC)
    if observed.tzinfo is None:
        observed = observed.replace(tzinfo=UTC)
    observed = observed.astimezone(UTC)
    if observed < decision_at:
        # Observation can happen at the decision instant or after it, never before.
        observed = decision_at

    rows = closed_bars_at(bars_5m, decision_at)
    windows = {
        label: _window_payload(rows, bar_count)
        for label, bar_count in WINDOW_BARS.items()
    }

    i5 = _metric(windows, "5m", "taker_imbalance_pct")
    i15 = _metric(windows, "15m", "taker_imbalance_pct")
    i30 = _metric(windows, "30m", "taker_imbalance_pct")
    i1h = _metric(windows, "1h", "taker_imbalance_pct")

    tail = rows[-12:]
    bar_imbalances = [
        value
        for row in tail
        for value in [_bar_imbalance(row)]
        if value is not None
    ]
    bar_deltas = [
        2.0 * float(row["taker_buy_quote"]) - float(row["quote_volume"])
        for row in tail
    ]
    signs = [1 if x > 0 else -1 if x < 0 else 0 for x in bar_imbalances]
    sign_changes = sum(
        1
        for left, right in zip(signs, signs[1:])
        if left != 0 and right != 0 and left != right
    )

    acceleration = {
        "imbalance_5m_vs_15m": (
            round(i5 - i15, 8) if i5 is not None and i15 is not None else None
        ),
        "imbalance_15m_vs_30m": (
            round(i15 - i30, 8) if i15 is not None and i30 is not None else None
        ),
        "imbalance_30m_vs_1h": (
            round(i30 - i1h, 8) if i30 is not None and i1h is not None else None
        ),
        "imbalance_slope_last_1h_per_5m_bar": (
            round(value, 8) if (value := _slope(bar_imbalances)) is not None else None
        ),
        "delta_quote_slope_last_1h_per_5m_bar": (
            round(value, 8) if (value := _slope(bar_deltas)) is not None else None
        ),
    }

    persistence = {
        "observed_bar_count": len(tail),
        "positive_flow_bars": sum(x > 0 for x in bar_imbalances),
        "negative_flow_bars": sum(x < 0 for x in bar_imbalances),
        "neutral_flow_bars": sum(x == 0 for x in bar_imbalances),
        "flow_sign_changes": sign_changes,
    }

    last_closed = _close_dt(rows[-1]) if rows else None
    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "symbol": str(symbol).upper(),
        "status": "COMPLETE" if len(rows) >= WINDOW_BARS["1h"] else "PARTIAL",
        "windows": windows,
        "acceleration": acceleration,
        "persistence": persistence,
        "transition": _transition(windows),
        "provenance": {
            "source": "BINANCE_SPOT_KLINE",
            "proxy_type": PROXY_TYPE,
            "source_snapshot_id": source_snapshot_id,
            "source_bar_interval": "5m",
            "source_bar_close": _iso(last_closed) if last_closed is not None else None,
            "decision_at": _iso(decision_at),
            "observed_at": _iso(observed),
            "closed_bar_only": True,
            "future_data_read": False,
            "trade_level_cvd": False,
            "literal_net_capital_flow": False,
        },
        "interpretation": {
            "raw_delta_is_cross_symbol_primary_rank": False,
            "normalized_imbalance_preferred_for_cross_symbol": True,
            "buy_sell_signal": False,
            "reasoning_required": True,
        },
        **SAFETY,
    }
    result["evidence_sha256"] = _sha(result)
    return result


def _percentile_high(values: list[float], value: float) -> float:
    """Percentile where the strongest/highest value approaches 100."""
    if not values:
        return 0.0
    less = sum(x < value for x in values)
    equal = sum(x == value for x in values)
    return round(100.0 * (less + 0.5 * equal) / len(values), 6)


def build_cross_section(
    rows: Iterable[Mapping[str, Any]],
    *,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    """Rank normalized flow transition evidence without creating decision authority."""
    evidence = [dict(row) for row in rows if isinstance(row, Mapping)]
    if not evidence:
        return {
            "model": "BINANCE_SPOT_TAKER_FLOW_CROSS_SECTION_V1",
            "schema_version": SCHEMA_VERSION,
            "status": "EMPTY",
            "rows": [],
            **SAFETY,
        }

    decision_values = {
        str(_map.get("decision_at"))
        for row in evidence
        for _map in [row.get("provenance") if isinstance(row.get("provenance"), Mapping) else {}]
        if _map.get("decision_at")
    }
    if len(decision_values) != 1:
        raise ValueError("TAKER_FLOW_CROSS_SECTION_DECISION_CUTOFF_MISMATCH")

    valid = [
        row
        for row in evidence
        if row.get("model") == MODEL
        and isinstance(row.get("windows"), Mapping)
        and isinstance(row.get("acceleration"), Mapping)
    ]
    accel_values = [
        value
        for row in valid
        for value in [_num(row["acceleration"].get("imbalance_5m_vs_15m"))]
        if value is not None
    ]
    imbalance_5m_values = [
        value
        for row in valid
        for window in [row["windows"].get("5m")]
        if isinstance(window, Mapping)
        for value in [_num(window.get("taker_imbalance_pct"))]
        if value is not None
    ]
    imbalance_15m_values = [
        value
        for row in valid
        for window in [row["windows"].get("15m")]
        if isinstance(window, Mapping)
        for value in [_num(window.get("taker_imbalance_pct"))]
        if value is not None
    ]

    sortable: list[tuple[str, float]] = []
    for row in valid:
        accel = _num(row["acceleration"].get("imbalance_5m_vs_15m"))
        if accel is not None:
            sortable.append((str(row.get("symbol") or ""), accel))
    sortable.sort(key=lambda item: (-item[1], item[0]))
    rotation_rank = {symbol: idx + 1 for idx, (symbol, _) in enumerate(sortable)}

    out_rows: list[dict[str, Any]] = []
    for row in sorted(valid, key=lambda x: str(x.get("symbol") or "")):
        symbol = str(row.get("symbol") or "")
        window5 = row["windows"].get("5m")
        window15 = row["windows"].get("15m")
        i5 = _num(window5.get("taker_imbalance_pct")) if isinstance(window5, Mapping) else None
        i15 = _num(window15.get("taker_imbalance_pct")) if isinstance(window15, Mapping) else None
        accel = _num(row["acceleration"].get("imbalance_5m_vs_15m"))
        transition = row.get("transition") if isinstance(row.get("transition"), Mapping) else {}

        item = {
            "symbol": symbol,
            "source_evidence_sha256": row.get("evidence_sha256"),
            "flow_state_research": transition.get("flow_state_research"),
            "turning_buy_aggression_candidate": transition.get(
                "turning_buy_aggression_candidate"
            ),
            "taker_imbalance_5m": i5,
            "taker_imbalance_15m": i15,
            "imbalance_acceleration_5m_vs_15m": accel,
            "imbalance_5m_percentile": (
                _percentile_high(imbalance_5m_values, i5) if i5 is not None else None
            ),
            "imbalance_15m_percentile": (
                _percentile_high(imbalance_15m_values, i15) if i15 is not None else None
            ),
            "acceleration_percentile": (
                _percentile_high(accel_values, accel) if accel is not None else None
            ),
            "rotation_rank": rotation_rank.get(symbol),
            "rotation_rank_method": "IMBALANCE_ACCELERATION_5M_MINUS_15M_DESC_V1",
            "raw_delta_is_primary_rank": False,
            "used_for_decision": False,
            "used_for_ranking_authority": False,
            "decision_authority": "NONE",
        }
        out_rows.append(item)

    observed = observed_at or datetime.now(UTC)
    if observed.tzinfo is None:
        observed = observed.replace(tzinfo=UTC)
    result = {
        "model": "BINANCE_SPOT_TAKER_FLOW_CROSS_SECTION_V1",
        "schema_version": SCHEMA_VERSION,
        "status": "COMPLETE",
        "observed_at": _iso(observed.astimezone(UTC)),
        "decision_at": next(iter(decision_values)),
        "eligible_symbol_count": len(out_rows),
        "ranking_is_research_telemetry_only": True,
        "composite_buy_score": None,
        "rows": out_rows,
        **SAFETY,
    }
    result["cross_section_sha256"] = _sha(result)
    return result


def validate_symbol_evidence(row: Mapping[str, Any]) -> None:
    if row.get("model") != MODEL or row.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("TAKER_FLOW_SCHEMA_INVALID")
    if row.get("decision_authority") != "NONE":
        raise ValueError("TAKER_FLOW_DECISION_AUTHORITY_INVALID")
    if row.get("new_market_request") is not False or row.get("new_scheduler") is not False:
        raise ValueError("TAKER_FLOW_RESOURCE_BOUNDARY_INVALID")
    provenance = row.get("provenance") if isinstance(row.get("provenance"), Mapping) else {}
    if provenance.get("closed_bar_only") is not True or provenance.get("future_data_read") is not False:
        raise ValueError("TAKER_FLOW_CAUSALITY_FLAG_INVALID")
    decision_at = _dt(provenance.get("decision_at"))
    source_close = _dt(provenance.get("source_bar_close"))
    if decision_at is None:
        raise ValueError("TAKER_FLOW_DECISION_AT_INVALID")
    if source_close is not None and source_close > decision_at:
        raise ValueError("TAKER_FLOW_SOURCE_AFTER_DECISION")
    if not isinstance(row.get("evidence_sha256"), str) or len(str(row.get("evidence_sha256"))) != 64:
        raise ValueError("TAKER_FLOW_HASH_INVALID")


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "PROXY_TYPE",
    "WINDOW_BARS",
    "SAFETY",
    "closed_bars_at",
    "build_symbol_evidence",
    "build_cross_section",
    "validate_symbol_evidence",
]
