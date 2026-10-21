"""One-off original SOP packet: a limited L100 ask sweep is NEVER fill proof."""
from decimal import Decimal
from copy import deepcopy
from importlib import util
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_sop_analysis_data_packet_v2.py"
SPEC = util.spec_from_file_location("spot_v4_sop_visible_budget", PATH)
SCRIPT = util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCRIPT)


def book():
    return {
        "lastUpdateId": 311,
        "bids": [["9.5", "10"], ["9.4", "20"]],
        "asks": [["10.0", "2"], ["10.5", "3"]],
    }


def audit(budget="25", data=None):
    raw = book() if data is None else data
    before = deepcopy(raw)
    result=SCRIPT._visible_depth_buy_budget_research(raw,budget)
    assert raw==before
    return result


def test_explicit_budget_cover_consumes_two_ask_levels_and_never_authorizes_trade():
    x=audit()
    assert x["status"]=="VISIBLE_L100_BUDGET_COVERED_RESEARCH_ONLY"
    assert x["visible_budget_covered"] is True
    assert x["quote_budget"]=="25"
    assert x["best_ask_snapshot"]=="10.0"
    assert x["visible_ask_levels_consumed"]==2
    assert x["visible_ask_levels"]==2
    assert Decimal(x["modeled_base_quantity_without_filters"])>Decimal("2")
    assert Decimal(x["modeled_buy_vwap_without_fees"])>Decimal("10")
    assert Decimal(x["modeled_gross_ask_sweep_pct"])>0
    assert Decimal(x["modeled_gross_ask_sweep_pct"])<5
    assert x["exchange_last_update_id"]==311
    assert x["exchange_last_update_id_is_timestamp"] is False
    assert x["market_order_execution_authority"]=="NONE"
    assert x["execution_effect"]=="NONE"
    assert x["trade_authorized"] is False
    assert x["visible_liquidity_is_cancelable"] is True
    assert x["order_filters_not_verified"] is True
    assert x["fee_rate_not_verified"] is True
    assert x["net_rr_after_fees_slippage_not_verified"] is True
    assert x["order_filling_not_guaranteed"] is True
    for k in ("ready_mutation","paper_mutation","be_mutation","live_order_change"):
        assert x[k] is False


def test_exact_first_ask_amount_has_zero_gross_sweep_slippage():
    x=audit("20")
    assert x["visible_ask_levels_consumed"]==1
    assert Decimal(x["modeled_base_quantity_without_filters"])==Decimal("2")
    assert Decimal(x["modeled_buy_vwap_without_fees"])==Decimal("10")
    assert Decimal(x["modeled_gross_ask_sweep_pct"])==0


def test_partial_100_level_depth_is_not_a_market_fill():
    x=audit("1000")
    assert x["status"]=="WAIT_VISIBLE_ASK_L100_INSUFFICIENT"
    assert x["visible_budget_covered"] is False
    assert Decimal(x["visible_ask_quote_notional"])==Decimal("51.5")
    assert Decimal(x["quote_budget_not_covered"])==Decimal("948.5")
    assert "modeled_buy_vwap_without_fees" not in x
    assert x["market_order_execution_authority"]=="NONE"


def test_invalid_or_unsupplied_user_budget_fails_closed():
    for val in (None, True, False, "", "0", "-1", "nan", "inf", "1e30", "x"):
        try:
            SCRIPT._visible_depth_buy_budget_research(book(),val)
        except ValueError:
            pass
        else:
            raise AssertionError(val)
    assert SCRIPT._positive_quote_budget("0.000001")==Decimal("0.000001")


def test_invalid_levels_sequence_and_crossed_book_never_simulated():
    bads=[
        {"lastUpdateId":3,"bids":[["10.5","1"]],"asks":[["10","1"]]},
        {"lastUpdateId":3,"bids":[["9","1"]],"asks":[["10","1"],["10","2"]]},
        {"lastUpdateId":3,"bids":[["9","1"]],"asks":[["11","1"],["10","2"]]},
        {"lastUpdateId":3,"bids":[["9","1"]],"asks":[["10","0"]]},
        {"lastUpdateId":3,"bids":[["9","1"]],"asks":[["10","nan"]]},
        {"lastUpdateId":3,"bids":[["9","1"]],"asks":[["10","-2"]]},
        {"lastUpdateId":3,"bids":[["9","1"]],"asks":[["1e999999","2"]]},
        {"lastUpdateId":3,"bids":[["9","1"]],"asks":[["10", "1e999999"]]},
    ]
    for raw in bads:
        x=audit("10",raw)
        assert x["status"]=="WAIT_DEPTH_LEVELS_UNVERIFIED",raw
        assert x["market_order_execution_authority"]=="NONE"


def test_invalid_update_id_empty_oversized_book_and_missing_raw_wait():
    bads=[
        {"lastUpdateId":0,"bids":[["9","2"]],"asks":[["10","2"]]},
        {"lastUpdateId":True,"bids":[["9","2"]],"asks":[["10","2"]]},
        {"lastUpdateId":3,"bids":[],"asks":[["10","2"]]},
        {"lastUpdateId":3,"bids":[["9","2"]],"asks":[["10","2"]]*101},
        {},
    ]
    for raw in bads:
        x=audit("10",raw)
        assert x["status"]=="WAIT_DEPTH_SOURCE_UNVERIFIED"
    assert SCRIPT._visible_depth_buy_budget_research(None,"10")[
        "status"]=="WAIT_DEPTH_SOURCE_UNVERIFIED"


def test_optional_budget_no_extra_public_depth_calls(monkeypatch):
    calls=[]
    def mocked_spot(path, **kwargs):
        calls.append((path,kwargs))
        return book()
    monkeypatch.setattr(SCRIPT,"_spot",mocked_spot)
    without=SCRIPT._orderbook_summary("TESTUSDT")
    assert "visible_buy_budget_research" not in without
    assert len(calls)==1 and calls[0]==("/api/v3/depth",{"symbol":"TESTUSDT","limit":100})
    with_budget=SCRIPT._orderbook_summary("TESTUSDT",quote_budget=Decimal("25"))
    assert len(calls)==2
    assert calls[1]==calls[0]
    assert with_budget["visible_buy_budget_research"]["status"]=="VISIBLE_L100_BUDGET_COVERED_RESEARCH_ONLY"
    assert with_budget["source_endpoint"]=="/api/v3/depth"
    assert with_budget["requested_depth_limit"]==100
    assert with_budget["timestamp_origin"]=="LOCAL_CLIENT_RESPONSE_RECEIVED_AT_NOT_EXCHANGE_EVENT_TIME"
    assert with_budget["exchange_last_update_id_kind"]=="ORDER_BOOK_SEQUENCE_NOT_TIMESTAMP"


def test_empty_original_book_retains_unavailable_and_optional_wait(monkeypatch):
    monkeypatch.setattr(SCRIPT,"_spot",lambda path,**kwargs:{"bids":[],"asks":[],"lastUpdateId":7})
    absent=SCRIPT._orderbook_summary("TESTUSDT")
    assert absent=={"status":"UNAVAILABLE","reason":"EMPTY_ORDER_BOOK"}
    x=SCRIPT._orderbook_summary("TESTUSDT",quote_budget=Decimal("5"))
    assert x["status"]=="UNAVAILABLE"
    assert x["visible_buy_budget_research"]["status"]=="WAIT_DEPTH_SOURCE_UNVERIFIED"


def test_no_live_call_order_or_policy_mutation_in_pure_evaluator():
    before=deepcopy(book())
    result=audit("15",before)
    assert before==book()
    assert result["market_order_execution_authority"]=="NONE"
    assert result["live_order_change"] is False
    assert result["paper_mutation"] is False
    assert result["depth_coverage"]=="TOP_100_PRICE_LEVELS_PER_SIDE_MAX"
