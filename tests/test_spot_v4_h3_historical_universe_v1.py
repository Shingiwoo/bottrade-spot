from __future__ import annotations
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_h3_historical_universe_v1.py"
spec = importlib.util.spec_from_file_location("h3", P)
assert spec and spec.loader
M = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = M
spec.loader.exec_module(M)


def test_pct_change_and_return_direction():
    assert round(M.pct_change(100, 105), 6) == 5.0
    assert round(M.pct_change(105, 100), 6) == -4.761905


def test_rvol_excludes_current_from_baseline():
    values = [10.0] * 20 + [30.0]
    assert M.rvol_current_vs_prior(values, 20) == 3.0


def test_btc_regime_matches_return_only_contract():
    assert M.btc_regime(-1.6, 0.0) == "STRESS"
    assert M.btc_regime(-0.6, 0.0) == "WEAK"
    assert M.btc_regime(0.6, 0.2) == "STRONG"
    assert M.btc_regime(0.1, 0.1) == "NEUTRAL"


def test_mover_rank_delta_semantics_old_minus_new():
    assert M.mover_state("GAINER", 1, 12, 20, False) == "GAINER_ACCELERATING"
    assert M.mover_state("GAINER", 12, 1, 20, False) == "GAINER_DECELERATING"
    assert M.mover_state("LOSER", 3, 4, 20, False) == "LOSER_STABLE"


def test_series_slice_is_causal():
    s = M.Series(
        close_time=[1000, 2000, 3000],
        open_time=[1, 2, 3],
        open=[1, 2, 3],
        high=[1, 2, 3],
        low=[1, 2, 3],
        close=[1, 2, 3],
        volume=[1, 1, 1],
        quote=[10, 20, 30],
        taker_quote=[5, 10, 15],
    )
    x = s.slice_to(2000)
    assert x.close_time == [1000, 2000]
    assert x.close == [1, 2]


def test_rank_excludes_btc_reference():
    rows = [
        {"symbol": "BTCUSDT", "return_1h_pct": 9.0, "quote_volume_24h": 999},
        {"symbol": "ETHUSDT", "return_1h_pct": 2.0, "quote_volume_24h": 100},
        {"symbol": "SOLUSDT", "return_1h_pct": 1.0, "quote_volume_24h": 100},
    ]
    assert M._rank_map(rows, "return_1h_pct", True) == {
        "ETHUSDT": 1,
        "SOLUSDT": 2,
    }


def test_fresh_rotation_reference_btc_never_candidate():
    e = M.empty_series()
    row = M._fresh_rotation_candidate(
        "BTCUSDT", e, e, e, e, e, 1.0, 1_000_000.0
    )
    assert row["fresh_rotation_eligible"] is False
    assert row["fresh_rotation_status"] == "REFERENCE_ASSET_BTC"


def test_safety_and_scope_contract():
    assert M.UNIVERSE_SCOPE == "PHASE_A_TOP10"
    assert M.FULL_MARKET_PARITY is False
    assert M.DECISION_AUTHORITY == "NONE"
    assert M.EXECUTION_EFFECT == "NONE"

def test_phase_b_40_cohort_contract():
    c=M._load_cohort_contract(ROOT/"config"/"spot_v4_phase_b_40_cohort_v1.json")
    assert c["universe_scope"]=="PHASE_B_TOTAL40"
    assert c["rank_scope"]=="PHASE_B_40_ALTS_EXCLUDING_BTC_REFERENCE"
    assert c["fresh_rotation_reconstruction"]=="CLOSED_BAR_PHASE_B_40_APPROXIMATION_V1"
    assert c["output_stem"]=="h3_phase_b_40"
    assert len(c["symbols"])==40
    assert c["symbols"][0]=="BTCUSDT"


def test_phase_a_contract_remains_backward_compatible():
    c=M._load_cohort_contract(ROOT/"config"/"spot_v4_h2_2_anchor_cohort_v1.json")
    assert c["universe_scope"]=="PHASE_A_TOP10"
    assert c["rank_scope"]=="PHASE_A_ALTS_EXCLUDING_BTC_REFERENCE"
    assert c["fresh_rotation_reconstruction"]=="CLOSED_BAR_PHASE_A_APPROXIMATION_V1"
    assert c["output_stem"]=="h3_phase_a"
    assert M._load_cohort(ROOT/"config"/"spot_v4_h2_2_anchor_cohort_v1.json")==c["symbols"]

