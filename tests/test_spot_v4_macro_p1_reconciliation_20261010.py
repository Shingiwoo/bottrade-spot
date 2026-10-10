from __future__ import annotations
from datetime import UTC, datetime
from test_spot_v4_current_macro_context_m4 import baseline, event, reaction, revision_calendar_overlay
from screener_v33.spot_v4.current_macro_context_v1 import build_current_macro_context

NOW=datetime(2026,10,10,12,34,tzinfo=UTC)
def recent_event():
    row=event("2026-10-09T14:00:50+00:00")
    row.update(event_state_id="MES-UMICH",event_id="EV-UMICH",event_name="Michigan preliminary",observed_at_wib="2026-10-09T21:00:50+07:00")
    return row
def test_old_reaction_is_history_not_false_mismatch():
    c=build_current_macro_context(baseline=baseline(),as_of=NOW,event_states=[recent_event()],
       reaction_snapshots=[reaction("2026-10-08T01:46:00+00:00")])
    assert c["reaction_snapshot_id"] is None
    assert c["reaction_source_status"]=="PENDING_EVENT_REACTION"
    assert "REACTION_PENDING_FOR_EVENT" in c["degraded_sources"]
    assert "REACTION_EVENT_MISMATCH" not in c["degraded_sources"]
    assert c["source_complete"] is False
    assert c["reaction_expected_event_id"]=="EV-UMICH"
    assert c["reaction_latest_historical_event_id"]=="EV-NFP"
def test_post_event_fomc_revision_requires_review():
    c=build_current_macro_context(baseline=baseline(),as_of=NOW,event_states=[recent_event()],
       reaction_snapshots=[reaction("2026-10-08T01:46:00+00:00")],
       active_revision=revision_calendar_overlay())
    assert c["macro_path_review_required"] is True
    assert c["macro_path_review_status"]=="REVIEW_REQUIRED_NEW_OFFICIAL_ACTUAL"
    assert c["btc_path_state"]=="PULLBACK_NEAR_REBASE"
def test_matching_reaction_is_selected_without_cross_event_contamination():
    good=reaction("2026-10-09T14:30:00+00:00")
    good.update(reaction_snapshot_id="MRS-UMICH",event_state_id="MES-UMICH",
        event_id="EV-UMICH",baseline_id="MW-M4")
    c=build_current_macro_context(baseline=baseline(),as_of=NOW,event_states=[recent_event()],
       reaction_snapshots=[reaction("2026-10-09T15:00:00+00:00"),good])
    assert c["reaction_snapshot_id"]=="MRS-UMICH"
    assert c["reaction_source_status"]=="PARTIAL"
    assert c["source_complete"] is False
    assert "REACTION_SOURCES_PARTIAL" in c["degraded_sources"]
def test_future_reaction_not_selected():
    good=reaction("2026-10-11T14:30:00+00:00")
    good.update(reaction_snapshot_id="MRS-FUTURE",event_state_id="MES-UMICH",
        event_id="EV-UMICH",baseline_id="MW-M4")
    c=build_current_macro_context(baseline=baseline(),as_of=NOW,
       event_states=[recent_event()],reaction_snapshots=[good])
    assert c["reaction_snapshot_id"] is None
    assert "REACTION_PENDING_FOR_EVENT" in c["degraded_sources"]
def test_reaction_from_old_event_matches_old_event():
    old=event("2026-10-08T01:30:00+00:00")
    x=build_current_macro_context(baseline=baseline(),as_of=NOW,event_states=[old],
       reaction_snapshots=[reaction("2026-10-09T13:30:00+00:00")])
    assert x["reaction_snapshot_id"]=="MRS-1"
    assert x["macro_path_review_required"] is True
