from __future__ import annotations

import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "research" / "spot_v4_signal_entry_quality_forensic_v1"
SUMMARY = EVIDENCE / "BS900000793_to_BS900000815_forensic_summary_v1.json"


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
