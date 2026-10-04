from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import math
from pathlib import Path
from statistics import median
from typing import Any

from research import mtf_structure_entry_abcd_replay_v1 as base
from research import spot_v4_normal_timing_predictive_holdout_v1_stage0 as stage0
from research import spot_v4_parent_repair_exposure_audit_v1 as parent

MODEL = "SPOT_V4_PLAN_IDENTITY_CONTINUITY_DIAGNOSTIC_V1"
PREREG_SHA = "f9ac1d1ef8a11b244e35f6db263026f9d853931f"
CHECKPOINT_SEMANTICS_VERSION = "SPOT_V4_PLAN_IDENTITY_CONTINUITY_DIAGNOSTIC_V1_ROW_V1"

FROZEN_SYMBOLS = (
    "DYMUSDT","CETUSUSDT","ARPAUSDT","AEVOUSDT","GMXUSDT","ALTUSDT",
    "ANIMEUSDT","APEUSDT","CVCUSDT","GALAUSDT","PIXELUSDT","PROVEUSDT",
    "CHRUSDT","SYNUSDT","C98USDT","ROBOUSDT","RSRUSDT","ENJUSDT",
    "TLMUSDT","BANANAUSDT","QNTBUSDT","ASTSBUSDT","FTTUSDT","SKLUSDT",
)

MASKS = {
    "FULL": (
        "strategy","lane","direction","zone_id",
        "invalid_source","support_tier","target_source",
    ),
    "NO_ZONE": (
        "strategy","lane","direction",
        "invalid_source","support_tier","target_source",
    ),
    "SOURCE_CORE": (
        "strategy","lane","direction","invalid_source","target_source",
    ),
    "OWNER_ONLY": ("strategy","lane","direction"),
}


def _checkpoint_path(checkpoint_dir: Path, symbol: str) -> Path:
    return checkpoint_dir / f"{symbol}.json"


def _frame_sha(meta: dict[str, Any]) -> dict[str, str]:
    payload = meta.get("frame_sha256") or {}
    return {str(k): str(v) for k, v in sorted(payload.items())}


def _save_checkpoint(
    checkpoint_dir: Path,
    symbol: str,
    row: dict[str, Any],
    frame_meta: dict[str, Any],
) -> Path:
    parent._assert_outcome_blind({"row": row})
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0.0",
        "prereg_sha": PREREG_SHA,
        "checkpoint_semantics_version": CHECKPOINT_SEMANTICS_VERSION,
        "symbol": symbol,
        "frame_sha256": _frame_sha(frame_meta),
        "row_sha256": base._json_hash(row),
        "row": row,
    }
    path = _checkpoint_path(checkpoint_dir, symbol)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)
    return path


def _load_checkpoint(
    checkpoint_dir: Path,
    symbol: str,
    frame_meta: dict[str, Any],
) -> tuple[dict[str, Any] | None, str]:
    path = _checkpoint_path(checkpoint_dir, symbol)
    if not path.exists():
        return None, "MISS"
    try:
        payload = json.loads(path.read_text())
    except Exception:
        return None, "INVALID_JSON"
    if payload.get("prereg_sha") != PREREG_SHA:
        return None, "PREREG_SHA_MISMATCH"
    if payload.get("checkpoint_semantics_version") != CHECKPOINT_SEMANTICS_VERSION:
        return None, "SEMANTICS_VERSION_MISMATCH"
    if payload.get("symbol") != symbol:
        return None, "SYMBOL_MISMATCH"
    if payload.get("frame_sha256") != _frame_sha(frame_meta):
        return None, "FRAME_SHA_MISMATCH"
    row = payload.get("row")
    if not isinstance(row, dict) or row.get("symbol") != symbol:
        return None, "ROW_INVALID"
    if payload.get("row_sha256") != base._json_hash(row):
        return None, "ROW_SHA_MISMATCH"
    try:
        parent._assert_outcome_blind({"row": row})
    except RuntimeError:
        return None, "OUTCOME_BLIND_GUARD_FAIL"
    return row, "HIT"


def _identity(item, snapshot: dict[str, Any]) -> dict[str, Any]:
    fp = list(snapshot["fingerprint"])
    while len(fp) < 6:
        fp.append(None)
    return {
        "strategy": item.strategy,
        "lane": item.lane,
        "direction": stage0._direction_from_geometry(snapshot),
        "zone_id": fp[2],
        "invalid_source": fp[3],
        "support_tier": fp[4],
        "target_source": fp[5],
    }


def _masked(identity: dict[str, Any], mask: str) -> tuple[Any, ...]:
    return tuple(identity.get(field) for field in MASKS[mask])


def _drift_pct(current: float, frozen: float) -> float | None:
    if frozen == 0:
        return None
    return abs(float(current) - float(frozen)) / abs(float(frozen)) * 100.0


def _zone_overlap(a: list[float], b: list[float]) -> float | None:
    if len(a) != 2 or len(b) != 2:
        return None
    a0, a1 = sorted(float(x) for x in a)
    b0, b1 = sorted(float(x) for x in b)
    union = max(a1, b1) - min(a0, b0)
    if union <= 0:
        return 1.0 if a0 == b0 and a1 == b1 else None
    inter = max(0.0, min(a1, b1) - max(a0, b0))
    return inter / union


def _geometry_diag(
    frozen: dict[str, Any],
    current: dict[str, Any],
    current_entry: float,
) -> dict[str, Any]:
    fz = frozen["entry_zone"]
    cz = current["entry_zone"]
    fm = sum(float(x) for x in fz) / 2.0
    cm = sum(float(x) for x in cz) / 2.0
    lo, hi = sorted(float(x) for x in fz)
    return {
        "entry_zone_overlap_ratio": _zone_overlap(fz, cz),
        "entry_zone_midpoint_drift_pct": _drift_pct(cm, fm),
        "invalid_below_drift_pct": _drift_pct(
            float(current["invalid_below"]), float(frozen["invalid_below"])
        ),
        "tp1_drift_pct": _drift_pct(
            float(current["tp1"]), float(frozen["tp1"])
        ),
        "current_entry_inside_frozen_zone": lo <= float(current_entry) <= hi,
    }


def _scan_symbol(item, frames) -> dict[str, Any]:
    cache = parent._CanonicalSnapshotCache(frames)
    cutoffs = base._candidate_cutoffs(
        frames["5m"], item.decision_anchor_at, item.baseline_decision_at
    )

    previous = None
    frozen_snapshot = None
    frozen_identity = None
    stable_at = None
    breaks = {
        name: {
            "at": None,
            "reason": None,
            "minutes_from_stable": None,
        }
        for name in MASKS
    }
    first_full_break = None
    baseline = base._ts(item.baseline_decision_at)

    for cutoff in cutoffs:
        snapshot = cache.snapshot(item, cutoff)

        if frozen_snapshot is None:
            if snapshot is not None and previous is not None:
                current_id = _identity(item, snapshot)
                previous_id = _identity(item, previous)
                if _masked(current_id, "FULL") == _masked(previous_id, "FULL"):
                    frozen_snapshot = snapshot
                    frozen_identity = current_id
                    stable_at = base._ts(cutoff)
            previous = snapshot
            continue

        ts = base._ts(cutoff)
        if snapshot is None:
            for name in MASKS:
                if breaks[name]["at"] is None:
                    breaks[name] = {
                        "at": base._iso(ts),
                        "reason": "SNAPSHOT_INVALID",
                        "minutes_from_stable": round(
                            (ts - stable_at).total_seconds() / 60.0, 3
                        ),
                    }
            if first_full_break is None:
                first_full_break = {
                    "at": base._iso(ts),
                    "snapshot_valid": False,
                    "changed_components": [],
                    "geometry": None,
                }
            break

        current_identity = _identity(item, snapshot)
        changed = [
            key for key in frozen_identity
            if current_identity.get(key) != frozen_identity.get(key)
        ]

        for name in MASKS:
            if breaks[name]["at"] is not None:
                continue
            if _masked(current_identity, name) != _masked(frozen_identity, name):
                mask_changes = [
                    field for field in MASKS[name]
                    if current_identity.get(field) != frozen_identity.get(field)
                ]
                breaks[name] = {
                    "at": base._iso(ts),
                    "reason": "COMPONENT_CHANGE:" + ",".join(mask_changes),
                    "minutes_from_stable": round(
                        (ts - stable_at).total_seconds() / 60.0, 3
                    ),
                }

        if breaks["FULL"]["at"] is not None and first_full_break is None:
            first_full_break = {
                "at": base._iso(ts),
                "snapshot_valid": True,
                "changed_components": changed,
                "geometry": _geometry_diag(
                    frozen_snapshot["geometry"],
                    snapshot["geometry"],
                    float(snapshot["entry"]),
                ),
            }

    survival = {
        name: breaks[name]["at"] is None
        for name in MASKS
    }
    stable_to_baseline = (
        round((baseline - stable_at).total_seconds() / 60.0, 3)
        if stable_at is not None else None
    )
    return {
        "symbol": item.symbol,
        "stable_plan_found": frozen_snapshot is not None,
        "stable_confirmed_at": base._iso(stable_at),
        "stable_to_baseline_minutes": stable_to_baseline,
        "frozen_identity": frozen_identity,
        "frozen_geometry": (
            frozen_snapshot["geometry"] if frozen_snapshot else None
        ),
        "breaks": breaks,
        "survive_to_baseline": survival,
        "first_full_break": first_full_break,
        "outcome_inspected": False,
    }


def _scan_job(job):
    item, frames = job
    return _scan_symbol(item, frames)


def _med(values):
    vals = [float(x) for x in values if x is not None and math.isfinite(float(x))]
    return round(median(vals), 6) if vals else None


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    stable = [r for r in rows if r["stable_plan_found"]]
    survive = {
        name: sum(1 for r in stable if r["survive_to_baseline"][name])
        for name in MASKS
    }
    median_break = {
        name: _med([
            r["breaks"][name]["minutes_from_stable"]
            for r in stable
            if r["breaks"][name]["at"] is not None
        ])
        for name in MASKS
    }

    full_breaks = [
        r["first_full_break"] for r in stable
        if r["first_full_break"] is not None
    ]
    valid_full_breaks = [b for b in full_breaks if b["snapshot_valid"]]
    invalid_full_breaks = [b for b in full_breaks if not b["snapshot_valid"]]

    component_counts = Counter()
    for br in valid_full_breaks:
        component_counts.update(br["changed_components"])

    valid_n = len(valid_full_breaks)
    dominant = sorted([
        component for component, count in component_counts.items()
        if valid_n and count / valid_n >= 0.5
    ])

    geometry_rows = [
        b["geometry"] for b in valid_full_breaks if b["geometry"] is not None
    ]
    drift_keys = (
        "entry_zone_midpoint_drift_pct",
        "invalid_below_drift_pct",
        "tp1_drift_pct",
    )
    drift_summary = {
        key: {
            "median": _med([g[key] for g in geometry_rows]),
            "le_0_10_n": sum(
                1 for g in geometry_rows if g[key] is not None and g[key] <= 0.10
            ),
            "le_0_25_n": sum(
                1 for g in geometry_rows if g[key] is not None and g[key] <= 0.25
            ),
            "le_0_50_n": sum(
                1 for g in geometry_rows if g[key] is not None and g[key] <= 0.50
            ),
            "le_1_00_n": sum(
                1 for g in geometry_rows if g[key] is not None and g[key] <= 1.00
            ),
        }
        for key in drift_keys
    }
    overlaps = [g["entry_zone_overlap_ratio"] for g in geometry_rows]
    overlap_summary = {
        "median": _med(overlaps),
        "ge_0_50_n": sum(1 for x in overlaps if x is not None and x >= 0.50),
        "ge_0_80_n": sum(1 for x in overlaps if x is not None and x >= 0.80),
    }

    stable_n = len(stable)
    full_pct = 100.0 * survive["FULL"] / stable_n if stable_n else 0.0
    owner_pct = 100.0 * survive["OWNER_ONLY"] / stable_n if stable_n else 0.0
    signal = bool(full_pct < 25.0 and owner_pct >= 50.0)

    return {
        "source_n": len(rows),
        "stable_plan_n": stable_n,
        "survive_to_baseline_n_by_mask": survive,
        "survive_to_baseline_pct_by_mask": {
            name: round(100.0 * count / stable_n, 3) if stable_n else None
            for name, count in survive.items()
        },
        "median_minutes_stable_to_break_by_mask": median_break,
        "first_full_break_n": len(full_breaks),
        "first_full_break_invalid_snapshot_n": len(invalid_full_breaks),
        "first_full_break_valid_component_change_n": valid_n,
        "first_full_break_component_change_counts": dict(sorted(component_counts.items())),
        "dominant_churn_components": dominant,
        "valid_full_break_geometry_drift": drift_summary,
        "valid_full_break_zone_overlap": overlap_summary,
        "valid_full_break_current_entry_inside_frozen_zone_n": sum(
            1 for g in geometry_rows if g["current_entry_inside_frozen_zone"]
        ),
        "full_vs_owner_instability_signal": {
            "rule": "FULL survival <25% AND OWNER_ONLY survival >=50%",
            "full_survival_pct": round(full_pct, 3),
            "owner_only_survival_pct": round(owner_pct, 3),
            "pass": signal,
        },
    }


def run(
    dataset_path: Path,
    frame_cache_dir: Path,
    checkpoint_dir: Path,
    output: Path,
    workers: int = 3,
):
    prereg = json.loads(
        Path(
            "research/fixtures/spot_v4_plan_identity_continuity_diagnostic_v1_preregister.json"
        ).read_text()
    )
    if tuple(prereg["fresh_cohort"]["symbols"]) != FROZEN_SYMBOLS:
        raise RuntimeError("diagnostic cohort mismatch versus preregistration")

    dataset = json.loads(dataset_path.read_text())
    items = base.select_cohort(dataset, symbols=FROZEN_SYMBOLS)
    items_by_symbol = {item.symbol: item for item in items}
    client = base.BinancePublicClient()

    rows_by_symbol: dict[str, dict[str, Any]] = {}
    jobs = []
    frame_meta_by_symbol: dict[str, dict[str, Any]] = {}
    frame_sources: dict[str, int] = {}
    checkpoint_status: dict[str, int] = {}
    failures = []

    for symbol in FROZEN_SYMBOLS:
        item = items_by_symbol[symbol]
        try:
            frames, meta, source = parent._load_or_fetch_frames(
                client, item, frame_cache_dir
            )
        except Exception as exc:
            failures.append({
                "symbol": symbol,
                "error": f"{type(exc).__name__}: {exc}",
            })
            continue

        frame_meta_by_symbol[symbol] = meta
        frame_sources[source] = frame_sources.get(source, 0) + 1
        row, status = _load_checkpoint(checkpoint_dir, symbol, meta)
        checkpoint_status[status] = checkpoint_status.get(status, 0) + 1
        if row is not None:
            rows_by_symbol[symbol] = row
        else:
            jobs.append((item, frames))

    if failures:
        raise RuntimeError(f"frame fetch failures: {failures}")

    worker_count = max(1, min(int(workers), 3))
    if worker_count == 1:
        for job in jobs:
            row = _scan_job(job)
            rows_by_symbol[row["symbol"]] = row
            _save_checkpoint(
                checkpoint_dir,
                row["symbol"],
                row,
                frame_meta_by_symbol[row["symbol"]],
            )
    else:
        with ProcessPoolExecutor(max_workers=worker_count) as executor:
            futures = {
                executor.submit(_scan_job, job): job[0].symbol
                for job in jobs
            }
            for future in as_completed(futures):
                symbol = futures[future]
                row = future.result()
                if row.get("symbol") != symbol:
                    raise RuntimeError(
                        f"worker symbol mismatch expected={symbol} actual={row.get('symbol')}"
                    )
                rows_by_symbol[symbol] = row
                _save_checkpoint(
                    checkpoint_dir,
                    symbol,
                    row,
                    frame_meta_by_symbol[symbol],
                )

    missing = [s for s in FROZEN_SYMBOLS if s not in rows_by_symbol]
    if missing:
        raise RuntimeError(
            f"diagnostic incomplete; final result prohibited. missing={missing}"
        )

    rows = [rows_by_symbol[s] for s in FROZEN_SYMBOLS]
    payload = {
        "model": MODEL,
        "schema_version": "1.0.0",
        "prereg_sha": PREREG_SHA,
        "outcome_blind": True,
        "outcome_inspected": False,
        "rows": rows,
        "summary": _summary(rows),
        "execution": {
            "workers": worker_count,
            "frame_sources": frame_sources,
            "checkpoint_status": checkpoint_status,
            "checkpoint_rows_resumed": checkpoint_status.get("HIT", 0),
            "checkpoint_rows_computed": len(jobs),
            "checkpoint_semantics_version": CHECKPOINT_SEMANTICS_VERSION,
            "semantics": "OUTCOME_BLIND_IDENTITY_DIAGNOSTIC_ONLY",
        },
    }
    parent._assert_outcome_blind(payload)
    payload["result_sha256"] = base._json_hash({
        k: v for k, v in payload.items()
        if k not in {"result_sha256", "execution"}
    })
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--dataset",
        default="research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json",
    )
    ap.add_argument("--frame-cache-dir", required=True)
    ap.add_argument("--checkpoint-dir", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    payload = run(
        Path(args.dataset),
        Path(args.frame_cache_dir),
        Path(args.checkpoint_dir),
        Path(args.output),
        args.workers,
    )
    print(json.dumps({
        "result_sha256": payload["result_sha256"],
        "summary": payload["summary"],
    }, indent=2))


if __name__ == "__main__":
    main()
