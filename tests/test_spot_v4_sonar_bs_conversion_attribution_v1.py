from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from screener_v33.spot_v4.sonar_bs_conversion_attribution_v1 import (
    MODEL,
    MAX_COHORT_SIZE,
    build_conversion_snapshot,
)

ROOT = Path(__file__).resolve().parents[1]
T0 = datetime(2026, 10, 2, 12, 0, tzinfo=UTC)


def iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def bridge_episode(
    episode_id: str,
    symbol: str,
    at: datetime,
    *,
    sonar_state: str = "BUILDING",
    opportunity_id: str | None = None,
    generation_id: str | None = None,
):
    return {
        "episode_id": episode_id,
        "symbol": symbol,
        "bridge_first_seen_at": iso(at),
        "external_first_seen_at": iso(at),
        "internal_detected_now": True,
        "internal_peak_state": sonar_state,
        "internal_current_state": {
            "sonar_state": sonar_state,
            "activity_state": "ACTIVE",
        },
        "external_persistence": {"persistent": True},
        "current_opportunity_id": opportunity_id,
        "current_generation_id": generation_id,
    }


def bridge(*episodes):
    return {
        "model": "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1",
        "schema_version": "1.1.0",
        "episodes": list(episodes),
    }


def forward_state(*rows):
    return {
        "model": "SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1_STATE",
        "schema_version": "1.0.0",
        "activation_watermark": iso(T0 - timedelta(days=1)),
        "registrations": {
            row["registration_identity"]: row
            for row in rows
        },
    }


def fwd(
    episode_id: str,
    symbol: str,
    *,
    resolved: bool = False,
    mfe: float | None = None,
    mae: float | None = None,
    plus4: bool = False,
    plus8: bool = False,
):
    identity = f"{episode_id}|{symbol}"
    return {
        "registration_identity": identity,
        "episode_id": episode_id,
        "symbol": symbol,
        "anchor_price": 1.0,
        "resolved_6h": resolved,
        "max_return_pct": mfe,
        "min_return_pct": mae,
        "detected_then_plus4_6h": plus4,
        "detected_then_plus8_6h": plus8,
        "first_plus4_at": iso(T0 + timedelta(hours=1)) if plus4 else None,
        "first_plus8_at": iso(T0 + timedelta(hours=2)) if plus8 else None,
        "time_to_plus4_min": 60.0 if plus4 else None,
        "time_to_plus8_min": 120.0 if plus8 else None,
    }


def entry(*rows):
    return {
        "model": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1",
        "contexts": list(rows),
    }


def qualification(*rows):
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "contexts": list(rows),
    }


def ready(*rows):
    return {
        "model": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "contexts": list(rows),
    }


def exact_row(symbol: str, oid: str, gid: str, **extra):
    return {
        "symbol": symbol,
        "opportunity_id": oid,
        "generation_id": gid,
        **extra,
    }


def prior():
    return {
        "model": f"{MODEL}_STATE",
        "schema_version": "1.0.0",
        "activation_watermark": iso(T0),
        "registrations": {},
    }


def build(
    episode,
    *,
    forward=None,
    entry_rows=(),
    qualification_rows=(),
    ready_rows=(),
    paper_status=None,
    paper_signal_files=None,
    prior_state=None,
    at=None,
):
    return build_conversion_snapshot(
        bridge_snapshot=bridge(episode),
        forward_state=forward_state(*(forward or [])),
        entry_snapshot=entry(*entry_rows),
        qualification_snapshot=qualification(*qualification_rows),
        ready_snapshot=ready(*ready_rows),
        paper_status=paper_status or {},
        paper_signal_files=paper_signal_files or {},
        prior_state=prior_state if prior_state is not None else prior(),
        evaluated_at=at or T0 + timedelta(minutes=2),
    )


def test_p1_5_first_cycle_freezes_watermark_and_does_not_backfill():
    old = bridge_episode(
        "EE-OLD",
        "OLDUSDT",
        T0 - timedelta(seconds=1),
        sonar_state="ARMED",
    )
    snapshot, state, events = build_conversion_snapshot(
        bridge_snapshot=bridge(old),
        forward_state=forward_state(),
        entry_snapshot=entry(),
        qualification_snapshot=qualification(),
        ready_snapshot=ready(),
        prior_state=None,
        evaluated_at=T0,
    )

    assert snapshot["model"] == MODEL
    assert snapshot["activation_watermark"] == iso(T0)
    assert snapshot["summary"]["cohort_count"] == 0
    assert state["registrations"] == {}
    assert events == []
    assert snapshot["policy"]["historical_backfill_as_forward"] is False
    assert snapshot["policy"]["market_request"] is False


def test_p1_5_exact_chain_reaches_paper_without_symbol_only_join():
    oid = "UO-A"
    gid = "UG-A"
    sid = "BSP-A"
    ep = bridge_episode(
        "EE-A",
        "AAAUSDT",
        T0 + timedelta(minutes=1),
        sonar_state="ARMED",
        opportunity_id=oid,
        generation_id=gid,
    )
    ent = exact_row(
        "AAAUSDT",
        oid,
        gid,
        entry_policy_status="ENTRYABLE_RESEARCH_CANDIDATE",
        evaluated_at=iso(T0 + timedelta(minutes=1)),
        reason_codes=[],
    )
    qual = exact_row(
        "AAAUSDT",
        oid,
        gid,
        qualification_status="QUALIFIED_RESEARCH_CANDIDATE",
        evaluated_at=iso(T0 + timedelta(minutes=1)),
        reason_codes=[],
    )
    rdy = exact_row(
        "AAAUSDT",
        oid,
        gid,
        canonical_ready=True,
        plan_status="CANONICAL_READY",
        signal_id=sid,
        ready_at=iso(T0 + timedelta(minutes=1)),
        evaluated_at=iso(T0 + timedelta(minutes=1)),
        reason_codes=[],
    )
    paper = exact_row(
        "AAAUSDT",
        oid,
        gid,
        signal_id=sid,
        canonical_signal_id=sid,
        admitted_at=iso(T0 + timedelta(minutes=2)),
        fill_at=iso(T0 + timedelta(minutes=3)),
        position_state="OPEN",
    )

    snapshot, _, events = build(
        ep,
        forward=[fwd("EE-A", "AAAUSDT")],
        entry_rows=[ent],
        qualification_rows=[qual],
        ready_rows=[rdy],
        paper_signal_files={sid: paper},
    )

    row = snapshot["rows"][0]
    assert row["furthest_attribution_state"] == "PAPER_ADMITTED"
    assert row["first_sonar_state"] == "ARMED"
    assert row["opportunity_ids_seen"] == [oid]
    assert row["generation_ids_seen"] == [gid]
    assert len(row["chains"]) == 1
    chain = row["chains"][0]
    assert chain["entryable_first_seen_forward_at"] is not None
    assert chain["qualified_first_seen_forward_at"] is not None
    assert chain["canonical_ready_first_seen_forward_at"] is not None
    assert chain["paper_admitted_first_seen_forward_at"] is not None
    assert chain["symbol_only_join"] is False
    assert snapshot["summary"]["paper_admitted_seen_count"] == 1
    assert any(event["event"] == "ATTRIBUTION_STAGE_CHANGED" for event in events)


def test_p1_5_wrong_opportunity_same_symbol_cannot_promote_chain():
    ep = bridge_episode(
        "EE-B",
        "BBBUSDT",
        T0 + timedelta(minutes=1),
        sonar_state="ARMED",
        opportunity_id="UO-CURRENT",
        generation_id="UG-CURRENT",
    )
    wrong = exact_row(
        "BBBUSDT",
        "UO-WRONG",
        "UG-WRONG",
        entry_policy_status="ENTRYABLE_RESEARCH_CANDIDATE",
        qualification_status="QUALIFIED_RESEARCH_CANDIDATE",
        canonical_ready=True,
        plan_status="CANONICAL_READY",
        signal_id="BSP-WRONG",
    )
    snapshot, _, _ = build(
        ep,
        forward=[fwd("EE-B", "BBBUSDT")],
        entry_rows=[wrong],
        qualification_rows=[wrong],
        ready_rows=[wrong],
    )

    row = snapshot["rows"][0]
    assert row["furthest_attribution_state"] == "GENERATION_NOT_ENTRYABLE"
    chain = row["chains"][0]
    assert chain["entryable_first_seen_forward_at"] is None
    assert chain["qualified_first_seen_forward_at"] is None
    assert chain["canonical_ready_first_seen_forward_at"] is None


def test_p1_5_ready_paper_suppression_is_distinct_from_bs_failure():
    oid = "UO-ALGO"
    gid = "UG-ALGO"
    sid = "BSP-ALGO"
    ep = bridge_episode(
        "EE-ALGO",
        "ALGOUSDT",
        T0 + timedelta(minutes=1),
        sonar_state="IGNITION",
        opportunity_id=oid,
        generation_id=gid,
    )
    rdy = exact_row(
        "ALGOUSDT",
        oid,
        gid,
        canonical_ready=True,
        plan_status="CANONICAL_READY",
        signal_id=sid,
    )
    paper_status = {
        "rejected": [
            {
                "signal_id": sid,
                "symbol": "ALGOUSDT",
                "reasons": ["SONAR_ACTION_NOT_ENTRY", "SONAR_NOT_ACTIONABLE"],
            }
        ]
    }

    snapshot, _, _ = build(
        ep,
        forward=[fwd("EE-ALGO", "ALGOUSDT", resolved=True, mfe=2.1, mae=-0.6)],
        ready_rows=[rdy],
        paper_status=paper_status,
    )

    row = snapshot["rows"][0]
    assert row["furthest_attribution_state"] == "READY_PAPER_SUPPRESSED"
    chain = row["chains"][0]
    assert chain["paper_suppression_reasons"] == [
        "SONAR_ACTION_NOT_ENTRY",
        "SONAR_NOT_ACTIONABLE",
    ]
    assert snapshot["summary"]["paper_suppressed_seen_count"] == 1
    assert row["resolved_6h_attribution_state"] == "READY_PAPER_SUPPRESSED"


def test_p1_5_resolution_attribution_is_frozen_even_if_later_converts():
    oid = "UO-C"
    gid = "UG-C"
    sid = "BSP-C"
    ep = bridge_episode(
        "EE-C",
        "CCCUSDT",
        T0 + timedelta(minutes=1),
        sonar_state="ARMED",
        opportunity_id=oid,
        generation_id=gid,
    )

    snap1, state1, _ = build(
        ep,
        forward=[fwd("EE-C", "CCCUSDT", resolved=True, mfe=5.0, mae=-1.0, plus4=True)],
        prior_state=prior(),
        at=T0 + timedelta(hours=6, minutes=2),
    )
    assert snap1["rows"][0]["resolved_6h_attribution_state"] == "GENERATION_NOT_ENTRYABLE"

    ent = exact_row(
        "CCCUSDT", oid, gid, entry_policy_status="ENTRYABLE_RESEARCH_CANDIDATE"
    )
    qual = exact_row(
        "CCCUSDT", oid, gid, qualification_status="QUALIFIED_RESEARCH_CANDIDATE"
    )
    rdy = exact_row(
        "CCCUSDT",
        oid,
        gid,
        canonical_ready=True,
        plan_status="CANONICAL_READY",
        signal_id=sid,
    )
    paper = exact_row(
        "CCCUSDT",
        oid,
        gid,
        signal_id=sid,
        canonical_signal_id=sid,
        position_state="READY",
    )

    snap2, _, _ = build(
        ep,
        forward=[fwd("EE-C", "CCCUSDT", resolved=True, mfe=6.0, mae=-1.0, plus4=True)],
        entry_rows=[ent],
        qualification_rows=[qual],
        ready_rows=[rdy],
        paper_signal_files={sid: paper},
        prior_state=state1,
        at=T0 + timedelta(hours=7),
    )
    row = snap2["rows"][0]
    assert row["furthest_attribution_state"] == "PAPER_ADMITTED"
    assert row["resolved_6h_attribution_state"] == "GENERATION_NOT_ENTRYABLE"


def test_p1_5_reuses_seb_outcome_without_market_request():
    ep = bridge_episode(
        "EE-D",
        "DDDUSDT",
        T0 + timedelta(minutes=1),
        sonar_state="BUILDING",
    )
    snapshot, _, _ = build(
        ep,
        forward=[
            fwd(
                "EE-D",
                "DDDUSDT",
                resolved=True,
                mfe=9.2,
                mae=-0.8,
                plus4=True,
                plus8=True,
            )
        ],
    )
    row = snapshot["rows"][0]
    assert row["outcome"]["source_model"] == "SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1"
    assert row["outcome"]["reference"] == "SEB_EXTERNAL_EPISODE_ANCHOR"
    assert row["outcome"]["mfe_pct"] == 9.2
    assert row["outcome"]["mae_pct"] == -0.8
    assert row["outcome"]["plus4_within_6h"] is True
    assert row["outcome"]["plus8_within_6h"] is True
    assert snapshot["authority"]["changes_sonar_threshold"] is False
    assert snapshot["authority"]["ready_mutation"] is False
    assert snapshot["authority"]["paper_mutation"] is False


def test_p1_5_cohort_is_bounded_and_hook_reuses_existing_scheduler():
    episodes = [
        bridge_episode(
            f"EE-{idx:03d}",
            f"C{idx:03d}USDT",
            T0 + timedelta(seconds=idx + 1),
            sonar_state="ARMED",
        )
        for idx in range(MAX_COHORT_SIZE + 5)
    ]
    snapshot, _, _ = build_conversion_snapshot(
        bridge_snapshot=bridge(*episodes),
        forward_state=forward_state(),
        entry_snapshot=entry(),
        qualification_snapshot=qualification(),
        ready_snapshot=ready(),
        prior_state=prior(),
        evaluated_at=T0 + timedelta(minutes=5),
    )
    assert snapshot["summary"]["cohort_count"] == MAX_COHORT_SIZE
    assert snapshot["summary"]["cohort_full"] is True

    text = (ROOT / "scripts/spot_v4_external_intelligence_shadow_v1.py").read_text(
        encoding="utf-8"
    )
    assert "def run_sonar_bs_conversion_attribution_fail_open()" in text
    assert "spot_v4_sonar_bs_conversion_attribution_v1.py" in text
    assert "SONAR_BS_CONVERSION_ATTRIBUTION=" in text
    assert "SKIP_UPSTREAM_FORWARD_VALIDATION_NOT_PASS" in text
