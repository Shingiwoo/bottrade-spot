from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path

import pandas as pd

PATH = Path(__file__).resolve().parents[1] / "research" / "spot_v4_fresh_generation_clearance_observer_v1.py"
spec = importlib.util.spec_from_file_location("fresh_clearance", PATH)
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)

BLOCK_AT = datetime(2026, 9, 16, 8, 0, tzinfo=UTC)
CUTOVER = datetime(2026, 9, 16, 7, 0, tzinfo=UTC)


def evidence(block_at=BLOCK_AT):
    return {
        "model": "SPOT_V4_PLANNER_CAUSAL_GEOMETRY_AUDIT_V1",
        "signal_decision_at": block_at.isoformat().replace("+00:00", "Z"),
        "audit_sha256": "a" * 64,
        "geometry_snapshot_sha256": "b" * 64,
        "identity": {
            "symbol": "TESTUSDT",
            "detection_id": "DET-1",
            "signal_id": "SIG-1",
            "matrix_cell": "FAST_MOMENTUM",
            "strategy": "MOMENTUM",
        },
        "blocking_resistance": {
            "zone_id": "5m:RESISTANCE:PIVOT:1:100",
            "timeframe": "5m",
            "bottom": 99.5,
            "top": 100.0,
        },
    }


def checkpoint(trigger_at, blockers=None):
    identity = mod.generation_state.make_identity(
        symbol="TESTUSDT",
        lineage_id="SL-1",
        scan_anchor_at="2026-09-01T00:00:00Z",
        cutover_at="2026-08-13T08:08:14Z",
    )
    stage = {
        "generation_id": "SG-new",
        "trigger_at": trigger_at.isoformat(),
        "state": "V4_BLOCKED_CURRENT_GENERATION",
        "blockers": blockers or [],
    }
    terminal = {
        "latest_stage": stage,
        "latest_feed": None,
        "prior_after": stage,
        "strategy_ready": False,
        "qualified": False,
        "rearm_state": "V4_BLOCKED_CURRENT_GENERATION",
        "accepted_at": trigger_at.isoformat(),
        "generation_id": "SG-new",
        "plan_snapshot_id": "SP-1",
    }
    return mod.generation_state.build_checkpoint(
        identity=identity,
        finalized_generation_ids=["IG-1"],
        prior_after=stage,
        latest_stage=stage,
        terminal_projection=terminal,
        observed_at=trigger_at + timedelta(minutes=5),
    )


def frame(rows):
    return pd.DataFrame(rows)


def bar(at, o, h, l, c):
    return {
        "open_time": pd.Timestamp(at) - pd.Timedelta(5, unit="min"),
        "close_time": pd.Timestamp(at),
        "open": o,
        "high": h,
        "low": l,
        "close": c,
    }


def test_pre_cutover_is_reference_not_forward():
    ev = evidence(BLOCK_AT - timedelta(hours=2))
    got = mod.classify_checkpoint(ev, None, forward_not_before=CUTOVER)
    assert got["state"] == "PRE_CUTOVER_REFERENCE"
    assert got["forward_eligible"] is False


def test_stale_checkpoint_waits_for_fresh_generation():
    got = mod.classify_checkpoint(
        evidence(),
        checkpoint(BLOCK_AT - timedelta(minutes=5)),
        forward_not_before=CUTOVER,
    )
    assert got["state"] == "WAIT_FRESH_GENERATION"
    assert got["forward_eligible"] is True


def test_fresh_generation_is_new_but_not_ready_and_room_blockers_are_visible():
    got = mod.classify_checkpoint(
        evidence(),
        checkpoint(BLOCK_AT + timedelta(minutes=30), ["ROOM_INSIDE_ACTIVE_RESISTANCE", "ANTI_CHASE_REVALIDATION_REQUIRED"]),
        forward_not_before=CUTOVER,
    )
    assert got["state"] == "FRESH_GENERATION_DETECTED"
    assert got["fresh_generation_id"] == "SG-new"
    assert got["room_blockers_remaining"] == ["ROOM_INSIDE_ACTIVE_RESISTANCE"]
    assert got["non_room_blockers_remaining"] == ["ANTI_CHASE_REVALIDATION_REQUIRED"]


def test_first_zone_break_uses_closed_candle_and_buffer():
    rows = [
        bar("2026-09-16T08:04:59Z", 99.8, 100.1, 99.6, 99.9),
        bar("2026-09-16T08:09:59Z", 99.9, 100.3, 99.8, 100.2),
        bar("2026-09-16T08:09:59Z", 100.2, 100.6, 100.1, 100.5),
    ]
    got = mod.first_zone_break(
        frame(rows),
        zone={"top": 100.0},
        block_at=BLOCK_AT,
        fresh_trigger_at=BLOCK_AT + timedelta(minutes=20),
        atr_period=2,
        break_buffer_atr_mult=0.1,
    )
    assert got is not None
    assert got["closed_candle_only"] is True
    assert got["break_at"].startswith("2026-09-16T08:09:59")


def test_retest_acceptance_requires_close_above_former_zone():
    rows = [
        bar("2026-09-16T08:19:59Z", 100.3, 100.4, 99.7, 100.1),
        bar("2026-09-16T08:24:59Z", 100.1, 100.2, 99.8, 99.9),
    ]
    got = mod.first_retest_or_hold(
        frame(rows),
        zone={"bottom": 99.5, "top": 100.0},
        break_at=BLOCK_AT + timedelta(minutes=15),
        fresh_trigger_at=BLOCK_AT + timedelta(minutes=30),
        hold_bars=4,
    )
    assert got is not None
    assert got["mode"] == "RETEST_ACCEPTED_ABOVE_FORMER_RESISTANCE"
    assert got["accepted_at"].startswith("2026-09-16T08:19:59")


def test_safety_contract_never_grants_ready_or_execution():
    assert mod.SAFETY["ready_allowed"] is False
    assert mod.SAFETY["canonical_ready_eligible"] is False
    assert mod.SAFETY["live_order_change"] is False
    assert mod.SAFETY["paper_execution_mutation"] is False
    assert mod.SAFETY["be_authority"] == "NO_CHANGE"
    assert mod.SAFETY["old_generation_revival"] is False
