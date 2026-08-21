from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from screener_v33.spot_v4 import incremental_generation_owner as owner
from screener_v33.spot_v4 import incremental_generation_replay as replay
from screener_v33.spot_v4 import incremental_generation_state as state

BASE = datetime(2026, 8, 21, 10, 0, tzinfo=UTC)


def _identity() -> dict:
    return state.make_identity(
        symbol="TUTUSDT",
        lineage_id="L-TUT",
        scan_anchor_at=BASE - timedelta(hours=2),
        cutover_at=BASE - timedelta(days=1),
        previous_terminal_at=None,
    )


def _prior(generation_id: str = "G0", state_name: str = "BLOCKED_BASELINE_FOR_FRESH_GENERATION") -> dict:
    return {
        "generation_id": generation_id,
        "state": state_name,
        "observed_at": (BASE - timedelta(minutes=30)).isoformat(),
        "blockers": [],
    }


def _blocked_result(generation_id: str = "G0") -> dict:
    prior = _prior(generation_id, "V4_BLOCKED_CURRENT_GENERATION")
    stage = {
        "symbol": "TUTUSDT",
        "state": "V4_BLOCKED_CURRENT_GENERATION",
        "generation_id": generation_id,
        "trigger_at": (BASE - timedelta(minutes=30)).isoformat(),
        "blockers": ["X"],
    }
    return replay.result_projection(
        latest_stage=stage,
        latest_feed=None,
        prior_after=prior,
        strategy_ready=False,
        qualified=False,
        rearm_state="V4_BLOCKED_CURRENT_GENERATION",
        accepted_at=BASE - timedelta(minutes=30),
        generation_id=generation_id,
        plan_snapshot_id="P0",
    )


def _qualified_seed(accepted_at: datetime) -> dict:
    prior = {
        "generation_id": "GREADY",
        "state": "V4_READY_CANDIDATE_SHADOW",
        "observed_at": accepted_at.isoformat(),
        "blockers": [],
    }
    feed = {
        "symbol": "TUTUSDT",
        "generation_id": "GREADY",
        "entry_reference": 1.0,
        "invalid_below": 0.95,
        "tp1": 1.05,
    }
    stage = {
        "symbol": "TUTUSDT",
        "state": "V4_SHADOW_READY",
        "generation_id": "GREADY",
        "trigger_at": accepted_at.isoformat(),
        "blockers": [],
        "entry_reference": 1.0,
        "invalid_below": 0.95,
        "tp1": 1.05,
    }
    return replay.result_projection(
        latest_stage=stage,
        latest_feed=feed,
        prior_after=prior,
        strategy_ready=True,
        qualified=True,
        rearm_state="V4_READY_CANDIDATE_SHADOW",
        accepted_at=accepted_at,
        generation_id="GREADY",
        plan_snapshot_id="PREADY",
    )


class FreshnessLive:
    @staticmethod
    def candidate_is_fresh(candidate_at, now, max_age_minutes):
        stamp = replay.ts(candidate_at)
        assert stamp is not None
        age = (now - stamp).total_seconds() / 60.0
        return -1.0 <= age <= max_age_minutes


def test_status_is_candidate_only_and_policy_neutral():
    status = owner.status_payload()
    assert status["model"] == owner.MODEL
    assert status["execution_effect"] == "PAPER_OWNER_CANDIDATE_NOT_INSTALLED"
    assert status["live_owner"] is False
    assert status["production_installed"] is False
    assert status["full_replay_fallback_required"] is True
    for key in (
        "strategy_qualification_changed",
        "risk_policy_changed",
        "room_policy_changed",
        "smc_policy_changed",
        "anti_chase_policy_changed",
        "freshness_policy_changed",
        "scheduler_policy_changed",
        "max_symbols_changed",
        "telegram_changed",
        "live_order_changed",
    ):
        assert status[key] is False


def test_phase_c_acceptance_matches_minimum_and_strong_contract():
    assert owner.phase_c_acceptance(
        evidence_cycles=3,
        parity_comparisons=139,
        parity_passes=139,
        parity_mismatches=0,
        observer_errors=0,
        finalized_skipped=2291,
    ) == "MINIMUM_PASS"
    assert owner.phase_c_acceptance(
        evidence_cycles=5,
        parity_comparisons=220,
        parity_passes=220,
        parity_mismatches=0,
        observer_errors=0,
        finalized_skipped=3000,
    ) == "STRONG_PASS"
    assert owner.phase_c_acceptance(
        evidence_cycles=5,
        parity_comparisons=220,
        parity_passes=219,
        parity_mismatches=1,
        observer_errors=0,
        finalized_skipped=3000,
    ) == "BLOCKED_PARITY_MISMATCH"


def test_qualified_terminal_seed_short_circuits_only_while_fresh():
    fresh_seed = _qualified_seed(BASE - timedelta(minutes=5))
    normalized, short, expired = replay.normalize_terminal_seed(
        live=FreshnessLive(),
        symbol="TUTUSDT",
        result_seed=fresh_seed,
        observed_at=BASE,
        max_candidate_age_minutes=12.0,
    )
    assert short is True
    assert expired is False
    assert normalized["latest_stage"]["state"] == "V4_SHADOW_READY"
    assert normalized["latest_feed"]["generation_id"] == "GREADY"

    stale_seed = _qualified_seed(BASE - timedelta(minutes=20))
    normalized, short, expired = replay.normalize_terminal_seed(
        live=FreshnessLive(),
        symbol="TUTUSDT",
        result_seed=stale_seed,
        observed_at=BASE,
        max_candidate_age_minutes=12.0,
    )
    assert short is False
    assert expired is True
    assert normalized["latest_stage"]["state"] == "V4_READY_STALE_NOT_FROZEN"
    assert normalized["latest_stage"]["blockers"] == ["FORWARD_FREEZE_FRESHNESS_EXCEEDED"]
    assert normalized["latest_feed"] is None
    assert normalized["qualified"] is True


def test_advance_checkpoint_finalizes_old_pending_and_keeps_new_tail_pending():
    identity = _identity()
    terminal_a = _blocked_result("GA")
    checkpoint = state.build_checkpoint(
        identity=identity,
        finalized_generation_ids=["IG-A"],
        prior_after=terminal_a["prior_after"],
        latest_stage=terminal_a["latest_stage"],
        terminal_projection=terminal_a,
        pending_tail_generation_id="IG-B",
        observed_at=BASE - timedelta(minutes=5),
    )

    prior_b = {
        "generation_id": "GB",
        "state": "V4_BLOCKED_CURRENT_GENERATION",
        "observed_at": (BASE - timedelta(minutes=4)).isoformat(),
        "blockers": ["B"],
    }
    result_b = replay.result_projection(
        latest_stage={
            "symbol": "TUTUSDT",
            "state": "V4_BLOCKED_CURRENT_GENERATION",
            "generation_id": "GB",
            "trigger_at": (BASE - timedelta(minutes=4)).isoformat(),
            "blockers": ["B"],
        },
        latest_feed=None,
        prior_after=prior_b,
        strategy_ready=False,
        qualified=False,
        rearm_state="V4_BLOCKED_CURRENT_GENERATION",
        accepted_at=BASE - timedelta(minutes=4),
        generation_id="GB",
        plan_snapshot_id="PB",
    )
    prior_before_c = dict(prior_b)
    outcome = replay.ReplayOutcome(
        result=result_b,
        records=[
            {
                "generation_id": "IG-B",
                "prior_before": terminal_a["prior_after"],
                "prior_after": prior_b,
                "latest_stage": result_b["latest_stage"],
                "result_after": result_b,
                "finalizable": True,
            },
            {
                "generation_id": "IG-C",
                "prior_before": prior_before_c,
                "prior_after": {
                    "generation_id": "GC",
                    "state": "WAIT_ACCEPTANCE",
                    "observed_at": BASE.isoformat(),
                    "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
                },
                "latest_stage": {
                    "symbol": "TUTUSDT",
                    "state": "V4_WATCH",
                    "generation_id": "GC",
                    "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
                },
                "result_after": {},
                "finalizable": False,
            },
        ],
        counters={},
    )

    advanced = replay.advance_checkpoint(
        checkpoint=checkpoint,
        identity=identity,
        outcome=outcome,
        observed_at=BASE,
    )
    valid, reason = state.validate_checkpoint(advanced, identity)
    assert valid is True, reason
    assert advanced["finalized_generation_ids"] == ["IG-A", "IG-B"]
    assert advanced["pending_tail_generation_id"] == "IG-C"
    assert advanced["prior_after"] == state.canonical_prior(prior_before_c)
    assert advanced["terminal_projection"] == state.parity_projection(result_b)


def test_missing_checkpoint_routes_to_full_replay_and_builds_checkpoint(tmp_path: Path):
    identity = _identity()
    baseline = _prior()
    calls = []
    full_result = _blocked_result("GFULL")

    def full_replay():
        calls.append(True)
        return {"result": full_result, "records": [], "counters": {"evaluated_generation_count": 7}}

    result = owner.execute_symbol(
        live=SimpleNamespace(),
        target_root=tmp_path,
        observed_at=BASE,
        cutover=BASE - timedelta(days=1),
        max_candidate_age_minutes=12.0,
        acceptance_window_minutes=180,
        horizon_hours=168.0,
        client=None,
        config={},
        symbol="TUTUSDT",
        observation={},
        lineage_id="L-TUT",
        detections=[],
        frames={},
        identity=identity,
        baseline_prior=baseline,
        checkpoint=None,
        full_replay=full_replay,
    )
    assert calls == [True]
    assert result.mode == "FULL_REPLAY_FALLBACK"
    assert result.fallback_reason == "CHECKPOINT_MISSING"
    valid, reason = state.validate_checkpoint(result.checkpoint, identity)
    assert valid is True, reason


def test_fresh_qualified_checkpoint_is_incremental_terminal_without_full_replay(tmp_path: Path):
    identity = _identity()
    accepted_at = BASE - timedelta(minutes=5)
    detection = {
        "trigger_at": accepted_at.isoformat(),
        "breakout_level": 1.0,
        "higher_low": {"price": 0.98},
        "event": "STRUCTURE_TRIGGER",
    }
    detection_id = state.detection_fingerprint(lineage_id="L-TUT", generation=detection)
    seed = _qualified_seed(accepted_at)
    checkpoint = state.build_checkpoint(
        identity=identity,
        finalized_generation_ids=[detection_id],
        prior_after=seed["prior_after"],
        latest_stage=seed["latest_stage"],
        terminal_projection=seed,
        observed_at=BASE - timedelta(minutes=1),
    )

    def forbidden_full_replay():
        raise AssertionError("full replay must not run for valid fresh terminal checkpoint")

    result = owner.execute_symbol(
        live=FreshnessLive(),
        target_root=tmp_path,
        observed_at=BASE,
        cutover=BASE - timedelta(days=1),
        max_candidate_age_minutes=12.0,
        acceptance_window_minutes=180,
        horizon_hours=168.0,
        client=None,
        config={},
        symbol="TUTUSDT",
        observation={},
        lineage_id="L-TUT",
        detections=[detection],
        frames={},
        identity=identity,
        baseline_prior=_prior(),
        checkpoint=checkpoint,
        full_replay=forbidden_full_replay,
    )
    assert result.mode == "INCREMENTAL_REPLAY"
    assert result.result["latest_stage"]["state"] == "V4_SHADOW_READY"
    assert result.counters["freshness_seed_short_circuit_count"] == 1
    valid, reason = state.validate_checkpoint(result.checkpoint, identity)
    assert valid is True, reason


def test_incremental_exception_fails_closed_to_full_replay(tmp_path: Path):
    identity = _identity()
    baseline = _prior()
    checkpoint = state.build_checkpoint(
        identity=identity,
        finalized_generation_ids=[],
        prior_after=baseline,
        latest_stage=None,
        terminal_projection=None,
        observed_at=BASE - timedelta(minutes=5),
    )
    detection = {
        "trigger_at": BASE.isoformat(),
        "breakout_level": 1.0,
        "higher_low": {"price": 0.98},
        "event": "STRUCTURE_TRIGGER",
    }
    calls = []
    full_result = _blocked_result("GFULL")

    def full_replay():
        calls.append(True)
        return {"result": full_result, "records": [], "counters": {"full": 1}}

    # SimpleNamespace intentionally lacks REPLAY and stable_generation_id, so
    # incremental execution raises and must route to canonical full replay.
    result = owner.execute_symbol(
        live=FreshnessLive(),
        target_root=tmp_path,
        observed_at=BASE,
        cutover=BASE - timedelta(days=1),
        max_candidate_age_minutes=12.0,
        acceptance_window_minutes=180,
        horizon_hours=168.0,
        client=None,
        config={},
        symbol="TUTUSDT",
        observation={},
        lineage_id="L-TUT",
        detections=[detection],
        frames={},
        identity=identity,
        baseline_prior=baseline,
        checkpoint=checkpoint,
        full_replay=full_replay,
    )
    assert calls == [True]
    assert result.mode == "FULL_REPLAY_FALLBACK"
    assert result.fallback_reason == "INCREMENTAL_EXCEPTION:AttributeError"
    assert "incremental_error" in result.counters
