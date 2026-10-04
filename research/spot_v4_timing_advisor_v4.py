from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from typing import Any, Mapping

from research import mtf_structure_entry_abcd_replay_v1 as base
from research import mtf_quality_timing_telemetry_v1 as telemetry
from research import spot_v4_timing_advisor_v1 as v1
from research import spot_v4_timing_advisor_v2 as v2
from research import spot_v4_timing_advisor_v3 as v3

MODEL = "SPOT_V4_TIMING_ADVISOR_V4_PARENT_REPAIR_TRANSITION"
SALT = "TIMING_ADVISOR_V4_PARENT_REPAIR_TRANSITION|"

OLD_EXCLUDED = tuple(sorted(
    set(telemetry.LEGACY)
    | set(v3.TELEMETRY_HOLDOUT_V1)
    | set(v1.FROZEN_HOLDOUT)
    | set(v2.FROZEN_HOLDOUT)
    | set(v3.FROZEN_HOLDOUT)
))
FROZEN_HOLDOUT = (
    "FLUXUSDT","THEUSDT","INJUSDT","WINUSDT","STRAXUSDT","BABABUSDT",
    "SNDKBUSDT","CETUSUSDT","XTZUSDT","PYTHUSDT","LSKUSDT","XECUSDT",
)

SAFETY = {
    **base.SAFETY,
    "timing_advisor_only": True,
    "entry_gate_authority": False,
    "ready_authority": False,
    "quality_ranking_authority": False,
    "candidate_drop_authority": False,
    "frozen_geometry_replacement": False,
    "trendline_merge": False,
}


def _classify_states(states: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    s12 = states["12h"]
    s4 = states["4h"]
    s1 = states["1h"]
    s15 = states["15m"]
    s5 = states["5m"]

    entry_ready = bool(s15["available"] and s15["supportive"] and not s15["adverse"])
    execution_ready = bool(s5["available"] and s5["supportive"] and not s5["adverse"])
    setup_ready = bool(s1["available"] and s1["supportive"] and not s1["adverse"])

    if not s4["available"]:
        return {
            "maturity": "WAIT_PARENT_UNAVAILABLE",
            "alignment": "PARENT_UNAVAILABLE",
            "parent_state": "HTF_UNAVAILABLE",
            "entry_ready": entry_ready,
            "execution_ready": execution_ready,
            "setup_ready": setup_ready,
            "four_hour_formally_repaired": False,
        }

    four_hour_formally_repaired = bool(
        s4["repaired"] and s4.get("above_lower", False)
    )

    if s4["adverse"]:
        return {
            "maturity": "WAIT_4H_ADVERSE",
            "alignment": (
                "LTF_LEADING_4H_ADVERSE"
                if entry_ready and execution_ready
                else "4H_ADVERSE"
            ),
            "parent_state": "4H_ADVERSE",
            "entry_ready": entry_ready,
            "execution_ready": execution_ready,
            "setup_ready": setup_ready,
            "four_hour_formally_repaired": False,
        }

    macro_adverse = bool(s12["available"] and s12["adverse"])
    if macro_adverse:
        if (
            four_hour_formally_repaired
            and setup_ready
            and entry_ready
            and execution_ready
        ):
            return {
                "maturity": "EARLY_PARENT_REPAIR",
                "alignment": "MACRO_ADVERSE_4H_REPAIRED_LTF_ALIGNED",
                "parent_state": "PARENT_REPAIR_TRANSITION",
                "entry_ready": True,
                "execution_ready": True,
                "setup_ready": True,
                "four_hour_formally_repaired": True,
            }
        return {
            "maturity": "WAIT_MACRO_ADVERSE",
            "alignment": (
                "MACRO_ADVERSE_4H_REPAIRED_LTF_INCOMPLETE"
                if four_hour_formally_repaired
                else "MACRO_ADVERSE_NOT_REPAIRED"
            ),
            "parent_state": "12H_ADVERSE",
            "entry_ready": entry_ready,
            "execution_ready": execution_ready,
            "setup_ready": setup_ready,
            "four_hour_formally_repaired": four_hour_formally_repaired,
        }

    if not entry_ready or not execution_ready:
        return {
            "maturity": "WAIT_LTF_NOT_READY",
            "alignment": "MIXED_NOT_READY",
            "parent_state": (
                "HTF_PARTIAL_CLEAR_4H_ONLY"
                if not s12["available"]
                else ("HTF_REPAIRED" if four_hour_formally_repaired else "HTF_CLEAR")
            ),
            "entry_ready": entry_ready,
            "execution_ready": execution_ready,
            "setup_ready": setup_ready,
            "four_hour_formally_repaired": four_hour_formally_repaired,
        }

    if setup_ready:
        return {
            "maturity": "IDEAL",
            "alignment": "ALIGNED_BULLISH",
            "parent_state": (
                "HTF_PARTIAL_CLEAR_4H_ONLY"
                if not s12["available"]
                else ("HTF_REPAIRED" if four_hour_formally_repaired else "HTF_CLEAR")
            ),
            "entry_ready": True,
            "execution_ready": True,
            "setup_ready": True,
            "four_hour_formally_repaired": four_hour_formally_repaired,
        }

    return {
        "maturity": "EARLY_LTF_LEADING",
        "alignment": "HTF_CLEAR_LTF_LEADING",
        "parent_state": (
            "HTF_PARTIAL_CLEAR_4H_ONLY"
            if not s12["available"]
            else ("HTF_REPAIRED" if four_hour_formally_repaired else "HTF_CLEAR")
        ),
        "entry_ready": True,
        "execution_ready": True,
        "setup_ready": False,
        "four_hour_formally_repaired": four_hour_formally_repaired,
    }


def _mtf_stack(frames, cutoff):
    states = {}
    for tf in v3.STACK_TFS:
        payload = v3.trendline20_close_body_reference(
            frames.get(tf), decision_cutoff=cutoff
        )
        states[tf] = v3._tf_state(payload)
    return {
        "model": "SPOT_V4_MTF_TRENDLINE_PARENT_REPAIR_STACK_V1",
        "decision_cutoff": base._iso(cutoff),
        "timeframes": states,
        **_classify_states(states),
        "trendline_merge": False,
        "slope_telemetry_authority": "OBSERVATIONAL_ONLY",
    }


def _fallback(item, frames, *, stable_found: bool, last_stack):
    outcome = v3._baseline_outcome(item, frames)
    return {
        "symbol": item.symbol,
        "cluster_id": item.cluster_id,
        "advisor_status": "FALLBACK_CANONICAL_PLAN",
        "maturity_at_advice": None,
        "stable_plan_found": stable_found,
        "candidate_preserved": True,
        "baseline_decision_at": item.baseline_decision_at,
        "advisory_entry_at": item.baseline_decision_at,
        "lead_minutes_vs_baseline": 0.0,
        "baseline_entry": item.baseline_entry,
        "advisory_entry": item.baseline_entry,
        "entry_price_improvement_pct": 0.0,
        "frozen_plan": None,
        "mtf_trendline_stack": last_stack,
        "baseline_outcome": outcome,
        "advisory_outcome": outcome,
    }


def _advise(item, frames):
    previous_fp = None
    streak = 0
    frozen = None
    stable_found = False
    last_stack = None
    eligible_maturities = {"EARLY_PARENT_REPAIR", "EARLY_LTF_LEADING", "IDEAL"}

    for cutoff in base._candidate_cutoffs(
        frames["5m"], item.decision_anchor_at, item.baseline_decision_at
    ):
        snapshot = v3._snapshot(item, frames, cutoff)
        if snapshot is None:
            previous_fp = None
            streak = 0
            frozen = None
            continue

        fingerprint = snapshot["fingerprint"]
        if frozen is None:
            if fingerprint == previous_fp:
                streak += 1
            else:
                previous_fp = fingerprint
                streak = 1
            if streak >= 2:
                frozen = {
                    "fingerprint": fingerprint,
                    "geometry": dict(snapshot["geometry"]),
                    "stabilized_at": snapshot["cutoff"],
                }
                stable_found = True
            else:
                continue
        elif fingerprint != frozen["fingerprint"]:
            frozen = None
            previous_fp = fingerprint
            streak = 1
            continue

        price = snapshot["entry"]
        lo, hi = frozen["geometry"]["entry_zone"]
        stop = frozen["geometry"]["invalid_below"]
        tp1 = frozen["geometry"]["tp1"]
        if not (lo <= price <= hi and 0 < stop < price < tp1):
            continue

        stack = _mtf_stack(frames, cutoff)
        last_stack = stack
        maturity = stack["maturity"]
        if maturity not in eligible_maturities:
            continue
        if base._ts(cutoff) >= base._ts(item.baseline_decision_at):
            break

        advisory_outcome = base._outcome(
            frames["5m"], entry_at=cutoff, entry_price=price, tp1=tp1, stop=stop
        )
        return {
            "symbol": item.symbol,
            "cluster_id": item.cluster_id,
            "advisor_status": "EARLIER_WINDOW_ADVISED",
            "maturity_at_advice": maturity,
            "stable_plan_found": True,
            "candidate_preserved": True,
            "baseline_decision_at": item.baseline_decision_at,
            "advisory_entry_at": base._iso(cutoff),
            "lead_minutes_vs_baseline": round(
                (base._ts(item.baseline_decision_at) - base._ts(cutoff)).total_seconds() / 60,
                3,
            ),
            "baseline_entry": item.baseline_entry,
            "advisory_entry": round(price, 12),
            "entry_price_improvement_pct": round(
                (item.baseline_entry / price - 1.0) * 100.0, 6
            ),
            "frozen_plan": {
                "stabilized_at": frozen["stabilized_at"],
                "fingerprint": list(frozen["fingerprint"]),
                **frozen["geometry"],
            },
            "mtf_trendline_stack": stack,
            "baseline_outcome": v3._baseline_outcome(item, frames),
            "advisory_outcome": advisory_outcome,
        }

    return _fallback(item, frames, stable_found=stable_found, last_stack=last_stack)


def _eligible_symbols(dataset):
    seen = set(OLD_EXCLUDED)
    symbols = [s for s in telemetry._plan_symbols(dataset) if s not in seen]
    return sorted(
        symbols,
        key=lambda s: sha256((SALT + s).encode()).hexdigest(),
    )


def _summary(rows):
    if not rows:
        return {"n": 0}
    early = [r for r in rows if r["advisor_status"] == "EARLIER_WINDOW_ADVISED"]

    def pct(which, key):
        return round(
            100.0 * sum(bool(r[which].get(key)) for r in rows) / len(rows), 6
        )

    def med(which, key):
        vals = [
            float(r[which][key]) for r in rows if r[which].get(key) is not None
        ]
        return round(median(vals), 6) if vals else None

    return {
        "n": len(rows),
        "candidate_recall_pct": 100.0,
        "stable_plan_found_pct": round(
            100.0 * sum(bool(r["stable_plan_found"]) for r in rows) / len(rows), 6
        ),
        "earlier_advisory_count": len(early),
        "fallback_count": len(rows) - len(early),
        "EARLY_PARENT_REPAIR_count": sum(
            r.get("maturity_at_advice") == "EARLY_PARENT_REPAIR" for r in rows
        ),
        "EARLY_LTF_LEADING_count": sum(
            r.get("maturity_at_advice") == "EARLY_LTF_LEADING" for r in rows
        ),
        "IDEAL_count": sum(r.get("maturity_at_advice") == "IDEAL" for r in rows),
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
            "median_MFE24_pct": med("baseline_outcome", "MFE_24h"),
            "median_MAE24_pct": med("baseline_outcome", "MAE_24h"),
        },
        "advisory": {
            "TP1_first_pct": pct("advisory_outcome", "TP1_first"),
            "SL_first_pct": pct("advisory_outcome", "SL_first"),
            "plus4_pct": pct("advisory_outcome", "hit_plus_4"),
            "plus10_pct": pct("advisory_outcome", "hit_plus_10"),
            "median_MFE24_pct": med("advisory_outcome", "MFE_24h"),
            "median_MAE24_pct": med("advisory_outcome", "MAE_24h"),
        },
        "baseline_TP1_to_advisory_SL_regressions": [
            r["symbol"] for r in rows
            if r["baseline_outcome"].get("TP1_first")
            and r["advisory_outcome"].get("SL_first")
        ],
        "early_symbols": [r["symbol"] for r in early],
    }


def _compute(job):
    item, frames, meta = job
    row = _advise(item, frames)
    row["fetch_meta"] = meta
    return row


def run(dataset_path: Path, output: Path, workers: int = 3):
    dataset = json.loads(dataset_path.read_text())
    selected = _eligible_symbols(dataset)[:12]
    if tuple(selected) != FROZEN_HOLDOUT:
        raise RuntimeError(
            f"holdout mismatch expected={FROZEN_HOLDOUT} actual={tuple(selected)}"
        )

    items = base.select_cohort(dataset, symbols=FROZEN_HOLDOUT)
    client = base.BinancePublicClient()
    jobs = []
    failures = []
    for item in items:
        try:
            frames, meta = v3._fetch_frames_v3(client, item)
            jobs.append((item, frames, meta))
        except Exception as exc:
            failures.append({
                "symbol": item.symbol,
                "error": f"{type(exc).__name__}: {exc}",
            })

    worker_count = max(1, min(int(workers), 3))
    if worker_count == 1:
        rows = [_compute(job) for job in jobs]
    else:
        with ProcessPoolExecutor(max_workers=worker_count) as executor:
            rows = list(executor.map(_compute, jobs, chunksize=1))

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
        "summary": payload["summary"],
        "failures": payload["fetch_failures"],
    }, indent=2))


if __name__ == "__main__":
    main()
