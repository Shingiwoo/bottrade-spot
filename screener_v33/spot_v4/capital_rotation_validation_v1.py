from __future__ import annotations

"""Capital Rotation V1 holdout + fixture validation.

This module evaluates frozen research scores against future price paths.
Outcome data is consumed only after the detection snapshot is frozen.

It does not tune thresholds, grant promotion, or mutate any trading authority.
"""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
import csv
import gzip
import json
import math
from pathlib import Path
import statistics
from typing import Any, Iterable, Mapping, Sequence

MODEL = "SPOT_V4_CAPITAL_ROTATION_VALIDATION_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

ROTATION_THRESHOLD = 60.0
OUTCOME_HORIZON_HOURS = 72
EVENT_COOLDOWN_HOURS = 72
OUTCOME_THRESHOLDS_PCT = (5.0, 10.0, 20.0)

MICRO_LOOKBACK_HOURS = 48
MICRO_VOLUME_RATIO_MIN = 2.0
MICRO_RETURN_MIN_PCT = 1.0
MICRO_MIN_EVIDENCE_FAMILIES = 2


def _num(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _iso_ms(value: int) -> str:
    return datetime.fromtimestamp(value / 1000.0, tz=UTC).isoformat().replace("+00:00", "Z")


def _parse_iso_ms(value: Any) -> int:
    stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return int(stamp.astimezone(UTC).timestamp() * 1000)


def _median(values: Sequence[float]) -> float | None:
    return statistics.median(values) if values else None


@dataclass(frozen=True)
class Kline:
    open_time_ms: int
    close_time_ms: int
    open: float
    high: float
    low: float
    close: float
    quote_volume: float


def load_klines(
    data_root: Path,
    *,
    symbol: str,
    interval: str,
) -> list[Kline]:
    base = (
        data_root
        / "market"
        / "binance"
        / "spot"
        / "capital_rotation_v1"
        / "normalized"
        / interval
        / symbol
    )
    rows: list[Kline] = []
    if not base.is_dir():
        return rows
    for path in sorted(base.glob(f"{symbol}-{interval}-*.csv.gz")):
        with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
            for raw in csv.DictReader(fh):
                rows.append(
                    Kline(
                        open_time_ms=int(raw["open_time_ms"]),
                        close_time_ms=int(raw["close_time_ms"]),
                        open=float(raw["open"]),
                        high=float(raw["high"]),
                        low=float(raw["low"]),
                        close=float(raw["close"]),
                        quote_volume=float(raw["quote_asset_volume"]),
                    )
                )
    rows.sort(key=lambda row: row.open_time_ms)
    return rows


def outcome_path(
    rows: Sequence[Kline],
    *,
    observed_at_ms: int,
    horizon_hours: int = OUTCOME_HORIZON_HOURS,
) -> dict[str, Any] | None:
    if not rows:
        return None
    close_times = [row.close_time_ms for row in rows]
    idx = bisect_right(close_times, int(observed_at_ms)) - 1
    if idx < 0:
        return None
    entry = rows[idx].close
    if entry <= 0:
        return None

    stop_ms = int(observed_at_ms) + horizon_hours * 60 * 60 * 1000
    future = [
        row
        for row in rows[idx + 1 :]
        if row.open_time_ms <= stop_ms
    ]
    if not future:
        return None

    # Require the requested forward horizon to be effectively mature.
    if future[-1].close_time_ms < stop_ms - 60 * 60 * 1000:
        return None

    mfe = (max(row.high for row in future) / entry - 1.0) * 100.0
    mae = (min(row.low for row in future) / entry - 1.0) * 100.0
    hits: dict[str, Any] = {}
    for threshold in OUTCOME_THRESHOLDS_PCT:
        hit = next(
            (
                row
                for row in future
                if row.high >= entry * (1.0 + threshold / 100.0)
            ),
            None,
        )
        key = f"plus_{int(threshold)}"
        hits[key] = {
            "hit": hit is not None,
            "first_hit_at": _iso_ms(hit.open_time_ms) if hit else None,
            "time_to_hit_min": (
                (hit.open_time_ms - observed_at_ms) / 60_000.0
                if hit
                else None
            ),
        }

    return {
        "entry_price": entry,
        "mfe_72h_pct": mfe,
        "mae_72h_pct": mae,
        "horizon_hours": horizon_hours,
        "mature": True,
        **hits,
    }


def _load_replay_day(path: Path) -> Mapping[str, Any]:
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        payload = json.load(fh)
    return payload if isinstance(payload, Mapping) else {}


def iter_replay_days(
    replay_root: Path,
    *,
    start: date,
    end: date,
) -> Iterable[tuple[date, Mapping[str, Any]]]:
    current = start
    while current <= end:
        path = replay_root / "daily" / f"{current.isoformat()}.json.gz"
        if path.is_file():
            yield current, _load_replay_day(path)
        current += timedelta(days=1)


def build_holdout_validation(
    *,
    data_root: Path,
    replay_root: Path,
    holdout_start: date,
    holdout_end: date,
    rotation_threshold: float = ROTATION_THRESHOLD,
) -> dict[str, Any]:
    prior_start = holdout_start - timedelta(days=1)
    replay_rows = list(
        iter_replay_days(
            replay_root,
            start=prior_start,
            end=holdout_end,
        )
    )
    if not replay_rows:
        raise ValueError("REPLAY_ROWS_EMPTY")

    hourly_cache: dict[str, list[Kline]] = {}

    def hourly(symbol: str) -> list[Kline]:
        if symbol not in hourly_cache:
            hourly_cache[symbol] = load_klines(
                data_root,
                symbol=symbol,
                interval="1h",
            )
        return hourly_cache[symbol]

    previous_score: dict[str, float | None] = {}
    detections: list[dict[str, Any]] = []
    all_holdout_rows: list[dict[str, Any]] = []
    taxonomy_exhaustive = True
    taxonomy_coverage_values: list[float] = []

    for day, payload in replay_rows:
        sector_map = payload.get("sector_map") if isinstance(payload.get("sector_map"), Mapping) else {}
        if sector_map:
            taxonomy_exhaustive = taxonomy_exhaustive and bool(
                sector_map.get("taxonomy_exhaustive")
            )
            coverage = _num(sector_map.get("taxonomy_coverage_pct"))
            if coverage is not None:
                taxonomy_coverage_values.append(coverage)

        snapshot_at = _parse_iso_ms(payload.get("snapshot_at"))
        scores = payload.get("scores") if isinstance(payload.get("scores"), Mapping) else {}
        for row in scores.get("candidates") or []:
            if not isinstance(row, Mapping):
                continue
            symbol = str(row.get("symbol") or "").upper()
            score_map = row.get("scores") if isinstance(row.get("scores"), Mapping) else {}
            score = _num(score_map.get("rotation_potential"))
            state = str(row.get("rotation_state") or "UNKNOWN")
            component = (
                row.get("rotation_components")
                if isinstance(row.get("rotation_components"), Mapping)
                else {}
            )
            component_coverage = _num(component.get("component_coverage"))
            prior_score = previous_score.get(symbol)

            if day >= holdout_start:
                all_holdout_rows.append(
                    {
                        "day": day,
                        "snapshot_at_ms": snapshot_at,
                        "symbol": symbol,
                        "score": score,
                        "state": state,
                    }
                )

            crossing = bool(
                day >= holdout_start
                and score is not None
                and score >= rotation_threshold
                and (prior_score is None or prior_score < rotation_threshold)
            )
            if crossing:
                outcome = outcome_path(
                    hourly(symbol),
                    observed_at_ms=snapshot_at,
                )
                if outcome is not None:
                    detections.append(
                        {
                            "snapshot_day": day.isoformat(),
                            "snapshot_at": _iso_ms(snapshot_at),
                            "snapshot_at_ms": snapshot_at,
                            "symbol": symbol,
                            "rotation_potential": score,
                            "rotation_state": state,
                            "component_coverage": component_coverage,
                            "outcome": outcome,
                        }
                    )
            previous_score[symbol] = score

    def hit_rows(threshold: int) -> list[dict[str, Any]]:
        return [
            row
            for row in detections
            if bool((row["outcome"].get(f"plus_{threshold}") or {}).get("hit"))
        ]

    precision: dict[str, Any] = {}
    for threshold in (5, 10, 20):
        hit = hit_rows(threshold)
        precision[f"plus_{threshold}_hit_count"] = len(hit)
        precision[f"plus_{threshold}_hit_rate_pct"] = (
            100.0 * len(hit) / len(detections)
            if detections
            else None
        )
        times = [
            float(row["outcome"][f"plus_{threshold}"]["time_to_hit_min"])
            for row in hit
            if row["outcome"][f"plus_{threshold}"]["time_to_hit_min"] is not None
        ]
        precision[f"plus_{threshold}_median_time_to_hit_min"] = _median(times)

    mfes = [float(row["outcome"]["mfe_72h_pct"]) for row in detections]
    maes = [float(row["outcome"]["mae_72h_pct"]) for row in detections]
    false_rotation_count = sum(
        not bool((row["outcome"].get("plus_5") or {}).get("hit"))
        for row in detections
    )

    # Build outcome-defined +10% episodes strictly for evaluation. This label
    # is never fed into detection/scoring. Episodes are de-overlapped by the
    # same 72h forward horizon.
    positive_windows: dict[str, list[dict[str, Any]]] = {}
    for row in all_holdout_rows:
        outcome = outcome_path(
            hourly(row["symbol"]),
            observed_at_ms=int(row["snapshot_at_ms"]),
        )
        if outcome is None:
            continue
        plus10 = outcome["plus_10"]
        if plus10["hit"]:
            positive_windows.setdefault(row["symbol"], []).append(
                {
                    **row,
                    "hit_at_ms": _parse_iso_ms(plus10["first_hit_at"]),
                }
            )

    event_rows: list[dict[str, Any]] = []
    cooldown_ms = EVENT_COOLDOWN_HOURS * 60 * 60 * 1000
    for symbol, rows in sorted(positive_windows.items()):
        last_event_ms: int | None = None
        for row in rows:
            observed = int(row["snapshot_at_ms"])
            if last_event_ms is not None and observed - last_event_ms < cooldown_ms:
                continue
            event_rows.append(row)
            last_event_ms = observed

    caught_events: list[dict[str, Any]] = []
    for event in event_rows:
        event_start_ms = int(event["snapshot_at_ms"])
        hit_ms = int(event["hit_at_ms"])
        eligible_detections = [
            row
            for row in detections
            if row["symbol"] == event["symbol"]
            and event_start_ms - cooldown_ms <= int(row["snapshot_at_ms"]) <= hit_ms
        ]
        if not eligible_detections:
            continue
        detection = min(
            eligible_detections,
            key=lambda row: int(row["snapshot_at_ms"]),
        )
        caught_events.append(
            {
                "symbol": event["symbol"],
                "event_snapshot_day": event["day"].isoformat(),
                "event_snapshot_at": _iso_ms(event_start_ms),
                "first_plus_10_at": _iso_ms(hit_ms),
                "detection_snapshot_at": detection["snapshot_at"],
                "lead_to_plus_10_min": (
                    hit_ms - int(detection["snapshot_at_ms"])
                )
                / 60_000.0,
            }
        )

    state_breakdown: dict[str, Any] = {}
    states = sorted({row["rotation_state"] for row in detections})
    for state in states:
        rows = [row for row in detections if row["rotation_state"] == state]
        state_breakdown[state] = {
            "count": len(rows),
            "plus_10_hit_rate_pct": (
                100.0
                * sum(bool(row["outcome"]["plus_10"]["hit"]) for row in rows)
                / len(rows)
                if rows
                else None
            ),
            "median_mfe_72h_pct": _median(
                [float(row["outcome"]["mfe_72h_pct"]) for row in rows]
            ),
            "median_mae_72h_pct": _median(
                [float(row["outcome"]["mae_72h_pct"]) for row in rows]
            ),
        }

    lead_values = [
        float(row["lead_to_plus_10_min"])
        for row in caught_events
    ]
    promotion_blocked_reasons: list[str] = []
    if not taxonomy_exhaustive:
        promotion_blocked_reasons.append("NON_EXHAUSTIVE_TAXONOMY")
    promotion_blocked_reasons.append("HISTORICAL_REPLAY_HAS_NO_LIVE_IGNITION_TIER")
    promotion_blocked_reasons.append("FORWARD_SHADOW_REQUIRED_BEFORE_PROMOTION")

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "validation_type": "INDEPENDENT_HOLDOUT_OUTCOME_EVALUATION",
        "holdout_start": holdout_start.isoformat(),
        "holdout_end": holdout_end.isoformat(),
        "rotation_threshold": rotation_threshold,
        "threshold_frozen_before_holdout_review": True,
        "outcome_horizon_hours": OUTCOME_HORIZON_HOURS,
        "event_cooldown_hours": EVENT_COOLDOWN_HOURS,
        "future_outcome_feedback_into_score": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "taxonomy": {
            "exhaustive": taxonomy_exhaustive,
            "median_coverage_pct": _median(taxonomy_coverage_values),
            "minimum_coverage_pct": (
                min(taxonomy_coverage_values) if taxonomy_coverage_values else None
            ),
            "maximum_coverage_pct": (
                max(taxonomy_coverage_values) if taxonomy_coverage_values else None
            ),
        },
        "detections": {
            "count": len(detections),
            **precision,
            "false_rotation_no_plus_5_count": false_rotation_count,
            "false_rotation_no_plus_5_rate_pct": (
                100.0 * false_rotation_count / len(detections)
                if detections
                else None
            ),
            "median_mfe_72h_pct": _median(mfes),
            "median_mae_72h_pct": _median(maes),
            "state_breakdown": state_breakdown,
        },
        "recall": {
            "plus_10_event_count": len(event_rows),
            "caught_event_count": len(caught_events),
            "plus_10_episode_recall_pct": (
                100.0 * len(caught_events) / len(event_rows)
                if event_rows
                else None
            ),
            "median_lead_to_plus_10_min": _median(lead_values),
        },
        "promotion_review": {
            "eligible": False,
            "status": "NOT_PROMOTABLE_SHADOW_ONLY",
            "blocked_reasons": promotion_blocked_reasons,
        },
        "detection_rows": detections,
        "caught_event_rows": caught_events,
    }


def _rolling_median(values: Sequence[float], end_exclusive: int, lookback: int = 20) -> float | None:
    start = max(0, end_exclusive - lookback)
    sample = [value for value in values[start:end_exclusive] if value > 0]
    if len(sample) < 5:
        return None
    return float(statistics.median(sample))


def _fixture_micro_evidence(
    rows_15m: Sequence[Kline],
    rows_5m: Sequence[Kline],
    *,
    reference_at_ms: int,
) -> list[dict[str, Any]]:
    start_ms = reference_at_ms - MICRO_LOOKBACK_HOURS * 60 * 60 * 1000
    qv15 = [row.quote_volume for row in rows_15m]
    qv5 = [row.quote_volume for row in rows_5m]
    evidence: list[dict[str, Any]] = []

    for idx, row in enumerate(rows_15m):
        if not (start_ms <= row.close_time_ms <= reference_at_ms):
            continue
        vol_med = _rolling_median(qv15, idx)
        vol_ratio_15m = (
            row.quote_volume / vol_med if vol_med not in (None, 0.0) else None
        )
        return_15m = (
            (row.close / row.open - 1.0) * 100.0
            if row.open > 0
            else None
        )

        five_idx = bisect_right(
            [item.close_time_ms for item in rows_5m],
            row.close_time_ms,
        )
        recent5 = list(rows_5m[max(0, five_idx - 5):five_idx])
        positive_count = sum(item.close > item.open for item in recent5)
        persistence_up = bool(
            len(recent5) >= 4
            and positive_count >= 3
            and recent5[-1].close > recent5[0].open
        )
        five_current_idx = five_idx - 1
        vol_ratio_5m = None
        if five_current_idx >= 0:
            med5 = _rolling_median(qv5, five_current_idx)
            if med5 not in (None, 0.0):
                vol_ratio_5m = rows_5m[five_current_idx].quote_volume / med5

        flags: list[str] = []
        if return_15m is not None and return_15m >= MICRO_RETURN_MIN_PCT:
            flags.append("PRICE_VELOCITY_15M_GTE_1PCT")
        if vol_ratio_15m is not None and vol_ratio_15m >= MICRO_VOLUME_RATIO_MIN:
            flags.append("RELATIVE_VOLUME_15M_GTE_2X")
        if vol_ratio_5m is not None and vol_ratio_5m >= MICRO_VOLUME_RATIO_MIN:
            flags.append("RELATIVE_VOLUME_5M_GTE_2X")
        if persistence_up:
            flags.append("PERSISTENCE_UP_5M")

        if len(flags) >= MICRO_MIN_EVIDENCE_FAMILIES:
            evidence.append(
                {
                    "observed_at": _iso_ms(row.close_time_ms),
                    "observed_at_ms": row.close_time_ms,
                    "flags": flags,
                    "evidence_family_count": len(flags),
                    "return_15m_pct": return_15m,
                    "volume_ratio_15m": vol_ratio_15m,
                    "volume_ratio_5m": vol_ratio_5m,
                    "persistence_up_5m": persistence_up,
                }
            )
    return evidence


def build_fixture_validation(
    *,
    data_root: Path,
    fixture_config: Mapping[str, Any],
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for raw in fixture_config.get("fixtures") or []:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        reference_at = str(raw.get("reference_at") or "")
        reference_at_ms = _parse_iso_ms(reference_at)
        rows_5m = load_klines(data_root, symbol=symbol, interval="5m")
        rows_15m = load_klines(data_root, symbol=symbol, interval="15m")
        evidence = _fixture_micro_evidence(
            rows_15m,
            rows_5m,
            reference_at_ms=reference_at_ms,
        )
        first = evidence[0] if evidence else None
        strongest = (
            max(
                evidence,
                key=lambda item: (
                    int(item["evidence_family_count"]),
                    float(item.get("volume_ratio_15m") or 0.0),
                    -int(item["observed_at_ms"]),
                ),
            )
            if evidence
            else None
        )

        outcome = outcome_path(
            rows_5m,
            observed_at_ms=reference_at_ms,
        )
        rows.append(
            {
                "symbol": symbol,
                "fixture_class": raw.get("fixture_class"),
                "reference_at": reference_at,
                "selection_mode": fixture_config.get("selection_mode"),
                "micro_data": {
                    "5m_rows": len(rows_5m),
                    "15m_rows": len(rows_15m),
                    "available": bool(rows_5m and rows_15m),
                },
                "pre_reference_evidence": {
                    "captured": bool(evidence),
                    "signal_count_48h": len(evidence),
                    "first_signal": first,
                    "strongest_signal": strongest,
                    "first_signal_lead_min": (
                        (reference_at_ms - int(first["observed_at_ms"])) / 60_000.0
                        if first
                        else None
                    ),
                },
                "reference_outcome": outcome,
                "derivatives": {
                    "status": "UNAVAILABLE_IN_FIXTURE_DATASET",
                    "used_for_fixture_capture": False,
                },
                "decision_authority": DECISION_AUTHORITY,
                "execution_effect": EXECUTION_EFFECT,
            }
        )

    available = [row for row in rows if row["micro_data"]["available"]]
    captured = [
        row for row in available
        if row["pre_reference_evidence"]["captured"]
    ]
    return {
        "model": "SPOT_V4_CAPITAL_ROTATION_FIXTURE_VALIDATION_V1",
        "schema_version": SCHEMA_VERSION,
        "selection_mode": fixture_config.get("selection_mode"),
        "outcome_selected_fixture_not_holdout": True,
        "threshold_tuning_allowed": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "counts": {
            "fixtures": len(rows),
            "micro_data_available": len(available),
            "pre_reference_micro_capture": len(captured),
        },
        "pre_reference_micro_capture_rate_pct": (
            100.0 * len(captured) / len(available)
            if available
            else None
        ),
        "rows": rows,
    }
