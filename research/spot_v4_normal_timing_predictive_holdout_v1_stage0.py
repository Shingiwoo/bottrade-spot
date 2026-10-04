from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import pickle
from pathlib import Path
from typing import Any

from research import mtf_structure_entry_abcd_replay_v1 as base
from research import spot_v4_normal_timing_exposure_audit_v1 as exposure
from research import spot_v4_parent_repair_exposure_audit_v1 as parent

MODEL = "SPOT_V4_NORMAL_TIMING_PREDICTIVE_HOLDOUT_V1_STAGE0"
PREREG_SHA = "a920edd030f4bcd325594e356f49b261571a37de"
CHECKPOINT_SEMANTICS_VERSION = "NORMAL_TIMING_PREDICTIVE_V1_STAGE0_ROW_V1"

FROZEN_SYMBOLS = (
    "XECUSDT","AMDBUSDT","POWRUSDT","BARDUSDT","DUSKUSDT","DYDXUSDT",
    "USTCUSDT","RAREUSDT","NEWTUSDT","LAYERUSDT","ONEUSDT","IRENBUSDT",
    "TUSDT","RONINUSDT","AUSDT","CELRUSDT","GLMRUSDT","LQTYUSDT",
    "CTSIUSDT","PLTRBUSDT","RPLUSDT","MANAUSDT","CRWVBUSDT","BABABUSDT",
)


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


def _inside_zone(price: float, zone: list[float]) -> bool:
    if len(zone) != 2:
        return False
    lo, hi = sorted(float(x) for x in zone)
    return lo <= float(price) <= hi


def _direction_from_geometry(snapshot: dict[str, Any]) -> str:
    entry = float(snapshot["entry"])
    geometry = snapshot["geometry"]
    stop = float(geometry["invalid_below"])
    tp1 = float(geometry["tp1"])
    if stop < entry < tp1:
        return "LONG"
    return "UNKNOWN"


def _policy_flags(stack: dict[str, Any]) -> dict[str, bool]:
    flags = exposure._state_flags(stack)
    return {
        "policy_a_state": bool(flags["primary_ready_15m5m"]),
        "policy_b_state": bool(flags["aligned_ideal"]),
        "ltf_leading_state": bool(flags["ltf_leading"]),
    }


def _scan_symbol(item, frames) -> dict[str, Any]:
    snapshot_cache = parent._CanonicalSnapshotCache(frames)
    stack_cache = parent._TrendlineStackCache(frames)
    cutoffs = base._candidate_cutoffs(
        frames["5m"], item.decision_anchor_at, item.baseline_decision_at
    )

    prev_snapshot = None
    stable_snapshot = None
    stable_confirmed_at = None
    generation_break_at = None
    policy_a_at = None
    policy_b_at = None
    policy_a_entry = None
    policy_b_entry = None
    ltf_leading_at_policy_a = False

    for cutoff in cutoffs:
        snap = snapshot_cache.snapshot(item, cutoff)
        if stable_snapshot is None:
            if (
                snap is not None
                and prev_snapshot is not None
                and snap["fingerprint"] == prev_snapshot["fingerprint"]
            ):
                stable_snapshot = snap
                stable_confirmed_at = base._ts(cutoff)
            prev_snapshot = snap
            continue

        if snap is None or snap["fingerprint"] != stable_snapshot["fingerprint"]:
            generation_break_at = base._ts(cutoff)
            break

        geometry = stable_snapshot["geometry"]
        if not _inside_zone(float(snap["entry"]), geometry["entry_zone"]):
            continue

        flags = _policy_flags(stack_cache.stack(cutoff))
        if flags["policy_a_state"] and policy_a_at is None:
            policy_a_at = base._ts(cutoff)
            policy_a_entry = float(snap["entry"])
            ltf_leading_at_policy_a = bool(flags["ltf_leading_state"])
        if flags["policy_b_state"] and policy_b_at is None:
            policy_b_at = base._ts(cutoff)
            policy_b_entry = float(snap["entry"])

    baseline = base._ts(item.baseline_decision_at)

    return {
        "symbol": item.symbol,
        "stable_plan_found": stable_snapshot is not None,
        "stable_confirmed_at": base._iso(stable_confirmed_at),
        "stable_fingerprint": (
            list(stable_snapshot["fingerprint"]) if stable_snapshot else None
        ),
        "frozen_plan_identity": (
            {
                "strategy": item.strategy,
                "lane": item.lane,
                "direction": _direction_from_geometry(stable_snapshot),
            }
            if stable_snapshot else None
        ),
        "frozen_geometry": (
            stable_snapshot["geometry"] if stable_snapshot else None
        ),
        "generation_break_at": base._iso(generation_break_at),
        "policy_a_evaluable": policy_a_at is not None,
        "policy_a_at": base._iso(policy_a_at),
        "policy_a_entry": policy_a_entry,
        "policy_a_lead_vs_baseline_minutes": (
            round((baseline - policy_a_at).total_seconds() / 60.0, 3)
            if policy_a_at is not None else None
        ),
        "policy_b_early_evaluable": policy_b_at is not None,
        "policy_b_at": base._iso(policy_b_at),
        "policy_b_entry": policy_b_entry,
        "policy_b_lead_vs_baseline_minutes": (
            round((baseline - policy_b_at).total_seconds() / 60.0, 3)
            if policy_b_at is not None else None
        ),
        "policy_b_comparison_source": (
            "EARLY_1H_ALIGNED" if policy_b_at is not None else "CANONICAL_BASELINE_FALLBACK"
        ),
        "ltf_leading_at_policy_a": bool(
            policy_a_at is not None and ltf_leading_at_policy_a
        ),
        "candidate_recall_preserved": True,
        "outcome_inspected": False,
    }


def _scan_job(job):
    item, frames = job
    return _scan_symbol(item, frames)


def _summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    stable = [r for r in rows if r["stable_plan_found"]]
    policy_a = [r for r in rows if r["policy_a_evaluable"]]
    policy_b_early = [r for r in rows if r["policy_b_early_evaluable"]]
    ltf = [r for r in rows if r["ltf_leading_at_policy_a"]]
    fallback = [
        r for r in rows
        if r["policy_a_evaluable"]
        and r["policy_b_comparison_source"] == "CANONICAL_BASELINE_FALLBACK"
    ]
    gate = bool(len(policy_a) >= 8 and len(ltf) >= 4)
    return {
        "source_n": len(rows),
        "stable_plan_n": len(stable),
        "policy_a_evaluable_n": len(policy_a),
        "policy_b_early_evaluable_n": len(policy_b_early),
        "policy_b_fallback_among_policy_a_n": len(fallback),
        "ltf_leading_n": len(ltf),
        "candidate_recall_pct": 100.0,
        "outcome_open_gate": {
            "policy_a_min": 8,
            "ltf_leading_min": 4,
            "policy_a_pass": len(policy_a) >= 8,
            "ltf_leading_pass": len(ltf) >= 4,
            "pass": gate,
        },
        "policy_a_symbols": [r["symbol"] for r in policy_a],
        "ltf_leading_symbols": [r["symbol"] for r in ltf],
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
            "research/fixtures/spot_v4_normal_timing_predictive_holdout_v1_preregister.json"
        ).read_text()
    )
    if tuple(prereg["fresh_source_pool"]["symbols"]) != FROZEN_SYMBOLS:
        raise RuntimeError("fresh cohort mismatch versus preregistration")

    dataset = json.loads(dataset_path.read_text())
    items = base.select_cohort(dataset, symbols=FROZEN_SYMBOLS)
    items_by_symbol = {item.symbol: item for item in items}
    client = base.BinancePublicClient()

    rows_by_symbol: dict[str, dict[str, Any]] = {}
    jobs = []
    frame_meta_by_symbol: dict[str, dict[str, Any]] = {}
    frame_sources: dict[str, int] = {}
    checkpoint_status: dict[str, int] = {}
    fetch_failures = []

    for symbol in FROZEN_SYMBOLS:
        item = items_by_symbol[symbol]
        try:
            frames, meta, source = parent._load_or_fetch_frames(
                client, item, frame_cache_dir
            )
        except Exception as exc:
            fetch_failures.append({
                "symbol": symbol,
                "error": f"{type(exc).__name__}: {exc}",
            })
            continue

        frame_meta_by_symbol[symbol] = meta
        frame_sources[source] = frame_sources.get(source, 0) + 1
        cached_row, status = _load_checkpoint(
            checkpoint_dir, symbol, meta
        )
        checkpoint_status[status] = checkpoint_status.get(status, 0) + 1
        if cached_row is not None:
            rows_by_symbol[symbol] = cached_row
        else:
            jobs.append((item, frames))

    if fetch_failures:
        raise RuntimeError(f"frame fetch failures: {fetch_failures}")

    worker_count = max(1, min(int(workers), 3))
    if worker_count == 1:
        for job in jobs:
            row = _scan_job(job)
            symbol = row["symbol"]
            rows_by_symbol[symbol] = row
            _save_checkpoint(
                checkpoint_dir, symbol, row, frame_meta_by_symbol[symbol]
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
                    checkpoint_dir, symbol, row, frame_meta_by_symbol[symbol]
                )

    missing = [s for s in FROZEN_SYMBOLS if s not in rows_by_symbol]
    if missing:
        raise RuntimeError(
            f"stage0 incomplete; final result prohibited. missing={missing}"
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
            "semantics": "STAGE0_OUTCOME_BLIND_ONLY",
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
