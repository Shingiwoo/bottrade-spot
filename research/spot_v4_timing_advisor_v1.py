from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from typing import Any, Mapping

import pandas as pd

from research import mtf_structure_entry_abcd_replay_v1 as base
from research import mtf_quality_timing_telemetry_v1 as telemetry
from research.mtf_parent_structure_v1 import infer_parent_structure
from research.tv_trendline_snr_reference_v1 import (
    compare_reference_with_bs_snr,
    snr_swing_hilo20_reference,
)

MODEL = "SPOT_V4_TIMING_ADVISOR_V1"
SALT = "TIMING_ADVISOR_V1_HOLDOUT|"
OLD_EXCLUDED = (
    "OPNUSDT","INITUSDT","DIAUSDT","NOMUSDT","SCRUSDT","ENSOUSDT",
    "IMXUSDT","SOMIUSDT","CFGUSDT","SLPUSDT","WDCBUSDT","EIGENUSDT",
    "HEIUSDT","COWUSDT","BREVUSDT","OGNUSDT","BEAMXUSDT","GENIUSUSDT",
)
FROZEN_HOLDOUT = (
    "CHIPUSDT","WALUSDT","ARBUSDT","WOOUSDT","BROCCOLI714USDT","AVAXUSDT",
    "FORMUSDT","1000CATUSDT","INTWBUSDT","MUBARAKUSDT","SAGAUSDT","BANKUSDT",
)

SAFETY = {
    **base.SAFETY,
    "timing_advisor_only": True,
    "entry_gate_authority": False,
    "ready_authority": False,
    "quality_ranking_authority": False,
    "candidate_drop_authority": False,
}


def _timing_support(
    frames: Mapping[str, pd.DataFrame],
    cutoff: Any,
    entry: float,
    snr: Mapping[str, Any],
) -> dict[str, Any]:
    parent = infer_parent_structure(
        frames["1h"], frames["15m"], frames["5m"],
        decision_cutoff=cutoff,
        parent_tf="1h", child_tf="15m", micro_tf="5m",
    )
    trend = base._trendline_health(frames["15m"], frames["5m"], cutoff)
    tv = snr_swing_hilo20_reference(frames["15m"], decision_cutoff=cutoff)
    comparison = (
        compare_reference_with_bs_snr(tv, snr, entry_reference=entry)
        if tv.get("available") else None
    )
    reference_room = None
    if comparison:
        reference_room = (
            ((comparison.get("distance_reference_delta") or {}).get("resistance") or {})
            .get("reference_distance_pct")
        )

    parts = {
        "parent_early_validated": (
            1 if str(parent.get("state", "")).endswith("_EARLY_VALIDATED") else 0
        ),
        "trendline_positive": 1 if trend.get("positive_line_evidence") else 0,
        "trendline_unresolved_lower_break": (
            -1 if trend.get("adverse_unresolved_lower_break") else 0
        ),
        "tv_snr_reference_room_ge_4pct": (
            1 if reference_room is not None and float(reference_room) >= 4.0 else 0
        ),
    }
    return {
        "timing_support_index": sum(parts.values()),
        "parts": parts,
        "parent_state": parent.get("state"),
        "trendline_positive": bool(trend.get("positive_line_evidence")),
        "trendline_adverse": bool(trend.get("adverse_unresolved_lower_break")),
        "tv_snr_available": bool(tv.get("available")),
        "tv_snr_reference_room_pct": reference_room,
        "meaning": "TIMING_SUPPORT_ONLY_NOT_QUALITY_SCORE",
    }


def _canonical_window(item, frames, cutoff):
    sliced = {tf: base._slice(df, cutoff) for tf, df in frames.items()}
    entry = base._latest_close(sliced["5m"])
    if entry is None or entry <= 0:
        return None

    plan, snr, anti = base._causal_plan(
        item.symbol, sliced, entry=entry, strategy=item.strategy
    )
    existing_canonical_pass = bool(
        plan.get("complete")
        and not plan.get("plan_blockers")
        and snr.get("room_gate_pass", True)
        and not anti.get("blocked", False)
    )
    stop = base._f(plan.get("invalid_below"))
    targets = plan.get("targets") or []
    tp1 = base._f((targets[0] or {}).get("price")) if targets else None
    if (
        not existing_canonical_pass
        or stop is None or tp1 is None
        or not (0 < stop < entry < tp1)
    ):
        return None

    support = _timing_support(sliced, cutoff, entry, snr)
    return {
        "cutoff": base._iso(cutoff),
        "entry": entry,
        "stop": stop,
        "tp1": tp1,
        "timing_support": support,
    }


def _baseline_outcome(item, frames):
    return base._outcome(
        frames["5m"],
        entry_at=item.baseline_decision_at,
        entry_price=item.baseline_entry,
        tp1=item.baseline_tp1,
        stop=item.baseline_invalid,
    )


def _advise(item, frames):
    windows = []
    for cutoff in base._candidate_cutoffs(
        frames["5m"], item.decision_anchor_at, item.baseline_decision_at
    ):
        window = _canonical_window(item, frames, cutoff)
        if window:
            windows.append(window)

    supportive = [
        w for w in windows
        if w["timing_support"]["timing_support_index"] >= 1
        and base._ts(w["cutoff"]) < base._ts(item.baseline_decision_at)
    ]

    if supportive:
        best_support = max(
            w["timing_support"]["timing_support_index"] for w in supportive
        )
        chosen = sorted(
            [
                w for w in supportive
                if w["timing_support"]["timing_support_index"] == best_support
            ],
            key=lambda w: w["cutoff"],
        )[0]
        status = "EARLIER_WINDOW_ADVISED"
        entry_at = chosen["cutoff"]
        entry = chosen["entry"]
        stop = chosen["stop"]
        tp1 = chosen["tp1"]
        support = chosen["timing_support"]
    else:
        status = "FALLBACK_CANONICAL_PLAN"
        entry_at = item.baseline_decision_at
        entry = item.baseline_entry
        stop = item.baseline_invalid
        tp1 = item.baseline_tp1
        support = None

    advisory_outcome = base._outcome(
        frames["5m"],
        entry_at=entry_at,
        entry_price=entry,
        tp1=tp1,
        stop=stop,
    )
    baseline_outcome = _baseline_outcome(item, frames)

    return {
        "symbol": item.symbol,
        "cluster_id": item.cluster_id,
        "advisor_status": status,
        "candidate_preserved": True,
        "canonical_candidate_dropped_by_advisor": False,
        "baseline_decision_at": item.baseline_decision_at,
        "advisory_entry_at": base._iso(entry_at),
        "lead_minutes_vs_baseline": round(
            (
                base._ts(item.baseline_decision_at) - base._ts(entry_at)
            ).total_seconds() / 60.0,
            3,
        ),
        "baseline_entry": item.baseline_entry,
        "advisory_entry": round(entry, 12),
        "entry_price_improvement_pct": round(
            (item.baseline_entry / entry - 1.0) * 100.0, 6
        ),
        "timing_support": support,
        "baseline_outcome": baseline_outcome,
        "advisory_outcome": advisory_outcome,
    }


def _eligible_symbols(dataset):
    old = set(OLD_EXCLUDED)
    symbols = [s for s in telemetry._plan_symbols(dataset) if s not in old]
    return sorted(
        symbols,
        key=lambda s: sha256((SALT + s).encode()).hexdigest(),
    )


def _summary(rows):
    if not rows:
        return {"n": 0}

    early = [r for r in rows if r["advisor_status"] == "EARLIER_WINDOW_ADVISED"]

    def metric(which, key):
        values = [
            float(r[which][key])
            for r in rows
            if r[which].get(key) is not None
        ]
        return round(median(values), 6) if values else None

    def pct(which, key):
        return round(
            100.0 * sum(bool(r[which].get(key)) for r in rows) / len(rows), 6
        )

    regressions = [
        r["symbol"] for r in rows
        if r["baseline_outcome"].get("TP1_first")
        and r["advisory_outcome"].get("SL_first")
    ]

    return {
        "n": len(rows),
        "candidate_recall_pct": round(
            100.0 * sum(bool(r["candidate_preserved"]) for r in rows) / len(rows), 6
        ),
        "earlier_advisory_count": len(early),
        "fallback_count": len(rows) - len(early),
        "early_only_median_lead_minutes": (
            round(median([r["lead_minutes_vs_baseline"] for r in early]), 6)
            if early else None
        ),
        "early_only_median_entry_price_improvement_pct": (
            round(median([r["entry_price_improvement_pct"] for r in early]), 6)
            if early else None
        ),
        "baseline": {
            "TP1_first_pct": pct("baseline_outcome", "TP1_first"),
            "SL_first_pct": pct("baseline_outcome", "SL_first"),
            "plus4_pct": pct("baseline_outcome", "hit_plus_4"),
            "plus10_pct": pct("baseline_outcome", "hit_plus_10"),
            "median_MFE24_pct": metric("baseline_outcome", "MFE_24h"),
            "median_MAE24_pct": metric("baseline_outcome", "MAE_24h"),
        },
        "advisory": {
            "TP1_first_pct": pct("advisory_outcome", "TP1_first"),
            "SL_first_pct": pct("advisory_outcome", "SL_first"),
            "plus4_pct": pct("advisory_outcome", "hit_plus_4"),
            "plus10_pct": pct("advisory_outcome", "hit_plus_10"),
            "median_MFE24_pct": metric("advisory_outcome", "MFE_24h"),
            "median_MAE24_pct": metric("advisory_outcome", "MAE_24h"),
        },
        "baseline_TP1_to_advisory_SL_regressions": regressions,
        "early_symbols": [r["symbol"] for r in early],
    }


def _compute_job(job):
    item, frames, meta = job
    row = _advise(item, frames)
    row["fetch_meta"] = meta
    return row


def run(dataset_path: Path, output: Path, workers: int = 3):
    dataset = json.loads(dataset_path.read_text())
    selected = _eligible_symbols(dataset)[:12]
    if tuple(selected) != FROZEN_HOLDOUT:
        raise RuntimeError(
            f"frozen holdout mismatch: expected={FROZEN_HOLDOUT} actual={tuple(selected)}"
        )

    items = base.select_cohort(dataset, symbols=FROZEN_HOLDOUT)
    client = base.BinancePublicClient()
    jobs = []
    failures = []

    for item in items:
        try:
            frames, meta = base._fetch_frames(client, item)
            jobs.append((item, frames, meta))
        except Exception as exc:
            failures.append({
                "symbol": item.symbol,
                "error": f"{type(exc).__name__}: {exc}",
            })

    worker_count = max(1, min(int(workers), 3))
    if worker_count == 1:
        rows = [_compute_job(job) for job in jobs]
    else:
        with ProcessPoolExecutor(max_workers=worker_count) as executor:
            rows = list(executor.map(_compute_job, jobs, chunksize=1))

    payload = {
        "model": MODEL,
        "schema_version": "1.0.0",
        "safety": SAFETY,
        "holdout_symbols": list(FROZEN_HOLDOUT),
        "rows": rows,
        "summary": _summary(rows),
        "fetch_failures": failures,
        "execution": {
            "fetch": "SEQUENTIAL",
            "compute": "PROCESS_POOL" if worker_count > 1 else "SERIAL",
            "workers": worker_count,
        },
    }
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
    ap.add_argument("--output", required=True)
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()

    payload = run(Path(args.dataset), Path(args.output), args.workers)
    print(json.dumps({
        "result_sha256": payload["result_sha256"],
        "holdout_symbols": payload["holdout_symbols"],
        "summary": payload["summary"],
        "fetch_failures": payload["fetch_failures"],
    }, indent=2))


if __name__ == "__main__":
    main()
