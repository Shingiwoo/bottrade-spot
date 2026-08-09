from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v1.py"
spec = importlib.util.spec_from_file_location("spot_cont_rearm_v1", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def origin(ep, checkpoint, armed="2026-08-05T15:39:06+00:00", watch="2026-08-05T15:19:41+00:00", price=0.0247):
    return {
        "symbol": "TUTUSDT",
        "component_episode_id": ep,
        "checkpoint_at": checkpoint,
        "first_discovered_at": checkpoint,
        "first_watch_at": watch,
        "first_armed_at": armed,
        "first_ready_at": None,
        "price": price,
        "change_24h_pct": 7.8,
        "quote_volume_usdt": 6_000_000,
    }


def test_tut_checkpoint_origins_stitch_into_one_macro_episode():
    rows = [
        origin("TUTUSDT:20260805T0950Z", "2026-08-05T08:00:00+00:00"),
        origin("TUTUSDT:20260805T1009Z", "2026-08-05T10:00:00+00:00"),
        origin("TUTUSDT:20260805T1205Z", "2026-08-05T12:00:00+00:00"),
        origin("TUTUSDT:20260805T1401Z", "2026-08-05T14:00:00+00:00"),
    ]
    macros = mod.stitch_macro_episodes(rows, 12.0)
    assert len(macros) == 1
    assert macros[0]["component_episode_count"] == 4
    assert macros[0]["origin_price"] == 0.0247


def test_new_macro_after_large_gap_without_shared_lifecycle():
    rows = [
        origin("TUTUSDT:A", "2026-08-05T08:00:00+00:00", armed=None, watch=None),
        origin("TUTUSDT:B", "2026-08-06T08:30:00+00:00", armed=None, watch=None),
    ]
    assert len(mod.stitch_macro_episodes(rows, 12.0)) == 2


def test_room_blocker_expires_after_role_reversal():
    old = {
        "symbol": "TUTUSDT", "snapshot_as_of": "2026-08-05T10:00:00+00:00", "price": 0.029,
        "room_pct": 0.65, "room_min_pct": 4.0, "room_pass": False,
        "blockers": ["NEAREST_RESISTANCE_ROOM_BELOW_MIN"],
        "nearest_resistance": {"zone_id": "5m:R:1", "top": 0.0294, "base_price": 0.0294}, "zones": [],
    }
    later = {
        "symbol": "TUTUSDT", "snapshot_as_of": "2026-08-05T11:00:00+00:00", "price": 0.0302,
        "room_pct": 5.2, "room_min_pct": 4.0, "room_pass": True, "blockers": [],
        "nearest_resistance": {"zone_id": "15m:R:2", "top": 0.032},
        "zones": [{"zone_id": "5m:S:RR", "direction": "SUPPORT", "role_reversed_from": "5m:R:1", "state": "ACTIVE"}],
    }
    events = mod.audit_blocker_expiry([old, later])
    assert len(events) == 1
    assert events[0]["blocker_expired"] is True
    assert events[0]["expiry_reason"] == "BLOCKING_RESISTANCE_ROLE_REVERSED_TO_SUPPORT"


def test_room_revalidated_against_new_resistance_expires_old_blocker():
    old = {"zone_id": "5m:R:1", "top": 0.0294}
    later = {"room_pass": True, "price": 0.0301, "nearest_resistance": {"zone_id": "15m:R:2"}, "zones": []}
    passed, reason, _ = mod.zone_resolution(old, later)
    assert passed is True
    assert reason == "ROOM_REVALIDATED_AGAINST_NEW_OR_NO_RESISTANCE"


def test_local_chase_can_be_small_while_macro_move_is_large():
    record = {
        "price": 0.02891,
        "pre_pump_structure": {"max_chase_distance_pct": 2.5},
        "feature_snapshot": {"initial_impulse_15m": {"trigger_reference": 0.02848}},
    }
    ref, source, limit = mod.local_reference(record)
    assert source == "INITIAL_IMPULSE_TRIGGER_REFERENCE"
    assert mod.pct(0.02891, 0.02471) > 15
    assert mod.pct(0.02891, ref) < limit


def test_counterfactual_pre_ready_is_not_ready_without_final_revalidation():
    snap = {
        "price": 0.02891, "room_pass": True, "support_mature": True,
        "fresh_structure_candidate": True, "market_guard_pass": True, "market_freshness_pass": True,
        "local_chase_pct": 1.51, "local_max_chase_pct": 2.5,
        "local_reference": 0.02848, "local_reference_source": "INITIAL_IMPULSE_TRIGGER_REFERENCE",
        "trigger_state": {"initial_impulse_status": "WAIT_RETEST"}, "revalidation_checks": {},
    }
    macro = {"origin_price": 0.02471}
    state, pending, context = mod.counterfactual_state(snap, macro, True)
    assert state == "COUNTERFACTUAL_PRE_READY"
    assert "FINAL_READY_REVALIDATION_UNPROVEN" in pending
    assert "RETEST_ACCEPTANCE_PENDING" in pending
    assert context["local_chase_pass"] is True


def test_counterfactual_ready_requires_explicit_final_invariants():
    checks = {key: True for key in mod.HARD_REVALIDATION_CHECKS}
    snap = {
        "price": 1.02, "room_pass": True, "support_mature": True, "fresh_structure_candidate": True,
        "market_guard_pass": True, "market_freshness_pass": True, "local_chase_pct": 1.0,
        "local_max_chase_pct": 2.5, "trigger_state": {}, "revalidation_checks": checks,
    }
    state, pending, _ = mod.counterfactual_state(snap, {"origin_price": 1.0}, True)
    assert state == "COUNTERFACTUAL_READY_ELIGIBLE"
    assert pending == []


def test_snapshot_outcome_is_labeled_non_exact():
    candidate = {"snapshot_as_of": "2026-08-05T10:00:00+00:00", "price": 1.0, "structural_invalid": 0.95}
    future = [
        {"snapshot_as_of": "2026-08-05T10:15:00+00:00", "price": 1.05},
        {"snapshot_as_of": "2026-08-05T10:30:00+00:00", "price": 1.10},
    ]
    out = mod.snapshot_outcome(candidate, future)
    assert out["tp1_4pct_snapshot_reached"] is True
    assert out["snapshot_order"] == "TP1_SNAPSHOT_FIRST"
    assert "NOT_EXCHANGE_REPLAY" in out["ordering_quality"]
