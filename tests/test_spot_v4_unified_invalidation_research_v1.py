from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import fcntl
import importlib.util
from pathlib import Path
import sys

import pandas as pd
import pytest

from screener_v33.spot_v4.unified_invalidation_research_v1 import (
    MODEL,
    _recovery_to_generation_gate,
    build_invalidation_registry,
    classify_invalidation_changes,
)

NOW = datetime(2026, 9, 22, 4, 0, tzinfo=UTC)


def _zigzag_frame(as_of: pd.Timestamp, interval: str, *, future: bool = False):
    step = {
        "5m": timedelta(minutes=5),
        "15m": timedelta(minutes=15),
        "1h": timedelta(hours=1),
        "4h": timedelta(hours=4),
        "1d": timedelta(days=1),
    }[interval]
    count = 60
    close_times = [
        as_of - step * (count - index)
        for index in range(count)
    ]
    values = []
    base = 100.0
    for index in range(count):
        # deterministic alternating wave with rising floor
        wave = (index % 8)
        offset = [0.0, 0.8, 1.5, 0.7, -0.3, 0.4, 1.2, 0.5][wave]
        values.append(base + index * 0.08 + offset)
    if future:
        close_times[-1] = as_of + timedelta(minutes=1)
    return pd.DataFrame(
        {
            "open_time": [stamp - step for stamp in close_times],
            "close_time": close_times,
            "open": [v - 0.05 for v in values],
            "high": [v + 0.25 for v in values],
            "low": [v - 0.25 for v in values],
            "close": values,
            "quote_volume": [1000.0 + index * 10.0 for index in range(count)],
            "taker_buy_quote": [
                (1000.0 + index * 10.0) * 0.56 for index in range(count)
            ],
        }
    )


class FakeClient:
    def __init__(
        self,
        *,
        future: bool = False,
        future_timeframe: str | None = None,
    ):
        self.future = future
        self.future_timeframe = future_timeframe
        self.calls = []

    def get_klines(self, symbol, interval, limit, as_of=None):
        self.calls.append((symbol, interval, limit, pd.Timestamp(as_of)))
        return _zigzag_frame(
            pd.Timestamp(as_of),
            interval,
            future=self.future or interval == self.future_timeframe,
        ).tail(limit)


def _context(
    oid="UO-AAA",
    symbol="AAAUSDT",
    *,
    complete=True,
    observed_at=NOW,
):
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "market_context_id": "MC-" + oid,
        "opportunity_id": oid,
        "symbol": symbol,
        "side": "LONG",
        "source_class": "PURE_BS_ONLY",
        "sources": ["PURE_BS"],
        "observed_at": observed_at.isoformat(),
        "market_data_as_of": observed_at.isoformat(),
        "context_complete": complete,
        "causal_boundary_verified": complete,
        "coin_context": {
            "latest_closed_5m_price": 105.0,
            "closed_bar_cutoff_at": (observed_at - timedelta(minutes=1)).isoformat(),
        },
        "relative_strength": {
            "coin_vs_btc_1h_pct_points": 0.5,
            "rs_slope_15m_pp": 0.1,
            "rs_slope_1h_pp": 0.1,
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def _state(*contexts, observed_at=NOW):
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "observed_at": observed_at.isoformat(),
        "counts": {"opportunities": len(contexts)},
        "contexts": list(contexts),
    }




def _recovery_gate_inputs():
    return {
        "base_disposition": "WAIT_RETEST_CANDIDATE",
        "micro_guard_state": "CLEAR",
        "execution_readiness": {
            "causal_boundary_verified": True,
            "gate_pass": True,
            "state": "EXECUTION_READY_NORMAL_RETEST",
            "mode": "NORMAL_RETEST",
        },
        "support_resistance_geometry": {
            "causal_boundary_verified": True,
            "resistance_entry_gate": {
                "gate_pass": True,
                "state": "BREAKOUT_RETEST_ACCEPTED",
            },
        },
        "momentum_flow_guard": {
            "closed_bar_only": True,
            "gate_pass": True,
            "state": "MOMENTUM_FLOW_HEALTHY",
        },
    }


def test_phase3_recovery_gate_allows_recovered_wait_retest_to_reach_generation():
    gate = _recovery_to_generation_gate(**_recovery_gate_inputs())
    assert gate["gate_pass"] is True
    assert gate["state"] == "RECOVERY_CONFIRMED_FOR_GENERATION"
    assert gate["base_research_disposition"] == "WAIT_RETEST_CANDIDATE"
    assert gate["effective_research_disposition"] == "GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE"
    assert gate["research_thesis_ceiling_override_only"] is True
    assert gate["generation_freshness_still_owned_by_m14"] is True
    assert gate["final_entry_and_ready_gates_unchanged"] is True


@pytest.mark.parametrize(
    ("mutator", "expected_reason"),
    [
        (
            lambda x: x["support_resistance_geometry"]["resistance_entry_gate"].update(
                gate_pass=False, state="WAIT_INSIDE_ACTIVE_RESISTANCE"
            ),
            "ACTIVE_RESISTANCE_NOT_CLEARED",
        ),
        (
            lambda x: x["execution_readiness"].update(
                gate_pass=False, state="WAIT_5M_BEARISH_STRUCTURE", mode=None
            ),
            "EXECUTION_READINESS_NOT_READY",
        ),
        (
            lambda x: x["momentum_flow_guard"].update(
                gate_pass=False, state="WAIT_COOLING"
            ),
            "MOMENTUM_FLOW_NOT_READY",
        ),
        (
            lambda x: x.update(micro_guard_state="HIGH_MICRO"),
            "MICRO_GUARD_NOT_CLEAR",
        ),
        (
            lambda x: x["execution_readiness"].update(
                causal_boundary_verified=False
            ),
            "EXECUTION_EVIDENCE_NONCAUSAL",
        ),
        (
            lambda x: x.update(base_disposition="GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE"),
            "BASE_DISPOSITION_NOT_WAIT_RETEST",
        ),
    ],
)
def test_phase3_recovery_gate_preserves_negative_controls(mutator, expected_reason):
    data = _recovery_gate_inputs()
    mutator(data)
    gate = _recovery_to_generation_gate(**data)
    assert gate["gate_pass"] is False
    assert gate["effective_research_disposition"] == data["base_disposition"]
    assert expected_reason in gate["failure_reasons"]

def test_phase3_preserves_identity_and_has_no_authority():
    state = build_invalidation_registry(
        market_context_state=_state(_context()),
        client=FakeClient(),
        evaluated_at=NOW + timedelta(seconds=5),
    )
    assert state["model"] == MODEL
    assert state["counts"]["opportunities"] == 1
    row = state["contexts"][0]
    assert row["opportunity_id"] == "UO-AAA"
    assert row["market_context_id"] == "MC-UO-AAA"
    assert state["opportunity_identity_preserved"] is True
    assert state["market_context_identity_preserved"] is True
    assert state["strategy_mutation"] is False
    assert state["entry_mutation"] is False
    assert state["invalidation_mutation"] is False
    assert state["ready_mutation"] is False
    assert state["paper_mutation"] is False
    assert state["telegram_mutation"] is False
    assert state["be_mutation"] is False
    assert state["live_order_change"] is False
    assert state["decision_authority"] == "NONE"
    assert state["execution_effect"] == "NONE"


def test_phase3_separates_generation_and_thesis_invalidation():
    state = build_invalidation_registry(
        market_context_state=_state(_context()),
        client=FakeClient(),
        evaluated_at=NOW + timedelta(seconds=5),
    )
    row = state["contexts"][0]
    generation = row["generation_invalidation"]
    thesis = row["thesis_invalidation"]
    assert generation["scope"] == "GENERATION"
    assert generation["timeframe"] == "5m"
    assert generation["canonical_sl"] is False
    assert thesis["scope"] == "THESIS"
    assert thesis["timeframe"] == "15m"
    assert thesis["canonical_sl"] is False
    assert row["micro_invalidation_guard"]["canonical_threshold"] is False
    sr = row["support_resistance_geometry"]
    assert sr["causal_boundary_verified"] is True
    assert sr["market_data_as_of"] == NOW.isoformat().replace("+00:00", "Z")
    assert sr["policy"] == "SNR_STRUCTURAL_BUFFER_AT_GENERATION_BOUNDARY_V1"
    assert sr["resistance_entry_gate"]["policy"] == "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1"
    assert isinstance(sr["resistance_entry_gate"]["gate_pass"], bool)
    er = row["execution_readiness"]
    assert er["policy"] == "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1"
    assert er["causal_boundary_verified"] is True
    assert er["uses_flow_or_momentum_inputs"] is False
    mf = row["momentum_flow_guard"]
    assert mf["policy"] == "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1"
    assert mf["closed_bar_only"] is True
    assert mf["flow"]["available"] is True
    assert row["research_thesis_risk_ceiling_pct"] == pytest.approx(3.0)


def test_phase3_projects_existing_owned_htf_and_explicit_lane_gaps():
    state = build_invalidation_registry(
        market_context_state=_state(_context()),
        client=FakeClient(),
        evaluated_at=NOW + timedelta(seconds=5),
    )
    row = state["contexts"][0]
    mtf = row["multi_timeframe_structure"]

    assert mtf["model"] == "SPOT_V4_M10_MULTI_TIMEFRAME_STRUCTURE_V1"
    assert tuple(mtf["timeframes"]) == (
        "1w", "1d", "4h", "1h", "15m", "5m", "1m"
    )
    assert mtf["available_timeframes"] == ["1d", "4h", "1h", "15m", "5m"]
    assert mtf["unavailable_timeframes"] == ["1w", "1m"]
    assert mtf["decision_authority"] == "NONE"
    assert mtf["execution_effect"] == "NONE"
    assert mtf["ready_mutation"] is False
    assert state["counts"]["htf_structure_complete"] == 1

    for timeframe in ("1d", "4h", "1h", "15m", "5m"):
        payload = mtf["timeframes"][timeframe]
        assert payload["availability"] == "AVAILABLE"
        assert payload["status"] == "AVAILABLE"
        assert payload["causal_boundary_verified"] is True
        assert payload["closed_bar_cutoff"] <= row["market_data_as_of"]
        assert payload["latest_high_label"] in {"HH", "LH"}
        assert payload["latest_low_label"] in {"HL", "LL"}

    assert mtf["timeframes"]["1w"]["availability"] == "UNAVAILABLE"
    assert mtf["timeframes"]["1w"]["reason"] == (
        "M10_OWNER_DOES_NOT_PUBLISH_1W_STRUCTURE"
    )
    assert mtf["timeframes"]["1m"]["availability"] == "UNAVAILABLE"
    assert mtf["timeframes"]["1m"]["reason"] == (
        "M10_OWNER_DOES_NOT_PUBLISH_1M_STRUCTURE"
    )
    assert row["source_cutoffs"]["1d_closed_bar_cutoff_at"]
    assert row["source_cutoffs"]["4h_closed_bar_cutoff_at"]
    assert row["source_cutoffs"]["1h_closed_bar_cutoff_at"]


def test_phase3_htf_integrity_failure_does_not_destroy_existing_ltf_structure():
    state = build_invalidation_registry(
        market_context_state=_state(_context()),
        client=FakeClient(future_timeframe="4h"),
        evaluated_at=NOW + timedelta(seconds=5),
    )
    row = state["contexts"][0]
    mtf = row["multi_timeframe_structure"]

    assert row["geometry_complete"] is True
    assert row["causal_boundary_verified"] is True
    assert mtf["timeframes"]["15m"]["availability"] == "AVAILABLE"
    assert mtf["timeframes"]["5m"]["availability"] == "AVAILABLE"
    for timeframe in ("1d", "4h", "1h"):
        assert mtf["timeframes"][timeframe]["availability"] == "UNAVAILABLE"
        assert mtf["timeframes"][timeframe]["reason"] == (
            "WAIT_INTEGRITY_FUTURE_CLOSED_BAR"
        )
    assert state["counts"]["htf_structure_complete"] == 0
    assert state["ready_mutation"] is False


def test_phase3_uses_exact_phase2_observation_boundary():
    client = FakeClient()
    state = build_invalidation_registry(
        market_context_state=_state(_context()),
        client=client,
        evaluated_at=NOW + timedelta(minutes=2),
    )
    assert state["market_data_as_of"] == NOW.isoformat().replace("+00:00", "Z")
    assert client.calls
    assert all(call[3] == pd.Timestamp(NOW) for call in client.calls)


def test_phase3_incomplete_context_waits_without_market_fetch():
    client = FakeClient()
    state = build_invalidation_registry(
        market_context_state=_state(_context(complete=False)),
        client=client,
        evaluated_at=NOW + timedelta(seconds=5),
    )
    row = state["contexts"][0]
    assert row["research_disposition"] == "WAIT_CONTEXT"
    assert row["geometry_complete"] is False
    assert client.calls == []


def test_phase3_future_bar_is_rejected_not_promoted():
    state = build_invalidation_registry(
        market_context_state=_state(_context()),
        client=FakeClient(future=True),
        evaluated_at=NOW + timedelta(seconds=5),
    )
    row = state["contexts"][0]
    assert row["geometry_complete"] is False
    assert row["causal_boundary_verified"] is False
    assert "PHASE3_FUTURE_BAR" in row["error_code"]
    assert state["ready_mutation"] is False
    assert state["invalidation_mutation"] is False


def test_phase3_stale_upstream_fails_closed():
    old = NOW - timedelta(hours=1)
    with pytest.raises(ValueError, match="UNIFIED_MARKET_CONTEXT_SOURCE_STALE"):
        build_invalidation_registry(
            market_context_state=_state(_context(observed_at=old), observed_at=old),
            client=FakeClient(),
            evaluated_at=NOW,
        )


def test_phase3_event_ledger_ignores_reference_jitter_but_tracks_state_change():
    first = build_invalidation_registry(
        market_context_state=_state(_context()),
        client=FakeClient(),
        evaluated_at=NOW + timedelta(seconds=5),
    )
    events = classify_invalidation_changes(None, first)
    assert len(events) == 1
    assert events[0]["event"] == "INVALIDATION_GEOMETRY_INITIALIZED"

    second = deepcopy(first)
    second["contexts"][0]["entry_reference_observed"] = 999.0
    assert classify_invalidation_changes(first, second) == []

    second["contexts"][0]["research_disposition"] = "WAIT_RETEST_CANDIDATE"
    changed = classify_invalidation_changes(first, second)
    assert len(changed) == 1
    assert changed[0]["event"] == "INVALIDATION_GEOMETRY_STATE_CHANGED"


def _load_runner_module():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_unified_invalidation_research_v1.py"
    )
    spec = importlib.util.spec_from_file_location("phase3_runner_lock_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_phase3_runner_serializes_state_writers(tmp_path):
    runner = _load_runner_module()
    with runner._exclusive_state_lock(tmp_path):
        lock_path = tmp_path / ".runner.lock"
        with lock_path.open("a+", encoding="utf-8") as second:
            with pytest.raises(BlockingIOError):
                fcntl.flock(second.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def _fib_test_300():
    import numpy as np
    i=np.arange(300)
    vals=np.where(i<155,120-.08*i,120-.08*155+.14*(i-155))
    vals=vals+1.2*np.sin(i*np.pi/6)
    ts=pd.date_range("2026-10-28T00:00:00Z",periods=300,freq="15min")
    return pd.DataFrame({"open_time":ts-pd.Timedelta(minutes=15),
        "close_time":ts,"open":vals-.1,"high":vals+.35,"low":vals-.35,
        "close":vals})


def test_fib_m10_native_300_bos_and_confirmed_swings():
    from screener_v33.spot_v4.unified_invalidation_research_v1 import build_m10_fib15m_shadow_evidence as build
    p=build(frame15=_fib_test_300(),as_of="2026-10-31T03:00:00Z",
        opportunity_id="UO-1",generation_id="UG-1",symbol="TESTUSDT")
    assert p["status"]=="AVAILABLE",p
    s=p["swing"]
    assert pd.Timestamp(s["low_at"]) < pd.Timestamp(s["high_at"])
    assert pd.Timestamp(s["high_confirmed_at"]) < pd.Timestamp(s["bos_at"])
    assert pd.Timestamp(s["bos_at"]) <= pd.Timestamp(s["market_data_as_of"])
    assert p["ready_mutation"] is False


def test_fib_m10_300_closed_bars_future_gap_short_history_rejected():
    from screener_v33.spot_v4.unified_invalidation_research_v1 import build_m10_fib15m_shadow_evidence as build
    f=_fib_test_300()
    kw={"opportunity_id":"UO-1","generation_id":"UG-1","symbol":"TESTUSDT"}
    assert build(frame15=f,as_of="2026-10-31T01:00:00Z",**kw)["reason"]=="FUTURE_OR_INVALID_15M_BAR"
    assert build(frame15=f.head(299),as_of="2026-10-31T03:00:00Z",**kw)["reason"]=="INSUFFICIENT_300_CLOSED_15M"
    g=f.copy();g.loc[200:,"close_time"]+=pd.Timedelta(minutes=15)
    assert build(frame15=g,as_of="2026-10-31T03:30:00Z",**kw)["reason"]=="NONCONTIGUOUS_15M_BARS"


def test_fib_m10_bearish_break_retires_bullish_bos():
    from screener_v33.spot_v4.unified_invalidation_research_v1 import build_m10_fib15m_shadow_evidence as build
    f=_fib_test_300()
    f.loc[297:,["open","high","low","close"]]=[
        [100.,101.,99.,100.],[98.,99.,97.,98.],[96.,97.,95.,96.]]
    p=build(frame15=f,as_of="2026-10-31T03:00:00Z",
        opportunity_id="UO-1",generation_id="UG-1",symbol="TESTUSDT")
    assert p["status"]=="UNAVAILABLE"
    assert p["reason"]=="NO_ACTIVE_BULLISH_CHOCH_BOS"

