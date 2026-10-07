from __future__ import annotations

from copy import deepcopy
import fcntl
import importlib.util
import sys
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

import pandas as pd
import pytest

from screener_v33.spot_v4.unified_market_context_v1 import (
    MODEL,
    apply_resilience_memory,
    build_market_context_registry,
    classify_context_changes,
)


NOW = datetime(2026, 9, 22, 3, 20, tzinfo=UTC)


class FakeClient:
    def __init__(self, *, future_bar: bool = False):
        self.future_bar = future_bar
        self.calls: list[tuple[str, str, int, pd.Timestamp]] = []

    def get_klines(self, symbol, interval, limit, as_of=None):
        stamp = pd.Timestamp(as_of)
        self.calls.append((symbol, interval, limit, stamp))
        minutes = 5 if interval == "5m" else 15
        count = max(limit, 110)
        close_times = [
            stamp - pd.Timedelta(minutes=minutes * (count - index))
            for index in range(count)
        ]
        if self.future_bar:
            close_times[-1] = stamp + pd.Timedelta(minutes=1)
        base = 100.0 if symbol == "BTCUSDT" else 10.0
        step = 0.0004 if symbol == "BTCUSDT" else 0.0008
        closes = [base * (1.0 + index * step) for index in range(count)]
        return pd.DataFrame(
            {
                "close_time": close_times[-limit:],
                "close": closes[-limit:],
                "high": [value * 1.002 for value in closes[-limit:]],
            }
        )


def _unified(*rows):
    return {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.0.0",
        "evaluated_at": (NOW - timedelta(seconds=5)).isoformat(),
        "counts": {"union": len(rows)},
        "opportunities": list(rows),
    }


def _opp(symbol: str, oid: str, source_class: str = "PURE_BS_ONLY"):
    return {
        "opportunity_id": oid,
        "symbol": symbol,
        "side": "LONG",
        "first_seen_at": (NOW - timedelta(hours=2)).isoformat(),
        "last_evaluated_at": (NOW - timedelta(seconds=5)).isoformat(),
        "source_class": source_class,
        "sources": ["PURE_BS"] if source_class == "PURE_BS_ONLY" else ["FRESH_ROTATION"],
        "decision_authority": "NONE",
        "shadow_only": True,
    }


def _usdt_history(path: Path) -> None:
    rows = []
    for minutes, value in ((300, 6.4), (240, 6.35), (60, 6.3), (15, 6.25), (5, 6.2)):
        at = NOW - timedelta(minutes=minutes)
        rows.append(
            {
                "observed_at": at.isoformat(),
                "usdt_d_pct": value,
                "usdt_d_pct_ema": value - 0.01,
                "source": "TEST",
            }
        )
    rows.append(
        {
            "observed_at": (NOW + timedelta(minutes=5)).isoformat(),
            "usdt_d_pct": 99.0,
            "usdt_d_pct_ema": 99.0,
            "source": "FUTURE_FORBIDDEN",
        }
    )
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )


def test_phase2_preserves_opportunity_identity_and_has_no_decision_authority(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    state = build_market_context_registry(
        unified_state=_unified(
            _opp("AAAUSDT", "UO-AAA"),
            _opp("BBBUSDT", "UO-BBB", "FRESH_ROTATION_ONLY"),
        ),
        client=FakeClient(),
        usdt_history_path=history,
        evaluated_at=NOW,
    )

    assert state["model"] == MODEL
    assert state["counts"]["opportunities"] == 2
    assert state["counts"]["context_complete"] == 2
    assert [row["opportunity_id"] for row in state["contexts"]] == [
        "UO-AAA",
        "UO-BBB",
    ]
    assert state["source_identity_preserved"] is True
    assert state["opportunity_mutation"] is False
    assert state["provenance_mutation"] is False
    assert state["strategy_mutation"] is False
    assert state["ready_mutation"] is False
    assert state["paper_mutation"] is False
    assert state["telegram_mutation"] is False
    assert state["be_mutation"] is False
    assert state["live_order_change"] is False
    assert all(row["decision_authority"] == "NONE" for row in state["contexts"])
    assert all(row["causal_boundary_verified"] is True for row in state["contexts"])
    assert all(
        row["relative_strength"]["relative_strength_1h_state"] == "OUTPERFORMING"
        for row in state["contexts"]
    )
    assert all(
        row["relative_strength"]["rs_slope_15m_pp"] is not None
        and row["relative_strength"]["rs_slope_1h_pp"] is not None
        and row["relative_strength"]["rs_slope_4h_pp"] is not None
        and row["relative_strength"]["coin_vs_btc_24h_pct_points"] is not None
        and row["relative_strength"]["relative_strength_multi_horizon_complete"] is True
        for row in state["contexts"]
    )


def test_phase2_uses_only_causal_usdt_sample(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    state = build_market_context_registry(
        unified_state=_unified(_opp("AAAUSDT", "UO-AAA")),
        client=FakeClient(),
        usdt_history_path=history,
        evaluated_at=NOW,
    )
    row = state["contexts"][0]
    assert row["usdt_d"]["usdt_d_pct"] == pytest.approx(6.2)
    assert row["usdt_d"]["usdt_d_source"] == "TEST"
    assert row["source_cutoffs"]["usdt_d_sample_at"] <= NOW.isoformat().replace("+00:00", "Z")
    assert row["retrospective_join"] is False
    assert row["future_source_read"] is False
    assert row["outcome_source_read"] is False


def test_phase2_stale_unified_opportunity_fails_closed(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    unified = _unified(_opp("AAAUSDT", "UO-AAA"))
    unified["evaluated_at"] = (NOW - timedelta(hours=1)).isoformat()
    with pytest.raises(ValueError, match="UNIFIED_OPPORTUNITY_SOURCE_STALE"):
        build_market_context_registry(
            unified_state=unified,
            client=FakeClient(),
            usdt_history_path=history,
            evaluated_at=NOW,
        )


def test_phase2_future_market_bar_is_recorded_incomplete_not_promoted(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    state = build_market_context_registry(
        unified_state=_unified(_opp("AAAUSDT", "UO-AAA")),
        client=FakeClient(future_bar=True),
        usdt_history_path=history,
        evaluated_at=NOW,
    )
    row = state["contexts"][0]
    assert row["context_complete"] is False
    assert row["causal_boundary_verified"] is False
    assert "UNIFIED_MARKET_CONTEXT_FUTURE_SOURCE" in row["error_code"]
    assert row["decision_authority"] == "NONE"
    assert state["ready_mutation"] is False


def test_change_ledger_is_state_change_not_numeric_jitter(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    first = build_market_context_registry(
        unified_state=_unified(_opp("AAAUSDT", "UO-AAA")),
        client=FakeClient(),
        usdt_history_path=history,
        evaluated_at=NOW,
    )
    initialized = classify_context_changes(None, first)
    assert len(initialized) == 1
    assert initialized[0]["event"] == "MARKET_CONTEXT_INITIALIZED"

    second = deepcopy(first)
    second["contexts"][0]["coin_context"]["ret_1h_pct"] = 123.0
    assert classify_context_changes(first, second) == []

    second["contexts"][0]["relative_strength"]["relative_strength_1h_state"] = (
        "UNDERPERFORMING"
    )
    changed = classify_context_changes(first, second)
    assert len(changed) == 1
    assert changed[0]["event"] == "MARKET_CONTEXT_STATE_CHANGED"


def test_phase2_rejects_upstream_count_or_identity_corruption(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    unified = _unified(_opp("AAAUSDT", "UO-AAA"))
    unified["counts"]["union"] = 2
    with pytest.raises(ValueError, match="UNIFIED_OPPORTUNITY_COUNT_MISMATCH"):
        build_market_context_registry(
            unified_state=unified,
            client=FakeClient(),
            usdt_history_path=history,
            evaluated_at=NOW,
        )


def _load_runner_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_unified_market_context_v1.py"
    spec = importlib.util.spec_from_file_location("phase2_runner_lock_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_phase2_runner_serializes_state_writers(tmp_path):
    runner = _load_runner_module()
    with runner._exclusive_state_lock(tmp_path):
        lock_path = tmp_path / ".runner.lock"
        assert lock_path.exists()
        with lock_path.open("a+", encoding="utf-8") as second:
            with pytest.raises(BlockingIOError):
                fcntl.flock(second.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    with lock_path.open("a+", encoding="utf-8") as second:
        fcntl.flock(second.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(second.fileno(), fcntl.LOCK_UN)


def _memory_state(observed_at: datetime, *, resilience: dict) -> dict:
    return {
        "model": MODEL,
        "schema_version": "1.4.0",
        "observed_at": observed_at.isoformat().replace("+00:00", "Z"),
        "counts": {},
        "contexts": [{
            "opportunity_id": "UO-AAA",
            "symbol": "AAAUSDT",
            "observed_at": observed_at.isoformat().replace("+00:00", "Z"),
            "market_pressure_resilience": resilience,
        }],
    }


def test_resilience_memory_retains_recent_proven_after_pressure_clears():
    active_resilience = {
        "resilience_class": "DEFENSIVE_OUTPERFORMER",
        "resilience_score": 82.0,
        "confirmation_state": "TACTICAL_5M_15M",
        "risk_off_frames": ["5m", "15m"],
        "timeframes": {"5m": {"btc_return_pct": -0.4, "coin_return_pct": 0.1}},
    }
    first = apply_resilience_memory(
        None,
        _memory_state(NOW, resilience=active_resilience),
    )
    memory = first["contexts"][0]["market_pressure_resilience_memory"]
    assert memory["state"] == "ACTIVE"
    assert memory["ttl_minutes"] == 45.0

    neutral_resilience = {
        "resilience_class": "NOT_TESTED_RISK_OFF",
        "resilience_score": None,
        "confirmation_state": "NO_RISK_OFF_PRESSURE",
        "risk_off_frames": [],
        "timeframes": {},
    }
    second = apply_resilience_memory(
        first,
        _memory_state(NOW + timedelta(minutes=10), resilience=neutral_resilience),
    )
    recent = second["contexts"][0]["market_pressure_resilience_memory"]
    assert recent["state"] == "RECENT_PROVEN"
    assert recent["resilience_class"] == "DEFENSIVE_OUTPERFORMER"
    assert recent["age_minutes"] == pytest.approx(10.0)


def test_resilience_memory_confirmed_1h_survives_neutral_refresh_for_two_hours():
    active_resilience = {
        "resilience_class": "COUNTER_MARKET_LEADER",
        "resilience_score": 100.0,
        "confirmation_state": "CONFIRMED_WITH_1H",
        "risk_off_frames": ["1h"],
        "timeframes": {},
    }
    first = apply_resilience_memory(None, _memory_state(NOW, resilience=active_resilience))
    neutral = {
        "resilience_class": "NOT_TESTED_RISK_OFF",
        "resilience_score": None,
        "confirmation_state": "NO_RISK_OFF_PRESSURE",
        "risk_off_frames": [],
        "timeframes": {},
    }
    second = apply_resilience_memory(
        first,
        _memory_state(NOW + timedelta(minutes=90), resilience=neutral),
    )
    memory = second["contexts"][0]["market_pressure_resilience_memory"]
    assert memory["state"] == "RECENT_PROVEN"
    assert memory["ttl_minutes"] == 120.0


def test_resilience_memory_is_invalidated_by_new_failed_risk_off_test():
    active_resilience = {
        "resilience_class": "RELATIVE_OUTPERFORMER",
        "resilience_score": 65.0,
        "confirmation_state": "EARLY_5M_ONLY",
        "risk_off_frames": ["5m"],
        "timeframes": {},
    }
    first = apply_resilience_memory(None, _memory_state(NOW, resilience=active_resilience))
    failed = {
        "resilience_class": "UNDERPERFORMER",
        "resilience_score": 20.0,
        "confirmation_state": "EARLY_5M_ONLY",
        "risk_off_frames": ["5m"],
        "timeframes": {},
    }
    second = apply_resilience_memory(
        first,
        _memory_state(NOW + timedelta(minutes=5), resilience=failed),
    )
    memory = second["contexts"][0]["market_pressure_resilience_memory"]
    assert memory["state"] == "INVALIDATED_BY_NEW_PRESSURE"


def _macro_context(*, status="UNAVAILABLE", as_of=NOW, complete=False):
    return {
        "schema":"SPOT_V4_CURRENT_MACRO_CONTEXT_V1",
        "schema_version":"1.0.0",
        "status":status,
        "macro_context_id":"CMC-TEST" if status != "UNAVAILABLE" else None,
        "as_of_timestamp":as_of.isoformat().replace("+00:00","Z"),
        "baseline_id":"MW-TEST" if status != "UNAVAILABLE" else None,
        "active_revision_id":None,
        "event_state_id":None,
        "reaction_snapshot_id":None,
        "source_complete":complete,
        "degraded_sources":[] if complete else ["TEST_DEGRADED"],
        "decision_authority":"NONE",
        "ready_effect":"NONE",
        "execution_effect":"NONE",
    }


def test_m4_unavailable_macro_does_not_fail_core_context(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    state = build_market_context_registry(
        unified_state=_unified(_opp("AAAUSDT", "UO-AAA")),
        client=FakeClient(),
        usdt_history_path=history,
        evaluated_at=NOW,
        current_macro_context=_macro_context(),
    )
    row=state["contexts"][0]
    assert state["schema_version"]=="1.7.0"
    assert state["current_macro_context"]["status"]=="UNAVAILABLE"
    assert row["context_complete"] is True
    assert row["macro_context_ref"]["status"]=="UNAVAILABLE"
    assert state["macro_context_policy"]["core_context_gate"] is False


def test_m4_stale_macro_does_not_fail_core_context(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    state = build_market_context_registry(
        unified_state=_unified(_opp("AAAUSDT", "UO-AAA")),
        client=FakeClient(),
        usdt_history_path=history,
        evaluated_at=NOW,
        current_macro_context=_macro_context(status="STALE", complete=False),
    )
    assert state["contexts"][0]["context_complete"] is True
    assert state["contexts"][0]["macro_context_ref"]["status"]=="STALE"


def test_m4_future_macro_context_rejected(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    with pytest.raises(ValueError, match="MACRO_CONTEXT_FROM_FUTURE"):
        build_market_context_registry(
            unified_state=_unified(_opp("AAAUSDT", "UO-AAA")),
            client=FakeClient(),
            usdt_history_path=history,
            evaluated_at=NOW,
            current_macro_context=_macro_context(as_of=NOW+timedelta(minutes=1)),
        )
