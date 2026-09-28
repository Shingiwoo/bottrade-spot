from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_unified_market_context_v1.py"
spec = importlib.util.spec_from_file_location("spot_v4_umc_runner_testmod", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _unified(observed: datetime) -> dict:
    iso = observed.isoformat().replace("+00:00", "Z")
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.4.0",
        "observed_at": iso,
        "contexts": [{
            "symbol": "AUDIOUSDT",
            "observed_at": iso,
            "btc": {
                "btc_ret_5m_pct": 0.1,
                "btc_ret_15m_pct": 0.1,
                "btc_ret_1h_pct": -0.2,
            },
            "usdt_d": {
                "usdt_d_frames": {
                    "5m": {"ready": True, "trend": "FLAT"},
                    "15m": {"ready": True, "trend": "DOWN"},
                    "1h": {"ready": True, "trend": "UP"},
                }
            },
            "market_pressure_resilience": {
                "resilience_class": "COUNTER_MARKET_LEADER",
                "resilience_score": 100.0,
                "confirmation_state": "CONFIRMED_WITH_1H",
                "risk_off_frames": ["1h"],
            },
        }],
    }


def _fresh_rotation(path: Path, captured: datetime) -> None:
    payload = {
        "metadata": {
            "captured_at_utc": captured.isoformat(),
        },
        "market_movers": {
            "windows": {
                "1h": {
                    "gainers": [
                        {
                            "symbol": "MARSCOINUSDT",
                            "change_1h_pct": 9.7,
                            "change_4h_pct": 7.5,
                            "change_24h_pct": -1.4,
                        },
                        {
                            "symbol": "AUDIOUSDT",
                            "change_1h_pct": 5.2,
                            "change_4h_pct": 7.9,
                            "change_24h_pct": 17.7,
                        },
                    ],
                    "losers": [],
                },
                "4h": {
                    "gainers": [{
                        "symbol": "牛来USDT",
                        "change_1h_pct": 8.9,
                        "change_4h_pct": 7.6,
                        "change_24h_pct": 5.3,
                    }],
                    "losers": [],
                },
                "24h": {"gainers": [], "losers": []},
            }
        },
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_fallback_covers_market_movers_missing_from_unified_opportunity(tmp_path):
    observed = datetime(2026, 9, 28, 6, 20, tzinfo=UTC)
    fresh = tmp_path / "fresh.json"
    _fresh_rotation(fresh, observed - timedelta(minutes=2))
    state = mod._refresh_market_mover_resilience_fallback(
        unified_market_context=_unified(observed),
        fresh_rotation_path=fresh,
        state_root=tmp_path / "state",
    )
    by_symbol = {row["symbol"]: row for row in state["contexts"]}

    assert "AUDIOUSDT" not in by_symbol  # primary Unified context remains owner
    assert by_symbol["MARSCOINUSDT"]["market_pressure_resilience"]["resilience_class"] == "COUNTER_MARKET_LEADER"
    assert by_symbol["MARSCOINUSDT"]["market_pressure_resilience_memory"]["state"] == "ACTIVE"
    assert by_symbol["牛来USDT"]["market_pressure_resilience"]["resilience_class"] == "COUNTER_MARKET_LEADER"
    assert state["decision_authority"] == "NONE"
    assert state["hard_gate"] is False
    assert state["ready_mutation"] is False
    assert state["live_order_change"] is False


def test_fallback_rejects_stale_market_mover_snapshot(tmp_path):
    observed = datetime(2026, 9, 28, 6, 20, tzinfo=UTC)
    fresh = tmp_path / "fresh.json"
    _fresh_rotation(fresh, observed - timedelta(minutes=16))
    with pytest.raises(ValueError, match="MARKET_MOVER_CAPTURE_STALE"):
        mod._refresh_market_mover_resilience_fallback(
            unified_market_context=_unified(observed),
            fresh_rotation_path=fresh,
            state_root=tmp_path / "state",
        )


def test_market_mover_rows_deduplicate_symbols_across_windows():
    snapshot = {
        "market_movers": {
            "windows": {
                "1h": {"gainers": [{"symbol": "MARSCOINUSDT", "change_1h_pct": 9.7}], "losers": []},
                "4h": {"gainers": [{"symbol": "MARSCOINUSDT", "change_1h_pct": 9.7}], "losers": []},
                "24h": {"gainers": [], "losers": []},
            }
        }
    }
    rows = mod._market_mover_rows(snapshot)
    assert len(rows) == 1
    assert rows[0]["market_mover_windows"] == ["1h", "4h"]
