#!/usr/bin/env python3
"""Runtime evidence adapter for SPOT_OPPORTUNITY_RECALL_DATASET_V1.

Research-only. Produces two deliberately separate denominators:
1) broad symbol persistence cohort from scheduler_selection_v1.jsonl;
2) standardized 24h NEVER_READY opportunity cohort from the existing tracker.

It also summarizes the episode-aware latency forensic. These populations are
never merged into one trading-performance denominator because their horizon
and selection semantics differ.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

MODEL = "SPOT_OPPORTUNITY_RECALL_RUNTIME_ADAPTER_V1"


def _dt(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _earliest(a: Any, b: Any) -> Any:
    if not a:
        return b
    if not b:
        return a
    da, db = _dt(a), _dt(b)
    if da is not None and db is not None:
        return a if da <= db else b
    return min(str(a), str(b))


def _hours(a: Any, b: Any) -> float | None:
    da, db = _dt(a), _dt(b)
    if da is None or db is None:
        return None
    return round((db - da).total_seconds() / 3600.0, 6)


def _finite(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _bucket(value: Any) -> str:
    x = _finite(value)
    if x is None:
        return "UNKNOWN"
    if x < 4:
        return "LT4"
    if x < 8:
        return "4_8"
    if x < 12:
        return "8_12"
    if x < 20:
        return "12_20"
    if x < 30:
        return "20_30"
    if x < 50:
        return "30_50"
    if x < 100:
        return "50_PLUS"
    return "100_PLUS"


def _percentile(values: Sequence[float], q: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * q
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return ordered[lo]
    frac = pos - lo
    return ordered[lo] * (1 - frac) + ordered[hi] * frac


def _dist(values: Iterable[Any]) -> dict[str, Any]:
    clean = sorted(x for v in values if (x := _finite(v)) is not None)
    if not clean:
        return {"n": 0, "median": None, "p90": None, "mean": None}
    return {
        "n": len(clean),
        "median": round(_percentile(clean, 0.5), 6),
        "p90": round(_percentile(clean, 0.9), 6),
        "mean": round(sum(clean) / len(clean), 6),
    }


def normalize_blockers(value: Any) -> list[str]:
    """Normalize legacy event_blockers without splitting a string into chars."""
    if isinstance(value, str):
        return [value] if value else []
    if isinstance(value, (list, tuple, set)):
        return [str(item) for item in value if item not in (None, "")]
    return []


def load_broad_symbol_cohort(path: Path) -> dict[str, Any]:
    symbols: dict[str, dict[str, Any]] = {}
    rows_read = invalid_rows = 0
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if not text:
                continue
            try:
                document = json.loads(text)
            except json.JSONDecodeError:
                invalid_rows += 1
                continue
            rows_read += 1
            candidates = document.get("candidates") or document.get("entries") or document.get("ranking") or []
            for record in candidates:
                symbol = record.get("symbol")
                if not symbol:
                    continue
                row = symbols.setdefault(symbol, {
                    "symbol": symbol,
                    "first_discovered_at": None,
                    "first_watch_at": None,
                    "first_armed_at": None,
                    "peak_move_pct": None,
                })
                row["first_discovered_at"] = _earliest(row["first_discovered_at"], record.get("first_discovered_at"))
                row["first_watch_at"] = _earliest(row["first_watch_at"], record.get("first_watch_at"))
                row["first_armed_at"] = _earliest(row["first_armed_at"], record.get("first_armed_at"))
                peak = _finite(record.get("peak_move_pct"))
                if peak is not None:
                    old = row["peak_move_pct"]
                    row["peak_move_pct"] = peak if old is None else max(old, peak)

    for row in symbols.values():
        row["magnitude_bucket"] = _bucket(row["peak_move_pct"])
        row["discovery_to_watch_h"] = _hours(row["first_discovered_at"], row["first_watch_at"])
        row["discovery_to_armed_h"] = _hours(row["first_discovered_at"], row["first_armed_at"])

    summary = {
        "unique_symbols": len(symbols),
        "scheduler_rows_read": rows_read,
        "invalid_jsonl_rows_skipped": invalid_rows,
        "magnitude_counts": dict(sorted(Counter(r["magnitude_bucket"] for r in symbols.values()).items())),
        "cumulative": {},
    }
    for threshold in (4, 8, 12, 20, 30, 50, 100):
        cohort = [r for r in symbols.values() if r["peak_move_pct"] is not None and r["peak_move_pct"] >= threshold]
        summary["cumulative"][f"ge_{threshold}pct"] = {
            "count": len(cohort),
            "never_watch": sum(not r["first_watch_at"] for r in cohort),
            "never_armed": sum(not r["first_armed_at"] for r in cohort),
            "discovery_to_watch_h": _dist(r["discovery_to_watch_h"] for r in cohort),
            "discovery_to_armed_h": _dist(r["discovery_to_armed_h"] for r in cohort),
        }
    summary["top_movers"] = sorted(
        symbols.values(), key=lambda r: r["peak_move_pct"] if r["peak_move_pct"] is not None else -999, reverse=True
    )[:50]
    return summary


def load_event_facts(path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    generations: dict[str, dict[str, Any]] = {}
    symbols: dict[str, dict[str, Any]] = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if record.get("event") != "V4_STAGE_CHANGE":
                continue
            symbol = record.get("symbol")
            generation = record.get("generation_id")
            state = str(record.get("state") or "")
            at = record.get("observed_at") or record.get("trigger_at")
            blockers = normalize_blockers(record.get("blockers"))
            if symbol:
                sr = symbols.setdefault(symbol, {"first_event_at": None, "first_watch_at": None, "first_ready_at": None})
                sr["first_event_at"] = _earliest(sr["first_event_at"], at)
                if "WATCH" in state:
                    sr["first_watch_at"] = _earliest(sr["first_watch_at"], at)
                if "READY" in state:
                    sr["first_ready_at"] = _earliest(sr["first_ready_at"], at)
            if not generation:
                continue
            gr = generations.setdefault(generation, {
                "symbol": symbol, "first_watch_at": None, "first_armed_at": None, "first_ready_at": None,
                "blockers": Counter(), "states": Counter(),
            })
            gr["states"][state] += 1
            gr["blockers"].update(blockers)
            if "WATCH" in state:
                gr["first_watch_at"] = _earliest(gr["first_watch_at"], at)
            if "ARMED" in state:
                gr["first_armed_at"] = _earliest(gr["first_armed_at"], at)
            if "READY" in state:
                gr["first_ready_at"] = _earliest(gr["first_ready_at"], at)
    return generations, symbols


def _load_json_dir(path: Path) -> dict[str, Mapping[str, Any]]:
    out: dict[str, Mapping[str, Any]] = {}
    for filename in glob.glob(str(path / "*.json")):
        try:
            record = json.load(open(filename, encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        key = record.get("opportunity_id")
        if key:
            out[str(key)] = record
    return out


def load_never_ready_cohort(root: Path, generations: Mapping[str, Any]) -> dict[str, Any]:
    anchors = _load_json_dir(root / "anchors")
    current = _load_json_dir(root / "current")
    rows: list[dict[str, Any]] = []
    for opportunity_id, record in current.items():
        outcome = record.get("outcome") or {}
        anchor = anchors.get(opportunity_id, {})
        generation = record.get("generation_id")
        event = generations.get(generation, {})
        mfe = _finite(outcome.get("mfe_pct"))
        rows.append({
            "opportunity_id": opportunity_id,
            "symbol": record.get("symbol"),
            "generation_id": generation,
            "anchor_at": anchor.get("anchor_at"),
            "anchor_state": anchor.get("anchor_state"),
            "entry_reference": anchor.get("entry_reference"),
            "forward_eligible": record.get("forward_eligible"),
            "geometry_eligible": record.get("geometry_eligible"),
            "ready_transition": bool(record.get("ready_transition")),
            "ready_signal_id": record.get("ready_signal_id"),
            "horizon_complete": bool(outcome.get("horizon_complete")),
            "lifecycle_state": outcome.get("lifecycle_state"),
            "mfe_24h_pct": mfe,
            "mae_24h_pct": _finite(outcome.get("mae_pct")),
            "magnitude_bucket_24h": _bucket(mfe),
            "terminal_state": (outcome.get("terminal_event") or {}).get("state"),
            "event_first_watch_at": event.get("first_watch_at"),
            "event_first_armed_at": event.get("first_armed_at"),
            "event_first_ready_at": event.get("first_ready_at"),
            "dominant_event_blockers": [key for key, _ in (event.get("blockers") or Counter()).most_common(5)],
        })

    complete = [r for r in rows if r["horizon_complete"] and r["mfe_24h_pct"] is not None]
    summary = {
        "selection_semantics": "NEVER_READY_TRACKER_SELECTED_COHORT_NOT_SYSTEM_WIDE_READY_RECALL",
        "opportunity_count_current": len(rows),
        "anchor_count": len(anchors),
        "horizon_complete_with_mfe": len(complete),
        "ready_transition_count": sum(r["ready_transition"] for r in rows),
        "terminal_states": dict(Counter(r["terminal_state"] or "NONE" for r in rows)),
        "magnitude_counts_24h": dict(sorted(Counter(r["magnitude_bucket_24h"] for r in complete).items())),
        "mfe_24h_distribution": _dist(r["mfe_24h_pct"] for r in complete),
        "mae_24h_distribution": _dist(r["mae_24h_pct"] for r in complete),
        "reached_without_ready_transition": {},
    }
    for threshold in (4, 8, 12, 20, 30, 50):
        reached = [r for r in complete if r["mfe_24h_pct"] >= threshold]
        misses = [r for r in reached if not r["ready_transition"]]
        summary["reached_without_ready_transition"][f"ge_{threshold}pct"] = {
            "reached": len(reached),
            "no_ready_transition": len(misses),
            "rate_within_selected_never_ready_cohort": round(len(misses) / len(reached), 6) if reached else None,
        }
    summary["top_never_ready_24h_movers"] = sorted(
        (r for r in complete if not r["ready_transition"]), key=lambda r: r["mfe_24h_pct"], reverse=True
    )[:50]
    return summary


def load_latency_forensic(path: Path) -> dict[str, Any]:
    document = json.load(path.open("r", encoding="utf-8"))

    def summarize(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        movers = [r for r in rows if (_finite(r.get("checkpoint_mfe_pct")) or 0) >= 4]
        blockers: Counter[str] = Counter()
        for row in movers:
            blockers.update(normalize_blockers(row.get("event_blockers")))
        return {
            "n": len(rows),
            "ge4_count": len(movers),
            "move_consumed_at_notification_pct": _dist(r.get("move_consumed_at_notification_pct") for r in movers),
            "discovery_to_event_observed_min": _dist(r.get("discovery_to_event_observed_min") for r in movers),
            "blockers_ge4": dict(blockers.most_common()),
        }

    return {
        "all_episodes": summarize(document.get("episodes") or []),
        "unique_symbol_earliest_notification": summarize(document.get("unique_symbol_earliest_notification") or []),
    }


def build(scheduler: Path, events: Path, never_ready_root: Path, latency: Path) -> dict[str, Any]:
    broad = load_broad_symbol_cohort(scheduler)
    generations, symbols = load_event_facts(events)
    never_ready = load_never_ready_cohort(never_ready_root, generations)
    latency_summary = load_latency_forensic(latency)
    return {
        "model": MODEL,
        "research_only": True,
        "mutation_contract": {
            "ready_mutation": False, "strategy_mutation": False, "paper_mutation": False,
            "telegram_mutation": False, "live_order_change": False,
        },
        "source_semantics": {
            "broad_symbol_cohort": "DESCRIPTIVE_PERSISTENCE_PEAK_NOT_STANDARDIZED_24H_MFE",
            "never_ready_opportunity_cohort": "STANDARDIZED_24H_SELECTED_NEVER_READY_TRACKER",
            "latency_forensic": "EPISODE_AWARE_2026_08_27_V2",
            "cross_cohort_join": "FORBIDDEN_FOR_EXPECTANCY",
        },
        "broad_symbol_cohort": broad,
        "never_ready_opportunity_cohort": never_ready,
        "latency_forensic": latency_summary,
        "v4_symbol_event_first": symbols,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scheduler", required=True)
    parser.add_argument("--events", required=True)
    parser.add_argument("--never-ready-root", required=True)
    parser.add_argument("--latency", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    result = build(Path(args.scheduler), Path(args.events), Path(args.never_ready_root), Path(args.latency))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "model": MODEL,
        "broad_unique_symbols": result["broad_symbol_cohort"]["unique_symbols"],
        "broad_ge4": result["broad_symbol_cohort"]["cumulative"]["ge_4pct"],
        "never_ready_24h": {
            k: result["never_ready_opportunity_cohort"][k]
            for k in ("opportunity_count_current", "horizon_complete_with_mfe", "magnitude_counts_24h", "reached_without_ready_transition")
        },
        "latency_unique": result["latency_forensic"]["unique_symbol_earliest_notification"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
