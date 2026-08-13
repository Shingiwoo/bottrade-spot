from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys


def load_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_live_rearm_shadow_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_live_rearm_shadow_v1_tested", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


m = load_module()


def test_candidate_freshness_is_fail_closed_for_stale_backfill() -> None:
    now = datetime(2026, 8, 13, 3, 30, tzinfo=UTC)
    assert m.candidate_is_fresh(now - timedelta(minutes=5), now, 12) is True
    assert m.candidate_is_fresh(now - timedelta(minutes=13), now, 12) is False
    assert m.candidate_is_fresh(None, now, 12) is False


def test_discovery_anchor_never_backfills_before_cutover() -> None:
    cutover = datetime(2026, 8, 13, 3, 0, tzinfo=UTC)
    old = {"first_discovered_at": "2026-08-12T20:00:00+00:00"}
    new = {"first_discovered_at": "2026-08-13T03:10:00+00:00"}
    assert m.discovery_anchor(old, cutover) == cutover
    assert m.discovery_anchor(new, cutover) == datetime(2026, 8, 13, 3, 10, tzinfo=UTC)


def test_live_universe_does_not_require_v3335_ready() -> None:
    cutover = datetime(2026, 8, 13, 3, 0, tzinfo=UTC)
    now = datetime(2026, 8, 13, 3, 30, tzinfo=UTC)
    observations = {
        "TUTUSDT": {
            "first_discovered_at": "2026-08-13T03:02:00+00:00",
            "first_watch_at": "2026-08-13T03:05:00+00:00",
            "first_armed_at": None,
            "first_ready_at": None,
            "last_observed_at": "2026-08-13T03:25:00+00:00",
            "last_forward_return_pct": 1.0,
            "max_forward_return_pct": 2.0,
        },
        "OTHERUSDT": {
            "first_discovered_at": "2026-08-13T03:04:00+00:00",
            "first_watch_at": None,
            "first_armed_at": None,
            "first_ready_at": "2026-08-13T03:06:00+00:00",
            "last_observed_at": "2026-08-13T03:25:00+00:00",
            "last_forward_return_pct": 0.1,
            "max_forward_return_pct": 0.2,
        },
    }
    rows = m.build_live_universe(
        observations,
        cutover=cutover,
        now=now,
        active_hours=8,
        max_symbols=60,
    )
    assert [row["symbol"] for row in rows] == ["TUTUSDT"]
    assert rows[0]["scan_anchor_at"] == datetime(2026, 8, 13, 3, 2, tzinfo=UTC)


def test_live_universe_prioritization_is_resource_only() -> None:
    cutover = datetime(2026, 8, 13, 3, 0, tzinfo=UTC)
    now = datetime(2026, 8, 13, 3, 30, tzinfo=UTC)
    observations = {
        "ARMEDUSDT": {
            "first_discovered_at": "2026-08-13T03:01:00+00:00",
            "first_watch_at": "2026-08-13T03:02:00+00:00",
            "first_armed_at": "2026-08-13T03:03:00+00:00",
            "last_observed_at": "2026-08-13T03:29:00+00:00",
            "last_forward_return_pct": 0.5,
            "max_forward_return_pct": 1.0,
        },
        "MOVERUSDT": {
            "first_discovered_at": "2026-08-13T03:01:00+00:00",
            "last_observed_at": "2026-08-13T03:29:00+00:00",
            "last_forward_return_pct": 3.0,
            "max_forward_return_pct": 5.0,
        },
    }
    rows = m.build_live_universe(observations, cutover=cutover, now=now, active_hours=8, max_symbols=1)
    assert len(rows) == 1
    assert rows[0]["symbol"] == "ARMEDUSDT"
    assert rows[0]["scan_anchor_at"] == datetime(2026, 8, 13, 3, 1, tzinfo=UTC)


def test_stage_event_deduplicates_unchanged_state() -> None:
    now = datetime(2026, 8, 13, 3, 30, tzinfo=UTC)
    current = [{
        "symbol": "TUTUSDT",
        "state": "V4_WATCH",
        "generation_id": "SG-1",
        "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
    }]
    latest, events = m.merge_stage_events({}, current, observed_at=now)
    assert len(events) == 1
    latest2, events2 = m.merge_stage_events(latest, current, observed_at=now + timedelta(minutes=5))
    assert len(events2) == 0
    assert latest2["TUTUSDT"]["fingerprint"] == latest["TUTUSDT"]["fingerprint"]


def test_shadow_feed_is_pre_outcome_and_does_not_claim_canonical_ready() -> None:
    evaluated = {
        "entry_reference": 1.0,
        "structure_valid": True,
        "trigger_valid": True,
        "local_chase_pct": 1.0,
        "local_chase_limit_pct": 2.5,
        "volume_accel": 2.0,
        "volume_accel_min": 1.05,
        "research_plan": {
            "entry_reference": 1.0,
            "entry_zone": [0.997, 1.003],
            "invalid_below": 0.96,
            "risk_pct": 4.0,
            "tp1": 1.08,
            "rr_tp1": 2.0,
        },
        "execution_support": {
            "mode_risk_cap_pct": 5.0,
            "selected": {
                "invalid_below": 0.96,
                "source": "CONFIRMED_HIGHER_LOW_15M",
                "timeframe": "15m",
                "risk_pct": 4.0,
                "maturity_pass": True,
            },
        },
        "support_resistance": {
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "room_gate_pass": True,
            "minimum_room_pct": 4.0,
        },
        "smc": {"ready_direction_gate": {"passed": True}},
    }
    decision = {
        "qualified": True,
        "state": "V4_READY_CANDIDATE_SHADOW",
        "acceptance": {
            "ema13_hold_5m": 4,
            "ema13_hold_15m": 0,
            "opposing_volume_contracting": True,
        },
        "room_recompute": {"recomputed": True},
    }
    row = m._generation_feed_record(
        symbol="TUTUSDT",
        generation_id="SG-new",
        plan_snapshot_id="SP-new",
        accepted_at="2026-08-13T03:25:00+00:00",
        evaluated=evaluated,
        decision=decision,
        observation={"first_discovered_at": "2026-08-13T03:00:00+00:00"},
    )
    assert row["strategy_ready_executable_shadow"] is True
    assert row["canonical_ready"] is False
    assert row["status"] == "V4_SHADOW_READY"
    for forbidden in m.HARNESS.FORWARD.outcome_fields_present(row) if hasattr(m.HARNESS, "FORWARD") else []:
        raise AssertionError(forbidden)
    assert "ordered_tp1_replay" not in row
    assert "outcome" not in row
