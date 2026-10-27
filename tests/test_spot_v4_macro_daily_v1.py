"""Immutable 07 WIB daily Macro read model; source-only, no orders."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

import pytest

from spot_v4_web import macro_daily as d


NOW = datetime(2026, 10, 20, 0, 3, tzinfo=UTC)
CUTOFF_MS = int(datetime(2026, 10, 20, 0, 0, tzinfo=UTC).timestamp() * 1000)
EVENT = {"event_id": "CENSUS-HOUSING-2026-10-20",
         "event_name": "New Residential Construction",
         "release_time_wib": "2026-10-20T19:30:00+07:00",
         "correction": {"actual_verified": False, "observed_at": None}}


def roadmap():
    return {"status": "PARTIAL", "baseline": {
                "baseline_id": "MW-W43-TEST", "week_id": "2026-10-19/2026-10-25"},
            "events": [dict(EVENT)], **d.NONE}


def fake_fetch(url):
    assert url.startswith("https://api.binance.com/api/v3/klines?")
    from urllib.parse import parse_qs, urlparse
    query = parse_qs(urlparse(url).query)
    assert query["endTime"] == [str(CUTOFF_MS - 1)]
    interval = query["interval"][0]
    millis = {"1d": 86400000, "4h": 14400000,
              "1h": 3600000, "15m": 900000}[interval]
    rows = []
    for x in (2, 1):
        opened = CUTOFF_MS - millis * x
        rows.append([opened, "81500", "83200", "81000", "81938.40", "10",
                     opened + millis - 1, "1000", 1, "1", "1", "0"])
    return url, rows


def test_real_0700_closed_candles_forecast_only():
    snap = d.build_snapshot(roadmap(), now=NOW, fetch=fake_fetch)
    assert snap["cutoff_utc"] == "2026-10-20T00:00:00Z"
    assert snap["date_wib"] == "2026-10-20"
    assert snap["capture_timing"] == "ON_TIME"
    assert snap["bull_trigger"] == 83200 and snap["bear_trigger"] == 81000
    assert snap["last_closed_btc"] == 81938.4
    assert snap["scheduled_events"][0]["status"] == "WAIT_OFFICIAL"
    assert snap["confidence"] == "LOW" and not snap["source_complete"]
    assert all(snap[k] == "NONE" for k in ("ready_effect", "decision_authority", "execution_effect"))
    assert "retest" in snap["bull"]


def test_before_7_refuses_publish_and_does_not_call_source():
    with pytest.raises(ValueError, match="BEFORE_07_WIB"):
        d.build_snapshot(roadmap(), now=NOW - timedelta(minutes=4),
                         fetch=lambda _: (_ for _ in ()).throw(AssertionError("source called")))


@pytest.mark.parametrize("broken", ["STALE_CLOSE", "WRONG_HOST", "FUTURE_BAR", "BAD_OHLC"])
def test_source_fail_closed(broken):
    def fetch(url):
        target, rows = fake_fetch(url)
        if broken == "STALE_CLOSE":
            rows[-1][6] -= 86400000
        if broken == "WRONG_HOST":
            target = target.replace("api.binance.com", "mirror.invalid")
        if broken == "FUTURE_BAR":
            rows[0][6] = CUTOFF_MS
        if broken == "BAD_OHLC":
            rows[-1][2] = "500"
        return target, rows
    with pytest.raises(ValueError):
        d.build_snapshot(roadmap(), now=NOW, fetch=fetch)


def test_late_reconstruction_not_backdated():
    snap = d.build_snapshot(roadmap(), now=NOW + timedelta(hours=4), fetch=fake_fetch)
    assert snap["capture_timing"] == "LATE_RECONSTRUCTION_FROM_CLOSED_CANDLES"
    assert snap["captured_at_utc"] != snap["cutoff_utc"]


def test_immutable_once_and_read_same_day(tmp_path, monkeypatch):
    monkeypatch.setattr(d, "build_macro_roadmap", lambda *_a, **_kw: roadmap())
    x = d.publish_today(tmp_path, now=NOW, fetch=fake_fetch)
    assert x["status"] == "PUBLISHED_FROZEN"
    path = d._snapshot_path(tmp_path, "2026-10-20")
    first = path.read_bytes()
    x2 = d.publish_today(tmp_path, now=NOW + timedelta(hours=4),
                         fetch=lambda _: (_ for _ in ()).throw(AssertionError("second HTTP")))
    assert x2["status"] == "ALREADY_PUBLISHED"
    assert path.read_bytes() == first
    view = d.daily_today_view(tmp_path, roadmap(), now=NOW + timedelta(hours=4))
    assert view["status"] == "PUBLISHED"
    assert view["post_release"]["status"] == "NO_NEW_OFFICIAL_EVENT"
    assert view["snapshot"]["last_closed_btc"] == 81938.4


def test_official_actual_never_auto_changes_daily_path(tmp_path, monkeypatch):
    monkeypatch.setattr(d, "build_macro_roadmap", lambda *_a, **_kw: roadmap())
    d.publish_today(tmp_path, now=NOW, fetch=fake_fetch)
    future = roadmap()
    future["events"][0]["correction"] = {
        "actual_verified": True, "actual": 1314,
        "observed_at": "2026-10-20T12:45:00Z",
        "forecast_assessment": {"status": "FORECAST_WITHIN_RANGE"}}
    view = d.daily_today_view(tmp_path, future,
                              now=datetime(2026, 10, 20, 13, 0, tzinfo=UTC))
    assert view["post_release"]["status"] == "WAIT_MARKET_REACTION"
    assert view["post_release"]["events"][0]["actual"] == 1314
    assert view["snapshot"]["bull_trigger"] == 83200
    # A same-day validated M7 may be referenced; M2 alone must not create one.
    future["revision"] = {"revision_id": "REV-TEST", "path_status": "KEEP",
                          "generated_at": "2026-10-20T12:59:00Z"}
    revised = d.daily_today_view(tmp_path, future,
                                now=datetime(2026, 10, 20, 13, 0, tzinfo=UTC))
    assert revised["post_release"]["status"] == "M7_REVISION_PUBLISHED"
    assert revised["post_release"]["revision_status"] == "KEEP"


def test_bad_hash_or_wrong_week_or_future_day_is_not_accepted(tmp_path, monkeypatch):
    monkeypatch.setattr(d, "build_macro_roadmap", lambda *_a, **_kw: roadmap())
    d.publish_today(tmp_path, now=NOW, fetch=fake_fetch)
    path = d._snapshot_path(tmp_path, "2026-10-20")
    content = json.loads(path.read_text())
    content["bull"] = "forged"
    path.write_text(json.dumps(content))
    assert d.daily_today_view(tmp_path, roadmap(), now=NOW)["status"] == "INVALID_SNAPSHOT"
    with pytest.raises(ValueError, match="DAILY_IMMUTABLE_FILE_INVALID"):
        d.publish_today(tmp_path, now=NOW, fetch=fake_fetch)
    content["content_hash"] = d._digest(content)
    path.write_text(json.dumps(content))
    different = roadmap()
    different["baseline"]["baseline_id"] = "MW-OTHER"
    assert d.daily_today_view(tmp_path, different, now=NOW)["status"] == "INVALID_SNAPSHOT"
    assert d.daily_today_view(tmp_path, roadmap(),
                              now=datetime(2026, 10, 21, 0, 1, tzinfo=UTC))["status"] == "NOT_PUBLISHED"


def test_daily_web_publication_not_source_complete():
    """Published 07 WIB scenario with missing macro evidence stays partial in UI."""
    import subprocess
    from pathlib import Path
    source=(Path(__file__).resolve().parents[1]/"spot_v4_web/static/macro.js").read_text()
    start=source.index("function renderToday(data) {")
    end=source.index("function renderWallStreet(data) {",start)
    function=source[start:end]
    harness=r"""
const assert=require("node:assert/strict");
const visible={};
const fill=(key,val)=>visible[key]=String(val);
const fmt=x=>String(x);
const dateWib=x=>String(x);
const snapshot={
  schema:"SPOT_V4_MACRO_DAILY_SNAPSHOT_V1",
  status:"PARTIAL_SOURCE",source_complete:false,confidence:"LOW",
  source_limitations:["DXY_UNAVAILABLE","US2Y_US10Y_UNAVAILABLE","OI_FUNDING_TAKER_UNAVAILABLE"],
  date_wib:"2026-10-27",cutoff_utc:"2026-10-27T00:00:00Z",
  captured_at_utc:"2026-10-27T00:02:00Z",capture_timing:"ON_TIME",
  last_closed_btc:80150.56,base:"BASE",bull:"BULL",bear:"BEAR"};
renderToday({daily_today:{status:"PUBLISHED",snapshot}});
assert.equal(visible.macroTodayStatus,"PUBLISHED · PARTIAL_SOURCE");
assert.match(visible.macroTodayMeta,/DXY_UNAVAILABLE/);
assert.match(visible.macroTodayMeta,/PUBLISHED bukan verifikasi semua faktor macro/);
assert.equal(visible.macroTodayBase,"BASE");
snapshot.source_complete=true;
renderToday({daily_today:{status:"PUBLISHED",snapshot}});
assert.equal(visible.macroTodayStatus,"PUBLISHED · SOURCE_COMPLETE");
snapshot.source_complete=false;
renderToday({daily_today:{status:"NOT_PUBLISHED",snapshot:null}});
assert.equal(visible.macroTodayStatus,"NOT_PUBLISHED");
assert.match(visible.macroTodayBase,/Menunggu sumber/);
console.log("DAILY_UI_PARTIAL_SOURCE_TEST_PASS");
"""
    subprocess.run(["node","-e",function+"\n"+harness],check=True)
