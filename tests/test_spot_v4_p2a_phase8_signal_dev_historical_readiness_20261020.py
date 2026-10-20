"""P2-A: immutable Phase-8 READY does not imply actionable Signal Dev entry.

Only current latest READY generation with an active fresh FAST episode is
evaluated by the existing Sonar Paper admission. The suite changes no policy.
"""
from copy import deepcopy
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.fast_admission_lifecycle_v1 import (
    CURRENT_EVALUABLE,
    EPISODE_SUPPRESSED,
    FAST_ADMISSION_EVALUATED,
    HISTORICAL_GENERATION_INACTIVE,
    TEMPORARY_WAIT,
    build_fast_admission_lifecycle,
)


NOW = datetime(2026, 10, 20, 12, 59, tzinfo=UTC)


def ready(symbol: str, signal_id: str, gen: str, minutes_ago: int):
    t = (NOW - timedelta(minutes=minutes_ago)).isoformat()
    return {
        "symbol": symbol, "signal_id": signal_id,
        "opportunity_id": "UO-" + symbol, "generation_id": gen,
        "decision_at": t, "canonical_ready": True,
        "immutable": True, "plan_hash": "hash-" + signal_id,
        "plan": {"lane": "FAST", "decision_at": t, "generation_id": gen},
    }


def gate(signal_id, reason="SONAR_DECISION_MISSING", admitted=False):
    return {
        "signal_id": signal_id,
        "gate_admitted": admitted,
        "reason_codes": [reason] if reason else [],
    }


def strength(*symbols, time=NOW):
    return {
        "evaluated_at": time.isoformat(),
        "rows": [
            {"symbol": symbol, "active": True, "episode_id": "FSI-" + symbol}
            for symbol in symbols
        ],
    }


def test_historical_immutable_ready_without_active_episode_must_not_open():
    source = [ready("ETHFIUSDT", "SIG-ETHFI", "UG-ETHFI", 18)]
    original = deepcopy(source)
    out = build_fast_admission_lifecycle(
        source, [gate("SIG-ETHFI")], strength(), evaluated_at=NOW
    )
    row = out["rows"][0]
    assert row["lifecycle_state"] == HISTORICAL_GENERATION_INACTIVE
    assert row["is_latest_generation_for_symbol"] is True
    assert row["active_coverage_denominator"] is False
    assert row["gate_admitted"] is False
    assert row["decision_covered"] is False
    assert row["gate_reason_codes"] == ["SONAR_DECISION_MISSING"]
    assert out["counts"]["raw_sonar_decision_missing_rows"] == 1
    assert out["counts"]["active_decision_missing"] == 0
    assert out["counts"]["active_coverage_denominator"] == 0
    assert source == original  # immutable trade plan not rewritten
    assert source[0]["canonical_ready"] is True


def test_missing_current_decision_is_not_hidden_when_episode_active():
    source = [ready("ETHFIUSDT", "SIG-ETHFI", "UG-ETHFI", 1)]
    out = build_fast_admission_lifecycle(
        source, [gate("SIG-ETHFI")], strength("ETHFIUSDT"),
        evaluated_at=NOW,
    )
    x = out["rows"][0]
    assert x["lifecycle_state"] == CURRENT_EVALUABLE
    assert x["active_coverage_denominator"] is True
    assert x["admission_evaluated"] is False
    assert x["gate_admitted"] is False
    assert out["counts"]["active_decision_missing"] == 1


def test_older_ready_same_symbol_does_not_expand_active_denominator():
    source = [
        ready("ETHFIUSDT", "SIG-OLD", "UG-OLD", 18),
        ready("ETHFIUSDT", "SIG-NEW", "UG-NEW", 1),
    ]
    out = build_fast_admission_lifecycle(
        source, [gate("SIG-OLD"), gate("SIG-NEW")],
        strength("ETHFIUSDT"), evaluated_at=NOW,
    )
    by_id = {x["signal_id"]: x for x in out["rows"]}
    assert by_id["SIG-OLD"]["lifecycle_state"] == EPISODE_SUPPRESSED
    assert by_id["SIG-OLD"]["active_coverage_denominator"] is False
    assert by_id["SIG-NEW"]["lifecycle_state"] == CURRENT_EVALUABLE
    assert by_id["SIG-NEW"]["active_coverage_denominator"] is True
    assert out["counts"]["active_coverage_denominator"] == 1
    assert out["counts"]["raw_sonar_decision_missing_rows"] == 2
    assert out["counts"]["active_decision_missing"] == 1


def test_only_actual_decision_with_current_strength_covers_gate():
    source = [ready("ETHFIUSDT", "SIG-ETHFI", "UG-ETHFI", 1)]
    event = gate("SIG-ETHFI", reason="", admitted=False)
    event.update({"decision_id": "SD-EXACT", "decision_action": "WAIT_RETEST"})
    out = build_fast_admission_lifecycle(
        source, [event], strength("ETHFIUSDT"), evaluated_at=NOW
    )
    row = out["rows"][0]
    assert row["lifecycle_state"] == TEMPORARY_WAIT
    assert row["admission_evaluated"] is True
    assert row["decision_covered"] is True
    assert row["gate_admitted"] is False
    assert out["counts"]["active_decision_missing"] == 0
    assert out["counts"]["active_decision_covered"] == 1


def test_suppressed_older_generation_cannot_override_new_admitted_generation():
    source = [
        ready("ETHFIUSDT", "SIG-OLD", "UG-OLD", 20),
        ready("ETHFIUSDT", "SIG-NEW", "UG-NEW", 1),
    ]
    event = gate("SIG-NEW", reason="", admitted=True)
    event.update({"decision_id": "SD-NEW", "decision_action": "DIRECT_ENTRY"})
    out = build_fast_admission_lifecycle(
        source, [gate("SIG-OLD"), event],
        strength("ETHFIUSDT"), evaluated_at=NOW
    )
    by_id = {x["signal_id"]: x for x in out["rows"]}
    assert by_id["SIG-OLD"]["lifecycle_state"] == EPISODE_SUPPRESSED
    assert by_id["SIG-OLD"]["gate_admitted"] is False
    assert by_id["SIG-NEW"]["lifecycle_state"] == FAST_ADMISSION_EVALUATED
    assert by_id["SIG-NEW"]["gate_admitted"] is True
    assert out["counts"]["active_coverage_denominator"] == 1
