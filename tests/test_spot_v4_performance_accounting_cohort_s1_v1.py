"""S1 M22 source-ledger-only accounting, not TP hit counts or real USDT."""
from pathlib import Path
import importlib.util

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("spot_v4_web.performance_accounting",ROOT/"spot_v4_web/performance_accounting.py")
# Load with a synthetic minimal package so real relative import is exercised.
import sys,types
package=types.ModuleType("spot_v4_web")
package.__path__=[str(ROOT/"spot_v4_web")]
sys.modules.setdefault("spot_v4_web",package)
from spot_v4_web.performance_accounting import build_accounting_report, AccountingQueryError, _validate_ledger
from spot_v4_web.performance_daily import DailyDateError


def entry(code,day="2026-10-31T02:00:00Z",policy="STANDARD_60_20_20_REFERENCE_V1",state="CLOSED_RUNNER",legs=None):
    arr=legs or []
    frac=sum(x["fraction_of_original"] for x in arr)
    realized=sum(x["contribution_pct_on_initial_notional"] for x in arr)
    ledger={
      "accounting_model":"NORMALIZED_ORIGINAL_FILLED_QUANTITY_V1",
      "exit_policy_id":policy,
      "market_buy_fee_rate":0.001,"market_sell_fee_rate":0.001,
      "realized_fraction":frac,"remaining_fraction":round(1-frac,12),
      "realized_net_return_pct_on_initial_notional":round(realized,9),
      "legs":arr,
    }
    return {
      "signal_id":code,"symbol":"AAAUSDT","lane":"FAST","fill_at":day,
      "fill_price":1.0,"exit_profile":policy,
      "paper_position_accounting":ledger,
      "economic_position_state":state,
      "economic_terminal":state.startswith("CLOSED_"),
    }


def leg(role,fraction,price,reason=None):
    val=((price/1.0)*(1-0.001)-1-0.001)*100
    x={"role":role,"fraction_of_original":fraction,"exit_price":price,
       "net_return_pct":round(val,9),"contribution_pct_on_initial_notional":round(fraction*val,9)}
    if reason is not None:x["reason"]=reason
    return x


TP1=leg("TP1",.6,1.05)
TP2=leg("TP2",.2,1.1)
RUNNER=leg("RESIDUAL_CLOSE",.2,.97,"RUNNER_STRUCTURAL_INVALIDATION")
FULL=leg("TP1_FULL_EXIT",1,1.05)
INVALID=leg("RESIDUAL_CLOSE",1,.97,"STRUCTURAL_INVALIDATION")


def source(rows):
    return {"signal_history":rows,"ui":{"status":"FRESH","source_evaluated_at":"2026-11-01T01:00:00Z"}}


def test_standard_60_20_20_runner_v2_leg_math_and_full_tp1_legacy():
    standard=entry("STD",legs=[TP1,TP2,RUNNER])
    full=entry("LEGACY",policy="FULL_TP1_V1",state="CLOSED_TP1",legs=[FULL])
    result=build_accounting_report(source([standard,full]),"2026-10-31")
    assert result["summary"]["ledger_valid_count"]==2
    assert result["summary"]["fully_closed_with_valid_ledger"]==2
    assert result["summary"]["average_closed_net_return_pct"]==4.4953
    byid={r["signal_id"]:r for r in result["rows"]}
    assert abs(byid["STD"]["realized_net_return_pct_on_initial_notional"]-4.1956)<1e-6
    assert abs(byid["LEGACY"]["realized_net_return_pct_on_initial_notional"]-4.795)<1e-6
    assert byid["STD"]["legs"][2]["role"]=="RUNNER_EXIT"
    assert byid["STD"]["legs"][2]["exit_time"] is None
    assert byid["STD"]["legs"][2]["contribution_pct_on_initial_notional"]<0
    assert result["summary"]["by_leg_role"]["TP1"]["count"]==1
    assert result["summary"]["by_leg_role"]["TP2"]["count"]==1
    assert result["summary"]["by_leg_role"]["RUNNER_EXIT"]["count"]==1
    assert result["summary"]["by_leg_role"]["TP1_FULL_EXIT"]["count"]==1


def test_invalid_after_tp1_and_before_tp1_use_all_residual_not_tp1_rate():
    after=entry("AFTER",state="CLOSED_INVALID",legs=[TP1,leg("RESIDUAL_CLOSE",.4,.97,"STRUCTURAL_INVALIDATION")])
    before=entry("BEFORE",state="CLOSED_INVALID",legs=[INVALID])
    report=build_accounting_report(source([after,before]),"2026-10-31")
    byid={r["signal_id"]:r for r in report["rows"]}
    assert abs(byid["AFTER"]["realized_net_return_pct_on_initial_notional"]-1.5982)<1e-6
    assert abs(byid["BEFORE"]["realized_net_return_pct_on_initial_notional"]+3.197)<1e-6
    assert report["summary"]["closed_wins"]==1
    assert report["summary"]["closed_losses"]==1
    assert report["summary"]["closed_win_rate_pct"]==50.0
    assert report["summary"]["closed_loss_rate_pct"]==50.0
    assert report["summary"]["profit_factor_equal_notional_closed"]==round(1.5982/3.197,6)


def test_partial_does_not_count_as_closed_win_and_valuation_is_as_of_snapshot():
    partial=entry("OPEN",state="RUNNER_ACTIVE_20",legs=[TP1,TP2])
    full=entry("FULL",policy="FULL_TP1_V1",state="CLOSED_TP1",legs=[FULL])
    report=build_accounting_report(source([partial,full]),"2026-10-31")
    s=report["summary"]
    assert s["filled_count"]==2 and s["fully_closed_with_valid_ledger"]==1
    assert s["partially_open_with_valid_ledger"]==1
    assert s["closed_win_rate_pct"]==100.0
    assert s["average_closed_net_return_pct"]==4.795
    assert report["period"]["valuation"]=="LATEST_SOURCE_SNAPSHOT"
    assert report["period"]["not_an_exit_date_cashflow_report"] is True
    assert report["data_quality"]["not_actual_portfolio_return"] is True
    assert report["ui"]["realized_exchange_pnl_available"] is False


def test_missing_legacy_ledger_must_show_partial_and_never_report_cohort_net():
    good=entry("GOOD",policy="FULL_TP1_V1",state="CLOSED_TP1",legs=[FULL])
    missing=entry("OLD",policy="FULL_TP1_V1",state="CLOSED_TP1",legs=[FULL])
    del missing["paper_position_accounting"]
    r=build_accounting_report(source([good,missing]),"2026-10-31")
    s=r["summary"]
    assert s["ledger_missing_count"]==1
    assert s["ledger_coverage_pct"]==50.0
    assert s["whole_cohort_net_return_pct"] is None
    assert s["whole_cohort_net_status"]=="NOT_ESTIMABLE_WITH_INCOMPLETE_LEDGER"
    assert s["accounting_coverage_status"]=="PARTIAL"
    assert s["average_closed_net_return_pct"]==4.795
    assert r["pagination"]["total"]==1


def test_fees_duplicate_role_false_tp3_or_allocation_fail_closed():
    initial=entry("F",legs=[TP1,TP2,RUNNER])
    corruptions=[]
    import copy
    p=copy.deepcopy(initial);p["paper_position_accounting"]["legs"][0]["contribution_pct_on_initial_notional"]=99;corruptions.append(p)
    p=copy.deepcopy(initial);p["paper_position_accounting"]["legs"][0]["fraction_of_original"]=.5;corruptions.append(p)
    p=copy.deepcopy(initial);p["paper_position_accounting"]["market_sell_fee_rate"]=0;corruptions.append(p)
    p=copy.deepcopy(initial);p["paper_position_accounting"]["legs"][1]["role"]="TP3";corruptions.append(p)
    p=copy.deepcopy(initial);p["paper_position_accounting"]["legs"].append(dict(TP1));corruptions.append(p)
    p=copy.deepcopy(initial);p["paper_position_accounting"]["exit_policy_id"]="FULL_TP1_V1";corruptions.append(p)
    p=copy.deepcopy(initial);p["economic_position_state"]="OPEN";p["economic_terminal"]=False;corruptions.append(p)
    r=build_accounting_report(source([initial]+corruptions),"2026-10-31")
    assert r["summary"]["ledger_valid_count"]==1
    assert r["summary"]["ledger_invalid_count"]==len(corruptions)
    assert r["summary"]["ledger_coverage_pct"]==12.5
    assert r["summary"]["whole_cohort_net_return_pct"] is None
    assert len(r["summary"]["excluded_reason_counts"])>=4


def test_period_wib_day_week_month_and_lane_cohorts():
    a=entry("A",day="2026-10-30T16:59:59Z",legs=[TP1,TP2,RUNNER]) # Oct30 23:59 WIB
    b=entry("B",day="2026-10-30T17:00:00Z",legs=[TP1,TP2,RUNNER]) # Oct31 00:00 WIB
    c=entry("C",day="2026-10-31T17:00:00Z",legs=[TP1,TP2,RUNNER]) # Nov1 00:00 WIB
    r=build_accounting_report(source([a,b,c]),"2026-10-31",period="day")
    assert r["summary"]["filled_count"]==1
    week=build_accounting_report(source([a,b,c]),"2026-10-31",period="week")
    assert week["summary"]["filled_count"]==3
    assert week["period"]["start_wib"].startswith("2026-10-26T00:00:00")
    month=build_accounting_report(source([a,b,c]),"2026-10-31",period="month")
    assert month["summary"]["filled_count"]==2
    assert month["period"]["end_wib_exclusive"].startswith("2026-11-01T00:00:00")
    b["lane"]="SWING"
    assert build_accounting_report(source([a,b,c]),"2026-10-31",lane="FAST")["summary"]["filled_count"]==0
    assert build_accounting_report(source([a,b,c]),"2026-10-31",lane="SWING")["summary"]["filled_count"]==1


def test_no_valid_ledger_is_unavailable_not_zero_profit():
    row=entry("OLD",policy="FULL_TP1_V1",state="CLOSED_TP1",legs=[FULL])
    del row["paper_position_accounting"]
    result=build_accounting_report(source([row]),"2026-10-31")
    assert result["summary"]["average_closed_net_return_pct"] is None
    assert result["summary"]["closed_win_rate_pct"] is None
    assert result["summary"]["profit_factor_equal_notional_closed"] is None
    assert result["summary"]["whole_cohort_net_return_pct"] is None
    empty=build_accounting_report(source([]),"2026-10-31")
    assert empty["summary"]["filled_count"]==0
    assert empty["summary"]["accounting_coverage_status"]=="NO_FILLED_POSITIONS"
    assert empty["summary"]["average_closed_net_return_pct"] is None


def test_source_and_query_invalid_fail_closed():
    for source_data in ({},{"signal_history":None},{"signal_history":[None]}):
        try:build_accounting_report(source_data,"2026-10-31")
        except TypeError:pass
        else:raise AssertionError("source partial/malformed not rejected")
    for kwargs in ({"period":"quarter"},{"lane":"LEGACY"}):
        try:build_accounting_report(source([]),"2026-10-31",**kwargs)
        except AccountingQueryError:pass
        else:raise AssertionError("query invalid accepted")
    try:build_accounting_report(source([]),"2026-02-30")
    except DailyDateError:pass
    else:raise AssertionError("invalid date accepted")


def test_new_private_get_route_does_not_change_r2_or_trading_api():
    app=(ROOT/"spot_v4_web/app.py").read_text()
    access=(ROOT/"spot_v4_web/web_access.py").read_text()
    assert app.count('@app.get("/api/v2/performance/accounting")')==1
    assert '"/api/v2/performance/evidence"' in app
    assert '"/api/v2/performance/daily"' in app
    assert '"/api/v2/performance"' in app
    assert '"/api/v2/performance"' in access
    assert "path.startswith(prefix + \"/\")" in access
    assert "build_accounting_report(source, date" in app
    assert "execution_effect" not in app[app.index('@app.get("/api/v2/performance/accounting")'):app.index('@app.get("/api/v2/performance/evidence")')]
