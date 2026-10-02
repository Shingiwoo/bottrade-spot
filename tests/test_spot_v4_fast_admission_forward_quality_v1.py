from datetime import UTC, datetime
from pathlib import Path

from screener_v33.spot_v4.fast_admission_forward_quality_v1 import (
    CAUSAL_FILL_BOUNDARY_ACCEPTANCE_AT,
    build_forward_quality_snapshot,
)


NOW = datetime(2026, 9, 29, 8, 10, tzinfo=UTC)


def lifecycle():
    return {
        "model": "SPOT_V4_FAST_ADMISSION_LIFECYCLE_V1",
        "schema_version": "1.0.0",
        "counts": {
            "active_coverage_denominator": 6,
            "active_decision_covered": 5,
            "active_decision_missing": 1,
            "raw_sonar_decision_missing_rows": 190,
            "states": {
                "CURRENT_EVALUABLE": 1,
                "TEMPORARY_WAIT": 5,
            },
        },
        "active_decision_coverage_pct": 83.33,
    }


def queue():
    return {
        "counts": {"pending_symbols": 1},
        "rows": [{"symbol": "AAAUSDT"}],
    }


def qualification():
    return {
        "evaluated_at": "2026-09-29T08:09:50Z",
        "fetch_telemetry": {
            "selected_count": 6,
            "pending_decision_selected_count": 1,
            "pending_decision_selected_symbols": ["AAAUSDT"],
            "max_symbols_per_cycle": 6,
        },
    }


def signal(
    symbol,
    admitted_at,
    *,
    execution_eligible_at=None,
    tp1=False,
    invalid=False,
    pre_failure=False,
    fill=True,
    mfe=1.0,
    mae=-0.5,
):
    return {
        "signal_id": "BSP-" + symbol,
        "symbol": symbol,
        "admitted_at": admitted_at,
        "execution_eligible_at": execution_eligible_at or admitted_at,
        "fast_strength_first": {
            "decision_id": "SD-" + symbol,
            "decision_action": "DIRECT_ENTRY",
            "fast_strength_episode_id": "FSI-" + symbol,
        },
        "fill_at": admitted_at if fill else None,
        "first_hit_at": {"TP1": admitted_at if tp1 else None},
        "highest_tp_hit": 1 if tp1 else 0,
        "invalid_at": admitted_at if invalid else None,
        "pre_tp1_failure_exit_at": admitted_at if pre_failure else None,
        "mfe_pct": mfe,
        "mae_pct": mae,
        "state": "INVALID" if invalid else "READY",
    }


def test_pre_boundary_crv_nmr_style_records_are_excluded():
    signals = [
        signal("CRVUSDT", "2026-09-29T03:21:49Z", tp1=True),
        signal("NMRUSDT", "2026-09-28T11:02:48Z", tp1=True),
    ]
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue=queue(),
        qualification_payload=qualification(),
        signals=signals,
    )
    assert out["cohort_cutoff"] == CAUSAL_FILL_BOUNDARY_ACCEPTANCE_AT
    assert out["forward_outcomes"]["signal_count"] == 0
    assert out["forward_outcomes"]["tp1_rate_pct_decisive"] is None


def test_post_boundary_outcomes_are_counted_without_feedback_to_selection():
    signals = [
        signal("AAAUSDT", "2026-09-29T05:00:00Z", tp1=True, mfe=6.0, mae=-0.2),
        signal("BBBUSDT", "2026-09-29T05:10:00Z", invalid=True, mfe=1.0, mae=-3.0),
        signal("CCCUSDT", "2026-09-29T05:20:00Z", pre_failure=True, mfe=0.2, mae=-0.8),
        signal("DDDUSDT", "2026-09-29T05:30:00Z", fill=True, mfe=2.0, mae=-0.3),
    ]
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue=queue(),
        qualification_payload=qualification(),
        signals=signals,
    )
    fwd = out["forward_outcomes"]
    assert fwd["signal_count"] == 4
    assert fwd["decisive_count"] == 3
    assert fwd["tp1_count"] == 1
    assert fwd["invalid_count"] == 1
    assert fwd["pre_tp1_failure_count"] == 1
    assert fwd["filled_open_count"] == 1
    assert fwd["tp1_rate_pct_decisive"] == 33.33
    assert fwd["mfe_pct"]["median"] == 1.5
    assert out["cohort_policy"]["outcome_feedback_to_selection"] is False


def test_execution_eligible_before_admission_fails_closed_from_cohort():
    row = signal(
        "AAAUSDT",
        "2026-09-29T05:00:00Z",
        execution_eligible_at="2026-09-29T04:59:00Z",
        tp1=True,
    )
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue=queue(),
        qualification_payload=qualification(),
        signals=[row],
    )
    assert out["forward_outcomes"]["signal_count"] == 0


def test_active_coverage_and_scheduler_are_carried_without_mutation():
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue=queue(),
        qualification_payload=qualification(),
        signals=[],
    )
    assert out["active_coverage"]["denominator"] == 6
    assert out["active_coverage"]["covered"] == 5
    assert out["active_coverage"]["missing"] == 1
    assert out["scheduler"]["selected_count"] == 6
    assert out["scheduler"]["pending_selected_count"] == 1
    assert out["sonar_capacity_change"] is False
    assert out["admission_authority_change"] is False
    assert out["live_order_change"] is False


def test_runner_publishes_latest_and_compact_journal_fail_open():
    root = Path(__file__).resolve().parents[1]
    text = (
        root / "scripts/spot_v4_canonical_signal_dev_paper_v1.py"
    ).read_text(encoding="utf-8")
    assert "build_forward_quality_snapshot" in text
    assert 'fast_admission_forward_quality.json"' in text
    assert 'fast_admission_forward_quality.jsonl"' in text
    assert '"status": "FAIL_OPEN"' in text
    assert '"outcome_feedback_to_selection": False' in text



def test_empty_forward_cohort_is_explicitly_no_sample():
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue={
            **queue(),
            "evaluated_at": "2026-09-29T08:10:00Z",
        },
        qualification_payload=qualification(),
        signals=[],
    )
    evidence = out["evidence_sufficiency"]
    assert evidence["status"] == "NO_FORWARD_SAMPLE"
    assert evidence["quality_policy_change_supported"] is False
    assert evidence["sonar_capacity_change_supported"] is False


def test_small_decisive_sample_is_wait_sample_not_quality_verdict():
    signals = [
        signal("AAAUSDT", "2026-09-29T05:00:00Z", tp1=True),
        signal("BBBUSDT", "2026-09-29T05:10:00Z", invalid=True),
    ]
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue=queue(),
        qualification_payload=qualification(),
        signals=signals,
    )
    evidence = out["evidence_sufficiency"]
    assert evidence["status"] == "WAIT_SAMPLE"
    assert evidence["decisive_count"] == 2
    assert evidence["minimum_decisive_for_initial_evidence"] == 10


def test_scheduler_marks_previous_qualification_snapshot_as_lagged():
    current_queue = queue()
    current_queue["evaluated_at"] = "2026-09-29T08:10:00Z"
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue=current_queue,
        qualification_payload=qualification(),
        signals=[],
    )
    scheduler = out["scheduler"]
    assert (
        scheduler["qualification_relation_to_current_queue"]
        == "PREVIOUS_QUALIFICATION_SNAPSHOT"
    )
    assert scheduler["pending_selected_applies_to_current_queue"] is False
    assert (
        scheduler["pipeline_contract"]
        == "PAPER_WRITES_CURRENT_QUEUE_THEN_DOWNSTREAM_QUALIFICATION_REFRESHES"
    )



def test_missing_qualification_snapshot_does_not_claim_current_queue_selection():
    current_queue = queue()
    current_queue["evaluated_at"] = "2026-09-29T08:10:00Z"
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue=current_queue,
        qualification_payload={},
        signals=[],
    )
    scheduler = out["scheduler"]
    assert (
        scheduler["qualification_relation_to_current_queue"]
        == "QUALIFICATION_SNAPSHOT_MISSING"
    )
    assert scheduler["pending_selected_applies_to_current_queue"] is False


def test_actual_fill_capture_is_separate_from_immutable_plan_tp1_touch():
    row = signal(
        "CAPTUREUSDT",
        "2026-09-29T05:00:00Z",
        tp1=True,
        mfe=6.0,
        mae=-1.0,
    )
    row.update({
        "entry_reference": 100.0,
        "fill_price": 103.0,
        "invalid_below": 97.0,
        "targets": [{"price": 104.0}],
        "fill_at": "2026-09-29T05:01:00Z",
        "first_hit_at": {"TP1": "2026-09-29T05:10:00Z"},
    })
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue=queue(),
        qualification_payload=qualification(),
        signals=[row],
    )
    capture = out["rows"][0]
    assert capture["planned_entry"] == 100.0
    assert capture["actual_fill"] == 103.0
    assert capture["fill_vs_planned_entry_pct"] == 3.0
    assert round(capture["tp1_remaining_from_actual_fill_pct"], 6) == round(
        (104.0 / 103.0 - 1.0) * 100.0, 6
    )
    assert capture["minimum_capture_floor_met_at_fill"] is False
    assert capture["plan_geometry_consumed_at_fill"] is False
    assert capture["post_fill_tp1_hit"] is True
    summary = out["actual_fill_capture"]
    assert summary["rows_with_actual_fill_geometry"] == 1
    assert summary["minimum_capture_floor_met_count"] == 0
    assert summary["reported_tp1_with_capture_floor_met_count"] == 0
    assert summary["changes_admission"] is False
    assert summary["changes_paper_management"] is False


def test_consumed_geometry_at_fill_is_explicit_not_reclassified():
    row = signal(
        "CONSUMEDUSDT",
        "2026-09-29T05:00:00Z",
        tp1=True,
    )
    row.update({
        "entry_reference": 100.0,
        "fill_price": 105.0,
        "invalid_below": 97.0,
        "targets": [{"price": 104.0}],
        "fill_at": "2026-09-29T05:01:00Z",
        "first_hit_at": {"TP1": "2026-09-29T05:02:00Z"},
    })
    out = build_forward_quality_snapshot(
        evaluated_at=NOW,
        fast_admission_lifecycle=lifecycle(),
        pending_queue=queue(),
        qualification_payload=qualification(),
        signals=[row],
    )
    assert out["forward_outcomes"]["tp1_count"] == 1
    assert out["rows"][0]["plan_geometry_consumed_at_fill"] is True
    assert out["rows"][0]["minimum_capture_floor_met_at_fill"] is False
