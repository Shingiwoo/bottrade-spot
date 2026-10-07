from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "research"
    / "spot_v4_signal_entry_quality_forensic_v1"
    / "S7_old_vs_new_causal_replay_v1.json"
)


def _payload() -> dict:
    return json.loads(ARTIFACT.read_text(encoding="utf-8"))


def _row(bs: int) -> dict:
    rows = [row for row in _payload()["rows"] if int(row["bs"]) == bs]
    assert len(rows) == 1
    return rows[0]


def test_s7_replay_is_complete_causal_and_market_parity_checked() -> None:
    payload = _payload()
    assert payload["model"] == "SPOT_V4_P0_S7_CAUSAL_POLICY_REPLAY_V1"
    assert payload["source_count"] == 23
    assert payload["decision_logic_reads_historical_outcome"] is False
    assert payload["future_leak_free"] is True
    assert payload["source_feature_parity_pass"] is True
    assert [int(row["bs"]) for row in payload["rows"]] == list(
        range(900000793, 900000816)
    )


def test_s7_behavioral_delta_is_frozen() -> None:
    summary = _payload()["summary"]
    assert summary["signals"] == 23
    assert summary["changed_from_old_ready"] == 18
    assert summary["remain_ready"] == 5
    assert summary["likely_false_positive_prevented"] == 16
    assert summary["potential_false_negative_review"] == 1
    assert summary["new_admission_cut_states"] == {
        "READY": 5,
        "WAIT_ACTIVE_RESISTANCE": 5,
        "WAIT_EXECUTION_READINESS": 9,
        "WAIT_INVALIDATION_AUTHORITY": 2,
        "WAIT_SUPPORT_SAFE_INVALIDATION": 2,
    }


def test_s7_rlc_806_is_blocked_before_bad_admission() -> None:
    row = _row(900000806)
    assert row["symbol"] == "RLCUSDT"
    assert row["lane"] == "SWING"
    assert row["new"]["decision_cut_state"] == "WAIT_INVALIDATION_AUTHORITY"
    assert row["new"]["admission_cut_state"] == "WAIT_INVALIDATION_AUTHORITY"
    assert row["new"]["invalidation"]["selected_timeframe"] is None
    assert row["delta"]["likely_false_positive_prevented"] is True


def test_s7_nom_812_decision_positive_control_survives_then_revalidates() -> None:
    row = _row(900000812)
    assert row["symbol"] == "NOMUSDT"
    assert row["new"]["decision_cut_state"] == "READY"
    assert row["new"]["decision_cut"]["execution_readiness"]["state"] == (
        "EXECUTION_READY_NORMAL_RETEST"
    )
    assert row["new"]["decision_cut"]["momentum_flow"]["state"] == (
        "MOMENTUM_FLOW_HEALTHY"
    )
    assert row["new"]["admission_cut_state"] == "WAIT_ACTIVE_RESISTANCE"
    assert row["new"]["admission_blocker"]["reason"] == (
        "WAIT_RESISTANCE_REJECTION_RECLAIM"
    )
    assert row["delta"]["historical_highest_tp_hit"] == 0


def test_s7_win_809_execution_rejection_validator_is_not_mutated() -> None:
    row = _row(900000809)
    assert row["symbol"] == "WINUSDT"
    assert row["old"]["historical_terminal"] == "EXECUTION_REJECTED"
    assert row["delta"]["execution_rejection_control"] == (
        "PREEMPTED_BY_EARLIER_ENTRY_POLICY_EXECUTION_VALIDATOR_UNCHANGED"
    )


def test_s7_atom_807_remains_ready_as_anti_overfilter_control() -> None:
    row = _row(900000807)
    assert row["symbol"] == "ATOMUSDT"
    assert row["old"]["historical_terminal"] == "OPEN"
    assert row["new"]["decision_cut_state"] == "READY"
    assert row["new"]["admission_cut_state"] == "READY"
    assert row["delta"]["potential_false_negative_review"] is False
