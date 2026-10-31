"""R2 daily WIB report: separate event time-bases and no invented PnL."""
from datetime import datetime, timezone
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "spot_v4_web" / "performance_daily.py"
spec = importlib.util.spec_from_file_location("performance_daily_r2", MODULE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def row(id, *, decision=None, fill=None, tp1=None, invalid=None, qualified=False,
        lane="FAST", terminal=False, current="OPEN", raw_tp1=None):
    return {
        "signal_id": id, "public_signal_id": "BS-"+id, "symbol": "ABCUSDT",
        "lane": lane, "decision_at": decision, "fill_at": fill,
        "first_hit_at": {"TP1": tp1 if raw_tp1 is None else raw_tp1},
        "invalid_at": invalid, "execution_tp1_hit": qualified,
        "lifecycle_state": current, "terminal": terminal,
        "entry_reference": "0.5", "fill_price": "0.49" if fill else None,
    }


def source(rows):
    return {
        "signal_history": rows,
        "activation_watermark": "2026-10-25T00:00:00Z",
        "ui": {
            "status": "FRESH", "source_evaluated_at": "2026-10-31T13:20:00Z",
            "decision_authority": "NONE", "execution_effect": "NONE",
        },
    }


def test_strict_calendar_wib_day_and_utc_half_open_window():
    from datetime import timezone
    start,end=mod.validate_wib_date("2026-10-31")
    assert start.isoformat() == "2026-10-30T17:00:00+00:00"
    assert end.isoformat() == "2026-10-31T17:00:00+00:00"
    leap_s,leap_e=mod.validate_wib_date("2028-02-29")
    assert (leap_e-leap_s).total_seconds()==86400
    for invalid in ("", "31-10-2026", "2026-2-01", "2026-10-1", "2026-02-30",
                    "2025-02-29", "2026-13-01", "2026-10-31T12:00", "2026/10/31", None):
        try:
            mod.validate_wib_date(invalid)
        except mod.DailyDateError:
            pass
        else:
            raise AssertionError("invalid date accepted "+str(invalid))


def test_daily_counts_use_independent_producer_event_dates_not_current_status():
    rows=[
        row("A",decision="2026-10-30T16:59:59Z",fill="2026-10-30T17:00:00Z",
            tp1="2026-10-31T16:59:59Z",invalid="2026-10-31T17:00:00Z",
            qualified=True,terminal=True,current="INVALID"),
        row("B",decision="2026-10-31T16:59:59Z",fill="2026-10-31T17:00:00Z",
            tp1="2026-10-31T17:00:00Z",qualified=False,terminal=False,lane="MEDIUM"),
        row("C",decision="2026-10-30T17:00:00+00:00",fill="2026-10-30T17:01:00Z",
            tp1="2026-10-31T01:00:00Z",invalid="2026-10-31T12:00:00Z",
            qualified=False,terminal=True,lane="SWING"),
    ]
    d=mod.build_daily_report(source(rows),"2026-10-31")
    s=d["summary"]
    assert (s["signal_issued"],s["paper_filled"],s["tp1_qualified"],
            s["tp1_observed_unqualified"],s["invalidated"]) == (2,2,1,1,1)
    assert s["event_count"]==7
    assert s["unique_signals_with_activity"]==3
    assert s["by_lane"]["FAST"]["TP1_QUALIFIED"]==1
    assert s["by_lane"]["MEDIUM"]["SIGNAL_ISSUED"]==1
    assert s["by_lane"]["SWING"]["INVALIDATED"]==1
    assert not any(x["event_type"]=="INVALIDATED" and x["signal_id"]=="A" for x in d["rows"])
    assert d["period"]["start_utc"]=="2026-10-30T17:00:00Z"
    assert d["period"]["end_utc_exclusive"]=="2026-10-31T17:00:00Z"
    assert d["period"]["start_wib"].startswith("2026-10-31T00:00:00")
    assert d["period"]["timezone"]=="Asia/Jakarta"
    assert d["issued_cohort_current"]["issued_count"]==2
    assert d["issued_cohort_current"]["filled_as_of_snapshot"]==2
    assert d["issued_cohort_current"]["tp1_qualified_as_of_snapshot"]==0
    assert d["issued_cohort_current"]["currently_terminal"]==1
    assert "NOT_END_OF_DAY" in d["issued_cohort_current"]["scope"]
    assert d["ui"]["decision_authority"]=="NONE"
    assert d["ui"]["execution_effect"]=="NONE"
    assert d["ui"]["realized_pnl_available"] is False
    assert d["data_quality"]["historical_end_of_day_status_available"] is False


def test_daily_true_zero_missing_timestamp_and_unqualified_tp1_never_faked():
    samples=[
        row("MISS",decision="2026-10-31T01:00:00Z",qualified=True,tp1=None),
        row("NAIVE",decision="2026-10-31T02:00:00",fill="bad",qualified=True,tp1="bad"),
        row("RAW",decision="2026-10-31T10:00:00Z",tp1="2026-10-31T11:00:00Z",qualified=False),
    ]
    d=mod.build_daily_report(source(samples),"2026-10-31")
    assert d["summary"]["tp1_qualified"]==0
    assert d["summary"]["tp1_observed_unqualified"]==1
    assert d["summary"]["signal_issued"]==2
    assert d["summary"]["paper_filled"]==0
    assert d["data_quality"]["tp1_qualified_without_timestamp_excluded_from_daily_events"]==2
    assert d["data_quality"]["missing_or_invalid_event_timestamps_in_source"]["decision_at"]==1
    assert d["data_quality"]["missing_or_invalid_event_timestamps_in_source"]["fill_at"]==1
    assert d["issued_cohort_current"]["tp1_qualified_as_of_snapshot"]==1
    assert "realized_pnl" not in d["summary"]
    none=mod.build_daily_report(source(samples),"2026-09-01")
    assert none["summary"]["event_count"]==0 and none["rows"]==[]
    assert none["pagination"]["total"]==0
    assert none["data_quality"]["realized_pnl_available"] is False


def test_daily_event_pagination_sort_and_lane_group_provenance():
    rows=[
        row(str(i),decision="2026-10-31T%02d:00:00Z"%(i%17),
            lane=["FAST","MEDIUM","SWING",None][i%4])
        for i in range(130)
    ]
    first=mod.build_daily_report(source(rows),"2026-10-31",page=1,page_size=25)
    second=mod.build_daily_report(source(rows),"2026-10-31",page=2,page_size=25)
    maximum=mod.build_daily_report(source(rows),"2026-10-31",page=100,page_size=999)
    assert first["pagination"]["page_size"]==25
    assert first["pagination"]["total"]==130
    assert first["pagination"]["pages"]==6
    assert len(first["rows"])==25 and len(second["rows"])==25
    assert set((x["signal_id"],x["event_type"]) for x in first["rows"]).isdisjoint(
        (x["signal_id"],x["event_type"]) for x in second["rows"]
    )
    assert [e["event_at_utc"] for e in first["rows"]]==sorted(
        (e["event_at_utc"] for e in first["rows"]),reverse=True
    )
    assert maximum["pagination"]["page_size"]==100
    assert maximum["pagination"]["page"]==2
    assert len(maximum["rows"])==30
    assert first["summary"]["by_lane"]["UNCLASSIFIED"]["SIGNAL_ISSUED"]>0
    assert first["summary"]["signal_issued"]==130


def test_daily_missing_source_schema_fails_closed():
    for bad in ({},{ "signal_history":None},{"signal_history":[None]}):
        try:
            mod.build_daily_report(bad,"2026-10-31")
        except TypeError:
            pass
        else:
            raise AssertionError("source silently treated missing as zero")


def test_r2_api_route_is_private_readonly_and_old_endpoints_unchanged():
    app=(ROOT/"spot_v4_web/app.py").read_text(encoding="utf-8")
    access=(ROOT/"spot_v4_web/web_access.py").read_text(encoding="utf-8")
    html=(ROOT/"spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    assert app.count('@app.get("/api/v2/performance/daily")')==1
    assert "def performance_daily_latest(date: str, page: int = 1, page_size: int = 25):" in app
    assert "validate_wib_date(date)" in app
    assert "build_daily_report(source, date, page=page, page_size=page_size)" in app
    assert '"status": "INVALID_REQUEST"' in app
    assert '@app.get("/api/v2/performance/evidence")' in app
    assert '@app.get("/api/v2/performance")' in app
    assert '"/api/v2/performance"' in access
    assert 'path.startswith(prefix + "/")' in access
    assert 'id="performanceDailyDate"' in html  # R3 consumes R2 without changing the API.
    assert "Hanya sinyal Signal Dev" in html
