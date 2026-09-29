from datetime import UTC, datetime, timedelta
from pathlib import Path

from screener_v33.spot_v4.fast_admission_lifecycle_v1 import (
    CURRENT_EVALUABLE,
    EPISODE_SUPPRESSED,
    FAST_ADMISSION_EVALUATED,
    HISTORICAL_GENERATION_INACTIVE,
    TEMPORARY_WAIT,
    build_fast_admission_lifecycle,
)


NOW = datetime(2026, 9, 29, 7, 0, tzinfo=UTC)


def ready(symbol, signal_id, generation_id, minutes_ago):
    at = NOW - timedelta(minutes=minutes_ago)
    return {
        "symbol": symbol,
        "signal_id": signal_id,
        "generation_id": generation_id,
        "decision_at": at.isoformat(),
        "plan": {
            "lane": "FAST",
            "generation_id": generation_id,
            "decision_at": at.isoformat(),
        },
    }


def gate(
    signal_id,
    symbol,
    *,
    decision_id=None,
    action=None,
    admitted=False,
    reasons=None,
):
    return {
        "event": "FAST_STRENGTH_FIRST_GATE",
        "signal_id": signal_id,
        "symbol": symbol,
        "gate_admitted": admitted,
        "decision_id": decision_id,
        "decision_action": action,
        "reason_codes": list(reasons or []),
    }


def strength(*pairs):
    return {
        "model": "SPOT_V4_FAST_STRENGTH_INGRESS_V1",
        "evaluated_at": NOW.isoformat(),
        "rows": [
            {
                "symbol": symbol,
                "active": True,
                "episode_id": episode,
            }
            for symbol, episode in pairs
        ],
    }


def test_backlog_does_not_inflate_active_coverage_denominator():
    candidates = [
        ready("AAAUSDT", "SIG-A-OLD", "UG-A-OLD", 20),
        ready("AAAUSDT", "SIG-A-NEW", "UG-A-NEW", 2),
        ready("BBBUSDT", "SIG-B-OLD", "UG-B-OLD", 15),
    ]
    events = [
        gate("SIG-A-OLD", "AAAUSDT", reasons=["SONAR_DECISION_MISSING"]),
        gate("SIG-A-NEW", "AAAUSDT", reasons=["SONAR_DECISION_MISSING"]),
        gate("SIG-B-OLD", "BBBUSDT", reasons=["SONAR_DECISION_MISSING"]),
    ]
    out = build_fast_admission_lifecycle(
        candidates,
        events,
        strength(("AAAUSDT", "FSI-A")),
        evaluated_at=NOW,
    )
    rows = {row["signal_id"]: row for row in out["rows"]}
    assert rows["SIG-A-OLD"]["lifecycle_state"] == EPISODE_SUPPRESSED
    assert rows["SIG-A-NEW"]["lifecycle_state"] == CURRENT_EVALUABLE
    assert rows["SIG-B-OLD"]["lifecycle_state"] == HISTORICAL_GENERATION_INACTIVE
    assert out["counts"]["raw_sonar_decision_missing_rows"] == 3
    assert out["counts"]["active_coverage_denominator"] == 1
    assert out["counts"]["active_decision_missing"] == 1


def test_fresh_quality_wait_is_evaluated_coverage_not_missing():
    candidates = [ready("AAAUSDT", "SIG-A", "UG-A", 1)]
    events = [
        gate(
            "SIG-A",
            "AAAUSDT",
            decision_id="SD-A",
            action="WAIT_RETEST",
            admitted=False,
            reasons=["SONAR_ACTION_NOT_ENTRY", "SONAR_NOT_ACTIONABLE"],
        )
    ]
    out = build_fast_admission_lifecycle(
        candidates,
        events,
        strength(("AAAUSDT", "FSI-A")),
        evaluated_at=NOW,
    )
    row = out["rows"][0]
    assert row["lifecycle_state"] == TEMPORARY_WAIT
    assert row["admission_evaluated"] is True
    assert row["decision_covered"] is True
    assert out["counts"]["active_decision_covered"] == 1
    assert out["counts"]["active_decision_missing"] == 0
    assert out["active_decision_coverage_pct"] == 100.0


def test_admitted_generation_is_fast_admission_evaluated():
    candidates = [ready("AAAUSDT", "SIG-A", "UG-A", 1)]
    events = [
        gate(
            "SIG-A",
            "AAAUSDT",
            decision_id="SD-A",
            action="DIRECT_ENTRY",
            admitted=True,
            reasons=[],
        )
    ]
    out = build_fast_admission_lifecycle(
        candidates,
        events,
        strength(("AAAUSDT", "FSI-A")),
        evaluated_at=NOW,
    )
    row = out["rows"][0]
    assert row["lifecycle_state"] == FAST_ADMISSION_EVALUATED
    assert row["decision_covered"] is True


def test_runner_publishes_lifecycle_file_and_nested_active_coverage():
    root = Path(__file__).resolve().parents[1]
    text = (
        root / "scripts/spot_v4_canonical_signal_dev_paper_v1.py"
    ).read_text(encoding="utf-8")
    assert "build_fast_admission_lifecycle" in text
    assert 'state_root / "fast_admission_lifecycle.json"' in text
    assert '"active_coverage": {' in text
    assert '"fast_admission_lifecycle_state"' in text



def test_stale_strength_snapshot_is_not_active_coverage():
    candidates = [ready("AAAUSDT", "SIG-A", "UG-A", 1)]
    events = [
        gate("SIG-A", "AAAUSDT", reasons=["SONAR_DECISION_MISSING"])
    ]
    payload = strength(("AAAUSDT", "FSI-A"))
    payload["evaluated_at"] = (NOW - timedelta(seconds=121)).isoformat()
    out = build_fast_admission_lifecycle(
        candidates,
        events,
        payload,
        evaluated_at=NOW,
        max_strength_age_seconds=120,
    )
    row = out["rows"][0]
    assert row["lifecycle_state"] == EPISODE_SUPPRESSED
    assert row["active_coverage_denominator"] is False
    assert row["fast_strength_snapshot_fresh"] is False
    assert out["counts"]["active_coverage_denominator"] == 0


def test_candidate_without_fast_gate_event_is_excluded_from_lifecycle_denominator():
    candidates = [
        ready("AAAUSDT", "SIG-A", "UG-A", 1),
        ready("BBBUSDT", "SIG-B", "UG-B", 1),
    ]
    events = [
        gate("SIG-A", "AAAUSDT", reasons=["SONAR_DECISION_MISSING"])
    ]
    out = build_fast_admission_lifecycle(
        candidates,
        events,
        strength(("AAAUSDT", "FSI-A"), ("BBBUSDT", "FSI-B")),
        evaluated_at=NOW,
    )
    assert [row["signal_id"] for row in out["rows"]] == ["SIG-A"]
    assert out["counts"]["active_coverage_denominator"] == 1



def test_pending_queue_requires_fresh_fast_strength_snapshot():
    root = Path(__file__).resolve().parents[1]
    text = (
        root / "scripts/spot_v4_canonical_signal_dev_paper_v1.py"
    ).read_text(encoding="utf-8")
    assert "fast_strength_ingress_fresh = bool(" in text
    assert "and fast_strength_ingress_fresh" in text
    assert '"fast_strength_snapshot": {' in text
