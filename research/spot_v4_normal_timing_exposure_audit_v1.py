from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import pickle
from pathlib import Path
from statistics import median
from typing import Any

from research import mtf_structure_entry_abcd_replay_v1 as base
from research import spot_v4_parent_repair_exposure_audit_v1 as parent

MODEL = "SPOT_V4_NORMAL_TIMING_EXPOSURE_AUDIT_V1"
PREREG_SHA = "cd7c8e7165ca18c4b2524b72a0185a66cce7d296"
CHECKPOINT_SEMANTICS_VERSION = "SPOT_V4_NORMAL_TIMING_EXPOSURE_AUDIT_V1_ROW_V1"
FROZEN_AUDIT_SYMBOLS = parent.FROZEN_AUDIT_SYMBOLS


def _row_checkpoint_path(checkpoint_dir: Path, symbol: str) -> Path:
    return checkpoint_dir / f"{symbol}.json"


def _frame_sha(meta: dict[str, Any]) -> dict[str, str]:
    payload = meta.get("frame_sha256") or {}
    return {str(k): str(v) for k, v in sorted(payload.items())}


def _save_row_checkpoint(
    checkpoint_dir: Path,
    symbol: str,
    row: dict[str, Any],
    frame_meta: dict[str, Any],
    parent_row: dict[str, Any],
) -> Path:
    parent._assert_outcome_blind({"row": row})
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "1.0.0",
        "prereg_sha": PREREG_SHA,
        "checkpoint_semantics_version": CHECKPOINT_SEMANTICS_VERSION,
        "symbol": symbol,
        "frame_sha256": _frame_sha(frame_meta),
        "parent_row_sha256": base._json_hash(parent_row),
        "row_sha256": base._json_hash(row),
        "row": row,
    }
    path = _row_checkpoint_path(checkpoint_dir, symbol)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)
    return path


def _load_row_checkpoint(
    checkpoint_dir: Path,
    symbol: str,
    frame_meta: dict[str, Any],
    parent_row: dict[str, Any],
) -> tuple[dict[str, Any] | None, str]:
    path = _row_checkpoint_path(checkpoint_dir, symbol)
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
    if payload.get("parent_row_sha256") != base._json_hash(parent_row):
        return None, "PARENT_ROW_SHA_MISMATCH"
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


def _state_flags(stack: dict[str, Any]) -> dict[str, bool]:
    states = stack.get("timeframes") or {}
    s12 = states.get("12h") or {}
    s4 = states.get("4h") or {}
    s1 = states.get("1h") or {}
    s15 = states.get("15m") or {}
    s5 = states.get("5m") or {}

    parent_clear = bool(
        s4.get("available")
        and not s4.get("adverse")
        and (not s12.get("available") or not s12.get("adverse"))
    )
    primary_ready = bool(
        parent_clear
        and s15.get("available")
        and s15.get("supportive")
        and not s15.get("adverse")
        and s5.get("available")
        and s5.get("supportive")
        and not s5.get("adverse")
    )
    one_hour_aligned = bool(
        s1.get("available")
        and s1.get("supportive")
        and not s1.get("adverse")
    )
    aligned_ideal = bool(primary_ready and one_hour_aligned)
    ltf_leading = bool(primary_ready and not one_hour_aligned)
    return {
        "normal_parent_clear": parent_clear,
        "primary_ready_15m5m": primary_ready,
        "one_hour_aligned": one_hour_aligned,
        "aligned_ideal": aligned_ideal,
        "ltf_leading": ltf_leading,
    }


def _scan_symbol(item, frames, stable_at: str | None) -> dict[str, Any]:
    if not stable_at:
        return {
            "symbol": item.symbol,
            "stable_plan_anchor": False,
            "first_stable_at": None,
            "first_parent_clear_at": None,
            "first_primary_ready_at": None,
            "first_aligned_ideal_at": None,
            "first_ltf_leading_at": None,
            "primary_ready_lead_vs_baseline_minutes": None,
            "aligned_ideal_lead_vs_baseline_minutes": None,
            "primary_to_1h_alignment_minutes": None,
            "primary_without_predecision_1h_alignment": False,
            "primary_at_least_15m_before_1h_alignment": False,
        }

    baseline = base._ts(item.baseline_decision_at)
    stack_cache = parent._TrendlineStackCache(frames)

    first_parent = None
    first_primary = None
    first_aligned = None
    first_ltf = None

    cutoffs = base._candidate_cutoffs(
        frames["5m"], stable_at, item.baseline_decision_at
    )
    for cutoff in cutoffs:
        ts = base._ts(cutoff)
        if ts is None or ts < base._ts(stable_at):
            continue
        flags = _state_flags(stack_cache.stack(cutoff))
        if flags["normal_parent_clear"] and first_parent is None:
            first_parent = ts
        if flags["primary_ready_15m5m"] and first_primary is None:
            first_primary = ts
        if flags["aligned_ideal"] and first_aligned is None:
            first_aligned = ts
        if flags["ltf_leading"] and first_ltf is None:
            first_ltf = ts

    def lead(event):
        if event is None:
            return None
        return round((baseline - event).total_seconds() / 60.0, 3)

    alignment_lag = None
    no_alignment = False
    material_latency = False
    if first_primary is not None:
        if first_aligned is None:
            no_alignment = True
            material_latency = True
        else:
            alignment_lag = round(
                (first_aligned - first_primary).total_seconds() / 60.0,
                3,
            )
            material_latency = alignment_lag >= 15.0

    return {
        "symbol": item.symbol,
        "stable_plan_anchor": True,
        "first_stable_at": base._iso(stable_at),
        "first_parent_clear_at": base._iso(first_parent),
        "first_primary_ready_at": base._iso(first_primary),
        "first_aligned_ideal_at": base._iso(first_aligned),
        "first_ltf_leading_at": base._iso(first_ltf),
        "primary_ready_lead_vs_baseline_minutes": lead(first_primary),
        "aligned_ideal_lead_vs_baseline_minutes": lead(first_aligned),
        "primary_to_1h_alignment_minutes": alignment_lag,
        "primary_without_predecision_1h_alignment": no_alignment,
        "primary_at_least_15m_before_1h_alignment": material_latency,
    }


def _med(values):
    vals = [float(v) for v in values if v is not None]
    return round(median(vals), 3) if vals else None


def _summary(rows):
    stable = [r for r in rows if r["stable_plan_anchor"]]
    parent_clear = [r for r in stable if r["first_parent_clear_at"]]
    primary = [r for r in stable if r["first_primary_ready_at"]]
    aligned = [r for r in stable if r["first_aligned_ideal_at"]]
    ltf = [r for r in stable if r["first_ltf_leading_at"]]
    no_align = [
        r for r in primary
        if r["primary_without_predecision_1h_alignment"]
    ]
    material = [
        r for r in primary
        if r["primary_at_least_15m_before_1h_alignment"]
    ]

    primary_n = len(primary)
    material_n = len(material)
    predictive = bool(primary_n >= 8 and material_n >= 4)

    return {
        "sample_n": len(rows),
        "stable_plan_anchor_n": len(stable),
        "normal_parent_clear_n": len(parent_clear),
        "primary_ready_15m5m_n": primary_n,
        "primary_ready_15m5m_pct_of_stable": (
            round(100 * primary_n / len(stable), 3) if stable else None
        ),
        "aligned_ideal_n": len(aligned),
        "aligned_ideal_pct_of_stable": (
            round(100 * len(aligned) / len(stable), 3) if stable else None
        ),
        "ltf_leading_n": len(ltf),
        "ltf_leading_pct_of_stable": (
            round(100 * len(ltf) / len(stable), 3) if stable else None
        ),
        "primary_without_predecision_1h_alignment_n": len(no_align),
        "primary_at_least_15m_before_1h_alignment_n": material_n,
        "median_primary_ready_lead_vs_baseline_minutes": _med(
            [r["primary_ready_lead_vs_baseline_minutes"] for r in primary]
        ),
        "median_aligned_ideal_lead_vs_baseline_minutes": _med(
            [r["aligned_ideal_lead_vs_baseline_minutes"] for r in aligned]
        ),
        "median_primary_to_1h_alignment_minutes": _med(
            [r["primary_to_1h_alignment_minutes"] for r in primary]
        ),
        "decision_rule": {
            "primary_ready_min_required": 8,
            "material_1h_wait_latency_min_required": 4,
            "primary_ready_requirement_pass": primary_n >= 8,
            "material_latency_requirement_pass": material_n >= 4,
            "predictive_holdout_justified": predictive,
        },
        "primary_symbols": [r["symbol"] for r in primary],
        "material_latency_symbols": [r["symbol"] for r in material],
    }


def _scan_job(job):
    item, frames, stable_at = job
    return _scan_symbol(item, frames, stable_at)


def run(
    dataset_path: Path,
    frame_cache_dir: Path,
    parent_row_dir: Path,
    output: Path,
    checkpoint_dir: Path | None = None,
    workers: int = 3,
):
    dataset = json.loads(dataset_path.read_text())
    items = base.select_cohort(dataset, symbols=FROZEN_AUDIT_SYMBOLS)
    items_by_symbol = {item.symbol: item for item in items}

    rows_by_symbol: dict[str, dict[str, Any]] = {}
    checkpoint_status: dict[str, int] = {}
    checkpoint_validation = {"HIT": 0}
    jobs = []
    provenance_by_symbol: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}

    for symbol in FROZEN_AUDIT_SYMBOLS:
        item = items_by_symbol[symbol]
        frame_path = frame_cache_dir / f"{symbol}.pkl"
        if not frame_path.exists():
            raise RuntimeError(f"missing frozen frame cache: {symbol}")
        cached = pickle.load(open(frame_path, "rb"))
        frames = cached["frames"]
        meta = cached["meta"]

        parent_row, status = parent._load_row_checkpoint(
            parent_row_dir, symbol, meta
        )
        if status != "HIT" or parent_row is None:
            raise RuntimeError(
                f"parent checkpoint validation failed symbol={symbol} status={status}"
            )
        checkpoint_validation["HIT"] += 1
        provenance_by_symbol[symbol] = (meta, parent_row)

        if checkpoint_dir is not None:
            cached_row, row_status = _load_row_checkpoint(
                checkpoint_dir,
                symbol,
                meta,
                parent_row,
            )
            checkpoint_status[row_status] = checkpoint_status.get(row_status, 0) + 1
            if cached_row is not None:
                rows_by_symbol[symbol] = cached_row
                continue

        jobs.append((item, frames, parent_row.get("first_stable_at")))

    worker_count = max(1, min(int(workers), 3))
    if worker_count == 1:
        for job in jobs:
            row = _scan_job(job)
            symbol = row["symbol"]
            rows_by_symbol[symbol] = row
            if checkpoint_dir is not None:
                meta, parent_row = provenance_by_symbol[symbol]
                _save_row_checkpoint(
                    checkpoint_dir, symbol, row, meta, parent_row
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
                if checkpoint_dir is not None:
                    meta, parent_row = provenance_by_symbol[symbol]
                    _save_row_checkpoint(
                        checkpoint_dir, symbol, row, meta, parent_row
                    )

    missing = [
        symbol for symbol in FROZEN_AUDIT_SYMBOLS
        if symbol not in rows_by_symbol
    ]
    if missing:
        raise RuntimeError(
            "normal timing audit incomplete; final result prohibited until all "
            f"48 frozen symbols are present. missing={missing}"
        )

    rows = [rows_by_symbol[symbol] for symbol in FROZEN_AUDIT_SYMBOLS]
    payload = {
        "model": MODEL,
        "schema_version": "1.0.0",
        "prereg_sha": PREREG_SHA,
        "outcome_blind": True,
        "trade_actionability_asserted": False,
        "parent_checkpoint_validation": checkpoint_validation,
        "audit_symbols": list(FROZEN_AUDIT_SYMBOLS),
        "rows": rows,
        "summary": _summary(rows),
        "execution": {
            "compute": "PROCESS_POOL" if worker_count > 1 else "SERIAL",
            "workers": worker_count,
            "checkpoint_dir": str(checkpoint_dir) if checkpoint_dir else None,
            "checkpoint_semantics_version": CHECKPOINT_SEMANTICS_VERSION,
            "checkpoint_status": checkpoint_status,
            "checkpoint_rows_resumed": checkpoint_status.get("HIT", 0),
            "checkpoint_rows_computed": len(jobs),
            "semantics": "EXECUTION_ONLY_NO_AUDIT_DEFINITION_CHANGE"
        }
    }
    parent._assert_outcome_blind(payload)
    payload["result_sha256"] = base._json_hash({
        key: value for key, value in payload.items()
        if key not in {"result_sha256", "execution"}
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
    ap.add_argument("--parent-row-dir", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--checkpoint-dir")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    payload = run(
        Path(args.dataset),
        Path(args.frame_cache_dir),
        Path(args.parent_row_dir),
        Path(args.output),
        Path(args.checkpoint_dir) if args.checkpoint_dir else None,
        args.workers,
    )
    print(json.dumps({
        "result_sha256": payload["result_sha256"],
        "summary": payload["summary"],
    }, indent=2))


if __name__ == "__main__":
    main()
