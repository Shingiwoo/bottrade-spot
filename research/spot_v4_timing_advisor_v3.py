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
from research import spot_v4_timing_advisor_v1 as v1
from research import spot_v4_timing_advisor_v2 as v2
from research.tv_trendline_snr_reference_v1 import trendline20_close_body_reference

MODEL = "SPOT_V4_TIMING_ADVISOR_V3_MTF_TRENDLINE_STACK"
SALT = "TIMING_ADVISOR_V3_MTF_TRENDLINE_STACK|"

TELEMETRY_HOLDOUT_V1 = (
    "IMXUSDT","SOMIUSDT","CFGUSDT","SLPUSDT","WDCBUSDT","EIGENUSDT",
    "HEIUSDT","COWUSDT","BREVUSDT","OGNUSDT","BEAMXUSDT","GENIUSUSDT",
)
OLD_EXCLUDED = tuple(sorted(
    set(telemetry.LEGACY)
    | set(TELEMETRY_HOLDOUT_V1)
    | set(v1.FROZEN_HOLDOUT)
    | set(v2.FROZEN_HOLDOUT)
))
FROZEN_HOLDOUT = (
    "FILUSDT","ENJUSDT","PROVEUSDT","0GUSDT","OPENUSDT","CELRUSDT",
    "ASRUSDT","APEUSDT","ZKUSDT","METISUSDT","MANTRAUSDT","MINAUSDT",
)
STACK_TFS = ("12h","4h","1h","15m","5m")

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


def _normalized_slope_pct_per_hour(payload: Mapping[str, Any], key: str) -> float | None:
    raw = base._f(payload.get(key))
    price = base._f(payload.get("latest_price"))
    if raw is None or price is None or price <= 0:
        return None
    return round(raw * 3_600_000.0 / price * 100.0, 9)


def _tf_state(payload: Mapping[str, Any]) -> dict[str, Any]:
    available = bool(payload.get("available"))
    lower_break = bool(payload.get("lower_break_confirmed"))
    lower_reclaim = bool(payload.get("lower_reclaim_confirmed"))
    adverse = bool(available and lower_break and not lower_reclaim)
    repaired = bool(available and lower_break and lower_reclaim)
    supportive = bool(
        available
        and (
            payload.get("upper_break_confirmed")
            or payload.get("upper_retest_hold")
            or lower_reclaim
        )
    )
    return {
        "available": available,
        "adverse": adverse,
        "repaired": repaired,
        "supportive": supportive,
        "above_lower": "ABOVE_LOWER_TRENDLINE" in set(payload.get("states") or []),
        "below_upper": "BELOW_UPPER_TRENDLINE" in set(payload.get("states") or []),
        "upper_break_confirmed": bool(payload.get("upper_break_confirmed")),
        "upper_retest_hold": bool(payload.get("upper_retest_hold")),
        "lower_break_confirmed": lower_break,
        "lower_reclaim_confirmed": lower_reclaim,
        "crossed_geometry": bool(payload.get("crossed_geometry")),
        "states": list(payload.get("states") or []),
        "upper_slope_pct_per_hour": _normalized_slope_pct_per_hour(
            payload, "upper_tl_slope"
        ),
        "lower_slope_pct_per_hour": _normalized_slope_pct_per_hour(
            payload, "lower_tl_slope"
        ),
    }


def _classify_states(states: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    s12 = states["12h"]
    s4 = states["4h"]
    s1 = states["1h"]
    s15 = states["15m"]
    s5 = states["5m"]

    entry_ready = bool(s15["available"] and s15["supportive"] and not s15["adverse"])
    execution_ready = bool(s5["available"] and s5["supportive"] and not s5["adverse"])

    if not s4["available"]:
        return {
            "maturity": "WAIT_PARENT_UNAVAILABLE",
            "alignment": "PARENT_UNAVAILABLE",
            "parent_state": "HTF_UNAVAILABLE",
            "entry_ready": entry_ready,
            "execution_ready": execution_ready,
        }

    parent_states = [s4]
    if s12["available"]:
        parent_states.insert(0, s12)
    parent_adverse = any(s["adverse"] for s in parent_states)
    parent_repaired = any(s["repaired"] for s in parent_states)

    if parent_adverse:
        alignment = (
            "LTF_LEADING_HTF_ADVERSE"
            if entry_ready and execution_ready
            else "HTF_ADVERSE"
        )
        return {
            "maturity": "WAIT_HTF_ADVERSE",
            "alignment": alignment,
            "parent_state": "HTF_ADVERSE",
            "entry_ready": entry_ready,
            "execution_ready": execution_ready,
        }

    parent_state = (
        "HTF_PARTIAL_CLEAR_4H_ONLY"
        if not s12["available"]
        else ("HTF_REPAIRED" if parent_repaired else "HTF_CLEAR")
    )

    if not entry_ready or not execution_ready:
        return {
            "maturity": "WAIT_LTF_NOT_READY",
            "alignment": "MIXED_NOT_READY",
            "parent_state": parent_state,
            "entry_ready": entry_ready,
            "execution_ready": execution_ready,
        }

    setup_supportive = bool(
        s1["available"] and s1["supportive"] and not s1["adverse"]
    )
    if setup_supportive:
        return {
            "maturity": "IDEAL",
            "alignment": "ALIGNED_BULLISH",
            "parent_state": parent_state,
            "entry_ready": True,
            "execution_ready": True,
        }

    return {
        "maturity": "EARLY",
        "alignment": "HTF_CLEAR_LTF_LEADING",
        "parent_state": parent_state,
        "entry_ready": True,
        "execution_ready": True,
    }


def _mtf_stack(frames: Mapping[str, pd.DataFrame], cutoff: Any) -> dict[str, Any]:
    raw = {}
    states = {}
    for tf in STACK_TFS:
        payload = trendline20_close_body_reference(
            frames.get(tf, pd.DataFrame()),
            decision_cutoff=cutoff,
        )
        raw[tf] = payload
        states[tf] = _tf_state(payload)

    classified = _classify_states(states)
    return {
        "model": "SPOT_V4_MTF_TRENDLINE_STACK_V1",
        "decision_cutoff": base._iso(cutoff),
        "timeframes": states,
        **classified,
        "slope_telemetry_authority": "OBSERVATIONAL_ONLY",
        "trendline_merge": False,
    }


def _snapshot(item, frames, cutoff):
    sliced = {tf: base._slice(df, cutoff) for tf, df in frames.items()}
    entry = base._latest_close(sliced["5m"])
    if entry is None or entry <= 0:
        return None

    plan, snr, anti = base._causal_plan(
        item.symbol, sliced, entry=entry, strategy=item.strategy
    )
    valid = bool(
        plan.get("complete")
        and not plan.get("plan_blockers")
        and snr.get("room_gate_pass", True)
        and not anti.get("blocked", False)
    )
    targets = plan.get("targets") or []
    tp1 = base._f((targets[0] or {}).get("price")) if targets else None
    stop = base._f(plan.get("invalid_below"))
    if not valid or stop is None or tp1 is None or not (0 < stop < entry < tp1):
        return None

    evidence = plan.get("support_resistance_evidence") or {}
    nearest = evidence.get("nearest_support") or {}
    fingerprint = (
        item.strategy,
        item.lane,
        nearest.get("zone_id"),
        plan.get("invalid_source"),
        plan.get("support_tier"),
        (targets[0] or {}).get("source"),
    )
    zone = plan.get("entry_zone") or []
    if len(zone) != 2:
        return None

    return {
        "cutoff": base._iso(cutoff),
        "entry": entry,
        "fingerprint": fingerprint,
        "geometry": {
            "entry_zone": [float(zone[0]), float(zone[1])],
            "invalid_below": stop,
            "tp1": tp1,
        },
    }


def _fetch_frames_v3(client, item):
    frames, manifest = base._fetch_frames(client, item)
    anchor = base._ts(item.decision_anchor_at)
    end = base._ts(item.baseline_decision_at) + pd.Timedelta(hours=24)
    start_12h = anchor - pd.Timedelta(days=180)
    frame12 = client.get_klines_between(
        item.symbol, "12h", start_12h, end, limit=1000
    )
    frames["12h"] = frame12
    manifest["query_start_12h"] = base._iso(start_12h)
    manifest["counts"]["12h"] = int(len(frame12))
    manifest["frame_sha256"]["12h"] = sha256(
        frame12.to_json(
            orient="records",
            date_format="iso",
            double_precision=15,
        ).encode("utf-8")
    ).hexdigest()
    return frames, manifest


def _baseline_outcome(item, frames):
    return base._outcome(
        frames["5m"],
        entry_at=item.baseline_decision_at,
        entry_price=item.baseline_entry,
        tp1=item.baseline_tp1,
        stop=item.baseline_invalid,
    )


def _fallback(item, frames, *, stable_found: bool, last_stack: Mapping[str, Any] | None):
    outcome = _baseline_outcome(item, frames)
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

    for cutoff in base._candidate_cutoffs(
        frames["5m"], item.decision_anchor_at, item.baseline_decision_at
    ):
        snapshot = _snapshot(item, frames, cutoff)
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
        if maturity not in {"EARLY", "IDEAL"}:
            continue

        if base._ts(cutoff) >= base._ts(item.baseline_decision_at):
            break

        advisory_outcome = base._outcome(
            frames["5m"],
            entry_at=cutoff,
            entry_price=price,
            tp1=tp1,
            stop=stop,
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
                (
                    base._ts(item.baseline_decision_at) - base._ts(cutoff)
                ).total_seconds() / 60.0,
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
            "baseline_outcome": _baseline_outcome(item, frames),
            "advisory_outcome": advisory_outcome,
        }

    return _fallback(
        item,
        frames,
        stable_found=stable_found,
        last_stack=last_stack,
    )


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

    early_rows = [
        r for r in rows if r["advisor_status"] == "EARLIER_WINDOW_ADVISED"
    ]

    def pct(which, key):
        return round(
            100.0 * sum(bool(r[which].get(key)) for r in rows) / len(rows), 6
        )

    def med(which, key):
        values = [
            float(r[which][key])
            for r in rows
            if r[which].get(key) is not None
        ]
        return round(median(values), 6) if values else None

    return {
        "n": len(rows),
        "candidate_recall_pct": round(
            100.0 * sum(bool(r["candidate_preserved"]) for r in rows) / len(rows),
            6,
        ),
        "stable_plan_found_pct": round(
            100.0 * sum(bool(r["stable_plan_found"]) for r in rows) / len(rows),
            6,
        ),
        "earlier_advisory_count": len(early_rows),
        "fallback_count": len(rows) - len(early_rows),
        "EARLY_count": sum(r.get("maturity_at_advice") == "EARLY" for r in rows),
        "IDEAL_count": sum(r.get("maturity_at_advice") == "IDEAL" for r in rows),
        "early_only_median_lead_minutes": (
            round(median([r["lead_minutes_vs_baseline"] for r in early_rows]), 6)
            if early_rows else None
        ),
        "early_only_median_entry_price_improvement_pct": (
            round(
                median([r["entry_price_improvement_pct"] for r in early_rows]), 6
            )
            if early_rows else None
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
            r["symbol"]
            for r in rows
            if r["baseline_outcome"].get("TP1_first")
            and r["advisory_outcome"].get("SL_first")
        ],
        "early_symbols": [r["symbol"] for r in early_rows],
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
            frames, meta = _fetch_frames_v3(client, item)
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
        key: value
        for key, value in payload.items()
        if key not in {"result_sha256", "execution"}
    })
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return payload


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset",
        default="research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json",
    )
    parser.add_argument("--output", required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()

    payload = run(Path(args.dataset), Path(args.output), args.workers)
    print(json.dumps({
        "result_sha256": payload["result_sha256"],
        "summary": payload["summary"],
        "failures": payload["fetch_failures"],
    }, indent=2))


if __name__ == "__main__":
    main()
