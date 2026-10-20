"""Farside ETF flow source evidence / fail-closed presentation."""
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import pytest

from spot_v4_web import etf_flow_radar as etf

NOW = datetime(2026, 10, 20, 8, tzinfo=UTC)

def html_fixture(*, mismatch=False, missing=False, future=False, duplicate=False):
    from datetime import date
    header = ['Date', *etf.FUND_IDS, 'Total']
    dates = [date(2026, 9, 29) + timedelta(days=i) for i in range(21)]
    # Use weekday-like 15+ rows; our fixture need not represent US market holidays.
    dates = [d for d in dates if d <= date(2026, 10, 19)]
    if future: dates[-1] = date(2026, 10, 21)
    if duplicate: dates[-2] = dates[-1]
    rows = []
    for i, day in enumerate(dates):
        funds = [0.0]*12
        funds[0] = 20.0
        funds[1] = -10.0
        funds[10] = -2.0
        if i == len(dates)-1:
            funds[0] = 665.2
            funds[1] = -83.6
            funds[10] = -54.9
            if missing: funds[1] = None
        total = 526.7 if i == len(dates)-1 else 8.0
        if mismatch: total = 999.0
        row = [day.strftime("%d %b %Y")] + [
            "-" if x is None else f"({-x:.1f})" if x < 0 else f"{x:.1f}"
            for x in funds] + [str(total)]
        rows.append(row)
    # No data numbers in table can be inferred from JS chart text.
    def make_line(items, tag):
        return '<tr>' + ''.join('<'+tag+'>'+value+'</'+tag+'>' for value in items) + '</tr>'
    return '<html>Farside Investors<table>' + make_line(header,'th') + ''.join(make_line(row,'td') for row in rows) + '</table></html>'

def test_selective_inflow_and_historical_periods():
    record=etf.build_snapshot(html_fixture(),now=NOW)
    assert record["flow_class"]=="SELECTIVE_INFLOW"
    assert record["total_net_usdm"]==526.7
    assert record["ibit_net_usdm"]==665.2
    assert record["non_ibit_net_usdm"]==-138.5
    assert record["net_5d_usdm"]==558.7
    assert record["net_15d_usdm"]==638.7
    assert record["btc_spot_purchase_btc"] is None
    assert record["btc_price_reaction"]=="NOT_VERIFIED"
    assert all(record[k]=="NONE" for k in ("decision_authority","ready_effect","execution_effect"))
    assert len(record["issuer_net_usdm"])==12

@pytest.mark.parametrize("bad", ["mismatch","missing","future","duplicate"])
def test_bad_table_rejected(bad):
    with pytest.raises(etf.SourceUnavailable):
        etf.build_snapshot(html_fixture(**{bad:True}),now=NOW)

def test_missing_table_refuses_claim():
    with pytest.raises(etf.SourceUnavailable):
        etf.build_snapshot("<html>Farside Investors<script>+526.7</script></html>",now=NOW)

def test_publish_dedup_and_checked_read(tmp_path):
    document=html_fixture()
    first=etf.publish(tmp_path,now=NOW,fetch=lambda:document)
    assert first["status"]=="PUBLISHED_IMMUTABLE"
    second=etf.publish(tmp_path,now=NOW,fetch=lambda:document)
    assert second["status"]=="ALREADY_PUBLISHED"
    view=etf.read_flow(tmp_path,now=NOW)
    assert view["status"]=="AVAILABLE"
    assert view["snapshot"]["flow_class"]=="SELECTIVE_INFLOW"
    assert len(list((tmp_path/"spot_v4_institutional_flow_radar_v1/evidence").glob("*.json")))==1

def test_tamper_and_stale(tmp_path):
    etf.publish(tmp_path,now=NOW,fetch=lambda:html_fixture())
    assert etf.read_flow(tmp_path,now=NOW+timedelta(days=5))["status"]=="STALE"
    root=tmp_path/"spot_v4_institutional_flow_radar_v1"
    pointer=json.loads((root/"latest.json").read_text())
    obj=root/"evidence"/(pointer["evidence_hash"]+".json")
    evidence=json.loads(obj.read_text())
    evidence["total_net_usdm"]=-900
    obj.write_text(json.dumps(evidence))
    assert etf.read_flow(tmp_path,now=NOW)["status"]=="UNAVAILABLE"
    with pytest.raises(etf.SourceUnavailable):
        etf.publish(tmp_path,now=NOW,fetch=lambda:html_fixture())

def test_previous_day_cannot_replace_newer_pointer(tmp_path):
    etf.publish(tmp_path,now=NOW,fetch=lambda:html_fixture())
    from datetime import date
    # A valid but stale earlier dataset may be archived but must not replace latest.
    old=html_fixture().replace("19 Oct 2026","18 Oct 2026").replace("18 Oct 2026","17 Oct 2026",1)
    with pytest.raises(etf.SourceUnavailable):
        etf.publish(tmp_path,now=NOW,fetch=lambda:old)
    assert etf.read_flow(tmp_path,now=NOW)["snapshot"]["as_of_trade_date"]=="2026-10-19"
