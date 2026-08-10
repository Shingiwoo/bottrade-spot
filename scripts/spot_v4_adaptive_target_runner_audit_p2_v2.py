#!/usr/bin/env python3
from __future__ import annotations

"""Point-in-time P2 target/runner audit for canonical READY generations.

The input denominator is the persisted V6/R5 canonical READY cohort.  For each
READY generation the script reconstructs only market structure available at the
trigger timestamp, builds the P2 V2 ladder, then replays later 5M bars
conservatively.  P1 ranking score/tier are not inputs.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import importlib.util
import json
import math
from pathlib import Path
import statistics
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) in sys.path:
    sys.path.remove(str(GIT_ROOT))
sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.targets_v2 import (  # noqa: E402
    FORBIDDEN_P1_FIELDS,
    build_adaptive_target_ladder_v2,
    replay_as_dict,
    replay_target_ladder_v2,
)

MODEL = "SPOT_V4_ADAPTIVE_TARGET_RUNNER_AUDIT_P2_V2"
SCHEMA_VERSION = "1.0.0"


def _load_r5_module():
    path = Path(__file__).resolve().parent / "spot_continuation_rearm_research_v6_r5.py"
    spec = importlib.util.spec_from_file_location("spot_v4_p2_r5_dep", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("R5_MODULE_LOAD_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


r5mod = _load_r5_module()
r4 = r5mod.r4
v6 = r4.v6


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def parse_ts(value: Any) -> datetime | None:
    return r4.parse_ts(value)


def load_r5(path: Path) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError("R5_REPORT_INVALID_ROOT")
    if "V6_R5" not in str(payload.get("model") or ""):
        raise RuntimeError(f"R5_REPORT_MODEL_MISMATCH:{payload.get('model')}")
    return payload


def ready_rows(report: Mapping[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for lineage_raw in alist(report.get("rows")):
        if not isinstance(lineage_raw, Mapping):
            continue
        lineage = dict(lineage_raw)
        symbol = str(lineage.get("symbol") or "").upper()
        for generation_raw in alist(lineage.get("generations")):
            if not isinstance(generation_raw, Mapping):
                continue
            generation = dict(generation_raw)
            if not bool(generation.get("strategy_ready_executable_shadow")):
                continue
            generation["symbol"] = symbol
            generation["anchor_at"] = lineage.get("anchor_at")
            generation["anchor_source"] = lineage.get("anchor_source")
            out.append(generation)
    out.sort(key=lambda row: (str(row.get("symbol") or ""), parse_ts(row.get("trigger_at")) or datetime.max.replace(tzinfo=UTC)))
    return out


def _ordered_outcome(row: Mapping[str, Any]) -> str:
    return str(amap(row.get("ordered_tp1_replay")).get("state") or "NO_REPLAY").upper()


def _atr_pct(frame15: Any, *, entry: float, calc_atr: Any) -> float | None:
    try:
        atr = v6.v5._atr_value(frame15, calc_atr)
    except Exception:
        atr = None
    atr_f = fnum(atr)
    if atr_f is None or atr_f <= 0 or entry <= 0:
        return None
    return atr_f / entry * 100.0


def _bars_between(frame5: Any, *, signal_at: datetime, end_at: datetime) -> list[dict[str, Any]]:
    import pandas as pd

    if frame5 is None or getattr(frame5, "empty", True):
        return []
    data = frame5.copy()
    data["open_time"] = pd.to_datetime(data["open_time"], utc=True)
    if "close_time" in data.columns:
        data["close_time"] = pd.to_datetime(data["close_time"], utc=True)
    start = pd.Timestamp(signal_at)
    end = pd.Timestamp(end_at)
    data = data[(data["open_time"] > start) & (data["open_time"] <= end)].sort_values("open_time")
    return [row.to_dict() for _, row in data.iterrows()]


def _round_or_none(value: float | None, digits: int = 6) -> float | None:
    return round(value, digits) if value is not None and math.isfinite(value) else None


def summarize_rows(rows: list[Mapping[str, Any]], *, frame_error_count: int) -> dict[str, Any]:
    ready_count = len(rows)
    valid_count = sum(bool(row.get("ladder_valid")) for row in rows)
    tp1_preserved = sum(bool(row.get("canonical_tp1_preserved")) for row in rows)
    p1_used = sum(len(alist(row.get("p1_fields_used"))) for row in rows)
    p1_present = sum(len(alist(row.get("p1_fields_present_but_ignored"))) for row in rows)
    runner_eligible = sum(bool(row.get("runner_eligible_shadow")) for row in rows)
    profiles = Counter(str(row.get("profile") or "UNKNOWN") for row in rows)
    depth = Counter(str(int(row.get("highest_tp_hit") or 0)) for row in rows)
    replay_states = Counter(str(row.get("replay_state") or "UNKNOWN") for row in rows)
    ambiguity = sum(int(row.get("same_bar_target_stop_ambiguity_count") or 0) for row in rows)

    winners = [row for row in rows if str(row.get("baseline_tp1_outcome") or "") == "TP1_FIRST"]
    tp2plus = sum(int(row.get("highest_tp_hit") or 0) >= 2 for row in winners)
    tp3plus = sum(int(row.get("highest_tp_hit") or 0) >= 3 for row in winners)
    tp4plus = sum(int(row.get("highest_tp_hit") or 0) >= 4 for row in winners)
    tp6plus = sum(int(row.get("highest_tp_hit") or 0) >= 6 for row in winners)
    winner_replay_tp1_miss = sum(int(row.get("highest_tp_hit") or 0) < 1 for row in winners)
    post_tp1 = [
        float(row["post_tp1_next_bar_mfe_pct"])
        for row in winners
        if fnum(row.get("post_tp1_next_bar_mfe_pct")) is not None
    ]
    final_hits = [row for row in rows if int(row.get("highest_tp_hit") or 0) >= int(row.get("target_count") or 999)]
    final_excess = [
        float(row["final_target_excess_pct"])
        for row in final_hits
        if fnum(row.get("final_target_excess_pct")) is not None
    ]

    recommendation = "HOLD"
    if (
        ready_count >= 10
        and valid_count == ready_count
        and tp1_preserved == ready_count
        and p1_used == 0
        and frame_error_count == 0
        and len(winners) >= 5
    ):
        tp2_rate = tp2plus / len(winners) if winners else 0.0
        tp3_rate = tp3plus / len(winners) if winners else 0.0
        if tp2_rate >= 0.50 and tp3_rate >= 0.25:
            recommendation = "CONTINUE_P3_RUNNER_SHADOW"
        else:
            recommendation = "HOLD_TARGET_DEPTH_EVIDENCE_WEAK"

    return {
        "ready_generation_count": ready_count,
        "ladder_valid_count": valid_count,
        "canonical_tp1_preserved_count": tp1_preserved,
        "p1_field_usage_count": p1_used,
        "p1_field_present_but_ignored_count": p1_present,
        "runner_eligible_shadow_count": runner_eligible,
        "profile_counts": dict(profiles),
        "highest_tp_distribution": dict(depth),
        "replay_state_counts": dict(replay_states),
        "same_bar_target_stop_ambiguity_count": ambiguity,
        "baseline_tp1_winner_count": len(winners),
        "tp1_winner_tp2plus_count": tp2plus,
        "tp1_winner_tp3plus_count": tp3plus,
        "tp1_winner_tp4plus_count": tp4plus,
        "tp1_winner_tp6plus_count": tp6plus,
        "tp1_winner_replay_tp1_miss_count": winner_replay_tp1_miss,
        "tp1_winner_tp2plus_rate_pct": round(tp2plus / len(winners) * 100.0, 3) if winners else None,
        "tp1_winner_tp3plus_rate_pct": round(tp3plus / len(winners) * 100.0, 3) if winners else None,
        "median_post_tp1_next_bar_mfe_pct": round(statistics.median(post_tp1), 6) if post_tp1 else None,
        "final_target_reached_count": len(final_hits),
        "median_final_target_excess_pct": round(statistics.median(final_excess), 6) if final_excess else None,
        "frame_error_count": frame_error_count,
        "p2_recommendation": recommendation,
    }


def build_report(
    *,
    target: Path,
    r5_report: Mapping[str, Any],
    replay_horizon_hours: float,
    extension_cap_pct: float,
) -> dict[str, Any]:
    ready = ready_rows(r5_report)
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in ready:
        by_symbol[str(row.get("symbol") or "")].append(row)

    core = v6.v5.v4._load_core(target)
    runtime_root = str(target.resolve())
    if runtime_root not in sys.path:
        sys.path.append(runtime_root)
    from screener_v33.indicators import calc_atr  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore

    client = core["BinancePublicClient"]()
    rows: list[dict[str, Any]] = []
    frame_errors: list[dict[str, Any]] = []

    for symbol, symbol_rows in sorted(by_symbol.items()):
        times = [parse_ts(row.get("trigger_at")) for row in symbol_rows]
        times = [stamp for stamp in times if stamp is not None]
        if not times:
            continue
        fetch_start = min(times)
        fetch_end = max(times) + timedelta(hours=replay_horizon_hours)
        frames, errors = v6._fetch_frames(client, symbol, fetch_start, fetch_end)
        frame_errors.extend(errors)

        for generation in symbol_rows:
            trigger_at = parse_ts(generation.get("trigger_at"))
            entry = fnum(generation.get("entry_reference"))
            plan = dict(amap(generation.get("research_plan")))
            invalid = fnum(plan.get("invalid_below") or amap(generation.get("execution_support")).get("selected", {}).get("invalid_below"))
            tp1 = fnum(plan.get("tp1"))
            zone = alist(plan.get("entry_zone"))
            if trigger_at is None or entry is None or invalid is None or tp1 is None or len(zone) != 2:
                rows.append({
                    "symbol": symbol,
                    "generation_number": generation.get("generation_number"),
                    "baseline_tp1_outcome": _ordered_outcome(generation),
                    "ladder_valid": False,
                    "canonical_tp1_preserved": False,
                    "p1_fields_used": [],
                    "p1_fields_present_but_ignored": [],
                    "runner_eligible_shadow": False,
                    "profile": "INVALID_INPUT",
                    "target_count": 0,
                    "highest_tp_hit": 0,
                    "replay_state": "PLAN_INCOMPLETE",
                })
                continue

            point_frames = {
                tf: v6._closed(frame, trigger_at, tail=220 if tf in {"5m", "15m"} else 180)
                for tf, frame in frames.items()
            }
            snr = extract_support_resistance(point_frames, entry_reference=entry)
            atr_pct = _atr_pct(point_frames.get("15m"), entry=entry, calc_atr=calc_atr)
            target_record = {
                **generation,
                "canonical_ready": True,
                "status": "READY_SIGNAL",
                "entry_reference": entry,
                "invalid_below": invalid,
                "research_plan": plan,
                "targets": [{"price": tp1, "source": "CANONICAL_R5_TP1"}],
                "support_resistance": snr,
                "atr_15m_pct": atr_pct,
                "recent_impulse_phase": {"phase": "ACTIVE_CONTINUATION"},
                "structure_valid": bool(generation.get("structure_valid", True)),
                "trigger_valid": bool(generation.get("trigger_valid", True)),
            }
            # Explicitly strip any accidental P1 telemetry from a future input
            # schema.  The engine also records ignored fields defensively.
            for field in FORBIDDEN_P1_FIELDS:
                target_record.pop(field, None)
            ladder = build_adaptive_target_ladder_v2(
                target_record,
                extension_cap_pct=extension_cap_pct,
            )
            targets = [dict(item) for item in alist(ladder.get("targets")) if isinstance(item, Mapping)]
            bars = _bars_between(
                frames.get("5m"),
                signal_at=trigger_at,
                end_at=trigger_at + timedelta(hours=replay_horizon_hours),
            )
            replay = replay_as_dict(replay_target_ladder_v2(
                bars,
                signal_at=trigger_at,
                entry_reference=entry,
                entry_zone=zone,
                stop=invalid,
                targets=targets,
            ))
            runner = amap(ladder.get("runner"))
            rows.append({
                "symbol": symbol,
                "generation_number": generation.get("generation_number"),
                "trigger_at": generation.get("trigger_at"),
                "entry_reference": entry,
                "invalid_below": invalid,
                "canonical_tp1": tp1,
                "baseline_tp1_outcome": _ordered_outcome(generation),
                "ladder_valid": bool(ladder.get("valid")),
                "canonical_tp1_preserved": bool(ladder.get("canonical_tp1_preserved")),
                "profile": amap(ladder.get("target_profile")).get("profile"),
                "open_room_unbounded": bool(ladder.get("open_room_unbounded")),
                "atr_15m_pct": ladder.get("atr_15m_pct"),
                "target_count": ladder.get("target_count"),
                "targets": targets,
                "runner_eligible_shadow": bool(runner.get("eligible_shadow")),
                "runner_reasons": runner.get("reasons") or [],
                "p1_fields_used": ladder.get("p1_fields_used") or [],
                "p1_fields_present_but_ignored": ladder.get("p1_fields_present_but_ignored") or [],
                "replay_state": replay.get("state"),
                "highest_tp_hit": replay.get("highest_tp_hit"),
                "same_bar_target_stop_ambiguity_count": replay.get("same_bar_target_stop_ambiguity_count"),
                "fill_bar_evidence_excluded": replay.get("fill_bar_evidence_excluded"),
                "mfe_pct": replay.get("mfe_pct"),
                "mae_pct": replay.get("mae_pct"),
                "post_tp1_next_bar_mfe_pct": replay.get("post_tp1_next_bar_mfe_pct"),
                "final_target_excess_pct": replay.get("final_target_excess_pct"),
            })
            point_frames.clear()
        frames.clear()
        try:
            v6.v5._clear_client_kline_cache(client)
        except Exception:
            pass

    summary = summarize_rows(rows, frame_error_count=len(frame_errors))
    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "code_source": "GIT_CHECKOUT",
        "methodology": "CANONICAL_READY_POINT_IN_TIME_TARGET_BUILD_CONSERVATIVE_FORWARD_5M_REPLAY",
        "parameters": {
            "replay_horizon_hours": replay_horizon_hours,
            "extension_cap_pct": extension_cap_pct,
            "fill_bar_target_evidence_excluded": True,
            "same_bar_target_stop_order_invented": False,
            "p1_ranking_used": False,
        },
        "summary": summary,
        "rows": rows,
        "frame_errors": frame_errors,
        "safety": {
            "execution_effect": "NONE",
            "canonical_tp1_mutated": False,
            "canonical_ready_mutated": False,
            "p1_ranking_used": False,
            "risk_policy_changed": False,
            "room_policy_changed": False,
            "trigger_policy_changed": False,
            "smc_policy_changed": False,
            "chase_policy_changed": False,
            "executor_changed": False,
            "runtime_state_touched": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("V4_CODE_SOURCE=GIT_CHECKOUT")
    print("METHODOLOGY=CANONICAL_READY_POINT_IN_TIME_TARGET_BUILD_CONSERVATIVE_FORWARD_5M_REPLAY")
    for key in (
        "ready_generation_count",
        "ladder_valid_count",
        "canonical_tp1_preserved_count",
        "p1_field_usage_count",
        "p1_field_present_but_ignored_count",
        "runner_eligible_shadow_count",
        "baseline_tp1_winner_count",
        "tp1_winner_tp2plus_count",
        "tp1_winner_tp3plus_count",
        "tp1_winner_tp4plus_count",
        "tp1_winner_tp6plus_count",
        "tp1_winner_replay_tp1_miss_count",
        "tp1_winner_tp2plus_rate_pct",
        "tp1_winner_tp3plus_rate_pct",
        "median_post_tp1_next_bar_mfe_pct",
        "final_target_reached_count",
        "median_final_target_excess_pct",
        "same_bar_target_stop_ambiguity_count",
        "frame_error_count",
        "p2_recommendation",
    ):
        print(f"{key.upper()}={summary.get(key)}")
    print("PROFILE_COUNTS=" + json.dumps(amap(summary.get("profile_counts")), sort_keys=True))
    print("HIGHEST_TP_DISTRIBUTION=" + json.dumps(amap(summary.get("highest_tp_distribution")), sort_keys=True))
    print("REPLAY_STATE_COUNTS=" + json.dumps(amap(summary.get("replay_state_counts")), sort_keys=True))
    for row in alist(report.get("rows")):
        print("P2_READY=" + json.dumps(row, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 P2 adaptive target runner audit")
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--r5-report", type=Path, required=True)
    parser.add_argument("--replay-horizon-hours", type=float, default=168.0)
    parser.add_argument("--extension-cap-pct", type=float, default=150.0)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    r5_report = load_r5(args.r5_report.resolve())
    report = build_report(
        target=args.target.resolve(),
        r5_report=r5_report,
        replay_horizon_hours=max(24.0, min(168.0, args.replay_horizon_hours)),
        extension_cap_pct=max(20.0, min(300.0, args.extension_cap_pct)),
    )
    summary = amap(report.get("summary"))
    if int(summary.get("canonical_tp1_preserved_count") or 0) != int(summary.get("ready_generation_count") or 0):
        raise RuntimeError("CANONICAL_TP1_PRESERVATION_FAILED")
    if int(summary.get("p1_field_usage_count") or 0) != 0:
        raise RuntimeError("P1_RANKING_LEAKED_INTO_TARGET_ENGINE")
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
