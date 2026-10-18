from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path

import pytest

from research.bs_four_ready_forensics_s8 import (
    SAFETY, KNOWN_SIGNALS, frozen_levels, conditional_first_hit,
    validate_public_receipt,
)

FIX=Path(__file__).resolve().parents[1] / "research" / "fixtures" / "bs_four_ready_s8_public_market_receipt_20261019.json"
READY="2026-10-15T12:42:59.164721Z"
START=int(datetime(2026,10,15,12,43,tzinfo=timezone.utc).timestamp()*1000)


def record(sym="GMXUSDT",entry="8.22",stop="8.15004",tp1="8.55"):
    signal=KNOWN_SIGNALS[sym]
    return {
        "symbol":sym,"signal_id":signal,"generation_id":"G1","opportunity_id":"O1",
        "plan_hash":"immutable-hash","ready_at":READY,"decision_at":READY,
        "immutable":True,"canonical_ready":True,"plan_status":"CANONICAL_READY",
        "lane":"FAST",
        "plan":{
            "immutable":True,"signal_id":signal,"generation_id":"G1","opportunity_id":"O1",
            "entry_plan":{"entry_reference":entry,"execution_mode":"NORMAL_RETEST"},
            "invalidation":{
                "selected":{
                    "anchor":{"price":stop,"label":"HL"},
                    "stop_widening":"FORBIDDEN","scope":"EXECUTION",
                    "timeframe":"5m","provenance":"TEST_SYNTHETIC_5M",
                },
                "generation_candidate":{"anchor":{"price":stop}}
            },
            "targets":[{"level":1,"price":tp1}],
        },
    }


def bar(i, hi="8.25",lo="8.19",close="8.22",opened=START):
    t=opened+i*60_000
    return [t,"8.22",hi,lo,close,"1",t+59_999]


def evaluate(bars, rec=None, interval="1m"):
    r=record() if rec is None else rec
    return conditional_first_hit(r,bars,interval=interval,
                                  horizon_end_ms=START+3_600_000)


def test_frozen_identity_risk_and_stop_metadata():
    p=frozen_levels(record())
    assert p["signal_id"]=="BSP-47384c0a662558797f5c88c8"
    assert p["stop_scope"]=="EXECUTION"
    assert p["stop_equal_generation_anchor"] is True
    assert p["risk_pct"]==pytest.approx(.851095,abs=.000001)
    assert p["tp1_rr"]==pytest.approx(4.716981,abs=.000001)


def test_original_plan_cannot_be_modified_for_research_outcome():
    r=record()
    r["immutable"]=False
    with pytest.raises(ValueError,match="FROZEN_CANONICAL_READY_REQUIRED"):
        frozen_levels(r)
    r=record()
    r["plan"]["invalidation"]["selected"]["stop_widening"]="ALLOWED"
    with pytest.raises(ValueError,match="IMMUTABLE_STOP_WIDENING_FORBIDDEN"):
        frozen_levels(r)


def test_signal_generation_opportunity_exact_not_symbol_join():
    r=record("AMPUSDT")
    r["plan"]["generation_id"]="other"
    with pytest.raises(ValueError,match="FROZEN_PLAN_IDENTITY_MISMATCH"):
        frozen_levels(r)
    r=record()
    r["signal_id"]="GTC-other-id"
    with pytest.raises(ValueError,match="UNKNOWN_OR_CROSS_WIRED_IMMUTABLE_SIGNAL"):
        frozen_levels(r)


def test_first_complete_post_ready_candle_has_no_lookahead():
    out=evaluate([bar(0,hi="8.5",lo="8.2"),bar(1,hi="8.55",lo="8.2")])
    assert out["status"]=="TP1_FIRST"
    assert out["first_hit_at"]==datetime.fromtimestamp((START+60_000)/1000,timezone.utc).isoformat()
    assert out["fill_verified"] is False
    assert out["pnl_verified"] is False


def test_stop_first_even_if_target_would_hit_later():
    out=evaluate([bar(0,lo="8.14"),bar(1,hi="8.56",lo="8.22")])
    assert out["status"]=="SL_FIRST"
    assert out["first_hit_at"]==datetime.fromtimestamp(START/1000,timezone.utc).isoformat()
    assert out["horizon_high"]=="8.56"
    assert out["high_until_first_hit"]=="8.25"


def test_same_one_minute_both_levels_is_ambiguous_not_winner_or_loser():
    out=evaluate([bar(0,hi="8.56",lo="8.14")])
    assert out["status"]=="AMBIGUOUS_BOTH_SAME_CANDLE"
    assert out["same_candle_order"].startswith("UNKNOWN")


def test_no_observed_hit_is_not_pnl_and_missing_is_not_no_hit():
    no=evaluate([bar(0)])
    assert no["status"]=="NEITHER_WITHIN_OBSERVED_HORIZON"
    missing=evaluate([])
    assert missing["status"]=="DATA_MISSING_NOT_NO_HIT"


def test_candle_start_at_or_before_ready_rejected():
    pre=bar(0,opened=START-60_000)
    with pytest.raises(ValueError,match="FORWARD_KLINE_TIME_OUTSIDE_READINESS"):
        evaluate([pre])


def test_forward_bar_not_fully_closed_before_horizon_rejected():
    with pytest.raises(ValueError,match="FORWARD_KLINE_TIME_OUTSIDE_READINESS"):
        conditional_first_hit(record(),[bar(0)],interval="1m",
                              horizon_end_ms=START+10)


def test_missing_bar_gap_or_duplicate_cannot_establish_first_hit():
    with pytest.raises(ValueError,match="FORWARD_KLINE_GAP_OR_DUPLICATE"):
        evaluate([bar(0),bar(2)])
    with pytest.raises(ValueError,match="FORWARD_KLINE_GAP_OR_DUPLICATE"):
        evaluate([bar(0),bar(0)])


def test_invalid_price_ohlc_and_plan_sl_scope_rejected():
    with pytest.raises(ValueError,match="INVALID_FORWARD_OHLC"):
        evaluate([bar(0,lo="8.3")])
    r=record();r["plan"]["invalidation"]["selected"]["scope"]="THESIS"
    with pytest.raises(ValueError,match="STOP_SCOPE_REQUIRED_EXECUTION"):
        frozen_levels(r)


def test_five_minute_and_one_minute_intervals_distinct():
    r=record()
    five=[bar(0,hi="8.56",lo="8.2",opened=START+120000)]
    five[0][6]=five[0][0]+299999
    out=conditional_first_hit(r,five,interval="5m",
                              horizon_end_ms=START+600000)
    assert out["status"]=="TP1_FIRST"
    assert out["first_hit_at"]!=evaluate([bar(0,hi="8.56",lo="8.2")])["first_hit_at"]


def test_actual_public_spot_receipt_four_frozen_plan_ids_exact():
    x=json.loads(FIX.read_text())
    qa=validate_public_receipt(x)
    assert qa["cohort_verified"] is True
    assert qa["row_count"]==4
    assert qa["fill_verified"] is False
    assert qa["recomputes_bars_from_receipt_only"] is False
    assert qa["rechecks_original_plan_hash_in_registry"] is False
    assert x["registry_source_sha256"]


def test_actual_public_kline_1m_firsthit_is_three_sl_one_tp():
    x=json.loads(FIX.read_text())
    got={row["symbol"]:row["forward_prices"]["1m"]["status"]
         for row in x["signals"]}
    assert got=={
        "GMXUSDT":"TP1_FIRST","GTCUSDT":"SL_FIRST",
        "AMPUSDT":"SL_FIRST","EDUUSDT":"SL_FIRST",
    }
    for r in x["signals"]:
        assert r["original_entry_mode"]=="NORMAL_RETEST"
        assert r["stop_widening"]=="FORBIDDEN"
        assert r["selected_stop_scope"]=="EXECUTION"
        assert r["forward_prices"]["1m"]["status"]==r["forward_prices"]["5m"]["status"]


def test_actual_amp_edu_unbuffered_and_gtc_buffered():
    x=json.loads(FIX.read_text())
    got={row["symbol"]:row for row in x["signals"]}
    assert got["AMPUSDT"]["plan_risk_anchor_equal_stop"]
    assert got["EDUUSDT"]["plan_risk_anchor_equal_stop"]
    assert not got["GTCUSDT"]["plan_risk_anchor_equal_stop"]
    assert got["GTCUSDT"]["selected_anchor_label"]=="SUPPORT_BUFFERED_INVALIDATION"
    assert got["AMPUSDT"]["selected_anchor_label"]=="LL"


def test_public_receipt_cannot_sneak_future_asof_bars():
    x=json.loads(FIX.read_text())
    x["signals"][0]["asof_closed_market"]["5m"]["last_close_utc"]="2026-10-20T00:00:00Z"
    with pytest.raises(ValueError,match="ASOF_MARKET_CANDLE_AFTER_READY"):
        validate_public_receipt(x)


def test_public_receipt_intervals_must_agree_exact():
    x=json.loads(FIX.read_text())
    x["signals"][0]["forward_prices"]["5m"]["status"]="SL_FIRST"
    with pytest.raises(ValueError,match="CROSS_INTERVAL_FIRST_HIT_DISAGREES"):
        validate_public_receipt(x)


def test_public_receipt_generation_uniqueness_enforced():
    x=json.loads(FIX.read_text())
    x["signals"][1]["generation_id"]=x["signals"][0]["generation_id"]
    with pytest.raises(ValueError,match="FOUR_DISTINCT_SOURCE_GENERATIONS_REQUIRED"):
        validate_public_receipt(x)


def test_s8_never_writes_ready_sl_or_liveside():
    for k in ("ready_mutation","paper_mutation","telegram_mutation",
              "be_mutation","live_order_change","stop_widening",
              "selection_uses_future_outcome","automatic_challenger_selection"):
        assert SAFETY[k] is False
