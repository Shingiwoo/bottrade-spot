#!/usr/bin/env python3
from __future__ import annotations

"""Research-only R5 gap completion for V6 R4 high-mover cohort.

R4 intentionally used only persisted V1 macro episodes. Four positive controls
(BICO/HEI/HFT/SYN in the observed run) had no V1 macro anchor, so the intended
12-symbol denominator was incomplete.

R5 does not rerun symbols already completed by R4. It consumes a persisted R4
report, discovers the earliest point-in-time shadow snapshot for only the
missing controls, replays those missing symbols with the exact same normalized
MAIN/PRE_PUMP_STRUCTURE_ARMED research geometry, and recomputes the combined
cohort statistics.

Fallback anchors are explicitly lower-confidence than V1 macro anchors. A
complete 12/12 symbol set therefore does not imply homogeneous anchor quality.
No core strategy, READY, risk, room, SMC, chase, RR, lifecycle, Telegram,
executor, or production generation cap is changed.
"""

import argparse
import gc
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping, Optional

MODEL = "SPOT_CONTINUATION_REARM_HIGH_MOVER_GAP_COMPLETION_V6_R5"
SCHEMA_VERSION = "1.0.0"
FALLBACK_ANCHOR_SOURCE = "EARLIEST_SHADOW_SNAPSHOT"


def _load(filename: str, module_name: str):
    path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{filename}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


r4 = _load(
    "spot_continuation_rearm_research_v6_r4.py",
    "spot_continuation_rearm_v6_r4_dep_r5",
)
v1 = _load(
    "spot_continuation_rearm_research_v1.py",
    "spot_continuation_rearm_v1_dep_r5",
)


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def parse_ts(value: Any) -> Optional[datetime]:
    return r4.parse_ts(value)


def latest_r4_report(target: Path, explicit: str = "") -> Path:
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            path = (target / path).resolve()
        if not path.is_file():
            raise RuntimeError(f"R4_REPORT_NOT_FOUND:{path}")
        return path
    root = target / "research" / "continuation_rearm_v6_r4"
    candidates = sorted(
        root.glob("report_*.json"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise RuntimeError(f"R4_REPORT_NOT_FOUND:{root}")
    return candidates[0]


def load_r4_report(path: Path) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError("R4_REPORT_INVALID_ROOT")
    if "V6_R4" not in str(payload.get("model") or ""):
        raise RuntimeError(f"R4_REPORT_MODEL_MISMATCH:{payload.get('model')}")
    return payload


def select_earliest_shadow_anchors(
    snapshots: list[Mapping[str, Any]],
    symbols: set[str],
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for raw in snapshots:
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper()
        if symbol in symbols and parse_ts(row.get("snapshot_as_of")) is not None:
            grouped[symbol].append(row)

    anchors: dict[str, dict[str, Any]] = {}
    unresolved: list[str] = []
    for symbol in sorted(symbols):
        rows = grouped.get(symbol, [])
        rows.sort(
            key=lambda row: parse_ts(row.get("snapshot_as_of"))
            or datetime.max.replace(tzinfo=UTC)
        )
        if not rows:
            unresolved.append(symbol)
            continue
        first = rows[0]
        at = parse_ts(first.get("snapshot_as_of"))
        if at is None:
            unresolved.append(symbol)
            continue
        anchors[symbol] = {
            "symbol": symbol,
            "anchor_at": at.isoformat(),
            "anchor_source": FALLBACK_ANCHOR_SOURCE,
            "snapshot_source": first.get("source"),
            "snapshot_status": first.get("status"),
            "snapshot_mode": first.get("mode"),
            "snapshot_price": first.get("price"),
            "snapshot_change_24h_pct": first.get("change_24h_pct"),
            "snapshot_run_dir": first.get("run_dir"),
            "anchor_quality": "FALLBACK_POINT_IN_TIME_SHADOW_OBSERVATION",
        }
    return anchors, unresolved


def discover_shadow_fallback_anchors(
    target: Path,
    symbols: set[str],
) -> tuple[dict[str, dict[str, Any]], list[str], int]:
    if not symbols:
        return {}, [], 0
    shadow = target / "shadow_acceptance_v3335"
    snapshots = v1.read_run_snapshots(shadow, symbols, None)
    anchors, unresolved = select_earliest_shadow_anchors(snapshots, symbols)
    return anchors, unresolved, len(snapshots)


def merge_rows(
    base_rows: list[Mapping[str, Any]],
    fallback_rows: list[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    for raw in [*base_rows, *fallback_rows]:
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper()
        if not symbol:
            continue
        if symbol not in merged:
            order.append(symbol)
        # Fallback rows replace an unavailable/absent base row for the same symbol.
        if symbol not in merged or row.get("anchor_source") == FALLBACK_ANCHOR_SOURCE:
            merged[symbol] = row
    return [merged[symbol] for symbol in order]


def replay_fallback_symbols(
    *,
    target: Path,
    anchors: Mapping[str, Mapping[str, Any]],
    replay_horizon_hours: float,
    generation_comparison_cap: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if not anchors:
        return [], []

    core = r4.v6.v5.v4._load_core(target)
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

    for symbol in sorted(anchors):
        anchor = dict(anchors[symbol])
        anchor_at = parse_ts(anchor.get("anchor_at"))
        if anchor_at is None:
            rows.append({"symbol": symbol, **anchor, "error": "FALLBACK_ANCHOR_INVALID"})
            continue

        end_at = anchor_at + timedelta(hours=replay_horizon_hours)
        full_frames, errors = r4.v6._fetch_frames(client, symbol, anchor_at, end_at)
        frame_errors.extend(errors)
        generations = r4.r2.detect_generation_triggers_full_horizon(
            full_frames.get("5m"),
            full_frames.get("15m"),
            start_at=anchor_at,
            config=config,
            max_generations=generation_comparison_cap,
        )
        lineage_id = r4.v6.stable_id(
            "R5-FALLBACK-LINEAGE",
            symbol,
            anchor_at.isoformat(),
            anchor.get("snapshot_run_dir"),
        )
        evaluated: list[dict[str, Any]] = []
        for number, generation in enumerate(generations, start=1):
            row = r4.evaluate_generation(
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
            row["rearm_generation_id"] = r4.v6.stable_id(
                "R5-FALLBACK-GEN",
                lineage_id,
                number,
                row.get("trigger_at"),
                row.get("breakout_level"),
            )
            evaluated.append(row)
            r4.v6.v5._clear_client_kline_cache(client)
            gc.collect()

        rows.append({
            "symbol": symbol,
            "macro_episode_id": None,
            "rearm_lineage_id": lineage_id,
            **anchor,
            "generation_count": len(evaluated),
            "legacy_comparison_cap_would_truncate": (
                len(evaluated) > generation_comparison_cap
            ),
            "generations": evaluated,
        })
        full_frames.clear()
        r4.v6.v5._clear_client_kline_cache(client)
        gc.collect()

    return rows, frame_errors


def build_symbol_summary(
    symbols: set[str],
    rows: list[Mapping[str, Any]],
    cohort: Mapping[str, Any],
) -> dict[str, Any]:
    features = [row for row in alist(cohort.get("features")) if isinstance(row, Mapping)]
    summaries: dict[str, Any] = {}
    for symbol in sorted(symbols):
        lineage = next((row for row in rows if str(row.get("symbol")) == symbol), None)
        symbol_features = [row for row in features if str(row.get("symbol")) == symbol]
        canonical = Counter(
            str(row.get("canonical_outcome") or "NO_REPLAY")
            for row in symbol_features
        )
        source = lineage.get("anchor_source") if lineage else None
        summaries[symbol] = {
            "available": lineage is not None and not lineage.get("error"),
            "anchor_at": lineage.get("anchor_at") if lineage else None,
            "anchor_source": source,
            "anchor_quality": (
                lineage.get("anchor_quality")
                if lineage and lineage.get("anchor_quality")
                else "V1_MACRO_PROMOTION_ANCHOR" if lineage else None
            ),
            "generation_count": lineage.get("generation_count", 0) if lineage else 0,
            "ready_generation_count": len(symbol_features),
            "canonical_outcomes": dict(canonical),
        }
    return summaries


def build_report(
    *,
    target: Path,
    r4_report_path: str,
    replay_horizon_hours: float,
    generation_comparison_cap: int,
) -> dict[str, Any]:
    r4_path = latest_r4_report(target, r4_report_path)
    base = load_r4_report(r4_path)
    requested = {
        str(symbol).upper()
        for symbol in alist(base.get("symbols_requested"))
        if str(symbol).strip()
    }
    if not requested:
        requested = set(r4.DEFAULT_CONTROLS)

    base_input = amap(base.get("input_summary"))
    missing = {
        str(symbol).upper()
        for symbol in alist(base_input.get("missing_symbols"))
        if str(symbol).strip()
    }
    if not missing:
        missing = {
            symbol
            for symbol in requested
            if not bool(amap(amap(base.get("symbol_summary")).get(symbol)).get("available", False))
        }

    anchors, unresolved_anchor_symbols, snapshot_count = discover_shadow_fallback_anchors(
        target,
        missing,
    )
    fallback_rows, fallback_errors = replay_fallback_symbols(
        target=target,
        anchors=anchors,
        replay_horizon_hours=replay_horizon_hours,
        generation_comparison_cap=generation_comparison_cap,
    )

    base_rows = [dict(row) for row in alist(base.get("rows")) if isinstance(row, Mapping)]
    combined_rows = merge_rows(base_rows, fallback_rows)
    cohort = r4.summarize_ready(combined_rows)
    symbol_summary = build_symbol_summary(requested, combined_rows, cohort)
    unavailable = sorted(
        symbol
        for symbol in requested
        if not bool(amap(symbol_summary.get(symbol)).get("available", False))
    )
    anchor_counts = Counter(
        str(amap(symbol_summary.get(symbol)).get("anchor_source") or "UNAVAILABLE")
        for symbol in requested
    )

    base_errors = [dict(row) for row in alist(base.get("frame_errors")) if isinstance(row, Mapping)]
    frame_errors = [*base_errors, *fallback_errors]

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "target": str(target),
        "symbols_requested": sorted(requested),
        "input_summary": {
            "r4_persisted_report": str(r4_path),
            "r4_recomputed": False,
            "r4_original_missing_symbols": sorted(missing),
            "shadow_snapshot_count_for_missing_symbols": snapshot_count,
            "fallback_anchor_symbol_count": len(anchors),
            "fallback_anchor_unresolved_symbols": sorted(unresolved_anchor_symbols),
            "combined_available_symbol_count": len(requested) - len(unavailable),
            "combined_missing_symbols": unavailable,
            "complete_requested_symbol_coverage": len(unavailable) == 0,
            "anchor_source_counts": dict(anchor_counts),
            "mixed_anchor_provenance": len({key for key, value in anchor_counts.items() if value}) > 1,
            "normalized_mode": r4.NORMALIZED_MODE,
            "normalized_source_lane": r4.NORMALIZED_SOURCE,
            "memory_policy": "PERSISTED_R4_PLUS_MISSING_SYMBOL_REPLAY_ONLY",
        },
        "parameters": {
            "replay_horizon_hours": replay_horizon_hours,
            "generation_comparison_cap": generation_comparison_cap,
            "full_horizon_generation_scan": True,
        },
        "cohort": cohort,
        "symbol_summary": symbol_summary,
        "rows": combined_rows,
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
            "r4_existing_symbols_recomputed": False,
            "fallback_anchor_policy": FALLBACK_ANCHOR_SOURCE,
            "fallback_anchor_quality_caveat": (
                "Earliest shadow snapshot is point-in-time evidence but may be later than the true high-mover macro origin; mixed anchor provenance must remain explicit."
            ),
            "normalization_caveat": (
                "All controls remain evaluated under MAIN/PRE_PUMP_STRUCTURE_ARMED geometry for cross-symbol research comparability; this is not exact historical mode reconstruction."
            ),
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    inp = amap(report.get("input_summary"))
    cohort = amap(report.get("cohort"))
    print("SPOT_CONTINUATION_REARM_HIGH_MOVER_GAP_COMPLETION_V6_R5")
    print("READ_ONLY=TRUE")
    print(f"REQUESTED_SYMBOL_COUNT={len(alist(report.get('symbols_requested')))}")
    print("R4_ORIGINAL_MISSING_SYMBOLS=" + ",".join(str(x) for x in alist(inp.get("r4_original_missing_symbols"))))
    print(f"SHADOW_SNAPSHOT_COUNT_FOR_MISSING={inp.get('shadow_snapshot_count_for_missing_symbols', 0)}")
    print(f"FALLBACK_ANCHOR_SYMBOL_COUNT={inp.get('fallback_anchor_symbol_count', 0)}")
    print("FALLBACK_ANCHOR_UNRESOLVED=" + ",".join(str(x) for x in alist(inp.get("fallback_anchor_unresolved_symbols"))))
    print(f"COMBINED_AVAILABLE_SYMBOL_COUNT={inp.get('combined_available_symbol_count', 0)}")
    print(f"COMPLETE_REQUESTED_SYMBOL_COVERAGE={str(bool(inp.get('complete_requested_symbol_coverage', False))).upper()}")
    print("COMBINED_MISSING_SYMBOLS=" + ",".join(str(x) for x in alist(inp.get("combined_missing_symbols"))))
    print("ANCHOR_SOURCE_COUNTS=" + json.dumps(amap(inp.get("anchor_source_counts")), sort_keys=True))
    print(f"MIXED_ANCHOR_PROVENANCE={str(bool(inp.get('mixed_anchor_provenance', False))).upper()}")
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


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Research-only V6 R5 completion of R4 missing high-mover controls"
    )
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--r4-report", default="")
    parser.add_argument("--replay-horizon-hours", type=float, default=96.0)
    parser.add_argument("--generation-comparison-cap", type=int, default=12)
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.is_dir():
        print(json.dumps({"error": "TARGET_NOT_FOUND", "target": str(target)}, indent=2))
        return 2

    report = build_report(
        target=target,
        r4_report_path=args.r4_report,
        replay_horizon_hours=max(1.0, args.replay_horizon_hours),
        generation_comparison_cap=max(1, args.generation_comparison_cap),
    )
    if args.json_out:
        out = Path(args.json_out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(report, indent=2, sort_keys=True, default=str) + "\n",
            encoding="utf-8",
        )
        print(f"FULL_REPORT={out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
