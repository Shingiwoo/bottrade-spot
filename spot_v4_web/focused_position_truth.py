from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import math
from typing import Any, Mapping

MODEL = "SPOT_V4_FOCUSED_POSITION_TRUTH_V1"
SCHEMA_VERSION = "1.0.0"

INTERVAL_MS = {
    "5m": 5 * 60 * 1000,
    "15m": 15 * 60 * 1000,
    "1h": 60 * 60 * 1000,
}
INTERVAL_ORDER = ("5m", "15m", "1h")


class FocusedPositionTruthError(ValueError):
    pass


def _parse_time(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if not math.isfinite(number) or number < 0:
            return None
        if number > 10_000_000_000:
            number /= 1000.0
        try:
            return datetime.fromtimestamp(number, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    raw = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _positive_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def _pct(start: float, end: float) -> float:
    return (end / start - 1.0) * 100.0


def _empty_metrics(
    position: Mapping[str, Any],
    *,
    status: str,
    reason: str | None,
    now: datetime,
) -> dict[str, Any]:
    return {
        **deepcopy(dict(position)),
        "truth_model": MODEL,
        "truth_schema_version": SCHEMA_VERSION,
        "truth_status": status,
        "truth_reason": reason,
        "calculated_at": _iso(now),
        "current_price": None,
        "current_price_observed_at": None,
        "current_return_pct": None,
        "highest_price_since_entry": None,
        "lowest_price_since_entry": None,
        "peak_price": None,
        "trough_price": None,
        "peak_at": None,
        "trough_at": None,
        "peak_source": None,
        "trough_source": None,
        "mfe_pct": None,
        "mae_pct": None,
        "profit_giveback_pp": None,
        "unrealized_pnl_quote": None,
        "bars_since_entry": {interval: 0 for interval in INTERVAL_ORDER},
        "position_age": None,
        "extrema_coverage": {
            "status": "UNAVAILABLE",
            "continuous_interval": None,
            "entry_gap_seconds": None,
            "intervals": {},
            "fuel_samples_used": 0,
            "current_price_used": False,
        },
        "entry_basis": "ACTUAL_MANUAL_ENTRY",
        "canonical_entry_used": False,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
    }


def _candle_interval_analysis(
    interval: str,
    envelope: Mapping[str, Any] | None,
    *,
    entry_ms: int,
    now_ms: int,
) -> dict[str, Any]:
    step = INTERVAL_MS[interval]
    source_status = str((envelope or {}).get("status") or "UNAVAILABLE")
    data = (envelope or {}).get("data")
    candles = data.get("candles") if isinstance(data, Mapping) else None
    rows: list[dict[str, Any]] = []

    if isinstance(candles, list):
        for raw in candles:
            if not isinstance(raw, Mapping):
                continue
            try:
                open_ms = int(raw.get("open_time_ms"))
                close_ms = int(raw.get("close_time_ms"))
            except (TypeError, ValueError):
                continue
            high = _positive_float(raw.get("high"))
            low = _positive_float(raw.get("low"))
            if high is None or low is None or high < low:
                continue
            if open_ms < entry_ms or open_ms > now_ms:
                continue
            rows.append({
                "open_time_ms": open_ms,
                "close_time_ms": close_ms,
                "high": high,
                "low": low,
            })

    rows.sort(key=lambda item: item["open_time_ms"])
    deduped: list[dict[str, Any]] = []
    seen = set()
    for row in rows:
        if row["open_time_ms"] in seen:
            continue
        seen.add(row["open_time_ms"])
        deduped.append(row)
    rows = deduped

    gaps = 0
    for left, right in zip(rows, rows[1:]):
        if right["open_time_ms"] - left["open_time_ms"] != step:
            gaps += 1

    starts_at_entry = bool(rows and rows[0]["open_time_ms"] == entry_ms)
    covers_now = bool(
        rows
        and rows[-1]["open_time_ms"] <= now_ms <= rows[-1]["close_time_ms"] + 1
    )
    continuous = bool(
        source_status == "FRESH"
        and starts_at_entry
        and covers_now
        and gaps == 0
    )

    first_open_ms = rows[0]["open_time_ms"] if rows else None
    entry_gap_seconds = (
        max(0.0, (first_open_ms - entry_ms) / 1000.0)
        if first_open_ms is not None
        else None
    )
    return {
        "interval": interval,
        "source_status": source_status,
        "bar_count": len(rows),
        "first_open_ms": first_open_ms,
        "last_open_ms": rows[-1]["open_time_ms"] if rows else None,
        "last_close_ms": rows[-1]["close_time_ms"] if rows else None,
        "entry_gap_seconds": entry_gap_seconds,
        "gaps": gaps,
        "starts_at_entry": starts_at_entry,
        "covers_now": covers_now,
        "continuous_from_entry": continuous,
        "rows": rows,
    }


def _point_candidate(
    price: float,
    *,
    kind: str,
    observed_at: datetime | None = None,
    interval: str | None = None,
    window_open_ms: int | None = None,
    window_close_ms: int | None = None,
) -> dict[str, Any]:
    return {
        "price": price,
        "kind": kind,
        "observed_at": _iso(observed_at),
        "interval": interval,
        "window_open_at": (
            _iso(datetime.fromtimestamp(window_open_ms / 1000.0, tz=timezone.utc))
            if window_open_ms is not None
            else None
        ),
        "window_close_at": (
            _iso(datetime.fromtimestamp(window_close_ms / 1000.0, tz=timezone.utc))
            if window_close_ms is not None
            else None
        ),
    }


def _fuel_points(
    historical_fuel: Mapping[str, Any] | None,
    *,
    entry: datetime,
    now: datetime,
) -> list[dict[str, Any]]:
    data = (historical_fuel or {}).get("data")
    if not isinstance(data, list):
        return []

    points = []
    for row in data:
        if not isinstance(row, Mapping):
            continue
        source_status = row.get("source_status")
        market_status = (
            source_status.get("market_price")
            if isinstance(source_status, Mapping)
            else None
        )
        if market_status != "FRESH":
            continue

        price_data = row.get("market_price")
        price = _positive_float(
            price_data.get("price")
            if isinstance(price_data, Mapping)
            else None
        )
        observed = _parse_time(
            row.get("market_price_observed_at")
            or row.get("observed_at")
        )
        if price is None or observed is None or observed < entry or observed > now:
            continue
        points.append(
            _point_candidate(
                price,
                kind="FUEL_MARKET_PRICE",
                observed_at=observed,
            )
        )
    return points


def _source_projection(candidate: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "kind": candidate.get("kind"),
        "observed_at": candidate.get("observed_at"),
        "interval": candidate.get("interval"),
        "window_open_at": candidate.get("window_open_at"),
        "window_close_at": candidate.get("window_close_at"),
        "exact_event_time": candidate.get("kind") != "CANDLE_HIGH"
        and candidate.get("kind") != "CANDLE_LOW",
    }


def build_position_truth(
    position: Mapping[str, Any],
    *,
    market_price: Mapping[str, Any] | None,
    candles: Mapping[str, Mapping[str, Any]] | None,
    historical_fuel: Mapping[str, Any] | None,
    now: datetime,
) -> dict[str, Any]:
    if now.tzinfo is None:
        raise FocusedPositionTruthError("NOW_TIMEZONE_REQUIRED")
    now = now.astimezone(timezone.utc)

    position_type = str(position.get("position_type") or "").strip().upper()
    if position_type == "WATCH_ONLY":
        return _empty_metrics(
            position,
            status="NOT_APPLICABLE_WATCH_ONLY",
            reason=None,
            now=now,
        )
    if position_type != "ACTIVE_MANUAL_POSITION":
        return _empty_metrics(
            position,
            status="INVALID_POSITION_TYPE",
            reason="POSITION_TYPE_INVALID",
            now=now,
        )

    entry = _positive_float(position.get("actual_entry"))
    entry_at = _parse_time(position.get("entry_at"))
    if entry is None:
        return _empty_metrics(
            position,
            status="INVALID_POSITION_TRUTH",
            reason="ACTUAL_ENTRY_INVALID",
            now=now,
        )
    if entry_at is None:
        return _empty_metrics(
            position,
            status="INVALID_POSITION_TRUTH",
            reason="ENTRY_AT_INVALID",
            now=now,
        )
    if entry_at > now:
        return _empty_metrics(
            position,
            status="INVALID_POSITION_TRUTH",
            reason="ENTRY_AT_IN_FUTURE",
            now=now,
        )

    result = _empty_metrics(
        position,
        status="PARTIAL",
        reason=None,
        now=now,
    )
    age_seconds = max(0.0, (now - entry_at).total_seconds())
    result["position_age"] = {
        "seconds": round(age_seconds, 3),
        "minutes": round(age_seconds / 60.0, 6),
        "hours": round(age_seconds / 3600.0, 6),
    }

    entry_ms = int(entry_at.timestamp() * 1000)
    now_ms = int(now.timestamp() * 1000)

    interval_analyses = {}
    candidates = [
        _point_candidate(entry, kind="MANUAL_ENTRY", observed_at=entry_at)
    ]
    bars_since_entry = {}

    for interval in INTERVAL_ORDER:
        analysis = _candle_interval_analysis(
            interval,
            (candles or {}).get(interval) if isinstance(candles, Mapping) else None,
            entry_ms=entry_ms,
            now_ms=now_ms,
        )
        interval_analyses[interval] = analysis
        bars_since_entry[interval] = analysis["bar_count"]
        for row in analysis["rows"]:
            candidates.append(
                _point_candidate(
                    row["high"],
                    kind="CANDLE_HIGH",
                    interval=interval,
                    window_open_ms=row["open_time_ms"],
                    window_close_ms=row["close_time_ms"],
                )
            )
            candidates.append(
                _point_candidate(
                    row["low"],
                    kind="CANDLE_LOW",
                    interval=interval,
                    window_open_ms=row["open_time_ms"],
                    window_close_ms=row["close_time_ms"],
                )
            )

    fuel_points = _fuel_points(
        historical_fuel,
        entry=entry_at,
        now=now,
    )
    candidates.extend(fuel_points)

    current_status = str((market_price or {}).get("status") or "UNAVAILABLE")
    current_data = (market_price or {}).get("data")
    current = _positive_float(
        current_data.get("price")
        if isinstance(current_data, Mapping)
        else None
    )
    current_observed = _parse_time((market_price or {}).get("observed_at"))
    current_usable = bool(
        current_status == "FRESH"
        and current is not None
        and current_observed is not None
        and entry_at <= current_observed <= now
    )
    if current_usable:
        candidates.append(
            _point_candidate(
                current,
                kind="CURRENT_PRICE",
                observed_at=current_observed,
            )
        )
        result["current_price"] = current
        result["current_price_observed_at"] = _iso(current_observed)
        result["current_return_pct"] = _pct(entry, current)
        quantity = _positive_float(position.get("quantity"))
        if quantity is not None:
            result["unrealized_pnl_quote"] = (current - entry) * quantity

    highest = max(candidates, key=lambda item: item["price"])
    lowest = min(candidates, key=lambda item: item["price"])

    result["highest_price_since_entry"] = highest["price"]
    result["lowest_price_since_entry"] = lowest["price"]
    result["peak_price"] = highest["price"]
    result["trough_price"] = lowest["price"]
    result["peak_source"] = _source_projection(highest)
    result["trough_source"] = _source_projection(lowest)
    result["peak_at"] = highest.get("observed_at")
    result["trough_at"] = lowest.get("observed_at")
    result["mfe_pct"] = _pct(entry, highest["price"])
    result["mae_pct"] = _pct(entry, lowest["price"])
    if result["current_return_pct"] is not None:
        result["profit_giveback_pp"] = (
            result["mfe_pct"] - result["current_return_pct"]
        )
    result["bars_since_entry"] = bars_since_entry

    full_interval = next(
        (
            interval
            for interval in INTERVAL_ORDER
            if interval_analyses[interval]["continuous_from_entry"]
        ),
        None,
    )
    entry_gaps = [
        analysis["entry_gap_seconds"]
        for analysis in interval_analyses.values()
        if analysis["entry_gap_seconds"] is not None
    ]
    min_gap = min(entry_gaps) if entry_gaps else None

    if full_interval is not None:
        coverage_status = "FULL_FROM_ENTRY"
    elif any(analysis["bar_count"] for analysis in interval_analyses.values()) or fuel_points:
        coverage_status = "PARTIAL"
    else:
        coverage_status = "ENTRY_AND_CURRENT_ONLY" if current_usable else "ENTRY_ONLY"

    result["extrema_coverage"] = {
        "status": coverage_status,
        "continuous_interval": full_interval,
        "entry_gap_seconds": min_gap,
        "intervals": {
            interval: {
                "source_status": analysis["source_status"],
                "bar_count": analysis["bar_count"],
                "entry_gap_seconds": analysis["entry_gap_seconds"],
                "gaps": analysis["gaps"],
                "starts_at_entry": analysis["starts_at_entry"],
                "covers_now": analysis["covers_now"],
                "continuous_from_entry": analysis["continuous_from_entry"],
            }
            for interval, analysis in interval_analyses.items()
        },
        "fuel_samples_used": len(fuel_points),
        "current_price_used": current_usable,
    }

    if not current_usable:
        result["truth_status"] = "PARTIAL"
        result["truth_reason"] = "CURRENT_PRICE_NOT_FRESH"
    elif coverage_status == "FULL_FROM_ENTRY":
        result["truth_status"] = "COMPLETE"
        result["truth_reason"] = None
    else:
        result["truth_status"] = "PARTIAL"
        result["truth_reason"] = "EXTREMA_COVERAGE_PARTIAL"

    # These fields are deliberately derived only from the operator's actual
    # manual entry. Canonical BS/candidate entry values are not accepted by this
    # function and therefore cannot replace the manual basis.
    result["entry_basis"] = "ACTUAL_MANUAL_ENTRY"
    result["canonical_entry_used"] = False
    return result


__all__ = [
    "INTERVAL_MS",
    "INTERVAL_ORDER",
    "MODEL",
    "SCHEMA_VERSION",
    "FocusedPositionTruthError",
    "build_position_truth",
]
