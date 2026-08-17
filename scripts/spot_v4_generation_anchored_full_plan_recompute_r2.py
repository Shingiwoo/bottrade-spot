#!/usr/bin/env python3
from __future__ import annotations

"""Point-in-time full-plan recompute for compressed V4 RC1 invalidation controls.

R1 proved that widening a compressed stop while preserving the old TP1 is not a
valid strategy repair because both observed compressed controls fell below the
existing 2R minimum.  R2 therefore recomputes the complete strategy plan at the
frozen RC1 READY timestamp: structural stop, 4%/2R TP1 floor, target cap,
nearest-resistance target room, risk cap, SMC direction, frame freshness and
anti-chase.  Historical live-book status is not reconstructed; the frozen RC1
READY at the same timestamp is the only inherited market-guard evidence.

Research only: no READY owner, paper executor, Telegram, active runtime, cohort,
or live-order state is changed.
"""

import argparse
import importlib.util
import json
import math
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping, Optional

MODEL = "SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2"
SCHEMA_VERSION = "2.0.0"
EXECUTION_EFFECT = "NONE"
STRATEGY_CHANGE = "NO"
COHORT_RESET = "NO"
LIVE_ORDER_CHANGE = "NO"
PRODUCTION_GATE_CHANGE = "NO"

DEFAULT_GIT_ROOT = Path("/home/bottrade-spot-sync")
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_R1_REPORT = Path("/mnt/spot/ext/replay/spot_v4_generation_anchored_invalidation_forensic_v1_r1.json")
DEFAULT_OUTPUT = Path("/mnt/spot/ext/replay/spot_v4_generation_anchored_full_plan_recompute_r2.json")
DEFAULT_REPLAY_HORIZON_HOURS = 48.0
SUPPORTED_MAIN_MODES = {
    "PULLBACK",
    "BREAKOUT",
    "CONTINUATION_RECLAIM",
    "INITIAL_IMPULSE_15M",
    "PRE_PUMP_STRUCTURE_ARMED",
}


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCRIPT_DIR = Path(__file__).resolve().parent
R1 = _load(
    SCRIPT_DIR / "spot_v4_generation_anchored_invalidation_forensic_v1_r1.py",
    "spot_v4_generation_anchored_invalidation_forensic_v1_r1_dep_full_plan_r2",
)
BASE = R1.BASE
V2 = BASE.V2
REPLAY = V2.V1.REPLAY
V6 = REPLAY.v6
RESEARCH_V3 = BASE.V3


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return list(value) if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def ts(value: Any) -> Optional[datetime]:
    return BASE.ts(value)


def read_json(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise RuntimeError(f"REPORT_ROOT_INVALID:{path}")
    return payload


def load_frozen_by_snapshot(runtime_root: Path) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for path in sorted((runtime_root / "paper" / "frozen").glob("P4F-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(payload, Mapping) and payload.get("snapshot_id"):
            rows[str(payload["snapshot_id"])] = dict(payload)
    return rows


def derive_mode(snapshot: Mapping[str, Any]) -> tuple[Optional[str], str]:
    for key in ("best_mode", "mode", "strategy_mode"):
        value = str(snapshot.get(key) or "").upper()
        if value in SUPPORTED_MAIN_MODES:
            return value, f"FROZEN_{key.upper()}"
    lane = str(snapshot.get("lane") or "").upper()
    if lane in SUPPORTED_MAIN_MODES:
        return lane, "FROZEN_LANE"
    # RC1 V4 generation/rearm paper candidates were normalized through the
    # PRE_PUMP_STRUCTURE_ARMED Main geometry when no explicit canonical mode
    # was frozen. Keep the fallback explicit and auditable.
    return "PRE_PUMP_STRUCTURE_ARMED", "EXPLICIT_RC1_V4_MAIN_FALLBACK"


def target_room_gate(
    *,
    entry: Any,
    tp1: Any,
    nearest_resistance_room_pct: Any,
    nearest_resistance: Any,
    epsilon: float = 1e-9,
) -> dict[str, Any]:
    e = fnum(entry)
    t = fnum(tp1)
    room = fnum(nearest_resistance_room_pct)
    required = ((t / e) - 1.0) * 100.0 if e and t and e > 0 and t > e else None
    if e is None or t is None or required is None:
        return {
            "passed": False,
            "reason": "TARGET_ROOM_INPUT_INCOMPLETE",
            "required_target_pct": required,
            "available_room_pct": room,
        }
    if nearest_resistance is None:
        return {
            "passed": True,
            "reason": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "required_target_pct": round(required, 6),
            "available_room_pct": None,
        }
    passed = bool(room is not None and room + epsilon >= required)
    return {
        "passed": passed,
        "reason": "TARGET_WITHIN_NEAREST_RESISTANCE_ROOM" if passed else "TARGET_BEYOND_NEAREST_RESISTANCE_ROOM",
        "required_target_pct": round(required, 6),
        "available_room_pct": round(room, 6) if room is not None else None,
    }


def apply_target_room_gate(plan: Mapping[str, Any], gate: Mapping[str, Any]) -> dict[str, Any]:
    out = dict(plan)
    failures = list(out.get("failures") or [])
    if out.get("state") != "COUNTERFACTUAL_NOT_READY" and not bool(gate.get("passed")):
        failures.append(str(gate.get("reason") or "TARGET_ROOM_FAIL"))
    elif not bool(gate.get("passed")) and str(gate.get("reason") or "") not in failures:
        failures.append(str(gate.get("reason") or "TARGET_ROOM_FAIL"))
    out["failures"] = sorted(set(failures))
    if out.get("state") != "ANCHOR_UNAVAILABLE":
        out["state"] = "COUNTERFACTUAL_READY" if not out["failures"] else "COUNTERFACTUAL_NOT_READY"
    out["target_room_gate"] = dict(gate)
    return out


def _pit_frames(full_frames: Mapping[str, Any], ready_at: datetime) -> dict[str, Any]:
    return {
        tf: V6._closed(frame, ready_at, tail=220 if tf in {"5m", "15m"} else 180)
        for tf, frame in full_frames.items()
    }


def recompute_row(
    *,
    row: Mapping[str, Any],
    snapshot: Mapping[str, Any],
    client: Any,
    config: Mapping[str, Any],
    replay_horizon_hours: float,
    calc_ema_stack: Any,
    detect_hhll: Any,
    extract_smc_confluence: Any,
    extract_support_resistance: Any,
    evaluate_frame_set_freshness: Any,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    baseline = dict(amap(row.get("baseline")))
    position = dict(amap(row.get("invalidation_position")))
    support = dict(amap(row.get("support_geometry")))
    reference = dict(amap(row.get("reference_generation")))
    ready_at = ts(baseline.get("ready_at"))
    entry = fnum(baseline.get("entry_reference"))
    anchored_invalid = fnum(amap(row.get("anchored_plan")).get("invalid_below"))
    if anchored_invalid is None:
        anchored_invalid = fnum(support.get("invalid_below"))
    symbol = str(row.get("symbol") or "").upper()

    result = {
        "symbol": symbol,
        "signal_id": row.get("signal_id"),
        "snapshot_id": row.get("snapshot_id"),
        "baseline": baseline,
        "invalidation_position": position,
        "reference_generation": reference,
        "support_geometry": support,
        "compressed": bool(position.get("compressed")),
        "selection_uses_outcome": False,
        "full_live_book_executability_exact": False,
    }
    if not result["compressed"]:
        result.update({
            "recompute_applicable": False,
            "recompute_state": "NOT_COMPRESSED_PRESERVE_BASELINE",
            "structural_lifecycle_classification": row.get("structural_lifecycle_classification"),
        })
        return result, []
    if not symbol or ready_at is None or entry is None or anchored_invalid is None:
        result.update({
            "recompute_applicable": True,
            "recompute_state": "INPUT_INCOMPLETE",
            "full_plan": {"state": "COUNTERFACTUAL_NOT_READY", "failures": ["FULL_PLAN_INPUT_INCOMPLETE"]},
        })
        return result, []

    mode, mode_source = derive_mode(snapshot)
    source = str(snapshot.get("source_lane") or snapshot.get("source") or "MAIN").upper()
    if source not in {"MAIN", "PUMP"}:
        source = "MAIN"

    end_at = ready_at + timedelta(hours=max(1.0, float(replay_horizon_hours)))
    full_frames, frame_errors = V6._fetch_frames(client, symbol, ready_at, end_at)
    frames = _pit_frames(full_frames, ready_at)

    snr = extract_support_resistance(frames, entry_reference=entry)
    smc_record = V6._record_for_smc(frames, calc_ema_stack, detect_hhll)
    smc = extract_smc_confluence(smc_record, frames.get("5m"), frames.get("15m"))
    smc_pass = bool(amap(smc.get("ready_direction_gate")).get("passed", False))
    freshness = evaluate_frame_set_freshness(frames, as_of=ready_at)
    freshness_pass = bool(freshness.get("passed", False))
    room_state = V6._room_state(snr)

    plan = RESEARCH_V3.build_research_plan(
        entry=entry,
        invalid=anchored_invalid,
        mode=str(mode or "PRE_PUMP_STRUCTURE_ARMED"),
        source=source,
        config=config,
        local_reference=fnum(reference.get("breakout_level")),
        local_max_chase_pct=float(config.get("PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT", 2.5)),
        room_state=room_state,
        support_mature=bool(support.get("maturity_pass", True)),
        smc_direction_pass=smc_pass,
        market_guard_pass=True,
        market_freshness_pass=freshness_pass,
    )
    plan = dict(plan)
    gate = target_room_gate(
        entry=entry,
        tp1=plan.get("tp1"),
        nearest_resistance_room_pct=snr.get("nearest_resistance_room_pct"),
        nearest_resistance=snr.get("nearest_resistance"),
    )
    plan = apply_target_room_gate(plan, gate)

    ordered = None
    if plan.get("state") == "COUNTERFACTUAL_READY":
        try:
            ordered = RESEARCH_V3.ordered_replay(
                client=client,
                symbol=symbol,
                signal_at=ready_at,
                plan=plan,
                horizon_hours=max(1.0, float(replay_horizon_hours)),
            )
        except Exception as exc:
            ordered = {"state": "REPLAY_UNAVAILABLE", "reason": f"{type(exc).__name__}:{exc}"}

    result.update({
        "recompute_applicable": True,
        "recompute_state": "FULL_PLAN_READY" if plan.get("state") == "COUNTERFACTUAL_READY" else "FULL_PLAN_WAIT",
        "mode": mode,
        "mode_source": mode_source,
        "source_lane": source,
        "point_in_time": {
            "ready_at": ready_at.isoformat(),
            "room_state": room_state,
            "nearest_resistance_room_pct": snr.get("nearest_resistance_room_pct"),
            "nearest_resistance": snr.get("nearest_resistance"),
            "minimum_room_pct": snr.get("minimum_room_pct"),
            "smc_direction_pass": smc_pass,
            "frame_freshness": freshness,
            "historical_market_guard": {
                "passed": True,
                "provenance": "INHERITED_FROM_FROZEN_RC1_READY_AT_SAME_TIMESTAMP",
                "live_book_exact_reconstruction": False,
            },
        },
        "full_plan": plan,
        "ordered_replay": ordered,
    })
    frames.clear()
    full_frames.clear()
    V6.v5._clear_client_kline_cache(client)
    return result, frame_errors


def build_report(
    *,
    git_root: Path,
    runtime_root: Path,
    r1_report_path: Path,
    replay_horizon_hours: float,
    symbols: set[str] | None,
) -> dict[str, Any]:
    r1_report = read_json(r1_report_path)
    if str(r1_report.get("model") or "") != R1.MODEL:
        raise RuntimeError(f"R1_MODEL_MISMATCH:{r1_report.get('model')}")

    root = str(git_root.resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    from screener_v33.indicators import calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.market_guard import evaluate_frame_set_freshness  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore

    core = V6.v5.v4._load_core(git_root)
    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    frozen = load_frozen_by_snapshot(runtime_root)

    source_rows = [dict(row) for row in alist(r1_report.get("rows")) if isinstance(row, Mapping)]
    if symbols:
        source_rows = [row for row in source_rows if str(row.get("symbol") or "").upper() in symbols]
    if not source_rows:
        raise RuntimeError("R1_ROWS_EMPTY")

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for row in source_rows:
        sid = str(row.get("snapshot_id") or "")
        snapshot = frozen.get(sid, {})
        try:
            out, frame_errors = recompute_row(
                row=row,
                snapshot=snapshot,
                client=client,
                config=config,
                replay_horizon_hours=replay_horizon_hours,
                calc_ema_stack=calc_ema_stack,
                detect_hhll=detect_hhll,
                extract_smc_confluence=extract_smc_confluence,
                extract_support_resistance=extract_support_resistance,
                evaluate_frame_set_freshness=evaluate_frame_set_freshness,
            )
            rows.append(out)
            errors.extend(frame_errors)
        except Exception as exc:
            errors.append({
                "snapshot_id": sid,
                "symbol": row.get("symbol"),
                "error": f"{type(exc).__name__}:{exc}",
            })

    compressed = [row for row in rows if row.get("compressed")]
    ready = [row for row in compressed if amap(row.get("full_plan")).get("state") == "COUNTERFACTUAL_READY"]
    waits = [row for row in compressed if amap(row.get("full_plan")).get("state") == "COUNTERFACTUAL_NOT_READY"]
    outcomes = Counter(str(amap(row.get("ordered_replay")).get("state") or "NO_REPLAY") for row in ready)
    baseline_winners = [row for row in rows if str(amap(row.get("baseline")).get("canonical_outcome") or "") == "TP1_FIRST"]
    winner_regression = [row for row in baseline_winners if amap(row.get("ordered_replay")).get("state") == "STOP_FIRST"]

    if winner_regression:
        verdict = "REJECT_FULL_PLAN_WINNER_REGRESSION"
    elif ready and outcomes.get("STOP_FIRST", 0) > 0:
        verdict = "FULL_PLAN_GEOMETRY_NOT_DISCRIMINATIVE"
    elif outcomes.get("TP1_FIRST", 0) > 0:
        verdict = "PROMISING_FULL_PLAN_RECOMPUTE"
    elif compressed and not ready:
        verdict = "COMPRESSED_SIGNALS_SHOULD_WAIT_NOT_READY"
    else:
        verdict = "INSUFFICIENT_FULL_PLAN_EVIDENCE"

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "strategy_change": STRATEGY_CHANGE,
        "cohort_reset": COHORT_RESET,
        "live_order_change": LIVE_ORDER_CHANGE,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "runtime_root": str(runtime_root),
        "source_git_root": str(git_root),
        "r1_report": str(r1_report_path),
        "parameters": {
            "replay_horizon_hours": float(replay_horizon_hours),
            "target_floor": "MAX_4PCT_AND_2R_USING_EXISTING_CONFIG",
            "target_room_gate": "RECOMPUTED_TP1_MUST_FIT_NEAREST_RESISTANCE_ROOM",
            "historical_live_book_exact": False,
        },
        "methodology": {
            "compressed_stop_only": True,
            "same_generation_support_only": True,
            "recompute_tp1_from_structural_risk": True,
            "risk_cap_relaxed": False,
            "rr_threshold_relaxed": False,
            "room_threshold_relaxed": False,
            "smc_threshold_relaxed": False,
            "anti_chase_relaxed": False,
            "frame_freshness_recomputed_point_in_time": True,
            "market_guard_inherited_from_same_timestamp_frozen_ready": True,
            "selection_uses_future_outcome": False,
        },
        "summary": {
            "audited_count": len(rows),
            "compressed_stop_count": len(compressed),
            "full_plan_ready_count": len(ready),
            "full_plan_wait_count": len(waits),
            "full_plan_outcome_counts": dict(sorted(outcomes.items())),
            "baseline_winner_count": len(baseline_winners),
            "winner_regression_stop_count": len(winner_regression),
            "research_verdict": verdict,
        },
        "rows": rows,
        "errors": errors,
        "frame_or_symbol_error_count": len(errors),
        "promotion_contract": {
            "do_not_promote_stop_widening_alone": True,
            "compressed_candidate_requires_full_plan_ready": True,
            "recomputed_tp1_must_satisfy_existing_rr": True,
            "recomputed_tp1_must_fit_nearest_resistance_room": True,
            "preserve_non_compressed_winners": True,
            "canonical_ready_changed": False,
            "paper_executor_changed": False,
            "telegram_changed": False,
            "live_order_enabled": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"AUDITED_COUNT={summary.get('audited_count', 0)}")
    print(f"COMPRESSED_STOP_COUNT={summary.get('compressed_stop_count', 0)}")
    print(f"FULL_PLAN_READY_COUNT={summary.get('full_plan_ready_count', 0)}")
    print(f"FULL_PLAN_WAIT_COUNT={summary.get('full_plan_wait_count', 0)}")
    print("FULL_PLAN_OUTCOME_COUNTS=" + json.dumps(summary.get("full_plan_outcome_counts") or {}, sort_keys=True))
    print(f"BASELINE_WINNER_COUNT={summary.get('baseline_winner_count', 0)}")
    print(f"WINNER_REGRESSION_STOP_COUNT={summary.get('winner_regression_stop_count', 0)}")
    print(f"RESEARCH_VERDICT={summary.get('research_verdict')}")
    print(f"FRAME_OR_SYMBOL_ERROR_COUNT={report.get('frame_or_symbol_error_count', 0)}")
    print("STRATEGY_CHANGE=NO")
    print("COHORT_RESET=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Point-in-time full-plan recompute for generation-anchored compressed stops")
    parser.add_argument("--git-root", type=Path, default=DEFAULT_GIT_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--r1-report", type=Path, default=DEFAULT_R1_REPORT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--replay-horizon-hours", type=float, default=DEFAULT_REPLAY_HORIZON_HOURS)
    parser.add_argument("--symbols", default="")
    args = parser.parse_args()
    symbols = {x.strip().upper() for x in str(args.symbols).split(",") if x.strip()} or None
    report = build_report(
        git_root=args.git_root,
        runtime_root=args.runtime_root,
        r1_report_path=args.r1_report,
        replay_horizon_hours=max(1.0, float(args.replay_horizon_hours)),
        symbols=symbols,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print_compact(report)
    print(f"FULL_REPORT={args.output}")
    return 0 if int(report.get("frame_or_symbol_error_count") or 0) == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
