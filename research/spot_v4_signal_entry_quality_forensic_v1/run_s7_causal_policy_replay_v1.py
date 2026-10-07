#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.causal_market_context_v1 import market_features
from screener_v33.spot_v4.unified_market_context_v1 import _relative_strength_from_features
from screener_v33.spot_v4.unified_invalidation_research_v1 import build_invalidation_registry
from screener_v33.spot_v4.final_qualification_research_v1 import (
    _active_resistance_gate,
    _execution_readiness_gate,
    _momentum_flow_gate,
    _select_lane_invalidation,
    _support_safe_invalidation,
)

MODEL = "SPOT_V4_P0_S7_CAUSAL_POLICY_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
POLICY_SESSIONS = ["S2", "S3", "S4", "S5", "S6"]


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(UTC)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _cutoff_ok(value: Any, cut: datetime) -> bool:
    if value in (None, ""):
        return False
    return _dt(str(value)) <= cut


def _btc_map(raw: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "btc_ret_5m_pct": raw.get("ret_5m_pct"),
        "btc_ret_15m_pct": raw.get("ret_15m_pct"),
        "btc_ret_15m_prev_pct": raw.get("ret_15m_prev_pct"),
        "btc_ret_1h_pct": raw.get("ret_1h_pct"),
        "btc_ret_1h_prev_pct": raw.get("ret_1h_prev_pct"),
        "btc_ret_4h_pct": raw.get("ret_4h_pct"),
    }


def _phase3_at(
    *,
    client: BinancePublicClient,
    signal: Mapping[str, Any],
    cut_name: str,
) -> dict[str, Any]:
    cut_field = "decision_at" if cut_name == "decision" else "admitted_at"
    cut = _dt(str(signal[cut_field]))
    symbol = str(signal["symbol"]).upper()
    coin = market_features(client, symbol, cut)
    btc_raw = market_features(client, "BTCUSDT", cut)
    rs = _relative_strength_from_features(coin, _btc_map(btc_raw))
    context = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.6.0",
        "observed_at": _iso(cut),
        "counts": {"opportunities": 1},
        "contexts": [
            {
                "market_context_id": f"S7-{signal['opportunity_id']}-{cut_name}",
                "opportunity_id": signal["opportunity_id"],
                "symbol": symbol,
                "side": "LONG",
                "source_class": "S7_CAUSAL_REPLAY",
                "sources": ["S7_CAUSAL_REPLAY"],
                "observed_at": _iso(cut),
                "market_data_as_of": _iso(cut),
                "context_complete": True,
                "causal_boundary_verified": True,
                "coin_context": coin,
                "relative_strength": rs,
            }
        ],
    }
    registry = build_invalidation_registry(
        market_context_state=context,
        client=client,
        evaluated_at=cut,
        max_workers=1,
    )
    row = registry["contexts"][0]
    if row.get("causal_boundary_verified") is not True:
        raise RuntimeError(f"PHASE3_CAUSAL_REPLAY_FAILED:{signal['public_id']}:{cut_name}:{row.get('error_code')}")
    cutoffs = row.get("source_cutoffs") or {}
    future_leak_free = (
        _cutoff_ok(coin.get("closed_bar_cutoff_at"), cut)
        and _cutoff_ok(cutoffs.get("5m_closed_bar_cutoff_at"), cut)
        and _cutoff_ok(cutoffs.get("15m_closed_bar_cutoff_at"), cut)
    )
    return {
        "cut_at": _iso(cut),
        "coin_context": coin,
        "relative_strength": rs,
        "phase3": row,
        "future_leak_free": future_leak_free,
    }


def _candidate(inv: Mapping[str, Any], provenance: str) -> dict[str, Any]:
    anchor = deepcopy(inv.get("anchor") or {})
    return {
        "scope": inv.get("scope"),
        "timeframe": inv.get("timeframe"),
        "anchor": anchor,
        "canonical_sl": False,
        "stop_widening": "FORBIDDEN",
        "provenance": provenance,
        "causal_boundary_verified": bool(anchor and anchor.get("confirmed_at")),
    }


def _fixed_invalidation(
    *,
    signal: Mapping[str, Any],
    decision_phase3: Mapping[str, Any],
) -> dict[str, Any]:
    row = {
        "side": "LONG",
        "candidate_entry_reference": float(signal["entry_reference"]),
        "candidate_invalidation": _candidate(
            decision_phase3["generation_invalidation"],
            "S7_REPLAY_PHASE3_GENERATION",
        ),
        "thesis_invalidation_reference": _candidate(
            decision_phase3["thesis_invalidation"],
            "S7_REPLAY_PHASE3_THESIS",
        ),
        "support_resistance_geometry": deepcopy(
            decision_phase3.get("support_resistance_geometry") or {}
        ),
    }
    lane = str(signal["lane"]).upper()
    selected, selection = _select_lane_invalidation(row, lane=lane)
    if selected is None:
        return {
            "pass": False,
            "status": "WAIT_INVALIDATION_AUTHORITY",
            "reason": "LANE_STRUCTURAL_INVALIDATION_EVIDENCE_MISSING",
            "selection": selection,
            "selected": None,
        }
    safe, safe_selection = _support_safe_invalidation(
        row,
        lane=lane,
        selected=selected,
        selection=selection,
    )
    if safe is None:
        return {
            "pass": False,
            "status": "WAIT_SUPPORT_SAFE_INVALIDATION",
            "reason": "STRUCTURAL_STOP_NOT_SUPPORT_SAFE",
            "selection": safe_selection,
            "selected": None,
        }
    return {
        "pass": True,
        "status": "PASS_INVALIDATION",
        "reason": None,
        "selection": safe_selection,
        "selected": safe,
    }


def _dynamic_gates(phase3: Mapping[str, Any]) -> dict[str, Any]:
    resistance = _active_resistance_gate(
        {"entry_support_resistance_geometry": phase3.get("support_resistance_geometry") or {}}
    )
    execution = _execution_readiness_gate(
        {"entry_execution_readiness": phase3.get("execution_readiness") or {}}
    )
    momentum = _momentum_flow_gate(
        {"entry_momentum_flow_guard": phase3.get("momentum_flow_guard") or {}}
    )
    if resistance.get("gate_pass") is not True:
        blocker = {
            "status": "WAIT_ACTIVE_RESISTANCE",
            "reason": resistance.get("state"),
            "session": "S4",
        }
    elif execution.get("gate_pass") is not True:
        blocker = {
            "status": "WAIT_EXECUTION_READINESS",
            "reason": execution.get("state"),
            "session": "S5",
        }
    elif momentum.get("gate_pass") is not True:
        blocker = {
            "status": "WAIT_MOMENTUM_FLOW",
            "reason": momentum.get("state"),
            "session": "S6",
        }
    else:
        blocker = None
    return {
        "resistance": resistance,
        "execution_readiness": execution,
        "momentum_flow": momentum,
        "blocker": blocker,
    }


def _source_parity(signal: Mapping[str, Any], replay: Mapping[str, Any], cut_name: str) -> dict[str, Any]:
    src = signal["cuts"][cut_name]
    p3 = replay["phase3"]
    technical = p3.get("momentum_flow_guard") or {}
    m5 = technical.get("momentum_5m") or {}
    m15 = technical.get("momentum_15m") or {}
    src5 = src["timeframes"]["5m"]
    src15 = src["timeframes"]["15m"]
    rs = replay["relative_strength"]
    current5 = float(m5["macd_hist"])
    current15 = float(m15["macd_hist"])
    source5 = float(src5["macd"]["hist"])
    source15 = float(src15["macd"]["hist"])
    def sign(value: float) -> int:
        return 1 if value > 0 else -1 if value < 0 else 0
    checks = {
        "5m_close_abs": abs(float(replay["coin_context"]["latest_closed_5m_price"]) - float(src5["close"])),
        "5m_macd_hist_abs": abs(current5 - source5),
        "15m_macd_hist_abs": abs(current15 - source15),
        "5m_macd_direction_match": sign(current5) == sign(source5),
        "15m_macd_direction_match": sign(current15) == sign(source15),
        "rs_1h_abs_pp": abs(float(rs["coin_vs_btc_1h_pct_points"]) - float(src["rs_vs_btc_pp"]["1h"])),
    }
    # Hard parity is based on market-cut identity (exact close and RS) plus
    # MACD direction. Absolute MACD values may differ slightly because S6
    # deliberately uses a bounded 120-bar EMA warm-up while the original
    # forensic extractor used a longer history.
    passed = (
        checks["5m_close_abs"] <= max(1e-12, abs(float(src5["close"])) * 1e-9)
        and checks["rs_1h_abs_pp"] <= 1e-9
        and checks["5m_macd_direction_match"]
        and checks["15m_macd_direction_match"]
    )
    return {"pass": passed, "diffs": checks}


def _cut_summary(
    *,
    phase3_replay: Mapping[str, Any],
    dynamic: Mapping[str, Any],
    source_signal: Mapping[str, Any],
    cut_name: str,
) -> dict[str, Any]:
    p3 = phase3_replay["phase3"]
    sr = p3.get("support_resistance_geometry") or {}
    return {
        "cut_at": phase3_replay["cut_at"],
        "future_leak_free": phase3_replay["future_leak_free"],
        "source_parity": _source_parity(source_signal, phase3_replay, cut_name),
        "reference_price": p3.get("entry_reference_observed"),
        "s_r": {
            "inside_active_resistance": sr.get("inside_active_resistance"),
            "nearest_resistance_room_pct": sr.get("nearest_resistance_room_pct"),
            "resistance_gate_state": dynamic["resistance"].get("state"),
            "resistance_gate_pass": dynamic["resistance"].get("gate_pass"),
            "nearest_support": sr.get("nearest_support"),
            "nearest_resistance": sr.get("nearest_resistance"),
            "structural_invalid_long": sr.get("structural_invalid_long"),
        },
        "execution_readiness": {
            "state": dynamic["execution_readiness"].get("state"),
            "mode": dynamic["execution_readiness"].get("mode"),
            "gate_pass": dynamic["execution_readiness"].get("gate_pass"),
        },
        "momentum_flow": {
            "state": dynamic["momentum_flow"].get("state"),
            "gate_pass": dynamic["momentum_flow"].get("gate_pass"),
            "severe_ltf_cooling": dynamic["momentum_flow"].get("severe_ltf_cooling"),
            "flow_weak": dynamic["momentum_flow"].get("flow_weak"),
            "flow_recovering": dynamic["momentum_flow"].get("flow_recovering"),
            "rs_deteriorating": dynamic["momentum_flow"].get("rs_deteriorating"),
            "rs_slope_15m_pp": (dynamic["momentum_flow"].get("relative_strength") or {}).get("rs_slope_15m_pp"),
            "rs_slope_1h_pp": (dynamic["momentum_flow"].get("relative_strength") or {}).get("rs_slope_1h_pp"),
        },
        "first_dynamic_blocker": dynamic["blocker"],
    }


def _assess(signal: Mapping[str, Any], new_admission_state: str) -> dict[str, Any]:
    wait = new_admission_state != "READY"
    terminal = str(signal.get("state") or "")
    highest_tp = int(signal.get("highest_tp_hit") or 0)
    mfe = float(signal.get("mfe_pct") or 0.0)
    likely_bad = terminal == "INVALID" and highest_tp == 0
    evidence_positive = terminal == "OPEN" or highest_tp > 0 or mfe >= 4.0
    return {
        "outcome_used_for_policy_decision": False,
        "likely_false_positive_prevented": bool(wait and likely_bad),
        "potential_false_negative_review": bool(wait and evidence_positive and terminal != "EXECUTION_REJECTED"),
        "historical_terminal": terminal,
        "historical_highest_tp_hit": highest_tp,
        "historical_mfe_pct": mfe,
        "historical_mae_pct": signal.get("mae_pct"),
    }


def replay_one(client: BinancePublicClient, path: Path) -> dict[str, Any]:
    signal = json.loads(path.read_text(encoding="utf-8"))
    decision_replay = _phase3_at(client=client, signal=signal, cut_name="decision")
    admission_replay = _phase3_at(client=client, signal=signal, cut_name="admission")

    inv = _fixed_invalidation(signal=signal, decision_phase3=decision_replay["phase3"])
    decision_dynamic = _dynamic_gates(decision_replay["phase3"])
    admission_dynamic = _dynamic_gates(admission_replay["phase3"])

    if not inv["pass"]:
        persistent = {
            "status": inv["status"],
            "reason": inv["reason"],
            "session": "S2" if inv["status"] == "WAIT_INVALIDATION_AUTHORITY" else "S3",
        }
        decision_state = inv["status"]
        admission_state = inv["status"]
        decision_blocker = persistent
        admission_blocker = persistent
    else:
        decision_blocker = decision_dynamic["blocker"]
        admission_blocker = admission_dynamic["blocker"]
        decision_state = decision_blocker["status"] if decision_blocker else "READY"
        admission_state = admission_blocker["status"] if admission_blocker else "READY"

    selected = inv.get("selected") or {}
    anchor = selected.get("anchor") if isinstance(selected.get("anchor"), Mapping) else {}
    source_old_decision = "READY"
    result = {
        "bs": signal["bs"],
        "public_id": signal["public_id"],
        "signal_id": signal["signal_id"],
        "symbol": signal["symbol"],
        "lane": signal["lane"],
        "generation_id": signal["generation_id"],
        "opportunity_id": signal["opportunity_id"],
        "source_sha256": _sha(path),
        "old": {
            "decision": source_old_decision,
            "invalidation_timeframe": signal.get("invalid_tf"),
            "invalidation_price": signal.get("invalid_below"),
            "decision_inside_active_resistance": signal["cuts"]["decision"]["snr"].get("inside_active_resistance"),
            "admission_inside_active_resistance": signal["cuts"]["admission"]["snr"].get("inside_active_resistance"),
            "historical_terminal": signal.get("state"),
        },
        "new": {
            "decision_cut_state": decision_state,
            "admission_cut_state": admission_state,
            "decision_blocker": decision_blocker,
            "admission_blocker": admission_blocker,
            "invalidation": {
                "status": inv["status"],
                "selected_timeframe": selected.get("timeframe"),
                "selected_scope": selected.get("scope"),
                "selected_price": anchor.get("price"),
                "selection": inv.get("selection"),
            },
            "decision_cut": _cut_summary(
                phase3_replay=decision_replay,
                dynamic=decision_dynamic,
                source_signal=signal,
                cut_name="decision",
            ),
            "admission_cut": _cut_summary(
                phase3_replay=admission_replay,
                dynamic=admission_dynamic,
                source_signal=signal,
                cut_name="admission",
            ),
        },
    }
    result["delta"] = {
        "old_to_new_admission": f"{source_old_decision}->{admission_state}",
        "changed": admission_state != source_old_decision,
        **_assess(signal, admission_state),
    }
    if signal.get("state") == "EXECUTION_REJECTED":
        result["delta"]["execution_rejection_control"] = (
            "PRESERVED_IF_REACHED"
            if admission_state == "READY"
            else "PREEMPTED_BY_EARLIER_ENTRY_POLICY_EXECUTION_VALIDATOR_UNCHANGED"
        )
    return result


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = [
        "bs", "symbol", "lane", "old_decision", "new_decision_cut", "new_admission_cut",
        "old_invalid_tf", "new_invalid_tf", "new_invalid_price", "decision_blocker",
        "admission_blocker", "decision_sr", "admission_sr", "decision_execution",
        "admission_execution", "decision_momentum", "admission_momentum",
        "historical_terminal", "highest_tp_hit", "mfe_pct", "mae_pct",
        "likely_false_positive_prevented", "potential_false_negative_review",
        "future_leak_free", "source_parity_pass",
    ]
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            new = row["new"]
            delta = row["delta"]
            writer.writerow({
                "bs": row["bs"],
                "symbol": row["symbol"],
                "lane": row["lane"],
                "old_decision": row["old"]["decision"],
                "new_decision_cut": new["decision_cut_state"],
                "new_admission_cut": new["admission_cut_state"],
                "old_invalid_tf": row["old"]["invalidation_timeframe"],
                "new_invalid_tf": new["invalidation"]["selected_timeframe"],
                "new_invalid_price": new["invalidation"]["selected_price"],
                "decision_blocker": (new["decision_blocker"] or {}).get("reason"),
                "admission_blocker": (new["admission_blocker"] or {}).get("reason"),
                "decision_sr": new["decision_cut"]["s_r"]["resistance_gate_state"],
                "admission_sr": new["admission_cut"]["s_r"]["resistance_gate_state"],
                "decision_execution": new["decision_cut"]["execution_readiness"]["state"],
                "admission_execution": new["admission_cut"]["execution_readiness"]["state"],
                "decision_momentum": new["decision_cut"]["momentum_flow"]["state"],
                "admission_momentum": new["admission_cut"]["momentum_flow"]["state"],
                "historical_terminal": delta["historical_terminal"],
                "highest_tp_hit": delta["historical_highest_tp_hit"],
                "mfe_pct": delta["historical_mfe_pct"],
                "mae_pct": delta["historical_mae_pct"],
                "likely_false_positive_prevented": delta["likely_false_positive_prevented"],
                "potential_false_negative_review": delta["potential_false_negative_review"],
                "future_leak_free": (
                    new["decision_cut"]["future_leak_free"]
                    and new["admission_cut"]["future_leak_free"]
                ),
                "source_parity_pass": (
                    new["decision_cut"]["source_parity"]["pass"]
                    and new["admission_cut"]["source_parity"]["pass"]
                ),
            })


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-dir", type=Path, required=True)
    ap.add_argument("--output-json", type=Path, required=True)
    ap.add_argument("--output-csv", type=Path, required=True)
    args = ap.parse_args()

    paths = sorted(
        p for p in args.source_dir.glob("BS*_forensic_replay_v1.json")
        if "_causal_technical_" not in p.name
    )
    if len(paths) != 23:
        raise SystemExit(f"EXPECTED_23_SOURCE_FILES_GOT_{len(paths)}")

    client = BinancePublicClient()
    rows = [replay_one(client, path) for path in paths]
    rows.sort(key=lambda row: int(row["bs"]))

    decisions = Counter(row["new"]["admission_cut_state"] for row in rows)
    decision_cut = Counter(row["new"]["decision_cut_state"] for row in rows)
    blockers = Counter(
        str((row["new"]["admission_blocker"] or {}).get("reason") or "NONE")
        for row in rows
    )
    lanes = Counter(str(row["lane"]) for row in rows)
    future_ok = all(
        row["new"]["decision_cut"]["future_leak_free"]
        and row["new"]["admission_cut"]["future_leak_free"]
        for row in rows
    )
    parity_ok = all(
        row["new"]["decision_cut"]["source_parity"]["pass"]
        and row["new"]["admission_cut"]["source_parity"]["pass"]
        for row in rows
    )
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "policy_sessions_replayed": POLICY_SESSIONS,
        "source_dir": str(args.source_dir),
        "source_count": len(paths),
        "replay_method": "LIVE_PUBLIC_BINANCE_HISTORICAL_CLOSED_KLINES_PLUS_FROZEN_SIGNAL_IDENTITY",
        "decision_logic_reads_historical_outcome": False,
        "future_leak_free": future_ok,
        "source_feature_parity_pass": parity_ok,
        "summary": {
            "signals": len(rows),
            "lanes": dict(sorted(lanes.items())),
            "new_decision_cut_states": dict(sorted(decision_cut.items())),
            "new_admission_cut_states": dict(sorted(decisions.items())),
            "admission_blockers": dict(sorted(blockers.items())),
            "changed_from_old_ready": sum(row["delta"]["changed"] for row in rows),
            "remain_ready": sum(row["new"]["admission_cut_state"] == "READY" for row in rows),
            "likely_false_positive_prevented": sum(
                row["delta"]["likely_false_positive_prevented"] for row in rows
            ),
            "potential_false_negative_review": sum(
                row["delta"]["potential_false_negative_review"] for row in rows
            ),
        },
        "controls": {
            "RLC_806": next(row for row in rows if int(row["bs"]) == 900000806),
            "NOM_812": next(row for row in rows if int(row["bs"]) == 900000812),
            "WIN_809": next(row for row in rows if int(row["bs"]) == 900000809),
        },
        "rows": rows,
    }
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(args.output_csv, rows)
    print(json.dumps(payload["summary"], indent=2, sort_keys=True))
    print(f"FUTURE_LEAK_FREE={future_ok}")
    print(f"SOURCE_FEATURE_PARITY_PASS={parity_ok}")
    return 0 if future_ok and parity_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
