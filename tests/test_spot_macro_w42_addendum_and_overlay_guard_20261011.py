from __future__ import annotations
import copy
import json
from datetime import UTC,datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from screener_v33.spot_v4.macro_baseline_v1 import publish_baseline
from screener_v33.spot_v4.macro_schedule_addendum_v1 import (
  validate_addendum,publish_addendum,ScheduleAddendumError
)
from screener_v33.spot_v4.current_macro_context_v1 import build_current_macro_context_from_state_root
BASE=Path(__file__).parents[1]/"research/weekly_macro_w42_preflight/MW-2026-W42-CANARY-v1.json"
ADD=Path(__file__).parents[1]/"research/weekly_macro_w42_preflight/MW-2026-W42-SCHEDULE-ADDENDUM-v1.json"
PROD=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1")
NOW=datetime(2026,10,11,17,5,tzinfo=UTC)
def fixture():
 return json.loads(BASE.read_text()),json.loads(ADD.read_text())
def root_w42(p):
 b,a=fixture()
 publish_baseline(b,state_root=p,activated_at=datetime(2026,10,11,17,2,tzinfo=UTC))
 return b,a
def test_w42_stale_w41_overlay_pointer_does_not_block_context():
 with TemporaryDirectory() as td:
  root=Path(td)
  b,_=root_w42(root)
  (root/"macro_calendar_overlay_active.json").write_text((PROD/"macro_calendar_overlay_active.json").read_text())
  (root/"macro_revision_active.json").write_text((PROD/"macro_revision_active.json").read_text())
  value=build_current_macro_context_from_state_root(root,as_of=NOW)
  assert value["status"]=="AVAILABLE",value
  assert value["baseline_id"]==b["baseline_id"]
  assert value["active_revision_id"] is None
  assert value["event_state_id"] is None
  assert value["reaction_snapshot_id"] is None
  assert value["next_event_id"]=="US-CPI-2026-10-14"
  assert value["decision_authority"]==value["ready_effect"]==value["execution_effect"]=="NONE"
def test_same_week_bad_overlay_still_fails_closed():
 with TemporaryDirectory() as td:
  root=Path(td)
  b,_=root_w42(root)
  (root/"macro_calendar_overlay_active.json").write_text(json.dumps({"baseline_id":b["baseline_id"]}))
  value=build_current_macro_context_from_state_root(root,as_of=NOW)
  assert value["status"]=="UNAVAILABLE",value
  assert "ACTIVE_CALENDAR_OVERLAY_MISSING_BASELINE_OR_REVISION" in str(value)
def test_addendum_included_without_modifying_frozen_baseline():
 with TemporaryDirectory() as td:
  root=Path(td)
  b,a=root_w42(root)
  before=(root/"latest_baseline.json").read_bytes()
  pub=publish_addendum(a,state_root=root,baseline=b)
  value=build_current_macro_context_from_state_root(root,as_of=NOW)
  assert value["status"]=="AVAILABLE",value
  assert value["next_event_id"]=="NAR-EXISTING-HOME-SALES-SEP-2026-10-13",value
  assert value["schedule_addendum_content_hash"]==a["content_hash"]
  assert value["source_complete"] is False
  assert any(row["source"]=="MACRO_SCHEDULE_ADDENDUM" for row in value["source_freshness"])
  assert (root/"latest_baseline.json").read_bytes()==before
  assert "next_event_name" in value
def test_addendum_invalid_actual_fails_closed():
 b,a=fixture()
 a["scheduled_events"][0]["actual"]=4.0
 a["content_hash"]="INVALID"
 try:validate_addendum(a,baseline=b)
 except ScheduleAddendumError as e:
  assert "FORECAST_OR_ACTUAL_FORBIDDEN" in str(e)
 else:raise AssertionError("ACTUAL_IN_SCHEDULE_ALLOWED")
def test_addendum_cannot_override_baseline_event():
 b,a=fixture()
 a["scheduled_events"][0]["event_id"]="US-CPI-2026-10-14"
 a["content_hash"]="INVALID"
 try:validate_addendum(a,baseline=b)
 except ScheduleAddendumError as e:assert "EVENT_ID_DUPLICATE_OR_BASELINE_OVERWRITE" in str(e)
 else:raise AssertionError("BASELINE_EVENT_OVERRIDE_ALLOWED")
def test_tampered_addendum_pointer_rejected():
 with TemporaryDirectory() as td:
  root=Path(td)
  b,a=root_w42(root)
  publish_addendum(a,state_root=root,baseline=b)
  p=root/"macro_schedule_addendum_active.json"
  row=json.loads(p.read_text())
  row["content_hash"]="BAD"
  p.write_text(json.dumps(row))
  value=build_current_macro_context_from_state_root(root,as_of=NOW)
  assert value["status"]=="UNAVAILABLE",value
  assert "ACTIVE_SCHEDULE_ADDENDUM_INVALID" in str(value)
