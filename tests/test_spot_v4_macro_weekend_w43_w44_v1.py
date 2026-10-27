"""W43 W44 reviewed research packet: no M1/M2/M3/M7 or Binance REST authority."""
from datetime import UTC,datetime,timedelta
from pathlib import Path
import json
import pytest
from spot_v4_web import macro_weekend_update_v1 as x
from scripts.spot_v4_macro_weekend_snapshot_v1 import publish

REVIEWED=Path(__file__).resolve().parents[1]/"docs/research/w43_w44_weekend_macro_preview_20261024.json"
NOW=datetime(2026,10,23,23,30,tzinfo=UTC)
def test_reviewed_packet_sop_and_dates():
    o=json.loads(REVIEWED.read_text())
    assert o["schema"]==x.MODEL
    assert o["week_review"]=="2026-10-19/2026-10-25"
    assert o["next_week_preview"]=="2026-10-26/2026-11-01"
    assert o["canonical_m1_mutated"] is False
    assert o["m7_revision_published"] is False
    assert len(o["w44_calendar"])>=5
    assert all(z["status"]=="SECONDARY_REPORTED_NOT_OFFICIAL_M2" for z in o["w43_macro"]["pmis"][:2])
    assert o["btc_snapshot"]["source"]=="BINANCE_FIRST_PARTY_SPOT_PLUGIN_READ_ONLY"
    assert o["constraints"]["research_binance_owner_hold_respected"] is True

def test_publish_read_hash_and_expiry(tmp_path):
    receipt=publish(tmp_path,REVIEWED,now=NOW)
    assert receipt["status"]=="PUBLISHED"
    row=x.read(tmp_path,now=NOW)
    assert row["status"]=="AVAILABLE"
    assert row["snapshot"]["btc_snapshot"]["spot_price_usdt"]==80523.76
    assert row["snapshot"]["execution_effect"]=="NONE"
    assert x.read(tmp_path,now=NOW+timedelta(hours=5))["status"]=="STALE"

def test_immutable_m1_and_no_m7(tmp_path):
    item=json.loads(REVIEWED.read_text())
    item["m7_revision_published"]=True
    r=tmp_path/"wrong.json";r.write_text(json.dumps(item))
    with pytest.raises(ValueError,match="AUTHORITY_GATE"):publish(tmp_path, r, now=NOW)
    assert x.read(tmp_path,now=NOW)["status"]=="UNAVAILABLE"

def test_tampered_evidence_fail_closed(tmp_path):
    receipt=publish(tmp_path,REVIEWED,now=NOW)
    path=tmp_path/x.ROOT/"evidence"/(receipt["evidence_hash"]+".json")
    tamper=json.loads(path.read_text())
    tamper["btc_snapshot"]["spot_price_usdt"]=90000
    path.write_text(json.dumps(tamper))
    assert x.read(tmp_path,now=NOW)["status"]=="UNAVAILABLE"

def test_no_retroactive_forecast(tmp_path):
    receipt=publish(tmp_path,REVIEWED,now=NOW)
    o=x.read(tmp_path,now=NOW)["snapshot"]
    assert o["observed_macro_gate"]=="W43_4_OF_6_OFFICIAL_TWO_SPGLOBAL_SECONDARY_REPORTED"
    assert o["scenario_observation"]["action"]=="WATCH_NO_SPOT_ENTRY_AUTHORITY"
    assert "80684.36" in o["scenario_observation"]["bear"]
    assert "2026-10-29T01:00:00+07:00" in [r["wib"] for r in o["w44_calendar"]]

def test_ui_w43_w44_hooks_present():
    root=Path(__file__).resolve().parents[1]/"spot_v4_web/static"
    html=(root/"macro.html").read_text();js=(root/"macro.js").read_text()
    index=(root/"index.html").read_text();modal=(root/"macro-summary-modal.js").read_text()
    for name in ("macroWeekendStatus","macroWeekendBtc","macroWeekendBear","macroWeekendBreakdown","macroWeekendActuals","macroWeekendPmiRows","macroWeekendEventRows"):
        assert 'id="'+name+'"' in html
        assert name in js
    for name in ("macroSummaryWeekendBtc","macroSummaryWeekendBear","macroSummaryWeekendActuals","macroSummaryWeekendFomc"):
        assert 'id="'+name+'"' in index
        assert name in modal
    assert js.count("renderMacroWeekend(data);")==1
    assert modal.count("renderMacroWeekend(data);")==2


def test_weekend_ui_labels_follow_validated_packet_not_static_week():
    root=Path(__file__).resolve().parents[1]/"spot_v4_web/static"
    html=(root/"macro.html").read_text()
    js=(root/"macro.js").read_text()
    modal=(root/"macro-summary-modal.js").read_text()
    index=(root/"index.html").read_text()
    assert "Macro Update · Review → Preview" in index
    assert "W43 → W44" not in index
    assert "FOMC pekan preview" in index
    assert "Macro Update · Review → Preview" in html
    assert "Agenda pekan preview" in html
    assert "Support BTC saat snapshot" in html
    assert "W43 Review → W44 Preview" not in html
    assert "Agenda W44 · 26 Okt–1 Nov" not in html
    assert '"Review "+(s.week_review||"—")' in js
    assert '" → Preview "+(s.next_week_preview||"—")' in js
    assert 'b.observation_not_after_utc' in js
    assert "data?.baseline?.week_id===s.week_review" in js
    assert 'W43/W44 supplemental macro packet' not in js
    assert '"29 Okt 01.00 WIB"' not in modal
    assert '"Review "+(s.week_review||"—")' in modal
    assert 'fomc?formatWib(fomc.wib)' in modal
    assert 'DATA HISTORIS / STALE' in modal
