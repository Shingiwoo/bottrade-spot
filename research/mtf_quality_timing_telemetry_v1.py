from __future__ import annotations
import argparse, json
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import median
from typing import Any, Mapping
import pandas as pd

from research import mtf_structure_entry_abcd_replay_v1 as base
from research.mtf_parent_structure_v1 import infer_parent_structure
from research.tv_trendline_snr_reference_v1 import (
    snr_swing_hilo20_reference, compare_reference_with_bs_snr,
)

MODEL = "SPOT_V4_MTF_QUALITY_TIMING_TELEMETRY_V1"
SALT = "MTF_TELEMETRY_HOLDOUT_V1|"
LEGACY = base.DEFAULT_SYMBOLS

def _score(frames: Mapping[str,pd.DataFrame], cutoff: Any, entry: float, snr: Mapping[str,Any]):
    parent = infer_parent_structure(
        frames["1h"], frames["15m"], frames["5m"], decision_cutoff=cutoff,
        parent_tf="1h", child_tf="15m", micro_tf="5m")
    trend = base._trendline_health(frames["15m"], frames["5m"], cutoff)
    tv = snr_swing_hilo20_reference(frames["15m"], decision_cutoff=cutoff)
    comp = compare_reference_with_bs_snr(tv, snr, entry_reference=entry) if tv.get("available") else None
    room = None
    if comp:
        room = (((comp.get("distance_reference_delta") or {}).get("resistance") or {}).get("reference_distance_pct"))
    parts = {
        "parent_early_validated": 1 if str(parent.get("state","")).endswith("_EARLY_VALIDATED") else 0,
        "trendline_positive": 1 if trend.get("positive_line_evidence") else 0,
        "trendline_adverse": -1 if trend.get("adverse_unresolved_lower_break") else 0,
        "tv_snr_room_ge_4pct": 1 if room is not None and float(room) >= 4.0 else 0,
    }
    return {
        "score": sum(parts.values()), "parts": parts, "parent_state": parent.get("state"),
        "trendline_positive": bool(trend.get("positive_line_evidence")),
        "trendline_adverse": bool(trend.get("adverse_unresolved_lower_break")),
        "tv_snr_available": bool(tv.get("available")),
        "tv_snr_reference_room_pct": room, "authority": "TELEMETRY_ONLY",
    }

def _canonical_window(item, frames, cutoff):
    sliced = {tf: base._slice(df, cutoff) for tf, df in frames.items()}
    entry = base._latest_close(sliced["5m"])
    if entry is None or entry <= 0:
        return None
    plan, snr, anti = base._causal_plan(item.symbol, sliced, entry=entry, strategy=item.strategy)
    ok = bool(plan.get("complete") and not plan.get("plan_blockers")
              and snr.get("room_gate_pass", True) and not anti.get("blocked", False))
    stop = base._f(plan.get("invalid_below"))
    targets = plan.get("targets") or []
    tp1 = base._f((targets[0] or {}).get("price")) if targets else None
    if not ok or stop is None or tp1 is None or not (0 < stop < entry < tp1):
        return None
    return {
        "cutoff": base._iso(cutoff), "entry": entry, "stop": stop, "tp1": tp1,
        "telemetry": _score(sliced, cutoff, entry, snr),
    }

def _baseline_telemetry(item, frames):
    cutoff = base._ts(item.baseline_decision_at)
    sliced = {tf: base._slice(df, cutoff) for tf, df in frames.items()}
    snr = base.extract_support_resistance(
        {"15m": sliced.get("15m",pd.DataFrame()),
         "1h": sliced.get("1h",pd.DataFrame()),
         "4h": sliced.get("4h",pd.DataFrame())},
        entry_reference=item.baseline_entry)
    return _score(sliced, cutoff, item.baseline_entry, snr)

def _advisory(item, frames):
    windows = []
    for cutoff in base._candidate_cutoffs(frames["5m"], item.decision_anchor_at, item.baseline_decision_at):
        w = _canonical_window(item, frames, cutoff)
        if w:
            windows.append(w)
    supportive = [
        w for w in windows
        if w["telemetry"]["score"] >= 1
        and base._ts(w["cutoff"]) < base._ts(item.baseline_decision_at)
    ]
    if supportive:
        best = max(w["telemetry"]["score"] for w in supportive)
        chosen = sorted(
            [w for w in supportive if w["telemetry"]["score"] == best],
            key=lambda w: w["cutoff"])[0]
        source = "EARLIER_SUPPORTIVE_TELEMETRY_WINDOW"
        entry_at, entry, stop, tp1 = chosen["cutoff"], chosen["entry"], chosen["stop"], chosen["tp1"]
        telemetry = chosen["telemetry"]
    else:
        source = "FALLBACK_FROZEN_BASELINE"
        entry_at, entry, stop, tp1 = (
            item.baseline_decision_at, item.baseline_entry,
            item.baseline_invalid, item.baseline_tp1)
        telemetry = _baseline_telemetry(item, frames)

    outcome = base._outcome(frames["5m"], entry_at=entry_at, entry_price=entry, tp1=tp1, stop=stop)
    risk = (entry-stop)/entry*100 if 0 < stop < entry else None
    reward = (tp1/entry-1)*100 if tp1 > entry else None
    return {
        "symbol": item.symbol, "cluster_id": item.cluster_id, "source": source,
        "baseline_decision_at": item.baseline_decision_at,
        "advisory_entry_at": base._iso(entry_at),
        "advisory_lead_minutes_vs_baseline": round(
            (base._ts(item.baseline_decision_at)-base._ts(entry_at)).total_seconds()/60, 3),
        "baseline_entry": item.baseline_entry, "advisory_entry": round(entry,12),
        "entry_price_improvement_pct": round((item.baseline_entry/entry-1)*100,6),
        "RR_at_entry": round(reward/risk,6) if risk and risk > 0 and reward is not None else None,
        "telemetry": telemetry, "baseline_telemetry": _baseline_telemetry(item, frames),
        "candidate_preserved": True,
        "canonical_candidate_dropped_by_telemetry": False,
        **outcome,
    }

def _plan_symbols(dataset):
    eligible = set()
    for row in dataset.get("rows") or []:
        if not isinstance(row, dict):
            continue
        symbol = str(row.get("symbol") or "")
        if not symbol.endswith("USDT") or symbol in LEGACY:
            continue
        for plan in row.get("owner_plans") or []:
            if not isinstance(plan, dict):
                continue
            targets = plan.get("targets") or []
            if (plan.get("decision_at")
                and base._f(plan.get("entry_price")) is not None
                and base._f(plan.get("invalidation_price")) is not None
                and targets and base._f((targets[0] or {}).get("price")) is not None):
                eligible.add(symbol)
                break
    return sorted(eligible, key=lambda s: sha256((SALT+s).encode()).hexdigest())

def _summary(rows):
    if not rows:
        return {"n": 0}
    earlier = [r for r in rows if r["source"].startswith("EARLIER")]
    def med(key, subset=None):
        subset = rows if subset is None else subset
        values = [float(r[key]) for r in subset if r.get(key) is not None]
        return round(median(values),6) if values else None
    buckets = {}
    for score in sorted({int(r["baseline_telemetry"]["score"]) for r in rows}):
        group = [r for r in rows if int(r["baseline_telemetry"]["score"]) == score]
        buckets[str(score)] = {
            "n": len(group),
            "TP1_first_pct": round(100*sum(bool(x.get("TP1_first")) for x in group)/len(group),6),
            "median_MFE24_pct": med("MFE_24h", group),
            "median_MAE24_pct": med("MAE_24h", group),
        }
    return {
        "n": len(rows),
        "candidate_recall_pct": round(100*sum(bool(r["candidate_preserved"]) for r in rows)/len(rows),6),
        "earlier_advisory_count": len(earlier),
        "fallback_count": len(rows)-len(earlier),
        "median_lead_min": med("advisory_lead_minutes_vs_baseline"),
        "median_entry_price_improvement_pct": med("entry_price_improvement_pct"),
        "TP1_first_pct": round(100*sum(bool(r.get("TP1_first")) for r in rows)/len(rows),6),
        "SL_first_pct": round(100*sum(bool(r.get("SL_first")) for r in rows)/len(rows),6),
        "plus4_pct": round(100*sum(bool(r.get("hit_plus_4")) for r in rows)/len(rows),6),
        "plus10_pct": round(100*sum(bool(r.get("hit_plus_10")) for r in rows)/len(rows),6),
        "baseline_score_buckets": buckets,
    }

def _compute_job(job):
    cohort, item, frames, meta = job
    row = _advisory(item, frames)
    row["fetch_meta"] = meta
    return cohort, row


def run(dataset_path: Path, output: Path, holdout_size: int = 12, workers: int = 1):
    dataset = json.loads(dataset_path.read_text())
    holdout_symbols = _plan_symbols(dataset)[:holdout_size]
    cohorts = {
        "legacy": base.select_cohort(dataset, symbols=LEGACY),
        "holdout": base.select_cohort(dataset, symbols=holdout_symbols),
    }
    client = base.BinancePublicClient()
    payload = {
        "model": MODEL,
        "safety": {**base.SAFETY, "telemetry_only": True, "candidate_drop_authority": False},
        "holdout_symbols_frozen": holdout_symbols,
        "legacy": [], "holdout": [], "fetch_failures": [],
    }

    # Fetch stays serial to avoid multiplying Binance request pressure.
    # Only independent per-symbol CPU work is parallelized. executor.map()
    # preserves input order, so cohort/result ordering remains deterministic.
    jobs = []
    for cohort, items in cohorts.items():
        for item in items:
            try:
                frames, meta = base._fetch_frames(client, item)
                jobs.append((cohort, item, frames, meta))
            except Exception as exc:
                payload["fetch_failures"].append({
                    "cohort": cohort, "symbol": item.symbol,
                    "error": f"{type(exc).__name__}: {exc}"})

    worker_count = max(1, min(int(workers), 3))
    if worker_count == 1:
        results = [_compute_job(job) for job in jobs]
    else:
        with ProcessPoolExecutor(max_workers=worker_count) as executor:
            results = list(executor.map(_compute_job, jobs, chunksize=1))

    for cohort, row in results:
        payload[cohort].append(row)

    payload["legacy_summary"] = _summary(payload["legacy"])
    payload["holdout_summary"] = _summary(payload["holdout"])
    payload["execution"] = {
        "fetch": "SEQUENTIAL",
        "compute": "SERIAL" if worker_count == 1 else "PROCESS_POOL",
        "workers": worker_count,
        "semantics": "EXECUTION_ONLY_NO_RULE_CHANGE",
    }
    payload["result_sha256"] = base._json_hash({
        k:v for k,v in payload.items()
        if k not in {"result_sha256", "execution"}
    })
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True))
    return payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json")
    ap.add_argument("--output", required=True)
    ap.add_argument("--holdout-size", type=int, default=12)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    payload = run(Path(args.dataset), Path(args.output), args.holdout_size, args.workers)
    print(json.dumps({
        "result_sha256": payload["result_sha256"],
        "holdout_symbols": payload["holdout_symbols_frozen"],
        "legacy_summary": payload["legacy_summary"],
        "holdout_summary": payload["holdout_summary"],
        "failures": payload["fetch_failures"],
    }, indent=2))

if __name__ == "__main__":
    main()
