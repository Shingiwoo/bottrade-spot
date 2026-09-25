"""Read-only adapter for Analytical Research Web UI (F4).

Consumes persisted A1/A2/F2 research artifacts only. It performs no market
fetch, trading decision, lifecycle mutation, or exchange action.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics
from typing import Any, Mapping

A2_MODEL = "SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1"
F2_MODEL = "SPOT_V4_EXPECTED_MOVE_RESEARCH_V1"
F2_MODE = "PRECALIBRATION"
A2_REFRESH_MODEL = "SPOT_V4_MULTI_HORIZON_OUTCOME_INCREMENTAL_REFRESH_V1"
MAX_A2_AGE_SECONDS = 3 * 3600
LANE_ENDPOINT = {"FAST": "6h", "MEDIUM": "48h", "SWING": "7d"}


class Unavailable(ValueError):
    pass


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Unavailable(f"SOURCE_UNAVAILABLE:{path.name}") from None
    if not isinstance(value, dict):
        raise Unavailable(f"SOURCE_INVALID:{path.name}")
    return value


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        raise Unavailable(f"SOURCE_UNAVAILABLE:{path.name}") from None
    rows: list[dict[str, Any]] = []
    for line in lines:
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except ValueError:
            raise Unavailable(f"SOURCE_INVALID:{path.name}") from None
        if not isinstance(value, dict):
            raise Unavailable(f"SOURCE_INVALID:{path.name}")
        rows.append(value)
    return rows


def _stamp(value: Any) -> datetime:
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise Unavailable("TIMESTAMP_INVALID") from None
    if dt.tzinfo is None:
        raise Unavailable("TIMESTAMP_INVALID")
    return dt.astimezone(timezone.utc)


def _file_sha(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        raise Unavailable(f"SOURCE_UNAVAILABLE:{path.name}") from None


def _canonical_sha(value: Any) -> str:
    raw = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise Unavailable(reason)


def _number(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 8) if values else None


def _latest_f2_bundle(f2_root: Path) -> tuple[Path, Path, Path | None]:
    frozen = f2_root / "frozen"
    candidates = sorted(frozen.glob("*/expected_move.jsonl")) if frozen.is_dir() else []
    if not candidates:
        raise Unavailable("F2_FROZEN_DATASET_MISSING")
    dataset = candidates[-1]
    summary = dataset.parent / "summary.json"
    evaluation = dataset.parent / "precalibration_evaluation.json"
    _require(summary.is_file(), "F2_FROZEN_SUMMARY_MISSING")
    return dataset, summary, evaluation if evaluation.is_file() else None


def _a1_from_a2(summary: Mapping[str, Any]) -> dict[str, Any]:
    contract = summary.get("horizon_contract")
    _require(isinstance(contract, Mapping), "A1_CONTRACT_MISSING")
    rows = []
    for lane in ("FAST", "MEDIUM", "SWING"):
        item = contract.get(lane)
        _require(isinstance(item, Mapping), f"A1_LANE_MISSING:{lane}")
        rows.append({
            "lane": lane,
            "capture_horizon": item.get("capture_horizon"),
            "research_objective_pct": item.get("research_objective_pct"),
        })
    return {
        "model": "SPOT_V4_ANALYTICAL_HORIZON_CONTRACT",
        "status": "CONTRACT_FROZEN",
        "objective_bands_are_hard_gates": bool(contract.get("objective_bands_are_hard_gates")),
        "tp1_semantics": "MINIMUM_FIRST_TRADABLE_EDGE_NOT_EXPECTED_MOVE_CAP",
        "lanes": rows,
    }


def _prediction_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_lane = Counter(str(row.get("lane") or "") for row in rows)
    quality = Counter(str(row.get("evidence_quality") or "") for row in rows)
    continuation = Counter(
        str((row.get("continuation_capacity") or {}).get("state") or "") for row in rows
    )
    magnitudes: Counter[str] = Counter()
    for row in rows:
        magnitudes.update(str(x) for x in (row.get("magnitude_candidates") or []) if x)

    def values(key: str) -> list[float]:
        return [
            value for row in rows
            if (value := _number(row.get(key))) is not None
        ]

    return {
        "row_count": len(rows),
        "lane_counts": dict(by_lane),
        "evidence_quality_counts": dict(quality),
        "continuation_state_counts": dict(continuation),
        "magnitude_candidate_occurrences": dict(magnitudes),
        "median_base_case_pct": _median(values("base_case_pct")),
        "median_primary_case_pct": _median(values("primary_case_pct")),
        "median_stretch_case_pct": _median(values("stretch_case_pct")),
    }


def _join_predictions(
    predictions: list[dict[str, Any]],
    outcomes: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for row in outcomes:
        sid = str((row.get("identity") or {}).get("signal_id") or "")
        _require(bool(sid), "A2_SIGNAL_ID_MISSING")
        _require(sid not in by_id, "A2_DUPLICATE_SIGNAL_ID")
        by_id[sid] = row

    joined: list[dict[str, Any]] = []
    maturity = Counter()
    error_values: list[float] = []
    hit_counts = Counter()
    overlap = 0

    for pred in predictions:
        identity = pred.get("identity") if isinstance(pred.get("identity"), Mapping) else {}
        sid = str(identity.get("signal_id") or "")
        lane = str(pred.get("lane") or "")
        _require(bool(sid), "F2_SIGNAL_ID_MISSING")
        _require(lane in LANE_ENDPOINT, "F2_LANE_INVALID")
        endpoint = LANE_ENDPOINT[lane]
        actual = by_id.get(sid)
        actual_view: dict[str, Any] = {
            "available": False,
            "endpoint": endpoint,
            "state": "NO_A2_OVERLAP",
            "mature_complete": False,
            "mfe_pct": None,
            "mae_pct": None,
            "close_return_pct": None,
            "prediction_error_pp": None,
            "base_hit": None,
            "primary_hit": None,
            "stretch_hit": None,
            "evaluated_at": None,
        }

        if actual is not None:
            overlap += 1
            horizons = actual.get("horizons")
            horizons = horizons if isinstance(horizons, Mapping) else {}
            h = horizons.get(endpoint)
            _require(isinstance(h, Mapping), f"A2_ENDPOINT_MISSING:{endpoint}")
            state = str(h.get("state") or "")
            complete = state == "MATURE_COMPLETE" and h.get("data_complete") is True
            mfe = _number(h.get("mfe_pct"))
            primary = _number(pred.get("primary_case_pct"))
            base = _number(pred.get("base_case_pct"))
            stretch = _number(pred.get("stretch_case_pct"))
            error = (round(mfe - primary, 8)
                     if complete and mfe is not None and primary is not None else None)
            if error is not None:
                error_values.append(error)
            actual_view.update({
                "available": True,
                "state": state,
                "mature_complete": complete,
                "mfe_pct": mfe,
                "mae_pct": _number(h.get("mae_pct")),
                "close_return_pct": _number(h.get("close_return_pct")),
                "prediction_error_pp": error,
                "base_hit": (mfe >= base) if complete and mfe is not None and base is not None else None,
                "primary_hit": (mfe >= primary) if complete and mfe is not None and primary is not None else None,
                "stretch_hit": (mfe >= stretch) if complete and mfe is not None and stretch is not None else None,
                "evaluated_at": actual.get("evaluated_at"),
            })
            maturity[f"{lane}:{state or 'UNKNOWN'}"] += 1
            if complete:
                hit_counts[f"{lane}:mature"] += 1
                for label in ("base", "primary", "stretch"):
                    if actual_view[f"{label}_hit"] is True:
                        hit_counts[f"{lane}:{label}"] += 1
        else:
            maturity[f"{lane}:NO_A2_OVERLAP"] += 1

        joined.append({
            "signal_id": sid,
            "symbol": identity.get("symbol"),
            "opportunity_id": identity.get("opportunity_id"),
            "generation_id": identity.get("generation_id"),
            "lane": lane,
            "expected_window": pred.get("expected_window"),
            "minimum_edge_pct": pred.get("minimum_edge_pct"),
            "base_case_pct": pred.get("base_case_pct"),
            "primary_case_pct": pred.get("primary_case_pct"),
            "stretch_case_pct": pred.get("stretch_case_pct"),
            "magnitude_candidates": pred.get("magnitude_candidates") or [],
            "evidence_quality": pred.get("evidence_quality"),
            "continuation_state": (pred.get("continuation_capacity") or {}).get("state"),
            "feature_cutoff_at": (pred.get("provenance") or {}).get("feature_cutoff_at"),
            "decision_at": (pred.get("provenance") or {}).get("decision_at"),
            "actual": actual_view,
        })

    joined.sort(
        key=lambda row: (
            str(row.get("decision_at") or ""),
            str(row.get("signal_id") or ""),
        ),
        reverse=True,
    )
    return joined, {
        "prediction_rows": len(predictions),
        "a2_rows": len(outcomes),
        "overlap_rows": overlap,
        "maturity_counts": dict(maturity),
        "median_primary_error_pp_mature": _median(error_values),
        "hit_counts": dict(hit_counts),
    }


def snapshot(
    research_root: Path,
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    a2_root = research_root / "spot_v4_multi_horizon_outcome_dataset_v1"
    f2_root = research_root / "spot_v4_expected_move_research_v1"

    a2_summary = _read_json(a2_root / "latest_summary.json")
    a2_attempt = _read_json(a2_root / "last_refresh_attempt.json")
    a2_rows = _read_jsonl(a2_root / "dataset.jsonl")

    _require(a2_summary.get("model") == A2_MODEL, "A2_MODEL_INVALID")
    _require(a2_summary.get("decision_authority") == "NONE", "A2_AUTHORITY_INVALID")
    _require(a2_summary.get("ready_mutation") is False, "A2_READY_MUTATION_INVALID")
    _require(a2_summary.get("paper_mutation") is False, "A2_PAPER_MUTATION_INVALID")
    _require(a2_summary.get("be_mutation") is False, "A2_BE_MUTATION_INVALID")
    _require(a2_summary.get("live_order_change") is False, "A2_LIVE_MUTATION_INVALID")
    _require(a2_summary.get("dataset_row_count") == len(a2_rows), "A2_ROW_COUNT_MISMATCH")
    expected_file_sha = a2_summary.get("dataset_file_sha256")
    if expected_file_sha:
        _require(_file_sha(a2_root / "dataset.jsonl") == expected_file_sha, "A2_FILE_HASH_MISMATCH")
    expected_canonical_sha = a2_summary.get("dataset_sha256")
    if expected_canonical_sha:
        _require(_canonical_sha(a2_rows) == expected_canonical_sha, "A2_CANONICAL_HASH_MISMATCH")

    f2_dataset, f2_summary_path, f2_evaluation_path = _latest_f2_bundle(f2_root)
    f2_summary = _read_json(f2_summary_path)
    f2_rows = _read_jsonl(f2_dataset)
    _require(f2_summary.get("model") == F2_MODEL, "F2_MODEL_INVALID")
    _require(f2_summary.get("mode") == F2_MODE, "F2_MODE_INVALID")
    _require(f2_summary.get("decision_authority") == "NONE", "F2_AUTHORITY_INVALID")
    _require(f2_summary.get("future_data_read") is False, "F2_FUTURE_READ_INVALID")
    _require(f2_summary.get("outcome_source_read") is False, "F2_OUTCOME_READ_INVALID")
    _require(f2_summary.get("output_row_count") == len(f2_rows), "F2_ROW_COUNT_MISMATCH")
    _require(_file_sha(f2_dataset) == f2_summary.get("dataset_sha256"), "F2_DATASET_HASH_MISMATCH")
    for row in f2_rows:
        authority = row.get("authority") if isinstance(row.get("authority"), Mapping) else {}
        provenance = row.get("provenance") if isinstance(row.get("provenance"), Mapping) else {}
        _require(authority.get("decision_authority") == "NONE", "F2_ROW_AUTHORITY_INVALID")
        _require(provenance.get("future_data_read") is False, "F2_ROW_FUTURE_READ_INVALID")
        _require(provenance.get("outcome_source_read") is False, "F2_ROW_OUTCOME_READ_INVALID")

    joined, comparison = _join_predictions(f2_rows, a2_rows)

    a2_evaluated = _stamp(a2_summary.get("evaluated_at"))
    age_seconds = max(0.0, (now - a2_evaluated).total_seconds())
    refresh_status = str(a2_attempt.get("status") or "UNKNOWN")
    freshness = "FRESH"
    if refresh_status != "PASS" or age_seconds > MAX_A2_AGE_SECONDS:
        freshness = "STALE"

    evaluation = _read_json(f2_evaluation_path) if f2_evaluation_path else None
    if evaluation is not None:
        _require(
            evaluation.get("prediction_regenerated_from_outcomes") is False,
            "F2_EVALUATION_BOUNDARY_INVALID",
        )
        _require(
            evaluation.get("calibration_change_allowed") is False,
            "F2_CALIBRATION_BOUNDARY_INVALID",
        )

    return {
        "model": "SPOT_V4_ANALYTICAL_RESEARCH_PRESENTATION_V1",
        "schema_version": "1.0.0",
        "a1": _a1_from_a2(a2_summary),
        "a2": {
            "model": a2_summary.get("model"),
            "evaluated_at": a2_summary.get("evaluated_at"),
            "dataset_row_count": a2_summary.get("dataset_row_count"),
            "eligible_anchor_count": a2_summary.get("eligible_anchor_count"),
            "lane_counts": a2_summary.get("lane_counts"),
            "horizons": a2_summary.get("horizons"),
            "thresholds": a2_summary.get("thresholds"),
            "incremental_refresh": a2_summary.get("incremental_refresh"),
            "refresh_attempt": a2_attempt,
            "dataset_sha256": a2_summary.get("dataset_sha256"),
        },
        "a3": {
            "model": f2_summary.get("model"),
            "mode": f2_summary.get("mode"),
            "source_git_sha": f2_summary.get("source_git_sha"),
            "source_f1_dataset_sha256": f2_summary.get("source_f1_dataset_sha256"),
            "dataset_sha256": f2_summary.get("dataset_sha256"),
            "summary": _prediction_summary(f2_rows),
            "historically_calibrated": False,
            "same_cohort_retuning_allowed": False,
            "evidence_quality_cap": "MEDIUM_UNTIL_H7_CALIBRATION",
            "frozen_evaluation": evaluation,
        },
        "predicted_vs_actual": {
            "lane_endpoint": dict(LANE_ENDPOINT),
            "summary": comparison,
            "rows": joined,
            "maturity_required_for_error": True,
        },
        "ui": {
            "status": freshness,
            "a2_age_seconds": round(age_seconds, 3),
            "a2_refresh_status": refresh_status,
            "served_at_utc": now.isoformat(),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "presentation_only": True,
            "market_fetch": False,
            "legacy_fallback": False,
        },
    }
