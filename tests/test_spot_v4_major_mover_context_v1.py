import importlib.util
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
