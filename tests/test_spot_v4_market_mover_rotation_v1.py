from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from screener_v33.spot_v4.unified_opportunity_v1 import normalize_fresh_rotation


SCANNER = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "spot_v4_bs_fresh_rotation_top10_v1.py"
)
SPEC = importlib.util.spec_from_file_location("market_mover_scanner_tested", SCANNER)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _ticker(symbol: str, change: float, volume: float = 2_000_000.0) -> dict:
    return {
        "symbol": symbol,
        "lastPrice": "1.0",
        "priceChangePercent": str(change),
        "quoteVolume": str(volume),
    }


def _rolling(symbol: str, change: float, volume: float = 500_000.0) -> dict:
    return {
        "symbol": symbol,
        "priceChangePercent": str(change),
        "quoteVolume": str(volume),
    }


def test_mover_board_observes_anti_chase_symbols_without_changing_admission():
    tickers = [
        _ticker("AAAUSDT", 25.0),
        _ticker("BBBUSDT", 5.0),
        _ticker("CCCUSDT", -2.0),
        _ticker("DDDUSDT", -12.0),
        _ticker("BTCUSDT", 1.0, 999_000_000.0),
    ]
    movers = MOD.build_market_mover_rotation(
        tickers,
        prior_payload={},
        captured_at_utc="2026-09-24T00:00:00+00:00",
        min_quote_volume=500_000.0,
        is_excluded_spot_symbol=lambda symbol: False,
        top_n=2,
    )
    assert movers["decision_authority"] == "NONE"
    assert movers["changes_admission"] is False
    assert movers["changes_score"] is False
    assert [row["symbol"] for row in movers["gainers"]] == ["AAAUSDT", "BBBUSDT"]
    assert [row["symbol"] for row in movers["losers"]] == ["DDDUSDT", "CCCUSDT"]
    assert movers["rank_index"]["AAAUSDT"]["gainer_state"] == "GAINER_BASELINE"
    assert movers["rank_index"]["DDDUSDT"]["loser_state"] == "LOSER_BASELINE"

    admitted = MOD.choose_stage1_tickers(
        tickers,
        min_quote_volume=500_000.0,
        max_count=20,
        is_excluded_spot_symbol=lambda symbol: False,
    )
    assert "AAAUSDT" not in {MOD.ticker_symbol(row) for row in admitted}


def test_rank_velocity_marks_new_gainer_and_acceleration():
    tickers = [
        _ticker("AAAUSDT", 9.0),
        _ticker("BBBUSDT", 8.0),
        _ticker("CCCUSDT", 7.0),
    ]
    prior = {
        "market_movers": {
            "rank_index": {
                "AAAUSDT": {"gainer_rank": 15, "loser_rank": 1},
                "BBBUSDT": {"gainer_rank": 1, "loser_rank": 15},
                "CCCUSDT": {"gainer_rank": 2, "loser_rank": 14},
            }
        }
    }
    movers = MOD.build_market_mover_rotation(
        tickers,
        prior_payload=prior,
        captured_at_utc="2026-09-24T00:05:00+00:00",
        min_quote_volume=500_000.0,
        is_excluded_spot_symbol=lambda symbol: False,
        top_n=20,
    )
    aaa = movers["rank_index"]["AAAUSDT"]
    assert aaa["gainer_rank"] == 1
    assert aaa["prior_gainer_rank"] == 15
    assert aaa["gainer_rank_delta"] == 14
    assert aaa["gainer_state"] == "GAINER_ACCELERATING"


def test_new_entrant_state_uses_top_n_boundary():
    tickers = [_ticker(f"C{i:02d}USDT", float(30 - i)) for i in range(1, 8)]
    prior_index = {
        row["symbol"]: {
            "gainer_rank": rank + 2,
            "loser_rank": 10 - rank,
        }
        for rank, row in enumerate(tickers, start=1)
    }
    prior_index["C01USDT"]["gainer_rank"] = 6
    movers = MOD.build_market_mover_rotation(
        tickers,
        prior_payload={"market_movers": {"rank_index": prior_index}},
        captured_at_utc="2026-09-24T00:10:00+00:00",
        min_quote_volume=500_000.0,
        is_excluded_spot_symbol=lambda symbol: False,
        top_n=3,
    )
    assert movers["rank_index"]["C01USDT"]["gainer_rank"] == 1
    assert movers["rank_index"]["C01USDT"]["gainer_state"] == "NEW_GAINER"


def test_unified_opportunity_preserves_mover_annotation_only():
    snapshot = {
        "metadata": {
            "model": "FRESH_ROTATION_TOP10_V1_2",
            "captured_at_utc": "2026-09-24T00:00:00+00:00",
        },
        "candidates": [
            {
                "symbol": "AAAUSDT",
                "price": 1.0,
                "total_score": 80,
                "rotation_state": "ROTATION_ACTIVE",
            }
        ],
        "market_movers": {
            "model": "SPOT_V4_MARKET_MOVER_ROTATION_V1",
            "rank_index": {
                "AAAUSDT": {
                    "gainer_rank": 4,
                    "loser_rank": 250,
                    "prior_gainer_rank": 44,
                    "prior_loser_rank": 210,
                    "gainer_rank_delta": 40,
                    "loser_rank_delta": -40,
                    "gainer_state": "GAINER_ACCELERATING",
                    "loser_state": "LOSER_OUTSIDE_TOP_N",
                }
            },
        },
    }
    rows = normalize_fresh_rotation(snapshot)
    assert len(rows) == 1
    payload = rows[0]["payload"]
    assert payload["market_mover_model"] == "SPOT_V4_MARKET_MOVER_ROTATION_V1"
    assert payload["market_mover_observational_only"] is True
    assert payload["gainer_rank"] == 4
    assert payload["gainer_rank_delta"] == 40
    assert payload["gainer_state"] == "GAINER_ACCELERATING"


def test_multitimeframe_board_ranks_1h_4h_24h_independently():
    tickers = [
        _ticker("AAAUSDT", 3.0),
        _ticker("BBBUSDT", 10.0),
        _ticker("CCCUSDT", -8.0),
    ]
    rolling = {
        "1h": {
            "AAAUSDT": _rolling("AAAUSDT", 6.0),
            "BBBUSDT": _rolling("BBBUSDT", 1.0),
            "CCCUSDT": _rolling("CCCUSDT", -4.0),
        },
        "4h": {
            "AAAUSDT": _rolling("AAAUSDT", 8.0),
            "BBBUSDT": _rolling("BBBUSDT", 5.0),
            "CCCUSDT": _rolling("CCCUSDT", -6.0),
        },
    }
    movers = MOD.build_market_mover_rotation(
        tickers,
        prior_payload={},
        captured_at_utc="2026-09-24T01:00:00+00:00",
        min_quote_volume=500_000.0,
        is_excluded_spot_symbol=lambda symbol: False,
        rolling_tickers=rolling,
        top_n=3,
    )
    assert movers["model"] == "SPOT_V4_MARKET_MOVER_ROTATION_V2"
    assert movers["schema_version"] == "2.1.0"
    assert movers["multi_window_complete"] is True
    assert [x["symbol"] for x in movers["windows"]["1h"]["gainers"]] == [
        "AAAUSDT", "BBBUSDT", "CCCUSDT"
    ]
    assert [x["symbol"] for x in movers["windows"]["24h"]["gainers"]] == [
        "BBBUSDT", "AAAUSDT", "CCCUSDT"
    ]
    aaa = movers["rank_index"]["AAAUSDT"]
    assert aaa["gainer_rank_1h"] == 1
    assert aaa["gainer_rank_4h"] == 1
    assert aaa["gainer_rank_24h"] == 2
    assert aaa["window_alignment"] == "UP_1H_4H_24H"
    assert aaa["gainer_rank"] == aaa["gainer_rank_24h"]


def test_short_window_fetch_failure_is_observational_fail_open():
    tickers = [_ticker("AAAUSDT", 5.0), _ticker("BBBUSDT", -3.0)]
    movers = MOD.build_market_mover_rotation(
        tickers,
        prior_payload={},
        captured_at_utc="2026-09-24T01:05:00+00:00",
        min_quote_volume=500_000.0,
        is_excluded_spot_symbol=lambda symbol: False,
        rolling_tickers={},
        rolling_fetch_errors={"1h": "RuntimeError", "4h": "RuntimeError"},
        top_n=2,
    )
    assert movers["multi_window_complete"] is False
    assert movers["windows"]["1h"]["gainers"] == []
    assert movers["windows"]["4h"]["losers"] == []
    assert [x["symbol"] for x in movers["gainers"]] == ["AAAUSDT", "BBBUSDT"]
    assert movers["changes_admission"] is False
    assert movers["changes_score"] is False


def test_multitimeframe_rank_velocity_is_window_specific():
    tickers = [_ticker("AAAUSDT", 3.0), _ticker("BBBUSDT", 2.0)]
    rolling = {
        "1h": {
            "AAAUSDT": _rolling("AAAUSDT", 7.0),
            "BBBUSDT": _rolling("BBBUSDT", 1.0),
        },
        "4h": {
            "AAAUSDT": _rolling("AAAUSDT", 4.0),
            "BBBUSDT": _rolling("BBBUSDT", 2.0),
        },
    }
    prior = {
        "market_movers": {
            "rank_index": {
                "AAAUSDT": {
                    "gainer_rank_1h": 15,
                    "gainer_rank_4h": 2,
                    "gainer_rank_24h": 2,
                    "loser_rank_1h": 1,
                    "loser_rank_4h": 1,
                    "loser_rank_24h": 1,
                }
            }
        }
    }
    movers = MOD.build_market_mover_rotation(
        tickers,
        prior_payload=prior,
        captured_at_utc="2026-09-24T01:10:00+00:00",
        min_quote_volume=500_000.0,
        is_excluded_spot_symbol=lambda symbol: False,
        rolling_tickers=rolling,
        top_n=20,
    )
    aaa = movers["rank_index"]["AAAUSDT"]
    assert aaa["gainer_rank_1h"] == 1
    assert aaa["gainer_rank_delta_1h"] == 14
    assert aaa["gainer_state_1h"] == "GAINER_ACCELERATING"


def test_unified_opportunity_preserves_v2_window_annotations_only():
    snapshot = {
        "metadata": {
            "model": "FRESH_ROTATION_TOP10_V1_2",
            "captured_at_utc": "2026-09-24T01:15:00+00:00",
        },
        "candidates": [{"symbol": "AAAUSDT", "price": 1.0, "total_score": 80}],
        "market_movers": {
            "model": "SPOT_V4_MARKET_MOVER_ROTATION_V2",
            "rank_index": {
                "AAAUSDT": {
                    "change_1h_pct": 4.0,
                    "change_4h_pct": 6.0,
                    "change_24h_pct": 8.0,
                    "gainer_rank": 3,
                    "gainer_rank_1h": 1,
                    "gainer_rank_4h": 2,
                    "gainer_rank_24h": 3,
                    "gainer_rank_delta_1h": 12,
                    "gainer_rank_delta_4h": 3,
                    "gainer_rank_delta_24h": 1,
                    "gainer_state_1h": "GAINER_ACCELERATING",
                    "gainer_state_4h": "GAINER_STABLE",
                    "gainer_state_24h": "GAINER_STABLE",
                    "loser_state_1h": "LOSER_OUTSIDE_TOP_N",
                    "loser_state_4h": "LOSER_OUTSIDE_TOP_N",
                    "loser_state_24h": "LOSER_OUTSIDE_TOP_N",
                    "prior_gainer_rank_1h": 13,
                    "prior_gainer_rank_4h": 5,
                    "prior_gainer_rank_24h": 4,
                    "window_alignment": "UP_1H_4H_24H",
                }
            },
        },
    }
    rows = normalize_fresh_rotation(snapshot)
    payload = rows[0]["payload"]
    assert payload["market_mover_model"] == "SPOT_V4_MARKET_MOVER_ROTATION_V2"
    assert payload["market_mover_observational_only"] is True
    assert payload["change_1h_pct"] == 4.0
    assert payload["change_4h_pct"] == 6.0
    assert payload["gainer_rank_1h"] == 1
    assert payload["gainer_rank_4h"] == 2
    assert payload["gainer_rank_24h"] == 3
    assert payload["gainer_state_1h"] == "GAINER_ACCELERATING"
    assert payload["gainer_state_24h"] == "GAINER_STABLE"
    assert payload["prior_gainer_rank_1h"] == 13
    assert payload["window_alignment"] == "UP_1H_4H_24H"


def test_market_mover_memory_persists_changed_rank_trajectory_and_reaccel_context():
    tickers = [_ticker("AAAUSDT", 3.0), _ticker("BBBUSDT", 2.0)]
    rolling = {
        "1h": {
            "AAAUSDT": _rolling("AAAUSDT", 8.0),
            "BBBUSDT": _rolling("BBBUSDT", 1.0),
        },
        "4h": {
            "AAAUSDT": _rolling("AAAUSDT", 4.0),
            "BBBUSDT": _rolling("BBBUSDT", 2.0),
        },
    }
    prior = {
        "market_movers": {
            "rank_index": {
                "AAAUSDT": {
                    "gainer_rank_1h": 15,
                    "gainer_rank_4h": 2,
                    "gainer_rank_24h": 2,
                    "loser_rank_1h": 1,
                    "loser_rank_4h": 1,
                    "loser_rank_24h": 1,
                    "ever_top10_24h": True,
                    "last_top10_at_24h_utc": "2026-09-24T00:00:00+00:00",
                    "best_gainer_rank_24h": 2,
                    "gainer_rank_trajectory_1h": [
                        {
                            "captured_at_utc": "2026-09-24T00:00:00+00:00",
                            "rank": 15,
                            "state": "GAINER_STABLE",
                        }
                    ],
                }
            }
        }
    }

    movers = MOD.build_market_mover_rotation(
        tickers,
        prior_payload=prior,
        captured_at_utc="2026-09-24T01:10:00+00:00",
        min_quote_volume=500_000.0,
        is_excluded_spot_symbol=lambda symbol: False,
        rolling_tickers=rolling,
        top_n=20,
    )
    aaa = movers["rank_index"]["AAAUSDT"]
    assert [point["rank"] for point in aaa["gainer_rank_trajectory_1h"]] == [15, 1]
    assert aaa["ever_top10_24h"] is True
    assert aaa["best_gainer_rank_24h"] == 1
    assert aaa["leader_memory"]["prior_top10_leader"] is True
    assert aaa["leader_memory"]["reacceleration_context"] is True
    assert aaa["leader_memory"]["observational_only"] is True

    second = MOD.build_market_mover_rotation(
        tickers,
        prior_payload={"market_movers": movers},
        captured_at_utc="2026-09-24T01:15:00+00:00",
        min_quote_volume=500_000.0,
        is_excluded_spot_symbol=lambda symbol: False,
        rolling_tickers=rolling,
        top_n=20,
    )
    aaa2 = second["rank_index"]["AAAUSDT"]
    assert [point["rank"] for point in aaa2["gainer_rank_trajectory_1h"]] == [15, 1]
    assert len(aaa2["gainer_rank_trajectory_1h"]) <= MOD.MARKET_MOVER_TRAJECTORY_MAX_POINTS
