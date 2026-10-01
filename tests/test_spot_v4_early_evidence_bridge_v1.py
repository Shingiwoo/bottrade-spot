from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "screener_v33/spot_v4/early_evidence_bridge_v1.py"
SPEC = importlib.util.spec_from_file_location("early_evidence_bridge_v1_test_module", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)
build_ledger = MODULE.build_ledger


def event(
    event_id: str,
    symbol: str,
    observed_at: str,
    fetched_at: str,
    *,
    price: float,
    move: float,
    alerts: int,
    side: str = "BUYS",
    dominant_pct: float = 60.0,
):
    return {
        "event_id": event_id,
        "source_key": "COINSONAR_V2",
        "source_family": "MICRO_ACCELERATION",
        "event_type": "MICRO_ACCELERATION",
        "market_type": "SPOT",
        "symbol": symbol,
        "observed_at": observed_at,
        "fetched_at": fetched_at,
        "price": price,
        "micro_price_change_pct": move,
        "micro_volume_usdt": 100000.0,
        "alerts_this_hour": alerts,
        "dominant_side": side,
        "dominant_pct": dominant_pct,
        "direction": "UP",
    }


def opportunity_snapshot(
    *,
    evaluated_at: str,
    symbol: str,
    opportunity_id: str,
    anchor_at: str,
    created_at: str | None = None,
    source_class: str = "FRESH_ROTATION_ONLY",
):
    return {
        "model": MODULE.OPPORTUNITY_MODEL,
        "evaluated_at": evaluated_at,
        "opportunities": [{
            "symbol": symbol,
            "opportunity_id": opportunity_id,
            "episode_anchor_at": anchor_at,
            "first_seen_at": anchor_at,
            "opportunity_id_created_at": created_at or evaluated_at,
            "last_seen_at": evaluated_at,
            "source_class": source_class,
            "sources": ["FRESH_ROTATION"],
        }],
    }


def generation_snapshot(
    *,
    evaluated_at: str,
    symbol: str,
    opportunity_id: str,
    generation_id: str | None = None,
    started_at: str | None = None,
    lifecycle_state: str = "WAIT_REQUALIFICATION",
):
    active = bool(generation_id and started_at)
    return {
        "model": MODULE.GENERATION_MODEL,
        "evaluated_at": evaluated_at,
        "contexts": [{
            "symbol": symbol,
            "opportunity_id": opportunity_id,
            "generation_alive": active,
            "lifecycle_state": (
                "GENERATION_ACTIVE_RESEARCH" if active else lifecycle_state
            ),
            "generation": (
                {
                    "generation_id": generation_id,
                    "started_at": started_at,
                    "status": "ACTIVE_RESEARCH",
                }
                if active else None
            ),
        }],
    }


def qualification_snapshot(
    *,
    evaluated_at: str,
    symbol: str,
    opportunity_id: str,
    generation_id: str | None,
    status: str = "WAIT_ENTRY_POLICY",
    reasons: list[str] | None = None,
):
    return {
        "model": MODULE.QUALIFICATION_MODEL,
        "evaluated_at": evaluated_at,
        "contexts": [{
            "symbol": symbol,
            "opportunity_id": opportunity_id,
            "generation_id": generation_id,
            "qualification_status": status,
            "reason_codes": reasons or ["PHASE5_NOT_ENTRYABLE"],
        }],
    }


def ready_snapshot(
    *,
    evaluated_at: str,
    symbol: str,
    opportunity_id: str,
    generation_id: str | None,
    plan_status: str = "WAIT_TARGET_EXIT_PLAN",
    reasons: list[str] | None = None,
    plan_complete: bool = False,
):
    return {
        "model": MODULE.READY_MODEL,
        "evaluated_at": evaluated_at,
        "contexts": [{
            "symbol": symbol,
            "opportunity_id": opportunity_id,
            "generation_id": generation_id,
            "plan_status": plan_status,
            "reason_codes": reasons or ["PHASE7_NOT_COMPLETE"],
            "plan_complete": plan_complete,
            "canonical_ready": plan_status == "CANONICAL_READY",
            "plan": (
                {"entry": {"price": 1.0}}
                if plan_complete else None
            ),
        }],
    }


def test_hemi_preserves_three_clocks_persistence_and_internal_unknown():
    external = {
        "events": [
            event("h1", "HEMIUSDT", "2026-10-01T10:35:09Z", "2026-10-01T10:39:25Z", price=0.00648, move=1.7, alerts=1, dominant_pct=66),
            event("h2", "HEMIUSDT", "2026-10-01T10:50:45Z", "2026-10-01T10:54:32Z", price=0.00656, move=0.6, alerts=2, dominant_pct=79),
            event("h3", "HEMIUSDT", "2026-10-01T11:01:15Z", "2026-10-01T11:09:32Z", price=0.00662, move=0.8, alerts=3, dominant_pct=67),
        ]
    }
    micro = {
        "rows": [{
            "symbol": "HEMIUSDT",
            "micro_state": "EARLY_ARMED",
            "rank_1m": 6,
            "volume_ratio_vs_prior_median": 2.13,
            "persistence_5m": {"persistent_up": True},
        }]
    }
    attention = {
        "rows": [{
            "symbol": "HEMIUSDT",
            "sonar_state": "WATCH",
            "activity_state": "ACTIVE",
            "attention_score": 18,
        }]
    }

    snapshot, state, changed = build_ledger(
        external_state=external,
        micro_snapshot=micro,
        attention_snapshot=attention,
        observed_at="2026-10-01T11:10:00Z",
    )

    assert snapshot["authority"]["decision_authority"] == "NONE"
    assert len(snapshot["episodes"]) == 1
    row = snapshot["episodes"][0]
    assert row["external_first_seen_at"] == "2026-10-01T10:35:09Z"
    assert row["external_runtime_first_ingested_at"] == "2026-10-01T10:39:25Z"
    assert row["bridge_first_seen_at"] == "2026-10-01T11:10:00Z"
    assert row["external_event_count"] == 3
    assert row["external_persistence"] == {
        "persistent": True,
        "multi_hit": True,
        "event_count": 3,
    }
    assert row["external_peak_alerts_this_hour"] == 3
    assert row["internal_first_seen_at"] is None
    assert row["internal_first_seen_status"] == "NOT_AVAILABLE_CAUSALLY"
    assert row["internal_current_state"]["micro_state"] == "EARLY_ARMED"
    assert row["internal_peak_state"] == "EARLY_ARMED"
    assert row["current_bs_status"] == "CURRENT_OPPORTUNITY_SOURCE_UNAVAILABLE"
    assert row["freshness_state"] == "FRESH"
    assert len(changed) == 1
    assert state["episodes"][0]["episode_id"] == row["episode_id"]


def test_movr_multi_hit_episode_preserved_with_current_state_separate():
    external = {
        "events": [
            event("m1", "MOVRUSDT", "2026-10-01T04:46:59Z", "2026-10-01T05:10:01Z", price=2.131, move=2.2, alerts=4, side="SELLS", dominant_pct=53),
            event("m2", "MOVRUSDT", "2026-10-01T04:57:26Z", "2026-10-01T05:10:01Z", price=2.168, move=3.6, alerts=5, dominant_pct=75),
            event("m3", "MOVRUSDT", "2026-10-01T04:57:44Z", "2026-10-01T05:10:01Z", price=2.201, move=1.5, alerts=6, dominant_pct=61),
            event("m4", "MOVRUSDT", "2026-10-01T04:59:44Z", "2026-10-01T05:10:01Z", price=2.234, move=1.8, alerts=7, dominant_pct=74),
            event("m5", "MOVRUSDT", "2026-10-01T05:00:45Z", "2026-10-01T05:10:01Z", price=2.268, move=1.6, alerts=8, dominant_pct=62),
            event("m6", "MOVRUSDT", "2026-10-01T05:01:06Z", "2026-10-01T05:10:01Z", price=2.315, move=2.3, alerts=9, dominant_pct=61),
            event("m7", "MOVRUSDT", "2026-10-01T05:02:28Z", "2026-10-01T05:10:01Z", price=2.318, move=1.6, alerts=10, dominant_pct=58),
            event("m8", "MOVRUSDT", "2026-10-01T05:04:08Z", "2026-10-01T05:10:01Z", price=2.321, move=1.8, alerts=11, dominant_pct=55),
        ]
    }
    micro = {"rows": [{"symbol": "MOVRUSDT", "micro_state": "MICRO_WATCH", "rank_1m": 283}]}
    attention = {"rows": [{"symbol": "MOVRUSDT", "sonar_state": "WATCH", "activity_state": "EXTENDED", "attention_score": 17, "extension_flag": "HIGH_24H_EXTENSION"}]}

    snapshot, _, _ = build_ledger(
        external_state=external,
        micro_snapshot=micro,
        attention_snapshot=attention,
        observed_at="2026-10-01T05:11:00Z",
    )
    row = snapshot["episodes"][0]
    assert row["external_event_count"] == 8
    assert row["external_persistence"]["multi_hit"] is True
    assert row["external_peak_alerts_this_hour"] == 11
    assert row["external_current_state"]["price"] == 2.321
    assert row["external_current_state"]["alerts_this_hour"] == 11
    assert row["internal_current_state"]["activity_state"] == "EXTENDED"
    assert row["internal_first_seen_at"] is None


def test_duplicate_source_event_does_not_increment_persistence():
    duplicate = event(
        "same",
        "HEMIUSDT",
        "2026-10-01T10:35:09Z",
        "2026-10-01T10:39:25Z",
        price=0.00648,
        move=1.7,
        alerts=1,
    )
    snapshot, _, _ = build_ledger(
        external_state={"events": [duplicate, dict(duplicate)]},
        observed_at="2026-10-01T10:40:00Z",
    )
    row = snapshot["episodes"][0]
    assert row["external_event_count"] == 1
    assert row["external_persistence"]["persistent"] is False


def test_source_old_but_recent_fetch_is_stale_not_fresh():
    snapshot, _, _ = build_ledger(
        external_state={"events": [
            event(
                "old",
                "HEMIUSDT",
                "2026-10-01T08:00:00Z",
                "2026-10-01T11:59:30Z",
                price=0.006,
                move=1.0,
                alerts=1,
            )
        ]},
        observed_at="2026-10-01T12:00:00Z",
    )
    row = snapshot["episodes"][0]
    assert row["runtime_ingest_age_sec"] == 30.0
    assert row["source_event_age_sec"] == 14400.0
    assert row["freshness_state"] == "STALE"


def test_late_earlier_event_updates_source_first_seen_without_rebinding_episode_identity():
    first_snapshot, first_state, _ = build_ledger(
        external_state={"events": [
            event("e2", "HEMIUSDT", "2026-10-01T10:50:00Z", "2026-10-01T10:51:00Z", price=0.0065, move=0.8, alerts=2),
            event("e3", "HEMIUSDT", "2026-10-01T11:00:00Z", "2026-10-01T11:01:00Z", price=0.0066, move=0.9, alerts=3),
        ]},
        observed_at="2026-10-01T11:02:00Z",
    )
    original = first_snapshot["episodes"][0]
    original_id = original["episode_id"]
    original_anchor = original["episode_identity"]["anchor_source_event_id"]
    original_bridge_first = original["bridge_first_seen_at"]

    second_snapshot, _, _ = build_ledger(
        external_state={"events": [
            event("e1", "HEMIUSDT", "2026-10-01T10:40:00Z", "2026-10-01T11:03:00Z", price=0.0064, move=0.7, alerts=1),
            event("e2", "HEMIUSDT", "2026-10-01T10:50:00Z", "2026-10-01T10:51:00Z", price=0.0065, move=0.8, alerts=2),
            event("e3", "HEMIUSDT", "2026-10-01T11:00:00Z", "2026-10-01T11:01:00Z", price=0.0066, move=0.9, alerts=3),
        ]},
        prior_state=first_state,
        observed_at="2026-10-01T11:04:00Z",
    )
    row = second_snapshot["episodes"][0]
    assert row["episode_id"] == original_id
    assert row["episode_identity"]["anchor_source_event_id"] == original_anchor
    assert row["external_first_seen_at"] == "2026-10-01T10:40:00Z"
    assert row["bridge_first_seen_at"] == original_bridge_first


def test_internal_peak_is_not_erased_when_current_state_decays():
    external = {"events": [
        event("x1", "HEMIUSDT", "2026-10-01T11:00:00Z", "2026-10-01T11:00:10Z", price=0.0066, move=1.0, alerts=1),
    ]}
    first, state, _ = build_ledger(
        external_state=external,
        micro_snapshot={"rows": [{"symbol": "HEMIUSDT", "micro_state": "EARLY_ARMED"}]},
        observed_at="2026-10-01T11:01:00Z",
    )
    assert first["episodes"][0]["internal_peak_state"] == "EARLY_ARMED"

    second, _, _ = build_ledger(
        external_state=external,
        micro_snapshot={"rows": [{"symbol": "HEMIUSDT", "micro_state": "NORMAL"}]},
        prior_state=state,
        observed_at="2026-10-01T11:05:00Z",
    )
    row = second["episodes"][0]
    assert row["internal_current_state"]["micro_state"] == "NORMAL"
    assert row["internal_peak_state"] == "EARLY_ARMED"


def test_external_only_never_carries_trade_authority_or_plan():
    snapshot, _, _ = build_ledger(
        external_state={"events": [
            event("a1", "ABCUSDT", "2026-10-01T11:00:00Z", "2026-10-01T11:00:10Z", price=1.0, move=1.2, alerts=1)
        ]},
        observed_at=datetime(2026, 10, 1, 11, 1, tzinfo=timezone.utc),
    )
    row = snapshot["episodes"][0]
    assert row["decision_authority"] == "NONE"
    assert row["execution_effect"] == "NONE"
    assert row["current_opportunity_id"] is None
    assert row["current_generation_id"] is None
    assert row["current_plan_available"] is None
    assert row["ready_mutation"] is False
    assert row["paper_mutation"] is False
    assert row["telegram_mutation"] is False
    assert row["be_mutation"] is False
    assert row["live_order_change"] is False


def test_external_runner_invokes_bridge_fail_open_without_new_scheduler():
    runner = (ROOT := __import__("pathlib").Path(__file__).resolve().parents[1]) / "scripts/spot_v4_external_intelligence_shadow_v1.py"
    source = runner.read_text(encoding="utf-8")
    assert "run_early_evidence_bridge_fail_open" in source
    assert "spot_v4_early_evidence_bridge_v1.py" in source
    assert '"status": "FAIL_OPEN"' in source
    assert not (ROOT / "ops/systemd/spot-v4-early-evidence-bridge-v1.timer").exists()
    assert not (ROOT / "ops/systemd/spot-v4-early-evidence-bridge-v1.service").exists()


def test_seb2_hemi_pre_opportunity_episode_joins_current_bs_causally():
    external = {"events": [
        event("h1", "HEMIUSDT", "2026-10-01T10:35:09Z", "2026-10-01T10:39:25Z", price=0.00648, move=1.7, alerts=1),
        event("h2", "HEMIUSDT", "2026-10-01T10:50:45Z", "2026-10-01T10:54:32Z", price=0.00656, move=0.6, alerts=2),
        event("h3", "HEMIUSDT", "2026-10-01T11:01:15Z", "2026-10-01T11:09:32Z", price=0.00662, move=0.8, alerts=3),
    ]}
    now = "2026-10-01T12:10:00Z"
    oid = "UO-HEMI"
    snapshot, _, _ = build_ledger(
        external_state=external,
        opportunity_state=opportunity_snapshot(
            evaluated_at=now,
            symbol="HEMIUSDT",
            opportunity_id=oid,
            anchor_at="2026-10-01T12:08:47Z",
            created_at="2026-10-01T12:08:49Z",
        ),
        generation_state=generation_snapshot(
            evaluated_at=now,
            symbol="HEMIUSDT",
            opportunity_id=oid,
            lifecycle_state="WAIT_REQUALIFICATION",
        ),
        qualification_state=qualification_snapshot(
            evaluated_at=now,
            symbol="HEMIUSDT",
            opportunity_id=oid,
            generation_id=None,
        ),
        ready_state=ready_snapshot(
            evaluated_at=now,
            symbol="HEMIUSDT",
            opportunity_id=oid,
            generation_id=None,
        ),
        observed_at=now,
    )
    row = snapshot["episodes"][0]
    assert row["current_bs_present"] is True
    assert row["current_opportunity_id"] == oid
    assert row["current_generation_id"] is None
    assert row["current_bs_join"]["status"] == "JOINED_CURRENT_OPPORTUNITY"
    assert row["current_bs_join"]["relation"] == "EARLY_EVIDENCE_PRECEDES_CURRENT_OPPORTUNITY"
    assert row["current_bs_join"]["pre_opportunity_lead_seconds"] == 4052.0
    assert row["current_bs_status"] == "WAIT_TARGET_EXIT_PLAN"
    assert row["current_blocker"] == "PHASE5_NOT_ENTRYABLE"
    assert row["current_plan_available"] is False
    assert row["current_ready"] is False


def test_seb2_movr_episode_inside_long_lived_opportunity_joins_exact_identity():
    external = {"events": [
        event("m1", "MOVRUSDT", "2026-10-01T04:46:59Z", "2026-10-01T05:10:01Z", price=2.131, move=2.2, alerts=4),
        event("m2", "MOVRUSDT", "2026-10-01T05:04:08Z", "2026-10-01T05:10:01Z", price=2.321, move=1.8, alerts=11),
    ]}
    now = "2026-10-01T05:11:00Z"
    oid = "UO-MOVR"
    snapshot, _, _ = build_ledger(
        external_state=external,
        opportunity_state=opportunity_snapshot(
            evaluated_at=now,
            symbol="MOVRUSDT",
            opportunity_id=oid,
            anchor_at="2026-09-28T18:17:35Z",
            created_at="2026-10-01T04:00:00Z",
            source_class="PURE_BS_ONLY",
        ),
        generation_state=generation_snapshot(
            evaluated_at=now,
            symbol="MOVRUSDT",
            opportunity_id=oid,
            lifecycle_state="WAIT_RETEST_CANDIDATE",
        ),
        observed_at=now,
    )
    row = snapshot["episodes"][0]
    assert row["current_opportunity_id"] == oid
    assert row["current_bs_join"]["relation"] == "EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE"
    assert row["current_bs_join"]["symbol_only_join"] is False
    assert row["current_bs_join"]["outcome_source_read"] is False


def test_seb2_fresh_bs_source_without_symbol_reports_no_current_opportunity():
    now = "2026-10-01T12:00:00Z"
    snapshot, _, _ = build_ledger(
        external_state={"events": [
            event("x", "ABCUSDT", "2026-10-01T11:59:00Z", "2026-10-01T11:59:10Z", price=1.0, move=1.0, alerts=1)
        ]},
        opportunity_state={
            "model": MODULE.OPPORTUNITY_MODEL,
            "evaluated_at": now,
            "opportunities": [],
        },
        observed_at=now,
    )
    row = snapshot["episodes"][0]
    assert row["current_bs_present"] is False
    assert row["current_opportunity_id"] is None
    assert row["current_bs_status"] == "NO_CURRENT_OPPORTUNITY"


def test_seb2_stale_opportunity_source_fails_closed():
    snapshot, _, _ = build_ledger(
        external_state={"events": [
            event("x", "ABCUSDT", "2026-10-01T11:59:00Z", "2026-10-01T11:59:10Z", price=1.0, move=1.0, alerts=1)
        ]},
        opportunity_state=opportunity_snapshot(
            evaluated_at="2026-10-01T11:30:00Z",
            symbol="ABCUSDT",
            opportunity_id="UO-ABC",
            anchor_at="2026-10-01T11:45:00Z",
            created_at="2026-10-01T11:45:00Z",
        ),
        observed_at="2026-10-01T12:00:00Z",
    )
    row = snapshot["episodes"][0]
    assert row["current_bs_present"] is None
    assert row["current_opportunity_id"] is None
    assert row["current_bs_status"] == "CURRENT_OPPORTUNITY_SOURCE_STALE"


def test_seb2_episode_too_far_before_new_opportunity_does_not_bind():
    now = "2026-10-01T12:00:00Z"
    snapshot, _, _ = build_ledger(
        external_state={"events": [
            event("x", "ABCUSDT", "2026-10-01T01:00:00Z", "2026-10-01T01:01:00Z", price=1.0, move=1.0, alerts=1)
        ]},
        opportunity_state=opportunity_snapshot(
            evaluated_at=now,
            symbol="ABCUSDT",
            opportunity_id="UO-NEW",
            anchor_at="2026-10-01T08:00:00Z",
            created_at="2026-10-01T08:00:01Z",
        ),
        observed_at=now,
    )
    row = snapshot["episodes"][0]
    assert row["current_bs_present"] is True
    assert row["current_opportunity_id"] is None
    assert row["current_bs_status"] == "CURRENT_OPPORTUNITY_CAUSAL_RELATION_NOT_PROVEN"


def test_seb2_first_generation_may_bind_recent_precursor():
    now = "2026-10-01T11:00:00Z"
    oid = "UO-ABC"
    gid = "UG-1"
    snapshot, _, _ = build_ledger(
        external_state={"events": [
            event("x", "ABCUSDT", "2026-10-01T09:30:00Z", "2026-10-01T09:30:10Z", price=1.0, move=1.0, alerts=1)
        ]},
        opportunity_state=opportunity_snapshot(
            evaluated_at=now,
            symbol="ABCUSDT",
            opportunity_id=oid,
            anchor_at="2026-10-01T09:00:00Z",
            created_at="2026-10-01T09:00:01Z",
        ),
        generation_state=generation_snapshot(
            evaluated_at=now,
            symbol="ABCUSDT",
            opportunity_id=oid,
            generation_id=gid,
            started_at="2026-10-01T10:00:00Z",
        ),
        qualification_state=qualification_snapshot(
            evaluated_at=now,
            symbol="ABCUSDT",
            opportunity_id=oid,
            generation_id=gid,
        ),
        ready_state=ready_snapshot(
            evaluated_at=now,
            symbol="ABCUSDT",
            opportunity_id=oid,
            generation_id=gid,
        ),
        observed_at=now,
    )
    row = snapshot["episodes"][0]
    assert row["current_generation_id"] == gid
    assert row["current_generation_instance_id"]
    assert row["current_bs_join"]["generation_binding_status"] == "BOUND_EARLY_EVIDENCE_PRECEDES_GENERATION"


def test_seb2_new_generation_cannot_reuse_old_episode_without_post_start_evidence():
    oid = "UO-ABC"
    external = {"events": [
        event("x", "ABCUSDT", "2026-10-01T09:30:00Z", "2026-10-01T09:30:10Z", price=1.0, move=1.0, alerts=1)
    ]}
    first, state, _ = build_ledger(
        external_state=external,
        opportunity_state=opportunity_snapshot(
            evaluated_at="2026-10-01T10:10:00Z",
            symbol="ABCUSDT",
            opportunity_id=oid,
            anchor_at="2026-10-01T09:00:00Z",
            created_at="2026-10-01T09:00:01Z",
        ),
        generation_state=generation_snapshot(
            evaluated_at="2026-10-01T10:10:00Z",
            symbol="ABCUSDT",
            opportunity_id=oid,
            generation_id="UG-1",
            started_at="2026-10-01T10:00:00Z",
        ),
        observed_at="2026-10-01T10:10:00Z",
    )
    assert first["episodes"][0]["current_generation_id"] == "UG-1"

    second, _, _ = build_ledger(
        external_state=external,
        opportunity_state=opportunity_snapshot(
            evaluated_at="2026-10-01T11:10:00Z",
            symbol="ABCUSDT",
            opportunity_id=oid,
            anchor_at="2026-10-01T09:00:00Z",
            created_at="2026-10-01T09:00:01Z",
        ),
        generation_state=generation_snapshot(
            evaluated_at="2026-10-01T11:10:00Z",
            symbol="ABCUSDT",
            opportunity_id=oid,
            generation_id="UG-2",
            started_at="2026-10-01T11:00:00Z",
        ),
        prior_state=state,
        observed_at="2026-10-01T11:10:00Z",
    )
    row = second["episodes"][0]
    assert row["current_opportunity_id"] == oid
    assert row["current_generation_id"] is None
    assert row["current_generation_instance_id"] is None
    assert row["current_bs_join"]["generation_binding_status"] == "NEW_GENERATION_REQUIRES_POST_START_EVIDENCE"


def test_seb2_new_generation_binds_only_after_fresh_post_start_event():
    oid = "UO-ABC"
    first_external = {"events": [
        event("x1", "ABCUSDT", "2026-10-01T10:50:00Z", "2026-10-01T10:50:10Z", price=1.0, move=1.0, alerts=1)
    ]}
    _, state, _ = build_ledger(
        external_state=first_external,
        opportunity_state=opportunity_snapshot(
            evaluated_at="2026-10-01T10:58:00Z",
            symbol="ABCUSDT",
            opportunity_id=oid,
            anchor_at="2026-10-01T09:00:00Z",
            created_at="2026-10-01T09:00:01Z",
        ),
        generation_state=generation_snapshot(
            evaluated_at="2026-10-01T10:58:00Z",
            symbol="ABCUSDT",
            opportunity_id=oid,
            generation_id="UG-1",
            started_at="2026-10-01T10:55:00Z",
        ),
        observed_at="2026-10-01T10:58:00Z",
    )
    second_external = {"events": [
        *first_external["events"],
        event("x2", "ABCUSDT", "2026-10-01T11:05:00Z", "2026-10-01T11:05:10Z", price=1.01, move=0.8, alerts=2),
    ]}
    second, _, _ = build_ledger(
        external_state=second_external,
        opportunity_state=opportunity_snapshot(
            evaluated_at="2026-10-01T11:10:00Z",
            symbol="ABCUSDT",
            opportunity_id=oid,
            anchor_at="2026-10-01T09:00:00Z",
            created_at="2026-10-01T09:00:01Z",
        ),
        generation_state=generation_snapshot(
            evaluated_at="2026-10-01T11:10:00Z",
            symbol="ABCUSDT",
            opportunity_id=oid,
            generation_id="UG-2",
            started_at="2026-10-01T11:00:00Z",
        ),
        prior_state=state,
        observed_at="2026-10-01T11:10:00Z",
    )
    row = second["episodes"][0]
    assert row["current_generation_id"] == "UG-2"
    assert row["current_bs_join"]["generation_binding_status"] == "NEW_GENERATION_BOUND_POST_START_EVIDENCE"


def test_seb2_symbol_only_ready_row_is_not_joined():
    now = "2026-10-01T12:00:00Z"
    oid = "UO-ABC"
    wrong_ready = ready_snapshot(
        evaluated_at=now,
        symbol="ABCUSDT",
        opportunity_id="UO-WRONG",
        generation_id=None,
        plan_status="CANONICAL_READY",
        plan_complete=True,
    )
    snapshot, _, _ = build_ledger(
        external_state={"events": [
            event("x", "ABCUSDT", "2026-10-01T11:50:00Z", "2026-10-01T11:50:10Z", price=1.0, move=1.0, alerts=1)
        ]},
        opportunity_state=opportunity_snapshot(
            evaluated_at=now,
            symbol="ABCUSDT",
            opportunity_id=oid,
            anchor_at="2026-10-01T11:40:00Z",
            created_at="2026-10-01T11:40:01Z",
        ),
        ready_state=wrong_ready,
        observed_at=now,
    )
    row = snapshot["episodes"][0]
    assert row["current_opportunity_id"] == oid
    assert row["current_plan_available"] is False
    assert row["current_ready"] is False
    assert row["current_bs_join"]["ready_join_status"] == "NOT_FOUND"


def test_seb2_future_external_event_is_not_read():
    snapshot, state, changed = build_ledger(
        external_state={"events": [
            event("future", "ABCUSDT", "2026-10-01T12:01:00Z", "2026-10-01T12:01:01Z", price=1.0, move=1.0, alerts=1)
        ]},
        observed_at="2026-10-01T12:00:00Z",
    )
    assert snapshot["episodes"] == []
    assert state["episodes"] == []
    assert changed == []


def test_seb2_changed_opportunity_identity_does_not_silently_reuse_old_binding():
    external = {"events": [
        event("r1", "ABCUSDT", "2026-10-01T10:00:00Z", "2026-10-01T10:00:10Z", price=1.0, move=1.0, alerts=1)
    ]}
    first, state, _ = build_ledger(
        external_state=external,
        opportunity_state=opportunity_snapshot(
            evaluated_at="2026-10-01T10:10:00Z",
            symbol="ABCUSDT",
            opportunity_id="UO-OLD",
            anchor_at="2026-10-01T09:50:00Z",
            created_at="2026-10-01T09:50:01Z",
        ),
        observed_at="2026-10-01T10:10:00Z",
    )
    assert first["episodes"][0]["current_opportunity_id"] == "UO-OLD"

    second, _, _ = build_ledger(
        external_state=external,
        opportunity_state=opportunity_snapshot(
            evaluated_at="2026-10-01T18:10:00Z",
            symbol="ABCUSDT",
            opportunity_id="UO-NEW",
            anchor_at="2026-10-01T18:00:00Z",
            created_at="2026-10-01T18:00:01Z",
        ),
        prior_state=state,
        observed_at="2026-10-01T18:10:00Z",
    )
    row = second["episodes"][0]
    assert row["current_bs_present"] is True
    assert row["current_opportunity_id"] is None
    assert row["current_bs_status"] == "CURRENT_OPPORTUNITY_CAUSAL_RELATION_NOT_PROVEN"
    assert row["bs_binding_history"][-1]["opportunity_id"] == "UO-OLD"
    assert row["bs_binding_history"][-1]["end_reason"] == "CURRENT_OPPORTUNITY_IDENTITY_CHANGED"


def test_seb2_changed_opportunity_can_rebind_only_when_new_relation_is_causal():
    first_external = {"events": [
        event("r1", "ABCUSDT", "2026-10-01T10:00:00Z", "2026-10-01T10:00:10Z", price=1.0, move=1.0, alerts=1)
    ]}
    _, state, _ = build_ledger(
        external_state=first_external,
        opportunity_state=opportunity_snapshot(
            evaluated_at="2026-10-01T10:10:00Z",
            symbol="ABCUSDT",
            opportunity_id="UO-OLD",
            anchor_at="2026-10-01T09:50:00Z",
            created_at="2026-10-01T09:50:01Z",
        ),
        observed_at="2026-10-01T10:10:00Z",
    )
    second_external = {"events": [
        *first_external["events"],
        event("r2", "ABCUSDT", "2026-10-01T10:20:00Z", "2026-10-01T10:20:10Z", price=1.01, move=0.7, alerts=2),
    ]}
    second, _, _ = build_ledger(
        external_state=second_external,
        opportunity_state=opportunity_snapshot(
            evaluated_at="2026-10-01T10:25:00Z",
            symbol="ABCUSDT",
            opportunity_id="UO-NEW",
            anchor_at="2026-10-01T10:15:00Z",
            created_at="2026-10-01T10:15:01Z",
        ),
        prior_state=state,
        observed_at="2026-10-01T10:25:00Z",
    )
    row = second["episodes"][0]
    assert row["current_opportunity_id"] == "UO-NEW"
    assert row["current_bs_join"]["relation"] == "EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE"
    assert row["bs_binding_history"][-1]["opportunity_id"] == "UO-OLD"
    assert row["bs_binding_history"][-1]["end_reason"] == "CURRENT_OPPORTUNITY_IDENTITY_CHANGED_CAUSAL_REBIND"
