#!/usr/bin/env python3
from __future__ import annotations

"""Full 12-symbol high-mover cohort replay for continuation re-arm V6 R4.

R4 expands the denominator beyond persisted V5 trigger contexts. It consumes a
persisted V1 macro-episode report and selects the earliest macro episode for
each requested positive-control symbol. Replay starts from the best available
promotion anchor in this order: first ARMED, first WATCH, first discovered,
checkpoint start.

To keep cross-symbol geometry comparable, R4 normalizes every replay to the
existing MAIN/PRE_PUMP_STRUCTURE_ARMED risk/TP/chase policy. This is a research
normalization, not a claim that every historical symbol actually belonged to
that production mode at the anchor timestamp.

No core READY, risk, room, SMC, chase, RR, lifecycle, Telegram, or executor
policy is modified.
"""

import argparse
import gc
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping, Optional

MODEL = "SPOT_CONTINUATION_REARM_FULL_HIGH_MOVER_COHORT_V6_R4"
SCHEMA_VERSION = "1.0.0"
NORMALIZED_MODE = "PRE_PUMP_STRUCTURE_ARMED"
NORMALIZED_SOURCE = "MAIN"
DEFAULT_CONTROLS = (
    "DODOUSDT", "ZBTUSDT", "VICUSDT", "HMSTRUSDT", "POWRUSDT", "PYRUSDT",
    "TUTUSDT", "NOMUSDT", "BICOUSDT", "SYNUSDT", "HEIUSDT", "HFTUSDT",
)


def _load(filename: str, module_name: str):
    path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{filename}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


r2 = _load("spot_continuation_rearm_research_v6_r2.py", "spot_continuation_rearm_v6_r2_dep_r4")
r3 = _load("spot_continuation_rearm_research_v6_r3.py", "spot_continuation_rearm_v6_r3_dep_r4")
v6 = r2.v6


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
    if not value:
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def choose_anchor(macro: Mapping[str, Any]) -> tuple[Optional[datetime], str]:
    for key, label in (
        ("first_armed_at", "FIRST_ARMED"),
        ("first_watch_at", "FIRST_WATCH"),
        ("first_discovered_at", "FIRST_DISCOVERED"),
        ("checkpoint_start", "CHECKPOINT_START"),
    ):
        stamp = parse_ts(macro.get(key))
        if stamp is not None:
            return stamp, label
    return None, "UNAVAILABLE"


def latest_v1_report(target: Path, explicit: str = "") -> Path:
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            path = (target / path).resolve()
        if not path.is_file():
            raise RuntimeError(f"V1_REPORT_NOT_FOUND:{path}")
        return path
    root = target / "research" / "continuation_rearm_v1"
    candidates = sorted(root.glob("report_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise RuntimeError(f"V1_REPORT_NOT_FOUND:{root}")
    return candidates[0]


def load_v1_report(path: Path) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError("V1_REPORT_INVALID_ROOT")
    if "V1" not in str(payload.get("model") or ""):
        raise RuntimeError(f"V1_REPORT_MODEL_MISMATCH:{payload.get('model')}")
    return payload


def select_control_macros(report: Mapping[str, Any], symbols: set[str]) -> tuple[list[dict[str, Any]], list[str]]:
    episodes = [
        dict(row)
        for row in alist(amap(report.get("macro_episode")).get("episodes"))
        if isinstance(row, Mapping)
    ]
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in episodes:
        symbol = str(row.get("symbol") or "").upper()
        if symbol in symbols:
            by_symbol[symbol].append(row)
    selected: list[dict[str, Any]] = []
    missing: list[str] = []
    for symbol in sorted(symbols):
        rows = by_symbol.get(symbol, [])
        rows.sort(key=lambda row: choose_anchor(row)[0] or datetime.max.replace(tzinfo=UTC))
        if not rows:
            missing.append(symbol)
            continue
        selected.append(rows[0])
    return selected, missing


def evaluate_generation(
    *,
    baseline: Mapping[str, Any],
    generation: Mapping[str, Any],
    full_frames: Mapping[str, Any],
    client: Any,
    config: Mapping[str, Any],
    calc_atr: Any,
    calc_ema_stack: Any,
    detect_hhll: Any,
    extract_smc_confluence: Any,
    extract_support_resistance: Any,
    replay_horizon_hours: float,
) -> dict[str, Any]:
    gen = dict(generation)
    gen_at = parse_ts(gen.get("trigger_at"))
    entry = fnum(gen.get("entry_reference"))
    if gen_at is None or entry is None:
        return {**gen, "strategy_ready_executable_shadow": False, "evaluation_error": "TRIGGER_CONTEXT_MISSING"}

    frames = {
        tf: v6._closed(frame, gen_at, tail=220 if tf in {"5m", "15m"} else 180)
        for tf, frame in full_frames.items()
    }
    snr = extract_support_resistance(frames, entry_reference=entry)

    # SPOT_V4_TARGET_INTELLIGENCE_V2_1_NAMESPACED_POINT_IN_TIME_FEATURES_V6_1
    #
    # IMPORTANT:
    #   Legacy support_resistance below remains unchanged because it is
    #   already consumed by canonical room/risk semantics and V5.1 target
    #   enrichment. Full point-in-time features are stored only under the
    #   Target Intelligence V2 namespace.
    #
    # No second market fetch: reuse the exact same closed 15m frame.
    target_intelligence_atr_15m = v6.v5._atr_value(
        frames.get("15m"),
        calc_atr,
    )

    target_intelligence_atr_15m_pct = (
        max(
            0.0,
            float(target_intelligence_atr_15m)
            / float(entry)
            * 100.0,
        )
        if target_intelligence_atr_15m is not None
        and float(target_intelligence_atr_15m) > 0.0
        and float(entry) > 0.0
        else 0.0
    )
    smc_record = v6._record_for_smc(frames, calc_ema_stack, detect_hhll)
    smc = extract_smc_confluence(smc_record, frames.get("5m"), frames.get("15m"))
    candidates = v6.build_execution_support_candidates(
        frames=frames,
        snr=snr,
        entry=entry,
        mode=NORMALIZED_MODE,
        config=config,
        calc_atr=calc_atr,
    )
    choice = v6.select_execution_support(
        candidates,
        mode=NORMALIZED_MODE,
        source_lane=NORMALIZED_SOURCE,
        config=config,
    )
    selected = amap(choice.get("selected"))
    plan = None
    if selected:
        plan = v6.v5.v4.v3.build_research_plan(
            entry=entry,
            invalid=fnum(selected.get("invalid_below")),
            mode=NORMALIZED_MODE,
            source=NORMALIZED_SOURCE,
            config=config,
            local_reference=fnum(gen.get("breakout_level")),
            local_max_chase_pct=fnum(gen.get("local_chase_limit_pct")),
            room_state=v6._room_state(snr),
            support_mature=bool(selected.get("maturity_pass", False)),
            smc_direction_pass=bool(amap(smc.get("ready_direction_gate")).get("passed", False)),
            market_guard_pass=True,
            market_freshness_pass=True,
        )
        plan = dict(plan)

    ready = bool(gen.get("trigger_valid")) and bool(plan and plan.get("state") == "COUNTERFACTUAL_READY")
    ordered = None
    if ready and plan:
        try:
            ordered = v6.v5.v4.v3.ordered_replay(
                client=client,
                symbol=str(baseline.get("symbol") or ""),
                signal_at=gen_at,
                plan=plan,
                horizon_hours=replay_horizon_hours,
            )
        except Exception as exc:
            ordered = {"state": "REPLAY_UNAVAILABLE", "reason": f"{type(exc).__name__}:{exc}"}

    result = {
        **gen,
        "normalized_mode": NORMALIZED_MODE,
        "normalized_source_lane": NORMALIZED_SOURCE,
        "support_resistance": {
            "room_state": v6._room_state(snr),
            "room_gate_pass": snr.get("room_gate_pass"),
            "nearest_resistance_room_pct": snr.get("nearest_resistance_room_pct"),
            "minimum_room_pct": snr.get("minimum_room_pct"),
            "support_maturity_gate_pass": snr.get("support_maturity_gate_pass"),
        },
        "target_intelligence_v2_features": {
            "schema_version": "1.0.0",
            "model": (
                "SPOT_V4_TARGET_INTELLIGENCE_V2_1_"
                "POINT_IN_TIME_FEATURES_V6_1"
            ),
            "execution_effect": "NONE",
            "observed_at": gen_at.isoformat(),
            "source": (
                "CLOSED_CANDLES_LE_ACCEPTED_GENERATION_AT"
            ),
            "atr_15m": (
                round(
                    float(
                        target_intelligence_atr_15m
                    ),
                    10,
                )
                if target_intelligence_atr_15m is not None
                and float(
                    target_intelligence_atr_15m
                ) > 0.0
                else None
            ),
            "atr_15m_pct": round(
                float(
                    target_intelligence_atr_15m_pct
                ),
                6,
            ),
            "support_resistance": dict(snr),
        },
        "smc": {
            "production_confluence": smc.get("production_confluence"),
            "structure_score": smc.get("structure_score"),
            "execution_readiness_score": smc.get("execution_readiness_score"),
            "ready_direction_gate": smc.get("ready_direction_gate"),
            "positives": smc.get("positives"),
            "warnings": smc.get("warnings"),
            # Additive point-in-time observability. These channels are already
            # computed for the decision and are not read by qualification.
            "internal_execution": dict(amap(smc.get("internal_execution"))),
            "setup_structure": dict(amap(smc.get("setup_structure"))),
        },
        "execution_support": choice,
        "research_plan": plan,
        "structural_ready": bool(gen.get("structure_valid")),
        "strategy_ready_executable_shadow": ready,
        "ordered_tp1_replay": ordered,
        "full_live_book_executability_exact": False,
    }
    frames.clear()
    return result


def summarize_ready(rows: list[dict[str, Any]]) -> dict[str, Any]:
    features: list[dict[str, Any]] = []
    for lineage in rows:
        symbol = str(lineage.get("symbol") or "")
        lineage_id = str(lineage.get("rearm_lineage_id") or "")
        for generation in alist(lineage.get("generations")):
            if not isinstance(generation, Mapping) or not bool(generation.get("strategy_ready_executable_shadow")):
                continue
            feature = r3.generation_features(symbol, lineage_id, generation)
            feature["rule_flags"] = r3.rule_flags(feature)
            features.append(feature)
    rules = sorted({name for row in features for name in amap(row.get("rule_flags")).keys()})
    canonical = Counter(str(row.get("canonical_outcome") or "NO_REPLAY") for row in features)
    milestone = Counter(str(row.get("milestone_outcome") or "NO_REPLAY") for row in features)
    tp1 = canonical.get("TP1_FIRST", 0)
    stop = canonical.get("STOP_FIRST", 0)
    resolved = tp1 + stop
    return {
        "ready_generation_count": len(features),
        "ready_symbol_count": len({str(row.get("symbol")) for row in features}),
        "resolved_tp1_stop_count": resolved,
        "tp1_first_count": tp1,
        "stop_first_count": stop,
        "canonical_tp1_rate_pct": round(tp1 / resolved * 100.0, 3) if resolved else None,
        "canonical_outcomes": dict(canonical),
        "milestone_outcomes": dict(milestone),
        "rule_sweep": {rule: r3.summarize_rule(features, rule) for rule in rules},
        "features": features,
    }


def build_report(
    target: Path,
    symbols: set[str],
    replay_horizon_hours: float,
    generation_comparison_cap: int,
    v1_report_path: str = "",
) -> dict[str, Any]:
    v1_path = latest_v1_report(target, v1_report_path)
    v1_report = load_v1_report(v1_path)
    macros, missing = select_control_macros(v1_report, symbols)
    del v1_report
    gc.collect()

    core = v6.v5.v4._load_core(target)
    root = str(target.resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore

    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    rows: list[dict[str, Any]] = []
    frame_errors: list[dict[str, Any]] = []

    for macro in macros:
        symbol = str(macro.get("symbol") or "")
        anchor_at, anchor_source = choose_anchor(macro)
        if not symbol or anchor_at is None:
            rows.append({"symbol": symbol, "macro_episode_id": macro.get("macro_episode_id"), "error": "ANCHOR_UNAVAILABLE"})
            continue
        end_at = anchor_at + timedelta(hours=replay_horizon_hours)
        full_frames, errors = v6._fetch_frames(client, symbol, anchor_at, end_at)
        frame_errors.extend(errors)
        generations = r2.detect_generation_triggers_full_horizon(
            full_frames.get("5m"),
            full_frames.get("15m"),
            start_at=anchor_at,
            config=config,
            max_generations=generation_comparison_cap,
        )
        lineage_id = v6.stable_id("R4-LINEAGE", symbol, macro.get("macro_episode_id"), anchor_at.isoformat())
        evaluated: list[dict[str, Any]] = []
        for number, generation in enumerate(generations, start=1):
            row = evaluate_generation(
                baseline={"symbol": symbol},
                generation={**generation, "generation_number": number},
                full_frames=full_frames,
                client=client,
                config=config,
                calc_atr=calc_atr,
                calc_ema_stack=calc_ema_stack,
                detect_hhll=detect_hhll,
                extract_smc_confluence=extract_smc_confluence,
                extract_support_resistance=extract_support_resistance,
                replay_horizon_hours=replay_horizon_hours,
            )
            row["rearm_lineage_id"] = lineage_id
            row["rearm_generation_id"] = v6.stable_id("R4-GEN", lineage_id, number, row.get("trigger_at"), row.get("breakout_level"))
            evaluated.append(row)
            v6.v5._clear_client_kline_cache(client)
            gc.collect()
        rows.append({
            "symbol": symbol,
            "macro_episode_id": macro.get("macro_episode_id"),
            "rearm_lineage_id": lineage_id,
            "anchor_at": anchor_at.isoformat(),
            "anchor_source": anchor_source,
            "origin_price": macro.get("origin_price"),
            "origin_change_24h_pct": macro.get("origin_change_24h_pct"),
            "generation_count": len(evaluated),
            "legacy_comparison_cap_would_truncate": len(evaluated) > generation_comparison_cap,
            "generations": evaluated,
        })
        full_frames.clear()
        v6.v5._clear_client_kline_cache(client)
        gc.collect()

    cohort = summarize_ready(rows)
    symbol_summaries: dict[str, Any] = {}
    for symbol in sorted(symbols):
        lineage = next((row for row in rows if row.get("symbol") == symbol), None)
        feats = [row for row in alist(cohort.get("features")) if isinstance(row, Mapping) and row.get("symbol") == symbol]
        canonical = Counter(str(row.get("canonical_outcome") or "NO_REPLAY") for row in feats)
        symbol_summaries[symbol] = {
            "available": lineage is not None and not lineage.get("error"),
            "anchor_at": lineage.get("anchor_at") if lineage else None,
            "anchor_source": lineage.get("anchor_source") if lineage else None,
            "generation_count": lineage.get("generation_count", 0) if lineage else 0,
            "ready_generation_count": len(feats),
            "canonical_outcomes": dict(canonical),
        }

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "target": str(target),
        "symbols_requested": sorted(symbols),
        "input_summary": {
            "v1_persisted_report": str(v1_path),
            "v1_recomputed": False,
            "requested_symbol_count": len(symbols),
            "macro_symbol_count": len(macros),
            "missing_symbols": missing,
            "complete_requested_symbol_coverage": len(missing) == 0 and len(macros) == len(symbols),
            "anchor_policy": "FIRST_ARMED_THEN_FIRST_WATCH_THEN_FIRST_DISCOVERED_THEN_CHECKPOINT",
            "normalized_mode": NORMALIZED_MODE,
            "normalized_source_lane": NORMALIZED_SOURCE,
        },
        "parameters": {
            "replay_horizon_hours": replay_horizon_hours,
            "generation_comparison_cap": generation_comparison_cap,
            "full_horizon_generation_scan": True,
        },
        "cohort": cohort,
        "symbol_summary": symbol_summaries,
        "rows": rows,
        "frame_errors": frame_errors,
        "safety": {
            "research_only": True,
            "core_strategy_changed": False,
            "core_thresholds_changed": False,
            "risk_caps_changed": False,
            "room_threshold_changed": False,
            "smc_threshold_changed": False,
            "chase_threshold_changed": False,
            "rr_threshold_changed": False,
            "ready_creation_changed": False,
            "executor_changed": False,
            "production_state_touched": False,
            "production_generation_cap_changed": False,
            "historical_book_spread_reconstructed": False,
            "full_live_book_executability_exact": False,
            "normalization_caveat": "All controls are evaluated under MAIN/PRE_PUMP_STRUCTURE_ARMED geometry for cross-symbol research comparability; this is not exact historical mode reconstruction.",
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    inp = amap(report.get("input_summary")); cohort = amap(report.get("cohort"))
    print("SPOT_CONTINUATION_REARM_FULL_HIGH_MOVER_COHORT_V6_R4")
    print("READ_ONLY=TRUE")
    print(f"REQUESTED_SYMBOL_COUNT={inp.get('requested_symbol_count', 0)}")
    print(f"MACRO_SYMBOL_COUNT={inp.get('macro_symbol_count', 0)}")
    print(f"COMPLETE_REQUESTED_SYMBOL_COVERAGE={str(bool(inp.get('complete_requested_symbol_coverage', False))).upper()}")
    print("MISSING_SYMBOLS=" + ",".join(str(x) for x in alist(inp.get("missing_symbols"))))
    print(f"NORMALIZED_MODE={inp.get('normalized_mode')}")
    print(f"READY_GENERATION_COUNT={cohort.get('ready_generation_count', 0)}")
    print(f"READY_SYMBOL_COUNT={cohort.get('ready_symbol_count', 0)}")
    print(f"RESOLVED_TP1_STOP_COUNT={cohort.get('resolved_tp1_stop_count', 0)}")
    print(f"TP1_FIRST_COUNT={cohort.get('tp1_first_count', 0)}")
    print(f"STOP_FIRST_COUNT={cohort.get('stop_first_count', 0)}")
    print(f"CANONICAL_TP1_RATE_PCT={cohort.get('canonical_tp1_rate_pct')}")
    print("CANONICAL_OUTCOMES=" + json.dumps(amap(cohort.get("canonical_outcomes")), sort_keys=True))
    print("MILESTONE_OUTCOMES=" + json.dumps(amap(cohort.get("milestone_outcomes")), sort_keys=True))
    for rule, summary in amap(cohort.get("rule_sweep")).items():
        print(f"RULE={rule} SUMMARY=" + json.dumps(summary, sort_keys=True))
    for symbol, summary in amap(report.get("symbol_summary")).items():
        print("SYMBOL_SUMMARY=" + json.dumps({"symbol": symbol, **dict(amap(summary))}, sort_keys=True))
    print(f"FRAME_ERROR_COUNT={len(alist(report.get('frame_errors')))}")
    print("PRODUCTION_GATE_CHANGE=NO")


def parse_symbols(raw: str) -> set[str]:
    if not raw.strip():
        return set(DEFAULT_CONTROLS)
    return {item.strip().upper() for item in raw.split(",") if item.strip()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Research-only full high-mover continuation re-arm cohort V6 R4")
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--symbols", default=",".join(DEFAULT_CONTROLS))
    parser.add_argument("--replay-horizon-hours", type=float, default=96.0)
    parser.add_argument("--generation-comparison-cap", type=int, default=12)
    parser.add_argument("--v1-report", default="")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()
    target = Path(args.target).resolve()
    if not target.is_dir():
        print(json.dumps({"error": "TARGET_NOT_FOUND", "target": str(target)}, indent=2))
        return 2
    report = build_report(
        target,
        parse_symbols(args.symbols),
        max(1.0, args.replay_horizon_hours),
        max(1, args.generation_comparison_cap),
        args.v1_report,
    )
    if args.json_out:
        out = Path(args.json_out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
        print(f"FULL_REPORT={out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
