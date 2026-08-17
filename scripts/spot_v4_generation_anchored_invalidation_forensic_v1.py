#!/usr/bin/env python3
from __future__ import annotations

"""Generation-anchored invalidation forensic for the V4 RC1 paper cohort.

This read-only research tool follows the RC2 multi-generation timing replay.  It
addresses a narrower defect: a LONG continuation stop can be compressed above a
fresh reclaim/breakout floor even though point-in-time generation support still
exists lower in the structure.

The tool never widens a stop blindly.  A replacement invalidation is considered
only when the same mature generation already exposed point-in-time support
geometry before the frozen RC1 READY timestamp.  The existing baseline entry and
TP1 are preserved, a conservative existing risk cap is enforced, and the
counterfactual order is replayed with the repository's existing ordered replay.

It also refines the old hindsight bucket ``STOP_FIRST -> original TP1 later``:

* compressed stop + anchored replay TP1_FIRST -> tight-execution repair confirmed;
* structurally anchored stop + a fresh mature generation after STOP -> valid
  structural stop followed by rearm;
* otherwise the result remains unresolved rather than being forced into a
  direction or stop conclusion.

Outcome evidence is used only for retrospective classification.  It is never an
input to point-in-time support selection or replacement-stop construction.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping, Optional


MODEL = "SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
STRATEGY_CHANGE = "NO"
COHORT_RESET = "NO"
LIVE_ORDER_CHANGE = "NO"
PRODUCTION_GATE_CHANGE = "NO"

DEFAULT_GIT_ROOT = Path("/home/bottrade-spot-sync")
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_V1_REPORT = Path("/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json")
DEFAULT_V2_REPORT = Path("/mnt/spot/ext/replay/spot_v4_rc2_multi_generation_fast_entry_replay_v2.json")
DEFAULT_OUTPUT = Path("/mnt/spot/ext/replay/spot_v4_generation_anchored_invalidation_forensic_v1.json")
DEFAULT_REPLAY_HORIZON_HOURS = 48.0
MAX_POST_STOP_GENERATIONS = 12

PRESERVE_RC1_WINNER = "PRESERVE_RC1_WINNER"
TIGHT_EXECUTION_REPAIR_CONFIRMED = "TIGHT_EXECUTION_REPAIR_CONFIRMED"
COMPRESSED_STOP_REPAIR_NOT_CONFIRMED = "COMPRESSED_STOP_REPAIR_NOT_CONFIRMED"
VALID_STRUCTURAL_STOP_THEN_REARM = "VALID_STRUCTURAL_STOP_THEN_REARM"
STRUCTURAL_STOP_RECOVERY_UNRESOLVED = "STRUCTURAL_STOP_RECOVERY_UNRESOLVED"
STRUCTURAL_STOP_NO_REARM_EVIDENCE = "STRUCTURAL_STOP_NO_REARM_EVIDENCE"
OPEN_OR_UNRESOLVED_NO_DECISION = "OPEN_OR_UNRESOLVED_NO_DECISION"
NO_GENERATION_GEOMETRY = "NO_GENERATION_GEOMETRY"

COMPRESSED_ABOVE_BREAKOUT = "COMPRESSED_ABOVE_BREAKOUT"
TIGHTER_THAN_GENERATION_SUPPORT = "TIGHTER_THAN_GENERATION_SUPPORT"
STRUCTURAL_STOP_ALREADY_ANCHORED = "STRUCTURAL_STOP_ALREADY_ANCHORED"
INVALIDATION_GEOMETRY_UNAVAILABLE = "INVALIDATION_GEOMETRY_UNAVAILABLE"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


SCRIPT_DIR = Path(__file__).resolve().parent
V2 = _load(
    SCRIPT_DIR / "spot_v4_rc2_multi_generation_fast_entry_replay_v2.py",
    "spot_v4_rc2_multi_generation_fast_entry_replay_v2_dep_invalidation_v1",
)
V1 = V2.V1.V1
V3 = _load(
    SCRIPT_DIR / "spot_continuation_rearm_research_v3.py",
    "spot_continuation_rearm_v3_dep_generation_anchored_invalidation_v1",
)


def ts(value: Any):
    return V2.ts(value)


def fnum(value: Any):
    return V2.fnum(value)


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return list(value) if isinstance(value, list) else []


def read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise RuntimeError(f"REPORT_REQUIRED:{path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"REPORT_JSON_INVALID:{path}:{exc}") from exc
    if not isinstance(payload, Mapping):
        raise RuntimeError(f"REPORT_OBJECT_REQUIRED:{path}")
    return dict(payload)


def conservative_main_risk_cap(config: Mapping[str, Any]) -> float:
    caps = []
    for value in amap(config.get("MAIN_MODE_RISK_MAX_PCT")).values():
        number = fnum(value)
        if number is not None and number > 0:
            caps.append(number)
    if not caps:
        raise RuntimeError("MAIN_MODE_RISK_CAPS_UNAVAILABLE")
    return min(caps)


def latest_reference_generation(row: Mapping[str, Any]) -> Optional[dict[str, Any]]:
    """Latest mature generation before frozen RC1 READY, timestamp only."""
    ready = ts(amap(row.get("baseline")).get("ready_at"))
    if ready is None:
        return None
    candidates: list[tuple[datetime, dict[str, Any]]] = []
    for raw in alist(row.get("structural_generations")):
        if not isinstance(raw, Mapping):
            continue
        trigger = ts(raw.get("trigger_at"))
        maturity = amap(raw.get("maturity"))
        if trigger is None or trigger > ready:
            continue
        if not bool(maturity.get("higher_low_confirmed_before_trigger")):
            continue
        candidates.append((trigger, dict(raw)))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    return candidates[-1][1]


def select_latest_support_geometry(
    generation: Mapping[str, Any], *, ready_at: Any, entry: Any
) -> Optional[dict[str, Any]]:
    """Select latest point-in-time mature support geometry without outcome use."""
    ready = ts(ready_at)
    entry_value = fnum(entry)
    if ready is None or entry_value is None or entry_value <= 0:
        return None
    rows: list[tuple[datetime, dict[str, Any]]] = []
    for policy, raw in amap(generation.get("fast_candidates")).items():
        candidate = amap(raw)
        candidate_at = ts(candidate.get("candidate_at"))
        plan = amap(candidate.get("plan"))
        invalid = fnum(plan.get("invalid_below"))
        if candidate_at is None or candidate_at > ready:
            continue
        if invalid is None or invalid <= 0 or invalid >= entry_value:
            continue
        if not bool(plan.get("support_maturity_pass")):
            continue
        if plan.get("smc_direction_pass") is False:
            continue
        rows.append(
            (
                candidate_at,
                {
                    "candidate_at": candidate_at.isoformat(),
                    "policy": str(policy),
                    "invalid_below": invalid,
                    "support_source": plan.get("support_source"),
                    "support_timeframe": plan.get("support_timeframe"),
                    "support_maturity_pass": plan.get("support_maturity_pass"),
                    "smc_direction_pass": plan.get("smc_direction_pass"),
                    "candidate_qualified": bool(candidate.get("qualified")),
                    "selection_uses_outcome": False,
                },
            )
        )
    if not rows:
        return None
    rows.sort(key=lambda item: item[0])
    selected = rows[-1][1]
    selected["selection_rule"] = "LATEST_POINT_IN_TIME_MATURE_SUPPORT_GEOMETRY_BEFORE_RC1_READY_NO_OUTCOME_SELECTION"
    return selected


def invalidation_position(
    *,
    baseline_invalid: Any,
    breakout_level: Any,
    higher_low: Any,
    support_invalid: Any,
) -> dict[str, Any]:
    baseline = fnum(baseline_invalid)
    breakout = fnum(breakout_level)
    hl = fnum(higher_low)
    support = fnum(support_invalid)
    if baseline is None or baseline <= 0:
        return {"state": INVALIDATION_GEOMETRY_UNAVAILABLE, "compressed": False}

    eps = max(abs(baseline) * 1e-9, 1e-12)
    if breakout is not None and baseline >= breakout - eps:
        state = COMPRESSED_ABOVE_BREAKOUT
        compressed = True
    elif support is not None and baseline > support + eps and (hl is None or baseline >= hl - eps):
        state = TIGHTER_THAN_GENERATION_SUPPORT
        compressed = True
    else:
        state = STRUCTURAL_STOP_ALREADY_ANCHORED
        compressed = False

    return {
        "state": state,
        "compressed": compressed,
        "baseline_invalid": baseline,
        "breakout_level": breakout,
        "higher_low_price": hl,
        "generation_support_invalid": support,
        "baseline_below_breakout": bool(breakout is not None and baseline < breakout - eps),
        "baseline_below_higher_low": bool(hl is not None and baseline < hl - eps),
    }


def build_anchored_plan(
    *,
    baseline: Mapping[str, Any],
    support_geometry: Mapping[str, Any],
    risk_cap_pct: float,
    entry_zone_pct: float,
) -> dict[str, Any]:
    entry = fnum(baseline.get("entry_reference"))
    old_invalid = fnum(baseline.get("invalid_below"))
    support_invalid = fnum(support_geometry.get("invalid_below"))
    tp1 = fnum(baseline.get("canonical_tp1"))
    if None in (entry, old_invalid, support_invalid, tp1) or entry is None or entry <= 0:
        return {"state": "ANCHOR_UNAVAILABLE", "failures": ["PLAN_INPUT_INCOMPLETE"]}

    anchored_invalid = min(float(old_invalid), float(support_invalid))
    if anchored_invalid <= 0 or anchored_invalid >= entry:
        return {"state": "ANCHOR_UNAVAILABLE", "failures": ["ANCHORED_INVALIDATION_INVALID"]}
    risk_pct = (entry - anchored_invalid) / entry * 100.0
    failures: list[str] = []
    if risk_pct > risk_cap_pct + 1e-9:
        failures.append("CONSERVATIVE_EXISTING_RISK_CAP_EXCEEDED")
    if tp1 <= entry:
        failures.append("CANONICAL_TP1_INVALID")

    zone = baseline.get("entry_zone")
    if not isinstance(zone, list) or len(zone) != 2:
        z = max(0.0, float(entry_zone_pct)) / 100.0
        zone = [entry * (1.0 - z), entry * (1.0 + z)]
    risk = entry - anchored_invalid
    rr = (tp1 - entry) / risk if risk > 0 else None
    return {
        "state": "COUNTERFACTUAL_READY" if not failures else "COUNTERFACTUAL_NOT_READY",
        "failures": failures,
        "entry_reference": round(entry, 12),
        "entry_zone": [round(float(zone[0]), 12), round(float(zone[1]), 12)],
        "invalid_below": round(anchored_invalid, 12),
        "original_invalid_below": round(old_invalid, 12),
        "canonical_tp1_preserved": round(tp1, 12),
        "tp1": round(tp1, 12),
        "risk_pct": round(risk_pct, 6),
        "risk_cap_pct": round(float(risk_cap_pct), 6),
        "rr_tp1": round(rr, 6) if rr is not None else None,
        "support_geometry_source": dict(support_geometry),
        "selection_uses_outcome": False,
    }


def mature_post_stop_generations(
    detections: Iterable[Mapping[str, Any]], *, stop_at: Any, observed_until: Any
) -> list[dict[str, Any]]:
    start = ts(stop_at)
    end = ts(observed_until)
    if start is None or end is None or end <= start:
        return []
    rows: list[tuple[datetime, dict[str, Any]]] = []
    for raw in detections:
        trigger = ts(raw.get("trigger_at"))
        hl = amap(raw.get("higher_low"))
        confirmed = ts(hl.get("confirmed_at"))
        if trigger is None or trigger <= start or trigger > end:
            continue
        if not bool(hl.get("higher_low")) or confirmed is None or confirmed > trigger:
            continue
        rows.append(
            (
                trigger,
                {
                    "trigger_at": trigger.isoformat(),
                    "breakout_level": fnum(raw.get("breakout_level")),
                    "higher_low": dict(hl),
                    "selection_uses_outcome": False,
                },
            )
        )
    rows.sort(key=lambda item: item[0])
    return [row for _, row in rows]


def classify_lifecycle(
    *,
    baseline_outcome: str,
    compressed: bool,
    anchored_replay_state: Optional[str],
    original_tp1_hit_after_stop: bool,
    post_stop_generation_count: int,
) -> str:
    outcome = str(baseline_outcome or "").upper()
    replay = str(anchored_replay_state or "").upper()
    if outcome == "TP1_FIRST":
        return PRESERVE_RC1_WINNER
    if outcome != "STOP_FIRST":
        return OPEN_OR_UNRESOLVED_NO_DECISION
    if compressed:
        if replay == "TP1_FIRST":
            return TIGHT_EXECUTION_REPAIR_CONFIRMED
        return COMPRESSED_STOP_REPAIR_NOT_CONFIRMED
    if original_tp1_hit_after_stop and post_stop_generation_count > 0:
        return VALID_STRUCTURAL_STOP_THEN_REARM
    if original_tp1_hit_after_stop:
        return STRUCTURAL_STOP_RECOVERY_UNRESOLVED
    return STRUCTURAL_STOP_NO_REARM_EVIDENCE


def build_report(
    *,
    git_root: Path,
    runtime_root: Path,
    v1_report_path: Path,
    v2_report_path: Path,
    replay_horizon_hours: float,
    symbols: set[str] | None,
) -> dict[str, Any]:
    git_root = git_root.resolve()
    runtime_root = runtime_root.resolve()
    root = str(git_root)
    if root not in sys.path:
        sys.path.insert(0, root)

    v1_report = read_json(v1_report_path)
    v2_report = read_json(v2_report_path)
    if str(v1_report.get("model") or "") != V1.MODEL:
        raise RuntimeError(f"V1_MODEL_MISMATCH:{v1_report.get('model')}")
    if str(v2_report.get("model") or "") != V2.MODEL:
        raise RuntimeError(f"V2_MODEL_MISMATCH:{v2_report.get('model')}")

    v1_by_snapshot = {
        str(row.get("snapshot_id")): dict(row)
        for row in alist(v1_report.get("rows"))
        if isinstance(row, Mapping) and row.get("snapshot_id")
    }
    v2_rows = [dict(row) for row in alist(v2_report.get("rows")) if isinstance(row, Mapping)]
    if symbols:
        v2_rows = [row for row in v2_rows if str(row.get("symbol") or "").upper() in symbols]
    if not v2_rows:
        raise RuntimeError("V2_ROWS_EMPTY")

    core = V2.V1.REPLAY.v6.v5.v4._load_core(git_root)
    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    risk_cap = conservative_main_risk_cap(config)
    entry_zone_pct = float(config.get("ENTRY_ZONE_PCT", 0.30))

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for row in v2_rows:
        sid = str(row.get("snapshot_id") or "")
        symbol = str(row.get("symbol") or "").upper()
        v1_row = v1_by_snapshot.get(sid, {})
        baseline = dict(amap(v1_row.get("baseline")) or amap(row.get("baseline")))
        ready_at = ts(baseline.get("ready_at"))
        event_at = ts(baseline.get("event_at"))
        if not symbol or ready_at is None:
            errors.append({"snapshot_id": sid, "symbol": symbol, "error": "IDENTITY_OR_READY_AT_INVALID"})
            continue

        reference = latest_reference_generation(row)
        if reference is None:
            rows.append(
                {
                    "symbol": symbol,
                    "signal_id": row.get("signal_id"),
                    "snapshot_id": sid,
                    "baseline": baseline,
                    "classification": NO_GENERATION_GEOMETRY,
                    "point_in_time_selection_uses_outcome": False,
                }
            )
            continue

        hl = amap(reference.get("higher_low"))
        support = select_latest_support_geometry(
            reference, ready_at=ready_at, entry=baseline.get("entry_reference")
        )
        position = invalidation_position(
            baseline_invalid=baseline.get("invalid_below"),
            breakout_level=reference.get("breakout_level"),
            higher_low=hl.get("price"),
            support_invalid=amap(support).get("invalid_below"),
        )

        anchored_plan: dict[str, Any] | None = None
        anchored_replay: dict[str, Any] | None = None
        if bool(position.get("compressed")) and support:
            anchored_plan = build_anchored_plan(
                baseline=baseline,
                support_geometry=support,
                risk_cap_pct=risk_cap,
                entry_zone_pct=entry_zone_pct,
            )
            if anchored_plan.get("state") == "COUNTERFACTUAL_READY":
                try:
                    anchored_replay = V3.ordered_replay(
                        client=client,
                        symbol=symbol,
                        signal_at=ready_at,
                        plan=anchored_plan,
                        horizon_hours=max(1.0, float(replay_horizon_hours)),
                    )
                except Exception as exc:
                    anchored_replay = {
                        "state": "REPLAY_UNAVAILABLE",
                        "reason": f"{type(exc).__name__}:{exc}",
                    }

        post_probe = amap(v1_row.get("post_stop_direction_probe"))
        original_tp1_after_stop = bool(post_probe.get("original_tp1_hit_after_stop"))
        observed_until = ts(post_probe.get("observed_until"))
        if observed_until is None:
            observed_until = ready_at + timedelta(hours=max(1.0, float(replay_horizon_hours)))

        post_stop_generations: list[dict[str, Any]] = []
        if str(baseline.get("canonical_outcome") or "").upper() == "STOP_FIRST" and event_at is not None:
            try:
                frame_start = event_at - timedelta(minutes=90)
                frames, frame_errors = V2.V1.REPLAY.v6._fetch_frames(client, symbol, frame_start, observed_until)
                errors.extend(frame_errors)
                detections = V2.V1.REPLAY.r2.detect_generation_triggers_full_horizon(
                    frames.get("5m"),
                    frames.get("15m"),
                    start_at=event_at,
                    config=config,
                    max_generations=MAX_POST_STOP_GENERATIONS,
                )
                post_stop_generations = mature_post_stop_generations(
                    detections, stop_at=event_at, observed_until=observed_until
                )
                frames.clear()
                V2.V1.REPLAY.v6.v5._clear_client_kline_cache(client)
            except Exception as exc:
                errors.append({"snapshot_id": sid, "symbol": symbol, "error": f"POST_STOP_GENERATION:{type(exc).__name__}:{exc}"})

        replay_state = str(amap(anchored_replay).get("state") or "") or None
        lifecycle = classify_lifecycle(
            baseline_outcome=str(baseline.get("canonical_outcome") or ""),
            compressed=bool(position.get("compressed")),
            anchored_replay_state=replay_state,
            original_tp1_hit_after_stop=original_tp1_after_stop,
            post_stop_generation_count=len(post_stop_generations),
        )

        rows.append(
            {
                "symbol": symbol,
                "signal_id": row.get("signal_id"),
                "snapshot_id": sid,
                "v1_classification": amap(v1_row.get("classification")).get("classification"),
                "baseline": baseline,
                "reference_generation": {
                    "generation_ordinal": reference.get("generation_ordinal"),
                    "generation_identity": reference.get("generation_identity"),
                    "trigger_at": reference.get("trigger_at"),
                    "breakout_level": fnum(reference.get("breakout_level")),
                    "higher_low": dict(hl),
                    "selection_rule": "LATEST_MATURE_GENERATION_BEFORE_RC1_READY_NO_OUTCOME_SELECTION",
                },
                "support_geometry": support,
                "invalidation_position": position,
                "anchored_plan": anchored_plan,
                "anchored_replay": anchored_replay,
                "post_stop_generation_count": len(post_stop_generations),
                "first_post_stop_generation": post_stop_generations[0] if post_stop_generations else None,
                "post_stop_generations": post_stop_generations,
                "original_tp1_hit_after_stop": original_tp1_after_stop,
                "structural_lifecycle_classification": lifecycle,
                "point_in_time_selection_uses_outcome": False,
                "hindsight_classification_only": True,
            }
        )

    class_counts = Counter(str(row.get("structural_lifecycle_classification") or row.get("classification") or "UNKNOWN") for row in rows)
    position_counts = Counter(str(amap(row.get("invalidation_position")).get("state") or "NO_POSITION") for row in rows)
    compressed_rows = [row for row in rows if bool(amap(row.get("invalidation_position")).get("compressed"))]
    anchored_ready = [row for row in compressed_rows if amap(row.get("anchored_plan")).get("state") == "COUNTERFACTUAL_READY"]
    anchored_tp1 = [row for row in anchored_ready if amap(row.get("anchored_replay")).get("state") == "TP1_FIRST"]
    baseline_winners = [row for row in rows if str(amap(row.get("baseline")).get("canonical_outcome") or "") == "TP1_FIRST"]
    winner_regression = [
        row for row in baseline_winners
        if amap(row.get("anchored_replay")).get("state") == "STOP_FIRST"
    ]

    if winner_regression:
        verdict = "REJECT_GENERATION_ANCHORED_INVALIDATION_WINNER_REGRESSION"
    elif class_counts.get(TIGHT_EXECUTION_REPAIR_CONFIRMED, 0) > 0 and class_counts.get(VALID_STRUCTURAL_STOP_THEN_REARM, 0) > 0:
        verdict = "PROMISING_ANCHORED_INVALIDATION_AND_STOP_REARM_SEPARATION"
    elif class_counts.get(TIGHT_EXECUTION_REPAIR_CONFIRMED, 0) > 0:
        verdict = "PROMISING_ANCHORED_INVALIDATION_REPAIR"
    else:
        verdict = "INSUFFICIENT_ANCHORED_INVALIDATION_REPAIR_EVIDENCE"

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
        "v1_forensic_report": str(v1_report_path),
        "v2_multi_generation_report": str(v2_report_path),
        "parameters": {
            "replay_horizon_hours": float(replay_horizon_hours),
            "conservative_existing_main_risk_cap_pct": risk_cap,
            "entry_zone_pct": entry_zone_pct,
        },
        "methodology": {
            "reference_generation": "LATEST_MATURE_GENERATION_BEFORE_RC1_READY_NO_OUTCOME_SELECTION",
            "support_geometry": "LATEST_POINT_IN_TIME_MATURE_SUPPORT_GEOMETRY_FROM_SAME_GENERATION_BEFORE_RC1_READY",
            "replacement_invalid": "MIN_BASELINE_INVALID_AND_POINT_IN_TIME_GENERATION_SUPPORT_INVALID",
            "baseline_entry_preserved": True,
            "baseline_tp1_preserved": True,
            "risk_cap_relaxed": False,
            "outcome_used_for_support_or_stop_selection": False,
            "post_stop_rearm_detection": "MATURE_HL_CONFIRMED_RAW_GENERATION_AFTER_CANONICAL_STOP",
        },
        "summary": {
            "audited_count": len(rows),
            "invalidation_position_counts": dict(sorted(position_counts.items())),
            "structural_lifecycle_classification_counts": dict(sorted(class_counts.items())),
            "compressed_stop_count": len(compressed_rows),
            "anchored_plan_ready_count": len(anchored_ready),
            "anchored_replay_tp1_first_count": len(anchored_tp1),
            "tight_execution_repair_confirmed_count": class_counts.get(TIGHT_EXECUTION_REPAIR_CONFIRMED, 0),
            "valid_structural_stop_then_rearm_count": class_counts.get(VALID_STRUCTURAL_STOP_THEN_REARM, 0),
            "baseline_winner_count": len(baseline_winners),
            "winner_regression_stop_count": len(winner_regression),
            "research_verdict": verdict,
        },
        "rows": rows,
        "errors": errors,
        "frame_or_symbol_error_count": len(errors),
        "promotion_contract": {
            "do_not_widen_stop_without_point_in_time_generation_support": True,
            "do_not_relax_existing_risk_cap": True,
            "preserve_baseline_entry_and_tp1_for_geometry_replay": True,
            "preserve_existing_tp1_first_winners": True,
            "structural_stop_then_rearm_is_not_a_tight_stop_failure": True,
            "hindsight_classification_is_not_a_ready_gate": True,
            "canonical_ready_changed": False,
            "paper_executor_changed": False,
            "live_order_enabled": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"AUDITED_COUNT={summary.get('audited_count', 0)}")
    print("INVALIDATION_POSITION_COUNTS=" + json.dumps(summary.get("invalidation_position_counts") or {}, sort_keys=True))
    print("STRUCTURAL_LIFECYCLE_CLASSIFICATION_COUNTS=" + json.dumps(summary.get("structural_lifecycle_classification_counts") or {}, sort_keys=True))
    print(f"COMPRESSED_STOP_COUNT={summary.get('compressed_stop_count', 0)}")
    print(f"ANCHORED_PLAN_READY_COUNT={summary.get('anchored_plan_ready_count', 0)}")
    print(f"ANCHORED_REPLAY_TP1_FIRST_COUNT={summary.get('anchored_replay_tp1_first_count', 0)}")
    print(f"TIGHT_EXECUTION_REPAIR_CONFIRMED_COUNT={summary.get('tight_execution_repair_confirmed_count', 0)}")
    print(f"VALID_STRUCTURAL_STOP_THEN_REARM_COUNT={summary.get('valid_structural_stop_then_rearm_count', 0)}")
    print(f"BASELINE_WINNER_COUNT={summary.get('baseline_winner_count', 0)}")
    print(f"WINNER_REGRESSION_STOP_COUNT={summary.get('winner_regression_stop_count', 0)}")
    print(f"RESEARCH_VERDICT={summary.get('research_verdict')}")
    print(f"FRAME_OR_SYMBOL_ERROR_COUNT={report.get('frame_or_symbol_error_count', 0)}")
    print("STRATEGY_CHANGE=NO")
    print("COHORT_RESET=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit generation-anchored invalidation and structural stop/rearm separation")
    parser.add_argument("--git-root", type=Path, default=DEFAULT_GIT_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--v1-report", type=Path, default=DEFAULT_V1_REPORT)
    parser.add_argument("--v2-report", type=Path, default=DEFAULT_V2_REPORT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--replay-horizon-hours", type=float, default=DEFAULT_REPLAY_HORIZON_HOURS)
    parser.add_argument("--symbols", default="")
    args = parser.parse_args()

    symbols = {item.strip().upper() for item in str(args.symbols).split(",") if item.strip()} or None
    report = build_report(
        git_root=args.git_root,
        runtime_root=args.runtime_root,
        v1_report_path=args.v1_report,
        v2_report_path=args.v2_report,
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