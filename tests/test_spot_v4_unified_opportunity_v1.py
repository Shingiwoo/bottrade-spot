from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.unified_opportunity_v1 import (
    MODEL,
    build_registry,
    classify_changes,
)


NOW = datetime(2026, 9, 22, 2, 15, tzinfo=UTC)


def pure_snapshot(*rows, observed_at=None):
    observed_at = observed_at or (NOW - timedelta(minutes=2))
    return {
        "model": "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1",
        "schema_version": "1.0.0",
        "observed_at": observed_at.isoformat(),
        "candidates": list(rows),
    }


def fresh_snapshot(*rows, captured_at=None):
    captured_at = captured_at or (NOW - timedelta(minutes=4))
    return {
        "metadata": {
            "model": "FRESH_ROTATION_TOP10_V1_2",
            "schema_version": "1.2.0",
            "captured_at_utc": captured_at.isoformat(),
        },
        "candidates": list(rows),
    }


def test_unifies_selected_pure_and_fresh_without_ready_authority():
    state = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "AAAUSDT",
                "selected": True,
                "rank": 1,
                "first_discovered_at": (NOW - timedelta(hours=1)).isoformat(),
                "checkpoint_price": 1.0,
            },
            {
                "symbol": "BBBUsdt",
                "selected": False,
                "rank": 99,
                "first_discovered_at": (NOW - timedelta(hours=2)).isoformat(),
            },
        ),
        fresh_snapshot=fresh_snapshot(
            {"symbol": "BBBUSDT", "price": 2.0, "total_score": 70},
            {"symbol": "CCCUSDT", "price": 3.0, "total_score": 69},
        ),
        evaluated_at=NOW,
    )
    assert state["model"] == MODEL
    assert state["counts"]["pure_bs_selected"] == 1
    assert state["counts"]["fresh_rotation_top10"] == 2
    assert state["counts"]["union"] == 3
    assert state["counts"]["both"] == 0
    assert state["counts"]["pure_bs_only"] == 1
    assert state["counts"]["fresh_rotation_only"] == 2
    assert state["counts"]["lineage_records"] == 3
    assert {x["symbol"] for x in state["opportunities"]} == {
        "AAAUSDT",
        "BBBUSDT",
        "CCCUSDT",
    }
    assert all(x["decision_authority"] == "NONE" for x in state["opportunities"])
    assert state["ready_mutation"] is False
    assert state["strategy_mutation"] is False


def test_overlap_is_one_opportunity_with_two_provenance_sources():
    state = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "SEIUSDT",
                "selected": True,
                "rank": 10,
                "first_discovered_at": (NOW - timedelta(hours=3)).isoformat(),
                "checkpoint_price": 0.05,
            }
        ),
        fresh_snapshot=fresh_snapshot(
            {"symbol": "SEIUSDT", "price": 0.051, "total_score": 72}
        ),
        evaluated_at=NOW,
    )
    row = state["opportunities"][0]
    assert row["source_class"] == "BOTH"
    assert row["sources"] == ["FRESH_ROTATION", "PURE_BS"]
    assert row["first_seen_at"] == (NOW - timedelta(hours=3)).isoformat()
    assert row["pure_bs_first_seen_at"] == (NOW - timedelta(hours=3)).isoformat()
    assert row["fresh_rotation_first_seen_at"] == (NOW - timedelta(minutes=4)).isoformat()
    assert row["opportunity_id_created_at"] == NOW.isoformat()
    assert row["episode_index"] == 1
    assert len(row["source_provenance"]) == 2


def test_prior_opportunity_identity_does_not_churn_when_source_changes():
    first = build_registry(
        pure_snapshot=pure_snapshot(),
        fresh_snapshot=fresh_snapshot({"symbol": "ONEUSDT", "price": 0.004}),
        evaluated_at=NOW,
    )
    second = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "ONEUSDT",
                "selected": True,
                "rank": 3,
                "first_discovered_at": (NOW - timedelta(hours=10)).isoformat(),
            }
        ),
        fresh_snapshot=fresh_snapshot({"symbol": "ONEUSDT", "price": 0.0041}),
        prior_state=first,
        evaluated_at=NOW + timedelta(minutes=1),
    )
    assert second["opportunities"][0]["opportunity_id"] == first["opportunities"][0]["opportunity_id"]
    events = classify_changes(first, second)
    assert events[0]["event"] == "SOURCE_PROVENANCE_CHANGED"


def test_stale_source_fails_closed():
    stale = fresh_snapshot({"symbol": "AAAUSDT"})
    stale["metadata"]["captured_at_utc"] = (NOW - timedelta(hours=2)).isoformat()
    try:
        build_registry(
            pure_snapshot=pure_snapshot(),
            fresh_snapshot=stale,
            evaluated_at=NOW,
        )
    except ValueError as exc:
        assert str(exc) == "FRESH_ROTATION_SOURCE_STALE"
    else:
        raise AssertionError("expected FRESH_ROTATION_SOURCE_STALE")


def test_unselected_pure_symbol_is_not_admitted_by_pure_source():
    state = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "AAAUSDT",
                "selected": False,
                "rank": 61,
                "first_discovered_at": NOW.isoformat(),
            }
        ),
        fresh_snapshot=fresh_snapshot(),
        evaluated_at=NOW,
    )
    assert state["counts"]["union"] == 0



def test_fresh_reentry_within_identity_grace_preserves_opportunity_id():
    first = build_registry(
        pure_snapshot=pure_snapshot(),
        fresh_snapshot=fresh_snapshot({"symbol": "OPNUSDT", "price": 1.0}),
        evaluated_at=NOW,
        reentry_reset_hours=24.0,
    )
    absent_at = NOW + timedelta(hours=2)
    absent = build_registry(
        pure_snapshot=pure_snapshot(observed_at=absent_at - timedelta(minutes=1)),
        fresh_snapshot=fresh_snapshot(captured_at=absent_at - timedelta(minutes=1)),
        prior_state=first,
        evaluated_at=absent_at,
        reentry_reset_hours=24.0,
    )
    assert absent["opportunities"] == []

    reappear_at = NOW + timedelta(hours=6)
    reappeared = build_registry(
        pure_snapshot=pure_snapshot(observed_at=reappear_at - timedelta(minutes=1)),
        fresh_snapshot=fresh_snapshot(
            {"symbol": "OPNUSDT", "price": 1.1},
            captured_at=reappear_at - timedelta(minutes=1),
        ),
        prior_state=absent,
        evaluated_at=reappear_at,
        reentry_reset_hours=24.0,
    )
    row = reappeared["opportunities"][0]
    assert row["opportunity_id"] == first["opportunities"][0]["opportunity_id"]
    assert row["episode_index"] == 1
    assert row["identity_event"] == "OPPORTUNITY_REAPPEARED"
    assert row["fresh_rotation_first_seen_at"] == first["opportunities"][0]["fresh_rotation_first_seen_at"]
    events = classify_changes(absent, reappeared)
    assert events[0]["event"] == "OPPORTUNITY_REAPPEARED"


def test_fresh_reentry_after_identity_gap_mints_new_episode():
    first = build_registry(
        pure_snapshot=pure_snapshot(),
        fresh_snapshot=fresh_snapshot({"symbol": "ZKCUSDT", "price": 1.0}),
        evaluated_at=NOW,
        reentry_reset_hours=24.0,
    )
    absent_at = NOW + timedelta(hours=1)
    absent = build_registry(
        pure_snapshot=pure_snapshot(observed_at=absent_at - timedelta(minutes=1)),
        fresh_snapshot=fresh_snapshot(captured_at=absent_at - timedelta(minutes=1)),
        prior_state=first,
        evaluated_at=absent_at,
        reentry_reset_hours=24.0,
    )
    reappear_at = NOW + timedelta(hours=30)
    second = build_registry(
        pure_snapshot=pure_snapshot(observed_at=reappear_at - timedelta(minutes=1)),
        fresh_snapshot=fresh_snapshot(
            {"symbol": "ZKCUSDT", "price": 1.2},
            captured_at=reappear_at - timedelta(minutes=1),
        ),
        prior_state=absent,
        evaluated_at=reappear_at,
        reentry_reset_hours=24.0,
    )
    a = first["opportunities"][0]
    b = second["opportunities"][0]
    assert b["opportunity_id"] != a["opportunity_id"]
    assert b["episode_index"] == 2
    assert b["identity_event"] == "OPPORTUNITY_CREATED"
    assert b["identity_reason"] == "REENTRY_GAP_EXCEEDED"


def test_pure_native_episode_change_mints_new_id_even_with_short_gap():
    first_seen = NOW - timedelta(hours=4)
    first = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "ONEUSDT",
                "selected": True,
                "rank": 3,
                "first_discovered_at": first_seen.isoformat(),
            }
        ),
        fresh_snapshot=fresh_snapshot(),
        evaluated_at=NOW,
    )
    absent_at = NOW + timedelta(hours=1)
    absent = build_registry(
        pure_snapshot=pure_snapshot(observed_at=absent_at - timedelta(minutes=1)),
        fresh_snapshot=fresh_snapshot(captured_at=absent_at - timedelta(minutes=1)),
        prior_state=first,
        evaluated_at=absent_at,
    )
    reappear_at = NOW + timedelta(hours=2)
    second_seen = reappear_at - timedelta(minutes=20)
    second = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "ONEUSDT",
                "selected": True,
                "rank": 2,
                "first_discovered_at": second_seen.isoformat(),
            },
            observed_at=reappear_at - timedelta(minutes=1),
        ),
        fresh_snapshot=fresh_snapshot(captured_at=reappear_at - timedelta(minutes=1)),
        prior_state=absent,
        evaluated_at=reappear_at,
    )
    a = first["opportunities"][0]
    b = second["opportunities"][0]
    assert b["opportunity_id"] != a["opportunity_id"]
    assert b["episode_index"] == 2
    assert b["identity_reason"] == "PURE_NATIVE_EPISODE_CHANGED"
    assert b["pure_bs_first_seen_at"] == second_seen.isoformat()


def test_identity_grace_is_not_a_trading_timeout():
    state = build_registry(
        pure_snapshot=pure_snapshot(),
        fresh_snapshot=fresh_snapshot({"symbol": "AAAUSDT", "price": 1.0}),
        evaluated_at=NOW,
        reentry_reset_hours=24.0,
    )
    assert state["identity_policy"]["reentry_reset_hours"] == 24.0
    assert state["identity_policy"]["reentry_timeout_is_trading_timeout"] is False
    assert state["identity_policy"]["retroactive_history_reconstruction"] is False



def test_pure_native_episode_change_mints_new_id_without_union_gap():
    first_seen = NOW - timedelta(hours=4)
    first = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "SEIUSDT",
                "selected": True,
                "rank": 4,
                "first_discovered_at": first_seen.isoformat(),
            }
        ),
        fresh_snapshot=fresh_snapshot(),
        evaluated_at=NOW,
    )
    next_at = NOW + timedelta(minutes=5)
    second_seen = next_at - timedelta(minutes=2)
    second = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "SEIUSDT",
                "selected": True,
                "rank": 2,
                "first_discovered_at": second_seen.isoformat(),
            },
            observed_at=next_at - timedelta(minutes=1),
        ),
        fresh_snapshot=fresh_snapshot(captured_at=next_at - timedelta(minutes=1)),
        prior_state=first,
        evaluated_at=next_at,
    )
    a = first["opportunities"][0]
    b = second["opportunities"][0]
    assert b["opportunity_id"] != a["opportunity_id"]
    assert b["episode_index"] == 2
    assert b["identity_reason"] == "PURE_NATIVE_EPISODE_CHANGED"



def test_source_union_has_no_implicit_score_fusion_and_rank_deltas_are_observational():
    first = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "TKOUSDT",
                "selected": True,
                "rank": 10,
                "first_discovered_at": (NOW - timedelta(hours=3)).isoformat(),
            }
        ),
        fresh_snapshot=fresh_snapshot(
            {"symbol": "TKOUSDT", "price": 1.0, "total_score": 80}
        ),
        evaluated_at=NOW,
    )
    next_at = NOW + timedelta(minutes=5)
    pure2 = pure_snapshot(
        {
            "symbol": "TKOUSDT",
            "selected": True,
            "rank": 5,
            "first_discovered_at": (NOW - timedelta(hours=3)).isoformat(),
        },
        observed_at=next_at - timedelta(minutes=1),
    )
    fresh2 = fresh_snapshot(
        {"symbol": "TKOUSDT", "price": 1.01, "total_score": 82},
        captured_at=next_at - timedelta(minutes=1),
    )
    second = build_registry(
        pure_snapshot=pure2,
        fresh_snapshot=fresh2,
        prior_state=first,
        evaluated_at=next_at,
    )

    policy = second["source_combination_policy"]
    assert policy["mode"] == "SOURCE_PRESERVING_UNION_NO_SCORE_FUSION"
    assert policy["unified_priority_score_authority"] == "NONE"
    assert policy["overlap_bonus"] is False
    row = second["opportunities"][0]
    assert row["source_class"] == "BOTH"
    assert row["pure_bs_rank_delta"] == 5
    assert row["fresh_rotation_rank_delta"] == 0
    assert row["rank_delta_semantics"] == "OLD_RANK_MINUS_NEW_RANK_POSITIVE_STRENGTHENED"
    assert second["counts"]["rank_changed_count"] == 1
    assert second["rank_change_telemetry"][0]["decision_authority"] == "NONE"


def test_valid_empty_union_is_not_upstream_fail_closed():
    state = build_registry(
        pure_snapshot=pure_snapshot(),
        fresh_snapshot=fresh_snapshot(),
        evaluated_at=NOW,
    )
    assert state["counts"]["union"] == 0
    policy = state["empty_union_policy"]
    assert policy["valid_empty_union"] is True
    assert policy["valid_empty_reason"] == "BOTH_SOURCES_FRESH_ZERO_ELIGIBLE"
    assert policy["upstream_fail_closed_writes_empty_state"] is False
    assert policy["downstream_on_upstream_fail_closed"] == "SKIP"


def test_pure_refresh_age_gap_is_explicit_tolerance_not_setup_age():
    pure = pure_snapshot()
    pure["tracker_refresh_max_age_minutes"] = 12.0
    state = build_registry(
        pure_snapshot=pure,
        fresh_snapshot=fresh_snapshot(),
        evaluated_at=NOW,
        pure_max_age_minutes=20.0,
    )
    freshness = state["source_freshness"]
    assert freshness["pure_tracker_refresh_max_age_minutes"] == 12.0
    assert freshness["pure_refresh_to_registry_tolerance_minutes"] == 8.0
    assert freshness["pure_age_semantics"] == "REGISTRY_ACCEPTANCE_ENVELOPE_AFTER_REFRESH"


def test_current_first_seen_scope_is_explicit_episode_not_historical_discovery():
    first_seen = NOW - timedelta(hours=4)
    state = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "TREEUSDT",
                "selected": True,
                "rank": 1,
                "first_discovered_at": first_seen.isoformat(),
            }
        ),
        fresh_snapshot=fresh_snapshot(),
        evaluated_at=NOW,
    )
    row = state["opportunities"][0]
    assert row["first_seen_at"] == first_seen.isoformat()
    assert row["first_seen_scope"] == "CURRENT_OPPORTUNITY_EPISODE"
    assert state["identity_policy"]["current_first_seen_scope"] == (
        "CURRENT_OPPORTUNITY_EPISODE"
    )
    assert state["identity_policy"]["retroactive_history_reconstruction"] is False


def test_leaving_current_union_is_reason_coded_and_emits_exact_episode_exit_event():
    first_seen = NOW - timedelta(hours=4)
    first = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "BMTUSDT",
                "selected": True,
                "rank": 2,
                "first_discovered_at": first_seen.isoformat(),
            }
        ),
        fresh_snapshot=fresh_snapshot(),
        evaluated_at=NOW,
    )
    later = NOW + timedelta(minutes=5)
    second = build_registry(
        pure_snapshot=pure_snapshot(
            {
                "symbol": "BMTUSDT",
                "selected": False,
                "rank": 99,
                "first_discovered_at": first_seen.isoformat(),
            },
            observed_at=later - timedelta(minutes=1),
        ),
        fresh_snapshot=fresh_snapshot(captured_at=later - timedelta(minutes=1)),
        prior_state=first,
        evaluated_at=later,
    )

    assert second["opportunities"] == []
    record = next(
        row
        for row in second["identity_lineage"]["records"]
        if row["symbol"] == "BMTUSDT"
    )
    assert record["membership_state"] == "INACTIVE_HISTORICAL"
    assert record["membership_transition"] == "LEFT_CURRENT_UNION"
    assert record["opportunity_id"] == first["opportunities"][0]["opportunity_id"]
    assert record["last_exit_at"] == later.isoformat()
    assert record["last_exit_reason_codes"] == ["PURE_BS_NOT_SELECTED_CURRENT"]
    assert record["current_absence_reason_codes"] == [
        "PURE_BS_NOT_SELECTED_CURRENT"
    ]
    assert second["counts"]["left_current_union_count"] == 1

    events = classify_changes(first, second)
    assert len(events) == 1
    assert events[0]["event"] == "OPPORTUNITY_LEFT_CURRENT_UNION"
    assert events[0]["opportunity_id"] == first["opportunities"][0]["opportunity_id"]
    assert events[0]["previous_opportunity_id"] == events[0]["opportunity_id"]
    assert events[0]["new_sources"] == []
    assert events[0]["reason_codes"] == ["PURE_BS_NOT_SELECTED_CURRENT"]


def test_inactive_lineage_does_not_repeat_exit_event_or_reconstruct_old_exit():
    first = build_registry(
        pure_snapshot=pure_snapshot(),
        fresh_snapshot=fresh_snapshot({"symbol": "OLDUSDT", "price": 1.0}),
        evaluated_at=NOW,
    )
    absent_at = NOW + timedelta(hours=1)
    absent = build_registry(
        pure_snapshot=pure_snapshot(observed_at=absent_at - timedelta(minutes=1)),
        fresh_snapshot=fresh_snapshot(captured_at=absent_at - timedelta(minutes=1)),
        prior_state=first,
        evaluated_at=absent_at,
    )
    assert classify_changes(first, absent)[0]["event"] == (
        "OPPORTUNITY_LEFT_CURRENT_UNION"
    )

    still_absent_at = absent_at + timedelta(hours=1)
    still_absent = build_registry(
        pure_snapshot=pure_snapshot(
            observed_at=still_absent_at - timedelta(minutes=1)
        ),
        fresh_snapshot=fresh_snapshot(
            captured_at=still_absent_at - timedelta(minutes=1)
        ),
        prior_state=absent,
        evaluated_at=still_absent_at,
    )
    record = next(
        row
        for row in still_absent["identity_lineage"]["records"]
        if row["symbol"] == "OLDUSDT"
    )
    assert record["membership_transition"] == "INACTIVE_CONTINUED"
    assert record["last_exit_at"] == absent_at.isoformat()
    assert classify_changes(absent, still_absent) == []


def test_prepatch_inactive_lineage_marks_historical_exit_reason_unavailable():
    first = build_registry(
        pure_snapshot=pure_snapshot(),
        fresh_snapshot=fresh_snapshot({"symbol": "LEGACYUSDT", "price": 1.0}),
        evaluated_at=NOW,
    )
    legacy = dict(first)
    legacy["opportunities"] = []
    legacy_lineage = dict(first["identity_lineage"])
    legacy_records = [dict(row) for row in legacy_lineage["records"]]
    legacy_lineage["records"] = legacy_records
    legacy["identity_lineage"] = legacy_lineage
    record = legacy_records[0]
    record["active_last_cycle"] = False
    for key in (
        "membership_state",
        "membership_transition",
        "current_absence_reason_codes",
        "last_exit_at",
        "last_exit_reason_codes",
        "last_sources",
    ):
        record.pop(key, None)

    later = NOW + timedelta(hours=2)
    current = build_registry(
        pure_snapshot=pure_snapshot(observed_at=later - timedelta(minutes=1)),
        fresh_snapshot=fresh_snapshot(captured_at=later - timedelta(minutes=1)),
        prior_state=legacy,
        evaluated_at=later,
    )
    record = next(
        row
        for row in current["identity_lineage"]["records"]
        if row["symbol"] == "LEGACYUSDT"
    )
    assert record["membership_state"] == "INACTIVE_HISTORICAL"
    assert record["membership_transition"] == "INACTIVE_CONTINUED"
    assert record["last_exit_at"] is None
    assert record["last_exit_reason_codes"] == ["PREPATCH_EXIT_REASON_UNAVAILABLE"]
    assert record["current_absence_reason_codes"] == [
        "FRESH_ROTATION_NOT_CURRENT"
    ]
    assert classify_changes(legacy, current) == []
