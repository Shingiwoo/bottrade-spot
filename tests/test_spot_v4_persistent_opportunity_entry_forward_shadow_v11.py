from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_persistent_opportunity_entry_forward_shadow_v11.py"
spec = importlib.util.spec_from_file_location("persistent_entry_forward_shadow_v11", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


class Frame(dict):
    pass


class Col(list):
    def tolist(self):
        return list(self)


def frame(closes, highs=None, lows=None, volumes=None):
    highs = highs or [x * 1.001 for x in closes]
    lows = lows or [x * 0.999 for x in closes]
    volumes = volumes or [100.0] * len(closes)
    return Frame(
        close=Col(closes),
        high=Col(highs),
        low=Col(lows),
        volume=Col(volumes),
    )


def test_prev_1h_and_4h_high_are_rolling_closed_5m_highs_not_htf_bar_highs():
    c5 = [100.0 + i * 0.1 for i in range(60)]
    h5 = [x + 0.2 for x in c5]
    # Make the rolling 4h high deterministic and very different from synthetic
    # 1h/4h candle highs; only h5 is allowed to own prev-high geometry.
    h5[-1] = 110.0
    h5[-12] = 108.0
    c15 = [100.0 + i * 0.2 for i in range(20)]
    got = mod.build_market_facts(
        symbol="ABCUSDT",
        frames={
            "5m": frame(c5, highs=h5),
            "15m": frame(c15),
            "1h": frame([100.0, 101.0, 102.0], highs=[150.0, 160.0, 170.0]),
            "4h": frame([100.0, 102.0, 104.0], highs=[200.0, 210.0, 220.0]),
        },
        btc_frames={
            "1h": frame([100.0, 100.1, 100.2]),
            "4h": frame([100.0, 100.2, 100.4]),
        },
        observed_at="2026-09-09T08:00:00Z",
    )
    price = c5[-1]
    expected_1h = (price / max(h5[-12:]) - 1.0) * 100.0
    expected_4h = (price / max(h5[-48:]) - 1.0) * 100.0
    assert got["facts"]["vs_prev1h_high_pct"] == expected_1h
    assert got["facts"]["vs_prev4h_high_pct"] == expected_4h
    assert got["feature_owner"] == mod.FEATURE_OWNER


def test_higher_low_proxy_matches_original_latest_low_gt_previous_low_contract():
    c5 = [100.0 + i * 0.1 for i in range(20)]
    lows = [x - 0.1 for x in c5]
    lows[-2] = 99.0
    lows[-1] = 99.5
    c15 = [100.0 + i * 0.2 for i in range(20)]
    got = mod.build_market_facts(
        symbol="ABCUSDT",
        frames={
            "5m": frame(c5, lows=lows),
            "15m": frame(c15),
            "1h": frame([100.0, 101.0, 102.0]),
            "4h": frame([100.0, 102.0, 104.0]),
        },
        btc_frames={
            "1h": frame([100.0, 100.1, 100.2]),
            "4h": frame([100.0, 100.2, 100.4]),
        },
        observed_at="2026-09-09T08:00:00Z",
    )
    assert got["structure"]["higher_low_5m_proxy"] is True
    assert got["feature_parity"]["higher_low_5m_proxy"] == "LATEST_LOW_GT_PREVIOUS_LOW"


def test_strict_hold_has_no_tolerance():
    closes = [100.0, 100.0, 99.99]
    ema = [100.0, 100.0, 100.0]
    assert mod._strict_hold(closes, ema) == 0


def test_v11_reuses_v1_execution_policy_and_mutation_contract():
    got = mod.base.evaluate_execution(
        matched_cells=["FAST_MOMENTUM", "MEDIUM_MOMENTUM", "MEDIUM_BREAKOUT"],
        entry_price=100.0,
        structural_invalid=97.0,
        risk_cap_pct=4.0,
        geometry_evidence_missing=[
            "TARGET_RISK_OWNER_BLOCKED:NEAREST_RESISTANCE_ROOM_BELOW_MIN"
        ],
        room_state="BLOCKED",
        remaining_room_pct=0.5,
    )
    assert got["state"] == mod.base.HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW
    assert got["ready_mutation"] is False
    assert got["paper_mutation"] is False
    assert got["live_order_change"] is False
