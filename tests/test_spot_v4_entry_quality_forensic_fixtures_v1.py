from __future__ import annotations

import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.unified_invalidation_research_v1 import (
    _classify_execution_readiness_snapshot,
    _classify_momentum_flow_guard,
    _resistance_entry_gate,
)


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "research" / "spot_v4_signal_entry_quality_forensic_v1"
SUMMARY = EVIDENCE / "BS900000793_to_BS900000815_forensic_summary_v1.json"
RLC_CAUSAL = EVIDENCE / "BS900000806_RLCUSDT_causal_technical_replay_v1.json"


def _rows() -> list[dict]:
    payload = json.loads(SUMMARY.read_text(encoding="utf-8"))
    rows = payload["rows"]
    assert isinstance(rows, list)
    return rows


def _fixture(bs: int) -> dict:
    matches = [row for row in _rows() if int(row["bs"]) == bs]
    assert len(matches) == 1
    return matches[0]


def test_p0_forensic_cohort_is_frozen_and_contiguous() -> None:
    rows = _rows()
    assert len(rows) == 23
    assert [int(row["bs"]) for row in rows] == list(range(900000793, 900000816))
    assert all(str(row["invalid_tf"]).lower() == "5m" for row in rows)


def test_rlc_900000806_freezes_primary_bad_entry_fixture() -> None:
    row = _fixture(900000806)
    diag = row["diagnostics"]

    assert row["symbol"] == "RLCUSDT"
    assert row["lane"] == "SWING"
    assert row["state"] == "INVALID"
    assert row["entry_reference"] == pytest.approx(0.5629)
    assert row["invalid_below"] == pytest.approx(0.5570)
    assert row["invalid_tf"] == "5m"

    assert diag["decision_5m_latest_high_label"] == "LH"
    assert diag["decision_5m_latest_low_label"] == "LL"
    assert diag["canonical_stop_inside_decision_support"] is True
    assert diag["admission_inside_active_resistance"] is True
    assert diag["decision_rvol"] == pytest.approx(0.4435909021014662)


def test_win_900000809_freezes_execution_rejection_negative_control() -> None:
    row = _fixture(900000809)

    assert row["symbol"] == "WINUSDT"
    assert row["state"] == "EXECUTION_REJECTED"
    assert row["fill_at"] is None
    assert row["invalid_at"] is None


def test_nom_900000812_freezes_positive_entry_quality_control() -> None:
    row = _fixture(900000812)
    diag = row["diagnostics"]

    assert row["symbol"] == "NOMUSDT"
    assert row["state"] == "OPEN"
    assert diag["decision_5m_latest_high_label"] == "HH"
    assert diag["decision_5m_latest_low_label"] == "HL"
    assert diag["decision_15m_latest_high_label"] == "HH"
    assert diag["decision_15m_latest_low_label"] == "HL"
    assert diag["decision_inside_active_resistance"] is False
    assert diag["admission_inside_active_resistance"] is False
    assert diag["canonical_stop_inside_decision_support"] is False
    assert diag["decision_rvol"] > 1.0
    assert diag["decision_taker_buy_ratio"] > 0.5
    assert diag["decision_rs_1h_pp"] > 0.0


def test_s4_frozen_cohort_has_fifteen_decision_time_active_resistance_conflicts() -> None:
    rows = _rows()
    conflicted = [
        int(row["bs"])
        for row in rows
        if row.get("diagnostics", {}).get("decision_inside_active_resistance") is True
    ]
    assert conflicted == [
        900000794,
        900000795,
        900000796,
        900000797,
        900000798,
        900000800,
        900000802,
        900000803,
        900000805,
        900000807,
        900000809,
        900000810,
        900000811,
        900000813,
        900000814,
    ]


def test_s4_rlc_later_admission_is_role_reversal_resistance_conflict_baseline() -> None:
    row = _fixture(900000806)
    assert row["diagnostics"]["decision_inside_active_resistance"] is False
    assert row["diagnostics"]["admission_inside_active_resistance"] is True


def test_s4_rlc_raw_causal_replay_blocks_later_role_reversal_admission() -> None:
    payload = json.loads(RLC_CAUSAL.read_text(encoding="utf-8"))
    admission = payload["cuts"]["admission"]["support_resistance"]
    gate = _resistance_entry_gate(
        by_timeframe=admission["by_timeframe"],
        merged=admission,
        reference=float(admission["entry_reference"]),
    )
    assert float(admission["entry_reference"]) == pytest.approx(0.5573)
    assert gate["gate_pass"] is False
    assert gate["state"] == "WAIT_INSIDE_ACTIVE_RESISTANCE"
    assert gate["role_reversal_resistance"] is True
    assert gate["reason"] == "ROLE_REVERSAL_RESISTANCE"
    assert gate["nearest_resistance_room_pct"] == pytest.approx(0.0)
    assert gate["nearest_resistance"]["method"] == "ROLE_REVERSAL"


def test_s4_rlc_raw_decision_cut_is_not_falsely_blocked_by_later_resistance() -> None:
    payload = json.loads(RLC_CAUSAL.read_text(encoding="utf-8"))
    decision = payload["cuts"]["decision"]["support_resistance"]
    gate = _resistance_entry_gate(
        by_timeframe=decision["by_timeframe"],
        merged=decision,
        reference=float(decision["entry_reference"]),
    )
    assert float(decision["entry_reference"]) == pytest.approx(0.5629)
    assert gate["gate_pass"] is True
    assert gate["inside_active_resistance"] is False


def _summary_execution_snapshot(row: dict) -> tuple[dict, dict]:
    diag = row["diagnostics"]
    tf5 = {
        "structure": {
            "latest_high": {"label": diag.get("decision_5m_latest_high_label")},
            "latest_low": {"label": diag.get("decision_5m_latest_low_label")},
            "last_event": None,
        }
    }
    tf15 = {
        "structure": {
            "latest_high": {"label": diag.get("decision_15m_latest_high_label")},
            "latest_low": {"label": diag.get("decision_15m_latest_low_label")},
            "last_event": None,
        }
    }
    return tf5, tf15


def test_s5_rlc_raw_decision_waits_on_5m_lh_ll_without_fresh_reclaim() -> None:
    payload = json.loads(RLC_CAUSAL.read_text(encoding="utf-8"))
    decision = payload["cuts"]["decision"]
    sr = decision["support_resistance"]
    resistance = _resistance_entry_gate(
        by_timeframe=sr["by_timeframe"],
        merged=sr,
        reference=float(sr["entry_reference"]),
    )
    gate = _classify_execution_readiness_snapshot(
        tf5=decision["timeframes"]["5m"],
        tf15=decision["timeframes"]["15m"],
        resistance_gate=resistance,
        causal_boundary_verified=True,
    )
    assert gate["gate_pass"] is False
    assert gate["state"] == "WAIT_5M_BEARISH_STRUCTURE"
    assert gate["latest_15m_high_label"] == "HH"
    assert gate["latest_15m_low_label"] == "HL"
    assert gate["latest_5m_high_label"] == "LH"
    assert gate["latest_5m_low_label"] == "LL"
    assert gate["uses_flow_or_momentum_inputs"] is False


def test_s5_pha_summary_waits_on_15m_ll_structure() -> None:
    row = _fixture(900000803)
    tf5, tf15 = _summary_execution_snapshot(row)
    gate = _classify_execution_readiness_snapshot(
        tf5=tf5,
        tf15=tf15,
        causal_boundary_verified=True,
    )
    assert row["symbol"] == "PHAUSDT"
    assert gate["gate_pass"] is False
    assert gate["state"] == "WAIT_15M_STRUCTURE_RESET"


def test_s5_nom_summary_remains_normal_retest_positive_control() -> None:
    row = _fixture(900000812)
    tf5, tf15 = _summary_execution_snapshot(row)
    gate = _classify_execution_readiness_snapshot(
        tf5=tf5,
        tf15=tf15,
        causal_boundary_verified=True,
    )
    assert row["symbol"] == "NOMUSDT"
    assert gate["gate_pass"] is True
    assert gate["state"] == "EXECUTION_READY_NORMAL_RETEST"
    assert gate["mode"] == "NORMAL_RETEST"


def test_s5_frozen_cohort_structure_only_reclassification_is_deterministic() -> None:
    counts: dict[str, int] = {}
    ready_bs: list[int] = []
    for row in _rows():
        tf5, tf15 = _summary_execution_snapshot(row)
        gate = _classify_execution_readiness_snapshot(
            tf5=tf5,
            tf15=tf15,
            causal_boundary_verified=True,
        )
        counts[gate["state"]] = counts.get(gate["state"], 0) + 1
        if gate["gate_pass"]:
            ready_bs.append(int(row["bs"]))
    assert counts == {
        "WAIT_15M_STRUCTURE_RESET": 7,
        "WAIT_5M_BEARISH_STRUCTURE": 5,
        "WAIT_5M_RECLAIM_OR_HL": 4,
        "EXECUTION_READY_NORMAL_RETEST": 7,
    }
    assert ready_bs == [
        900000799,
        900000802,
        900000809,
        900000811,
        900000812,
        900000814,
        900000815,
    ]


def _summary_momentum_flow(row: dict) -> dict:
    diag = row["diagnostics"]
    return _classify_momentum_flow_guard(
        momentum5={
            "available": True,
            "macd_hist": diag.get("decision_5m_macd_hist"),
            "macd_hist_slope": None,
            "rsi_slope": None,
        },
        momentum15={
            "available": True,
            "macd_hist": diag.get("decision_15m_macd_hist"),
            "macd_hist_slope": diag.get("decision_15m_macd_hist_slope"),
            "rsi_slope": None,
        },
        flow={
            "available": True,
            "rvol_1h_vs_prior3h": diag.get("decision_rvol"),
            "taker_buy_ratio_1h": diag.get("decision_taker_buy_ratio"),
            "taker_positive_bars_last3": 0,
        },
        relative_strength={
            "coin_vs_btc_1h_pct_points": diag.get("decision_rs_1h_pp"),
            "rs_slope_15m_pp": None,
            "rs_slope_1h_pp": None,
        },
    )


def test_s6_rlc_summary_blocks_on_two_timeframe_macd_cooling() -> None:
    row = _fixture(900000806)
    gate = _summary_momentum_flow(row)
    assert row["symbol"] == "RLCUSDT"
    assert gate["gate_pass"] is False
    assert gate["state"] == "WAIT_COOLING"
    assert gate["severe_ltf_cooling"] is True
    assert gate["flow_weak"] is True


def test_s6_nom_summary_is_momentum_flow_healthy_positive_control() -> None:
    row = _fixture(900000812)
    gate = _summary_momentum_flow(row)
    assert row["symbol"] == "NOMUSDT"
    assert gate["gate_pass"] is True
    assert gate["state"] == "MOMENTUM_FLOW_HEALTHY"
    assert gate["flow_weak"] is False


def test_s6_atom807_mixed_momentum_does_not_get_overblocked() -> None:
    row = _fixture(900000807)
    gate = _summary_momentum_flow(row)
    assert row["symbol"] == "ATOMUSDT"
    assert row["state"] == "OPEN"
    assert gate["gate_pass"] is True
    assert gate["state"] == "MIXED_CONFIRMATION_CAUTION"


def test_s6_frozen_summary_reclassification_blocks_only_convergent_cooling() -> None:
    rows = _rows()
    states: dict[str, int] = {}
    blocked: list[int] = []
    for row in rows:
        gate = _summary_momentum_flow(row)
        states[gate["state"]] = states.get(gate["state"], 0) + 1
        if not gate["gate_pass"]:
            blocked.append(int(row["bs"]))
    assert blocked == [900000806, 900000810]
    assert states["WAIT_COOLING"] == 2
    assert states["MOMENTUM_FLOW_HEALTHY"] >= 1
    assert states["MIXED_CONFIRMATION_CAUTION"] >= 1
