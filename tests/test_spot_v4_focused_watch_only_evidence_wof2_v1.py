from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

from spot_v4_web.focused_position_adapter import FocusedPositionEvidenceAdapter
from spot_v4_web.focused_position_observer import observe_once, project_shadow_packet
from spot_v4_web.focused_position_store import FocusedPositionStore

NOW = datetime(2026, 10, 6, 0, 30, 0, tzinfo=timezone.utc)
NOW_ISO = NOW.isoformat().replace("+00:00", "Z")


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


class FakeKlineCache:
    def __init__(self):
        self.calls = []

    def snapshot(self, symbol, *, interval="5m", limit=180):
        self.calls.append((symbol, interval, limit))
        step = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000}[interval]
        end = int(NOW.timestamp() * 1000)
        rows = []
        for idx in range(3):
            open_ms = end - (3 - idx) * step
            rows.append(
                {
                    "open_time_ms": open_ms,
                    "open": 1.0 + idx * 0.01,
                    "high": 1.02 + idx * 0.01,
                    "low": 0.99 + idx * 0.01,
                    "close": 1.01 + idx * 0.01,
                    "volume": 1000 + idx,
                    "close_time_ms": open_ms + step - 1,
                    "quote_volume": 10000 + idx,
                    "trade_count": 100 + idx,
                    "taker_buy_base_volume": 520 + idx,
                    "taker_buy_quote_volume": 5200 + idx,
                }
            )
        return {
            "model": "SPOT_V4_CANDIDATE_CHART_DATA_V1",
            "schema_version": "1.0.0",
            "symbol": symbol,
            "interval": interval,
            "candle_count": len(rows),
            "limit": limit,
            "captured_at_utc": NOW_ISO,
            "source": "BINANCE_SPOT_REST_KLINES",
            "candles": rows,
        }


def _runtime(root: Path, symbol: str = "ONEUSDT") -> None:
    _write(
        root / "research/spot_v4_unified_opportunity_v1/latest.json",
        {
            "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
            "schema_version": "1.4.0",
            "evaluated_at": NOW_ISO,
            "opportunities": [{"symbol": symbol, "opportunity_id": "UO-ONE", "last_seen_at": NOW_ISO}],
        },
    )
    _write(
        root / "research/spot_v4_unified_market_context_v1/latest.json",
        {
            "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
            "schema_version": "1.5.0",
            "observed_at": NOW_ISO,
            "contexts": [{
                "symbol": symbol,
                "market_context_id": "MC-ONE",
                "observed_at": NOW_ISO,
                "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
                "btc": {"btc_stress_state": "NEUTRAL", "btc_ret_15m_pct": 0.1, "btc_ret_1h_pct": 0.2},
                "usdt_d": {"usdt_d_available": True, "usdt_d_transition_state": "FALLING"},
                "relative_strength": {
                    "relative_strength_15m_state": "OUTPERFORMING",
                    "relative_strength_1h_state": "OUTPERFORMING",
                    "coin_vs_btc_15m_pct_points": 1.1,
                    "coin_vs_btc_1h_pct_points": 1.8,
                },
            }],
        },
    )
    _write(
        root / "research/spot_v4_unified_final_qualification_v1/latest.json",
        {
            "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
            "schema_version": "1.2.1",
            "evaluated_at": NOW_ISO,
            "contexts": [{
                "symbol": symbol,
                "opportunity_id": "UO-ONE",
                "generation_id": "UG-ONE",
                "entry_policy_status": "WAIT_RETEST",
                "qualification_status": "WAIT_ENTRY_POLICY",
                "evaluated_at": NOW_ISO,
            }],
        },
    )
    _write(
        root / "research/spot_v4_unified_attention_sonar_v1/latest.json",
        {
            "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
            "schema_version": "1.4.0",
            "evaluated_at": NOW_ISO,
            "rows": [{
                "symbol": symbol,
                "current_price": 0.00142,
                "sonar_state": "BUILDING",
                "attention_score": 64,
                "sonar_pulse_count": 3,
                "last_seen_at": NOW_ISO,
            }],
        },
    )


def _watch_position(symbol: str = "ONEUSDT") -> dict:
    return {
        "focused_position_id": f"FP-20261006-{symbol}-WATCH0001",
        "position_type": "WATCH_ONLY",
        "symbol": symbol,
        "status": "ACTIVE",
        "actual_entry": None,
        "entry_at": None,
        "mode": None,
        "quantity": None,
        "initial_invalidation": None,
        "targets": [],
        "updated_at": NOW_ISO,
    }


def test_watch_only_packet_has_live_price_timeframes_and_bs_sonar_without_holder_metrics(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    cache = FakeKlineCache()
    packet = FocusedPositionEvidenceAdapter(
        runtime,
        mi_live_path=tmp_path / "missing-mi.json",
        state_root=tmp_path / "state",
        kline_cache=cache,
    ).build(
        _watch_position(),
        market_price_snapshot={
            "symbol": "ONEUSDT",
            "price": 0.001425,
            "source": "BS_MARKET_STREAM",
            "observed_at": NOW_ISO,
        },
        now=NOW,
    )

    assert packet["schema_version"] == "1.1.0"
    assert packet["position_type"] == "WATCH_ONLY"
    assert packet["state_engine_applied"] is False
    assert packet["watch_intelligence_applied"] is True
    assert packet["state_shadow"]["engine_status"] == "EVALUATED"
    assert packet["state_shadow"]["state"] == "WATCHING"

    watch = packet["watch_evidence"]
    assert watch["model"] == "SPOT_V4_FOCUSED_POSITION_WATCH_EVIDENCE_V1"
    assert watch["market_price"]["status"] == "FRESH"
    assert watch["market_price"]["price"] == pytest.approx(0.001425)
    assert set(watch["timeframes"]) == {"5m", "15m", "1h"}
    assert all(watch["timeframes"][tf]["status"] == "FRESH" for tf in ("5m", "15m", "1h"))
    assert watch["bs_context"] == {
        "opportunity_status": "FRESH",
        "market_context_status": "FRESH",
        "qualification_status": "FRESH",
    }
    assert watch["sonar"]["status"] == "FRESH"
    assert watch["sonar"]["state"] == "BUILDING"
    assert watch["sonar"]["attention_score"] == 64
    assert watch["holder_position_truth_applicable"] is False
    assert watch["holder_pnl_metrics_applicable"] is False
    assert watch["mfe_mae_applicable"] is False

    truth = packet["position_truth"]
    assert truth["truth_status"] == "NOT_APPLICABLE_WATCH_ONLY"
    for key in ("current_return_pct", "mfe_pct", "mae_pct", "profit_giveback_pp", "unrealized_pnl_quote"):
        assert truth[key] is None


def test_watch_only_compact_projection_carries_evidence_not_pnl(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    packet = FocusedPositionEvidenceAdapter(
        runtime,
        mi_live_path=tmp_path / "missing-mi.json",
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    ).build(
        _watch_position(),
        market_price_snapshot={
            "symbol": "ONEUSDT",
            "price": 0.001426,
            "source": "BS_MARKET_STREAM",
            "observed_at": NOW_ISO,
        },
        now=NOW,
    )
    row = project_shadow_packet(packet)
    assert row["position_type"] == "WATCH_ONLY"
    assert row["current_price"] == pytest.approx(0.001426)
    assert row["price_status"] == "FRESH"
    assert row["price_source"] == "BS_MARKET_STREAM"
    assert row["watch_evidence_status"] in {"DATA_FRESH", "DATA_PARTIAL"}
    assert set(row["watch_timeframes"]) == {"5m", "15m", "1h"}
    assert row["watch_sonar"]["state"] == "BUILDING"
    assert row["current_return_pct"] is None
    assert row["mfe_pct"] is None
    assert row["mae_pct"] is None
    assert row["profit_giveback_pp"] is None


def test_watch_only_observer_requests_existing_price_provider_without_new_collector(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    store = FocusedPositionStore(tmp_path / "registry")
    position = store.add({"position_type": "WATCH_ONLY", "symbol": "ONEUSDT", "note": "watch"})

    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        mi_live_path=tmp_path / "missing-mi.json",
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    calls = []

    def price_provider(symbol: str):
        calls.append(symbol)
        return {
            "symbol": symbol,
            "price": 0.001427,
            "source": "BS_MARKET_STREAM",
            "observed_at_utc": NOW_ISO,
        }

    payload = observe_once(
        store=store,
        adapter=adapter,
        output_path=tmp_path / "intelligence_latest.json",
        market_price_provider=price_provider,
        now=NOW,
    )
    assert calls == ["ONEUSDT"]
    assert payload["new_market_collector"] is False
    assert payload["browser_binance_connections"] == 0
    row = payload["rows"][0]
    assert row["focused_position_id"] == position["focused_position_id"]
    assert row["current_price"] == pytest.approx(0.001427)
    assert row["price_status"] == "FRESH"
    assert row["current_return_pct"] is None
    assert row["mfe_pct"] is None
    assert row["mae_pct"] is None


def test_watch_only_detail_exposes_watch_evidence_without_holder_pnl(tmp_path: Path):
    from spot_v4_web.focused_position_detail import build_focused_position_detail

    runtime = tmp_path / "runtime"
    _runtime(runtime)
    position = _watch_position()
    packet = FocusedPositionEvidenceAdapter(
        runtime,
        mi_live_path=tmp_path / "missing-mi.json",
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    ).build(
        position,
        market_price_snapshot={
            "symbol": "ONEUSDT",
            "price": 0.001428,
            "source": "BS_MARKET_STREAM",
            "observed_at": NOW_ISO,
        },
        now=NOW,
    )
    compact = project_shadow_packet(packet)
    detail = build_focused_position_detail(
        position=position,
        packet=packet,
        compact_shadow=compact,
        now=NOW,
    )
    assert detail["schema_version"] == "1.1.0"
    assert detail["holder_lifecycle_applicable"] is False
    assert detail["watch_evidence"]["market_price"]["price"] == pytest.approx(0.001428)
    assert set(detail["watch_evidence"]["timeframes"]) == {"5m", "15m", "1h"}
    assert detail["current_position"]["actual_entry"] is None
    assert detail["current_position"]["current_price"] == pytest.approx(0.001428)
    assert detail["current_position"]["current_return_pct"] is None
    assert detail["current_position"]["mfe_pct"] is None
    assert detail["current_position"]["mae_pct"] is None
    assert detail["current_position"]["profit_giveback_pp"] is None
    assert detail["current_position"]["unrealized_pnl_quote"] is None


def test_compact_api_can_overlay_watch_evidence_without_direct_price_fetch(tmp_path: Path, monkeypatch):
    import spot_v4_web.app as app_module

    monkeypatch.setattr(app_module, "FOCUSED_POSITION_ROOT", tmp_path / "registry")
    store = FocusedPositionStore(tmp_path / "registry")
    position = store.add({"position_type": "WATCH_ONLY", "symbol": "ONEUSDT", "note": "watch"})

    def forbidden_price(_symbol: str):
        raise AssertionError("compact API must consume observer evidence, not fetch WATCH_ONLY price directly")

    monkeypatch.setattr(app_module.SPOT_ALERT_PRICE_CACHE, "snapshot", forbidden_price)
    monkeypatch.setattr(
        app_module,
        "read_compact_snapshot",
        lambda _path: {
            "snapshot_fresh": True,
            "age_seconds": 0.0,
            "rows": [{
                "focused_position_id": position["focused_position_id"],
                "position_type": "WATCH_ONLY",
                "current_price": 0.001429,
                "price_status": "FRESH",
                "price_source": "BS_MARKET_STREAM",
                "price_observed_at": NOW_ISO,
                "watch_evidence_status": "DATA_PARTIAL",
                "watch_timeframes": {
                    "5m": {"status": "FRESH"},
                    "15m": {"status": "FRESH"},
                    "1h": {"status": "FRESH"},
                },
                "watch_bs_context": {
                    "opportunity_status": "FRESH",
                    "market_context_status": "FRESH",
                    "qualification_status": "FRESH",
                },
                "watch_sonar": {"status": "FRESH", "state": "BUILDING"},
                "internal_state": None,
                "ui_state_shadow": "WATCH",
                "confidence": "LOW",
                "intelligence_summary": "WATCH ONLY",
                "sonar_state": None,
                "continuation": None,
                "observed_at": NOW_ISO,
            }],
        },
    )

    payload = app_module.focused_positions_compact()
    row = payload["rows"][0]
    assert row["position_type"] == "WATCH_ONLY"
    assert row["current_price"] == pytest.approx(0.001429)
    assert row["price_status"] == "FRESH"
    assert row["watch_timeframes"]["15m"]["status"] == "FRESH"
    assert row["watch_bs_context"]["market_context_status"] == "FRESH"
    assert row["watch_sonar"]["state"] == "BUILDING"
    assert row["return_pct"] is None
