from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_mtf_early_w3_telegram_v1.py"
spec = importlib.util.spec_from_file_location("spot_v4_mtf_early_w3_telegram_v1_tested", SCRIPT)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def test_latest_tracker_rows_keeps_newest_per_symbol():
    payload = {
        "active": {
            "a": {"symbol": "AAAUSDT", "checkpoint_at": "2026-09-12T00:00:00Z", "last_price": 1},
            "b": {"symbol": "AAAUSDT", "checkpoint_at": "2026-09-12T02:00:00Z", "last_price": 2},
            "c": {"symbol": "BBBUSDT", "checkpoint_at": "2026-09-12T01:00:00Z", "last_price": 3},
        }
    }
    out = mod.latest_tracker_rows(payload)
    assert out["AAAUSDT"]["last_price"] == 2
    assert out["BBBUSDT"]["last_price"] == 3


def test_format_alert_price_and_time_share_same_closed_candle():
    frame = pd.DataFrame([
        {
            "open_time": pd.Timestamp("2026-09-12T00:00:00Z"),
            "open": 1.0,
            "high": 1.2,
            "low": 0.9,
            "close": 1.1,
            "volume": 100,
            "close_time": pd.Timestamp("2026-09-12T00:14:59.999Z"),
        }
    ])
    profile = {
        "stage": mod.PROFILE.W1_IMPULSE_CONFIRMED,
        "fib_30m_zone": {"lower_0500": 1.02, "upper_0383": 1.05},
        "confluence_score_research": 40,
    }
    text = mod.format_alert("AAAUSDT", profile, frame)
    assert "Harga Candle : 1.1" in text
    assert "Waktu Candle : 12-09-2026 07:14:59 WIB" in text
    assert "Belum signal entry" in text


def test_round_robin_prefers_active_alerted_setup_and_undiscovered_universe():
    latest = {
        "AAAUSDT": {"first_discovered_at": None},
        "BBBUSDT": {"first_discovered_at": None},
        "CCCUSDT": {"first_discovered_at": "2026-09-12T00:00:00Z"},
    }
    state = {
        "cursor": 0,
        "alerts": {
            "AAAUSDT|x": {"symbol": "AAAUSDT", "outcome_status": "FORWARD_COLLECTING"},
        },
    }
    chosen = mod._select_symbols(latest, state, 2)
    assert chosen[0] == "AAAUSDT"
    assert "CCCUSDT" not in chosen


def test_forward_outcome_records_threshold_and_maturity(tmp_path):
    now = datetime(2026, 9, 12, 10, 0, tzinfo=UTC)
    state = {
        "alerts": {
            "AAAUSDT|x": {
                "symbol": "AAAUSDT",
                "setup_id": "x",
                "first_alerted_at": (now - timedelta(hours=25)).isoformat(),
                "first_price": 100.0,
                "mfe_pct": 0.0,
                "mae_pct": 0.0,
                "outcome_status": "FORWARD_COLLECTING",
            }
        }
    }
    latest = {"AAAUSDT": {"last_price": 108.5}}
    journal = tmp_path / "journal.jsonl"
    mod._update_forward_outcomes(state, latest, now, journal)
    item = state["alerts"]["AAAUSDT|x"]
    assert item["mfe_pct"] == 8.5
    assert item["first_4pct_at"]
    assert item["first_8pct_at"]
    assert item["outcome_status"] == "MATURE_24H"


def test_eligible_stages_include_early_w1_and_refinement():
    assert mod.PROFILE.W1_IMPULSE_CONFIRMED in mod.ELIGIBLE_STAGES
    assert mod.PROFILE.ENTRY_REFINEMENT_15M in mod.ELIGIBLE_STAGES
    assert mod.PROFILE.W3_ENTRY_CANDIDATE in mod.ELIGIBLE_STAGES
