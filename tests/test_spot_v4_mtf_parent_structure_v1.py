from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


HH = _load(
    "tv_hhll_5x5_reference_v1",
    "research/tv_hhll_5x5_reference_v1.py",
)
MTF = _load(
    "mtf_parent_structure_v1",
    "research/mtf_parent_structure_v1.py",
)


def _frame(values, *, start="2026-10-01T00:00:00Z", minutes=60):
    base = pd.Timestamp(start)
    rows = []
    for i, value in enumerate(values):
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
                "high": float(value) + 0.1,
                "low": float(value) - 0.1,
                "close": float(value),
                "volume": 100.0,
            }
        )
    return pd.DataFrame(rows)


def test_tv_5x5_pivot_is_not_available_before_five_right_bars_close():
    values = [8, 9, 10, 11, 12, 20, 12, 11, 10, 9, 8, 7, 8]
    frame = _frame(values)
    before = frame.iloc[9]["close_time"]
    after = frame.iloc[10]["close_time"]

    early = HH.tv_hhll_reference(frame, decision_cutoff=before)
    ready = HH.tv_hhll_reference(frame, decision_cutoff=after)

    assert not any(
        point["pivot_index"] == 5
        for point in early["points"]
    )
    pivot = next(
        point for point in ready["points"] if point["pivot_index"] == 5
    )
    assert pivot["confirmed_index"] == 10
    assert pivot["pivot_time"] != pivot["available_at"]


def test_tv_pattern_formulas_match_user_pine_reference():
    assert HH.classify_pattern(12, 10, 11, 9, 8) == "HH"
    assert HH.classify_pattern(8, 10, 9, 11, 12) == "LL"
    assert HH.classify_pattern(10, 12, 9, 11, 8) == "HL"
    assert HH.classify_pattern(10, 8, 11, 9, 12) == "LH"


def test_terminal_hh_candidate_can_be_invalidated_by_accepted_5m_extension():
    micro = _frame([9.8, 9.9, 10.05, 10.15, 10.2], minutes=5)
    result = MTF.resolve_terminal_candidate(
        {
            "candidate_type": "HH",
            "candidate_price": 10.0,
            "candidate_time": str(micro.iloc[0]["close_time"]),
        },
        micro,
        decision_cutoff=micro.iloc[-1]["close_time"],
    )
    assert result["candidate_resolution"] == "INVALIDATED_BY_EXTENSION"
    assert result["ltf_break_accepted"] is True
    assert result["replacement_candidate_price"] > 10.0


def test_terminal_ll_candidate_extension_is_symmetric():
    micro = _frame([10.2, 10.1, 9.95, 9.85, 9.8], minutes=5)
    result = MTF.resolve_terminal_candidate(
        {
            "candidate_type": "LL",
            "candidate_price": 10.0,
            "candidate_time": str(micro.iloc[0]["close_time"]),
        },
        micro,
        decision_cutoff=micro.iloc[-1]["close_time"],
    )
    assert result["candidate_resolution"] == "INVALIDATED_BY_EXTENSION"
    assert result["replacement_candidate_price"] < 10.0


def test_1m_cannot_become_decision_bearing_structure():
    frame = _frame([10.0] * 20, minutes=5)
    try:
        MTF.infer_parent_structure(
            frame,
            frame,
            frame,
            decision_cutoff=frame.iloc[-1]["close_time"],
            micro_tf="1m",
        )
    except ValueError as exc:
        assert "5m" in str(exc)
    else:
        raise AssertionError("1m structural authority must be rejected")


def test_research_safety_contract_is_read_only():
    for safety in (HH.SAFETY, MTF.SAFETY):
        assert safety["ready_mutation"] is False
        assert safety["paper_mutation"] is False
        assert safety["telegram_mutation"] is False
        assert safety["be_mutation"] is False
        assert safety["live_order_change"] is False
        assert safety["selection_uses_outcome"] is False


def test_recursive_hierarchy_preserves_staged_parent_child_chain():
    frames = {
        "1d": _frame([10.0] * 20, minutes=1440),
        "12h": _frame([10.0] * 20, minutes=720),
        "4h": _frame([10.0] * 20, minutes=240),
        "1h": _frame([10.0] * 20, minutes=60),
        "15m": _frame([10.0] * 20, minutes=15),
        "5m": _frame([10.0] * 20, minutes=5),
    }
    cutoff = max(frame.iloc[-1]["close_time"] for frame in frames.values())
    result = MTF.infer_recursive_hierarchy(
        frames,
        decision_cutoff=cutoff,
    )
    assert result["complete"] is True
    assert result["hierarchy"] == ["1d", "12h", "4h", "1h", "15m", "5m"]
    links = [
        (row["parent_tf"], row["child_tf"], row["micro_tf"])
        for row in result["snapshots"]
    ]
    assert links == [
        ("1d", "12h", "4h"),
        ("12h", "4h", "1h"),
        ("4h", "1h", "15m"),
        ("1h", "15m", "5m"),
    ]


def test_saved_candidate_reaches_final_confirmed_5x5_without_backdating():
    candidate = {
        "candidate_type": "HL",
        "candidate_price": 9.5,
        "candidate_time": "2026-10-01T05:59:59.999000+00:00",
    }
    reference = {
        "labeled_points": [
            {
                "label": "HL",
                "price": 9.5,
                "pivot_time": "2026-10-01T05:59:59.999000+00:00",
                "available_at": "2026-10-01T10:59:59.999000+00:00",
            }
        ]
    }
    result = MTF.resolve_previous_candidate_against_reference(
        candidate,
        reference,
    )
    assert result["candidate_resolution"] == "FINAL_CONFIRMED_5X5"
    assert result["candidate_resolution_at"] != candidate["candidate_time"]
