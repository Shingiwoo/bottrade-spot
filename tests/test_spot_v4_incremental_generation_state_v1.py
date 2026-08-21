from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from screener_v33.spot_v4 import generation_rearm_v2
from screener_v33.spot_v4 import incremental_generation_state as state

BASE_AT = datetime(2026, 8, 21, 6, 0, tzinfo=UTC)


def identity(**overrides):
    values = {
        "symbol": "TUTUSDT",
        "lineage_id": "LINEAGE-1",
        "scan_anchor_at": BASE_AT,
        "cutover_at": BASE_AT - timedelta(hours=1),
        "previous_terminal_at": None,
    }
    values.update(overrides)
    return state.make_identity(**values)


def baseline():
    return {
        "generation_id": "BASE",
        "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
        "blocked_at": BASE_AT.isoformat(),
        "blockers": [],
    }


def blocked_prior(generation_id: str, minute: int):
    stamp = BASE_AT + timedelta(minutes=minute)
    return {
        "generation_id": generation_id,
        "state": "V4_BLOCKED_CURRENT_GENERATION",
        "observed_at": stamp.isoformat(),
        "blockers": ["CONTINUATION_ACCEPTANCE_REQUIRED"],
    }


def projection(generation_id: str, minute: int, *, ready: bool = False):
    stamp = (BASE_AT + timedelta(minutes=minute)).isoformat()
    stage = {
        "symbol": "TUTUSDT",
        "state": "V4_SHADOW_READY" if ready else "V4_BLOCKED_CURRENT_GENERATION",
        "generation_id": generation_id,
        "trigger_at": stamp,
        "blockers": [] if ready else ["CONTINUATION_ACCEPTANCE_REQUIRED"],
    }
    return {
        "latest_stage": stage,
        "latest_feed": (
            {
                "symbol": "TUTUSDT",
                "generation_id": generation_id,
                "trigger_at": stamp,
            }
            if ready
            else None
        ),
        "prior_after": blocked_prior(generation_id, minute),
        "strategy_ready": ready,
        "qualified": ready,
        "rearm_state": "V4_READY_CANDIDATE_SHADOW" if ready else "V4_BLOCKED_CURRENT_GENERATION",
        "accepted_at": stamp,
        "generation_id": generation_id,
        "plan_snapshot_id": f"PLAN-{generation_id}",
    }


def checkpoint(*, pending: str | None = None, ready: bool = False):
    terminal = projection("G2", 10, ready=ready)
    return state.build_checkpoint(
        identity=identity(),
        finalized_generation_ids=["G1", "G2"],
        prior_after=blocked_prior("G2", 10),
        latest_stage=terminal["latest_stage"],
        terminal_projection=terminal,
        pending_tail_generation_id=pending,
        observed_at=BASE_AT + timedelta(minutes=15),
    )


def test_schema_bumped_for_terminal_projection_contract():
    assert state.SCHEMA_VERSION == "1.1.0"


def test_missing_checkpoint_fails_closed_to_full_replay():
    plan = state.plan_incremental_replay(
        checkpoint=None,
        identity=identity(),
        detection_ids=["G1", "G2", "G3"],
        baseline_prior=baseline(),
    )
    assert plan.mode == state.FULL_REPLAY
    assert plan.fallback_reason == "CHECKPOINT_MISSING"
    assert plan.start_index == 0
    assert plan.terminal_projection is None


def test_valid_checkpoint_skips_only_finalized_prefix_and_restores_terminal_projection():
    cp = checkpoint(ready=True)
    plan = state.plan_incremental_replay(
        checkpoint=cp,
        identity=identity(),
        detection_ids=["G1", "G2", "G3", "G4"],
        baseline_prior=baseline(),
    )
    assert plan.mode == state.INCREMENTAL_REPLAY
    assert plan.start_index == 2
    assert plan.finalized_generation_skipped == 2
    assert plan.pending_generation_rechecked == 0
    assert plan.new_generation_count == 2
    assert plan.prior == state.canonical_prior(blocked_prior("G2", 10))
    assert plan.latest_stage["generation_id"] == "G2"
    assert plan.terminal_projection["qualified"] is True
    assert plan.terminal_projection["latest_feed"]["generation_id"] == "G2"


def test_unresolved_tail_is_rechecked_before_new_generation():
    cp = checkpoint(pending="G3")
    plan = state.plan_incremental_replay(
        checkpoint=cp,
        identity=identity(),
        detection_ids=["G1", "G2", "G3", "G4"],
        baseline_prior=baseline(),
    )
    assert plan.mode == state.INCREMENTAL_REPLAY
    assert plan.start_index == 2
    assert plan.finalized_generation_skipped == 2
    assert plan.pending_generation_rechecked == 1
    assert plan.new_generation_count == 1


def test_pending_tail_mismatch_falls_back_to_full_replay():
    plan = state.plan_incremental_replay(
        checkpoint=checkpoint(pending="G3"),
        identity=identity(),
        detection_ids=["G1", "G2", "CHANGED", "G4"],
        baseline_prior=baseline(),
    )
    assert plan.mode == state.FULL_REPLAY
    assert plan.fallback_reason == "PENDING_TAIL_MISMATCH"


def test_historical_detection_prefix_drift_falls_back_to_full_replay():
    plan = state.plan_incremental_replay(
        checkpoint=checkpoint(),
        identity=identity(),
        detection_ids=["G1", "REVISED-G2", "G3"],
        baseline_prior=baseline(),
    )
    assert plan.mode == state.FULL_REPLAY
    assert plan.fallback_reason == "DETECTION_PREFIX_MISMATCH"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("symbol", "OTHERUSDT"),
        ("lineage_id", "LINEAGE-2"),
        ("scan_anchor_at", BASE_AT + timedelta(minutes=5)),
        ("cutover_at", BASE_AT - timedelta(hours=2)),
        ("previous_terminal_at", BASE_AT + timedelta(minutes=20)),
        ("strategy_version", "4.0.0-rc2-paper"),
        ("detector_contract", "DIFFERENT_DETECTOR"),
    ],
)
def test_identity_drift_fails_closed(field, value):
    plan = state.plan_incremental_replay(
        checkpoint=checkpoint(),
        identity=identity(**{field: value}),
        detection_ids=["G1", "G2", "G3"],
        baseline_prior=baseline(),
    )
    assert plan.mode == state.FULL_REPLAY
    assert plan.fallback_reason == "CHECKPOINT_IDENTITY_MISMATCH"


def test_corrupt_checkpoint_digest_falls_back_to_full_replay():
    cp = deepcopy(checkpoint())
    cp["terminal_projection"]["qualified"] = True
    plan = state.plan_incremental_replay(
        checkpoint=cp,
        identity=identity(),
        detection_ids=["G1", "G2", "G3"],
        baseline_prior=baseline(),
    )
    assert plan.mode == state.FULL_REPLAY
    assert plan.fallback_reason == "CHECKPOINT_DIGEST_MISMATCH"


def test_finalized_prefix_requires_terminal_projection():
    with pytest.raises(ValueError, match="TERMINAL_PROJECTION_REQUIRED"):
        state.build_checkpoint(
            identity=identity(),
            finalized_generation_ids=["G1"],
            prior_after=blocked_prior("G1", 5),
            latest_stage={"generation_id": "G1"},
            observed_at=BASE_AT + timedelta(minutes=6),
        )


def test_checkpoint_from_records_keeps_pending_tail_prior_and_last_finalized_projection():
    prior1 = blocked_prior("G1", 5)
    prior2 = blocked_prior("G2", 10)
    pending_wait = {
        "generation_id": "G3",
        "state": "WAIT_ACCEPTANCE",
        "observed_at": (BASE_AT + timedelta(minutes=15)).isoformat(),
        "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
    }
    records = [
        {
            "generation_id": "G1",
            "prior_before": baseline(),
            "prior_after": prior1,
            "latest_stage": projection("G1", 5)["latest_stage"],
            "result_after": projection("G1", 5),
            "finalizable": True,
        },
        {
            "generation_id": "G2",
            "prior_before": prior1,
            "prior_after": prior2,
            "latest_stage": projection("G2", 10)["latest_stage"],
            "result_after": projection("G2", 10),
            "finalizable": True,
        },
        {
            "generation_id": "G3",
            "prior_before": prior2,
            "prior_after": pending_wait,
            "latest_stage": {"state": "V4_WATCH", "generation_id": "G3"},
            "result_after": {
                **projection("G3", 15),
                "accepted_at": None,
                "plan_snapshot_id": None,
            },
            "finalizable": False,
        },
    ]
    cp = state.checkpoint_from_records(
        identity=identity(),
        records=records,
        baseline_prior=baseline(),
        observed_at=BASE_AT + timedelta(minutes=20),
    )
    assert cp["finalized_generation_ids"] == ["G1", "G2"]
    assert cp["pending_tail_generation_id"] == "G3"
    assert cp["prior_after"] == state.canonical_prior(prior2)
    assert cp["prior_after"] != state.canonical_prior(pending_wait)
    assert cp["terminal_projection"] == state.parity_projection(projection("G2", 10))


def test_finalized_record_requires_result_after():
    records = [
        {
            "generation_id": "G1",
            "prior_before": baseline(),
            "prior_after": blocked_prior("G1", 5),
            "latest_stage": {"generation_id": "G1"},
            "finalizable": True,
        }
    ]
    with pytest.raises(ValueError, match="FINALIZED_RESULT_AFTER_REQUIRED"):
        state.checkpoint_from_records(
            identity=identity(),
            records=records,
            baseline_prior=baseline(),
            observed_at=BASE_AT + timedelta(minutes=10),
        )


def test_non_finalizable_generation_must_be_tail():
    records = [
        {
            "generation_id": "G1",
            "prior_before": baseline(),
            "prior_after": blocked_prior("G1", 5),
            "finalizable": False,
        },
        {
            "generation_id": "G2",
            "prior_before": blocked_prior("G1", 5),
            "prior_after": blocked_prior("G2", 10),
            "result_after": projection("G2", 10),
            "finalizable": True,
        },
    ]
    with pytest.raises(ValueError, match="NON_FINALIZABLE_GENERATION_MUST_BE_TAIL"):
        state.checkpoint_from_records(
            identity=identity(),
            records=records,
            baseline_prior=baseline(),
            observed_at=BASE_AT + timedelta(minutes=20),
        )


def test_detection_fingerprint_is_stable_and_geometry_sensitive():
    generation = {
        "trigger_at": BASE_AT + timedelta(minutes=5),
        "breakout_level": 1.25,
        "higher_low": {"price": 1.20},
    }
    first = state.detection_fingerprint(lineage_id="L1", generation=generation)
    second = state.detection_fingerprint(lineage_id="L1", generation=deepcopy(generation))
    changed = deepcopy(generation)
    changed["breakout_level"] = 1.26
    third = state.detection_fingerprint(lineage_id="L1", generation=changed)
    assert first == second
    assert first != third


def test_canonical_prior_preserves_generation_rearm_decision_semantics():
    prior = {
        **blocked_prior("G1", 5),
        "irrelevant_debug_field": {"large": "payload"},
    }
    current_at = BASE_AT + timedelta(minutes=10)
    current = {
        "generation_id": "G2",
        "trigger_at": current_at.isoformat(),
        "observed_at": current_at.isoformat(),
        "fresh_structure": True,
        "fresh_base": True,
        "ema13_hold_5m": 4,
        "ema13_hold_15m": 0,
        "opposing_volume_contracting": True,
        "volume_acceleration": True,
        "room_recomputed": True,
        "room_valid": True,
        "room_pct": 5.0,
        "room_generation_id": "G2",
        "room_evidence_at": current_at.isoformat(),
        "trigger_valid": True,
        "risk_valid": True,
        "support_mature": True,
        "smc_direction_pass": True,
        "market_guard_pass": True,
        "market_freshness_pass": True,
    }
    full = generation_rearm_v2.evaluate_fresh_generation_rearm(prior, current).as_dict()
    resumed = generation_rearm_v2.evaluate_fresh_generation_rearm(
        state.canonical_prior(prior),
        current,
    ).as_dict()
    assert resumed == full


def test_parity_contract_is_exact_and_reports_field_mismatch():
    result = projection("G2", 10)
    good = state.compare_parity(result, deepcopy(result))
    assert good["parity"] is True
    assert good["mismatch_count"] == 0
    assert good["full_digest"] == good["incremental_digest"]

    changed = deepcopy(result)
    changed["latest_stage"]["state"] = "V4_WATCH"
    bad = state.compare_parity(result, changed)
    assert bad["parity"] is False
    assert bad["mismatch_count"] == 1
    assert "latest_stage" in bad["mismatches"]


def test_status_contract_is_research_only_and_policy_neutral():
    status = state.status_payload()
    assert status["execution_effect"] == "RESEARCH_SHADOW_ONLY"
    assert status["live_owner"] is False
    assert status["full_replay_source_of_truth"] is True
    assert status["terminal_projection_persisted"] is True
    for key in (
        "strategy_qualification_changed",
        "risk_policy_changed",
        "room_policy_changed",
        "smc_policy_changed",
        "anti_chase_policy_changed",
        "freshness_policy_changed",
        "scheduler_policy_changed",
    ):
        assert status[key] is False
