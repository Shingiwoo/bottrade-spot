from pathlib import Path
from hashlib import sha256
import json
import re

R=Path(__file__).resolve().parents[1]
ORIG=R/"research/pine/bs_p0_original_hhll_user_source_20261019.pine"
LOG=R/"research/pine/bs_p0_hhll_tv5x5_pine_logs_basic_20261019.pine"
META=R/"research/fixtures/bs_p0_hhll_tv_pine_logs_basic_manifest_20261019.json"
START="// =====================================================================\n// P0 Pine Logs"
END="//===========================\n// Plot label (dengan toggles)"

def sources():
    src=ORIG.read_text()
    log=LOG.read_text()
    a=log.index(START)
    b=log.index(END,a)
    return src,log,log[a:b],log[:a]+log[b:]

def test_original_exact_after_removing_observation_block():
    src,log,block,rest=sources()
    assert src==rest
    assert log.count(START)==1
    assert log.index("bool _lh =")<log.index(START)<log.index(END)

def test_only_log_info_no_error_or_strategy_changes():
    _,_,block,_=sources()
    assert block.count("log.info(")==2
    assert "log.error(" not in block and "log.warning(" not in block
    assert "strategy.entry" not in block and "strategy.exit" not in block

def test_four_original_label_booleans_logged_individually():
    _,_,block,_=sources()
    for label,expr in (("HH","_hh"),("HL","_hl"),("LH","_lh"),("LL","_ll")):
        assert f'if {expr}\n        p0_emit("{label}")' in block
    assert block.count('p0_emit("')==4

def test_logs_pivot_and_confirmation_time_and_original_abcde():
    _,_,b,_=sources()
    for f in ("label","symbol","tf","price","pivot_open_ms",
              "confirm_open_ms","confirm_close_ms","binance_close_ms",
              "pivot_index","confirm_index","lb","rb","a","b","c","d","e"):
        assert f'"|{f}="' in b
    for txt in ("str.tostring(time[rb])","str.tostring(time_close)",
                "str.tostring(time_close - 1)","str.tostring(bar_index - rb)"):
        assert txt in b

def test_original_ready_cutoff_no_future_data():
    _,_,b,_=sources()
    assert "barstate.ishistory" in b and "barstate.isconfirmed" in b
    assert "time_close >= p0LogStart" in b
    assert "time_close <= p0LogCutoff" in b
    assert 'timestamp("15 Oct 2026 12:42 +0000")' in b
    assert 'timestamp("13 Oct 2026 00:00 +0000")' in b

def test_summary_when_no_pivot_found():
    _,_,b,_=sources()
    assert "barstate.islastconfirmedhistory" in b
    assert "BS_P0_SUMMARY" in b
    assert "event_count=" in b

def test_original_5x5_and_source_sha_unchanged():
    src,_,_,_=sources()
    assert 'input.int(5,  "Right Bars"' in src
    assert 'input.int(5,  "Left Bars"' in src
    assert "max_lookback = input.int(300" in src
    assert sha256(src.encode()).hexdigest()=="d7e57c52b42cd1a308170702312810a2a4c89f703dbc0ba52ac12ecf4f9359b3"

def test_manifest_fixed_sources_and_legal_safety():
    src,log,_,_=sources()
    data=json.loads(META.read_text())
    assert data["original_source_sha256"]==sha256(src.encode()).hexdigest()
    assert data["log_source_sha256"]==sha256(log.encode()).hexdigest()
    assert data["was_executed_in_tradingview"] is False
    assert data["real_log_capture_available"] is False
    assert data["new_trading_veto"] is False
    assert data["production_change"] is False
