from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.macro_calendar_overlay_v1 import (
    MacroCalendarOverlayError, prepare_overlay_from_review, publish_overlay,
    load_active_overlay,
)
from screener_v33.spot_v4.current_macro_context_v1 import (
    build_current_macro_context, build_current_macro_context_from_state_root,
)


def _fixture():
    p = Path(__file__).parent / "test_spot_v4_current_macro_context_m4.py"
    spec = importlib.util.spec_from_file_location("fixture_m4_overlay", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _build():
    f = _fixture()
    baseline = f.baseline()
    revision = f.revision_calendar_overlay()
    review = {
        "schema": "SPOT_V4_WEEKLY_MACRO_CALENDAR_REVIEW_INPUT_V1",
        "status": "REVIEW_ONLY_NOT_PUBLISHED",
        "baseline_id": baseline["baseline_id"],
        "baseline_content_hash": baseline["content_hash"],
        "week_id": baseline["week_id"],
        "scheduled_events": [{
            "event_id": "UMICH-TEST-2026-10-09",
            "event_name": "Michigan Sentiment preliminary",
            "scheduled_at_utc": "2026-10-09T14:00:00+00:00",
            "release_time_wib": "2026-10-09T21:00:00+07:00",
            "source_schedule": "https://www.sca.isr.umich.edu/",
            "event_category": "CONSUMER",
            "importance": "HIGH",
            "event_risk": "HIGH",
            "verification_status": "SCHEDULE_VERIFIED",
            "actual": None,
            "consensus": None,
            "previous_original": None,
        }],
    }
    overlay = prepare_overlay_from_review(
        review, baseline=baseline, revision=revision,
        published_at=datetime(2026, 10, 9, 13, 10, tzinfo=UTC),
    )
    return baseline, revision, review, overlay


def test_overlay_changes_next_event_without_rewriting_frozen_sources():
    b, rev, review, overlay = _build()
    baseline_hash, revision_hash = b["content_hash"], rev["content_hash"]
    ctx = build_current_macro_context(
        baseline=b, active_revision=rev,
        active_calendar_overlay=overlay,
        as_of="2026-10-09T13:30:00+00:00",
    )
    assert ctx["next_event_id"] == "UMICH-TEST-2026-10-09"
    assert ctx["next_event_at_wib"] == "2026-10-09T21:00:00+07:00"
    assert ctx["active_revision_id"] == rev["revision_id"]
    assert ctx["event_risk"] == "HIGH"
    assert ctx["source_complete"] is True
    assert b["content_hash"] == baseline_hash
    assert rev["content_hash"] == revision_hash
    assert ctx["decision_authority"] == "NONE"


def test_publish_load_point_in_time_and_immutability(tmp_path):
    b, rev, review, overlay = _build()
    before_b = json.dumps(b, sort_keys=True)
    before_r = json.dumps(rev, sort_keys=True)
    pointer = publish_overlay(overlay, state_root=tmp_path, baseline=b, revision=rev)
    assert pointer["content_hash"] == overlay["content_hash"]
    future = load_active_overlay(
        tmp_path, baseline=b, revision=rev,
        as_of=datetime(2026, 10, 9, 13, 0, tzinfo=UTC),
    )
    assert future is None
    active = load_active_overlay(
        tmp_path, baseline=b, revision=rev,
        as_of=datetime(2026, 10, 9, 13, 30, tzinfo=UTC),
    )
    assert active["scheduled_events"] == overlay["scheduled_events"]
    again = publish_overlay(overlay, state_root=tmp_path, baseline=b, revision=rev)
    assert again["content_hash"] == pointer["content_hash"]
    assert json.dumps(b, sort_keys=True) == before_b
    assert json.dumps(rev, sort_keys=True) == before_r


def test_overlay_is_loaded_from_state_root(tmp_path):
    b, rev, _, overlay = _build()
    root = tmp_path
    (root/"baselines").mkdir()
    (root/"revisions").mkdir()
    (root/"baselines"/"MW-M4.json").write_text(json.dumps(b))
    (root/"revisions"/"MW-M4-R1.json").write_text(json.dumps(rev))
    (root/"macro_baseline_active.json").write_text(json.dumps({
        "baseline_path": "baselines/MW-M4.json", "baseline_id": b["baseline_id"],
        "activated_at": "2026-10-04T14:01:00+00:00",
    }))
    (root/"macro_revision_active.json").write_text(json.dumps({
        "schema": "SPOT_V4_MACRO_REVISION_ACTIVE_POINTER_V1",
        "revision_path": "revisions/MW-M4-R1.json",
        "revision_id": rev["revision_id"],
        "activated_at": rev["activated_at"],
    }))
    publish_overlay(overlay, state_root=root, baseline=b, revision=rev)
    ctx = build_current_macro_context_from_state_root(root, as_of="2026-10-09T13:30:00+00:00")
    assert ctx["next_event_id"] == "UMICH-TEST-2026-10-09"
    assert ctx["active_revision_id"] == rev["revision_id"]


@pytest.mark.parametrize("change", ["actual", "source_schedule", "scheduled_at_utc"])
def test_invalid_calendar_payload_fails_closed(change):
    b, rev, review, _ = _build()
    review["scheduled_events"][0][change] = {
        "actual": 123,
        "source_schedule": "https://example.com/fake",
        "scheduled_at_utc": "2026-10-10T03:00:00+00:00",
    }[change]
    with pytest.raises(MacroCalendarOverlayError):
        prepare_overlay_from_review(
            review, baseline=b, revision=rev,
            published_at=datetime(2026, 10, 9, 13, 10, tzinfo=UTC),
        )


def test_pointer_hash_tamper_is_rejected(tmp_path):
    b, rev, _, overlay = _build()
    publish_overlay(overlay, state_root=tmp_path, baseline=b, revision=rev)
    p = tmp_path/"macro_calendar_overlay_active.json"
    row = json.loads(p.read_text())
    row["content_hash"] = "0" * 64
    p.write_text(json.dumps(row))
    with pytest.raises(MacroCalendarOverlayError):
        load_active_overlay(tmp_path, baseline=b, revision=rev,
                            as_of=datetime(2026, 10, 9, 13, 30, tzinfo=UTC))


def test_m9e_schedules_approved_overlay_event_and_publishes_wait_official(tmp_path):
    from screener_v33.spot_v4.macro_event_dispatcher_v1 import automation_event_tick
    b, rev, _, overlay = _build()
    root = tmp_path
    (root/"baselines").mkdir()
    (root/"revisions").mkdir()
    (root/"baselines"/"MW-M4.json").write_text(json.dumps(b))
    (root/"revisions"/"MW-M4-R1.json").write_text(json.dumps(rev))
    (root/"macro_baseline_active.json").write_text(json.dumps({
        "schema": "SPOT_V4_MACRO_BASELINE_ACTIVE_POINTER_V1",
        "baseline_path": "baselines/MW-M4.json",
        "baseline_id": b["baseline_id"],
        "content_hash": b["content_hash"],
        "activated_at": "2026-10-04T14:01:00+00:00",
    }))
    (root/"macro_revision_active.json").write_text(json.dumps({
        "schema": "SPOT_V4_MACRO_REVISION_ACTIVE_POINTER_V1",
        "revision_path": "revisions/MW-M4-R1.json",
        "revision_id": rev["revision_id"],
        "activated_at": rev["activated_at"],
    }))
    publish_overlay(overlay, state_root=root, baseline=b, revision=rev)
    marker = root/"automation/m9d_canary_verified.json"
    marker.parent.mkdir(exist_ok=True)
    marker.write_text(json.dumps({"broad_auto_publish_unlocked": True}))
    def forbidden(url, timeout):
        raise AssertionError("unsupported source must not fabricate an actual or call network")
    before = automation_event_tick(
        state_root=root, now=datetime(2026,10,9,13,15,tzinfo=UTC),
        event_auto_enabled=True, http_get=forbidden,
    )
    assert before["jobs_created"] == 2
    assert before["network_call_count"] == 0
    state = automation_event_tick(
        state_root=root, now=datetime(2026,10,9,14,1,tzinfo=UTC),
        event_auto_enabled=True, http_get=forbidden,
    )
    assert state["status"] == "WAIT_OFFICIAL"
    assert state["network_call_count"] == 0
    assert state["jobs_processed"] == 1
    event = json.loads((root/"events/UMICH-TEST-2026-10-09/latest.json").read_text())
    assert event["actual_verified"] is False
    assert event["actual"] is None
    assert event["lifecycle"] == "WAIT_OFFICIAL"
    assert event["baseline_content_hash"] == b["content_hash"]
    assert any(row["source_type"] == "OPERATOR_APPROVED_CALENDAR"
               for row in event["source_manifest"])