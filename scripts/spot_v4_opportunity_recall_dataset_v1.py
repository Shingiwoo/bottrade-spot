#!/usr/bin/env python3
"""Build an episode-aware Spot opportunity recall dataset.

Research-only. This module never mutates READY, paper execution, Telegram,
strategy policy, or live-order state.

The input contract is intentionally tolerant because historical Spot evidence
exists in multiple JSON/JSONL shapes. The builder preserves the strongest
available episode identity and explicitly marks symbol-only fallbacks as
provisional so observation/checkpoint rows are not silently treated as
independent setups.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence

SCHEMA = "SPOT_OPPORTUNITY_RECALL_DATASET_V1"
SCHEMA_VERSION = "1.0.0"
RESEARCH_ONLY = True

THRESHOLDS = (4, 8, 12, 20, 30, 50)
THRESHOLD_TIME_FIELDS = {
    4: ("first_4pct_at", "first_4_at"),
    8: ("first_8pct_at", "first_8_at"),
    12: ("first_12pct_at", "first_12_at"),
    20: ("first_20pct_at", "first_20_at"),
    30: ("first_30pct_at", "first_30_at"),
    50: ("first_50pct_at", "first_50_at"),
}


def _noneish(value: Any) -> bool:
    return value is None or value == "" or value == []


def _first(record: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        if not key:
            continue
        value = record.get(key)
        if not _noneish(value):
            return value
    return None


def _float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _iso(value: Any) -> str | None:
    """Normalize a timestamp to UTC ISO-8601 while retaining causal ordering."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if abs(number) > 10_000_000_000:
            number /= 1000.0
        try:
            return datetime.fromtimestamp(number, tz=timezone.utc).isoformat().replace("+00:00", "Z")
        except (OverflowError, OSError, ValueError):
            return None
    text = str(value).strip()
    if not text:
        return None
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError:
        return text
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _dt(value: Any) -> datetime | None:
    normalized = _iso(value)
    if not normalized:
        return None
    try:
        return datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError:
        return None


def _earliest(*values: Any) -> str | None:
    parsed = [(d, _iso(v)) for v in values if (d := _dt(v)) is not None]
    if parsed:
        return min(parsed, key=lambda item: item[0])[1]
    texts = [str(v) for v in values if not _noneish(v)]
    return min(texts) if texts else None


def _max_number(*values: Any) -> float | None:
    nums = [n for v in values if (n := _float(v)) is not None]
    return max(nums) if nums else None


def _pct_move(origin: Any, later: Any) -> float | None:
    a, b = _float(origin), _float(later)
    if a is None or b is None or a <= 0:
        return None
    return (b / a - 1.0) * 100.0


def _symbol(record: Mapping[str, Any]) -> str | None:
    value = _first(record, "symbol", "pair")
    if not value:
        return None
    return str(value).upper().replace("/", "").replace("-", "")


def identity(record: Mapping[str, Any]) -> tuple[str | None, str | None, str]:
    """Return (symbol, episode_key, identity_quality).

    Stable opportunity identity has priority over generation_id. A generation is
    a child of an opportunity thesis, not necessarily a new opportunity.
    """
    symbol = _symbol(record)
    if not symbol:
        return None, None, "MISSING_SYMBOL"

    for key, quality in (
        ("episode_id", "EPISODE_ID"),
        ("opportunity_episode_id", "OPPORTUNITY_EPISODE_ID"),
        ("detection_id", "DETECTION_ID"),
        ("lineage_id", "LINEAGE_ID"),
    ):
        value = record.get(key)
        if not _noneish(value):
            return symbol, f"{symbol}:{key}:{value}", quality

    return symbol, f"{symbol}:PROVISIONAL_SYMBOL", "PROVISIONAL_SYMBOL_FALLBACK"


def _records_from_document(document: Any) -> Iterator[Mapping[str, Any]]:
    if isinstance(document, list):
        for item in document:
            if isinstance(item, Mapping):
                yield item
        return
    if not isinstance(document, Mapping):
        return

    if _symbol(document):
        yield document

    for key in ("entries", "ranking", "candidates", "observations", "records", "items", "episodes", "rows"):
        value = document.get(key)
        if isinstance(value, list):
            for item in value:
                if isinstance(item, Mapping):
                    yield item


def read_records(path: str | Path) -> Iterator[Mapping[str, Any]]:
    """Read JSON or JSONL, ignoring an incomplete active trailing JSONL line."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    if path.suffix.lower() == ".jsonl":
        with path.open("r", encoding="utf-8") as handle:
            for line_no, line in enumerate(handle, 1):
                text = line.strip()
                if not text:
                    continue
                try:
                    document = json.loads(text)
                except json.JSONDecodeError:
                    remainder = handle.read()
                    if remainder.strip():
                        raise ValueError(f"invalid JSONL at {path}:{line_no}")
                    break
                yield from _records_from_document(document)
        return

    with path.open("r", encoding="utf-8") as handle:
        yield from _records_from_document(json.load(handle))


@dataclass
class Episode:
    symbol: str
    episode_key: str
    identity_quality: str
    source_rows: int = 0
    source_names: set[str] = field(default_factory=set)
    generation_ids: set[str] = field(default_factory=set)

    first_internal_detected_at: str | None = None
    first_telegram_notified_at: str | None = None
    first_detected_price: float | None = None
    first_watch_at: str | None = None
    first_armed_at: str | None = None
    first_ready_at: str | None = None

    price_at_watch: float | None = None
    price_at_armed: float | None = None
    price_at_ready: float | None = None

    first_valid_15m_structure_at: str | None = None
    first_valid_5m_execution_at: str | None = None

    peak_move_pct: float | None = None
    mae_pct: float | None = None
    max_mfe_4h: float | None = None
    max_mfe_12h: float | None = None
    max_mfe_24h: float | None = None
    max_mfe_72h: float | None = None
    max_mfe_7d: float | None = None

    first_threshold_at: dict[int, str | None] = field(
        default_factory=lambda: {threshold: None for threshold in THRESHOLDS}
    )

    blocker_at_detection: tuple[str, ...] = ()
    blocker_at_first_4pct: tuple[str, ...] = ()
    blocker_at_first_8pct: tuple[str, ...] = ()
    blocker_before_ignition: tuple[str, ...] = ()

    def merge(self, record: Mapping[str, Any], source_name: str) -> None:
        self.source_rows += 1
        self.source_names.add(source_name)
        generation = _first(record, "generation_id", "plan_generation_id")
        if generation:
            self.generation_ids.add(str(generation))

        detected = _first(
            record,
            "first_internal_detected_at",
            "first_discovered_at",
            "discovered_at",
            "detected_at",
            "checkpoint_at",
        )
        old_detected = self.first_internal_detected_at
        self.first_internal_detected_at = _earliest(self.first_internal_detected_at, detected)

        detected_price = _float(_first(
            record,
            "first_detected_price",
            "detection_price",
            "discovery_price",
            "checkpoint_price",
            "reference_price",
        ))
        if detected_price is not None and (
            self.first_detected_price is None
            or old_detected is None
            or (_dt(detected) is not None and _dt(old_detected) is not None and _dt(detected) < _dt(old_detected))
        ):
            self.first_detected_price = detected_price

        self.first_telegram_notified_at = _earliest(
            self.first_telegram_notified_at,
            _first(record, "first_telegram_notified_at", "telegram_notified_at", "sent_at"),
        )

        self._merge_stage(record, "WATCH")
        self._merge_stage(record, "ARMED")
        self._merge_stage(record, "READY")

        self.first_valid_15m_structure_at = _earliest(
            self.first_valid_15m_structure_at,
            _first(record, "first_valid_15m_structure_at", "first_15m_structure_at"),
        )
        self.first_valid_5m_execution_at = _earliest(
            self.first_valid_5m_execution_at,
            _first(record, "first_valid_5m_execution_at", "first_5m_execution_at"),
        )

        self.peak_move_pct = _max_number(
            self.peak_move_pct,
            _first(record, "peak_move_pct", "max_forward_return_pct", "mfe_pct", "checkpoint_mfe_pct"),
        )
        self.mae_pct = self._merge_mae(self.mae_pct, _first(record, "mae_pct", "max_adverse_excursion_pct"))
        self.max_mfe_4h = _max_number(self.max_mfe_4h, record.get("max_mfe_4h"))
        self.max_mfe_12h = _max_number(self.max_mfe_12h, record.get("max_mfe_12h"))
        self.max_mfe_24h = _max_number(self.max_mfe_24h, record.get("max_mfe_24h"))
        self.max_mfe_72h = _max_number(self.max_mfe_72h, record.get("max_mfe_72h"))
        self.max_mfe_7d = _max_number(self.max_mfe_7d, record.get("max_mfe_7d"))

        for threshold, fields in THRESHOLD_TIME_FIELDS.items():
            self.first_threshold_at[threshold] = _earliest(
                self.first_threshold_at[threshold],
                _first(record, *fields),
            )

        self.blocker_at_detection = self._merge_blockers(
            self.blocker_at_detection,
            record.get("blocker_at_detection"),
        )
        self.blocker_at_first_4pct = self._merge_blockers(
            self.blocker_at_first_4pct,
            record.get("blocker_at_first_4pct"),
        )
        self.blocker_at_first_8pct = self._merge_blockers(
            self.blocker_at_first_8pct,
            record.get("blocker_at_first_8pct"),
        )
        self.blocker_before_ignition = self._merge_blockers(
            self.blocker_before_ignition,
            record.get("blocker_before_ignition"),
        )

        state = str(record.get("state") or "")
        blockers = record.get("blockers")
        if state and blockers and "WATCH" in state and not self.blocker_at_detection:
            self.blocker_at_detection = self._merge_blockers((), blockers)

    @staticmethod
    def _merge_mae(old: float | None, new: Any) -> float | None:
        value = _float(new)
        if value is None:
            return old
        if old is None:
            return value
        return min(old, value)

    @staticmethod
    def _merge_blockers(old: Sequence[str], new: Any) -> tuple[str, ...]:
        values = set(old)
        if isinstance(new, str):
            values.add(new)
        elif isinstance(new, Sequence):
            values.update(str(item) for item in new if item not in (None, ""))
        return tuple(sorted(values))

    def _merge_stage(self, record: Mapping[str, Any], stage: str) -> None:
        field = f"first_{stage.lower()}_at"
        explicit_at = record.get(field)
        state = str(record.get("state") or record.get("stage") or "")
        inferred_at = None
        if stage in state.upper():
            inferred_at = _first(record, "observed_at", "trigger_at", "event_at")
        candidate_at = _earliest(explicit_at, inferred_at)
        if not candidate_at:
            return

        current_at = getattr(self, field)
        earlier = _earliest(current_at, candidate_at)
        price_field = f"price_at_{stage.lower()}"
        candidate_price = _float(_first(
            record,
            price_field,
            "entry_reference" if stage == "READY" else "",
            "event_trade_price",
            "trade_price",
            "price",
        ))
        if current_at is None or earlier != current_at:
            setattr(self, field, earlier)
            if candidate_price is not None:
                setattr(self, price_field, candidate_price)
        else:
            setattr(self, field, earlier)
            if getattr(self, price_field) is None and candidate_price is not None:
                setattr(self, price_field, candidate_price)

    def magnitude_bucket(self) -> str:
        move = self.peak_move_pct
        if move is None:
            return "MOVE_UNKNOWN"
        if move < 4:
            return "MOVE_LT4"
        if move < 8:
            return "MOVE_4_8"
        if move < 12:
            return "MOVE_8_12"
        if move < 20:
            return "MOVE_12_20"
        if move < 30:
            return "MOVE_20_30"
        if move < 50:
            return "MOVE_30_50"
        if move < 100:
            return "MOVE_50_PLUS"
        return "MOVE_100_PLUS"

    def ignition_at(self) -> str | None:
        return self.first_valid_15m_structure_at or self.first_armed_at or self.first_watch_at

    def ignition_bucket(self) -> str:
        start, ignition = _dt(self.first_internal_detected_at), _dt(self.ignition_at())
        if start is None or ignition is None:
            return "NO_IGNITION_OBSERVED"
        hours = (ignition - start).total_seconds() / 3600.0
        if hours < 0:
            return "INVALID_NEGATIVE_LATENCY"
        if hours <= 2:
            return "FAST_IGNITION"
        if hours <= 12:
            return "MEDIUM_IGNITION"
        if hours <= 72:
            return "DELAYED_IGNITION"
        if hours <= 168:
            return "LONG_DELAYED_IGNITION"
        return "DORMANT_REACTIVATION"

    def lifecycle_bucket(self) -> str:
        if not self.first_watch_at:
            return "NEVER_WATCH"
        if not self.first_armed_at:
            return "WATCH_ONLY"
        if not self.first_ready_at:
            return "ARMED_NO_READY"

        ready = _dt(self.first_ready_at)
        if ready is None:
            return "READY_TIME_UNPARSEABLE"

        crossed: list[tuple[int, datetime]] = []
        for threshold in THRESHOLDS:
            when = _dt(self.first_threshold_at.get(threshold))
            if when is not None:
                crossed.append((threshold, when))

        if not crossed:
            return "READY_THRESHOLD_TIME_UNKNOWN"

        first4 = _dt(self.first_threshold_at.get(4))
        if first4 is None or ready < first4:
            return "READY_EARLY"

        latest_before_ready = max(
            (threshold for threshold, when in crossed if when <= ready),
            default=4,
        )
        return f"READY_AFTER_{latest_before_ready}PCT"

    def reaches(self, threshold: int) -> bool:
        if self.first_threshold_at.get(threshold):
            return True
        return self.peak_move_pct is not None and self.peak_move_pct >= threshold

    def hard_miss(self, threshold: int = 4) -> bool:
        return self.reaches(threshold) and not self.first_ready_at

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "episode_key": self.episode_key,
            "identity_quality": self.identity_quality,
            "source_rows_collapsed": self.source_rows,
            "source_names": sorted(self.source_names),
            "generation_ids_observed": sorted(self.generation_ids),
            "first_internal_detected_at": self.first_internal_detected_at,
            "first_telegram_notified_at": self.first_telegram_notified_at,
            "first_detected_price": self.first_detected_price,
            "first_watch_at": self.first_watch_at,
            "first_armed_at": self.first_armed_at,
            "first_ready_at": self.first_ready_at,
            "first_4pct_at": self.first_threshold_at[4],
            "first_8pct_at": self.first_threshold_at[8],
            "first_12pct_at": self.first_threshold_at[12],
            "first_20pct_at": self.first_threshold_at[20],
            "first_30pct_at": self.first_threshold_at[30],
            "first_50pct_at": self.first_threshold_at[50],
            "price_at_watch": self.price_at_watch,
            "price_at_armed": self.price_at_armed,
            "price_at_ready": self.price_at_ready,
            "move_consumed_at_watch_pct": _pct_move(self.first_detected_price, self.price_at_watch),
            "move_consumed_at_armed_pct": _pct_move(self.first_detected_price, self.price_at_armed),
            "move_consumed_at_ready_pct": _pct_move(self.first_detected_price, self.price_at_ready),
            "first_valid_15m_structure_at": self.first_valid_15m_structure_at,
            "first_valid_5m_execution_at": self.first_valid_5m_execution_at,
            "peak_move_pct": self.peak_move_pct,
            "mae_pct": self.mae_pct,
            "max_mfe_4h": self.max_mfe_4h,
            "max_mfe_12h": self.max_mfe_12h,
            "max_mfe_24h": self.max_mfe_24h,
            "max_mfe_72h": self.max_mfe_72h,
            "max_mfe_7d": self.max_mfe_7d,
            "blocker_at_detection": list(self.blocker_at_detection),
            "blocker_at_first_4pct": list(self.blocker_at_first_4pct),
            "blocker_at_first_8pct": list(self.blocker_at_first_8pct),
            "blocker_before_ignition": list(self.blocker_before_ignition),
            "magnitude_bucket": self.magnitude_bucket(),
            "ignition_bucket": self.ignition_bucket(),
            "lifecycle_bucket": self.lifecycle_bucket(),
            "hard_miss_4pct": self.hard_miss(4),
            "hard_miss_8pct": self.hard_miss(8),
            "hard_miss_20pct": self.hard_miss(20),
        }


def build_dataset(named_records: Iterable[tuple[str, Mapping[str, Any]]]) -> dict[str, Any]:
    episodes: dict[str, Episode] = {}
    skipped_missing_symbol = 0
    identity_quality_counts: Counter[str] = Counter()

    for source_name, record in named_records:
        symbol, key, quality = identity(record)
        if not symbol or not key:
            skipped_missing_symbol += 1
            continue
        episode = episodes.get(key)
        if episode is None:
            episode = episodes[key] = Episode(
                symbol=symbol,
                episode_key=key,
                identity_quality=quality,
            )
            identity_quality_counts[quality] += 1
        episode.merge(record, source_name)

    rows = sorted(
        (episode.to_dict() for episode in episodes.values()),
        key=lambda row: (
            row["first_internal_detected_at"] or "9999",
            row["symbol"],
            row["episode_key"],
        ),
    )
    return {
        "schema": SCHEMA,
        "schema_version": SCHEMA_VERSION,
        "research_only": RESEARCH_ONLY,
        "mutation_contract": {
            "ready_mutation": False,
            "strategy_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        },
        "summary": summarize(rows, skipped_missing_symbol, identity_quality_counts),
        "episodes": rows,
    }


def _rate(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def summarize(
    rows: Sequence[Mapping[str, Any]],
    skipped_missing_symbol: int = 0,
    identity_quality_counts: Mapping[str, int] | None = None,
) -> dict[str, Any]:
    magnitude = Counter(str(row["magnitude_bucket"]) for row in rows)
    ignition = Counter(str(row["ignition_bucket"]) for row in rows)
    lifecycle = Counter(str(row["lifecycle_bucket"]) for row in rows)

    threshold_summary: dict[str, Any] = {}
    for threshold in THRESHOLDS:
        reached = [row for row in rows if row.get(f"first_{threshold}pct_at") or (
            _float(row.get("peak_move_pct")) is not None and _float(row.get("peak_move_pct")) >= threshold
        )]
        known_time = [row for row in reached if row.get(f"first_{threshold}pct_at")]
        ready_before = [
            row for row in known_time
            if _dt(row.get("first_ready_at")) is not None
            and _dt(row.get(f"first_{threshold}pct_at")) is not None
            and _dt(row.get("first_ready_at")) < _dt(row.get(f"first_{threshold}pct_at"))
        ]
        hard_miss = [row for row in reached if not row.get("first_ready_at")]
        threshold_summary[f"ge_{threshold}pct"] = {
            "reached_count": len(reached),
            "threshold_time_known_count": len(known_time),
            "ready_before_threshold_count": len(ready_before),
            "entry_recall_known_time": _rate(len(ready_before), len(known_time)),
            "hard_miss_count": len(hard_miss),
            "hard_miss_rate": _rate(len(hard_miss), len(reached)),
        }

    move_consumed = {}
    for stage in ("watch", "armed", "ready"):
        values = sorted(
            _float(row.get(f"move_consumed_at_{stage}_pct"))
            for row in rows
            if _float(row.get(f"move_consumed_at_{stage}_pct")) is not None
        )
        move_consumed[stage] = _distribution(values)

    return {
        "episode_count": len(rows),
        "skipped_missing_symbol": skipped_missing_symbol,
        "identity_quality_counts": dict(sorted((identity_quality_counts or {}).items())),
        "provisional_identity_count": sum(
            1 for row in rows if row.get("identity_quality") == "PROVISIONAL_SYMBOL_FALLBACK"
        ),
        "magnitude_counts": dict(sorted(magnitude.items())),
        "ignition_counts": dict(sorted(ignition.items())),
        "lifecycle_counts": dict(sorted(lifecycle.items())),
        "threshold_recall": threshold_summary,
        "move_consumed_distribution_pct": move_consumed,
    }


def _distribution(values: Sequence[float | None]) -> dict[str, Any]:
    clean = [float(value) for value in values if value is not None]
    if not clean:
        return {"n": 0, "median": None, "p90": None, "mean": None}
    n = len(clean)
    median = _percentile(clean, 0.5)
    p90 = _percentile(clean, 0.9)
    return {
        "n": n,
        "median": round(median, 6),
        "p90": round(p90, 6),
        "mean": round(sum(clean) / n, 6),
    }


def _percentile(values: Sequence[float], q: float) -> float:
    if not values:
        raise ValueError("values cannot be empty")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * q
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def build_from_paths(paths: Sequence[str | Path]) -> dict[str, Any]:
    def stream() -> Iterator[tuple[str, Mapping[str, Any]]]:
        for raw_path in paths:
            path = Path(raw_path)
            for record in read_records(path):
                yield path.name, record
    return build_dataset(stream())


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        action="append",
        required=True,
        help="JSON/JSONL evidence source; repeat for multiple sources",
    )
    parser.add_argument("--output", required=True, help="Output JSON path")
    args = parser.parse_args(argv)

    dataset = build_from_paths(args.input)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(dataset, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(dataset["summary"], indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
