import importlib.util
import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_major_mover_context_v1.py"
spec = importlib.util.spec_from_file_location("major_mover_context_v1_testmod", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_oi_summary_exposes_reservoir_horizons():
    rows = []
    for i, value in enumerate([100, 102, 104, 106, 110, 115, 120, 125, 130, 140]):
        rows.append({
            "timestamp": i,
            "sumOpenInterest": str(value / 10),
            "sumOpenInterestValue": str(value),
        })
    out = mod._oi_summary(rows)
    assert out["status"] == "COMPLETE"
    assert out["change_1h_pct"] > 0
    assert out["change_8h_pct"] > 0
    assert out["current_vs_lowest_72h_pct"] > 0


def test_ratio_normalizes_fraction_to_percent():
    out = mod._ratio([{
        "timestamp": 1,
        "longShortRatio": "1.5",
        "longAccount": "0.60",
        "shortAccount": "0.40",
    }])
    assert out["long_pct"] == 60.0
    assert out["short_pct"] == 40.0
    assert out["long_short_ratio"] == 1.5


def test_candidate_selection_is_bounded_and_non_global():
    sonar = {"rows": []}
    micro = {"rows": []}
    for i in range(20):
        symbol = f"C{i:02d}USDT"
        sonar["rows"].append({
            "symbol": symbol,
            "sonar_state": "BUILDING",
            "attention_score": 20 + i,
            "active_pulse_15m": 1 if i > 15 else 0,
            "features": {"micro_rank_delta_1m": i},
        })
        micro["rows"].append({
            "symbol": symbol,
            "micro_state": "BUILDING",
            "rank_delta_1m": i,
        })
    selected = mod._candidate_symbols(sonar, micro, 6)
    assert len(selected) == 6
    assert "BTCUSDT" not in selected


def _capital_rotation_fixture(
    evaluated_at="2026-10-08T00:00:00Z",
    states=None,
):
    states = states or [
        ("KAIAUSDT", "HYPER_ARMED", "FRESH"),
        ("ARKUSDT", "PRE_HYPER_WATCH", "FRESH"),
        ("SANDUSDT", "SECOND_LEG_WATCH", "LOW_CONFIDENCE"),
        ("OLDUSDT", "HYPER_ARMED", "STALE_LIVE"),
        ("WATCHUSDT", "ROTATION_WATCH", "FRESH"),
    ]
    return {
        "model": "SPOT_V4_CAPITAL_ROTATION_SHADOW_V1",
        "schema_version": "1.0.0",
        "evaluated_at": evaluated_at,
        "candidates": [
            {
                "symbol": symbol,
                "rotation_state": state,
                "health": health,
                "scores": {"final_priority": 90 - index},
            }
            for index, (symbol, state, health) in enumerate(states)
        ],
    }


def _native_fixture():
    sonar = {"rows": []}
    micro = {"rows": []}
    for i in range(8):
        symbol = f"N{i:02d}USDT"
        sonar["rows"].append({
            "symbol": symbol,
            "sonar_state": "BUILDING",
            "attention_score": 50 + i,
            "active_pulse_15m": 1,
            "features": {"micro_rank_delta_1m": i},
        })
        micro["rows"].append({
            "symbol": symbol,
            "micro_state": "BUILDING",
            "rank_delta_1m": i,
        })
    return sonar, micro


def test_capital_rotation_promotion_reuses_canonical_candidate_order():
    from datetime import UTC, datetime

    out = mod._capital_rotation_promoted(
        _capital_rotation_fixture(),
        now=datetime(2026, 10, 8, 0, 1, tzinfo=UTC),
        max_symbols=6,
    )

    assert out["status"] == "AVAILABLE"
    assert out["symbols"] == ["KAIAUSDT", "ARKUSDT", "SANDUSDT"]
    assert "WATCHUSDT" not in out["symbols"]
    assert "OLDUSDT" not in out["symbols"]


def test_capital_rotation_stale_source_is_rejected():
    from datetime import UTC, datetime

    out = mod._capital_rotation_promoted(
        _capital_rotation_fixture(
            evaluated_at="2026-10-07T23:30:00Z",
        ),
        now=datetime(2026, 10, 8, 0, 0, tzinfo=UTC),
        max_symbols=6,
    )

    assert out["status"] == "STALE_REJECTED"
    assert out["symbols"] == []


def test_derivatives_admission_reserves_at_most_half_for_capital_rotation():
    from datetime import UTC, datetime

    sonar, micro = _native_fixture()
    out = mod._admitted_symbols(
        sonar,
        micro,
        _capital_rotation_fixture(),
        now=datetime(2026, 10, 8, 0, 1, tzinfo=UTC),
        max_symbols=6,
    )

    assert len(out["selected_symbols"]) == 6
    assert out["capital_rotation_reserved_slots"] == 3
    assert out["selected_symbols"][:3] == [
        "KAIAUSDT",
        "ARKUSDT",
        "SANDUSDT",
    ]
    assert all(
        "CAPITAL_ROTATION_PROMOTED_PRIOR_CYCLE"
        in out["selected_symbol_sources"][symbol]
        for symbol in out["selected_symbols"][:3]
    )
    native_selected = [
        symbol
        for symbol in out["selected_symbols"]
        if "MAJOR_MOVER_NATIVE_SONAR_MICRO"
        in out["selected_symbol_sources"][symbol]
    ]
    assert len(native_selected) >= 3


def test_missing_or_stale_capital_rotation_preserves_native_selector():
    from datetime import UTC, datetime

    sonar, micro = _native_fixture()
    native = mod._candidate_symbols(sonar, micro, 6)
    stale = mod._admitted_symbols(
        sonar,
        micro,
        _capital_rotation_fixture(
            evaluated_at="2026-10-07T23:00:00Z",
        ),
        now=datetime(2026, 10, 8, 0, 0, tzinfo=UTC),
        max_symbols=6,
    )

    assert stale["selected_symbols"] == native
    assert stale["capital_rotation"]["status"] == "STALE_REJECTED"


def test_overlap_keeps_one_symbol_and_records_both_sources():
    from datetime import UTC, datetime

    sonar, micro = _native_fixture()
    capital = _capital_rotation_fixture(states=[
        ("N07USDT", "HYPER_ARMED", "FRESH"),
        ("KAIAUSDT", "HYPER_ARMED", "FRESH"),
        ("ARKUSDT", "PRE_HYPER_WATCH", "FRESH"),
    ])
    out = mod._admitted_symbols(
        sonar,
        micro,
        capital,
        now=datetime(2026, 10, 8, 0, 1, tzinfo=UTC),
        max_symbols=6,
    )

    assert out["selected_symbols"].count("N07USDT") == 1
    assert sorted(out["selected_symbol_sources"]["N07USDT"]) == [
        "CAPITAL_ROTATION_PROMOTED_PRIOR_CYCLE",
        "MAJOR_MOVER_NATIVE_SONAR_MICRO",
    ]
    assert len(out["selected_symbols"]) == 6


def test_taker_summary_requires_two_samples_for_persistence():
    one = mod._taker_summary([
        {
            "buySellRatio": "1.20",
            "buyVol": "120",
            "sellVol": "100",
            "timestamp": 1,
        }
    ])
    assert one["status"] == "PARTIAL"
    assert one["state"] == "LATEST_BUY_UNCONFIRMED"
    assert one["persistence"] is None

    two = mod._taker_summary([
        {
            "buySellRatio": "1.10",
            "buyVol": "110",
            "sellVol": "100",
            "timestamp": 1,
        },
        {
            "buySellRatio": "1.20",
            "buyVol": "120",
            "sellVol": "100",
            "timestamp": 2,
        },
    ])
    assert two["status"] == "COMPLETE"
    assert two["sample_count"] == 2
    assert two["latest_ratio"] == 1.2
    assert two["previous_ratio"] == 1.1
    assert two["persistence"] == 1.0
    assert two["state"] == "PERSISTENT_BUY"
    assert two["persistent_buy"] is True


def test_taker_summary_mixed_sequence_is_not_persistent_confirmation():
    out = mod._taker_summary([
        {"buySellRatio": "0.90", "timestamp": 1},
        {"buySellRatio": "1.20", "timestamp": 2},
    ])

    assert out["status"] == "COMPLETE"
    assert out["persistence"] == 0.5
    assert out["state"] == "LATEST_BUY_UNCONFIRMED"
    assert out["persistent_buy"] is False


def test_ratio_preserves_previous_and_delta_without_extra_fetch():
    out = mod._ratio([
        {
            "timestamp": 1,
            "longShortRatio": "1.20",
            "longAccount": "0.55",
            "shortAccount": "0.45",
        },
        {
            "timestamp": 2,
            "longShortRatio": "1.35",
            "longAccount": "0.57",
            "shortAccount": "0.43",
        },
    ])

    assert out["sample_count"] == 2
    assert out["long_short_ratio"] == 1.35
    assert out["previous_long_short_ratio"] == 1.2
    assert out["ratio_delta"] == pytest.approx(0.15)
