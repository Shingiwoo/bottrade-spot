from datetime import datetime, timedelta, timezone

from screener_v33.spot_v4.sonar_clean_forward_cohort_v2 import (
    update_clean_forward_cohort,
)


NOW = datetime(2026, 9, 28, 14, 0, tzinfo=timezone.utc)


def micro(at, price=1.0):
    return {
        "evaluated_at": at.isoformat(),
        "rows": [{"symbol": "ONEUSDT", "price": price}],
    }


def precursor(at, state="HYPER_ARMED"):
    return {
        "evaluated_at": at.isoformat(),
        "rows": [{
            "symbol": "ONEUSDT",
            "state": state,
            "feature_families": ["STRUCTURE", "RELATIVE_STRENGTH", "RESERVOIR_FLOW", "TRIGGER_PROXIMITY"],
        }],
    }


def decision(at, decision_id="SD-1"):
    return {
        "rows": [{
            "decision_id": decision_id,
            "symbol": "ONEUSDT",
            "decision_at": at.isoformat(),
            "anchor_price": 1.0,
            "action": "WAIT_RETEST",
            "decision_lane": "REACCEL",
            "qualification_status": "WAIT_RETEST",
        }],
    }


def test_activation_does_not_backfill_existing_detector_or_decision():
    snap, state = update_clean_forward_cohort(
        precursor(NOW - timedelta(minutes=1)),
        decision(NOW - timedelta(minutes=1)),
        micro(NOW - timedelta(minutes=1)),
        evaluated_at=NOW,
        activation_git_sha="sha",
    )
    assert snap["detector"]["counts"]["registrations"] == 0
    assert snap["decision"]["counts"]["registrations"] == 0
    assert snap["historical_backfill"] is False
    assert snap["retroactive_rejected"]["detector"] == 1
    assert snap["retroactive_rejected"]["decision"] == 1
    assert state["activation_git_sha"] == "sha"


def test_first_post_activation_detector_waits_for_timestamp_valid_price():
    _, state = update_clean_forward_cohort({}, {}, micro(NOW), evaluated_at=NOW)
    detect_at = NOW + timedelta(minutes=1)
    snap, state = update_clean_forward_cohort(
        precursor(detect_at),
        {},
        micro(NOW, 1.0),
        prior_state=state,
        evaluated_at=detect_at,
    )
    row = snap["detector"]["rows"][0]
    assert row["anchor_price"] is None
    assert row["status"] == "WAIT_SOURCE_CURRENT"

    later = NOW + timedelta(minutes=2)
    snap2, _ = update_clean_forward_cohort(
        precursor(later),
        {},
        micro(later, 1.05),
        prior_state=state,
        evaluated_at=later,
    )
    row2 = snap2["detector"]["rows"][0]
    assert row2["anchor_price"] == 1.05
    assert row2["anchor_price_observed_at"] >= row2["event_at"]
    assert row2["observation_count"] == 1


def test_decision_cohort_is_separate_and_forward_only():
    _, state = update_clean_forward_cohort({}, {}, micro(NOW), evaluated_at=NOW)
    t1 = NOW + timedelta(minutes=1)
    snap, state = update_clean_forward_cohort(
        {},
        decision(t1),
        micro(t1, 1.0),
        prior_state=state,
        evaluated_at=t1,
    )
    assert snap["detector"]["counts"]["registrations"] == 0
    assert snap["decision"]["counts"]["registrations"] == 1
    assert snap["decision"]["rows"][0]["anchor_price_source"] == "DECISION_POINT_IN_TIME"

    t2 = NOW + timedelta(minutes=31)
    snap2, _ = update_clean_forward_cohort(
        {},
        decision(t1),
        micro(t2, 1.10),
        prior_state=state,
        evaluated_at=t2,
    )
    row = snap2["decision"]["rows"][0]
    assert row["first_3pct_at"]
    assert row["first_5pct_at"]
    assert row["first_8pct_at"]
    assert row["first_10pct_at"]
    assert "30m" in row["milestones"]


def test_payload_outcomes_cannot_feed_selection():
    _, state = update_clean_forward_cohort({}, {}, micro(NOW), evaluated_at=NOW)
    t1 = NOW + timedelta(minutes=1)
    d = decision(t1)
    d["rows"][0]["outcome_plus10"] = True
    d["rows"][0]["max_return_pct"] = 999.0
    snap, _ = update_clean_forward_cohort(
        {},
        d,
        micro(t1, 1.0),
        prior_state=state,
        evaluated_at=t1,
    )
    assert snap["outcome_feedback_to_selection"] is False
    row = snap["decision"]["rows"][0]
    assert row["max_return_pct"] == 0.0
    assert "outcome_plus10" not in row


def test_existing_paper_scheduler_owns_clean_cohort_as_fail_open_sidecar():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    text = (root / "scripts/spot_v4_canonical_signal_dev_paper_v1.py").read_text(encoding="utf-8")
    assert "def _run_sonar_clean_forward_cohort_v2_sidecar" in text
    assert "SONAR_CLEAN_FORWARD_COHORT_V2_SIDECAR=" in text
    section = text.split("def _run_sonar_clean_forward_cohort_v2_sidecar", 1)[1].split("def main()", 1)[0]
    assert '"status": "FAIL_OPEN"' in section
    assert '"decision_authority": "NONE"' in section
    assert '"execution_effect": "NONE"' in section
    assert "spot_v4_sonar_clean_forward_cohort_v2.py" in section
