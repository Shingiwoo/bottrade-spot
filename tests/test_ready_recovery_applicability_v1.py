from __future__ import annotations

from screener_v33.signals import _pullback_recovery_ready_gate


def gate(*, mode: str, source_lane: str = "MAIN", phase: str = "NORMAL", recovery_passed: bool = False):
    return _pullback_recovery_ready_gate(
        record={"best_mode": mode},
        source_lane=source_lane,
        phase={"phase": phase},
        recovery_reclaim={
            "passed": recovery_passed,
            "reason": "TEST_RECOVERY_PASS" if recovery_passed else "TEST_RECOVERY_FAIL",
        },
    )


def test_pre_pump_normal_phase_is_not_applicable_and_passes():
    result = gate(mode="PRE_PUMP_STRUCTURE_ARMED")
    assert result["applicable"] is False
    assert result["passed"] is True
    assert result["reason"] == "NOT_APPLICABLE"


def test_pump_squeeze_is_not_applicable_and_passes():
    result = gate(mode="PUMP_SQUEEZE", source_lane="PUMP")
    assert result["applicable"] is False
    assert result["passed"] is True


def test_normal_pullback_is_not_applicable_and_passes():
    result = gate(mode="PULLBACK", phase="NORMAL")
    assert result["applicable"] is False
    assert result["passed"] is True


def test_pullback_post_pump_requires_recovery_reclaim():
    result = gate(mode="PULLBACK", phase="POST_PUMP_RETRACE", recovery_passed=False)
    assert result["applicable"] is True
    assert result["required"] is True
    assert result["passed"] is False
    assert result["reason"] == "PULLBACK_POST_PUMP_RECOVERY_RECLAIM_REQUIRED"


def test_pullback_post_pump_accepts_proven_recovery_reclaim():
    result = gate(mode="PULLBACK", phase="POST_PUMP_RETRACE", recovery_passed=True)
    assert result["applicable"] is True
    assert result["passed"] is True
    assert result["recovery_reclaim_passed"] is True


def test_non_pullback_post_pump_does_not_repurpose_recovery_exception():
    # The recovery exception is not applicable. The independent
    # `not_post_pump_retrace` check in revalidation still blocks the phase.
    result = gate(mode="PRE_PUMP_STRUCTURE_ARMED", phase="POST_PUMP_RETRACE", recovery_passed=False)
    assert result["applicable"] is False
    assert result["passed"] is True
