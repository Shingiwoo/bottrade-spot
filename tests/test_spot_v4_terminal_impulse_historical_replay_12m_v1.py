from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

import pandas as pd
import pytest

from scripts import spot_v4_terminal_impulse_forward_shadow_v1 as forward
from scripts import spot_v4_terminal_impulse_historical_replay_12m_v1 as hist


def hourly_frame(count: int = 32) -> pd.DataFrame:
    base = pd.Timestamp("2026-01-01T00:00:00Z")
    rows = []
    for idx in range(count):
        opened = base + pd.to_timedelta(idx, unit="h")
        close = 100.0 + idx
        rows.append({
            "open_time": opened,
            "close_time": opened + pd.to_timedelta(3599, unit="s"),
            "open": close - 0.5,
            "high": close + 1,
            "low": close - 1,
            "close": close,
            "volume": 10 + idx,
            "quote_volume": (10 + idx) * close,
            "trades": 100 + idx,
        })
    return pd.DataFrame(rows)


def test_safety_and_frozen_feature_contract():
    assert hist.READ_ONLY is True
    assert hist.EXECUTION_EFFECT == "NONE"
    assert hist.PRODUCTION_GATE_CHANGE == "NO"
    assert hist.THRESHOLD_CHANGE == "NO"
    assert hist.COHORT_RESET == "NO"
    assert hist.ROOM_THRESHOLD_RECOMMENDATION == "KEEP_4PCT"
    assert hist.PRODUCTION_CHANGE_RECOMMENDATION == "NO"
    assert hist.RESEARCH_DECISION == "HISTORICAL_EVIDENCE_ONLY_NO_POLICY_DECISION"
    assert forward.FEATURE_CONTRACT_SHA256 == "3a4735a6a3a079076c12920a661bd7325d3aeaf9c032fc1609fe4aa498b16643"


def test_contract_has_no_terminal_feature_selection_or_training():
    contract = hist.build_contract(
        source_git_sha="abc", start=datetime(2025, 8, 19, tzinfo=UTC), end=datetime(2026, 8, 19, tzinfo=UTC),
        checkpoint_minutes=15, discovery_scope="HIGH_MOVER", acceptance_window_minutes=180,
        episode_gap_minutes=90, episode_max_hours=72, replay_horizon_hours=24, max_generations=64)
    assert contract["terminal_feature_values_used_for_candidate_selection"] is False
    assert contract["closed_candle_only"] is True
    assert contract["future_outcome_used_only_after_acceptance"] is True
    assert contract["threshold_sweep"] is False
    assert contract["classifier_training"] is False
    assert contract["aggregate_score"] is False
    assert contract["terminal_feature_contract_sha256"] == forward.FEATURE_CONTRACT_SHA256
    assert contract["survivorship_bias_risk"] is True


def test_research_root_must_be_separate(tmp_path: Path):
    target = tmp_path / "runtime"; target.mkdir()
    with pytest.raises(RuntimeError, match="RESEARCH_ROOT_MUST_BE_SEPARATE"):
        hist.ensure_research_root(target, target)
    with pytest.raises(RuntimeError, match="RESEARCH_ROOT_MUST_BE_SEPARATE"):
        hist.ensure_research_root(target, target / "research")
    hist.ensure_research_root(target, tmp_path / "external")


def test_historical_ticker_matches_existing_25_closed_hour_semantics():
    frame = hourly_frame(30)
    at = pd.Timestamp(frame["close_time"].iloc[24]).to_pydatetime()
    ticker = hist.historical_ticker_from_frame(frame, "TESTUSDT", at)
    assert ticker is not None
    window = frame.iloc[:25]; recent = window.iloc[1:]
    first, last = float(window["close"].iloc[0]), float(window["close"].iloc[-1])
    assert float(ticker["lastPrice"]) == pytest.approx(last)
    assert float(ticker["priceChangePercent"]) == pytest.approx((last / first - 1) * 100)
    assert float(ticker["quoteVolume"]) == pytest.approx(float(recent["quote_volume"].sum()))
    assert float(ticker["volume"]) == pytest.approx(float(recent["volume"].sum()))
    assert int(ticker["count"]) == int(recent["trades"].sum())
    assert float(ticker["highPrice"]) == pytest.approx(float(recent["high"].max()))
    assert float(ticker["lowPrice"]) == pytest.approx(float(recent["low"].min()))


def test_compiled_ticker_series_matches_point_lookup():
    frame = hourly_frame()
    start = pd.Timestamp(frame["close_time"].iloc[24]).to_pydatetime()
    end = (pd.Timestamp(frame["close_time"].iloc[-1]) + pd.to_timedelta(1, unit="s")).to_pydatetime()
    series = hist.compile_hourly_ticker_series(frame, "TESTUSDT", start, end)
    assert series
    for item in series:
        expected = hist.historical_ticker_from_frame(frame, "TESTUSDT", item["available_at"])
        assert expected is not None
        for key in ("lastPrice", "priceChangePercent", "quoteVolume", "volume", "count", "highPrice", "lowPrice"):
            assert float(item["ticker"][key]) == pytest.approx(float(expected[key]))


def test_checkpoint_range_is_end_exclusive_and_at_least_15_minutes():
    points = hist.checkpoint_range(datetime(2026, 1, 1, 0, 1, tzinfo=UTC), datetime(2026, 1, 1, 1, 0, tzinfo=UTC), 5)
    assert points[0] == datetime(2026, 1, 1, 0, 15, tzinfo=UTC)
    assert points[-1] == datetime(2026, 1, 1, 0, 45, tzinfo=UTC)
    assert datetime(2026, 1, 1, 1, 0, tzinfo=UTC) not in points


def test_default_high_mover_scope_does_not_start_episode_from_main_or_pump_only():
    selected = hist.anchor_sources_for_checkpoint(
        main_candidates=[{"symbol": "AUSDT"}], gainer_candidates=[{"symbol": "BUSDT"}],
        leader_candidates=[{"symbol": "CUSDT"}], pump_candidates=[{"symbol": "DUSDT"}],
        discovery_scope="HIGH_MOVER")
    assert set(selected) == {"BUSDT", "CUSDT"}
    assert selected["BUSDT"] == {"GAINER_DIAGNOSTIC"}
    assert selected["CUSDT"] == {"LEADER_ROTATION"}


def test_full_discovery_scope_includes_all_admission_sources():
    selected = hist.anchor_sources_for_checkpoint(
        main_candidates=[{"symbol": "AUSDT"}], gainer_candidates=[{"symbol": "BUSDT"}],
        leader_candidates=[{"symbol": "CUSDT"}], pump_candidates=[{"symbol": "DUSDT"}],
        discovery_scope="FULL_DISCOVERY")
    assert set(selected) == {"AUSDT", "BUSDT", "CUSDT", "DUSDT"}


def test_episode_coalescing_closes_after_gap_and_splits_at_max_span():
    episodes, opened = [], {}
    t0 = datetime(2026, 1, 1, tzinfo=UTC)
    ticker = {"AUSDT": {"priceChangePercent": "3", "quoteVolume": "1000000"}}
    hist.coalesce_selection(episodes, opened, selected_sources={"AUSDT": {"GAINER_DIAGNOSTIC"}}, tickers=ticker,
                            at=t0, gap_minutes=30, max_hours=2)
    hist.coalesce_selection(episodes, opened, selected_sources={}, tickers=ticker,
                            at=t0 + timedelta(minutes=45), gap_minutes=30, max_hours=2)
    assert len(episodes) == 1 and "AUSDT" not in opened
    episodes, opened = [], {}
    for at in (t0, t0 + timedelta(hours=1), t0 + timedelta(hours=2)):
        hist.coalesce_selection(episodes, opened, selected_sources={"AUSDT": {"LEADER_ROTATION"}}, tickers=ticker,
                                at=at, gap_minutes=90, max_hours=2)
    assert len(episodes) == 1 and "AUSDT" in opened
    assert hist.ts(opened["AUSDT"]["anchor_at"]) == t0 + timedelta(hours=2)


def test_in_memory_persistence_matches_production_helper(tmp_path: Path):
    from screener_v33.config import CONFIG
    from screener_v33.gainer_persistence import update_gainer_persistence
    memory: dict[str, dict] = {}; store = tmp_path / "prod.json"; t0 = pd.Timestamp("2026-01-01T00:00:00Z")
    batches = [
        [{"symbol": "AUSDT", "priceChangePercent": "2", "lastPrice": "10"}, {"symbol": "BUSDT", "priceChangePercent": "1", "lastPrice": "20"}],
        [{"symbol": "BUSDT", "priceChangePercent": "1.4", "lastPrice": "20.2"}, {"symbol": "AUSDT", "priceChangePercent": "3.5", "lastPrice": "10.5"}],
    ]
    for idx, batch in enumerate(batches):
        at = t0 + pd.to_timedelta(idx * 15, unit="min")
        expected = update_gainer_persistence(batch, observed_at=at, path=store)
        actual = hist.update_gainer_persistence_memory(memory, batch, observed_at=at.to_pydatetime(), config=CONFIG)
        assert set(actual) == set(expected)
        for symbol in expected:
            for key in ("symbol", "first_seen_at", "last_seen_at", "rank", "previous_rank", "consecutive_scans",
                        "change_24h_pct", "previous_change_24h_pct", "change_acceleration_pp", "price", "previous_price",
                        "price_return_since_previous_scan_pct", "gap_minutes", "history"):
                assert actual[symbol][key] == expected[symbol][key]


def test_state_contract_and_frozen_universe_are_immutable(tmp_path: Path):
    path = tmp_path / "state.json"; root = tmp_path / "research"
    state = hist.initialize_or_load_state(state_path=path, contract={"a": 1}, universe=["AUSDT"], research_root=root)
    same = hist.initialize_or_load_state(state_path=path, contract={"a": 1}, universe=["AUSDT"], research_root=root)
    assert same["contract_sha256"] == state["contract_sha256"]
    with pytest.raises(RuntimeError, match="IMMUTABLE_REPLAY_CONTRACT_MISMATCH"):
        hist.initialize_or_load_state(state_path=path, contract={"a": 2}, universe=["AUSDT"], research_root=root)
    with pytest.raises(RuntimeError, match="IMMUTABLE_UNIVERSE_MISMATCH"):
        hist.initialize_or_load_state(state_path=path, contract={"a": 1}, universe=["BUSDT"], research_root=root)


def feature_payload(r3: float, r6: float, g3: float, g6: float) -> dict:
    return {"features": {"ratio_3_to_12": r3, "ratio_6_to_12": r6, "gap_12_minus_3": g3, "gap_12_minus_6": g6}}


def test_summary_reports_precision_temporal_folds_and_frozen_auc():
    start, end = datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 5, 1, tzinfo=UTC)
    values = [
        ("TARGET4_FIRST", .8, .85, .5, .4), ("TARGET4_FIRST", .7, .8, .6, .5),
        ("INVALIDATION_FIRST", .3, .4, 1.8, 1.5), ("INVALIDATION_FIRST", .4, .5, 1.6, 1.4),
    ]
    rows = []
    for idx, (state, r3, r6, g3, g6) in enumerate(values):
        rows.append({"symbol": f"S{idx}USDT", "accepted_at": (start + timedelta(days=idx * 20)).isoformat(),
                     "persistent_acceptance_found": True, "strategy_ready_executable_shadow": True,
                     "target4_outcome": {"state": state},
                     "canonical_ordered_tp1_replay": {"state": "TP1_FIRST" if state == "TARGET4_FIRST" else "STOP_FIRST"},
                     "terminal_feature_payload": feature_payload(r3, r6, g3, g6)})
    summary = hist.summarize_rows(rows, start=start, end=end)
    assert summary["replay_ready_count"] == 4
    assert summary["target4_precision_pct"] == 50.0
    assert summary["canonical_tp1_precision_pct"] == 50.0
    assert summary["feature_effects_ready_binary_target4"]["ratio_6_to_12"]["risk_pairwise_auc"] == 1.0
    assert summary["feature_effects_ready_binary_target4"]["gap_12_minus_6"]["risk_pairwise_auc"] == 1.0


def test_report_hash_integrity_and_no_policy_decision():
    start, end = datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 2, 1, tzinfo=UTC)
    payload = feature_payload(.7, .8, .5, .4)
    row = {"symbol": "AUSDT", "accepted_at": start.isoformat(), "persistent_acceptance_found": True,
           "strategy_ready_executable_shadow": True, "target4_outcome": {"state": "TARGET4_FIRST"},
           "canonical_ordered_tp1_replay": {"state": "TP1_FIRST"}, "terminal_feature_payload": payload,
           "terminal_feature_hash": forward.feature_hash(payload), "terminal_features_used_for_selection": False,
           "closed_candle_only": True, "future_outcome_used_only_after_acceptance": True}
    state = {"contract": {}, "contract_sha256": "x", "universe_symbols": ["AUSDT"]}
    report = hist.build_report(state=state, episodes=[{"episode_id": "E1"}], rows=[row], discovery_metrics={}, start=start, end=end)
    assert report["summary"]["feature_hash_integrity_pass"] is True
    assert report["summary"]["point_in_time_integrity_pass"] is True
    assert report["summary"]["research_decision"] == hist.RESEARCH_DECISION
    assert report["summary"]["room_threshold_recommendation"] == "KEEP_4PCT"
    assert report["summary"]["production_change_recommendation"] == "NO"
    assert report["methodology"]["threshold_sweep"] is False
    tampered = json.loads(json.dumps(row)); tampered["terminal_feature_payload"]["features"]["ratio_6_to_12"] = .1
    broken = hist.build_report(state=state, episodes=[{"episode_id": "E1"}], rows=[tampered], discovery_metrics={}, start=start, end=end)
    assert broken["summary"]["feature_hash_integrity_pass"] is False
