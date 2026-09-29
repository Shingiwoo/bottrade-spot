#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.sonar_fast_qualification_v1 import (
    MAX_SYMBOLS_PER_CYCLE,
    MODEL,
    build_snapshot,
    qualify_candidate,
    select_candidates,
)

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def load_json(path: Path) -> Mapping[str, Any]:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, Mapping) else {}


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, default=str)
        + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def append_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(
                json.dumps(dict(row), ensure_ascii=False, sort_keys=True, default=str)
                + "\n"
            )


def phase5_index(payload: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {
        str(row.get("symbol") or "").upper(): row
        for row in (payload.get("observations") or [])
        if isinstance(row, Mapping) and row.get("symbol")
    }


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    p.add_argument("--state-root", type=Path)
    p.add_argument("--fast-strength-latest", type=Path)
    p.add_argument("--max-symbols", type=int, default=MAX_SYMBOLS_PER_CYCLE)
    return p


def main() -> int:
    args = parser().parse_args()
    runtime_root = args.runtime_root
    state_root = args.state_root or (
        runtime_root / "research" / "spot_v4_sonar_fast_qualification_v1"
    )
    sonar_path = (
        runtime_root
        / "research"
        / "spot_v4_unified_attention_sonar_v1"
        / "latest.json"
    )
    micro_path = (
        runtime_root
        / "research"
        / "spot_v4_micro_sonar_observer_v1"
        / "latest.json"
    )
    threshold_path = (
        runtime_root
        / "research"
        / "spot_v4_sonar_threshold_shadow_v1"
        / "latest.json"
    )
    precursor_path = (
        runtime_root
        / "research"
        / "spot_v4_major_mover_precursor_v1"
        / "latest.json"
    )
    fast_strength_path = args.fast_strength_latest or (
        runtime_root
        / "research"
        / "spot_v4_fast_strength_ingress_v1"
        / "latest.json"
    )
    pending_decision_path = (
        runtime_root
        / "research"
        / "spot_v4_signal_dev_paper_v1"
        / "fast_ready_pending_decision.json"
    )
    state_path = state_root / "state.json"
    latest_path = state_root / "latest.json"
    events_path = state_root / "events.jsonl"

    sonar = load_json(sonar_path)
    micro = load_json(micro_path)
    threshold = load_json(threshold_path)
    precursor = load_json(precursor_path)
    fast_strength = load_json(fast_strength_path)
    pending_decision = load_json(pending_decision_path)
    prior_state = load_json(state_path)

    if not sonar or not micro:
        print("ERROR=SONAR_OR_MICRO_SOURCE_UNAVAILABLE")
        return 2

    selected = select_candidates(
        sonar,
        micro,
        precursor_payload=precursor or None,
        fast_strength_payload=fast_strength or None,
        pending_decision_payload=pending_decision or None,
        prior_state=prior_state or None,
        max_symbols=max(1, min(int(args.max_symbols), MAX_SYMBOLS_PER_CYCLE)),
    )
    threshold_by_symbol = phase5_index(threshold)
    sonar_by_symbol = {
        str(row.get("symbol") or "").upper(): row
        for row in (sonar.get("rows") or [])
        if isinstance(row, Mapping) and row.get("symbol")
    }
    micro_by_symbol = {
        str(row.get("symbol") or "").upper(): row
        for row in (micro.get("rows") or [])
        if isinstance(row, Mapping) and row.get("symbol")
    }
    precursor_by_symbol = {
        str(row.get("symbol") or "").upper(): row
        for row in (precursor.get("rows") or [])
        if isinstance(row, Mapping) and row.get("symbol")
    }

    client = BinancePublicClient()
    btc_frames: dict[str, Any] = {}
    fetch_errors: list[dict[str, str]] = []
    requests = 0
    for tf, limit in (("1h", 80), ("15m", 100), ("5m", 120)):
        try:
            btc_frames[tf] = client.get_klines("BTCUSDT", tf, limit)
            requests += 1
        except Exception as exc:
            fetch_errors.append(
                {
                    "symbol": "BTCUSDT",
                    "timeframe": tf,
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:240],
                }
            )

    results: list[dict[str, Any]] = []
    selected_symbols: list[str] = []
    for item in selected:
        symbol = str(item["symbol"]).upper()
        selected_symbols.append(symbol)
        frames: dict[str, Any] = {}
        symbol_failed = False
        for tf, limit in (("4h", 80), ("1h", 100), ("15m", 120), ("5m", 150)):
            try:
                frames[tf] = client.get_klines(symbol, tf, limit)
                requests += 1
            except Exception as exc:
                symbol_failed = True
                fetch_errors.append(
                    {
                        "symbol": symbol,
                        "timeframe": tf,
                        "error_type": type(exc).__name__,
                        "error": str(exc)[:240],
                    }
                )
        if symbol_failed:
            results.append(
                {
                    "model": MODEL,
                    "schema_version": "1.0.0",
                    "symbol": symbol,
                    "qualification_status": "INVALID",
                    "reason_codes": ["BINANCE_KLINE_FETCH_INCOMPLETE"],
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                    "shadow_only": True,
                    "ready_mutation": False,
                    "paper_mutation": False,
                    "telegram_mutation": False,
                    "be_mutation": False,
                    "live_order_change": False,
                    "sonar_context": {
                        "sonar_state": item["sonar"].get("sonar_state"),
                        "attention_score": item["sonar"].get("attention_score"),
                        "source_class": item["sonar"].get("source_class"),
                        "micro_state": item["micro"].get("micro_state"),
                        "major_mover_state": item.get("major_mover_precursor", {}).get("state"),
                    },
                    "major_mover_precursor": dict(item.get("major_mover_precursor") or {}),
                    "major_mover_non_blocking": True,
                    "fast_strength_context": dict(item.get("fast_strength") or {}),
                }
            )
            continue

        results.append(
            qualify_candidate(
                symbol=symbol,
                frames=frames,
                btc_frames=btc_frames,
                sonar_row=sonar_by_symbol.get(symbol) or item["sonar"],
                micro_row=micro_by_symbol.get(symbol) or item["micro"],
                threshold_observation=threshold_by_symbol.get(symbol),
                major_mover_row=(
                    precursor_by_symbol.get(symbol)
                    or item.get("major_mover_precursor")
                ),
                fast_strength_row=item.get("fast_strength"),
            )
        )

    telemetry = {
        "candidate_pool_detected": len(
            select_candidates(
                sonar,
                micro,
                precursor_payload=precursor or None,
                fast_strength_payload=fast_strength or None,
                pending_decision_payload=pending_decision or None,
                prior_state=prior_state or None,
                max_symbols=1000,
            )
        ),
        "selected_count": len(selected_symbols),
        "selected_symbols": selected_symbols,
        "pending_decision_queue_available": bool(pending_decision),
        "pending_decision_queue_count": len(pending_decision.get("rows") or []) if pending_decision else 0,
        "pending_decision_selected_count": sum(bool(item.get("pending_decision")) for item in selected),
        "pending_decision_selected_symbols": [
            str(item.get("symbol") or "")
            for item in selected
            if item.get("pending_decision")
        ],
        "wait_retest_requalification_selected_count": sum(
            bool(item.get("wait_retest_requalification"))
            for item in selected
        ),
        "wait_retest_requalification_selected_symbols": [
            str(item.get("symbol") or "")
            for item in selected
            if item.get("wait_retest_requalification")
        ],
        "allocation_policy": (
            "2_PENDING_PLUS_1_WAIT_RETEST_REQUAL_PLUS_2_HOT_PLUS_1_FAIRNESS_"
            "WITH_UNUSED_RETURN_V1"
        ),
        "binance_kline_requests": requests,
        "fetch_error_count": len(fetch_errors),
        "fetch_errors": fetch_errors,
        "global_deep_scan": False,
        "detected_symbols_only": True,
        "btc_shared_once_per_cycle": True,
        "max_symbols_per_cycle": MAX_SYMBOLS_PER_CYCLE,
        "major_mover_precursor_available": bool(precursor),
        "major_mover_precursor_model": precursor.get("model") if precursor else None,
        "major_mover_precursor_non_blocking": True,
        "fast_strength_ingress_available": bool(fast_strength),
        "fast_strength_ingress_model": fast_strength.get("model") if fast_strength else None,
        "fast_strength_ingress_priority_only": True,
        "normal_10_20_30pct_path_preserved": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    snapshot = build_snapshot(results, fetch_telemetry=telemetry)

    contexts = dict(prior_state.get("contexts") or {}) if prior_state else {}
    events: list[dict[str, Any]] = []
    for row in snapshot["rows"]:
        symbol = str(row.get("symbol") or "")
        old = contexts.get(symbol) if isinstance(contexts.get(symbol), Mapping) else {}
        old_status = str(old.get("qualification_status") or "")
        new_status = str(row.get("qualification_status") or "")
        if old_status and old_status != new_status:
            events.append(
                {
                    "model": f"{MODEL}_EVENT",
                    "schema_version": "1.0.0",
                    "observed_at": snapshot["evaluated_at"],
                    "symbol": symbol,
                    "event": "QUALIFICATION_STATUS_CHANGED",
                    "from": old_status,
                    "to": new_status,
                    "decision_authority": "NONE",
                    "execution_effect": "NONE",
                }
            )
        contexts[symbol] = {
            "symbol": symbol,
            "last_qualified_at": snapshot["evaluated_at"],
            "qualification_status": new_status,
            "candidate_stage": row.get("candidate_stage"),
            "reason_codes": row.get("reason_codes") or [],
            "fast_strength_episode_id": _map(
                row.get("fast_strength_context")
            ).get("episode_id"),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        }

    state = {
        "model": f"{MODEL}_STATE",
        "schema_version": "1.0.0",
        "evaluated_at": snapshot["evaluated_at"],
        "contexts": contexts,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)
    append_jsonl(events_path, events)

    statuses = snapshot["counts"]["statuses"]
    print(f"MODEL={MODEL}")
    print(f"SELECTED={len(selected_symbols)}")
    print(f"BINANCE_KLINE_REQUESTS={requests}")
    for status in (
        "EARLY_ENTRY_VALID",
        "BREAKOUT_CONFIRMATION",
        "SECOND_LEG_ARMED",
        "REACCEL_WATCH",
        "WAIT_RETEST",
        "WAIT_PULLBACK",
        "WAIT_RECLAIM",
        "CHASE",
        "INVALID",
    ):
        print(f"{status}={statuses.get(status, 0)}")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    print(f"LATEST={latest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
