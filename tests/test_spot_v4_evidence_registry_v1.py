from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path
import tempfile

from spot_v4_web.evidence_registry import MODEL, snapshot


NOW = datetime(2026, 9, 30, 0, 0, tzinfo=UTC)


def write_json(root: Path, rel: str, value: dict) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def authority(**extra):
    return {
        "decision_authority": "NONE",
        "automatic_promotion": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        **extra,
    }


def test_registry_uses_source_specific_readiness_and_never_promotes():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_json(
            root,
            "spot_v4_signal_dev_paper_v1/fast_admission_forward_quality.json",
            authority(
                model="SPOT_V4_FAST_ADMISSION_FORWARD_QUALITY_V1",
                evaluated_at="2026-09-29T23:59:30Z",
                evidence_sufficiency={
                    "status": "INITIAL_EVIDENCE",
                    "signal_count": 13,
                    "decisive_count": 13,
                    "minimum_decisive_for_initial_evidence": 10,
                    "quality_policy_change_supported": False,
                    "sonar_capacity_change_supported": False,
                },
                forward_outcomes={
                    "tp1_count": 9,
                    "tp1_rate_pct_decisive": 69.23,
                },
            ),
        )
        write_json(
            root,
            "spot_v4_fast_market_mover_false_negative_v1/latest.json",
            authority(
                model="SPOT_V4_FAST_MARKET_MOVER_FALSE_NEGATIVE_V1",
                evaluated_at="2026-09-29T23:59:30Z",
                summary={
                    "registered": 586,
                    "horizon_summary": {
                        "120m": {
                            "all": {"resolved": 487, "hit_4pct_rate": 11.9}
                        },
                        "360m": {
                            "all": {"resolved": 279, "hit_4pct_rate": 20.07}
                        },
                        "720m": {"all": {"resolved": 0}},
                    },
                },
            ),
        )
        write_json(
            root,
            "spot_v4_multi_horizon_outcome_dataset_v1/latest_summary.json",
            authority(
                model="SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1",
                evaluated_at="2026-09-29T23:00:00Z",
                dataset_row_count=763,
                lane_counts={"FAST": 699, "MEDIUM": 47, "SWING": 17},
            ),
        )
        write_json(
            root,
            "spot_v4_a3_2_expected_move_calibration_v1/summary.json",
            authority(
                forward_annotation_snapshot_rows=243,
                cell_count=6,
                distribution_status_counts={
                    "PRECALIBRATION_INSUFFICIENT_SUPPORT": 4
                },
                case_contract_status_counts={
                    "NO_CALIBRATED_CASE_CONTRACT": 4
                },
                a4_gate="READY_FOR_RESEARCH_INTEGRATION_WITH_FALLBACKS",
            ),
        )

        for rel, model in (
            (
                "spot_v4_sgt3_forward_origin_strategy_shadow_v1/latest.json",
                "SPOT_V4_SGT3_FORWARD_ORIGIN_STRATEGY_SHADOW_V1",
            ),
            (
                "spot_v4_r1_origin_strategy_preservation_v1/latest.json",
                "SPOT_V4_R1_ORIGIN_STRATEGY_PRESERVATION_V1",
            ),
            (
                "spot_v4_r2_exact_lineage_bridge_v1/latest.json",
                "SPOT_V4_R2_EXACT_LINEAGE_BRIDGE_V1",
            ),
            (
                "spot_v4_r3_strategy_owner_v2/latest.json",
                "SPOT_V4_R3_STRATEGY_OWNER_V2",
            ),
        ):
            write_json(
                root,
                rel,
                authority(
                    model=model,
                    observed_at="2026-09-29T23:59:00Z",
                ),
            )

        write_json(
            root,
            "spot_v4_r4_exact_forward_outcome_adjudicator_v1/latest.json",
            authority(
                model="SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1",
                observed_at="2026-09-29T23:59:00Z",
                registration_count=8,
                decisive_count=8,
                cycle_error_count=0,
            ),
        )
        write_json(
            root,
            "spot_v4_r4_1_target_depth_profile_evidence_v1/latest_summary.json",
            authority(
                model="SPOT_V4_R4_1_TARGET_DEPTH_PROFILE_EVIDENCE_V1",
                observed_at="2026-09-29T23:59:00Z",
                registration_count=8,
                cycle_error_count=0,
            ),
        )
        write_json(
            root,
            "spot_v4_r5_rebuild_forward_promotion_cohort_v1/latest_summary.json",
            authority(
                model="SPOT_V4_R5_REBUILD_FORWARD_PROMOTION_COHORT_V1",
                observed_at="2026-09-29T23:59:00Z",
                member_count=7,
                decisive_count=7,
                cycle_error_count=0,
                by_cell={
                    "FAST_PULLBACK": {
                        "registered_count": 5,
                        "promotion_gate_decisive_count": 5,
                        "gate_status": "WAIT_SAMPLE",
                        "gate_pass": False,
                        "tp1_first_rate_pct_decisive": 20.0,
                    },
                    "MEDIUM_PULLBACK": {
                        "registered_count": 2,
                        "promotion_gate_decisive_count": 2,
                        "gate_status": "WAIT_SAMPLE",
                        "gate_pass": False,
                        "tp1_first_rate_pct_decisive": 50.0,
                    },
                },
            ),
        )

        result = snapshot(root, now=NOW)
        assert result["model"] == MODEL
        assert result["decision_authority"] == "NONE"
        assert result["automatic_promotion"] is False
        assert result["market_fetch"] is False
        by_id = {row["evidence_id"]: row for row in result["items"]}

        quality = by_id["FAST_ADMISSION_FORWARD_QUALITY"]
        assert quality["review_ready"] is True
        assert quality["maturity"] == "READY_FOR_EVALUATION"
        assert quality["required_decisive"] == 10
        assert quality["promotion_ready"] is False

        six = by_id["FAST_FALSE_NEGATIVE_6H"]
        twelve = by_id["FAST_FALSE_NEGATIVE_12H"]
        assert six["mature_count"] == 279
        assert six["review_ready"] is True
        assert twelve["mature_count"] == 0
        assert twelve["review_ready"] is False
        assert twelve["maturity"] == "NO_SAMPLE"

        r5 = by_id["R5_FORWARD_PROMOTION_COHORT"]
        assert r5["decisive_count"] == 7
        assert r5["required_decisive"] == 30
        assert r5["next_action"] == "WAIT_30_DECISIVE_PER_EXACT_CELL"
        assert r5["promotion_ready"] is False


def test_registry_surfaces_fail_closed_producer_errors_as_broken():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_json(
            root,
            "spot_v4_r4_exact_forward_outcome_adjudicator_v1/latest.json",
            authority(
                model="SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1",
                observed_at="2026-09-29T23:59:00Z",
                registration_count=8,
                decisive_count=8,
                cycle_error_count=2,
            ),
        )
        result = snapshot(root, now=NOW)
        by_id = {row["evidence_id"]: row for row in result["items"]}
        r4 = by_id["R4_FORWARD_OUTCOME"]
        assert r4["technical_health"] == "BROKEN"
        assert r4["health_reason"] == "PRODUCER_REPORTED_CYCLE_ERRORS"
        assert r4["next_action"] == "REVIEW_PRODUCER_ERRORS"
        assert r4["review_ready"] is False
        assert result["counts"]["broken"] >= 1


def test_registry_exposes_consumed_plan_runtime_and_project_progress():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        write_json(
            root,
            "spot_v4_fast_consumed_plan_requalification_shadow_v1/latest.json",
            authority(
                model="SPOT_V4_FAST_CONSUMED_PLAN_REQUALIFICATION_SHADOW_V1",
                schema_version="1.1.0",
                evaluated_at="2026-09-29T23:59:30Z",
                summary={
                    "registered": 13,
                    "shadow_plan_frozen": 1,
                    "waiting_current_qualification": 5,
                    "superseded_before_requalification": 7,
                    "open": 1,
                    "tp1_first": 0,
                    "stop_first": 0,
                    "decisive": 0,
                    "tp1_first_rate": None,
                },
            ),
        )

        result = snapshot(root, now=NOW)
        by_id = {row["evidence_id"]: row for row in result["items"]}
        consumed = by_id["FAST_CONSUMED_PLAN_REQUALIFICATION"]
        assert consumed["technical_health"] == "FRESH"
        assert consumed["sample_count"] == 13
        assert consumed["decisive_count"] == 0
        assert consumed["next_action"] == "WAIT_DECISIVE_OUTCOMES"
        assert consumed["detail"]["shadow_plan_frozen"] == 1

        progress = result["project_progress"]
        assert progress["model"] == "SPOT_V4_PROJECT_PROGRESS_STATUS_V1"
        assert progress["runtime_focus"]["registered"] == 13
        assert progress["runtime_focus"]["frozen"] == 1
        assert progress["runtime_focus"]["validation_status"] == "WAIT_SAMPLE"
        assert progress["runtime_focus"]["promotion_status"] == "NOT_ELIGIBLE_YET"
        rows = {row["key"]: row for row in progress["items"]}
        assert rows["R1"]["status"] == "DONE"
        assert rows["R1_1"]["status"] == "DONE"
        assert rows["CONSUMED_PLAN_RUNTIME"]["status"] == "ACTIVE_COLLECTING"
        assert rows["CONSUMED_PLAN_VALIDATION"]["status"] == "WAIT_SAMPLE"
        assert rows["A3_2"]["status"] == "PRECALIBRATION"
        assert rows["A4"]["status"] == "PENDING"
        assert rows["FINAL_UI"]["status"] == "FINAL_UI"
