from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
from pathlib import Path

from screener_v33.spot_v4.current_macro_context_v1 import (
    build_current_macro_context, macro_context_ref
)

AS_OF=datetime(2026,10,9,13,30,tzinfo=UTC)

def _fixture():
    path=Path(__file__).parent/"test_spot_v4_current_macro_context_m4.py"
    spec=importlib.util.spec_from_file_location("m4_reaction_status_fixture",path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def test_macro_can_be_available_without_any_reaction():
    m=_fixture()
    ctx=build_current_macro_context(baseline=m.baseline(),as_of=AS_OF)
    assert ctx["status"]=="AVAILABLE"
    assert ctx["source_complete"] is True
    assert ctx["reaction_source_status"]=="NO_SNAPSHOT"
    assert ctx["reaction_source_complete"] is False
    assert ctx["reaction_missing_sources"]==[]


def test_partial_m3_cross_market_does_not_mislabel_macro_completeness():
    m=_fixture()
    ctx=build_current_macro_context(
      baseline=m.baseline(),as_of=AS_OF,
      event_states=[m.event()],reaction_snapshots=[m.reaction()],
    )
    assert ctx["status"]=="AVAILABLE"
    assert ctx["source_complete"] is True
    assert ctx["reaction_snapshot_id"]=="MRS-1"
    assert ctx["reaction_source_status"]=="PARTIAL"
    assert ctx["reaction_source_complete"] is False
    assert set(ctx["reaction_missing_sources"]) >= {
      "M3_US2Y_MISSING","M3_US10Y_MISSING","M3_DXY_MISSING","M3_OIL_MISSING",
    }
    assert ctx["degraded_sources"]==[]
    ref=macro_context_ref(ctx,observed_at=AS_OF)
    assert ref["reaction_source_status"]=="PARTIAL"
    assert ref["reaction_source_complete"] is False


def test_complete_m3_is_independent_of_m4_macro_status():
    m=_fixture()
    rx=m.reaction()
    for key,raw in rx["cross_market"].items():
        raw["status"]="AVAILABLE"
        raw["source"]="TEST_INTRADAY_"+key
        raw["observed_at"]="2026-10-09T13:29:15+00:00"
    ctx=build_current_macro_context(
      baseline=m.baseline(),as_of=AS_OF,
      event_states=[m.event()],reaction_snapshots=[rx],
    )
    assert ctx["reaction_source_status"]=="COMPLETE"
    assert ctx["reaction_source_complete"] is True
    assert ctx["reaction_missing_sources"]==[]
    assert ctx["source_complete"] is True


def test_missing_btc_flow_is_reported_separately():
    m=_fixture()
    rx=m.reaction()
    for key,raw in rx["cross_market"].items():
        raw["status"]="AVAILABLE"
        raw["source"]="TEST_INTRADAY_"+key
        raw["observed_at"]="2026-10-09T13:29:15+00:00"
    rx["flow"]["futures"]["open_interest"]={}
    rx["flow"]["spot"]["taker_buy_ratio_1h"]=None
    ctx=build_current_macro_context(
      baseline=m.baseline(),as_of=AS_OF,
      event_states=[m.event()],reaction_snapshots=[rx],
    )
    assert ctx["reaction_source_status"]=="PARTIAL"
    assert "M3_BTC_OI_MISSING" in ctx["reaction_missing_sources"]
    assert "M3_BTC_SPOT_TAKER_MISSING" in ctx["reaction_missing_sources"]
    assert ctx["source_complete"] is True


def test_stale_intraday_cross_market_cannot_mark_reaction_complete():
    m=_fixture()
    rx=m.reaction()
    for key,raw in rx["cross_market"].items():
        raw["status"]="AVAILABLE"
        raw["source"]="TEST_INTRADAY_"+key
        raw["observed_at"]="2026-10-09T13:29:15+00:00"
    rx["cross_market"]["us2y"]["observed_at"]="2026-10-09T12:00:00+00:00"
    ctx=build_current_macro_context(
      baseline=m.baseline(),as_of=AS_OF,
      event_states=[m.event()],reaction_snapshots=[rx],
    )
    assert ctx["reaction_source_status"]=="PARTIAL"
    assert "M3_US2Y_MISSING" in ctx["reaction_missing_sources"]
    assert ctx["source_complete"] is True