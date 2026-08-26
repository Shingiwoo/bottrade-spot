from __future__ import annotations

from copy import deepcopy

from screener_v33 import high_mover_continuation as HM
from screener_v33.spot_v4 import incremental_generation_state as STATE
from screener_v33.spot_v4 import (
    incremental_generation_paper_owner_runtime_v1 as RUNTIME,
)


def _row(
    *,
    observation_id: str,
    checkpoint_at: str,
    first_discovered_at: str,
    max_return: float,
) -> dict:
    return {
        "symbol": "TESTUSDT",
        "observation_id": observation_id,
        "checkpoint_at": checkpoint_at,
        "last_observed_at": checkpoint_at,
        "first_discovered_at": first_discovered_at,
        "checkpoint_price": 1.0,
        "checkpoint_change_24h_pct": 1.0,
        "checkpoint_quote_volume_usdt": 1_000_000.0,
        "checkpoint_stage": "DISCOVERY",
        "last_price": 1.0,
        "last_forward_return_pct": max_return,
        "max_forward_return_pct": max_return,
        "min_forward_return_pct": 0.0,
    }


def test_immutable_origin_survives_72h_eviction_without_changing_rolling_fields(
    monkeypatch,
):
    monkeypatch.setenv(
        "SCREENER_HM_CONTINUATION_EPISODE_WINDOW_HOURS",
        "72",
    )

    origin = _row(
        observation_id="origin-0",
        checkpoint_at="2026-08-20T00:00:00+00:00",
        first_discovered_at="2026-08-20T00:00:00+00:00",
        max_return=99.0,
    )

    recent_1 = _row(
        observation_id="recent-1",
        checkpoint_at="2026-08-22T23:00:00+00:00",
        first_discovered_at="2026-08-20T00:30:00+00:00",
        max_return=7.0,
    )

    recent_2 = _row(
        observation_id="recent-2",
        checkpoint_at="2026-08-23T01:30:00+00:00",
        first_discovered_at="2026-08-20T00:30:00+00:00",
        max_return=8.0,
    )

    before = HM.canonical_continuation_observations(
        [origin, recent_1]
    )["TESTUSDT"]

    after = HM.canonical_continuation_observations(
        [origin, recent_1, recent_2]
    )["TESTUSDT"]

    # Preserve existing rolling-window semantics.
    assert before["origin_observation_id"] == "origin-0"
    assert after["origin_observation_id"] == "recent-1"
    assert after["max_forward_return_pct"] == 8.0
    assert after["checkpoint_observation_count"] == 2

    # New identity anchor remains historical/immutable.
    assert (
        before["immutable_origin_observation_id"]
        == after["immutable_origin_observation_id"]
        == "origin-0"
    )

    assert (
        before["immutable_origin_first_discovered_at"]
        == after["immutable_origin_first_discovered_at"]
        == "2026-08-20T00:00:00+00:00"
    )


def _identity(
    lineage: str,
    anchor: str,
    *,
    terminal=None,
):
    return STATE.make_identity(
        symbol="TESTUSDT",
        lineage_id=lineage,
        scan_anchor_at=anchor,
        cutover_at="2026-08-01T00:00:00+00:00",
        previous_terminal_at=terminal,
    )


def _checkpoint(identity):
    return STATE.build_checkpoint(
        identity=identity,
        finalized_generation_ids=[],
        prior_after={
            "generation_id": "BASE",
            "state": "BLOCKED_BASELINE_FOR_FRESH_GENERATION",
            "blockers": [],
        },
        latest_stage=None,
        terminal_projection=None,
        pending_tail_generation_id=None,
        observed_at="2026-08-26T00:00:00+00:00",
    )


def test_existing_valid_checkpoint_keeps_detection_lineage():
    legacy = _identity(
        "LINEAGE-LEGACY",
        "2026-08-20T00:00:00+00:00",
    )

    proposed = _identity(
        "LINEAGE-IMMUTABLE",
        "2026-08-10T00:00:00+00:00",
    )

    checkpoint = _checkpoint(legacy)

    selected, reused = (
        RUNTIME._checkpoint_continuity_identity(
            checkpoint,
            proposed,
        )
    )

    assert reused is True
    assert selected["lineage_id"] == legacy["lineage_id"]
    assert selected["scan_anchor_at"] == legacy["scan_anchor_at"]

    valid, reason = STATE.validate_checkpoint(
        checkpoint,
        selected,
    )

    assert valid is True
    assert reason == "PASS"


def test_terminal_transition_is_not_masked_by_lineage_reuse():
    legacy = _identity(
        "LINEAGE-LEGACY",
        "2026-08-20T00:00:00+00:00",
        terminal=None,
    )

    proposed = _identity(
        "LINEAGE-IMMUTABLE",
        "2026-08-10T00:00:00+00:00",
        terminal="2026-08-26T01:00:00+00:00",
    )

    checkpoint = _checkpoint(legacy)

    selected, reused = (
        RUNTIME._checkpoint_continuity_identity(
            checkpoint,
            proposed,
        )
    )

    assert reused is False
    assert selected == proposed


def test_corrupt_checkpoint_is_never_reused():
    legacy = _identity(
        "LINEAGE-LEGACY",
        "2026-08-20T00:00:00+00:00",
    )

    proposed = _identity(
        "LINEAGE-IMMUTABLE",
        "2026-08-10T00:00:00+00:00",
    )

    checkpoint = deepcopy(
        _checkpoint(legacy)
    )

    checkpoint["checkpoint_digest"] = "CORRUPTED"

    selected, reused = (
        RUNTIME._checkpoint_continuity_identity(
            checkpoint,
            proposed,
        )
    )

    assert reused is False
    assert selected == proposed
