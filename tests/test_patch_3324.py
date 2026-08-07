import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.acceptance import (
    progress_stage,
    select_highest_progress_record,
)
from screener_v33.admission import MainAdmissionPolicy, ticker_spread_pct
from screener_v33.client import ticker_from_history
from screener_v33.config import VERSION, EvaluationContext
from screener_v33.production_path import scan_one_symbol_production_path
from screener_v33.replay_forensics import (
    initial_replay_forensics,
    observe_market_touch,
    observe_strategy_contract,
)
from screener_v33.trade_plan import (
    blocked_trade_plan_invariant,
    ensure_plan_blockers,
    trade_plan_evidence,
)
from scripts.replay_discovery_sweep_v3324 import (
    AdmissionEvidenceStore,
    compact_result,
    summarize_case,
)
from scripts.validate_zkc_zama_v3324 import validate_case
from scripts.extract_mito_forensics_v3324 import (
    REQUIRED_FIELDS as MITO_REQUIRED_FIELDS,
    extract_mito_rows,
)


def valid_plan():
    return {
        "entry_reference": 1.0,
        "entry_zone": [0.997, 1.003],
        "invalid_below": 0.97,
        "targets": [
            {"price": 1.04},
            {"price": 1.08},
            {"price": 1.12},
        ],
        "risk_pct": 3.0,
        "tp1_pct": 4.0,
        "rr": 2.5,
        "trigger_source": "MICRO_LH_RECLAIM",
    }


def valid_pump_record():
    plan = valid_plan()
    return {
        "schema_version": "3.3.24",
        "symbol": "ZKCUSDT",
        "status": "WAIT_TRIGGER",
        "watch_lane": "PUMP_SQUEEZE",
        "sendable": True,
        "risk_flags": [],
        "core_score": 12,
        "trade_plan": plan,
        **plan,
    }


def valid_main_record():
    return {
        "schema_version": "3.3.24",
        "symbol": "ZKCUSDT",
        "status": "WAIT_TRIGGER",
        "best_mode": "CONTINUATION_RECLAIM",
        "score": 72.0,
        "trade_reference": valid_plan(),
        "recent_impulse_phase": {
            "peak_price": 1.02,
            "drawdown_from_peak_pct": 1.5,
        },
    }


class HistoricalTickerClient:
    def get_klines(self, symbol, interval, limit, as_of):
        index = pd.date_range(
            "2026-07-20T00:00:00Z",
            periods=30,
            freq="1h",
        )
        return pd.DataFrame({
            "open_time": index,
            "close_time": index + pd.to_timedelta(59, unit="min"),
            "open": [1.0] * 30,
            "high": [1.1] * 30,
            "low": [0.9] * 30,
            "close": [1.0 + i * 0.001 for i in range(30)],
            "volume": [10.0] * 30,
            "quote_volume": [1000.0] * 30,
            "trades": [25] * 30,
        })


class Patch3324Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_trade_plan_evidence_preserves_complete_geometry(self):
        record = {
            "status": "WAIT_TRIGGER",
            "trade_reference": valid_plan(),
            "recent_impulse_phase": {
                "peak_price": 1.02,
                "drawdown_from_peak_pct": 1.5,
            },
        }
        evidence = trade_plan_evidence(record)
        self.assertEqual(evidence["plan_status"], "COMPLETE")
        self.assertEqual(evidence["plan_blockers"], [])
        self.assertEqual(evidence["entry_zone"], [0.997, 1.003])
        self.assertEqual(evidence["recent_peak"], 1.02)

    def test_blocked_trade_plan_always_has_exact_reason(self):
        record = {
            "status": "BLOCKED_TRADE_PLAN",
            "trade_reference": {
                "complete": False,
                "entry_reference": 1.0,
                "entry_zone": [0.99, 1.01],
                "invalid_below": 1.02,
                "targets": [],
            },
        }
        normalized = ensure_plan_blockers(record["trade_reference"])
        self.assertIn(
            "INVALIDATION_NOT_BELOW_ENTRY_ZONE",
            normalized["plan_blockers"],
        )
        invariant = blocked_trade_plan_invariant(record)
        self.assertTrue(invariant["ok"])
        self.assertTrue(invariant["plan_blockers"])

    def test_highest_progress_beats_last_rejection(self):
        records = [
            {
                "checkpoint": "2026-07-23T02:00:00Z",
                "status": "BLOCKED_TRADE_PLAN",
                "score": 50,
            },
            {
                "checkpoint": "2026-07-23T02:15:00Z",
                "status": "UNIVERSE_REJECT",
                "score": 99,
            },
            {
                "checkpoint": "2026-07-23T02:30:00Z",
                "status": "WAIT_TRIGGER",
                "score": 40,
            },
        ]
        selected = select_highest_progress_record(records)
        self.assertEqual(progress_stage(selected), "WAIT_TRIGGER")

    def test_required_lane_is_tiebreaker_not_progress_override(self):
        records = [
            {
                "checkpoint": "2026-07-23T02:00:00Z",
                "status": "WAIT_TRIGGER",
                "best_mode": "PULLBACK",
                "score": 80,
            },
            {
                "checkpoint": "2026-07-23T02:15:00Z",
                "status": "WAIT_TRIGGER",
                "best_mode": "CONTINUATION_RECLAIM",
                "score": 60,
            },
        ]
        selected = select_highest_progress_record(
            records,
            required_lane="CONTINUATION_RECLAIM",
        )
        self.assertEqual(
            selected["best_mode"],
            "CONTINUATION_RECLAIM",
        )


    def test_exact_admission_artifact_overrides_production_ticker_fields(self):
        checkpoint = pd.Timestamp("2026-07-23T03:00:00Z")
        payload = {
            "schema_version": "1.1.0",
            "checkpoints": [{
                "as_of": checkpoint.isoformat(),
                "exact": True,
                "market_total": 500,
                "market_eligible": 480,
                "core_threshold_usdt": 2000000,
                "promotion_threshold_usdt": 250000,
                "core_eligible": 100,
                "core_admitted": 90,
                "core_truncated": 10,
                "rejected_liquidity": 380,
                "core_symbols": [],
                "symbols": {
                    "ZKCUSDT": {
                        "ticker": {
                            "lastPrice": "1.01",
                            "priceChangePercent": "8.0",
                            "quoteVolume": "1250000",
                            "count": "1750",
                            "bidPrice": "1.009",
                            "askPrice": "1.011"
                        },
                        "spread_pct": 0.1980198,
                        "provenance": "EXACT_TEST_ARTIFACT"
                    }
                }
            }]
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "evidence.json"
            path.write_text(__import__("json").dumps(payload))
            store = AdmissionEvidenceStore(path)
            self.assertEqual(
                store.checkpoint_times(
                    symbol="ZKCUSDT",
                    start=checkpoint - pd.to_timedelta(1, unit="min"),
                    end=checkpoint + pd.to_timedelta(1, unit="min"),
                ),
                [checkpoint],
            )
            policy, core, ticker, exact = store.resolve(
                checkpoint,
                "ZKCUSDT",
                {
                    "symbol": "ZKCUSDT",
                    "lastPrice": "1.0",
                    "quoteVolume": "500000",
                    "count": "600",
                },
            )
        self.assertTrue(exact)
        self.assertFalse(core)
        self.assertEqual(policy.promotion_threshold_usdt, 250000)
        self.assertEqual(ticker["quoteVolume"], "1250000")
        self.assertEqual(ticker["count"], "1750")
        self.assertEqual(ticker["spreadPct"], 0.1980198)
        self.assertEqual(
            ticker["historical_admission_evidence"],
            "EXACT_TEST_ARTIFACT",
        )

    def test_explicit_historical_spread_is_supported(self):
        self.assertAlmostEqual(
            ticker_spread_pct({"spreadPct": "0.125"}),
            0.125,
        )
        self.assertIsNone(ticker_spread_pct({"spreadPct": "invalid"}))

    def test_historical_ticker_contains_exact_trade_count(self):
        result = ticker_from_history(
            HistoricalTickerClient(),
            "ZKCUSDT",
            pd.Timestamp("2026-07-21T06:00:00Z"),
        )
        self.assertEqual(result["count"], str(24 * 25))
        self.assertEqual(
            result["historical_spread_evidence"],
            "UNAVAILABLE",
        )

    @patch("screener_v33.production_path.analyze_coin")
    @patch("screener_v33.production_path.augment_snapshot_for_main")
    @patch("screener_v33.production_path.analyze_pump_watch")
    @patch("screener_v33.production_path.load_symbol_snapshot")
    def test_production_path_runs_pump_promotion_then_main(
        self,
        load_snapshot,
        analyze_pump,
        augment_snapshot,
        analyze_main,
    ):
        snapshot = object()
        promoted_snapshot = object()
        load_snapshot.return_value = snapshot
        augment_snapshot.return_value = (promoted_snapshot, ["15m"])
        analyze_pump.return_value = valid_pump_record()
        analyze_main.return_value = valid_main_record()
        ticker = {
            "symbol": "ZKCUSDT",
            "lastPrice": "1.0",
            "priceChangePercent": "2.0",
            "quoteVolume": "1000000",
            "count": "1000",
            "spreadPct": "0.1",
        }
        policy = MainAdmissionPolicy(
            market_total=500,
            market_eligible=480,
            core_threshold_usdt=2_000_000,
            promotion_threshold_usdt=250_000,
            core_eligible=100,
            core_admitted=90,
            core_truncated=10,
            rejected_liquidity=380,
            core_symbols=(),
        )
        result = scan_one_symbol_production_path(
            client=object(),
            symbol="ZKCUSDT",
            context=EvaluationContext(
                as_of=pd.Timestamp("2026-07-23T03:00:00Z"),
                historical=True,
            ),
            admission_policy=policy,
            core_admitted=False,
            ticker_override=ticker,
            admission_evidence_exact=True,
        )
        route = result["production_path"]
        self.assertTrue(route["pump_detected"])
        self.assertTrue(route["promotion_considered"])
        self.assertTrue(route["promotion_passed"])
        self.assertTrue(route["main_promoted_match"])
        self.assertTrue(route["admission_evidence_exact"])
        analyze_main.assert_called_once()
        admission = analyze_main.call_args.kwargs["admission"]
        self.assertEqual(admission["source"], "MAIN_PROMOTED_FROM_PUMP")
        self.assertEqual(admission["incremental_fetch_intervals"], ["15m"])

    @patch("screener_v33.production_path.analyze_pump_watch")
    @patch("screener_v33.production_path.load_symbol_snapshot")
    def test_historical_promotion_fails_closed_without_spread(
        self,
        load_snapshot,
        analyze_pump,
    ):
        load_snapshot.return_value = object()
        analyze_pump.return_value = valid_pump_record()
        policy = MainAdmissionPolicy(
            market_total=1,
            market_eligible=1,
            core_threshold_usdt=750_000,
            promotion_threshold_usdt=250_000,
            core_eligible=0,
            core_admitted=0,
            core_truncated=0,
            rejected_liquidity=1,
            core_symbols=(),
        )
        result = scan_one_symbol_production_path(
            client=object(),
            symbol="ZKCUSDT",
            context=EvaluationContext(
                as_of=pd.Timestamp("2026-07-23T03:00:00Z"),
                historical=True,
            ),
            admission_policy=policy,
            core_admitted=False,
            ticker_override={
                "symbol": "ZKCUSDT",
                "lastPrice": "1.0",
                "priceChangePercent": "2.0",
                "quoteVolume": "1000000",
                "count": "1000",
            },
            admission_evidence_exact=False,
        )
        route = result["production_path"]
        self.assertFalse(route["promotion_passed"])
        self.assertIn(
            "PROMOTION_SPREAD_UNAVAILABLE",
            route["promotion_reasons"],
        )
        self.assertIsNone(result["main_record"])

    def test_mito_forensics_contract_fields_are_populated(self):
        detection = pd.Timestamp("2026-07-20T00:00:00Z")
        payload = initial_replay_forensics(
            record={
                "best_mode": "PULLBACK",
                "pullback_trigger": {"confirmed": True},
            },
            detection_at=detection,
            trigger_interval="5m",
            trigger=1.0,
            entry_zone=[0.99, 1.01],
            invalid_below=0.97,
            targets=[{"price": 1.04}],
        )
        observe_strategy_contract(
            payload,
            contract={
                "passed": True,
                "reason": "MICRO_LH_RECLAIM_CONFIRMED",
                "evidence": {
                    "latest_ema13": 0.995,
                    "micro_lh": 1.0,
                },
            },
            validated_at=detection + pd.to_timedelta(5, unit="min"),
            trigger_interval="5m",
        )
        observe_market_touch(
            payload,
            row=pd.Series({
                "close_time": detection + pd.to_timedelta(5, unit="min"),
                "low": 0.96,
                "high": 1.05,
            }),
            invalid_below=0.97,
            tp1=1.04,
        )
        required = {
            "detection_at",
            "first_5m_execution_trigger_at",
            "first_15m_trigger_at",
            "tp1_first_touch_at",
            "invalid_first_touch_at",
            "entry_reference",
            "entry_zone",
            "invalid_below",
            "targets",
            "EMA13_5M",
            "micro_lh_5M",
            "trigger_reason",
        }
        self.assertTrue(required.issubset(payload))
        self.assertEqual(payload["EMA13_5M"], 0.995)
        self.assertIsNotNone(payload["tp1_first_touch_at"])
        self.assertIsNotNone(payload["invalid_first_touch_at"])

    def test_compact_route_and_summary_expose_required_metrics(self):
        checkpoint = pd.Timestamp("2026-07-23T03:00:00Z")
        result = {
            "main_record": None,
            "pump_record": valid_pump_record(),
            "production_path": {
                "pump_detected": True,
                "promotion_considered": True,
                "promotion_passed": False,
                "promotion_reasons": ["PROMOTION_SPREAD_UNAVAILABLE"],
                "main_promoted_match": False,
                "admission_evidence_exact": False,
                "blocked_trade_plan_invariant": {"ok": True},
            },
        }
        compact = compact_result(checkpoint, result)
        self.assertEqual(compact["selected_source_lane"], "PUMP")
        self.assertEqual(compact["status"], "WAIT_TRIGGER")
        summary = summarize_case(
            [compact],
            pd.Timestamp("2026-07-23T04:00:00Z"),
        )
        required = {
            "pump_detected",
            "promotion_considered",
            "promotion_passed",
            "main_promoted_match",
            "first_wait_trigger",
            "first_ready",
            "peak_at",
            "lead_time_to_peak",
        }
        self.assertTrue(required.issubset(summary))
        self.assertEqual(summary["first_wait_trigger"], checkpoint.isoformat())

    def test_zkc_validator_requires_ready_on_promoted_main_route(self):
        ready_at = "2026-07-23T03:15:00Z"
        record = {
            "checkpoint": "2026-07-23T03:14:59Z",
            "selected_source_lane": "MAIN",
            "status": "READY_SIGNAL",
            "ready_signal_produced": True,
            "before_pump_complete": True,
            "severe_chase": False,
            "signal": {
                "lane": "CONTINUATION_RECLAIM",
                "ready_at": ready_at,
                "entry_zone": [0.99, 1.01],
                "invalid_below": 0.97,
                "targets": [{"price": 1.05}],
            },
            "production_path": {
                "admission_evidence_exact": True,
                "promotion_passed": True,
                "main_promoted_match": True,
            },
            "blocked_trade_plan_invariant": {"ok": True},
            "phase": {"phase": "EARLY_IMPULSE"},
        }
        case = {
            "symbol": "ZKCUSDT",
            "peak_at": "2026-07-23T04:00:00Z",
            "production_path_summary": {
                "admission_evidence_exact": True,
                "pump_detected": True,
                "promotion_considered": True,
            },
            "records": [record],
        }
        lines = validate_case(case)
        self.assertFalse(any(line.startswith("FAIL_") for line in lines))
        self.assertTrue(any(line.startswith("PASS_ZKC_EARLY_READY=") for line in lines))

    def test_zama_failure_surfaces_highest_progress_exact_blocker(self):
        record = {
            "checkpoint": "2026-07-23T07:14:59Z",
            "status": "BLOCKED_TRADE_PLAN",
            "best_mode": "CONTINUATION_RECLAIM",
            "score": 72.0,
            "plan_blockers": ["INVALIDATION_NOT_BELOW_ENTRY_ZONE"],
            "blocked_trade_plan_invariant": {
                "ok": True,
                "plan_blockers": [
                    "INVALIDATION_NOT_BELOW_ENTRY_ZONE"
                ],
            },
        }
        case = {
            "symbol": "ZAMAUSDT",
            "peak_at": "2026-07-23T09:00:00Z",
            "records": [record],
        }
        lines = validate_case(case)
        joined = "\n".join(lines)
        self.assertIn("FAIL_ZAMA_CONTINUATION_HIGHEST_PROGRESS=", joined)
        self.assertIn("INVALIDATION_NOT_BELOW_ENTRY_ZONE", joined)

    def test_mito_extractor_fails_closed_on_missing_contract_fields(self):
        payload, missing = extract_mito_rows([{
            "symbol": "MITOUSDT",
            "historical_replay": {
                "status": "READY_SIGNAL",
                "forensics": {"detection_at": "2026-07-22T04:31:46Z"},
            },
        }])
        self.assertEqual(len(payload), 1)
        self.assertTrue(missing)
        self.assertIn("trigger_reason", missing[0]["missing"])

    def test_mito_extractor_accepts_full_contract(self):
        full = {field: None for field in MITO_REQUIRED_FIELDS}
        full.update({
            "detection_at": "2026-07-22T04:31:46Z",
            "entry_zone": [0.99, 1.01],
            "targets": [{"price": 1.04}],
        })
        payload, missing = extract_mito_rows([{
            "symbol": "MITOUSDT",
            "historical_replay": {
                "status": "READY_SIGNAL",
                "replay_outcome": {"outcome": "TARGET_FIRST"},
                "forensics": full,
            },
        }])
        self.assertEqual(payload[0]["outcome"], "TARGET_FIRST")
        self.assertEqual(missing, [])

    def test_v3324_scripts_bootstrap_from_external_workdir(self):
        script = ROOT / "scripts" / "replay_discovery_sweep_v3324.py"
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ)
            env.pop("PYTHONPATH", None)
            result = subprocess.run(
                [sys.executable, str(script), "--help"],
                cwd=temp,
                env=env,
                text=True,
                capture_output=True,
                timeout=30,
            )
        self.assertEqual(
            result.returncode,
            0,
            msg=result.stdout + result.stderr,
        )
        self.assertIn("--admission-evidence", result.stdout)
        self.assertNotIn("ModuleNotFoundError", result.stderr)

    def test_v3324_wrapper_exports_package_root(self):
        text = (
            ROOT / "scripts" / "replay_zkc_zama_v3324.sh"
        ).read_text()
        self.assertIn('export PYTHONPATH="$ROOT', text)
        self.assertIn("replay_discovery_sweep_v3324.py", text)
        self.assertIn("validate_zkc_zama_v3324.py", text)


if __name__ == "__main__":
    unittest.main()
