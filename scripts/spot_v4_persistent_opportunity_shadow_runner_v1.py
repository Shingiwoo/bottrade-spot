#!/usr/bin/env python3
"""Stateful shadow runner for SPOT_V4_PERSISTENT_OPPORTUNITY_ENGINE_V1.

Consumes explicit research observation JSON/JSONL, persists opportunity state in
a research directory, and emits a bounded summary. It does not read or mutate
canonical READY, paper positions, Telegram state, or order state.
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from spot_v4_persistent_opportunity_engine_v1 import (
    MODEL as ENGINE_MODEL,
    Opportunity,
    State,
    engine_contract,
    new_opportunity,
    requalify,
)

MODEL = "SPOT_V4_PERSISTENT_OPPORTUNITY_SHADOW_RUNNER_V1"
SCHEMA_VERSION = "1.0.0"
RESEARCH_ONLY = True


def _safe_id(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError("OPPORTUNITY_ID_REQUIRED")
    return "".join(ch if ch.isalnum() or ch in "-_.:" else "_" for ch in text)


def _atomic_json_write(path: Path, document: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(document, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def _load_opportunity(path: Path) -> Opportunity:
    raw = json.loads(path.read_text(encoding="utf-8"))
    fields = Opportunity.__dataclass_fields__
    kwargs = {key: raw[key] for key in fields if key in raw}
    return Opportunity(**kwargs)


def _records(path: Path) -> Iterable[Mapping[str, Any]]:
    if path.suffix.lower() == ".jsonl":
        with path.open("r", encoding="utf-8") as handle:
            for line_no, line in enumerate(handle, 1):
                text = line.strip()
                if not text:
                    continue
                try:
                    row = json.loads(text)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"INVALID_JSONL:{path}:{line_no}") from exc
                if not isinstance(row, Mapping):
                    raise ValueError(f"JSONL_ROW_NOT_OBJECT:{path}:{line_no}")
                yield row
        return

    document = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(document, list):
        for row in document:
            if isinstance(row, Mapping):
                yield row
        return
    if isinstance(document, Mapping):
        rows = document.get("observations")
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, Mapping):
                    yield row
            return
        yield document
        return
    raise ValueError("INPUT_DOCUMENT_UNSUPPORTED")


def _state_path(state_dir: Path, opportunity_id: str) -> Path:
    return state_dir / "opportunities" / f"{_safe_id(opportunity_id)}.json"


def process_observation(
    *,
    state_dir: Path,
    observation: Mapping[str, Any],
    persist: bool = True,
) -> Opportunity:
    opportunity_id = _safe_id(observation.get("opportunity_id"))
    state_path = _state_path(state_dir, opportunity_id)

    if state_path.exists():
        opportunity = _load_opportunity(state_path)
        symbol = observation.get("symbol")
        if symbol and str(symbol).upper() != opportunity.symbol:
            raise ValueError("SYMBOL_IDENTITY_DRIFT")
        lineage_id = observation.get("lineage_id")
        if lineage_id and opportunity.lineage_id and str(lineage_id) != opportunity.lineage_id:
            raise ValueError("LINEAGE_IDENTITY_DRIFT")
        opportunity = requalify(opportunity, observation)
    else:
        detected_at = observation.get("detected_at") or observation.get("first_detected_at")
        symbol = observation.get("symbol")
        if not detected_at:
            raise ValueError("NEW_OPPORTUNITY_DETECTION_TIME_REQUIRED")
        if not symbol:
            raise ValueError("NEW_OPPORTUNITY_SYMBOL_REQUIRED")
        opportunity = new_opportunity(
            opportunity_id=opportunity_id,
            symbol=str(symbol),
            side=str(observation.get("side") or "LONG"),
            detected_at=detected_at,
            detected_price=observation.get("detected_price"),
            lineage_id=(str(observation.get("lineage_id")) if observation.get("lineage_id") else None),
            generation_id=(str(observation.get("generation_id")) if observation.get("generation_id") else None),
        )
        # Detection rows may also contain immediate point-in-time evidence.
        if observation.get("observed_at"):
            opportunity = requalify(opportunity, observation)

    if persist:
        _atomic_json_write(state_path, opportunity.to_dict())
    return opportunity


def run(
    *,
    input_paths: Sequence[Path],
    state_dir: Path,
    persist: bool = True,
) -> dict[str, Any]:
    processed = 0
    errors: list[dict[str, Any]] = []
    touched: dict[str, Opportunity] = {}

    for input_path in input_paths:
        for row_no, observation in enumerate(_records(input_path), 1):
            try:
                opportunity = process_observation(
                    state_dir=state_dir,
                    observation=observation,
                    persist=persist,
                )
            except Exception as exc:  # bounded research runner: record and continue
                errors.append(
                    {
                        "input": str(input_path),
                        "row": row_no,
                        "opportunity_id": observation.get("opportunity_id"),
                        "error": f"{type(exc).__name__}:{exc}",
                    }
                )
                continue
            processed += 1
            touched[opportunity.opportunity_id] = opportunity

    state_counts = Counter(opportunity.state for opportunity in touched.values())
    entry_window_count = sum(
        opportunity.first_entry_window_at is not None for opportunity in touched.values()
    )
    invalidated_count = sum(
        opportunity.state == State.INVALIDATED.value for opportunity in touched.values()
    )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "engine_model": ENGINE_MODEL,
        "research_only": RESEARCH_ONLY,
        "processed_observations": processed,
        "touched_opportunities": len(touched),
        "error_count": len(errors),
        "state_counts": dict(sorted(state_counts.items())),
        "entry_window_count": entry_window_count,
        "invalidated_count": invalidated_count,
        "errors": errors[:100],
        "engine_contract": engine_contract(),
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
    parser.add_argument("--input", action="append", required=True)
    parser.add_argument("--state-dir", required=True)
    parser.add_argument("--summary", required=True)
    parser.add_argument("--no-persist", action="store_true")
    args = parser.parse_args(argv)

    state_dir = Path(args.state_dir)
    summary = run(
        input_paths=[Path(path) for path in args.input],
        state_dir=state_dir,
        persist=not args.no_persist,
    )
    summary_path = Path(args.summary)
    _atomic_json_write(summary_path, summary)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["error_count"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
