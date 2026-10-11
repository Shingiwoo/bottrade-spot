from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path

from spot_v4_web import adapter
from spot_v4_web import app as appmod

ROOT=Path(__file__).resolve().parents[1]
NOW=datetime(2026,10,4,0,0,tzinfo=UTC)

def _macro(status="AVAILABLE"):
    return {
      "schema":"SPOT_V4_CURRENT_MACRO_CONTEXT_V1","schema_version":"1.0.0",
      "macro_context_id":"CMC-M5","status":status,
      "as_of_timestamp":"2026-10-03T23:59:00Z","as_of_wib":"2026-10-04T06:59:00+07:00",
      "baseline_id":"MW-M5","active_revision_id":None,"event_state_id":"MES-M5","reaction_snapshot_id":"MRS-M5",
      "week_id":"2026-10-05/2026-10-11","weekly_regime":"MIXED","financial_conditions":"TIGHT",
      "next_event_name":"CPI","next_event_at_wib":"2026-10-04T19:30:00+07:00","minutes_to_event":28,
      "event_risk":"VERY_HIGH","pre_priced_state":"PARTIALLY_PRICED","reaction_timing":"PRE_PRICED",
      "catalyst_state":"UNRESOLVED","transmission_conflict_state":"UNRESOLVED","btc_path_state":"KEEP",
      "macro_alignment":"MIXED","source_freshness":[],"source_complete":True,"degraded_sources":[],
      "decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE",
    }

def test_m5_adapter_reads_safe_m4_context(tmp_path: Path):
    p=tmp_path/"spot_v4_unified_market_context_v1/latest.json"
    p.parent.mkdir()
    p.write_text(json.dumps({"observed_at":"2026-10-04T00:00:00Z","current_macro_context":_macro()}))
    got,err=adapter._optional_current_macro_context(tmp_path,NOW)
    assert err is None
    assert got["macro_context_id"]=="CMC-M5"
    assert got["decision_authority"]=="NONE"

def test_m5_adapter_rejects_macro_authority(tmp_path: Path):
    bad=_macro(); bad["decision_authority"]="TRADING"
    p=tmp_path/"spot_v4_unified_market_context_v1/latest.json"
    p.parent.mkdir()
    p.write_text(json.dumps({"observed_at":"2026-10-04T00:00:00Z","current_macro_context":bad}))
    got,err=adapter._optional_current_macro_context(tmp_path,NOW)
    assert got=={}
    assert err=="CURRENT_MACRO_CONTEXT_AUTHORITY_INVALID"

def test_m5_live_root_projects_bounded_macro_context_only():
    payload=appmod._live_root_payload({
      "ui":{},"current_macro_context":_macro(),
      "candidate_reconciliation":{},"rotation_candidates":[],"early_evidence_candidates":[],
      "ready_pending_positions":[],"open_positions":[],"market_movers":{},
    })
    macro=payload["current_macro_context"]
    assert macro["macro_context_id"]=="CMC-M5"
    assert macro["presentation_only"] is True
    assert macro["decision_authority"]=="NONE"
    assert macro["ready_effect"]=="NONE"
    assert macro["execution_effect"]=="NONE"

def test_m5_unsafe_live_root_macro_fails_open():
    bad=_macro(); bad["ready_effect"]="BLOCK_READY"
    payload=appmod._live_root_payload({
      "ui":{},"current_macro_context":bad,"candidate_reconciliation":{},
      "rotation_candidates":[],"early_evidence_candidates":[],
      "ready_pending_positions":[],"open_positions":[],"market_movers":{},
    })
    assert payload["current_macro_context"]["status"]=="UNAVAILABLE"
    assert payload["current_macro_context"]["decision_authority"]=="NONE"

def _block(text,start,end):
    return text.split(start,1)[1].split(end,1)[0]

def test_m5_live_ui_has_window_macro_fields_and_candidate_annotation():
    html=(ROOT/"spot_v4_web/static/index.html").read_text()
    js=(ROOT/"spot_v4_web/static/app.js").read_text()
    css=(ROOT/"spot_v4_web/static/app.css").read_text()
    for item in (
      "windowMacroState","windowMacroNextEvent","windowMacroEventRisk",
      "windowMacroPrePriced","windowMacroCatalyst","windowMacroBtcPath",
      "windowMacroFreshness",
    ):
        assert f'id="{item}"' in html
    assert "function macroPresentationContext(payload)" in js
    assert "primary-macro-line" in js
    assert ".primary-macro-line" in css
    assert "/static/app.js?v=spot-live-ui-p3-s14-20261010" in html

def test_m5_uses_existing_live_root_and_adds_no_browser_fetch():
    js=(ROOT/"spot_v4_web/static/app.js").read_text()
    macro_block=_block(js,"function macroPresentationContext(payload)","function macroFreshnessText")
    window_block=_block(js,"function renderWindowContext(payload)","function primaryRowForSlot")
    assert "payload?.current_macro_context" in macro_block
    assert "fetch(" not in macro_block
    assert "fetch(" not in window_block
    assert 'fetch("/api/v3/live-root"' in js

def test_m5_macro_does_not_enter_selector_blocker_or_alert_logic():
    js=(ROOT/"spot_v4_web/static/app.js").read_text()
    quick=_block(js,"function quickLensMatches(row, payload)","function renderQuickLensState")
    op=_block(js,"function operationalExplanation(row)","const BLOCKER_ALERT_PRESETS")
    alert=_block(js,"function blockerAlertSpec(row)","async function armBlockerAlert")
    assert "macro" not in quick.lower()
    assert "macro" not in op.lower()
    assert "macro" not in alert.lower()
    assert "BLOCKER = MACRO" not in js

def test_m5_unavailable_macro_is_explicit_presentation_context():
    html=(ROOT/"spot_v4_web/static/index.html").read_text()
    js=(ROOT/"spot_v4_web/static/app.js").read_text()
    assert "Context only · no hard gate" in html
    assert 'const status = String(macro.status || "UNAVAILABLE").toUpperCase();' in js
    assert "does not alter Primary-4, blocker, alert, or READY" in js
