#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from screener_v33.acceptance import acceptance_evidence
from screener_v33.admission import MainAdmissionPolicy
from screener_v33.client import BinancePublicClient, ticker_from_history
from screener_v33.config import CONFIG, EvaluationContext
from screener_v33.production_path import scan_one_symbol_production_path
from screener_v33.plan_lifecycle import (
    attach_plan_generation,
    continuation_rearm_decision,
)


CASES = {
    "ZKCUSDT": {
        "search_start": "2026-07-23T02:00:00Z",
        "search_end": "2026-07-23T14:00:00Z",
        "required_lane": None,
    },
    "ZAMAUSDT": {
        "search_start": "2026-07-22T12:00:00Z",
        "search_end": "2026-07-23T14:00:00Z",
        "required_lane": "CONTINUATION_RECLAIM",
    },
}


class AdmissionEvidenceStore:
    def __init__(self, path: Optional[Path]) -> None:
        self.path = path
        self.rows: dict[str, dict[str, Any]] = {}
        if path is None:
            return
        payload = json.loads(path.read_text(encoding="utf-8"))
        for item in payload.get("checkpoints", []):
            key = pd.Timestamp(item["as_of"]).isoformat()
            self.rows[key] = item

    def checkpoint_times(
        self,
        *,
        symbol: str,
        start: pd.Timestamp,
        end: pd.Timestamp,
    ) -> list[pd.Timestamp]:
        result: list[pd.Timestamp] = []
        for key, item in self.rows.items():
            timestamp = pd.Timestamp(key)
            if not start <= timestamp <= end:
                continue
            symbols = item.get("symbols", {})
            if bool(item.get("exact", False)) and symbol in symbols:
                result.append(timestamp)
        return sorted(set(result))

    def resolve(
        self,
        checkpoint: pd.Timestamp,
        symbol: str,
        ticker: dict[str, Any],
    ) -> tuple[MainAdmissionPolicy, bool, dict[str, Any], bool]:
        key = checkpoint.isoformat()
        item = self.rows.get(key)
        if item is None:
            policy = MainAdmissionPolicy(
                market_total=1,
                market_eligible=1,
                core_threshold_usdt=float(
                    CONFIG["MAIN_CORE_ABSOLUTE_FLOOR_USDT"]
                ),
                promotion_threshold_usdt=float(
                    CONFIG["MAIN_PROMOTION_ABSOLUTE_FLOOR_USDT"]
                ),
                core_eligible=0,
                core_admitted=0,
                core_truncated=0,
                rejected_liquidity=1,
                core_symbols=(),
            )
            return policy, False, ticker, False

        core_symbols = tuple(str(value) for value in item.get(
            "core_symbols", []
        ))
        policy = MainAdmissionPolicy(
            market_total=int(item["market_total"]),
            market_eligible=int(item["market_eligible"]),
            core_threshold_usdt=float(item["core_threshold_usdt"]),
            promotion_threshold_usdt=float(
                item["promotion_threshold_usdt"]
            ),
            core_eligible=int(item.get("core_eligible", len(core_symbols))),
            core_admitted=int(item.get("core_admitted", len(core_symbols))),
            core_truncated=int(item.get("core_truncated", 0)),
            rejected_liquidity=int(item.get("rejected_liquidity", 0)),
            core_symbols=core_symbols,
        )
        symbol_evidence = item.get("symbols", {}).get(symbol, {})
        enriched = dict(ticker)
        exact_ticker = symbol_evidence.get("ticker", {})
        if isinstance(exact_ticker, dict):
            for field in (
                "lastPrice",
                "priceChangePercent",
                "quoteVolume",
                "volume",
                "count",
                "highPrice",
                "lowPrice",
                "bidPrice",
                "askPrice",
            ):
                if field in exact_ticker:
                    enriched[field] = exact_ticker[field]
        if "spread_pct" in symbol_evidence:
            enriched["spreadPct"] = symbol_evidence["spread_pct"]
        enriched["historical_admission_evidence"] = str(
            symbol_evidence.get(
                "provenance",
                symbol_evidence.get(
                    "spread_provenance",
                    "EXACT_PRODUCTION_CHECKPOINT_ARTIFACT",
                ),
            )
        )
        required_ticker_fields = {"quoteVolume", "count", "lastPrice"}
        exact = (
            bool(item.get("exact", False))
            and required_ticker_fields.issubset(enriched)
            and (
                "spreadPct" in enriched
                or ("bidPrice" in enriched and "askPrice" in enriched)
            )
        )
        return policy, symbol in core_symbols, enriched, exact


def checkpoints(
    frame: pd.DataFrame,
    peak_at: pd.Timestamp,
) -> list[pd.Timestamp]:
    pre_start = peak_at - pd.to_timedelta(6, unit="h")
    post_end = peak_at + pd.to_timedelta(12, unit="h")
    values: list[pd.Timestamp] = []
    pre = frame[
        (frame["close_time"] >= pre_start)
        & (frame["close_time"] <= peak_at)
    ]
    values.extend(pd.Timestamp(value) for value in pre["close_time"])
    post = frame[
        (frame["close_time"] > peak_at)
        & (frame["close_time"] <= post_end)
    ]
    for index, value in enumerate(post["close_time"]):
        if index % 4 == 3:
            values.append(pd.Timestamp(value))
    return sorted(set(values))


def _record_payload(record: Optional[dict[str, Any]]) -> dict[str, Any]:
    if record is None:
        return {}
    replay = record.get("historical_replay", {})
    signal = record.get("canonical_signal", {})
    return {
        "status": record.get("status"),
        "best_mode": record.get("best_mode"),
        "diagnostic_only": record.get("diagnostic_only", False),
        "failed_stage": record.get("failed_stage"),
        "blockers": record.get("blockers", []),
        "lane_results": record.get("lane_results", {}),
        "score": record.get("score", 0.0),
        "historical_status": replay.get("status"),
        "historical_reason": replay.get("reason"),
        "ready_signal_produced": replay.get(
            "ready_signal_produced", False
        ),
        "before_pump_complete": replay.get("before_pump_complete"),
        "severe_chase": replay.get("severe_chase"),
        "outcome": (replay.get("replay_outcome") or {}).get("outcome"),
        "forensics": replay.get("forensics", {}),
        "plan_generation_id": record.get("plan_generation_id"),
        "plan_generation_number": record.get("plan_generation_number", 1),
        "parent_plan_generation_id": record.get("parent_plan_generation_id"),
        "rearmed_after_invalid_before_fill": record.get(
            "rearmed_after_invalid_before_fill", False
        ),
        "rearm_evaluation": record.get("rearm_evaluation", {}),
        "plan_lifecycle": record.get("plan_lifecycle", {}),
        "signal": {
            "lane": signal.get("lane"),
            "ready_at": signal.get("ready_at"),
            "entry_zone": signal.get("entry_zone"),
            "invalid_below": signal.get("invalid_below"),
            "targets": signal.get("targets"),
        },
        "phase": record.get(
            "recent_impulse_phase",
            record.get("feature_snapshot", {}).get(
                "recent_impulse_phase", {}
            ),
        ),
        **acceptance_evidence(record),
    }


def compact_result(
    checkpoint: pd.Timestamp,
    result: dict[str, Any],
) -> dict[str, Any]:
    route = dict(result["production_path"])
    main = result.get("main_record")
    diagnostic_main = result.get("diagnostic_main_record")
    pump = result.get("pump_record")
    selected = main if main is not None else diagnostic_main
    selected_source_lane = "MAIN" if main is not None else "MAIN_DIAGNOSTIC"
    if selected is None:
        selected = pump
        selected_source_lane = "PUMP"
    if selected is None:
        selected_source_lane = "NONE"
        selected = {
            "status": "UNIVERSE_REJECT",
            "best_mode": "NONE",
            "diagnostic_only": True,
            "failed_stage": "PUMP_PROMOTION_GATE",
            "blockers": route.get("promotion_reasons", []),
            "lane_results": {},
            "score": 0.0,
        }
    return {
        "checkpoint": checkpoint.isoformat(),
        "selected_source_lane": selected_source_lane,
        **_record_payload(selected),
        "production_path": route,
        "pump_record": _record_payload(pump),
        "diagnostic_main_record": _record_payload(diagnostic_main),
    }


def summarize_case(records: list[dict[str, Any]], peak_at: pd.Timestamp) -> dict[str, Any]:
    def first_time(predicate) -> Optional[str]:
        for item in records:
            if predicate(item):
                return item["checkpoint"]
        return None

    first_ready_record = next((
        item for item in records
        if item.get("ready_signal_produced") is True
    ), None)
    first_ready = (
        first_ready_record.get("signal", {}).get("ready_at")
        if first_ready_record is not None else None
    )
    lead = None
    if first_ready is not None:
        lead = round(
            (peak_at - pd.Timestamp(first_ready)).total_seconds(), 3
        )
    return {
        "peak_at": peak_at.isoformat(),
        "pump_detected": any(
            item.get("production_path", {}).get("pump_detected")
            for item in records
        ),
        "promotion_considered": any(
            item.get("production_path", {}).get("promotion_considered")
            for item in records
        ),
        "promotion_passed": any(
            item.get("production_path", {}).get("promotion_passed")
            for item in records
        ),
        "main_promoted_match": any(
            item.get("production_path", {}).get("main_promoted_match")
            for item in records
        ),
        "first_wait_trigger": first_time(
            lambda item: item.get("status") == "WAIT_TRIGGER"
        ),
        "first_ready": first_ready,
        "lead_time_to_peak": lead,
        "lead_time_to_peak_seconds": lead,
        "rearm_generation_count": sum(
            1 for item in records
            if item.get("rearmed_after_invalid_before_fill") is True
        ),
        "first_rearm_checkpoint": first_time(
            lambda item: item.get(
                "rearmed_after_invalid_before_fill"
            ) is True
        ),
        "first_rearm_ready": first_time(
            lambda item: item.get(
                "rearmed_after_invalid_before_fill"
            ) is True and item.get("ready_signal_produced") is True
        ),
        "admission_evidence_exact": all(
            item.get("production_path", {}).get(
                "admission_evidence_exact", False
            )
            for item in records
        ) if records else False,
    }


def run_case(
    client: BinancePublicClient,
    evidence: AdmissionEvidenceStore,
    symbol: str,
    spec: dict[str, Any],
) -> dict[str, Any]:
    start = pd.Timestamp(spec["search_start"])
    end = pd.Timestamp(spec["search_end"])
    frame = client.get_klines_between_paginated(
        symbol=symbol,
        interval="15m",
        start=start,
        end=end,
    )
    if frame.empty:
        return {"symbol": symbol, "status": "FAIL_NO_MARKET_DATA", "records": []}

    peak_row = frame.loc[frame["high"].astype(float).idxmax()]
    peak_at = pd.Timestamp(peak_row["close_time"])
    peak_price = float(peak_row["high"])
    records: list[dict[str, Any]] = []
    previous_invalid_continuation: Optional[dict[str, Any]] = None

    exact_checkpoints = evidence.checkpoint_times(
        symbol=symbol,
        start=start,
        end=end,
    )
    evaluation_checkpoints = (
        exact_checkpoints if exact_checkpoints else checkpoints(frame, peak_at)
    )

    for checkpoint in evaluation_checkpoints:
        replay_end = peak_at + pd.to_timedelta(4, unit="h")
        replay_hours = max(
            1,
            int(math.ceil((replay_end - checkpoint).total_seconds() / 3600.0)),
        )
        context = EvaluationContext(as_of=checkpoint, historical=True)
        ticker = ticker_from_history(client, symbol, checkpoint)
        policy, core_admitted, ticker, exact = evidence.resolve(
            checkpoint,
            symbol,
            ticker,
        )
        result = scan_one_symbol_production_path(
            client=client,
            symbol=symbol,
            context=context,
            admission_policy=policy,
            core_admitted=core_admitted,
            replay_hours=replay_hours,
            ticker_override=ticker,
            admission_evidence_exact=exact,
            diagnostic_main_on_rejection=(
                spec.get("required_lane") == "CONTINUATION_RECLAIM"
            ),
        )

        selected_key = (
            "main_record"
            if result.get("main_record") is not None
            else "diagnostic_main_record"
        )
        selected = result.get(selected_key)
        if (
            selected is not None
            and str(selected.get("best_mode")) == "CONTINUATION_RECLAIM"
        ):
            if previous_invalid_continuation is not None:
                decision = continuation_rearm_decision(
                    previous_invalid_continuation, selected
                )
                selected["rearm_evaluation"] = decision
                previous_generation = int(
                    previous_invalid_continuation.get(
                        "plan_generation_number", 1
                    )
                )
                max_generations = int(
                    CONFIG[
                        "CONTINUATION_REARM_MAX_GENERATIONS_PER_EPISODE"
                    ]
                )
                if decision.get("passed") and previous_generation < max_generations:
                    selected = attach_plan_generation(
                        selected,
                        generation_number=previous_generation + 1,
                        parent_generation_id=decision.get(
                            "previous_plan_generation_id"
                        ),
                        rearmed_after_invalid_before_fill=True,
                        rearm_evidence=decision,
                    )
                    replay = selected.get("historical_replay", {})
                    if isinstance(replay, dict):
                        replay.update({
                            "plan_generation_id": selected.get(
                                "plan_generation_id"
                            ),
                            "plan_generation_number": selected.get(
                                "plan_generation_number"
                            ),
                            "parent_plan_generation_id": selected.get(
                                "parent_plan_generation_id"
                            ),
                            "rearmed_after_invalid_before_fill": True,
                            "rearm_evidence": decision,
                        })
                    result[selected_key] = selected

            replay = selected.get("historical_replay", {})
            if str(replay.get("status")) == "INVALID_BEFORE_READY":
                previous_invalid_continuation = selected

        records.append(compact_result(checkpoint, result))

    return {
        "symbol": symbol,
        "required_lane": spec["required_lane"],
        "search_start": start.isoformat(),
        "search_end": end.isoformat(),
        "peak_at": peak_at.isoformat(),
        "peak_price": peak_price,
        "checkpoint_source": (
            "EXACT_ADMISSION_ARTIFACT"
            if exact_checkpoints else "CANDLE_SWEEP_FAIL_CLOSED"
        ),
        "production_path_summary": summarize_case(records, peak_at),
        "records": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="acceptance_v3329_ZKC_ZAMA/discovery_sweep_v3329.json",
    )
    parser.add_argument(
        "--admission-evidence",
        type=Path,
        help=(
            "JSON checkpoint market-policy + exact historical spread evidence. "
            "Without it the sweep runs fail-closed diagnostic promotion."
        ),
    )
    args = parser.parse_args()

    client = BinancePublicClient()
    evidence = AdmissionEvidenceStore(args.admission_evidence)
    cases = [
        run_case(client, evidence, symbol, spec)
        for symbol, spec in CASES.items()
    ]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(cases, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"DISCOVERY_SWEEP_JSON={output}")
    for case in cases:
        summary = case.get("production_path_summary", {})
        print(
            f"{case['symbol']}: peak={case.get('peak_price')} "
            f"at={case.get('peak_at')} checkpoints={len(case.get('records', []))} "
            f"pump={summary.get('pump_detected')} "
            f"promotion={summary.get('promotion_passed')} "
            f"ready={summary.get('first_ready')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
