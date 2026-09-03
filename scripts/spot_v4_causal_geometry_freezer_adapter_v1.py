#!/usr/bin/env python3
from __future__ import annotations

"""Forward-only exact detection-time causal geometry freezer adapter."""

import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import time
from typing import Any, Mapping

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.causal_geometry_freezer import (
    EXECUTION_EFFECT, MODEL, SCHEMA_VERSION, fetch_detection_frames,
    freeze_detection_geometry, geometry_contract,
)
from screener_v33.spot_v4.strategy_matrix_shadow import evaluate_matrix, extract_facts

RUNNER_MODEL = "SPOT_V4_CAUSAL_GEOMETRY_FREEZER_ADAPTER_RUNNER_V1"


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _iso(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _records(path: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not path.exists():
        return result
    for item in sorted(path.glob("*.json")):
        row = _load(item)
        if row:
            result[str(row.get("detection_id") or item.stem)] = row
    return result


def _after_watermark(registration: Mapping[str, Any], watermark: datetime) -> bool:
    detected = _ts(registration.get("detection_executable_fill_at") or registration.get("first_discovered_at"))
    return bool(detected is not None and detected > watermark)


def _activation_summary(*, output_root: Path, observed_at: str, watermark: str) -> dict[str, Any]:
    summary = {
        "model": RUNNER_MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "status": "ACTIVATED_NO_BACKFILL",
        "observed_at": observed_at,
        "activation_watermark_at": watermark,
        "forward_only": True,
        "historical_backfill": False,
        "immutable_snapshot": True,
        "selection_uses_outcome": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "market_fetch": True,
        "market_fetch_scope": "HISTORICAL_CLOSED_BARS_AT_OR_BEFORE_DETECTION_ONLY",
        "current_market_fetch": False,
        "geometry_contract": geometry_contract(),
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def run(
    *, early_root: Path, macro_root: Path, output_root: Path,
    observed_at: datetime | None = None, client: BinancePublicClient | None = None,
) -> dict[str, Any]:
    now = observed_at or datetime.now(UTC)
    now_iso = _iso(now)
    output_root.mkdir(parents=True, exist_ok=True)
    activation_path = output_root / "activation.json"
    snapshots_root = output_root / "snapshots"

    if not activation_path.exists():
        activation = {
            "model": RUNNER_MODEL, "schema_version": SCHEMA_VERSION,
            "activation_watermark_at": now_iso, "historical_backfill": False,
            "selection_uses_outcome": False, "execution_effect": EXECUTION_EFFECT,
        }
        _atomic_json(activation_path, activation)
        return _activation_summary(output_root=output_root, observed_at=now_iso, watermark=now_iso)

    activation = _load(activation_path)
    watermark = _ts(activation.get("activation_watermark_at"))
    if watermark is None:
        raise RuntimeError("ACTIVATION_WATERMARK_INVALID")

    early = _records(early_root / "registrations")
    macro = _records(macro_root / "registrations")
    api = client or BinancePublicClient()

    source_after_watermark = 0
    exact_macro_join_count = 0
    matched_detection_count = 0
    matched_cell_count = 0
    frozen_snapshot_count = 0
    existing_snapshot_count = 0
    fetch_error_count = 0
    freeze_error_count = 0
    ready_cell_count = 0
    evidence_missing_cell_count = 0
    samples: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    registrations = sorted(early.values(), key=lambda row: str(row.get("detection_executable_fill_at") or ""))
    for registration in registrations:
        if not _after_watermark(registration, watermark):
            continue
        source_after_watermark += 1
        detection_id = str(registration.get("detection_id") or "")
        if not detection_id:
            continue
        snapshot_path = snapshots_root / f"{detection_id}.json"
        if snapshot_path.exists():
            existing_snapshot_count += 1
            continue

        macro_row = macro.get(detection_id)
        if macro_row:
            exact_macro_join_count += 1
        facts = extract_facts(registration, macro_row)
        matrix = evaluate_matrix(facts)
        matched_cells = [cell for cell, result in matrix.items() if bool(result.get("matched"))]
        if not matched_cells:
            continue
        matched_detection_count += 1
        matched_cell_count += len(matched_cells)

        cutoff = registration.get("detection_executable_fill_at") or registration.get("first_discovered_at")
        try:
            frames = fetch_detection_frames(api, symbol=str(registration.get("symbol") or "").upper(), cutoff_at=cutoff)
        except Exception as exc:
            fetch_error_count += 1
            errors.append({"detection_id": detection_id, "stage": "FETCH", "error": f"{type(exc).__name__}:{exc}"})
            continue

        try:
            snapshot = freeze_detection_geometry(
                early_registration=registration, macro_registration=macro_row,
                matched_cells=matched_cells, frames=frames, frozen_at=now,
            )
            _atomic_json(snapshot_path, snapshot)
            frozen_snapshot_count += 1
            for cell_payload in snapshot.get("by_matrix_cell", {}).values():
                if not isinstance(cell_payload, Mapping):
                    continue
                if cell_payload.get("status") == "READY_FOR_PLANNER":
                    ready_cell_count += 1
                else:
                    evidence_missing_cell_count += 1
            if len(samples) < 20:
                samples.append({
                    "detection_id": detection_id,
                    "symbol": registration.get("symbol"),
                    "matched_cells": matched_cells,
                    "ready_cells": [cell for cell, cell_payload in snapshot.get("by_matrix_cell", {}).items()
                                    if isinstance(cell_payload, Mapping) and cell_payload.get("status") == "READY_FOR_PLANNER"],
                    "snapshot_sha256": snapshot.get("snapshot_sha256"),
                })
        except Exception as exc:
            freeze_error_count += 1
            errors.append({"detection_id": detection_id, "stage": "FREEZE", "error": f"{type(exc).__name__}:{exc}"})
            continue
        time.sleep(0.02)

    summary = {
        "model": RUNNER_MODEL,
        "geometry_model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "status": "PASS_SHADOW_CYCLE",
        "observed_at": now_iso,
        "activation_watermark_at": _iso(watermark),
        "forward_only": True,
        "historical_backfill": False,
        "immutable_snapshot": True,
        "selection_uses_outcome": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
        "market_fetch": True,
        "market_fetch_scope": "HISTORICAL_CLOSED_BARS_AT_OR_BEFORE_DETECTION_ONLY",
        "current_market_fetch": False,
        "counts": {
            "early_registration_total": len(early),
            "source_after_watermark": source_after_watermark,
            "exact_macro_join_count": exact_macro_join_count,
            "matched_detection_count": matched_detection_count,
            "matched_cell_count": matched_cell_count,
            "frozen_snapshot_count": frozen_snapshot_count,
            "existing_snapshot_count": existing_snapshot_count,
            "ready_cell_count": ready_cell_count,
            "evidence_missing_cell_count": evidence_missing_cell_count,
            "fetch_error_count": fetch_error_count,
            "freeze_error_count": freeze_error_count,
        },
        "samples": samples,
        "errors": errors[:20],
        "geometry_contract": geometry_contract(),
    }
    _atomic_json(output_root / "latest_summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1"))
    parser.add_argument("--early-root", type=Path)
    parser.add_argument("--macro-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args()
    research = args.app_root / "research"
    early_root = args.early_root or research / "spot_v4_early_entry_shadow_v1"
    macro_root = args.macro_root or research / "spot_v4_macro_context_v1"
    output_root = args.output_root or research / "spot_v4_causal_geometry_freezer_adapter_v1"
    summary = run(early_root=early_root, macro_root=macro_root, output_root=output_root)
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
