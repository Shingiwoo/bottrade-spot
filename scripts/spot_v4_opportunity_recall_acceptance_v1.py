#!/usr/bin/env python3
"""Acceptance gate for SPOT_OPPORTUNITY_RECALL_DATASET_V1.

Research-only. Validates episode identity, causal ordering, deduplication,
winner/control coverage, and mandatory regression fixtures before the
persistent-opportunity research engine is allowed to consume the dataset.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

MODEL = "SPOT_OPPORTUNITY_RECALL_ACCEPTANCE_V1"
RESEARCH_ONLY = True
DEFAULT_FIXTURES = ("VETUSDT", "FFUSDT", "TUTUSDT", "BICOUSDT", "MOVRUSDT", "ONGUSDT")
ORDERED_STAGE_FIELDS = (
    "first_internal_detected_at",
    "first_watch_at",
    "first_armed_at",
    "first_ready_at",
)
THRESHOLD_FIELDS = (
    "first_4pct_at",
    "first_8pct_at",
    "first_12pct_at",
    "first_20pct_at",
    "first_30pct_at",
    "first_50pct_at",
)


def _dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _episodes(document: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    rows = document.get("episodes")
    if not isinstance(rows, list):
        raise ValueError("DATASET_EPISODES_MISSING")
    return [row for row in rows if isinstance(row, Mapping)]


def _symbol(row: Mapping[str, Any]) -> str:
    return str(row.get("symbol") or "").upper().replace("/", "").replace("-", "")


def _episode_key(row: Mapping[str, Any]) -> str:
    return str(row.get("episode_key") or "")


def _has_exact_identity(row: Mapping[str, Any]) -> bool:
    return str(row.get("identity_quality") or "") not in {
        "",
        "MISSING_SYMBOL",
        "PROVISIONAL_SYMBOL_FALLBACK",
    }


def _reaches(row: Mapping[str, Any], threshold: float) -> bool:
    if row.get(f"first_{int(threshold)}pct_at"):
        return True
    peak = _float(row.get("peak_move_pct"))
    return peak is not None and peak >= threshold


def validate_dataset(
    document: Mapping[str, Any],
    *,
    required_fixtures: Sequence[str] = DEFAULT_FIXTURES,
) -> dict[str, Any]:
    rows = _episodes(document)
    keys = [_episode_key(row) for row in rows]
    duplicate_keys = sorted(
        key for key, count in Counter(keys).items() if key and count > 1
    )
    missing_keys = sum(not key for key in keys)

    causal_errors: list[dict[str, Any]] = []
    threshold_errors: list[dict[str, Any]] = []
    generation_to_episode: dict[tuple[str, str], set[str]] = defaultdict(set)

    for row in rows:
        symbol = _symbol(row)
        key = _episode_key(row)
        previous_name = None
        previous_time = None
        for field in ORDERED_STAGE_FIELDS:
            value = row.get(field)
            stamp = _dt(value)
            if value not in (None, "") and stamp is None:
                causal_errors.append(
                    {
                        "symbol": symbol,
                        "episode_key": key,
                        "field": field,
                        "error": "UNPARSEABLE_TIMESTAMP",
                    }
                )
                continue
            if stamp is None:
                continue
            if previous_time is not None and stamp < previous_time:
                causal_errors.append(
                    {
                        "symbol": symbol,
                        "episode_key": key,
                        "field": field,
                        "previous_field": previous_name,
                        "error": "STAGE_TIME_REGRESSION",
                    }
                )
            previous_name, previous_time = field, stamp

        detected = _dt(row.get("first_internal_detected_at"))
        for field in THRESHOLD_FIELDS:
            stamp = _dt(row.get(field))
            if detected is not None and stamp is not None and stamp < detected:
                threshold_errors.append(
                    {
                        "symbol": symbol,
                        "episode_key": key,
                        "field": field,
                        "error": "THRESHOLD_BEFORE_DETECTION",
                    }
                )

        for generation_id in row.get("generation_ids_observed") or []:
            generation_to_episode[(symbol, str(generation_id))].add(key)

    generation_collisions = [
        {
            "symbol": symbol,
            "generation_id": generation_id,
            "episode_keys": sorted(episode_keys),
        }
        for (symbol, generation_id), episode_keys in sorted(generation_to_episode.items())
        if len(episode_keys) > 1
    ]

    winners = [row for row in rows if _reaches(row, 4)]
    controls = [
        row
        for row in rows
        if not _reaches(row, 4) and _float(row.get("peak_move_pct")) is not None
    ]
    hard_misses = [row for row in winners if not row.get("first_ready_at")]

    by_symbol: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        if _symbol(row):
            by_symbol[_symbol(row)].append(row)

    fixture_results: dict[str, Any] = {}
    for raw_fixture in required_fixtures:
        fixture = str(raw_fixture).upper().replace("/", "").replace("-", "")
        matches = by_symbol.get(fixture, [])
        fixture_results[fixture] = {
            "present": bool(matches),
            "episode_count": len(matches),
            "exact_identity_episode_count": sum(_has_exact_identity(row) for row in matches),
            "has_detection_time": any(row.get("first_internal_detected_at") for row in matches),
            "reaches_4pct": any(_reaches(row, 4) for row in matches),
            "has_hard_miss": any(
                _reaches(row, 4) and not row.get("first_ready_at") for row in matches
            ),
        }

    fixture_missing = [
        symbol for symbol, result in fixture_results.items() if not result["present"]
    ]
    vet = fixture_results.get("VETUSDT", {})
    vet_fixture_pass = bool(
        vet.get("present") and vet.get("has_detection_time") and vet.get("reaches_4pct")
    )

    exact_identity_count = sum(_has_exact_identity(row) for row in rows)
    provisional_identity_count = sum(
        str(row.get("identity_quality") or "") == "PROVISIONAL_SYMBOL_FALLBACK"
        for row in rows
    )

    checks = {
        "EPISODE_IDENTITY": (
            missing_keys == 0 and exact_identity_count > 0 and not generation_collisions
        ),
        "CAUSAL_ORDERING": not causal_errors and not threshold_errors,
        "DEDUP": not duplicate_keys,
        "WINNER_CONTROL_COHORT": bool(winners) and bool(controls),
        "VET_FIXTURE": vet_fixture_pass,
    }
    checks["PHASE1_ACCEPTANCE"] = all(checks.values())

    return {
        "model": MODEL,
        "research_only": RESEARCH_ONLY,
        "dataset_schema": document.get("schema"),
        "dataset_schema_version": document.get("schema_version"),
        "checks": {name: "PASS" if passed else "FAIL" for name, passed in checks.items()},
        "summary": {
            "episode_count": len(rows),
            "exact_identity_count": exact_identity_count,
            "provisional_identity_count": provisional_identity_count,
            "winner_ge4_count": len(winners),
            "control_lt4_count": len(controls),
            "hard_miss_ge4_count": len(hard_misses),
            "duplicate_episode_key_count": len(duplicate_keys),
            "causal_error_count": len(causal_errors),
            "threshold_before_detection_count": len(threshold_errors),
            "generation_collision_count": len(generation_collisions),
            "fixture_missing_count": len(fixture_missing),
        },
        "fixtures": fixture_results,
        "errors": {
            "duplicate_episode_keys": duplicate_keys,
            "causal_errors": causal_errors,
            "threshold_before_detection": threshold_errors,
            "generation_collisions": generation_collisions,
            "fixture_missing": fixture_missing,
        },
        "mutation_contract": {
            "ready_mutation": False,
            "strategy_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--fixture",
        action="append",
        dest="fixtures",
        help="Required symbol fixture; repeat. Defaults to VET/FF/TUT/BICO/MOVR/ONG.",
    )
    args = parser.parse_args(argv)

    document = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    result = validate_dataset(
        document,
        required_fixtures=tuple(args.fixtures or DEFAULT_FIXTURES),
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["checks"]["PHASE1_ACCEPTANCE"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
