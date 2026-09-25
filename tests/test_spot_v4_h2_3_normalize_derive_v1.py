from __future__ import annotations
import importlib.util
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"scripts"/"spot_v4_h2_3_normalize_derive_v1.py"
spec=importlib.util.spec_from_file_location("h23",P)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec);sys.modules[spec.name]=M;spec.loader.exec_module(M)


def raw(ts_open,ts_close,o="1",h="2",l="0.5",c="1.5",v="3",q="4",n="5",tb="1",tq="2"):
    return [str(ts_open),o,h,l,c,v,str(ts_close),q,n,tb,tq,"0"]


def test_timestamp_normalization_ms_and_us():
    assert M.normalize_epoch_ms(1704067200000)==(1704067200000,"MILLISECONDS")
    assert M.normalize_epoch_ms(1735689600000000)==(1735689600000,"MICROSECONDS")


def test_raw_row_2025_close_time_floor_preserves_ms_semantics():
    c,u=M.parse_raw_row(raw(1735689600000000,1735689659999999))
    assert u=="MICROSECONDS"
    assert c.open_time_ms==1735689600000
    assert c.close_time_ms==1735689659999


def test_fixed_bucket_alignment():
    t=1704067260000
    assert M.bucket_start_ms(t,"5m")==1704067200000
    assert M.bucket_start_ms(t,"1h")==1704067200000
    assert M.bucket_start_ms(t,"1d")==1704067200000


def test_weekly_bucket_is_monday_utc():
    # 2024-01-03 belongs to Monday 2024-01-01.
    wed=1704240000000
    assert M.bucket_start_ms(wed,"W1")==1704067200000


def test_complete_5m_ohlcv():
    candles=[]
    for i in range(5):
        c,_=M.parse_raw_row(raw(
            1704067200000+i*60000,
            1704067259999+i*60000,
            o=str(10+i),h=str(12+i),l=str(9-i),c=str(11+i),
            v="1",q="2",n="3",tb="0.5",tq="1",
        ))
        candles.append(c)
    a=M.start_agg(candles[0],"5m")
    for c in candles[1:]: M.add_agg(a,c)
    x=M.finalize_agg(a,"5m")
    assert x is not None
    assert x["open"]==10.0 and x["close"]==15.0
    assert x["high"]==16.0 and x["low"]==5.0
    assert x["volume"]==5.0 and x["quote_asset_volume"]==10.0
    assert x["trade_count"]==15 and x["source_bar_count"]==5


def test_incomplete_bucket_is_dropped():
    c,_=M.parse_raw_row(raw(1704067260000,1704067319999))
    a=M.start_agg(c,"5m")
    assert M.finalize_agg(a,"5m") is None

def test_critical_workload_contract_is_exact():
    assert M.CRITICAL_SERVICES == (
        "spot-v4-a2-incremental-refresh-v1.service",
        "spot-v4-unified-bs-v1.service",
        "spot-v4-canonical-signal-dev-paper-v1.service",
    )

def test_expected_source_timestamp_unit_boundary():
    assert M.expected_source_timestamp_unit("2024-12") == "MILLISECONDS"
    assert M.expected_source_timestamp_unit("2025-01") == "MICROSECONDS"
    assert M.expected_source_timestamp_unit("2026-09") == "MICROSECONDS"
