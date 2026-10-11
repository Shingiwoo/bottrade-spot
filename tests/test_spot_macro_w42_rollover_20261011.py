from __future__ import annotations
import json
from datetime import datetime, UTC
from pathlib import Path
from tempfile import TemporaryDirectory
from screener_v33.spot_v4.macro_baseline_v1 import (
    prepare_baseline,validate_baseline,publish_baseline,MacroBaselineValidationError
)
from screener_v33.spot_v4.current_macro_context_v1 import build_current_macro_context_from_state_root
W42=Path(__file__).parents[1]/"research/weekly_macro_w42_preflight/MW-2026-W42-CANARY-v1.json"
STATE=Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1")
def fixture():
    return json.loads(W42.read_text())
def test_w42_v14_contract():
    v=fixture()
    assert validate_baseline(v,require_content_hash=True)["sop_version"]=="SOP_WEEKLY_MACRO_BTC_V1_4"
    assert len(v["scheduled_events"])==6
    assert all(e.get("consensus") is None for e in v["scheduled_events"])
    assert v["completeness"]["calendar"]=="CALENDAR_PARTIAL"
def test_wrong_version_still_fails_closed():
    v=fixture();v.pop("content_hash");v["sop_version"]="SOP_WEEKLY_MACRO_BTC_V9_9"
    try: prepare_baseline(v)
    except MacroBaselineValidationError as e:
        assert "sop_version:UNSUPPORTED_CANONICAL_VERSION" in str(e)
    else: raise AssertionError("BAD_VERSION_ACCEPTED")
def test_previous_week_historical_preserved_but_not_inherited():
    with TemporaryDirectory() as t:
        r=Path(t)
        for d in ("events/UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09","reaction_snapshots/FED-FOMC-MINUTES-2026-10-07/T+4H","revisions"):
            (r/d).mkdir(parents=True,exist_ok=True)
        (r/"events/UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09/m.json").write_text(
          (STATE/"latest_event_state.json").read_text())
        (r/"reaction_snapshots/FED-FOMC-MINUTES-2026-10-07/T+4H/m.json").write_text(
          (STATE/"latest_reaction_snapshot.json").read_text())
        rev=json.loads((STATE/"macro_revision_active.json").read_text())
        (r/"macro_revision_active.json").write_text(json.dumps(rev))
        (r/"revisions"/(rev["revision_id"]+".json")).write_text(
          (STATE/"latest_revision.json").read_text())
        b=fixture()
        res=publish_baseline(b,state_root=r,activated_at=datetime.fromisoformat("2026-10-11T17:02:00+00:00"))
        out=build_current_macro_context_from_state_root(r,as_of="2026-10-11T17:03:00+00:00")
        assert out["status"]=="AVAILABLE",out
        assert out["baseline_id"]==b["baseline_id"]
        assert out["active_revision_id"] is None
        assert out["event_state_id"] is None
        assert out["reaction_snapshot_id"] is None
        assert out["reaction_source_status"]=="NO_SNAPSHOT"
        assert out["next_event_id"]=="US-CPI-2026-10-14"
        assert out["source_complete"] is False
        assert "MACRO_CALENDAR_PARTIAL" in out["degraded_sources"]
        assert "MACRO_CONSENSUS_UNVERIFIED" in out["degraded_sources"]
        assert out["decision_authority"]==out["ready_effect"]==out["execution_effect"]=="NONE"
        assert (r/"revisions"/(rev["revision_id"]+".json")).exists()
        assert (r/"events/UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09/m.json").exists()
def test_w42_before_start_not_available():
    with TemporaryDirectory() as t:
        r=Path(t)
        publish_baseline(fixture(),state_root=r,activated_at=datetime.fromisoformat("2026-10-11T17:02:00+00:00"))
        out=build_current_macro_context_from_state_root(r,as_of="2026-10-11T16:59:00+00:00")
        assert out["status"]=="UNAVAILABLE"
        assert "FUTURE" in out["degraded_sources"][0]
