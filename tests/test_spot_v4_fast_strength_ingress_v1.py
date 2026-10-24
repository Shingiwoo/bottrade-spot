from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.fast_strength_ingress_v1 import (
    build_fast_strength_ingress,
)
from screener_v33.spot_v4.unified_opportunity_v1 import build_registry


NOW = datetime(2026, 9, 28, 6, 15, tzinfo=UTC)


def sonar(symbol="MARSCOINUSDT", *, state="BUILDING", activity="SECOND_LEG", score=34, major="PRE_HYPER_WATCH", at=NOW):
    return {
        "evaluated_at": at.isoformat(),
        "rows": [
            {
                "symbol": symbol,
                "sonar_state": state,
                "activity_state": activity,
                "attention_score": score,
                "major_mover_state": major,
            }
        ],
    }


def micro(symbol="MARSCOINUSDT", *, state="EARLY_ARMED", persistent=True, at=NOW):
    return {
        "evaluated_at": at.isoformat(),
        "rows": [
            {
                "symbol": symbol,
                "micro_state": state,
                "price": 0.1368,
                "persistence_5m": {"persistent_up": persistent},
            }
        ],
    }


def fresh(symbol="MARSCOINUSDT", *, rank=1, change=9.7, at=NOW):
    return {
        "metadata": {
            "model": "FRESH_ROTATION_TOP10_V1_2",
            "captured_at_utc": at.isoformat(),
        },
        "candidates": [],
        "market_movers": {
            "rank_index": {
                symbol: {
                    "gainer_rank_1h": rank,
                    "gainer_rank_4h": rank,
                    "change_1h_pct": change,
                    "change_4h_pct": change,
                }
            }
        },
    }


def pure_empty():
    return {
        "model": "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1",
        "observed_at": NOW.isoformat(),
        "candidates": [],
    }


def test_mars_like_current_strength_opens_stable_fast_episode():
    snap, state, events = build_fast_strength_ingress(
        sonar_payload=sonar(),
        micro_payload=micro(),
        fresh_rotation=fresh(),
        evaluated_at=NOW,
    )
    assert snap["counts"]["active"] == 1
    row = snap["rows"][0]
    assert row["symbol"] == "MARSCOINUSDT"
    assert row["episode_id"].startswith("FSI-")
    assert "MICRO_EARLY_ARMED" in row["reason_codes"]
    assert "SONAR_CURRENT_STRENGTH_ACTIVE" in row["reason_codes"]
    assert "MARKET_MOVER_TOP10_STRENGTH" in row["reason_codes"]
    assert len(events) == 1

    later_at = NOW + timedelta(minutes=5)
    later, later_state, later_events = build_fast_strength_ingress(
        sonar_payload=sonar(at=later_at),
        micro_payload=micro(at=later_at),
        fresh_rotation=fresh(at=later_at),
        prior_state=state,
        evaluated_at=later_at,
    )
    assert later["rows"][0]["episode_id"] == row["episode_id"]
    assert later_state["contexts"]["MARSCOINUSDT"]["episode_seq"] == 1
    assert later_events == []



def test_stale_strength_sources_cannot_mint_fresh_episode():
    stale_at = NOW - timedelta(minutes=31)
    snap, _, events = build_fast_strength_ingress(
        sonar_payload=sonar(at=stale_at),
        micro_payload=micro(at=stale_at),
        fresh_rotation=fresh(at=stale_at),
        evaluated_at=NOW,
    )
    assert snap["counts"]["active"] == 0
    assert snap["rows"] == []
    assert events == []
    assert snap["source_freshness"]["sonar"]["status"] == "STALE"
    assert snap["source_freshness"]["micro"]["status"] == "STALE"
    assert snap["source_freshness"]["fresh_rotation"]["status"] == "STALE"

def test_plain_top_gainer_without_sonar_or_micro_strength_does_not_ingress():
    snap, _, _ = build_fast_strength_ingress(
        sonar_payload=sonar(state="NORMAL", activity="NORMAL", score=0, major="NONE"),
        micro_payload=micro(state="NORMAL", persistent=False),
        fresh_rotation=fresh(rank=1, change=12.0),
        evaluated_at=NOW,
    )
    assert snap["counts"]["active"] == 0
    assert snap["rows"] == []



def test_plain_sonar_current_strength_alone_does_not_ingress():
    snap, _, _ = build_fast_strength_ingress(
        sonar_payload=sonar(major="NONE"),
        micro_payload=micro(state="NORMAL", persistent=False),
        fresh_rotation=fresh(rank=200, change=-1.0),
        evaluated_at=NOW,
    )
    assert snap["counts"]["active"] == 0


def test_plain_micro_early_armed_alone_does_not_ingress():
    snap, _, _ = build_fast_strength_ingress(
        sonar_payload=sonar(state="NORMAL", activity="NORMAL", score=0, major="NONE"),
        micro_payload=micro(state="EARLY_ARMED", persistent=False),
        fresh_rotation=fresh(rank=200, change=-1.0),
        evaluated_at=NOW,
    )
    assert snap["counts"]["active"] == 0


def test_micro_plus_sonar_confirmation_ingresses_without_top10():
    snap, _, _ = build_fast_strength_ingress(
        sonar_payload=sonar(major="NONE"),
        micro_payload=micro(state="EARLY_ARMED", persistent=False),
        fresh_rotation=fresh(rank=200, change=-1.0),
        evaluated_at=NOW,
    )
    assert snap["counts"]["active"] == 1
    assert snap["rows"][0]["current_strength"]["ingress_path"] == "MICRO_SONAR_CONFIRMED"


def test_top10_plus_persistence_confirmation_ingresses():
    snap, _, _ = build_fast_strength_ingress(
        sonar_payload=sonar(state="NORMAL", activity="NORMAL", score=0, major="NONE"),
        micro_payload=micro(state="NORMAL", persistent=True),
        fresh_rotation=fresh(rank=1, change=5.0),
        evaluated_at=NOW,
    )
    assert snap["counts"]["active"] == 1
    assert snap["rows"][0]["current_strength"]["ingress_path"] == "MARKET_MOVER_CONFIRMED"


def test_major_mover_precursor_can_ingress_without_top10_or_micro_sonar_pair():
    snap, _, _ = build_fast_strength_ingress(
        sonar_payload=sonar(
            state="NORMAL",
            activity="NORMAL",
            score=0,
            major="PRE_HYPER_WATCH",
        ),
        micro_payload=micro(state="NORMAL", persistent=False),
        fresh_rotation=fresh(rank=200, change=-1.0),
        evaluated_at=NOW,
    )
    assert snap["counts"]["active"] == 1
    assert snap["rows"][0]["current_strength"]["ingress_path"] == "MAJOR_MOVER_PRECURSOR"

def test_reactivation_opens_new_fast_episode():
    first, state, _ = build_fast_strength_ingress(
        sonar_payload=sonar(),
        micro_payload=micro(),
        fresh_rotation=fresh(),
        evaluated_at=NOW,
    )
    first_id = first["rows"][0]["episode_id"]

    off_at = NOW + timedelta(minutes=5)
    _, off_state, off_events = build_fast_strength_ingress(
        sonar_payload=sonar(state="NORMAL", activity="NORMAL", score=0, major="NONE", at=off_at),
        micro_payload=micro(state="NORMAL", persistent=False, at=off_at),
        fresh_rotation=fresh(rank=200, change=-1.0, at=off_at),
        prior_state=state,
        evaluated_at=off_at,
    )
    assert any(e["event"] == "FAST_STRENGTH_EPISODE_CLOSED" for e in off_events)

    second_at = NOW + timedelta(minutes=10)
    second, _, _ = build_fast_strength_ingress(
        sonar_payload=sonar(at=second_at),
        micro_payload=micro(at=second_at),
        fresh_rotation=fresh(at=second_at),
        prior_state=off_state,
        evaluated_at=second_at,
    )
    assert second["rows"][0]["episode_id"] != first_id
    assert second["rows"][0]["episode_seq"] == 2


def test_fast_strength_episode_forces_fresh_unified_opportunity_identity():
    first_ingress, ingress_state, _ = build_fast_strength_ingress(
        sonar_payload=sonar(symbol="JSTUSDT"),
        micro_payload=micro(symbol="JSTUSDT"),
        fresh_rotation=fresh(symbol="JSTUSDT"),
        evaluated_at=NOW,
    )
    first = build_registry(
        pure_snapshot=pure_empty(),
        fresh_snapshot=fresh(symbol="JSTUSDT"),
        fast_strength_snapshot=first_ingress,
        evaluated_at=NOW,
    )
    row1 = first["opportunities"][0]
    assert row1["fast_strength_active"] is True
    assert "FAST_STRENGTH" in row1["sources"]
    first_opp = row1["opportunity_id"]

    off_at = NOW + timedelta(minutes=5)
    _, off_state, _ = build_fast_strength_ingress(
        sonar_payload=sonar(symbol="JSTUSDT", state="NORMAL", activity="NORMAL", score=0, major="NONE", at=off_at),
        micro_payload=micro(symbol="JSTUSDT", state="NORMAL", persistent=False, at=off_at),
        fresh_rotation=fresh(symbol="JSTUSDT", rank=200, change=-1, at=off_at),
        prior_state=ingress_state,
        evaluated_at=off_at,
    )
    second_at = NOW + timedelta(minutes=10)
    second_ingress, _, _ = build_fast_strength_ingress(
        sonar_payload=sonar(symbol="JSTUSDT", at=second_at),
        micro_payload=micro(symbol="JSTUSDT", at=second_at),
        fresh_rotation=fresh(symbol="JSTUSDT", at=second_at),
        prior_state=off_state,
        evaluated_at=second_at,
    )
    second = build_registry(
        pure_snapshot={
            **pure_empty(),
            "observed_at": (NOW + timedelta(minutes=10)).isoformat(),
        },
        fresh_snapshot={
            **fresh(symbol="JSTUSDT"),
            "metadata": {
                "model": "FRESH_ROTATION_TOP10_V1_2",
                "captured_at_utc": (NOW + timedelta(minutes=10)).isoformat(),
            },
        },
        fast_strength_snapshot=second_ingress,
        prior_state=first,
        evaluated_at=NOW + timedelta(minutes=10),
    )
    row2 = second["opportunities"][0]
    assert row2["opportunity_id"] != first_opp
    assert row2["episode_index"] == row1["episode_index"] + 1
    assert row2["identity_reason"] == "FAST_STRENGTH_EPISODE_CHANGED"
    assert row2["source_class"] == "FAST_STRENGTH_ONLY"


def test_sonar_forward_rank_prioritizes_evidence_without_changing_admission():
    now = NOW
    sonar_payload = {
        "evaluated_at": now.isoformat(),
        "rows": [
            {
                "symbol": "AAAAUSDT",
                "sonar_state": "BUILDING",
                "activity_state": "ACTIVE",
                "attention_score": 40,
                "major_mover_state": "NONE",
                "evidence_flags": [
                    "SOURCE_OVERLAP", "WINDOW_ALIGNED_UP",
                    "MICRO_PERSISTENCE_UP_5M", "MICRO_RANK_ACCEL_1M",
                ],
            },
            {
                "symbol": "BBBBUSDT",
                "sonar_state": "BUILDING",
                "activity_state": "ACTIVE",
                "attention_score": 50,
                "major_mover_state": "NONE",
                "evidence_flags": [],
            },
        ],
    }
    micro_payload = {
        "evaluated_at": now.isoformat(),
        "rows": [
            {"symbol": s, "micro_state": "EARLY_ARMED", "price": 1.0}
            for s in ("AAAAUSDT", "BBBBUSDT")
        ],
    }
    fresh_payload = {
        "metadata": {"captured_at_utc": now.isoformat()},
        "market_movers": {"rank_index": {}},
    }
    snap, state, events = build_fast_strength_ingress(
        sonar_payload=sonar_payload,
        micro_payload=micro_payload,
        fresh_rotation=fresh_payload,
        evaluated_at=now,
    )
    assert snap["counts"]["active"] == 2
    assert len(events) == 2
    assert set(state["contexts"]) == {"AAAAUSDT", "BBBBUSDT"}
    assert [r["symbol"] for r in snap["rows"]] == ["AAAAUSDT", "BBBBUSDT"]
    assert snap["rows"][0]["current_strength"]["attention_score"] == 40
    assert snap["rows"][1]["current_strength"]["attention_score"] == 50
    assert snap["rows"][0]["current_strength"]["calibrated_rank_score"] == 70
    assert snap["rows"][1]["current_strength"]["calibrated_rank_score"] == 50
    assert snap["ranking_affects_admission"] is False
    assert all(r["ready_mutation"] is False and r["paper_mutation"] is False for r in snap["rows"])
    assert all(r["live_order_change"] is False for r in snap["rows"])

    stale_payload = {**sonar_payload, "evaluated_at": (now - timedelta(minutes=11)).isoformat()}
    stale, _, _ = build_fast_strength_ingress(
        sonar_payload=stale_payload,
        micro_payload=micro_payload,
        fresh_rotation=fresh_payload,
        evaluated_at=now,
    )
    assert stale["counts"]["active"] == 0
    assert stale["source_freshness"]["sonar"]["status"] == "STALE"
