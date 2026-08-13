#!/usr/bin/env python3
from __future__ import annotations

"""R2 enrichment for the V4 ARMED-miss generation-rearm replay.

R1 fixed package bootstrap only. R2 keeps the exact same candidate-selection and
strategy semantics, but enriches every evaluated generation with a compact
point-in-time feature snapshot so TP1_FIRST versus STOP_FIRST can be diagnosed
without inventing future information.

No threshold, READY ownership, paper execution, Telegram, or production state is
changed. The source replay remains SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1.
"""

import importlib.util
import math
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1_R2"
FEATURE_SCHEMA = "SPOT_V4_ARMED_MISS_EX_ANTE_FEATURES_V2"
EXECUTION_EFFECT = "NONE"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _delta(value: Any, reference: Any) -> float | None:
    current = fnum(value)
    base = fnum(reference)
    if current is None or base is None:
        return None
    return round(current - base, 6)


def _ratio(value: Any, reference: Any) -> float | None:
    current = fnum(value)
    base = fnum(reference)
    if current is None or base is None or base <= 0:
        return None
    return round(current / base, 6)


def ex_ante_features(
    evaluated: Mapping[str, Any],
    decision: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Extract only evidence already known when the candidate was evaluated."""
    execution = amap(evaluated.get("execution_support"))
    selected = amap(execution.get("selected"))
    plan = amap(evaluated.get("research_plan"))
    snr = amap(evaluated.get("support_resistance"))
    smc = amap(evaluated.get("smc"))
    smc_gate = amap(smc.get("ready_direction_gate"))
    rearm = amap(decision)
    acceptance = amap(rearm.get("acceptance"))
    room_detail = amap(rearm.get("room_recompute"))

    chase = fnum(evaluated.get("local_chase_pct"))
    chase_limit = fnum(evaluated.get("local_chase_limit_pct"))
    volume = fnum(evaluated.get("volume_accel"))
    volume_min = fnum(evaluated.get("volume_accel_min"))
    room_pct = fnum(snr.get("nearest_resistance_room_pct"))
    room_min = fnum(snr.get("minimum_room_pct"))
    risk = fnum(plan.get("risk_pct"))
    if risk is None:
        risk = fnum(selected.get("risk_pct"))
    risk_cap = fnum(execution.get("mode_risk_cap_pct"))

    return {
        "schema_version": FEATURE_SCHEMA,
        "trigger_at": evaluated.get("trigger_at"),
        "entry_reference": fnum(evaluated.get("entry_reference")),
        "breakout_level": fnum(evaluated.get("breakout_level")),
        "local_chase_pct": chase,
        "local_chase_limit_pct": chase_limit,
        "local_chase_headroom_pct": _delta(chase_limit, chase),
        "volume_accel": volume,
        "volume_accel_min": volume_min,
        "volume_accel_ratio_to_min": _ratio(volume, volume_min),
        "volume_accel_excess": _delta(volume, volume_min),
        "ema13_hold_5m": int(acceptance.get("ema13_hold_5m") or 0),
        "ema13_hold_15m": int(acceptance.get("ema13_hold_15m") or 0),
        "opposing_volume_contracting": bool(acceptance.get("opposing_volume_contracting", False)),
        "support_source": selected.get("source"),
        "support_timeframe": selected.get("timeframe"),
        "support_risk_pct": fnum(selected.get("risk_pct")),
        "support_priority": selected.get("priority"),
        "support_mature": bool(selected.get("maturity_pass", False)),
        "risk_pct": risk,
        "mode_risk_cap_pct": risk_cap,
        "risk_cap_headroom_pct": _delta(risk_cap, risk),
        "risk_fraction_of_cap": _ratio(risk, risk_cap),
        "rr_tp1": fnum(plan.get("rr_tp1")),
        "tp1": fnum(plan.get("tp1")),
        "room_state": snr.get("room_state"),
        "room_gate_pass": bool(snr.get("room_gate_pass", False)),
        "room_pct": room_pct,
        "room_minimum_pct": room_min,
        "room_headroom_pct": _delta(room_pct, room_min),
        "open_room_no_active_resistance": str(snr.get("room_state") or "") == "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
        "room_recomputed": bool(room_detail.get("recomputed", False)),
        "smc_production_confluence": smc.get("production_confluence"),
        "smc_structure_score": fnum(smc.get("structure_score")),
        "smc_execution_readiness_score": fnum(smc.get("execution_readiness_score")),
        "smc_direction_pass": bool(smc_gate.get("passed", False)),
        "trigger_valid": bool(evaluated.get("trigger_valid", False)),
        "structure_valid": bool(evaluated.get("structure_valid", False)),
    }


def patch_replay_module(v1: Any) -> None:
    original_compact = v1._compact_generation
    original_build_report = v1.build_report

    def enriched_compact(*args: Any, **kwargs: Any) -> dict[str, Any]:
        row = dict(original_compact(*args, **kwargs))
        evaluated = kwargs.get("evaluated")
        decision = kwargs.get("decision")
        if isinstance(evaluated, Mapping):
            row["ex_ante_features"] = ex_ante_features(
                evaluated,
                decision if isinstance(decision, Mapping) else None,
            )
        else:
            row["ex_ante_features"] = None
        return row

    def enriched_build_report(*args: Any, **kwargs: Any) -> dict[str, Any]:
        report = dict(original_build_report(*args, **kwargs))
        methodology = dict(amap(report.get("methodology")))
        methodology["r2_ex_ante_feature_schema"] = FEATURE_SCHEMA
        methodology["r2_feature_enrichment_execution_effect"] = EXECUTION_EFFECT
        report["methodology"] = methodology
        safety = dict(amap(report.get("safety")))
        safety["r2_feature_enrichment_only"] = True
        safety["r2_candidate_selection_changed"] = False
        report["safety"] = safety
        return report

    v1._compact_generation = enriched_compact
    v1.build_report = enriched_build_report


def main() -> int:
    scripts = Path(__file__).resolve().parent
    r1 = _load(
        scripts / "spot_v4_armed_miss_generation_rearm_replay_v1_r1.py",
        "spot_v4_armed_miss_replay_bootstrap_r1_dep_r2",
    )
    r1.bootstrap_checkout_package(Path(__file__).resolve().parents[1])
    v1 = _load(
        scripts / "spot_v4_armed_miss_generation_rearm_replay_v1.py",
        "spot_v4_armed_miss_generation_rearm_replay_v1_dep_r2",
    )
    patch_replay_module(v1)
    return int(v1.main())


if __name__ == "__main__":
    raise SystemExit(main())
