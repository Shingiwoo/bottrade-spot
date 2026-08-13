#!/usr/bin/env python3
from __future__ import annotations

"""Read-only V4 replay for v3.3.35 ARMED-before-4 false negatives.

The completed 168h v3.3.35 audit proved that many eventual >=20% movers were
already ARMED before their first +4% forward milestone but never became
canonical READY.  This replay asks a narrower, point-in-time question:

* after the fixed ARMED-miss anchor, does a later fresh structural generation
  obtain persistent continuation acceptance;
* does that fresh generation pass the unchanged normalized Spot room/risk/SMC/
  chase trade-plan geometry;
* does SPOT_V4_GENERATION_REARM_V2 also qualify the generation when old blockers
  are scoped historically rather than inherited;
* what is the TP1_FIRST / STOP_FIRST outcome of the *earliest* such candidate.

The earliest qualifying candidate per symbol is selected without using its
future outcome.  This is retrospective positive-control research only: it does
not create canonical READY, mutate v3.3.35, change thresholds, send Telegram,
or alter paper/live execution.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import gc
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any, Mapping, Optional

MODEL = "SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
ARMED_CLASSIFICATION = "ARMED_BEFORE_4_MISSED_READY"
DEFAULT_REPLAY_HORIZON_HOURS = 72.0
DEFAULT_ACCEPTANCE_WINDOW_MINUTES = 180
MIN_RESOLVED_FOR_HISTORICAL_QUALITY_READ = 10
TP1_PRECISION_FLOOR_PCT = 60.0


def _load_dep(filename: str, module_name: str):
    path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{filename}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


v1 = _load_dep(
    "spot_v4_promotion_rearm_shadow_v1.py",
    "spot_v4_promotion_rearm_shadow_v1_dep_armed_miss_v1",
)
r4 = v1.r4
r2 = v1.r2
v6 = v1.v6


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def parse_ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def stable_id(prefix: str, *parts: Any, size: int = 20) -> str:
    payload = "|".join(str(part) for part in parts).encode("utf-8")
    return f"{prefix}-{hashlib.sha256(payload).hexdigest()[:size]}"


def load_json(path: Path, *, expected_model: str) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError(f"REPORT_INVALID_ROOT:{path}")
    if str(payload.get("model") or "") != expected_model:
        raise RuntimeError(
            f"REPORT_MODEL_MISMATCH:{path}:{payload.get('model')}!=${expected_model}"
        )
    return payload


def select_armed_miss_rows(report: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in alist(report.get("symbols")):
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper()
        if not symbol or symbol in seen:
            continue
        if str(row.get("classification") or "") != ARMED_CLASSIFICATION:
            continue
        if bool(row.get("ready_ever")):
            # The source denominator calls these missed READY symbols. Fail
            # closed if a malformed report contradicts that contract.
            raise RuntimeError(f"ARMED_MISS_ALREADY_READY:{symbol}")
        if parse_ts(row.get("representative_stage_at")) is None:
            raise RuntimeError(f"ARMED_MISS_STAGE_AT_MISSING:{symbol}")
        if parse_ts(row.get("representative_first_4pct_at")) is None:
            raise RuntimeError(f"ARMED_MISS_FIRST_4_AT_MISSING:{symbol}")
        seen.add(symbol)
        rows.append(row)
    rows.sort(key=lambda row: str(row.get("symbol") or ""))
    return rows


def _room_for_rearm(evaluated: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize existing S/R semantics for the generation-rearm contract.

    The v3.3.35 S/R engine represents no active resistance as room_gate_pass=True
    with nearest_resistance_room_pct=None.  GENERATION_REARM_V2 currently expects
    a numeric room value, so research replay maps open room to the *existing*
    minimum-room boundary.  This does not lower the threshold and is explicitly
    recorded as a policy-equivalent adapter rather than fabricated resistance.
    """
    snr = amap(evaluated.get("support_resistance"))
    room_state = str(snr.get("room_state") or "")
    room_pct = fnum(snr.get("nearest_resistance_room_pct"))
    minimum = fnum(snr.get("minimum_room_pct"))
    if minimum is None:
        minimum = 4.0
    open_room = room_state == "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    proxy_used = bool(open_room and room_pct is None and snr.get("room_gate_pass") is True)
    if proxy_used:
        room_pct = minimum
    return {
        "room_valid": bool(snr.get("room_gate_pass", False)),
        "room_pct": room_pct,
        "minimum_room_pct": minimum,
        "open_room_no_active_resistance": open_room,
        "open_room_policy_equivalent_proxy_used": proxy_used,
        "room_state": room_state,
    }


def build_rearm_current(
    evaluated: Mapping[str, Any],
    *,
    generation_id: str,
    acceptance: Mapping[str, Any],
) -> dict[str, Any]:
    accepted_at = acceptance.get("accepted_at") or evaluated.get("trigger_at")
    selected = amap(amap(evaluated.get("execution_support")).get("selected"))
    plan = amap(evaluated.get("research_plan"))
    smc_gate = amap(amap(evaluated.get("smc")).get("ready_direction_gate"))
    acc = amap(acceptance.get("acceptance"))
    hold5 = amap(acceptance.get("hold_5m"))
    hold15 = amap(acceptance.get("hold_15m"))
    opposing = amap(acceptance.get("opposing_volume"))
    room = _room_for_rearm(evaluated)

    entry = fnum(evaluated.get("entry_reference"))
    invalid = fnum(selected.get("invalid_below"))
    chase = fnum(evaluated.get("local_chase_pct"))
    chase_limit = fnum(evaluated.get("local_chase_limit_pct"))
    risk_ok = bool(selected and selected.get("within_mode_risk_cap", False))
    stop_ok = bool(
        entry is not None
        and invalid is not None
        and 0 < invalid < entry
    )
    chase_ok = bool(
        chase is not None
        and chase_limit is not None
        and chase <= chase_limit + 1e-9
    )
    fresh_base = bool(evaluated.get("higher_low"))
    fresh_structure = bool(evaluated.get("structure_valid"))

    return {
        "generation_id": generation_id,
        "evaluated_at": accepted_at,
        "observed_at": accepted_at,
        "trigger_at": accepted_at,
        "fresh_structure": fresh_structure,
        "fresh_base": fresh_base,
        "higher_low": fresh_base,
        "structural_pullback": fresh_base,
        "continuation_trigger_v2": bool(acc.get("continuation_trigger", True)),
        "ema13_hold_5m": int(hold5.get("bars") or acc.get("ema13_hold_5m") or 0),
        "ema13_hold_15m": int(hold15.get("bars") or acc.get("ema13_hold_15m") or 0),
        "opposing_volume_contracting": bool(
            opposing.get("contracting", acc.get("opposing_volume_contracting", False))
        ),
        "trigger_valid": bool(evaluated.get("trigger_valid")),
        "room_recomputed": True,
        "room_recomputed_at": accepted_at,
        "room_generation_id": generation_id,
        "room_valid": room["room_valid"],
        "room_pct": room["room_pct"],
        "open_room_no_active_resistance": room["open_room_no_active_resistance"],
        "open_room_policy_equivalent_proxy_used": room["open_room_policy_equivalent_proxy_used"],
        "support_valid": bool(selected),
        "support_mature": bool(selected.get("maturity_pass", False)) if selected else False,
        "risk_valid": risk_ok,
        "stop_safety_valid": stop_ok,
        "smc_valid": bool(smc_gate.get("passed", False)),
        "market_guard_valid": True,
        "data_fresh": True,
        "chase_valid": chase_ok,
        "late_chase": bool(not chase_ok),
        # Historical exact CVD reconstruction is not claimed. The V2 contract
        # only blocks CVD when explicit current-generation bearish evidence is
        # supplied, so this replay records that caveat rather than inventing it.
        "cvd_replay_exact": False,
        "price_acceptance": bool(acc.get("accepted_for_rearm_shadow", False)),
        "buy_volume_acceleration": bool(
            fnum(evaluated.get("volume_accel")) is not None
            and fnum(evaluated.get("volume_accel_min")) is not None
            and float(evaluated.get("volume_accel")) + 1e-12
            >= float(evaluated.get("volume_accel_min"))
        ),
        "research_plan_state": plan.get("state"),
    }


def candidate_before_first_4(candidate_at: Any, first_4_at: Any) -> Optional[bool]:
    candidate = parse_ts(candidate_at)
    milestone = parse_ts(first_4_at)
    if candidate is None or milestone is None:
        return None
    return candidate <= milestone


def _compact_generation(
    *,
    number: int,
    generation_id: str,
    acceptance: Mapping[str, Any] | None,
    evaluated: Mapping[str, Any] | None,
    decision: Mapping[str, Any] | None,
    selected_as_primary: bool,
    strategy_ready: bool,
    semantic_match: bool,
) -> dict[str, Any]:
    row = {
        "generation_number": number,
        "generation_id": generation_id,
        "accepted_at": acceptance.get("accepted_at") if acceptance else None,
        "entry_reference": evaluated.get("entry_reference") if evaluated else None,
        "strategy_ready_executable_shadow": strategy_ready,
        "generation_rearm_qualified": bool(decision and decision.get("qualified")),
        "generation_rearm_state": decision.get("state") if decision else "WAIT_ACCEPTANCE",
        "generation_rearm_blockers": decision.get("blockers") if decision else ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
        "semantic_match": semantic_match,
        "selected_as_primary": selected_as_primary,
        "ordered_tp1_replay": dict(amap(evaluated.get("ordered_tp1_replay"))) if evaluated else None,
        "room": _room_for_rearm(evaluated) if evaluated else None,
        "full_live_book_executability_exact": False,
    }
    return row


def summarize_symbol_rows(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    primary = [amap(row.get("primary_candidate")) for row in rows if isinstance(row.get("primary_candidate"), Mapping)]
    outcomes = Counter(str(amap(row.get("ordered_tp1_replay")).get("state") or "NO_REPLAY") for row in primary)
    tp1 = outcomes.get("TP1_FIRST", 0)
    stop = outcomes.get("STOP_FIRST", 0)
    resolved = tp1 + stop
    early = sum(row.get("candidate_before_first_4") is True for row in primary)
    late = sum(row.get("candidate_before_first_4") is False for row in primary)
    precision = round(tp1 / resolved * 100.0, 3) if resolved else None

    if resolved < MIN_RESOLVED_FOR_HISTORICAL_QUALITY_READ:
        quality = "INSUFFICIENT_RESOLVED_SAMPLE"
    elif precision is not None and precision >= TP1_PRECISION_FLOOR_PCT:
        quality = "HISTORICAL_PRECISION_FLOOR_MET"
    else:
        quality = "HISTORICAL_PRECISION_FLOOR_NOT_MET"

    if not primary:
        verdict = "NO_V4_RECOVERY"
    elif quality == "HISTORICAL_PRECISION_FLOOR_MET":
        verdict = "PROMISING_HISTORICAL_POSITIVE_CONTROL"
    elif quality == "INSUFFICIENT_RESOLVED_SAMPLE":
        verdict = "RECOVERY_FOUND_QUALITY_SAMPLE_INSUFFICIENT"
    else:
        verdict = "RECALL_IMPROVED_BUT_PRECISION_REJECTS_PROMOTION"

    return {
        "input_symbol_count": len(rows),
        "recovered_symbol_count": len(primary),
        "no_recovery_symbol_count": len(rows) - len(primary),
        "candidate_before_first_4_count": early,
        "candidate_after_first_4_count": late,
        "resolved_tp1_stop_count": resolved,
        "tp1_first_count": tp1,
        "stop_first_count": stop,
        "canonical_tp1_rate_pct": precision,
        "canonical_outcomes": dict(outcomes),
        "historical_quality_read": quality,
        "historical_comparison_verdict": verdict,
        "minimum_resolved_for_quality_read": MIN_RESOLVED_FOR_HISTORICAL_QUALITY_READ,
        "tp1_precision_floor_pct": TP1_PRECISION_FLOOR_PCT,
    }


def build_report(
    *,
    target: Path,
    cohort_report: Mapping[str, Any],
    replay_horizon_hours: float,
    acceptance_window_minutes: int,
    generation_comparison_cap: int,
) -> dict[str, Any]:
    cohort_rows = select_armed_miss_rows(cohort_report)
    if not cohort_rows:
        raise RuntimeError("ARMED_MISS_COHORT_EMPTY")

    core = v6.v5.v4._load_core(target)
    checkout_root = str(Path(__file__).resolve().parents[1])
    runtime_root = str(target.resolve())
    if checkout_root in sys.path:
        sys.path.remove(checkout_root)
    sys.path.insert(0, checkout_root)
    if runtime_root not in sys.path:
        sys.path.append(runtime_root)

    from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore
    from screener_v33.spot_v4.contracts import stable_generation_id, stable_lineage_id, stable_plan_snapshot_id  # type: ignore
    from screener_v33.spot_v4.generation_rearm_v2 import evaluate_fresh_generation_rearm  # type: ignore

    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    symbol_results: list[dict[str, Any]] = []
    frame_errors: list[dict[str, Any]] = []

    for source in cohort_rows:
        symbol = str(source.get("symbol") or "").upper()
        anchor_at = parse_ts(source.get("representative_stage_at"))
        first_4_at = parse_ts(source.get("representative_first_4pct_at"))
        if anchor_at is None or first_4_at is None:
            continue
        end_at = anchor_at + timedelta(hours=max(1.0, replay_horizon_hours))
        full_frames, errors = v6._fetch_frames(client, symbol, anchor_at, end_at)
        frame_errors.extend(errors)
        detections = r2.detect_generation_triggers_full_horizon(
            full_frames.get("5m"),
            full_frames.get("15m"),
            start_at=anchor_at,
            config=config,
            max_generations=max(1, generation_comparison_cap),
        )
        lineage_id = stable_lineage_id(
            symbol=symbol,
            origin_id=source.get("representative_observation_id") or symbol,
            origin_at=anchor_at,
        )
        prior: dict[str, Any] = {
            "generation_id": stable_id(
                "V3335-ARMED-MISS",
                symbol,
                source.get("representative_observation_id"),
                anchor_at.isoformat(),
            ),
            "state": "BLOCKED_ARMED_MISS_BASELINE",
            "blocked_at": anchor_at.isoformat(),
            # The old journal's latest_primary_blocker is mutable and therefore
            # intentionally not promoted to an immutable historical blocker.
            "blockers": [],
            "latest_primary_blocker_snapshot_only": source.get("latest_primary_blocker_snapshot_only"),
        }
        generation_rows: list[dict[str, Any]] = []
        primary_candidate: dict[str, Any] | None = None

        for index, original in enumerate(detections):
            number = index + 1
            trigger_at = parse_ts(original.get("trigger_at"))
            if trigger_at is None:
                continue
            next_at = (
                parse_ts(detections[index + 1].get("trigger_at"))
                if index + 1 < len(detections)
                else None
            )
            raw_generation_id = stable_generation_id(
                lineage_id=lineage_id,
                trigger_at=trigger_at,
                event="STRUCTURE_TRIGGER",
                breakout_level=original.get("breakout_level"),
                structural_pivot=amap(original.get("higher_low")).get("price"),
            )
            acceptance = v1.find_persistent_acceptance(
                full_frames.get("5m"),
                full_frames.get("15m"),
                trigger_at=trigger_at,
                next_generation_at=next_at,
                higher_low_evidence=amap(original.get("higher_low")),
                acceptance_window_minutes=max(20, acceptance_window_minutes),
                continuation_acceptance_proxy=v1._load_v4_contracts(target)[0],
            )
            if acceptance is None:
                generation_rows.append(
                    _compact_generation(
                        number=number,
                        generation_id=raw_generation_id,
                        acceptance=None,
                        evaluated=None,
                        decision=None,
                        selected_as_primary=False,
                        strategy_ready=False,
                        semantic_match=True,
                    )
                )
                prior = {
                    "generation_id": raw_generation_id,
                    "state": "WAIT_ACCEPTANCE",
                    "observed_at": trigger_at.isoformat(),
                    "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
                }
                continue

            accepted_generation = v1._generation_at_acceptance(
                original,
                acceptance,
                full_frames.get("5m"),
                full_frames.get("15m"),
                config=config,
            )
            accepted_generation["generation_number"] = number
            evaluated = r4.evaluate_generation(
                baseline={"symbol": symbol},
                generation=accepted_generation,
                full_frames=full_frames,
                client=client,
                config=config,
                calc_atr=calc_atr,
                calc_ema_stack=calc_ema_stack,
                detect_hhll=detect_hhll,
                extract_smc_confluence=extract_smc_confluence,
                extract_support_resistance=extract_support_resistance,
                replay_horizon_hours=max(1.0, replay_horizon_hours),
            )
            generation_id = stable_generation_id(
                lineage_id=lineage_id,
                trigger_at=evaluated.get("trigger_at"),
                event="CONTINUATION_ACCEPTANCE",
                breakout_level=evaluated.get("breakout_level"),
                structural_pivot=amap(evaluated.get("higher_low")).get("price"),
            )
            plan = amap(evaluated.get("research_plan"))
            selected = amap(amap(evaluated.get("execution_support")).get("selected"))
            plan_id = stable_plan_snapshot_id(
                generation_id=generation_id,
                entry=evaluated.get("entry_reference"),
                invalid=plan.get("invalid_below") or selected.get("invalid_below"),
                tp1=plan.get("tp1"),
                support_source=selected.get("source"),
            )
            current = build_rearm_current(
                evaluated,
                generation_id=generation_id,
                acceptance=acceptance,
            )
            decision_obj = evaluate_fresh_generation_rearm(prior, current)
            decision = decision_obj.as_dict()
            strategy_ready = bool(evaluated.get("strategy_ready_executable_shadow"))
            semantic_match = bool(decision_obj.qualified == strategy_ready)
            selected_as_primary = bool(
                primary_candidate is None
                and decision_obj.qualified
                and strategy_ready
                and semantic_match
            )
            compact = _compact_generation(
                number=number,
                generation_id=generation_id,
                acceptance=acceptance,
                evaluated=evaluated,
                decision=decision,
                selected_as_primary=selected_as_primary,
                strategy_ready=strategy_ready,
                semantic_match=semantic_match,
            )
            compact["plan_snapshot_id"] = plan_id
            generation_rows.append(compact)

            if selected_as_primary:
                candidate_at = acceptance.get("accepted_at") or evaluated.get("trigger_at")
                primary_candidate = {
                    "symbol": symbol,
                    "generation_number": number,
                    "generation_id": generation_id,
                    "plan_snapshot_id": plan_id,
                    "candidate_at": candidate_at,
                    "candidate_before_first_4": candidate_before_first_4(candidate_at, first_4_at),
                    "first_4pct_at": first_4_at.isoformat(),
                    "lead_minutes_before_4pct": (
                        round((first_4_at - parse_ts(candidate_at)).total_seconds() / 60.0, 6)
                        if parse_ts(candidate_at) is not None
                        else None
                    ),
                    "entry_reference": evaluated.get("entry_reference"),
                    "ordered_tp1_replay": dict(amap(evaluated.get("ordered_tp1_replay"))),
                    "room": _room_for_rearm(evaluated),
                    "generation_rearm": decision,
                    "full_live_book_executability_exact": False,
                }
                # Primary comparison is deliberately the earliest qualifying
                # V4 candidate. Stop here so future outcome cannot influence
                # candidate selection or denominator.
                break

            prior = {
                "generation_id": generation_id,
                "state": decision_obj.state,
                "observed_at": acceptance.get("accepted_at") or evaluated.get("trigger_at"),
                "blockers": list(decision_obj.blockers),
            }
            v6.v5._clear_client_kline_cache(client)
            gc.collect()

        symbol_results.append({
            "symbol": symbol,
            "source_classification": source.get("classification"),
            "source_observation_id": source.get("representative_observation_id"),
            "anchor_at": anchor_at.isoformat(),
            "first_4pct_at": first_4_at.isoformat(),
            "source_max_forward_return_pct": source.get("max_forward_return_pct"),
            "source_latest_primary_blocker_snapshot_only": source.get("latest_primary_blocker_snapshot_only"),
            "lineage_id": lineage_id,
            "detected_generation_count": len(detections),
            "evaluated_generation_count": len(generation_rows),
            "primary_candidate": primary_candidate,
            "generations": generation_rows,
        })
        full_frames.clear()
        v6.v5._clear_client_kline_cache(client)
        gc.collect()

    summary = summarize_symbol_rows(symbol_results)
    mismatch_count = sum(
        not bool(generation.get("semantic_match", True))
        for row in symbol_results
        for generation in alist(row.get("generations"))
        if isinstance(generation, Mapping)
    )
    open_room_proxy_count = sum(
        bool(amap(amap(row.get("primary_candidate")).get("room")).get("open_room_policy_equivalent_proxy_used"))
        for row in symbol_results
        if isinstance(row.get("primary_candidate"), Mapping)
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": "NO",
        "methodology": {
            "source_model": cohort_report.get("model"),
            "source_classification": ARMED_CLASSIFICATION,
            "candidate_selection": "EARLIEST_QUALIFIED_GENERATION_PER_SYMBOL_NO_OUTCOME_SELECTION",
            "fresh_generation_detection": "FULL_BOUNDED_HORIZON_CLOSED_CANDLE_POINT_IN_TIME",
            "persistent_acceptance": "FRESH_TRIGGER_PLUS_HL_PLUS_EMA13_HOLD_GTE4_PLUS_OPPOSING_VOLUME_CONTRACTION",
            "normalized_execution_geometry": "UNCHANGED_MAIN_PRE_PUMP_STRUCTURE_ARMED_R4_EVALUATOR",
            "generation_rearm_contract": "SPOT_V4_GENERATION_REARM_V2",
            "latest_primary_blocker_usage": "SNAPSHOT_ONLY_NOT_HISTORICAL_VETO",
            "historical_cvd_exact_reconstruction": False,
            "open_room_adapter": "NO_ACTIVE_RESISTANCE_WITH_ROOM_GATE_PASS_MAPS_TO_EXISTING_MIN_ROOM_BOUNDARY_FOR_V2_COMPATIBILITY",
        },
        "parameters": {
            "replay_horizon_hours": max(1.0, replay_horizon_hours),
            "acceptance_window_minutes": max(20, acceptance_window_minutes),
            "generation_comparison_cap": max(1, generation_comparison_cap),
            "generation_scan_full_horizon": True,
        },
        "baseline_v3335": {
            "armed_before_4_missed_ready_symbol_count": len(cohort_rows),
            "recovered_ready_symbol_count": 0,
        },
        "spot_v4_shadow": summary,
        "semantic_mismatch_generation_count": mismatch_count,
        "open_room_policy_equivalent_proxy_primary_count": open_room_proxy_count,
        "frame_errors": frame_errors,
        "symbols": symbol_results,
        "safety": {
            "canonical_ready_changed": False,
            "production_threshold_changed": False,
            "risk_policy_changed": False,
            "room_minimum_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
            "paper_executor_changed": False,
            "telegram_changed": False,
            "runtime_state_touched": False,
            "outcome_used_for_candidate_selection": False,
            "full_live_book_executability_exact": False,
            "historical_positive_control_only": True,
            "forward_promotion_gate_satisfied_by_this_report": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    base = amap(report.get("baseline_v3335"))
    v4s = amap(report.get("spot_v4_shadow"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"INPUT_ARMED_MISS_SYMBOL_COUNT={base.get('armed_before_4_missed_ready_symbol_count')}")
    print(f"BASELINE_RECOVERED_READY_SYMBOL_COUNT={base.get('recovered_ready_symbol_count')}")
    print(f"V4_RECOVERED_SYMBOL_COUNT={v4s.get('recovered_symbol_count')}")
    print(f"V4_NO_RECOVERY_SYMBOL_COUNT={v4s.get('no_recovery_symbol_count')}")
    print(f"V4_CANDIDATE_BEFORE_FIRST_4_COUNT={v4s.get('candidate_before_first_4_count')}")
    print(f"V4_CANDIDATE_AFTER_FIRST_4_COUNT={v4s.get('candidate_after_first_4_count')}")
    print(f"V4_RESOLVED_TP1_STOP_COUNT={v4s.get('resolved_tp1_stop_count')}")
    print(f"V4_TP1_FIRST_COUNT={v4s.get('tp1_first_count')}")
    print(f"V4_STOP_FIRST_COUNT={v4s.get('stop_first_count')}")
    print(f"V4_CANONICAL_TP1_RATE_PCT={v4s.get('canonical_tp1_rate_pct')}")
    print(f"HISTORICAL_QUALITY_READ={v4s.get('historical_quality_read')}")
    print(f"HISTORICAL_COMPARISON_VERDICT={v4s.get('historical_comparison_verdict')}")
    print(f"SEMANTIC_MISMATCH_GENERATION_COUNT={report.get('semantic_mismatch_generation_count')}")
    print(f"FRAME_ERROR_COUNT={len(alist(report.get('frame_errors')))}")
    print("FORWARD_PROMOTION_GATE_SATISFIED=FALSE")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Replay v3.3.35 ARMED-before-4 misses through V4 generation rearm")
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--cohort-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--replay-horizon-hours", type=float, default=DEFAULT_REPLAY_HORIZON_HOURS)
    parser.add_argument("--acceptance-window-minutes", type=int, default=DEFAULT_ACCEPTANCE_WINDOW_MINUTES)
    parser.add_argument("--generation-comparison-cap", type=int, default=12)
    args = parser.parse_args()

    cohort = load_json(
        args.cohort_report.resolve(),
        expected_model="SPOT_V4_FALSE_NEGATIVE_COHORT_AUDIT_V1",
    )
    report = build_report(
        target=args.target.resolve(),
        cohort_report=cohort,
        replay_horizon_hours=max(1.0, args.replay_horizon_hours),
        acceptance_window_minutes=max(20, args.acceptance_window_minutes),
        generation_comparison_cap=max(1, args.generation_comparison_cap),
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
