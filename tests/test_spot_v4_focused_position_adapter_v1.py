from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

from spot_v4_web.focused_position_adapter import (
    CANDLE_INTERVALS,
    CANDLE_LIMIT,
    FocusedPositionEvidenceAdapter,
    build_focused_demand,
    write_focused_demand,
)

NOW = datetime(2026, 10, 5, 2, 0, 0, tzinfo=timezone.utc)
NOW_ISO = NOW.isoformat().replace("+00:00", "Z")


class FakeKlineCache:
    def __init__(self):
        self.calls = []

    def snapshot(self, symbol, *, interval="5m", limit=180):
        self.calls.append((symbol, interval, limit))
        step = {"5m": 300_000, "15m": 900_000, "1h": 3_600_000}[interval]
        end = int(NOW.timestamp() * 1000)
        candles = []
        for index in range(3):
            open_ms = end - (3 - index) * step
            candles.append(
                {
                    "open_time_ms": open_ms,
                    "open": 10.0 + index,
                    "high": 10.5 + index,
                    "low": 9.5 + index,
                    "close": 10.2 + index,
                    "volume": 1000 + index,
                    "close_time_ms": open_ms + step - 1,
                    "quote_volume": 10000 + index,
                    "trade_count": 100 + index,
                    "taker_buy_base_volume": 500 + index,
                    "taker_buy_quote_volume": 5000 + index,
                }
            )
        return {
            "model": "SPOT_V4_CANDIDATE_CHART_DATA_V1",
            "schema_version": "1.0.0",
            "symbol": symbol,
            "interval": interval,
            "candle_count": len(candles),
            "limit": limit,
            "captured_at_utc": NOW_ISO,
            "source": "BINANCE_SPOT_REST_KLINES",
            "candles": candles,
            "presentation_overlays": {"should_not_leak": True},
        }


def _position(symbol="DYMUSDT"):
    return {
        "focused_position_id": f"FP-20261005-{symbol}-ABCDEF1234",
        "position_type": "ACTIVE_MANUAL_POSITION",
        "symbol": symbol,
        "status": "ACTIVE",
        "actual_entry": 0.02057,
        "entry_at": "2026-10-05T01:00:00Z",
        "mode": "HOLD",
        "quantity": 1000,
        "initial_invalidation": 0.01940,
        "targets": [0.02200, 0.02450],
        "updated_at": "2026-10-05T01:30:00Z",
        "linked_opportunity_id": "UO-DYM",
        "linked_generation_id": "UG-DYM",
        "linked_signal_id": None,
        "linked_plan_hash": None,
    }


def _write(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _runtime(root: Path, *, symbol="DYMUSDT"):
    _write(
        root / "research/spot_v4_unified_opportunity_v1/latest.json",
        {
            "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
            "schema_version": "1.4.0",
            "evaluated_at": NOW_ISO,
            "opportunities": [
                {
                    "symbol": symbol,
                    "opportunity_id": "UO-DYM",
                    "side": "LONG",
                    "source_class": "PURE_BS_ONLY",
                    "last_seen_at": NOW_ISO,
                }
            ],
        },
    )
    _write(
        root / "research/spot_v4_unified_market_context_v1/latest.json",
        {
            "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
            "schema_version": "1.5.0",
            "observed_at": NOW_ISO,
            "contexts": [
                {
                    "symbol": symbol,
                    "market_context_id": "MC-DYM",
                    "observed_at": NOW_ISO,
                    "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
                    "btc": {
                        "btc_stress_state": "NEUTRAL",
                        "btc_ret_5m_pct": 0.1,
                        "btc_ret_15m_pct": 0.2,
                        "btc_ret_1h_pct": 0.3,
                        "btc_ret_4h_pct": 0.4,
                    },
                    "usdt_d": {
                        "usdt_d_available": True,
                        "usdt_d_pct": 6.2,
                        "usdt_d_freshness": "FRESH",
                        "usdt_d_sample_at": NOW_ISO,
                        "usdt_d_transition_state": "FALLING",
                        "usdt_d_frames": {"1h": {"trend": "DOWN"}},
                    },
                    "relative_strength": {
                        "relative_strength_5m_state": "OUTPERFORMING",
                        "relative_strength_15m_state": "OUTPERFORMING",
                        "relative_strength_1h_state": "OUTPERFORMING",
                        "coin_vs_btc_5m_pct_points": 0.5,
                        "coin_vs_btc_15m_pct_points": 1.2,
                        "coin_vs_btc_1h_pct_points": 2.0,
                    },
                }
            ],
        },
    )
    _write(
        root / "research/spot_v4_unified_final_qualification_v1/latest.json",
        {
            "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
            "schema_version": "1.2.1",
            "evaluated_at": NOW_ISO,
            "contexts": [
                {
                    "symbol": symbol,
                    "opportunity_id": "UO-DYM",
                    "generation_id": "UG-DYM",
                    "entry_policy_status": "WAIT_RETEST",
                    "qualification_status": "WAIT_ENTRY_POLICY",
                    "evaluated_at": NOW_ISO,
                }
            ],
        },
    )
    _write(
        root / "research/spot_v4_unified_attention_sonar_v1/latest.json",
        {
            "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
            "schema_version": "1.4.0",
            "evaluated_at": NOW_ISO,
            "rows": [
                {
                    "symbol": symbol,
                    "current_price": 0.02110,
                    "sonar_state": "ARMED",
                    "attention_score": 61,
                    "sonar_pulse_count": 4,
                    "sonar_pulse_label": "x4",
                    "last_seen_at": NOW_ISO,
                }
            ],
        },
    )
    _write(
        root / "research/spot_v4_external_intelligence_shadow_v1/latest.json",
        {
            "model": "SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1",
            "schema_version": "1.1.0",
            "evaluated_at": NOW_ISO,
            "symbol_rollup": [
                {
                    "symbol": symbol,
                    "latest_source": "CoinSonar V2",
                    "latest_event_type": "MICRO_ACCELERATION",
                    "latest_micro_price_change_pct": 1.4,
                    "latest_micro_volume_usdt": 62200.0,
                    "latest_dominant_side": "BUYS",
                    "latest_dominant_pct": 58.0,
                    "latest_alerts_this_hour": 18,
                    "latest_observed_at": NOW_ISO,
                }
            ],
        },
    )
    _write(
        root / "research/spot_v4_major_mover_context_v1/latest.json",
        {
            "model": "SPOT_V4_MAJOR_MOVER_CONTEXT_V1",
            "schema_version": "1.0.0",
            "observed_at": NOW_ISO,
            "rows": [
                {
                    "symbol": symbol,
                    "derivatives": {
                        "availability": "AVAILABLE",
                        "oi_delta_1h_pct": 3.4,
                        "funding_rate_pct": 0.005,
                        "taker_buy_sell_ratio": 1.13,
                    },
                    "errors": [],
                }
            ],
        },
    )


def _mi(path: Path, *, symbol="DYMUSDT"):
    now_ms = int(NOW.timestamp() * 1000)
    _write(
        path,
        {
            "schema_version": "MARKET_INTELLIGENCE_LIVE_PROVIDER_V1",
            "execution_effect": "NONE",
            "advisory_only": True,
            "raw_tick_persistence": "OFF",
            "published_at_ms": now_ms,
            "asset_count": 1,
            "assets": {
                symbol: {
                    "schema_version": "MARKET_INTELLIGENCE_LIVE_PROVIDER_V1",
                    "execution_effect": "NONE",
                    "advisory_only": True,
                    "raw_tick_persistence": "OFF",
                    "canonical_asset_id": "DYM/USDT:M5_RESEARCH",
                    "symbol": symbol,
                    "evidence_timestamp_ms": now_ms,
                    "published_at_ms": now_ms,
                    "score_profile": "BASELINE",
                    "evidence_coverage_pct": 80.0,
                    "evidence_quality": "GOOD",
                    "early_pump_score": 55.0,
                    "continuation_score": 70.0,
                    "exhaustion_score": 20.0,
                    "flow_state": "FLOW_WATCH",
                    "direction_hint": "UP",
                    "exhaustion_state": "LOW",
                    "components": [],
                    "missing_components": [],
                    "reason_codes": ["TEST"],
                }
            },
        },
    )


def test_full_packet_has_explicit_provenance_and_no_recommendation(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    mi_path = tmp_path / "mi/latest.json"
    _mi(mi_path)
    bf = tmp_path / "bf"
    for name in ("funding", "mark", "klines"):
        (bf / name / "DYMUSDT").mkdir(parents=True)

    cache = FakeKlineCache()
    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        mi_live_path=mi_path,
        bf_cache_root=bf,
        state_root=tmp_path / "state",
        kline_cache=cache,
    )
    packet = adapter.build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.02112,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )

    assert packet["model"] == "SPOT_V4_FOCUSED_POSITION_EVIDENCE_V1"
    assert packet["recommendation"] is None
    assert packet["state_engine_applied"] is True
    assert packet["state_engine_shadow_only"] is True
    assert packet["state_shadow"]["shadow_only"] is True
    assert packet["state_shadow"]["recommendation"] is None
    assert packet["state_shadow"]["user_visible_action"] is None
    assert packet["synthetic_evidence"] is False
    assert packet["duplicate_derivatives_collector"] is False
    assert packet["browser_binance_connections"] == 0
    assert packet["decision_authority"] == "NONE_CANONICAL"
    assert packet["execution_effect"] == "NONE"

    assert packet["market_price"]["status"] == "FRESH"
    assert packet["bs_context"]["opportunity"]["provider_family"] == "BS"
    assert packet["sonar"]["source_id"] == "BS_UNIFIED_ATTENTION_SONAR"
    assert packet["external_intelligence"]["provider_family"] == "EXTERNAL"
    assert packet["mi_live"]["provider_family"] == "MI"
    assert packet["bs_positioning"]["provider_family"] == "BS"
    assert packet["bf_historical_reference"]["provider_family"] == "BF"
    assert packet["mi_live"]["data"]["raw_derivatives_frame_exposed"] is False
    assert packet["mi_live"]["data"]["raw_cross_venue_frame_exposed"] is False

    assert set(packet["candles"]) == set(CANDLE_INTERVALS)
    assert cache.calls == [
        ("DYMUSDT", "5m", CANDLE_LIMIT),
        ("DYMUSDT", "15m", CANDLE_LIMIT),
        ("DYMUSDT", "1h", CANDLE_LIMIT),
    ]
    assert all(
        source["data"]["presentation_overlays_excluded_from_bs_authority"] is True
        for source in packet["candles"].values()
    )


def test_adapter_embeds_fpi3_position_truth_from_actual_manual_entry(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    position = _position()
    position["actual_entry"] = 10.0
    position["entry_at"] = "2026-10-05T01:45:00Z"
    position["quantity"] = 2.0
    position["initial_invalidation"] = 9.0
    position["targets"] = [11.0, 13.0]

    packet = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    ).build(
        position,
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 12.2,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )

    truth = packet["position_truth"]
    assert truth["truth_model"] == "SPOT_V4_FOCUSED_POSITION_TRUTH_V1"
    assert truth["entry_basis"] == "ACTUAL_MANUAL_ENTRY"
    assert truth["canonical_entry_used"] is False
    assert truth["current_return_pct"] == pytest.approx(22.0)
    assert truth["peak_price"] == pytest.approx(12.5)
    assert truth["trough_price"] == pytest.approx(9.5)
    assert truth["mfe_pct"] == pytest.approx(25.0)
    assert truth["mae_pct"] == pytest.approx(-5.0)
    assert truth["profit_giveback_pp"] == pytest.approx(3.0)
    assert truth["unrealized_pnl_quote"] == pytest.approx(4.4)
    assert truth["extrema_coverage"]["continuous_interval"] == "5m"


def test_missing_mi_is_unavailable_not_synthetic(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        mi_live_path=tmp_path / "missing-mi.json",
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    packet = adapter.build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.02112,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )

    assert packet["mi_live"]["status"] == "UNAVAILABLE"
    assert packet["mi_live"]["reason"] == "SOURCE_MISSING"
    assert packet["synthetic_evidence"] is False
    assert packet["data_quality"] == "DATA_PARTIAL"


def test_focused_symbol_packet_survives_absence_from_discovery_ranking(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime, symbol="OTHERUSDT")
    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        mi_live_path=tmp_path / "missing-mi.json",
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    packet = adapter.build(
        _position("DYMUSDT"),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.02112,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )

    assert packet["symbol"] == "DYMUSDT"
    assert packet["bs_context"]["opportunity"]["status"] == "UNAVAILABLE"
    assert packet["bs_context"]["opportunity"]["reason"] == "SYMBOL_NOT_PRESENT"
    assert packet["observation_demand"] == {
        "active": True,
        "source_name": "SPOT_FOCUSED_POSITIONS",
        "priority_class": "CURRENT_MONITORED",
        "priority_hint": 20,
        "symbol": "DYMUSDT",
        "independent_of_discovery_ranking": True,
    }


def test_build_focused_demand_is_registry_driven_not_discovery_driven():
    rows = build_focused_demand(
        [
            _position("DYMUSDT"),
            _position("ONEUSDT"),
        ],
        now=NOW,
    )
    assert rows["model"] == "SPOT_V4_FOCUSED_POSITION_DEMAND_V1"
    assert rows["symbols"] == ["DYMUSDT", "ONEUSDT"]
    assert all(row["priority_class"] == "CURRENT_MONITORED" for row in rows["rows"])
    assert rows["decision_authority"] == "NONE"
    assert rows["execution_effect"] == "NONE"


def test_focused_demand_artifact_is_atomic_and_discovery_independent(tmp_path: Path):
    target = tmp_path / "focused-demand.json"
    payload = write_focused_demand(
        target,
        [_position("DYMUSDT"), _position("ONEUSDT")],
        now=NOW,
    )
    persisted = json.loads(target.read_text(encoding="utf-8"))
    assert persisted == payload
    assert persisted["symbols"] == ["DYMUSDT", "ONEUSDT"]
    assert persisted["rows"][0]["source_name"] == "SPOT_FOCUSED_POSITIONS"
    assert persisted["rows"][0]["priority_hint"] == 20
    assert list(tmp_path.glob(".*.tmp")) == []


def test_exact_symbol_join_only(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime, symbol="ONEUSDT")
    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    packet = adapter.build(
        _position("DYMUSDT"),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.021,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )
    for name in ("opportunity", "market_context", "qualification"):
        assert packet["bs_context"][name]["reason"] == "SYMBOL_NOT_PRESENT"
    assert packet["sonar"]["reason"] == "SYMBOL_NOT_PRESENT"
    assert packet["external_intelligence"]["reason"] == "SYMBOL_NOT_PRESENT"
    assert packet["bs_positioning"]["reason"] == "SYMBOL_NOT_PRESENT"


def test_stale_market_price_causes_data_stale(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    packet = adapter.build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.021,
            "observed_at": "2026-10-05T01:00:00Z",
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )
    assert packet["market_price"]["status"] == "STALE"
    assert packet["data_quality"] == "DATA_STALE"


def test_no_current_price_is_unavailable_and_not_reconstructed_from_candle(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    sonar_path = runtime / "research/spot_v4_unified_attention_sonar_v1/latest.json"
    sonar = json.loads(sonar_path.read_text())
    sonar["rows"][0]["current_price"] = None
    _write(sonar_path, sonar)

    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    packet = adapter.build(_position(), now=NOW)
    assert packet["market_price"]["status"] == "UNAVAILABLE"
    assert packet["market_price"]["reason"] == "CURRENT_PRICE_UNAVAILABLE"
    assert packet["data_quality"] == "DATA_STALE"
    assert packet["synthetic_evidence"] is False


def test_sonar_price_fallback_is_explicit(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    packet = adapter.build(_position(), now=NOW)
    assert packet["market_price"]["source_id"] == "BS_UNIFIED_ATTENTION_SONAR_CURRENT_PRICE"
    assert packet["market_price"]["data"]["price"] == pytest.approx(0.02110)


def test_user_sl_and_targets_are_kept_distinct(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    packet = adapter.build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.021,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )
    truth = packet["position_truth"]
    assert truth["user_sl_state"] == "SET"
    assert truth["user_invalidation"] == pytest.approx(0.01940)
    assert truth["user_targets_state"] == "SET"
    assert truth["user_targets"] == [0.022, 0.0245]


def test_fuel_history_is_compact_and_since_entry(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    packet = adapter.build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.021,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )
    assert packet["historical_fuel"]["status"] == "UNAVAILABLE"
    assert packet["historical_fuel"]["reason"] == "NO_HISTORY_YET"

    row = adapter.record_current_fuel(packet)
    assert row["raw_tick_persistence"] is False
    assert row["market_price_observed_at"] == NOW_ISO
    assert row["market_price_source_id"] == "BS_MARKET_STREAM"
    assert row["position_truth"]["truth_model"] == "SPOT_V4_FOCUSED_POSITION_TRUTH_V1"
    assert "candles" not in row
    assert "external_intelligence" not in row
    assert row["market_price"]["price"] == pytest.approx(0.021)

    packet2 = adapter.build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.0211,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )
    history = packet2["historical_fuel"]
    assert history["status"] == "FRESH"
    assert len(history["data"]) == 1
    assert history["data"][0]["focused_position_id"] == _position()["focused_position_id"]


def test_bf_reference_is_availability_only_not_live_evidence(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    bf = tmp_path / "bf"
    (bf / "funding/DYMUSDT").mkdir(parents=True)
    (bf / "mark/DYMUSDT").mkdir(parents=True)

    adapter = FocusedPositionEvidenceAdapter(
        runtime,
        bf_cache_root=bf,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    )
    packet = adapter.build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.021,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )
    ref = packet["bf_historical_reference"]
    assert ref["provider_family"] == "BF"
    assert ref["data"]["usage"] == "REPLAY_REFERENCE_ONLY"
    assert ref["data"]["live_decision_source"] is False
    assert ref["data"]["availability"] == {
        "funding": True,
        "mark": True,
        "klines": False,
    }


def test_source_priority_is_explicit_and_external_is_amplifier(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    packet = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    ).build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.021,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )
    contract = packet["source_priority_contract"]
    assert contract["hard_position_truth"] == ["FOCUSED_POSITION_REGISTRY"]
    assert contract["external_amplifier"] == ["EXTERNAL_INTELLIGENCE_COINSONAR_V2"]
    assert contract["reservoir_flow"][-1] == "BF_HISTORICAL_REFERENCE"


def test_adapter_contains_no_duplicate_derivatives_network_client():
    source = (
        Path(__file__).resolve().parents[1]
        / "spot_v4_web/focused_position_adapter.py"
    ).read_text(encoding="utf-8")
    assert "fapi.binance.com" not in source
    assert "/futures/data/" not in source
    assert "urlopen" not in source
    assert "urllib.request" not in source


def test_candle_adapter_reuses_existing_backend_cache_and_never_overlay_authority(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    cache = FakeKlineCache()
    packet = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=cache,
    ).build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.021,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )
    assert len(cache.calls) == 3
    for interval in CANDLE_INTERVALS:
        data = packet["candles"][interval]["data"]
        assert data["limit"] == CANDLE_LIMIT
        assert data["presentation_overlays_excluded_from_bs_authority"] is True
        assert "presentation_overlays" not in data


def test_packet_mutation_flags_are_all_false(tmp_path: Path):
    runtime = tmp_path / "runtime"
    _runtime(runtime)
    packet = FocusedPositionEvidenceAdapter(
        runtime,
        state_root=tmp_path / "state",
        kline_cache=FakeKlineCache(),
    ).build(
        _position(),
        market_price_snapshot={
            "symbol": "DYMUSDT",
            "price": 0.021,
            "observed_at": NOW_ISO,
            "source": "BS_MARKET_STREAM",
        },
        now=NOW,
    )
    for key in (
        "ready_mutation",
        "paper_mutation",
        "canonical_telegram_signal_mutation",
        "be_mutation",
        "live_order_change",
    ):
        assert packet[key] is False
