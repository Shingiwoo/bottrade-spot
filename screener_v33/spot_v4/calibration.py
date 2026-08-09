from __future__ import annotations

"""V4 forward-mover denominator and movement/remaining-edge calibration.

The implementation is deliberately audit-only.  It can score historical or
forward-frozen Spot episodes but cannot open, block, or resize a trade.
"""

from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
import math
import statistics
from typing import Any, Iterable, Mapping

VERSION = "SPOT_V4_MOVEMENT_CALIBRATION_V1"
DENOMINATOR_VERSION = "SPOT_V4_FORWARD_MOVER_DENOMINATOR_V1"
TEMPORAL_VERSION = "SPOT_V4_TEMPORAL_VALIDATION_V1"
THRESHOLDS = (4.0, 8.0, 12.0, 20.0, 50.0, 100.0)
DEFAULT_MIN_CELL_N = 20


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    if text.endswith(" UTC"):
        text = text[:-4] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def classify_move_pct(move_pct: Any) -> str:
    value = _float(move_pct)
    if value is None or value < 0:
        return "MOVE_UNKNOWN"
    if value < 10.0:
        return "MOVE_SMALL"
    if value <= 20.0:
        return "MOVE_MEDIUM"
    return "MOVE_LARGE"


def sample_status(n: int) -> str:
    if n < 20:
        return "INSUFFICIENT"
    if n < 30:
        return "PROVISIONAL"
    if n < 50:
        return "SUFFICIENT"
    return "STRONG"


def consumed_bucket(value: Any) -> str:
    number = _float(value)
    if number is None:
        return "CONSUMED_UNKNOWN"
    if number < 5:
        return "CONSUMED_LT_5"
    if number < 10:
        return "CONSUMED_5_10"
    if number < 15:
        return "CONSUMED_10_15"
    if number < 20:
        return "CONSUMED_15_20"
    if number < 40:
        return "CONSUMED_20_40"
    return "CONSUMED_GE_40"


def infer_prior_move_consumed_pct(row: Mapping[str, Any]) -> float | None:
    for key in (
        "prior_move_consumed_pct",
        "prior_move_pct",
        "pre_entry_impulse_pct",
        "episode_impulse_pct",
        "impulse_before_entry_pct",
        "move_consumed_pct",
    ):
        value = _float(row.get(key))
        if value is not None:
            return max(0.0, value)
    trigger = _float(row.get("trigger_price") or row.get("breakout_level"))
    entry = _float(row.get("entry_reference") or row.get("price"))
    if trigger and entry and trigger > 0:
        return max(0.0, (entry / trigger - 1.0) * 100.0)
    return None


def infer_remaining_edge_pct(row: Mapping[str, Any], expected_total_move_pct: float | None) -> float | None:
    explicit = _float(row.get("remaining_edge_pct"))
    if explicit is not None:
        return explicit
    if expected_total_move_pct is None:
        return None
    consumed = infer_prior_move_consumed_pct(row)
    return expected_total_move_pct if consumed is None else expected_total_move_pct - consumed


def _trigger_freshness(row: Mapping[str, Any]) -> str:
    explicit = str(row.get("trigger_freshness") or "").upper()
    if explicit:
        return explicit
    bars = _float(row.get("event_age_closed_bars"))
    if bars is None:
        return "FRESHNESS_UNKNOWN"
    if bars <= 3:
        return "FRESH"
    if bars <= 8:
        return "AGING"
    return "STALE"


def _htf_location(row: Mapping[str, Any]) -> str:
    explicit = str(row.get("htf_location") or "").upper()
    if explicit:
        return explicit
    blockers = "|".join(str(x) for x in (row.get("blockers") or [])).upper()
    if "RESISTANCE" in blockers:
        return "NEAR_HTF_RESISTANCE"
    return "HTF_LOCATION_CLEAR_OR_UNKNOWN"


def _group_keys(row: Mapping[str, Any]) -> list[tuple[str, tuple[str, ...]]]:
    setup = str(row.get("setup_family") or row.get("best_mode") or row.get("mode") or "UNKNOWN").upper()
    lane = str(row.get("lane") or row.get("source_lane") or "UNKNOWN").upper()
    regime = str(row.get("market_regime") or "UNKNOWN").upper()
    location = _htf_location(row)
    freshness = _trigger_freshness(row)
    consumed = consumed_bucket(infer_prior_move_consumed_pct(row))
    return [
        ("L1_SETUP", (setup,)),
        ("L2_SETUP_LANE", (setup, lane)),
        ("L3_PLUS_REGIME", (setup, lane, regime)),
        ("L4_PLUS_LOCATION_FRESHNESS", (setup, lane, regime, location, freshness)),
        ("L5_PLUS_PRIOR_MOVE", (setup, lane, regime, location, freshness, consumed)),
    ]


def canonical_episode_key(row: Mapping[str, Any]) -> str:
    for key in ("lineage_id", "macro_episode_id", "episode_id", "signal_id"):
        value = row.get(key)
        if value not in (None, ""):
            return f"{key}:{value}"
    return "fallback:" + "|".join(
        str(row.get(key) or "") for key in ("symbol", "created_at", "entry_reference")
    )


@dataclass
class ForwardMoverObservation:
    episode_key: str
    symbol: str
    reference_price: float
    registered_at: str
    first_discovered_at: str | None = None
    first_watch_at: str | None = None
    first_armed_at: str | None = None
    first_ready_at: str | None = None
    first_threshold_at: dict[str, str] = field(default_factory=dict)
    max_forward_return_pct: float = 0.0

    def stage(self, stage: str, at: Any) -> None:
        stamp = _ts(at)
        if stamp is None:
            return
        field_name = {
            "DISCOVERED": "first_discovered_at",
            "WATCH": "first_watch_at",
            "ARMED": "first_armed_at",
            "READY": "first_ready_at",
        }.get(str(stage).upper())
        if field_name and getattr(self, field_name) is None:
            setattr(self, field_name, stamp.isoformat())

    def sample(self, price: Any, at: Any) -> float:
        current = _float(price)
        stamp = _ts(at)
        if current is None or current <= 0 or stamp is None or self.reference_price <= 0:
            raise ValueError("valid price and timestamp required")
        move = (current / self.reference_price - 1.0) * 100.0
        self.max_forward_return_pct = max(self.max_forward_return_pct, move)
        for threshold in THRESHOLDS:
            key = f"{int(threshold)}pct"
            if move + 1e-9 >= threshold and key not in self.first_threshold_at:
                self.first_threshold_at[key] = stamp.isoformat()
        return move

    def classification(self) -> str:
        first4 = _ts(self.first_threshold_at.get("4pct"))
        if first4 is None:
            return "NO_HIGH_MOVER"
        for label, value in (
            ("READY_BEFORE_4PCT", self.first_ready_at),
            ("ARMED_BEFORE_4PCT", self.first_armed_at),
            ("WATCH_BEFORE_4PCT", self.first_watch_at),
            ("DISCOVERED_BEFORE_4PCT", self.first_discovered_at),
        ):
            stage = _ts(value)
            if stage is not None and stage <= first4:
                return label
        if self.max_forward_return_pct >= 8.0:
            return "MISSED_HIGH_MOVER"
        return "LATE_OR_UNDISCOVERED_4PCT_MOVER"


class ForwardMoverDenominator:
    def __init__(self) -> None:
        self.observations: dict[str, ForwardMoverObservation] = {}

    def register(self, *, episode_key: str, symbol: str, reference_price: float, at: Any) -> ForwardMoverObservation:
        if episode_key in self.observations:
            return self.observations[episode_key]
        stamp = _ts(at)
        if stamp is None or reference_price <= 0:
            raise ValueError("valid registration timestamp/reference price required")
        item = ForwardMoverObservation(
            episode_key=str(episode_key),
            symbol=str(symbol).upper(),
            reference_price=float(reference_price),
            registered_at=stamp.isoformat(),
        )
        self.observations[episode_key] = item
        return item

    def summary(self) -> dict[str, Any]:
        labels = Counter(item.classification() for item in self.observations.values())
        movers = [item for item in self.observations.values() if item.max_forward_return_pct >= 8.0]
        before4 = [item for item in movers if item.classification().endswith("BEFORE_4PCT")]
        return {
            "version": DENOMINATOR_VERSION,
            "execution_effect": "NONE",
            "observations": len(self.observations),
            "mature_high_movers_8pct": len(movers),
            "classifications": dict(labels),
            "discovered_or_later_stage_before_4pct_rate": len(before4) / len(movers) if movers else None,
        }


@dataclass
class _Cell:
    level: str
    key: tuple[str, ...]
    rows: list[dict[str, Any]] = field(default_factory=list)

    def metrics(self) -> dict[str, Any]:
        moves = [v for v in (_float(row.get("mfe_pct")) for row in self.rows) if v is not None]
        maes = [abs(v) for v in (_float(row.get("mae_pct")) for row in self.rows) if v is not None]
        n = len(self.rows)
        tp1 = sum(str(row.get("outcome") or row.get("ordered_tp1_outcome") or "").upper() == "TP1_FIRST" for row in self.rows)
        stop = sum(str(row.get("outcome") or row.get("ordered_tp1_outcome") or "").upper() == "STOP_FIRST" for row in self.rows)
        classes = Counter(classify_move_pct(v) for v in moves)
        probabilities = {name: classes[name] / n if n else 0.0 for name in ("MOVE_SMALL", "MOVE_MEDIUM", "MOVE_LARGE")}
        expected = max(probabilities, key=probabilities.get) if n else "MOVE_UNKNOWN"
        return {
            "level": self.level,
            "key": list(self.key),
            "sample_size": n,
            "sample_status": sample_status(n),
            "expected_move_class": expected,
            "expected_move_probability": round(probabilities.get(expected, 0.0), 6),
            "tp1_rate": round(tp1 / n, 6) if n else 0.0,
            "sl_first_rate": round(stop / n, 6) if n else 0.0,
            "median_mfe_pct": round(statistics.median(moves), 6) if moves else None,
            "median_mae_pct": round(statistics.median(maes), 6) if maes else None,
        }


class MovementBucketCalibrator:
    def __init__(self, *, min_cell_n: int = DEFAULT_MIN_CELL_N) -> None:
        self.min_cell_n = max(1, int(min_cell_n))
        self.cells: dict[tuple[str, tuple[str, ...]], _Cell] = {}
        self.training_episode_count = 0

    def fit(self, rows: Iterable[Mapping[str, Any]], *, fit_before: Any = None) -> "MovementBucketCalibrator":
        cutoff = _ts(fit_before)
        dedup: dict[str, dict[str, Any]] = {}
        for raw in rows:
            row = dict(raw)
            stamp = _ts(row.get("first_executable_at") or row.get("created_at") or row.get("trigger_at"))
            if cutoff is not None and (stamp is None or stamp >= cutoff):
                continue
            if _float(row.get("mfe_pct")) is None:
                continue
            key = canonical_episode_key(row)
            current = dedup.get(key)
            if current is None or (_float(row.get("mfe_pct")) or -1.0) > (_float(current.get("mfe_pct")) or -1.0):
                dedup[key] = row
        self.training_episode_count = len(dedup)
        for row in dedup.values():
            for level, key in _group_keys(row):
                self.cells.setdefault((level, key), _Cell(level, key)).rows.append(row)
        return self

    def annotate(self, row: Mapping[str, Any]) -> dict[str, Any]:
        candidates: list[dict[str, Any]] = []
        selected: dict[str, Any] | None = None
        for level, key in reversed(_group_keys(row)):
            cell = self.cells.get((level, key))
            if cell is None:
                continue
            metrics = cell.metrics()
            candidates.append(metrics)
            if metrics["sample_size"] >= self.min_cell_n:
                selected = metrics
                break
        if selected is None and candidates:
            selected = candidates[-1]
        result = dict(row)
        result["movement_calibration_version"] = VERSION
        result["execution_effect"] = "NONE"
        result["prior_move_consumed_pct"] = infer_prior_move_consumed_pct(row)
        if selected is None:
            result.update({
                "calibration_status": "INSUFFICIENT",
                "calibration_shadow_decision": "WATCH_ONLY",
                "remaining_edge_pct": None,
                "calibration_sample_size": 0,
            })
            return result
        expected_total = _float(selected.get("median_mfe_pct"))
        remaining = infer_remaining_edge_pct(row, expected_total)
        probability = float(selected.get("expected_move_probability") or 0.0)
        tp1_rate = float(selected.get("tp1_rate") or 0.0)
        sl_rate = float(selected.get("sl_first_rate") or 0.0)
        status = str(selected.get("sample_status"))
        decision = "NORMAL"
        reasons: list[str] = []
        if status == "INSUFFICIENT":
            decision = "WATCH_ONLY"
            reasons.append("INSUFFICIENT_SAMPLE")
        elif remaining is not None and remaining < 4.0:
            decision = "LATE_MOVE_CONSUMED"
            reasons.append("REMAINING_EDGE_BELOW_4PCT")
        elif selected["expected_move_class"] == "MOVE_SMALL" and probability >= 0.60:
            decision = "LOW_EXPECTED_MOVE"
            reasons.append("MOVE_SMALL_DOMINANT")
        elif probability >= 0.60 and tp1_rate >= 0.60 and sl_rate <= 0.35:
            decision = "HIGH_CONFIDENCE"
            reasons.append("CALIBRATED_EDGE_ALIGNED")
        else:
            reasons.append("CALIBRATION_OBSERVATION_ONLY")
        result.update({
            "expected_move_class": selected["expected_move_class"],
            "expected_move_probability": probability,
            "calibration_sample_size": selected["sample_size"],
            "calibration_status": status,
            "calibration_level": selected["level"],
            "calibration_tp1_rate": tp1_rate,
            "calibration_sl_first_rate": sl_rate,
            "calibration_median_mfe_pct": expected_total,
            "calibration_median_mae_pct": selected.get("median_mae_pct"),
            "remaining_edge_pct": round(remaining, 6) if remaining is not None else None,
            "calibration_shadow_decision": decision,
            "calibration_reasons": reasons,
            "calibration_fallback_path": candidates,
        })
        return result


__all__ = [
    "ForwardMoverDenominator",
    "ForwardMoverObservation",
    "MovementBucketCalibrator",
    "classify_move_pct",
    "infer_prior_move_consumed_pct",
    "infer_remaining_edge_pct",
]
