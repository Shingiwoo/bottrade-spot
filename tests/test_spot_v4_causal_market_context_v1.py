from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys

import pandas as pd
import pytest

from screener_v33.spot_v4.causal_market_context_v1 import (
    build_causal_market_context, _verified_closed_15m_return_24h,
)
from screener_v33.spot_v4.multi_strategy_paper import (
    build_continuation_decision_context,
)


DECISION = datetime(2026, 9, 19, 11, 30, tzinfo=UTC)


class FakeClient:
    def __init__(self, *, future_bar: bool = False):
        self.calls: list[tuple[str, str, int, pd.Timestamp]] = []
        self.future_bar = future_bar

    def get_klines(self, symbol, interval, limit, as_of=None):
        stamp = pd.Timestamp(as_of)
        self.calls.append((symbol, interval, limit, stamp))
        minutes = 5 if interval == "5m" else 15
        count = max(limit, 60)
        close_times = [
            stamp - pd.Timedelta(minutes=minutes * (count - index))
            for index in range(count)
        ]
        if self.future_bar:
            close_times[-1] = stamp + pd.Timedelta(minutes=1)
        base = 100.0 if symbol == "BTCUSDT" else 10.0
        closes = [base * (1.0 + index * 0.0005) for index in range(count)]
        return pd.DataFrame(
            {
                "close_time": close_times[-limit:],
                "close": closes[-limit:],
                "high": [value * 1.001 for value in closes[-limit:]],
            }
        )


def _usdt_history(path: Path) -> None:
    rows = []
    for minutes, value in ((300, 5.0), (240, 5.1), (60, 5.2), (15, 5.3), (5, 5.4)):
        at = DECISION - timedelta(minutes=minutes)
        rows.append(
            {
                "observed_at": at.isoformat(),
                "usdt_d_pct": value,
                "usdt_d_pct_ema": value - 0.01,
                "source": "TEST",
            }
        )
    # This future row must never become the causal sample.
    rows.append(
        {
            "observed_at": (DECISION + timedelta(minutes=5)).isoformat(),
            "usdt_d_pct": 99.0,
            "usdt_d_pct_ema": 99.0,
            "source": "FUTURE_FORBIDDEN",
        }
    )
    path.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )


def _context(tmp_path: Path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    client = FakeClient()
    context = build_causal_market_context(
        client=client,
        symbol="ZRXUSDT",
        source_identity_type="generation_id",
        source_identity="SG-TEST",
        decision_at=DECISION,
        usdt_history_path=history,
        captured_at=DECISION + timedelta(seconds=2),
    )
    return context, client


def test_generation_context_is_source_neutral_and_point_in_time(tmp_path):
    context, client = _context(tmp_path)

    assert context["source_identity_type"] == "generation_id"
    assert context["source_identity"] == "SG-TEST"
    assert context["generation_id"] == "SG-TEST"
    assert context["detection_id"] is None
    assert context["symbol"] == "ZRXUSDT"
    assert context["decision_at"] == "2026-09-19T11:30:00Z"
    assert context["causal_boundary_verified"] is True
    assert context["retrospective_join"] is False
    assert context["future_source_read"] is False
    assert context["outcome_source_read"] is False
    assert context["context_complete"] is True
    assert context["usdt_d"]["usdt_d_pct"] == pytest.approx(5.4)
    assert context["usdt_d"]["usdt_d_source"] == "TEST"
    assert all(call[3] == pd.Timestamp(DECISION) for call in client.calls)
    assert len(client.calls) == 5
    assert ("BTCUSDT", "15m", 120, pd.Timestamp(DECISION)) in client.calls
    assert ("ZRXUSDT", "15m", 120, pd.Timestamp(DECISION)) in client.calls
    rs = context["relative_strength"]
    assert rs["coin_vs_btc_24h_pct_points"] is not None
    assert rs["rs_slope_4h_pp"] is not None
    assert rs["relative_strength_multi_horizon_complete"] is True


def test_future_market_bar_is_rejected(tmp_path):
    history = tmp_path / "usdt_d_history.jsonl"
    _usdt_history(history)
    with pytest.raises(ValueError, match="CAUSAL_MARKET_CONTEXT_FUTURE_SOURCE"):
        build_causal_market_context(
            client=FakeClient(future_bar=True),
            symbol="ZRXUSDT",
            source_identity_type="generation_id",
            source_identity="SG-TEST",
            decision_at=DECISION,
            usdt_history_path=history,
            captured_at=DECISION,
        )


def test_continuation_context_requires_matching_generation_identity(tmp_path):
    context, _ = _context(tmp_path)
    ready = {
        "state": "V4_SHADOW_READY",
        "symbol": "ZRXUSDT",
        "generation_id": "SG-OTHER",
        "ready_at": DECISION.isoformat(),
    }
    with pytest.raises(ValueError, match="IDENTITY_MISMATCH"):
        build_continuation_decision_context(ready, market_context=context)


def test_continuation_context_freezes_causal_market_before_snapshot(tmp_path):
    context, _ = _context(tmp_path)
    ready = {
        "state": "V4_SHADOW_READY",
        "symbol": "ZRXUSDT",
        "generation_id": "SG-TEST",
        "ready_at": DECISION.isoformat(),
    }
    frozen = build_continuation_decision_context(ready, market_context=context)
    assert frozen["context_model"] == "SPOT_V4_CONTINUATION_DECISION_CONTEXT_V2"
    assert frozen["market_context_status"] == "AVAILABLE_CAUSAL_SOURCE_JOIN"
    assert frozen["market_context"]["source_identity"] == "SG-TEST"
    assert frozen["retrospective_market_join_allowed"] is False


def _load_sop_module(app_root: Path):
    path = app_root / "scripts" / "spot_v4_sop_analysis_packet_v1.py"
    spec = importlib.util.spec_from_file_location("a5_2_sop_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_sop_consumes_embedded_generation_context_only(tmp_path):
    context, _ = _context(tmp_path)
    app_root = Path(__file__).resolve().parents[1]
    sop = _load_sop_module(app_root)

    snapshot = {
        "source_identity_type": "generation_id",
        "source_identity": "SG-TEST",
        "symbol": "ZRXUSDT",
    }
    packet_market = sop._market_from_msp_snapshot(
        snapshot,
        {"market_context": context},
        DECISION,
        tmp_path,
        {},
    )
    assert packet_market["availability"] == "AVAILABLE_CAUSAL_SOURCE_JOIN"
    assert packet_market["source_identity_type"] == "generation_id"
    assert packet_market["source_identity"] == "SG-TEST"
    assert packet_market["retrospective_join"] is False
    assert packet_market["post_decision_context_read"] is False


def test_sop_legacy_continuation_has_no_retrospective_macro_fallback(tmp_path, monkeypatch):
    app_root = Path(__file__).resolve().parents[1]
    sop = _load_sop_module(app_root)

    def forbidden(*args, **kwargs):
        raise AssertionError("RETROSPECTIVE_MACRO_LOOKUP_CALLED")

    monkeypatch.setattr(sop, "_exact_macro", forbidden)
    snapshot = {
        "source_identity_type": "generation_id",
        "source_identity": "SG-LEGACY",
        "symbol": "ZRXUSDT",
    }
    packet_market = sop._market_from_msp_snapshot(
        snapshot,
        {"ready_row": {"generation_id": "SG-LEGACY"}},
        DECISION,
        tmp_path,
        {"generation_id": "SG-LEGACY"},
    )
    assert packet_market["availability"] == "NOT_AVAILABLE_EXACT_JOIN"
    assert packet_market["join_semantics"] == "NO_RETROSPECTIVE_FALLBACK"
    assert packet_market["retrospective_join"] is False
    assert packet_market["post_decision_context_read"] is False


# P2A original BTC/coin 24h must be a genuine 96x15m closed-bar span.
def test_24h_closed_15m_is_contiguous_and_uses_prior_price_only():
    now = pd.Timestamp(DECISION)
    times = [now - pd.Timedelta(minutes=15*(97-i)) for i in range(97)]
    frame = pd.DataFrame({'close_time':times, 'close':[100.0+i for i in range(97)]})
    result = _verified_closed_15m_return_24h(frame, DECISION)
    assert result == pytest.approx(96.0)
    assert _verified_closed_15m_return_24h(frame.tail(96), DECISION) is None
    corrupted = frame.copy()
    corrupted.loc[40,'close_time'] += pd.Timedelta(minutes=15)
    assert _verified_closed_15m_return_24h(corrupted, DECISION) is None
    corrupted = frame.copy()
    corrupted.loc[96,'close_time'] = now + pd.Timedelta(minutes=15)
    assert _verified_closed_15m_return_24h(corrupted, DECISION) is None
    assert _verified_closed_15m_return_24h(frame, DECISION+timedelta(minutes=17)) is None


def test_24h_closed_15m_no_bad_prices_and_no_future_candle():
    now=pd.Timestamp(DECISION)
    times=[now-pd.Timedelta(minutes=15*(97-i)) for i in range(97)]
    frame=pd.DataFrame({'close_time':times,'close':[120.0]*97})
    assert _verified_closed_15m_return_24h(frame, DECISION)==pytest.approx(0.0)
    frame.loc[0,'close']=0
    assert _verified_closed_15m_return_24h(frame, DECISION) is None
    frame.loc[0,'close']=120.0
    frame.loc[96,'close']=float('nan')
    assert _verified_closed_15m_return_24h(frame, DECISION) is None
    frame.loc[96,'close']=120.0
    frame.loc[20,'close_time']=frame.loc[19,'close_time']
    assert _verified_closed_15m_return_24h(frame, DECISION) is None
