from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts.spot_paper_signal_sidecar_v1 import process_cycle


class FakeClient:
    def __init__(self, prices=None):
        self.prices = prices or []

    def get_aggregate_trades_between_paginated(self, *, symbol, start, end):
        return pd.DataFrame([
            {"agg_id": i + 1, "price": p, "time": pd.Timestamp(start) + pd.to_timedelta(i + 1, unit="min")}
            for i, p in enumerate(self.prices)
        ])


class SpotPaperSignalSidecarV1Tests(unittest.TestCase):
    def ready_record(self):
        canonical = {
            "signal_id": "SIG-1",
            "event_type": "READY_SIGNAL",
            "symbol": "TESTUSDT",
            "lane": "CONTINUATION_RECLAIM",
            "best_mode": "CONTINUATION_RECLAIM",
            "ready_at": "2026-08-08T00:00:00+00:00",
            "entry_reference": 1.0,
            "entry_zone": [0.995, 1.005],
            "invalid_below": 0.95,
            "targets": [
                {"price": 1.05, "source": "CORE_TP1"},
                {"price": 1.12, "source": "CORE_TP2"},
                {"price": 1.20, "source": "CORE_TP3"},
            ],
            "recent_impulse_phase": {"phase": "ACTIVE_CONTINUATION"},
            "support_resistance": {"by_timeframe": {}},
        }
        return {"status": "READY_SIGNAL", "symbol": "TESTUSDT", "canonical_signal": canonical}

    def test_ingests_ready_and_persists_research_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "shadow" / "run_20260808T000000Z"
            run.mkdir(parents=True)
            (run / "hasil_ready_signal_v3_3.json").write_text(json.dumps([self.ready_record()]), encoding="utf-8")
            state = root / "state.json"
            events = root / "events.jsonl"
            latest = root / "latest.json"
            result = process_cycle(shadow_root=root / "shadow", state_path=state, events_path=events, latest_output_path=latest, max_hold_hours=168, dry_run=False, client=FakeClient([1.06]))
            self.assertEqual(result["new_signal_count"], 1)
            payload = json.loads(state.read_text())
            signal = payload["signals"]["SIG-1"]
            self.assertGreaterEqual(signal["target_count"], 3)
            self.assertEqual(signal["extended_targets"][0]["price"], 1.05)
            self.assertEqual(signal["outcome"]["highest_tp_hit"], 1)

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "shadow" / "run_20260808T000000Z"
            run.mkdir(parents=True)
            (run / "hasil_ready_signal_v3_3.json").write_text(json.dumps([self.ready_record()]), encoding="utf-8")
            state = root / "state.json"
            events = root / "events.jsonl"
            latest = root / "latest.json"
            process_cycle(shadow_root=root / "shadow", state_path=state, events_path=events, latest_output_path=latest, max_hold_hours=168, dry_run=True, client=FakeClient([]))
            self.assertFalse(state.exists())
            self.assertFalse(events.exists())
            self.assertFalse(latest.exists())

    def test_same_ready_signal_is_deduplicated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "shadow" / "run_20260808T000000Z"
            run.mkdir(parents=True)
            (run / "hasil_ready_signal_v3_3.json").write_text(json.dumps([self.ready_record()]), encoding="utf-8")
            state = root / "state.json"
            events = root / "events.jsonl"
            latest = root / "latest.json"
            first = process_cycle(shadow_root=root / "shadow", state_path=state, events_path=events, latest_output_path=latest, max_hold_hours=168, dry_run=False, client=FakeClient([]))
            second = process_cycle(shadow_root=root / "shadow", state_path=state, events_path=events, latest_output_path=latest, max_hold_hours=168, dry_run=False, client=FakeClient([]))
            self.assertEqual(first["new_signal_count"], 1)
            self.assertEqual(second["new_signal_count"], 0)
            payload = json.loads(state.read_text())
            self.assertEqual(len(payload["signals"]), 1)


if __name__ == "__main__":
    unittest.main()
