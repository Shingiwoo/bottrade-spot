import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from screener_v33.historical import (
    _outcome_is_pending,
    _outcome_is_terminal,
    historical_replay_summary,
)


def canonical_signal(
    *,
    outcome: str,
    before_pump_complete,
    replay_window_complete: bool,
) -> dict:
    return {
        "entry_zone": [0.99, 1.01],
        "entry_reference": 1.0,
        "invalid_below": 0.97,
        "targets": [{"price": 1.04}],
        "anti_chase_pass": True,
        "before_pump_complete": before_pump_complete,
        "severe_chase": False,
        "replay_outcome": {"outcome": outcome},
        "plan_valid_until": "2026-07-24T00:00:00Z",
        "historical_checkpoint": {
            "checkpoint_kind": "FUTURE",
        },
        "trigger_timeframe": "5m",
        "trigger_closed_at": "2026-07-23T00:00:00Z",
        "ready_at": "2026-07-23T00:00:01Z",
        "execution_provenance": "TEST",
        "replay_window": {
            "complete": replay_window_complete,
        },
    }


def replay_row(
    symbol: str,
    *,
    outcome: str,
    before_pump_complete,
    replay_window_complete: bool,
    pending: bool,
) -> dict:
    return {
        "symbol": symbol,
        "historical_replay": {
            "status": "READY_SIGNAL",
            "ready_signal_produced": True,
            "before_pump_complete": before_pump_complete,
            "severe_chase": False,
            "checkpoint_kind": "FUTURE",
            "trigger_interval": "5m",
            "pending": pending,
            "replay_outcome": {"outcome": outcome},
        },
        "canonical_signal": canonical_signal(
            outcome=outcome,
            before_pump_complete=before_pump_complete,
            replay_window_complete=replay_window_complete,
        ),
    }


class Patch3318Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_target_first_is_terminal_even_if_window_incomplete(self):
        outcome = {"outcome": "TARGET_FIRST"}
        self.assertTrue(_outcome_is_terminal(outcome))
        self.assertFalse(_outcome_is_pending(outcome))

    def test_stop_first_is_terminal_even_if_window_incomplete(self):
        outcome = {"outcome": "STOP_FIRST"}
        self.assertTrue(_outcome_is_terminal(outcome))
        self.assertFalse(_outcome_is_pending(outcome))

    def test_only_explicit_pending_outcome_is_pending(self):
        pending = {"outcome": "PENDING_INCOMPLETE_WINDOW"}
        self.assertTrue(_outcome_is_pending(pending))
        self.assertFalse(_outcome_is_terminal(pending))

    def _validator(
        self,
        record: dict,
    ) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "replay.json"
            path.write_text(json.dumps([record]))
            return subprocess.run(
                [
                    sys.executable,
                    str(
                        ROOT
                        / "scripts"
                        / "validate_historical_ready.py"
                    ),
                    str(path),
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
            )

    def test_validator_accepts_target_first_with_incomplete_window(self):
        result = self._validator(replay_row(
            "TARGETUSDT",
            outcome="TARGET_FIRST",
            before_pump_complete=True,
            replay_window_complete=False,
            pending=False,
        ))
        self.assertEqual(result.returncode, 0)
        self.assertIn(
            "PASS_HISTORICAL_READY_SIGNAL_ACCEPTANCE",
            result.stdout,
        )
        self.assertIn("PENDING_WINDOW_COUNT=0", result.stdout)
        self.assertIn("TARGET_FIRST_COUNT=1", result.stdout)

    def test_validator_stop_first_is_confirmed_failure_not_pending(self):
        result = self._validator(replay_row(
            "STOPUSDT",
            outcome="STOP_FIRST",
            before_pump_complete=False,
            replay_window_complete=False,
            pending=False,
        ))
        self.assertNotEqual(result.returncode, 0)
        self.assertNotEqual(result.returncode, 3)
        self.assertIn(
            "FAIL_READY_NOT_BEFORE_PUMP_COMPLETE",
            result.stderr,
        )

    def test_validator_pending_remains_exit_three(self):
        result = self._validator(replay_row(
            "PENDINGUSDT",
            outcome="PENDING_INCOMPLETE_WINDOW",
            before_pump_complete=None,
            replay_window_complete=False,
            pending=True,
        ))
        self.assertEqual(result.returncode, 3)
        self.assertIn("PENDING_WINDOW_COUNT=1", result.stdout)

    def test_summary_counts_only_explicit_pending_outcome(self):
        rows = [
            replay_row(
                "TARGETUSDT",
                outcome="TARGET_FIRST",
                before_pump_complete=True,
                replay_window_complete=False,
                pending=False,
            ),
            replay_row(
                "STOPUSDT",
                outcome="STOP_FIRST",
                before_pump_complete=False,
                replay_window_complete=False,
                pending=False,
            ),
            replay_row(
                "PENDINGUSDT",
                outcome="PENDING_INCOMPLETE_WINDOW",
                before_pump_complete=None,
                replay_window_complete=False,
                pending=True,
            ),
        ]
        summary = historical_replay_summary(rows, [])
        self.assertEqual(summary["ready_signal_count"], 3)
        self.assertEqual(summary["pending_count"], 1)
        self.assertEqual(
            summary["outcomes"],
            {
                "TARGET_FIRST": 1,
                "STOP_FIRST": 1,
                "PENDING_INCOMPLETE_WINDOW": 1,
            },
        )


if __name__ == "__main__":
    unittest.main()
