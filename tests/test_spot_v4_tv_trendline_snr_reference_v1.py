from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


MOD = _load(
    "tv_trendline_snr_reference_v1",
    "research/tv_trendline_snr_reference_v1.py",
)


def _frame(
    closes,
    *,
    start="2026-10-01T00:00:00Z",
    minutes=5,
    highs=None,
    lows=None,
):
    base = pd.Timestamp(start)
    rows = []
    highs = highs or [float(value) + 0.2 for value in closes]
    lows = lows or [float(value) - 0.2 for value in closes]
    for i, value in enumerate(closes):
        open_time = base + pd.to_timedelta(i * minutes, unit="min")
        close_time = (
            open_time
            + pd.to_timedelta(minutes, unit="min")
            - pd.to_timedelta(1, unit="ms")
        )
        rows.append(
            {
                "open_time": open_time,
                "close_time": close_time,
                "open": float(value),
                "high": float(highs[i]),
                "low": float(lows[i]),
                "close": float(value),
                "volume": 100.0,
            }
        )
    return pd.DataFrame(rows)


def test_trendline_pivot_is_causal_and_not_backdated():
    frame = _frame([8, 10, 8, 9, 7, 9, 8])
    before = MOD.trendline20_close_body_reference(
        frame,
        decision_cutoff=frame.iloc[3]["close_time"],
        period=1,
    )
    after = MOD.trendline20_close_body_reference(
        frame,
        decision_cutoff=frame.iloc[4]["close_time"],
        period=1,
    )

    assert before["upper_tl_anchor_2"] is None
    assert after["upper_tl_anchor_2"] is not None
    assert (
        after["upper_tl_anchor_2"]["pivot_time"]
        != after["upper_tl_anchor_2"]["available_at"]
    )


def test_upper_break_and_retest_hold_follow_active_anchor_family():
    closes = [8, 10, 8, 9, 7, 9, 8]
    lows = [7.8, 9.8, 7.8, 8.8, 6.8, 8.8, 7.4]
    frame = _frame(closes, lows=lows)

    result = MOD.trendline20_close_body_reference(
        frame,
        decision_cutoff=frame.iloc[-1]["close_time"],
        period=1,
    )

    assert result["upper_tl_anchor_1"]["price"] == 10.0
    assert result["upper_tl_anchor_2"]["price"] == 9.0
    assert result["upper_break_confirmed"] is True
    assert result["upper_retest_hold"] is True
    assert "UPPER_BREAK_CONFIRMED" in result["states"]
    assert "UPPER_RETEST_HOLD" in result["states"]


def test_crossed_geometry_preserves_upper_lower_family_names():
    geometry = MOD._line_geometry(9.0, 10.0, 9.5)
    assert geometry["line_order"] == "CROSSED_LOWER_ABOVE_UPPER"
    assert geometry["crossed_geometry"] is True
    assert geometry["between_trendlines"] is True


def test_fixed_hilo_chain_inserts_intervening_extreme_for_same_side_pivots():
    frame = _frame(
        [10, 9, 8, 9, 8.5, 8, 9],
        highs=[10.2, 9.5, 8.4, 11.0, 9.5, 8.2, 9.2],
        lows=[9.8, 8.8, 7.5, 8.6, 8.0, 7.0, 8.8],
    )
    first = MOD.PivotPoint(
        kind="LOW",
        origin_index=2,
        confirmed_index=3,
        price=7.5,
        pivot_time=MOD._iso(frame.iloc[2]["open_time"]),
        pivot_close_at=MOD._iso(frame.iloc[2]["close_time"]),
        available_at=MOD._iso(frame.iloc[3]["close_time"]),
        method="RAW_PIVOT_LOW",
    )
    second = MOD.PivotPoint(
        kind="LOW",
        origin_index=5,
        confirmed_index=6,
        price=7.0,
        pivot_time=MOD._iso(frame.iloc[5]["open_time"]),
        pivot_close_at=MOD._iso(frame.iloc[5]["close_time"]),
        available_at=MOD._iso(frame.iloc[6]["close_time"]),
        method="RAW_PIVOT_LOW",
    )

    chain = MOD._build_fixed_hilo_chain(frame, [first, second])

    assert [point.kind for point in chain] == ["LOW", "HIGH", "LOW"]
    assert chain[1].synthetic is True
    assert chain[1].price == 11.0
    assert chain[1].available_at == second.available_at


def test_snr_reference_obeys_confirmation_cutoff():
    frame = _frame(
        [10, 9, 8, 9, 10, 9, 8],
        highs=[10.2, 9.2, 8.3, 9.3, 10.4, 9.2, 8.3],
        lows=[9.8, 8.8, 7.0, 8.8, 9.8, 8.8, 7.2],
    )

    before = MOD.snr_swing_hilo20_reference(
        frame,
        decision_cutoff=frame.iloc[3]["close_time"],
        period=2,
    )
    after = MOD.snr_swing_hilo20_reference(
        frame,
        decision_cutoff=frame.iloc[4]["close_time"],
        period=2,
    )

    assert before["S1"] is None
    assert after["S1"] is not None
    assert after["S1"]["origin_index"] == 2
    assert after["S1"]["confirmed_index"] == 4


def test_bs_comparison_preserves_inside_active_resistance_block():
    reference = {
        "latest_price": 100.0,
        "S1": {"price": 97.0},
        "S2": None,
        "S3": None,
        "R1": {"price": 104.0},
        "R2": None,
        "R3": None,
    }
    bs = {
        "entry_reference": 100.0,
        "nearest_support": {
            "bottom": 96.0,
            "top": 98.0,
            "maturity_pass": True,
            "maturity_reason": "MATURE",
            "role_reversal": False,
        },
        "nearest_resistance": {
            "bottom": 99.0,
            "top": 102.0,
            "role_reversal": True,
            "role_reversed_from": "SUPPORT",
        },
        "support_maturity_gate_pass": True,
        "inside_active_resistance": True,
        "nearest_resistance_room_pct": 0.0,
        "room_threshold_pct": 4.0,
        "room_threshold_pass": False,
        "room_distance_hard_gate": False,
        "room_gate_policy": "INSIDE_ACTIVE_RESISTANCE_ONLY",
        "room_gate_pass": False,
    }

    result = MOD.compare_reference_with_bs_snr(reference, bs)

    assert result["inside_active_resistance"] is True
    assert result["room_telemetry"]["room_gate_pass"] is False
    assert result["room_telemetry"]["room_gate_policy"] == (
        "INSIDE_ACTIVE_RESISTANCE_ONLY"
    )
    assert result["canonical_block_preserved"] is True
    assert result["canonical_snr_replacement"] is False


def test_session3_safety_contract_is_research_only():
    assert MOD.SAFETY["ready_mutation"] is False
    assert MOD.SAFETY["paper_mutation"] is False
    assert MOD.SAFETY["strategy_mutation"] is False
    assert MOD.SAFETY["canonical_snr_replacement"] is False
    assert MOD.SAFETY["telegram_mutation"] is False
    assert MOD.SAFETY["be_mutation"] is False
    assert MOD.SAFETY["live_order_change"] is False
    assert MOD.SAFETY["selection_uses_outcome"] is False
