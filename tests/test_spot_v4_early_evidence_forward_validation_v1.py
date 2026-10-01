from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from screener_v33.spot_v4.early_evidence_forward_validation_v1 import (
    MODEL,
    build_forward_snapshot,
)

ROOT = Path(__file__).resolve().parents[1]
T0 = datetime(2026, 10, 2, 0, 0, tzinfo=UTC)


def iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def episode(
    episode_id: str,
    symbol: str,
    first_at: datetime,
    *,
    event_id: str,
    runtime_delay_sec: int = 10,
    bridge_delay_sec: int = 20,
    internal_delay_sec: int | None = None,
    freshness: str = "FRESH",
    bs_present: bool = False,
    bs_status: str = "NO_CURRENT_OPPORTUNITY",
    ready: bool = False,
    activity: str = "ACTIVE",
):
    return {
        "episode_id": episode_id,
        "symbol": symbol,
        "episode_identity": {
            "symbol": symbol,
            "anchor_source_event_id": event_id,
            "symbol_only_identity": False,
        },
        "external_first_seen_at": iso(first_at),
        "external_last_seen_at": iso(first_at),
        "external_runtime_first_ingested_at": iso(
            first_at + timedelta(seconds=runtime_delay_sec)
        ),
        "bridge_first_seen_at": iso(
            first_at + timedelta(seconds=bridge_delay_sec)
        ),
        "external_event_ids": [event_id],
        "external_event_count": 1,
        "external_persistence": {
            "persistent": False,
            "multi_hit": False,
            "event_count": 1,
        },
        "freshness_state": freshness,
        "internal_bridge_first_seen_at": (
            iso(first_at + timedelta(seconds=internal_delay_sec))
            if internal_delay_sec is not None
            else None
        ),
        "internal_detected_now": internal_delay_sec is not None,
        "internal_current_state": {"activity_state": activity},
        "current_bs_present": bs_present,
        "current_bs_status": bs_status,
        "current_blocker": None,
        "current_blockers": [],
        "current_opportunity_id": "UO-" + episode_id if bs_present else None,
        "current_generation_id": None,
        "current_ready": ready,
    }


def external_state(*rows):
    return {
        "events": [
            {
                "event_id": event_id,
                "symbol": symbol,
                "observed_at": iso(observed_at),
                "price": price,
            }
            for event_id, symbol, observed_at, price in rows
        ]
    }


def bridge(*rows):
    return {
        "model": "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1",
        "schema_version": "1.1.0",
        "episodes": list(rows),
    }


def micro(**prices):
    return {
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
        "rows": [{"symbol": symbol, "price": price} for symbol, price in prices.items()],
    }


def test_seb6_first_cycle_freezes_watermark_and_does_not_backfill_history():
    old = episode("EE-OLD", "OLDUSDT", T0 - timedelta(minutes=1), event_id="EV-OLD")
    snap, state, events = build_forward_snapshot(
        bridge(old),
        external_state(("EV-OLD", "OLDUSDT", T0 - timedelta(minutes=1), 1.0)),
        micro(OLDUSDT=1.0),
        evaluated_at=T0,
    )

    assert snap["model"] == MODEL
    assert snap["activation_watermark"] == iso(T0)
    assert snap["summary"]["external_detection_count"] == 0
    assert state["activation_watermark"] == iso(T0)
    assert state["registrations"] == {}
    assert events == []
    assert snap["policy"]["historical_backfill_as_forward"] is False
    assert snap["policy"]["no_threshold_tuning_same_cohort"] is True


def test_seb6_post_watermark_episode_registers_once_with_exact_source_anchor():
    state0 = {
        "activation_watermark": iso(T0),
        "registrations": {},
    }
    first = T0 + timedelta(minutes=2)
    row = episode("EE-A", "AAAUSDT", first, event_id="EV-A")
    ext = external_state(("EV-A", "AAAUSDT", first, 1.0))

    snap1, state1, events1 = build_forward_snapshot(
        bridge(row), ext, micro(AAAUSDT=1.01), prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=3),
    )
    snap2, state2, events2 = build_forward_snapshot(
        bridge(row), ext, micro(AAAUSDT=1.02), prior_state=state1,
        evaluated_at=T0 + timedelta(minutes=4),
    )

    assert snap1["summary"]["external_detection_count"] == 1
    assert len(events1) == 1
    assert events1[0]["event"] == "FORWARD_EPISODE_REGISTERED"
    registered = snap1["rows"][0]
    assert registered["anchor_event_id"] == "EV-A"
    assert registered["anchor_price"] == 1.0
    assert registered["anchor_price_status"] == "EXACT_SOURCE_EVENT"
    assert registered["decision_authority"] == "NONE"
    assert registered["execution_effect"] == "NONE"
    assert snap2["summary"]["external_detection_count"] == 1
    assert not any(e["event"] == "FORWARD_EPISODE_REGISTERED" for e in events2)
    assert set(state2["registrations"]) == {"EE-A|AAAUSDT"}


def test_seb6_lead_lag_surface_latency_and_progression_are_causal():
    state0 = {"activation_watermark": iso(T0), "registrations": {}}
    first = T0 + timedelta(minutes=1)
    row = episode(
        "EE-B",
        "BBBUSDT",
        first,
        event_id="EV-B",
        runtime_delay_sec=10,
        bridge_delay_sec=25,
        internal_delay_sec=70,
        bs_present=True,
        bs_status="WAIT_RETEST",
        activity="EXTENDED",
    )
    snap, _, _ = build_forward_snapshot(
        bridge(row),
        external_state(("EV-B", "BBBUSDT", first, 2.0)),
        micro(BBBUSDT=2.01),
        prior_state=state0,
        evaluated_at=T0 + timedelta(minutes=3),
    )

    item = snap["rows"][0]
    assert item["external_vs_internal_lead_ms"] == 70000.0
    assert item["board_surface_latency_ms"] == 15000.0
    assert item["bs_first_seen_forward_at"] is not None
    assert item["near_first_seen_forward_at"] is not None
    assert item["extended_first_seen_forward_at"] is not None

    summary = snap["summary"]
    assert summary["internal_detection_count"] == 1
    assert summary["matched_detection_count"] == 1
    assert summary["external_first_lead_ms"] == 70000.0
    assert summary["external_detected_then_bs_count"] == 1
    assert summary["external_detected_then_near_count"] == 1
    assert summary["extended_at_surface_count"] == 1


def test_seb6_tracks_plus4_plus8_and_resolves_without_rewriting_hit_time():
    state0 = {"activation_watermark": iso(T0), "registrations": {}}
    first = T0 + timedelta(minutes=1)
    row = episode("EE-C", "CCCUSDT", first, event_id="EV-C")
    ext = external_state(("EV-C", "CCCUSDT", first, 1.0))

    _, state1, _ = build_forward_snapshot(
        bridge(row), ext, micro(CCCUSDT=1.05), prior_state=state0,
        evaluated_at=first + timedelta(minutes=60),
    )
    snap2, state2, events2 = build_forward_snapshot(
        bridge(row), ext, micro(CCCUSDT=1.09), prior_state=state1,
        evaluated_at=first + timedelta(minutes=180),
    )
    snap3, _, events3 = build_forward_snapshot(
        bridge(row), ext, micro(CCCUSDT=1.07), prior_state=state2,
        evaluated_at=first + timedelta(minutes=361),
    )

    item = snap3["rows"][0]
    assert item["detected_then_plus4_2h"] is True
    assert item["detected_then_plus4_6h"] is True
    assert item["detected_then_plus8_6h"] is True
    assert item["time_to_plus4_min"] == 60.0
    assert item["time_to_plus8_min"] == 180.0
    assert item["false_attention_6h"] is False
    assert snap3["summary"]["detected_then_plus4_2h"] == 1
    assert snap3["summary"]["detected_then_plus8_6h"] == 1
    assert snap3["summary"]["false_attention_rate"] == 0.0
    assert any(e["event"] == "FORWARD_EPISODE_RESOLVED_2H" for e in events2)
    assert any(e["event"] == "FORWARD_EPISODE_RESOLVED_6H" for e in events3)


def test_seb6_false_and_stale_attention_are_reporting_only():
    state0 = {"activation_watermark": iso(T0), "registrations": {}}
    first = T0 + timedelta(minutes=1)
    row = episode(
        "EE-D",
        "DDDUSDT",
        first,
        event_id="EV-D",
        freshness="STALE",
        bs_present=False,
    )
    ext = external_state(("EV-D", "DDDUSDT", first, 1.0))

    snap, _, _ = build_forward_snapshot(
        bridge(row), ext, micro(DDDUSDT=1.02), prior_state=state0,
        evaluated_at=first + timedelta(minutes=361),
    )

    item = snap["rows"][0]
    assert item["false_attention_6h"] is True
    assert item["stale_attention_at_registration"] is True
    summary = snap["summary"]
    assert summary["false_attention_rate"] == 100.0
    assert summary["stale_attention_rate"] == 100.0
    assert summary["external_detected_no_bs_count"] == 1
    assert summary["verdict"] == "KEEP_SHADOW"
    assert summary["verdict_reason"] == "WAIT_FORWARD_SAMPLE"
    assert summary["automatic_promotion"] is False
    assert snap["authority"]["ready_mutation"] is False
    assert snap["authority"]["paper_mutation"] is False
    assert snap["authority"]["live_order_change"] is False


def test_seb6_same_symbol_different_episode_is_not_collapsed():
    state0 = {"activation_watermark": iso(T0), "registrations": {}}
    first = T0 + timedelta(minutes=1)
    a = episode("EE-X1", "XXXUSDT", first, event_id="EV-X1")
    b = episode("EE-X2", "XXXUSDT", first + timedelta(minutes=10), event_id="EV-X2")
    snap, _, _ = build_forward_snapshot(
        bridge(a, b),
        external_state(
            ("EV-X1", "XXXUSDT", first, 1.0),
            ("EV-X2", "XXXUSDT", first + timedelta(minutes=10), 1.1),
        ),
        micro(XXXUSDT=1.12),
        prior_state=state0,
        evaluated_at=first + timedelta(minutes=11),
    )
    assert snap["summary"]["external_detection_count"] == 2
    assert {row["episode_id"] for row in snap["rows"]} == {"EE-X1", "EE-X2"}


def test_seb6_source_hook_reuses_existing_external_cycle_and_adds_no_scheduler():
    text = (ROOT / "scripts/spot_v4_external_intelligence_shadow_v1.py").read_text(
        encoding="utf-8"
    )
    assert "def run_early_evidence_forward_validation_fail_open()" in text
    assert "spot_v4_early_evidence_forward_validation_v1.py" in text
    assert "EARLY_EVIDENCE_FORWARD_VALIDATION=" in text
    assert "SKIP_UPSTREAM_BRIDGE_NOT_PASS" in text

    runner = (
        ROOT / "scripts/spot_v4_early_evidence_forward_validation_v1.py"
    ).read_text(encoding="utf-8")
    assert "activation_watermark" in runner
    assert "AUTOMATIC_PROMOTION=FALSE" in runner
    assert "DECISION_AUTHORITY=NONE" in runner
    assert "EXECUTION_EFFECT=NONE" in runner
