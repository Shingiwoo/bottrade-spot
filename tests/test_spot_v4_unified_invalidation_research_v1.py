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
    build_invalidation_registry,
    classify_invalidation_changes,
)

NOW = datetime(2026, 9, 22, 4, 0, tzinfo=UTC)


def _zigzag_frame(as_of: pd.Timestamp, interval: str, *, future: bool = False):
    minutes = 5 if interval == "5m" else 15
    count = 60
    close_times = [
        as_of - pd.Timedelta(minutes=minutes * (count - index))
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
        close_times[-1] = as_of + pd.Timedelta(minutes=1)
    return pd.DataFrame(
        {
            "open_time": [stamp - pd.Timedelta(minutes=minutes) for stamp in close_times],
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
    def __init__(self, *, future: bool = False):
        self.future = future
        self.calls = []

    def get_klines(self, symbol, interval, limit, as_of=None):
        self.calls.append((symbol, interval, limit, pd.Timestamp(as_of)))
        return _zigzag_frame(pd.Timestamp(as_of), interval, future=self.future).tail(limit)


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
