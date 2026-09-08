#!/usr/bin/env python3
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) not in sys.path:
    sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.profile_exit_policy_forensic_v1 import (
    POLICIES, UNIVERSAL_BASELINE_POLICY, causal_profile_key, fnum,
    movement_profile, replay_policy, select_causal_policy, summarize_returns,
    train_causal_policy_selector, ts,
)

MODEL = "SPOT_V4_PROFILE_EXIT_POLICY_FORENSIC_V1"
SCHEMA_VERSION = "1.1.0"


def _load_p2_module():
    path = Path(__file__).resolve().parent / "spot_v4_adaptive_target_runner_audit_p2_v2.py"
    spec = importlib.util.spec_from_file_location("spot_v4_profile_exit_p2_dep", path)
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


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _bar_at(row: Mapping[str, Any]) -> datetime | None:
    return ts(row.get("close_time") or row.get("closed_at") or row.get("open_time"))


def _hours(a: datetime | None, b: datetime | None) -> float | None:
    if a is None or b is None or b < a:
        return None
    return (b - a).total_seconds() / 3600.0


def _direct_failure_result(*, settlement: Mapping[str, Any], fill_at: datetime | None, policy: str) -> dict[str, Any]:
    benchmark=amap(settlement.get("benchmark")); resolution=amap(settlement.get("canonical_resolution")); exit_at=ts(resolution.get("event_at")); holding=_hours(fill_at,exit_at)
    return {"version":MODEL,"execution_effect":"NONE","valid":bool(benchmark.get("scored")),"policy":policy,"state":"CANONICAL_DIRECT_FAILURE","highest_tp_reached":0,"tp1_at":None,"tp2_at":None,"exit_at":exit_at.isoformat() if exit_at else resolution.get("event_at"),"gross_return_pct":fnum(benchmark.get("gross_return_pct")),"net_return_pct":fnum(benchmark.get("net_return_pct")),"same_bar_ambiguity_count":0,"events":[{"event":"CANONICAL_STOP_FIRST","at":exit_at.isoformat() if exit_at else resolution.get("event_at"),"exit_price":fnum(benchmark.get("exit_price")),"runner_eligible":False}],"remaining_fraction":0.0,"fixed_runner_fraction":0.0,"holding_hours":round(holding,6) if holding is not None else None,"direct_failure_policy_invariant":True}


def _path_features(
    *,
    bars: list[dict[str, Any]],
    entry: float,
    stop: float,
    targets: list[dict[str, Any]],
    fill_at: datetime | None,
    canonical_outcome: str,
) -> dict[str, Any]:
    risk = entry - stop
    max_high = entry
    min_low = entry
    first_hit: dict[int, datetime] = {}
    tp1_index: int | None = None
    highest = 0
    ambiguity = 0
    window_end_close = entry

    for index, row in enumerate(bars):
        high, low = fnum(row.get("high")), fnum(row.get("low"))
        close = fnum(row.get("close"))
        at = _bar_at(row)
        if close is not None:
            window_end_close = close
        if high is None or low is None or at is None:
            continue
        max_high = max(max_high, high)
        min_low = min(min_low, low)
        reached = [
            level
            for level, target in enumerate(targets, start=1)
            if high + 1e-12 >= float(target["price"])
        ]
        stop_touched = low <= stop + 1e-12
        if reached and stop_touched:
            ambiguity += 1
        for level in reached:
            if level not in first_hit:
                first_hit[level] = at
                highest = max(highest, level)
                if level == 1 and tp1_index is None:
                    tp1_index = index

    mfe_pct = (max_high / entry - 1.0) * 100.0
    mae_pct = (min_low / entry - 1.0) * 100.0
    mfe_r = (max_high - entry) / risk if risk > 0 else None
    mae_r = (entry - min_low) / risk if risk > 0 else None
    tp1_at = first_hit.get(1)
    tp2_at = first_hit.get(2)
    time_to_tp1 = _hours(fill_at, tp1_at)
    tp2_delay = _hours(tp1_at, tp2_at)

    pre_tp1_max = entry
    pre_tp1_min = entry
    if tp1_index is not None:
        for row in bars[: tp1_index + 1]:
            high, low = fnum(row.get("high")), fnum(row.get("low"))
            if high is not None:
                pre_tp1_max = max(pre_tp1_max, high)
            if low is not None:
                pre_tp1_min = min(pre_tp1_min, low)
    pre_tp1_mfe_pct = (pre_tp1_max / entry - 1.0) * 100.0
    pre_tp1_mae_pct = (pre_tp1_min / entry - 1.0) * 100.0
    pre_tp1_mae_r = (entry - pre_tp1_min) / risk if risk > 0 else None
    tp1_ret = (float(targets[0]["price"]) / entry - 1.0) * 100.0 if targets else None
    efficiency = (
        tp1_ret / max(1e-12, tp1_ret + abs(pre_tp1_mae_pct))
        if tp1_ret is not None
        else None
    )

    post_tp1_low: float | None = None
    post_tp1_high: float | None = None
    if tp1_index is not None:
        for row in bars[tp1_index + 1 :]:
            high, low = fnum(row.get("high")), fnum(row.get("low"))
            if low is not None:
                post_tp1_low = low if post_tp1_low is None else min(post_tp1_low, low)
            if high is not None:
                post_tp1_high = high if post_tp1_high is None else max(post_tp1_high, high)
    if post_tp1_low is None and tp1_index is not None:
        post_tp1_low = float(targets[0]["price"])
    if post_tp1_high is None and tp1_index is not None:
        post_tp1_high = float(targets[0]["price"])

    profile = movement_profile(
        canonical_outcome=canonical_outcome,
        highest_tp_hit=highest,
        mfe_pct=mfe_pct,
        tp2_delay_hours=tp2_delay,
        entry=entry,
        stop=stop,
        tp1=float(targets[0]["price"]) if targets else None,
        post_tp1_low=post_tp1_low,
        window_end_close=window_end_close,
    )
    return {
        "raw_highest_tp_hit": highest,
        "raw_first_hit_at": {str(k): v.isoformat() for k, v in sorted(first_hit.items())},
        "raw_mfe_pct": round(mfe_pct, 6),
        "raw_mae_pct": round(mae_pct, 6),
        "raw_mfe_r": round(mfe_r, 6) if mfe_r is not None else None,
        "raw_mae_r": round(mae_r, 6) if mae_r is not None else None,
        "time_to_tp1_hours": round(time_to_tp1, 6) if time_to_tp1 is not None else None,
        "tp2_delay_after_tp1_hours": round(tp2_delay, 6) if tp2_delay is not None else None,
        "pre_tp1_mfe_pct": round(pre_tp1_mfe_pct, 6),
        "pre_tp1_mae_pct": round(pre_tp1_mae_pct, 6),
        "pre_tp1_mae_r": round(pre_tp1_mae_r, 6) if pre_tp1_mae_r is not None else None,
        "pre_tp1_path_efficiency": round(efficiency, 6) if efficiency is not None else None,
        "post_tp1_low": round(post_tp1_low, 10) if post_tp1_low is not None else None,
        "post_tp1_high": round(post_tp1_high, 10) if post_tp1_high is not None else None,
        "window_end_close": round(window_end_close, 10),
        "same_bar_raw_target_stop_ambiguity_count": ambiguity,
        "movement_profile": profile,
    }


def _best_policy(rows: list[Mapping[str, Any]]) -> tuple[str | None, dict[str, float]]:
    totals: dict[str, float] = {}
    for policy in POLICIES:
        vals = []
        for row in rows:
            payload = amap(amap(row.get("policy_results")).get(policy)); val = fnum(payload.get("net_return_pct"))
            if val is not None: vals.append(val)
        if vals: totals[policy] = sum(vals)
    return (max(totals, key=totals.get), totals) if totals else (None, {})


def _oracle_profile_policy(rows: list[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[str(row.get("movement_profile") or "UNRESOLVED")].append(row)

    mapping: dict[str, Any] = {}
    total = 0.0
    for profile, items in sorted(groups.items()):
        if profile == "DIRECT_FAILURE":
            values = []
            for row in items:
                value = fnum(amap(amap(row.get("policy_results")).get(UNIVERSAL_BASELINE_POLICY)).get("net_return_pct"))
                if value is not None:
                    values.append(value)
            total += sum(values)
            mapping[profile] = {
                "policy": "INVARIANT_CANONICAL_STOP",
                "n": len(items),
                "policy_selection_applicable": False,
                "total_net_return_pct": round(sum(values), 6),
            }
            continue

        policy, totals = _best_policy(items)
        mapping[profile] = {
            "policy": policy,
            "n": len(items),
            "policy_selection_applicable": True,
            "policy_total_net_return_pct": totals,
        }
        if policy:
            for row in items:
                value = fnum(amap(amap(row.get("policy_results")).get(policy)).get("net_return_pct"))
                if value is not None:
                    total += value
    return {"mapping": mapping, "total_net_return_pct": round(total, 6)}


def _oracle_trade(rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = 0.0
    choices = Counter()
    for row in rows:
        if str(row.get("canonical_outcome") or "") == "STOP_FIRST":
            value = fnum(amap(amap(row.get("policy_results")).get(UNIVERSAL_BASELINE_POLICY)).get("net_return_pct"))
            if value is not None:
                total += value
                choices["INVARIANT_CANONICAL_STOP"] += 1
            continue

        best_policy = None
        best_value = float("-inf")
        for policy in POLICIES:
            value = fnum(amap(amap(row.get("policy_results")).get(policy)).get("net_return_pct"))
            if value is not None and value > best_value:
                best_value = value
                best_policy = policy
        if best_policy is not None:
            total += best_value
            choices[best_policy] += 1
    return {
        "total_net_return_pct": round(total, 6),
        "policy_choice_counts": dict(choices),
        "research_ceiling_only": True,
    }


def _causal_temporal_oos(rows: list[dict[str, Any]], train_fraction: float = 0.70) -> dict[str, Any]:
    tp1 = [row for row in rows if str(row.get("canonical_outcome") or "") == "TP1_FIRST"]
    tp1.sort(key=lambda row: ts(row.get("trigger_at")) or datetime.max.replace(tzinfo=UTC))
    if len(tp1) < 10: return {"status": "INSUFFICIENT_TP1_SAMPLE", "tp1_count": len(tp1)}
    split = max(1, min(len(tp1) - 1, int(len(tp1) * train_fraction))); train, test = tp1[:split], tp1[split:]
    model = train_causal_policy_selector(train); total = baseline = 0.0; choice_counts = Counter(); fallback_counts = Counter(); scored = 0; test_rows = []
    for row in test:
        policy, level = select_causal_policy(model, row.get("causal_profile_key") or ())
        selected = fnum(amap(amap(row.get("policy_results")).get(policy)).get("net_return_pct")); base = fnum(amap(amap(row.get("policy_results")).get(UNIVERSAL_BASELINE_POLICY)).get("net_return_pct"))
        if selected is None or base is None: continue
        total += selected; baseline += base; scored += 1; choice_counts[policy] += 1; fallback_counts[level] += 1
        test_rows.append({"snapshot_id": row.get("snapshot_id"), "symbol": row.get("symbol"), "trigger_at": row.get("trigger_at"), "causal_profile_key": row.get("causal_profile_key"), "selected_policy": policy, "selection_level": level, "selected_net_return_pct": selected, "baseline_net_return_pct": base, "delta_pct_points": round(selected-base, 6)})
    return {"status": "PASS_TEMPORAL_HOLDOUT_SCORED" if scored else "NO_SCORED_HOLDOUT_ROWS", "train_tp1_count": len(train), "test_tp1_count": len(test), "scored_test_count": scored, "train_start": train[0].get("trigger_at") if train else None, "train_end": train[-1].get("trigger_at") if train else None, "test_start": test[0].get("trigger_at") if test else None, "test_end": test[-1].get("trigger_at") if test else None, "selected_total_net_return_pct": round(total, 6), "baseline_total_net_return_pct": round(baseline, 6), "delta_vs_baseline_pct_points": round(total-baseline, 6), "policy_choice_counts": dict(choice_counts), "selection_level_counts": dict(fallback_counts), "model": model, "rows": test_rows, "selection_uses_future_outcome_at_decision_time": False, "training_uses_only_prior_chronological_rows": True}


def build_report(
    *,
    target: Path,
    frozen_dir: Path,
    settlement_dir: Path,
    replay_horizon_hours: float,
    fee_rate: float,
) -> dict[str, Any]:
    import pandas as pd

    frozen_paths = {p.stem: p for p in frozen_dir.glob("P4F-*.json")}
    settlement_paths = {p.stem: p for p in settlement_dir.glob("P4F-*.json")}
    snapshots: list[tuple[dict[str, Any], dict[str, Any]]] = []
    state_counts = Counter()
    exclusions: list[dict[str, Any]] = []

    for snapshot_id, frozen_path in sorted(frozen_paths.items()):
        settlement_path = settlement_paths.get(snapshot_id)
        if settlement_path is None:
            state_counts["SETTLEMENT_MISSING"] += 1
            continue
        frozen = load_json(frozen_path)
        settlement = load_json(settlement_path)
        if not isinstance(frozen, Mapping) or not isinstance(settlement, Mapping):
            state_counts["INVALID_JSON_ROOT"] += 1
            continue
        resolution = amap(settlement.get("canonical_resolution"))
        state = str(resolution.get("state") or settlement.get("state") or "UNKNOWN").upper()
        state_counts[state] += 1
        if not bool(settlement.get("finalized")) or not bool(settlement.get("scored")):
            continue
        if state not in {"TP1_FIRST", "STOP_FIRST"}:
            continue
        snapshots.append((dict(frozen), dict(settlement)))

    by_symbol: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    for frozen, settlement in snapshots:
        by_symbol[str(frozen.get("symbol") or "").upper()].append((frozen, settlement))

    core = v6.v5.v4._load_core(target)
    client = core["BinancePublicClient"]()
    rows: list[dict[str, Any]] = []
    frame_errors: list[dict[str, Any]] = []

    for symbol, pairs in sorted(by_symbol.items()):
        stamps = [ts(frozen.get("trigger_at")) for frozen, _ in pairs]
        stamps = [stamp for stamp in stamps if stamp is not None]
        if not stamps:
            for frozen, _ in pairs:
                exclusions.append({"snapshot_id": frozen.get("snapshot_id"), "symbol": symbol, "reason": "TRIGGER_TIMESTAMP_MISSING"})
            continue

        fetch_start = min(stamps)
        fetch_end = max(stamps) + timedelta(hours=replay_horizon_hours)
        try:
            frame5 = client.get_klines_between_paginated(
                symbol,
                "5m",
                pd.Timestamp(fetch_start),
                pd.Timestamp(fetch_end),
                max_rows=20_000,
            )
        except Exception as exc:
            frame_errors.append({"symbol": symbol, "timeframe": "5m", "error": repr(exc)})
            for frozen, _ in pairs:
                exclusions.append({"snapshot_id": frozen.get("snapshot_id"), "symbol": symbol, "reason": "FIVE_MINUTE_FETCH_ERROR", "detail": repr(exc)})
            continue

        for frozen, settlement in pairs:
            snapshot_id = str(frozen.get("snapshot_id") or "")
            trigger_at = ts(frozen.get("trigger_at"))
            resolution = amap(settlement.get("canonical_resolution"))
            canonical_outcome = str(resolution.get("state") or "").upper()
            entry = fnum(resolution.get("fill_price_proxy")) or fnum(frozen.get("entry_reference"))
            stop = fnum(frozen.get("invalid_below"))
            ladder = amap(frozen.get("p2_target_ladder"))
            targets = [
                dict(item)
                for item in alist(ladder.get("targets"))
                if isinstance(item, Mapping) and fnum(item.get("price")) is not None
            ]
            targets.sort(key=lambda item: float(item["price"]))
            fill_index_raw = resolution.get("fill_bar_index")
            fill_index = int(fill_index_raw) if isinstance(fill_index_raw, int) or str(fill_index_raw).isdigit() else None

            geometry_missing = []
            if trigger_at is None:
                geometry_missing.append("trigger_at")
            if entry is None:
                geometry_missing.append("entry")
            if stop is None:
                geometry_missing.append("stop")
            if not targets:
                geometry_missing.append("targets")
            if fill_index is None:
                geometry_missing.append("fill_index")
            if geometry_missing:
                exclusions.append({"snapshot_id": snapshot_id, "symbol": symbol, "reason": "REPLAY_INPUT_INCOMPLETE", "fields": geometry_missing})
                continue

            all_bars = p2._bars_between(
                frame5,
                signal_at=trigger_at,
                end_at=trigger_at + timedelta(hours=replay_horizon_hours),
            )
            if fill_index < 0 or fill_index >= len(all_bars):
                exclusions.append({
                    "snapshot_id": snapshot_id,
                    "symbol": symbol,
                    "reason": "FILL_INDEX_OUTSIDE_FETCHED_5M_PATH",
                    "fill_index": fill_index,
                    "available_bar_count": len(all_bars),
                })
                continue

            fill_at = _bar_at(all_bars[fill_index])
            bars = all_bars[fill_index + 1 :]
            path = _path_features(
                bars=bars,
                entry=entry,
                stop=stop,
                targets=targets,
                fill_at=fill_at,
                canonical_outcome=canonical_outcome,
            )
            target_profile = str(amap(ladder.get("target_profile")).get("profile") or "UNKNOWN")
            key = causal_profile_key(
                target_profile=target_profile,
                target_count=len(targets),
                time_to_tp1_hours=fnum(path.get("time_to_tp1_hours")),
                pre_tp1_mae_r=fnum(path.get("pre_tp1_mae_r")),
            )

            policy_results: dict[str, Any] = {}
            for policy in POLICIES:
                if canonical_outcome == "STOP_FIRST":
                    result = _direct_failure_result(
                        settlement=settlement,
                        fill_at=fill_at,
                        policy=policy,
                    )
                else:
                    result = replay_policy(
                        policy=policy,
                        entry=entry,
                        stop=stop,
                        targets=targets,
                        bars=bars,
                        fee_rate=fee_rate,
                    )
                    closed = ts(result.get("exit_at"))
                    holding = _hours(fill_at, closed)
                    result["holding_hours"] = round(holding, 6) if holding is not None else None
                policy_results[policy] = result

            rows.append({
                "snapshot_id": snapshot_id,
                "signal_id": frozen.get("signal_id"),
                "generation_id": frozen.get("generation_id"),
                "symbol": symbol,
                "side": "LONG",
                "trigger_at": frozen.get("trigger_at"),
                "fill_at": fill_at.isoformat() if fill_at else None,
                "entry_reference": entry,
                "invalid_below": stop,
                "canonical_outcome": canonical_outcome,
                "target_profile": target_profile,
                "target_count": len(targets),
                "targets": targets,
                "causal_profile_key": list(key),
                **path,
                "policy_results": policy_results,
            })

        try:
            v6.v5._clear_client_kline_cache(client)
        except Exception:
            pass

    rows.sort(key=lambda row: ts(row.get("trigger_at")) or datetime.max.replace(tzinfo=UTC))
    profile_counts = Counter(str(row.get("movement_profile") or "UNKNOWN") for row in rows)
    canonical_counts = Counter(str(row.get("canonical_outcome") or "UNKNOWN") for row in rows)
    policy_summary = {policy: summarize_returns(rows, policy=policy) for policy in POLICIES}
    by_profile_policy: dict[str, Any] = {}
    for profile in sorted(profile_counts):
        items = [row for row in rows if row.get("movement_profile") == profile]
        by_profile_policy[profile] = {
            "n": len(items),
            "policies": {policy: summarize_returns(items, policy=policy) for policy in POLICIES},
        }

    baseline_total = fnum(amap(policy_summary.get(UNIVERSAL_BASELINE_POLICY)).get("net_pnl_per_100_fixed_notional")) or 0.0
    full_tp1_total = fnum(amap(policy_summary.get("A_FULL_TP1")).get("net_pnl_per_100_fixed_notional")) or 0.0
    oracle_profile = _oracle_profile_policy(rows)
    oracle_trade = _oracle_trade(rows)
    causal_oos = _causal_temporal_oos(rows)
    tp1_rows = [row for row in rows if row.get("canonical_outcome") == "TP1_FIRST"]
    direct = [row for row in rows if row.get("canonical_outcome") == "STOP_FIRST"]
    expected_scored = len(snapshots)
    coverage_pct = (len(rows) / expected_scored * 100.0) if expected_scored else 100.0

    recommendation = "HOLD_PROFILE_EXIT_POLICY_RESEARCH"
    oracle_uplift = float(oracle_profile.get("total_net_return_pct") or 0.0) - baseline_total
    causal_delta = fnum(causal_oos.get("delta_vs_baseline_pct_points"))
    if len(rows) != expected_scored:
        recommendation = "HOLD_INCOMPLETE_FINALIZED_DENOMINATOR"
    elif len(tp1_rows) >= 30 and oracle_uplift > 5.0 and causal_delta is not None and causal_delta > 0:
        recommendation = "CONTINUE_TO_FORWARD_PROFILE_EXIT_SHADOW_DESIGN"

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "generated_at": datetime.now(UTC).isoformat(),
        "classification": "RESEARCH_ONLY_RETROSPECTIVE",
        "read_only": True,
        "parameters": {
            "replay_horizon_hours": replay_horizon_hours,
            "fee_rate": fee_rate,
            "market_path_timeframe": "5m_ONLY_PAGINATED",
            "fill_bar_target_stop_evidence_excluded": True,
            "same_bar_existing_stop_lock_priority": True,
            "universal_baseline_policy": UNIVERSAL_BASELINE_POLICY,
            "policy_set": list(POLICIES),
        },
        "denominator": {
            "frozen_snapshot_count": len(frozen_paths),
            "settlement_file_count": len(settlement_paths),
            "expected_finalized_scored_resolved_count": expected_scored,
            "resolved_scored_row_count": len(rows),
            "coverage_pct": round(coverage_pct, 6),
            "excluded_finalized_scored_count": max(0, expected_scored - len(rows)),
            "tp1_achieved_count": len(tp1_rows),
            "direct_failure_count": len(direct),
            "settlement_state_counts": dict(state_counts),
        },
        "movement_profile_counts": dict(profile_counts),
        "canonical_outcome_counts": dict(canonical_counts),
        "policy_summary": policy_summary,
        "profile_policy_summary": by_profile_policy,
        "universal_baseline": {
            "policy": UNIVERSAL_BASELINE_POLICY,
            "total_net_return_pct": round(baseline_total, 6),
        },
        "full_tp1_benchmark": {
            "policy": "A_FULL_TP1",
            "total_net_return_pct": round(full_tp1_total, 6),
        },
        "oracle_profile_policy": {
            **oracle_profile,
            "uplift_vs_universal_pct_points": round(float(oracle_profile.get("total_net_return_pct") or 0.0) - baseline_total, 6),
            "uses_full_future_movement_label": True,
            "production_eligible": False,
        },
        "oracle_trade_policy": {
            **oracle_trade,
            "uplift_vs_universal_pct_points": round(float(oracle_trade.get("total_net_return_pct") or 0.0) - baseline_total, 6),
            "production_eligible": False,
        },
        "causal_temporal_oos_policy": causal_oos,
        "recommendation": recommendation,
        "frame_error_count": len(frame_errors),
        "frame_errors": frame_errors,
        "exclusions": exclusions,
        "rows": rows,
        "safety": {
            "execution_effect": "NONE",
            "canonical_ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "strategy_mutation": False,
            "risk_mutation": False,
            "target_ladder_rebuilt": False,
            "selection_uses_outcome_for_oracle_only": True,
            "causal_oos_decision_uses_future_outcome": False,
            "live_order_change": False,
            "runtime_state_touched": False,
        },
    }


def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--target",type=Path,default=Path("/home/coin_screener_v3_3_35_package")); parser.add_argument("--frozen-dir",type=Path,default=Path("/home/coin_screener_v4_0_0_rc1_1/paper/frozen")); parser.add_argument("--settlement-dir",type=Path,default=Path("/home/coin_screener_v4_0_0_rc1_1/paper/settlements")); parser.add_argument("--replay-horizon-hours",type=float,default=168.0); parser.add_argument("--fee-rate",type=float,default=0.001); parser.add_argument("--json-out",type=Path,required=True); args=parser.parse_args()
    report=build_report(target=args.target.resolve(),frozen_dir=args.frozen_dir.resolve(),settlement_dir=args.settlement_dir.resolve(),replay_horizon_hours=max(24.0,float(args.replay_horizon_hours)),fee_rate=max(0.0,float(args.fee_rate))); args.json_out.parent.mkdir(parents=True,exist_ok=True); args.json_out.write_text(json.dumps(report,indent=2,sort_keys=True,default=str)+"\n",encoding="utf-8")
    d=amap(report.get("denominator")); print(MODEL); print("FROZEN_SNAPSHOT_COUNT="+str(d.get("frozen_snapshot_count"))); print("RESOLVED_SCORED_ROW_COUNT="+str(d.get("resolved_scored_row_count"))); print("TP1_ACHIEVED_COUNT="+str(d.get("tp1_achieved_count"))); print("DIRECT_FAILURE_COUNT="+str(d.get("direct_failure_count"))); print("MOVEMENT_PROFILE_COUNTS="+json.dumps(amap(report.get("movement_profile_counts")),sort_keys=True)); print("UNIVERSAL_BASELINE="+json.dumps(amap(report.get("universal_baseline")),sort_keys=True)); print("ORACLE_PROFILE_POLICY="+json.dumps(amap(report.get("oracle_profile_policy")),sort_keys=True)); print("CAUSAL_TEMPORAL_OOS="+json.dumps(amap(report.get("causal_temporal_oos_policy")),sort_keys=True)); print("FRAME_ERROR_COUNT="+str(report.get("frame_error_count"))); print("RECOMMENDATION="+str(report.get("recommendation"))); print("PRODUCTION_GATE_CHANGE=NO"); print("LIVE_ORDER_CHANGE=NO"); print("FULL_REPORT="+str(args.json_out)); return 0


if __name__ == "__main__": raise SystemExit(main())
