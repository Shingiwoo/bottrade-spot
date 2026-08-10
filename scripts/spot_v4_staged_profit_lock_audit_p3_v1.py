#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4 P3 staged profit-lock shadow audit.

Consumes the persisted P2 target ladders.  No target is rebuilt and no P1
ranking field is used.  Canonical STOP_FIRST rows never activate a runner.
Canonical TP1_FIRST rows take 50% at TP1 (configurable), arm BE only from the
next 5M bar, then compare three frozen lock policies.  Historical outcomes are
used only to replay management after the canonical event, never to choose a
production policy.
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

from screener_v33.spot_v4.lifecycle_v2 import (  # noqa: E402
    POLICIES,
    full_tp1_or_stop_benchmark,
    normalized_net_return_pct,
    replay_as_dict,
    replay_post_tp1_runner,
)

MODEL = "SPOT_V4_STAGED_PROFIT_LOCK_AUDIT_P3_V1"
SCHEMA_VERSION = "1.0.0"


def _load_p2_module():
    path = Path(__file__).resolve().parent / "spot_v4_adaptive_target_runner_audit_p2_v2.py"
    spec = importlib.util.spec_from_file_location("spot_v4_p3_p2_dep", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("P2_MODULE_LOAD_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


p2 = _load_p2_module()
v6 = p2.v6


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
    return p2.parse_ts(value)


def load_p2(path: Path) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, Mapping):
        raise RuntimeError("P2_REPORT_INVALID_ROOT")
    if "SPOT_V4_ADAPTIVE_TARGET_RUNNER_AUDIT_P2_V2" not in str(payload.get("model") or ""):
        raise RuntimeError(f"P2_REPORT_MODEL_MISMATCH:{payload.get('model')}")
    return payload


def _round(value: float | None, digits: int = 6) -> float | None:
    return round(value, digits) if value is not None and math.isfinite(value) else None


def summarize_policy_rows(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    by_policy: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        for policy, payload in amap(row.get("policies")).items():
            if isinstance(payload, Mapping):
                by_policy[str(policy)].append(payload)

    summary: dict[str, Any] = {}
    for policy in POLICIES:
        items = by_policy.get(policy, [])
        scored = [item for item in items if bool(item.get("scored"))]
        deltas = [float(item.get("delta_vs_full_tp1_benchmark_pct") or 0.0) for item in scored]
        winner_deltas = [
            float(item.get("delta_vs_full_tp1_benchmark_pct") or 0.0)
            for item in scored
            if str(item.get("canonical_outcome") or "") == "TP1_FIRST"
        ]
        states = Counter(str(item.get("runner_state") or "NOT_APPLICABLE") for item in items)
        summary[policy] = {
            "row_count": len(items),
            "scored_count": len(scored),
            "tp1_winner_scored_count": len(winner_deltas),
            "total_net_return_pct": round(sum(float(item.get("net_return_pct") or 0.0) for item in scored), 6),
            "benchmark_total_net_return_pct": round(sum(float(item.get("benchmark_net_return_pct") or 0.0) for item in scored), 6),
            "total_delta_vs_benchmark_pct": round(sum(deltas), 6),
            "median_delta_vs_benchmark_pct": round(statistics.median(deltas), 6) if deltas else None,
            "median_tp1_winner_delta_pct": round(statistics.median(winner_deltas), 6) if winner_deltas else None,
            "tp1_winner_positive_delta_count": sum(delta > 1e-12 for delta in winner_deltas),
            "tp1_winner_negative_delta_count": sum(delta < -1e-12 for delta in winner_deltas),
            "tp1_winner_flat_delta_count": sum(abs(delta) <= 1e-12 for delta in winner_deltas),
            "runner_state_counts": dict(states),
            "same_bar_ambiguity_count": sum(int(item.get("same_bar_ambiguity_count") or 0) for item in items),
        }
    return summary


def build_report(
    *,
    target: Path,
    p2_report: Mapping[str, Any],
    replay_horizon_hours: float,
    tp1_fraction: float,
    fee_rate: float,
) -> dict[str, Any]:
    p2_rows = [dict(row) for row in alist(p2_report.get("rows")) if isinstance(row, Mapping)]
    by_symbol: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in p2_rows:
        by_symbol[str(row.get("symbol") or "").upper()].append(row)

    core = v6.v5.v4._load_core(target)
    client = core["BinancePublicClient"]()
    rows: list[dict[str, Any]] = []
    frame_errors: list[dict[str, Any]] = []

    for symbol, symbol_rows in sorted(by_symbol.items()):
        stamps = [parse_ts(row.get("trigger_at")) for row in symbol_rows]
        stamps = [stamp for stamp in stamps if stamp is not None]
        if not stamps:
            continue
        frames, errors = v6._fetch_frames(
            client,
            symbol,
            min(stamps),
            max(stamps) + timedelta(hours=replay_horizon_hours),
        )
        frame_errors.extend(errors)
        frame5 = frames.get("5m")

        for source in symbol_rows:
            trigger_at = parse_ts(source.get("trigger_at"))
            entry = fnum(source.get("entry_reference"))
            stop = fnum(source.get("invalid_below"))
            tp1 = fnum(source.get("canonical_tp1"))
            outcome = str(source.get("baseline_tp1_outcome") or "NO_REPLAY").upper()
            targets = [dict(item) for item in alist(source.get("targets")) if isinstance(item, Mapping)]
            benchmark = full_tp1_or_stop_benchmark(
                entry=entry,
                stop=stop,
                tp1=tp1,
                canonical_outcome=outcome,
                fee_rate=fee_rate,
            )
            policy_rows: dict[str, Any] = {}

            if trigger_at is not None and entry is not None and stop is not None and tp1 is not None:
                bars = p2._bars_between(
                    frame5,
                    signal_at=trigger_at,
                    end_at=trigger_at + timedelta(hours=replay_horizon_hours),
                )
            else:
                bars = []

            for policy in POLICIES:
                runner_payload: dict[str, Any]
                runner_exit: float | None = None
                if outcome == "TP1_FIRST" and entry is not None and stop is not None and targets:
                    replay = replay_post_tp1_runner(
                        bars,
                        entry=entry,
                        stop=stop,
                        targets=targets,
                        policy=policy,
                    )
                    runner_payload = replay_as_dict(replay)
                    runner_exit = fnum(runner_payload.get("runner_exit_price"))
                elif outcome == "STOP_FIRST":
                    runner_payload = {
                        "policy": policy,
                        "state": "NOT_ACTIVATED_STOP_FIRST",
                        "runner_exit_price": None,
                        "highest_tp_reached": 0,
                        "same_bar_ambiguity_count": 0,
                        "runner_only_after_tp1": True,
                        "lock_activation_next_bar_only": True,
                        "lock_monotonic": True,
                    }
                else:
                    runner_payload = {
                        "policy": policy,
                        "state": "NOT_ACTIVATED_UNRESOLVED",
                        "runner_exit_price": None,
                        "highest_tp_reached": 0,
                        "same_bar_ambiguity_count": 0,
                    }

                scored = normalized_net_return_pct(
                    entry=entry,
                    stop=stop,
                    tp1=tp1,
                    canonical_outcome=outcome,
                    runner_exit=runner_exit,
                    tp1_fraction=tp1_fraction,
                    fee_rate=fee_rate,
                )
                benchmark_net = fnum(benchmark.get("net_return_pct"))
                policy_net = fnum(scored.get("net_return_pct"))
                delta = policy_net - benchmark_net if policy_net is not None and benchmark_net is not None else None
                policy_rows[policy] = {
                    **runner_payload,
                    **scored,
                    "runner_state": runner_payload.get("state"),
                    "benchmark_net_return_pct": benchmark_net,
                    "delta_vs_full_tp1_benchmark_pct": _round(delta),
                }

            rows.append({
                "symbol": symbol,
                "generation_number": source.get("generation_number"),
                "trigger_at": source.get("trigger_at"),
                "entry_reference": entry,
                "invalid_below": stop,
                "canonical_tp1": tp1,
                "canonical_outcome": outcome,
                "target_count": source.get("target_count"),
                "targets": targets,
                "benchmark": benchmark,
                "tp1_fraction": tp1_fraction,
                "runner_fraction": 1.0 - tp1_fraction,
                "policies": policy_rows,
            })

        frames.clear()
        try:
            v6.v5._clear_client_kline_cache(client)
        except Exception:
            pass

    policy_summary = summarize_policy_rows(rows)
    resolved = [row for row in rows if str(row.get("canonical_outcome") or "") in {"TP1_FIRST", "STOP_FIRST"}]
    winners = [row for row in resolved if row.get("canonical_outcome") == "TP1_FIRST"]
    all_scored = all(
        bool(amap(amap(row.get("policies")).get(policy)).get("scored"))
        for row in resolved
        for policy in POLICIES
    ) if resolved else False
    positive_policies = [
        policy
        for policy, payload in policy_summary.items()
        if fnum(amap(payload).get("total_delta_vs_benchmark_pct")) is not None
        and float(amap(payload).get("total_delta_vs_benchmark_pct") or 0.0) > 0
    ]
    ambiguity = sum(
        int(amap(payload).get("same_bar_ambiguity_count") or 0)
        for payload in policy_summary.values()
    )
    recommendation = "HOLD"
    if (
        len(resolved) >= 10
        and len(winners) >= 5
        and all_scored
        and len(frame_errors) == 0
        and positive_policies
    ):
        recommendation = "FORWARD_SHADOW_ALL_FROZEN_POLICIES"

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "code_source": "GIT_CHECKOUT",
        "methodology": "P2_LADDER_FROZEN_POST_TP1_50PCT_PARTIAL_NEXT_BAR_BE_STAGED_LOCK_POLICY_COMPARISON",
        "parameters": {
            "replay_horizon_hours": replay_horizon_hours,
            "tp1_fraction": tp1_fraction,
            "runner_fraction": 1.0 - tp1_fraction,
            "fee_rate": fee_rate,
            "benchmark": "FULL_EXIT_AT_CANONICAL_TP1_OR_STOP_REFERENCE_ONLY",
            "historical_best_policy_selected_for_production": False,
        },
        "resolved_generation_count": len(resolved),
        "tp1_winner_count": len(winners),
        "stop_first_count": len(resolved) - len(winners),
        "all_policy_rows_scored": all_scored,
        "policy_summary": policy_summary,
        "positive_delta_policy_count": len(positive_policies),
        "positive_delta_policies": positive_policies,
        "same_bar_ambiguity_count_all_policies": ambiguity,
        "frame_error_count": len(frame_errors),
        "p3_recommendation": recommendation,
        "rows": rows,
        "frame_errors": frame_errors,
        "safety": {
            "execution_effect": "NONE",
            "p2_target_ladders_rebuilt": False,
            "canonical_tp1_mutated": False,
            "canonical_ready_mutated": False,
            "p1_ranking_used": False,
            "runner_before_tp1": False,
            "same_bar_order_invented": False,
            "lock_activation_next_bar_only": True,
            "lock_monotonic": True,
            "historical_policy_winner_promoted": False,
            "executor_changed": False,
            "runtime_state_touched": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("V4_CODE_SOURCE=GIT_CHECKOUT")
    print("METHODOLOGY=P2_LADDER_FROZEN_POST_TP1_50PCT_PARTIAL_NEXT_BAR_BE_STAGED_LOCK_POLICY_COMPARISON")
    for key in (
        "resolved_generation_count",
        "tp1_winner_count",
        "stop_first_count",
        "all_policy_rows_scored",
        "positive_delta_policy_count",
        "same_bar_ambiguity_count_all_policies",
        "frame_error_count",
        "p3_recommendation",
    ):
        print(f"{key.upper()}={report.get(key)}")
    print("POSITIVE_DELTA_POLICIES=" + json.dumps(alist(report.get("positive_delta_policies")), sort_keys=True))
    print("POLICY_SUMMARY=" + json.dumps(amap(report.get("policy_summary")), sort_keys=True))
    for row in alist(report.get("rows")):
        compact = {
            "symbol": row.get("symbol"),
            "generation_number": row.get("generation_number"),
            "canonical_outcome": row.get("canonical_outcome"),
            "benchmark_net_return_pct": amap(row.get("benchmark")).get("net_return_pct"),
            "policies": {
                policy: {
                    "state": amap(payload).get("runner_state"),
                    "runner_exit_price": amap(payload).get("runner_exit_price"),
                    "highest_tp_reached": amap(payload).get("highest_tp_reached"),
                    "net_return_pct": amap(payload).get("net_return_pct"),
                    "delta_vs_benchmark_pct": amap(payload).get("delta_vs_full_tp1_benchmark_pct"),
                    "same_bar_ambiguity_count": amap(payload).get("same_bar_ambiguity_count"),
                }
                for policy, payload in amap(row.get("policies")).items()
            },
        }
        print("P3_TRADE=" + json.dumps(compact, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 P3 staged profit-lock audit")
    parser.add_argument("--target", type=Path, default=Path("/home/coin_screener_v3_3_35_package"))
    parser.add_argument("--p2-report", type=Path, required=True)
    parser.add_argument("--replay-horizon-hours", type=float, default=168.0)
    parser.add_argument("--tp1-fraction", type=float, default=0.50)
    parser.add_argument("--fee-rate", type=float, default=0.001)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args()

    p2_report = load_p2(args.p2_report.resolve())
    report = build_report(
        target=args.target.resolve(),
        p2_report=p2_report,
        replay_horizon_hours=max(1.0, float(args.replay_horizon_hours)),
        tp1_fraction=min(1.0, max(0.0, float(args.tp1_fraction))),
        fee_rate=max(0.0, float(args.fee_rate)),
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
