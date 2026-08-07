import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from screener_v33.engine import (
    partition_main_blocked_results,
    partition_main_results,
    print_main_results,
    save_outputs,
)
from screener_v33.observability import (
    METRICS_SCHEMA_VERSION,
    classify_main,
    create_scan_metrics,
    print_scan_observability,
    record_final_result,
)
from scripts.classify_cohort_verdict_v3319 import (
    classify_cohort_verdict,
)


def record(status: str, symbol: str) -> dict:
    return {
        "symbol": symbol,
        "status": status,
        "best_mode": "PULLBACK",
        "score": 50.0,
        "price": 1.0,
        "change_24h": 1.0,
        "trade_reference": {
            "rr": 2.5,
            "plan_blockers": (
                ["RISK_EXCEEDS_MODE_MAX"]
                if status == "BLOCKED_TRADE_PLAN"
                else []
            ),
        },
        "hhll_4h": {"structure": "ACCUMULATION"},
        "ema_4h": {"alignment": "FULL_BULL"},
        "cvd": {"cvd_signal": "NEUTRAL"},
        "bbw": {"bbw_signal": "NORMAL"},
        "lane_results": {},
    }


class Patch3319Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_partition_moves_trade_plan_blocker_out_of_risk(self):
        sendable, risk, blocked = partition_main_results([
            record("WAIT_TRIGGER", "SENDUSDT"),
            record("WAIT_TRIGGER_RISK", "RISKUSDT"),
            record("BLOCKED_TRADE_PLAN", "PLANUSDT"),
            record("BLOCKED_RR", "RRUSDT"),
        ])
        self.assertEqual(
            [item["symbol"] for item in sendable],
            ["SENDUSDT"],
        )
        self.assertEqual(
            [item["symbol"] for item in risk],
            ["RISKUSDT"],
        )
        self.assertEqual(
            [item["symbol"] for item in blocked],
            ["PLANUSDT", "RRUSDT"],
        )

    def test_detailed_blocked_partition_is_exact(self):
        _, _, blocked = partition_main_results([
            record("BLOCKED_TRADE_PLAN", "PLANUSDT"),
            record("BLOCKED_RR", "RRUSDT"),
        ])
        blocked_rr, blocked_plan = (
            partition_main_blocked_results(blocked)
        )
        self.assertEqual(
            [item["symbol"] for item in blocked_rr],
            ["RRUSDT"],
        )
        self.assertEqual(
            [item["symbol"] for item in blocked_plan],
            ["PLANUSDT"],
        )

    def test_metrics_classify_blocked_categories_separately(self):
        self.assertEqual(METRICS_SCHEMA_VERSION, "1.2.0")
        self.assertEqual(
            classify_main(record(
                "BLOCKED_TRADE_PLAN",
                "PLANUSDT",
            )),
            "blocked_trade_plan",
        )
        self.assertEqual(
            classify_main(record("BLOCKED_RR", "RRUSDT")),
            "blocked_rr",
        )
        metrics = create_scan_metrics(
            main_selected=2,
            pump_selected=0,
            union_selected=2,
        )
        record_final_result(
            metrics,
            "main",
            record("BLOCKED_TRADE_PLAN", "PLANUSDT"),
        )
        record_final_result(
            metrics,
            "main",
            record("BLOCKED_RR", "RRUSDT"),
        )
        self.assertEqual(
            metrics["main"]["blocked_trade_plan"],
            1,
        )
        self.assertEqual(metrics["main"]["blocked_rr"], 1)
        self.assertEqual(metrics["main"]["risk"], 0)

    def test_observability_has_separate_blocked_columns(self):
        metrics = create_scan_metrics(
            main_selected=2,
            pump_selected=0,
            union_selected=2,
        )
        metrics["main"]["blocked_trade_plan"] = 1
        metrics["main"]["blocked_rr"] = 1
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_scan_observability(metrics)
        rendered = output.getvalue()
        self.assertIn("Blocked Plan", rendered)
        self.assertIn("Blocked R:R", rendered)

    def test_terminal_prints_separate_blocked_tables(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_main_results([
                record("BLOCKED_TRADE_PLAN", "PLANUSDT"),
                record("BLOCKED_RR", "RRUSDT"),
            ])
        rendered = output.getvalue()
        self.assertIn("MAIN BLOCKED TRADE PLAN", rendered)
        self.assertIn("MAIN BLOCKED R:R", rendered)
        self.assertIn("RISK_EXCEEDS_MODE_MAX", rendered)

    def test_save_outputs_writes_separate_blocked_artifacts(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            save_outputs(
                output,
                [
                    record("BLOCKED_TRADE_PLAN", "PLANUSDT"),
                    record("BLOCKED_RR", "RRUSDT"),
                ],
                [],
            )
            combined = json.loads(
                (
                    output
                    / "hasil_screener_blocked_v3_3.json"
                ).read_text()
            )
            plan = json.loads(
                (
                    output
                    / "hasil_screener_blocked_trade_plan_v3_3.json"
                ).read_text()
            )
            rr = json.loads(
                (
                    output
                    / "hasil_screener_blocked_rr_v3_3.json"
                ).read_text()
            )
        self.assertEqual(len(combined), 2)
        self.assertEqual(
            [item["symbol"] for item in plan],
            ["PLANUSDT"],
        )
        self.assertEqual(
            [item["symbol"] for item in rr],
            ["RRUSDT"],
        )

    def test_confirmed_failure_precedes_pending(self):
        lines, code = classify_cohort_verdict(
            total=8,
            structural_pass=2,
            target_first_pass=2,
            confirmed_fail=4,
            pending=2,
        )
        self.assertEqual(code, 4)
        self.assertIn(
            "FAIL_FULL_COHORT_ACCEPTANCE",
            lines,
        )
        self.assertIn(
            "PENDING_WINDOW_MATURITY_REMAINS",
            lines,
        )
        self.assertNotIn(
            "PENDING_FULL_COHORT_WINDOW_MATURITY",
            lines,
        )

    def test_pending_verdict_when_no_confirmed_failure(self):
        lines, code = classify_cohort_verdict(
            total=8,
            structural_pass=6,
            target_first_pass=2,
            confirmed_fail=0,
            pending=2,
        )
        self.assertEqual(code, 3)
        self.assertIn(
            "PENDING_FULL_COHORT_WINDOW_MATURITY",
            lines,
        )

    def test_full_cohort_pass(self):
        lines, code = classify_cohort_verdict(
            total=8,
            structural_pass=8,
            target_first_pass=3,
            confirmed_fail=0,
            pending=0,
        )
        self.assertEqual(code, 0)
        self.assertIn("PASS_FULL_COHORT_ACCEPTANCE", lines)

    def test_accounting_invariant_is_enforced(self):
        lines, code = classify_cohort_verdict(
            total=8,
            structural_pass=2,
            target_first_pass=2,
            confirmed_fail=2,
            pending=2,
        )
        self.assertEqual(code, 5)
        self.assertEqual(
            lines,
            ["FAIL_COHORT_ACCOUNTING_INVARIANT"],
        )


if __name__ == "__main__":
    unittest.main()
