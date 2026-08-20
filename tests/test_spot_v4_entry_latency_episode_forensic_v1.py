from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
from pathlib import Path
import sys


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_entry_latency_episode_forensic_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_entry_latency_episode_forensic_v1_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
M = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = M
SPEC.loader.exec_module(M)


def tracker_row(symbol: str, discovered: str, checkpoint: str, price: float, max_move: float) -> dict:
    return {
        "symbol": symbol,
        "first_discovered_at": discovered,
        "checkpoint_at": checkpoint,
        "checkpoint_price": price,
        "checkpoint_change_24h_pct": 0.5,
        "last_observed_at": checkpoint,
        "last_price": price,
        "last_forward_return_pct": 0.0,
        "max_forward_return_pct": max_move,
    }


def delivered(family: str, episode_id: str, at: str) -> dict:
    return {
        "family": family,
        "action": "SENT",
        "delivered_at": at,
        "material": {
            "episode_id": episode_id,
            "symbol": episode_id.split(":", 1)[0],
        },
    }


def test_same_symbol_multiple_episodes_do_not_cross_join() -> None:
    tracker = [
        tracker_row("TUTUSDT", "2026-08-19T08:00:00+00:00", "2026-08-19T08:00:00+00:00", 1.0, 20.0),
        tracker_row("TUTUSDT", "2026-08-20T08:00:00+00:00", "2026-08-20T08:00:00+00:00", 2.0, 12.0),
    ]
    first_id = "TUTUSDT:20260819T0800Z"
    second_id = "TUTUSDT:20260820T0800Z"
    events = [
        {
            "event": "V4_STAGE_CHANGE",
            "symbol": "TUTUSDT",
            "state": "V4_SHADOW_READY",
            "generation_id": "G2",
            "trigger_at": "2026-08-20T08:30:00+00:00",
            "observed_at": "2026-08-20T08:35:00+00:00",
            "entry_reference": 2.10,
            "blockers": [],
        },
    ]
    delivery = {
        "delivered": {
            "a": delivered("HM_EARLY_WATCH", first_id, "2026-08-19T08:05:00+00:00"),
            "b": delivered("HM_EARLY_WATCH", second_id, "2026-08-20T08:05:00+00:00"),
            "c": delivered("HM_SMC_CONFIRMED", second_id, "2026-08-20T08:36:00+00:00"),
        },
    }
    report = M.build_report(tracker=tracker, stage_events=events, delivery_state=delivery)
    s = report["summary"]
    assert s["episode_count"] == 2
    assert s["internal_ready_episode_count"] == 1
    assert s["ready_topic_episode_count"] == 1
    assert s["valid_detection_ready_pair_count"] == 1
    assert s["causal_negative_duration_reject_count"] == 0
    pair = report["valid_detection_ready_pairs"][0]
    assert pair["episode_id"] == second_id
    assert pair["checkpoint_price"] == 2.0
    assert pair["latency_minutes"] == 30.0
    assert round(pair["move_before_ready_pct"], 6) == 5.0


def test_ready_delivery_missing_is_counted_per_episode() -> None:
    tracker = [
        tracker_row("ENAUSDT", "2026-08-20T09:00:00+00:00", "2026-08-20T09:00:00+00:00", 1.0, 18.0),
    ]
    eid = "ENAUSDT:20260820T0900Z"
    events = [{
        "event": "V4_STAGE_CHANGE",
        "symbol": "ENAUSDT",
        "state": "V4_SHADOW_READY",
        "generation_id": "G1",
        "trigger_at": "2026-08-20T09:20:00+00:00",
        "observed_at": "2026-08-20T09:21:00+00:00",
        "entry_reference": 1.04,
        "blockers": [],
    }]
    delivery = {
        "delivered": {
            "early": delivered("HM_EARLY_WATCH", eid, "2026-08-20T09:05:00+00:00"),
        },
    }
    report = M.build_report(tracker=tracker, stage_events=events, delivery_state=delivery)
    assert report["summary"]["internal_ready_not_delivered_episode_count"] == 1
    assert report["internal_ready_not_delivered_episode_ids"] == [eid]


def test_stale_acceptance_age_is_attributed_without_changing_threshold() -> None:
    tracker = [
        tracker_row("XECUSDT", "2026-08-20T10:00:00+00:00", "2026-08-20T10:00:00+00:00", 1.0, 17.0),
    ]
    events = [{
        "event": "V4_STAGE_CHANGE",
        "symbol": "XECUSDT",
        "state": "V4_READY_STALE_NOT_FROZEN",
        "generation_id": "G1",
        "trigger_at": "2026-08-20T10:05:00+00:00",
        "observed_at": "2026-08-20T10:25:00+00:00",
        "blockers": ["FORWARD_FREEZE_FRESHNESS_EXCEEDED"],
    }]
    report = M.build_report(tracker=tracker, stage_events=events, delivery_state={})
    assert report["summary"]["stale_qualified_event_count"] == 1
    assert report["summary"]["median_stale_acceptance_age_minutes"] == 20.0
    assert report["methodology"]["freshness_threshold_change"] is False


def test_stage_before_episode_is_unmatched_not_negative_latency() -> None:
    tracker = [
        tracker_row("BANANAUSDT", "2026-08-20T10:00:00+00:00", "2026-08-20T10:00:00+00:00", 1.0, 10.0),
    ]
    events = [{
        "event": "V4_STAGE_CHANGE",
        "symbol": "BANANAUSDT",
        "state": "V4_SHADOW_READY",
        "generation_id": "OLD",
        "trigger_at": "2026-08-15T10:00:00+00:00",
        "observed_at": "2026-08-15T10:01:00+00:00",
        "entry_reference": 1.1,
        "blockers": [],
    }]
    report = M.build_report(tracker=tracker, stage_events=events, delivery_state={})
    assert report["summary"]["unmatched_stage_event_count"] == 1
    assert report["summary"]["valid_detection_ready_pair_count"] == 0
    assert report["summary"]["median_detection_to_ready_minutes"] is None


def test_pending_ready_queue_is_reported() -> None:
    tracker = [
        tracker_row("PNUTUSDT", "2026-08-20T11:00:00+00:00", "2026-08-20T11:00:00+00:00", 1.0, 5.0),
    ]
    delivery = {
        "pending_stage_events_v1": {
            "x": {
                "event": {
                    "symbol": "PNUTUSDT",
                    "state": "V4_SHADOW_READY",
                },
            },
        },
    }
    report = M.build_report(tracker=tracker, stage_events=[], delivery_state=delivery)
    assert report["summary"]["pending_delivery_queue_count"] == 1
    assert report["summary"]["pending_ready_delivery_count"] == 1
