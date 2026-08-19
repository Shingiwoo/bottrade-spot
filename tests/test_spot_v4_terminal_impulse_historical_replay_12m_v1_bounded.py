from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

from scripts import spot_v4_terminal_impulse_historical_replay_12m_v1 as hist
from scripts import spot_v4_terminal_impulse_historical_replay_12m_v1_bounded as bounded


def hourly_frame(count: int = 40) -> pd.DataFrame:
    base = pd.Timestamp("2026-01-01T00:00:00Z")
    rows = []
    for idx in range(count):
        opened = base + pd.to_timedelta(idx, unit="h")
        close = 100.0 + idx * 0.5
        rows.append({
            "open_time": opened,
            "close_time": opened + pd.to_timedelta(3599, unit="s"),
            "open": close - 0.2,
            "high": close + 0.7,
            "low": close - 0.8,
            "close": close,
            "volume": 10 + idx,
            "quote_volume": (10 + idx) * close,
            "trades": 100 + idx,
        })
    return pd.DataFrame(rows)


def test_runner_is_research_only_and_same_base_contract():
    assert bounded.READ_ONLY is True
    assert bounded.EXECUTION_EFFECT == "NONE"
    assert bounded.PRODUCTION_GATE_CHANGE == "NO"
    assert bounded.THRESHOLD_CHANGE == "NO"
    assert bounded.COHORT_RESET == "NO"
    assert bounded.DISCOVERY_SEMANTICS_CHANGE == "NO"
    assert bounded.BASE_MODEL == hist.MODEL
    assert bounded.BASE_SCHEMA_VERSION == hist.SCHEMA_VERSION


def test_columnar_compilation_matches_validated_v1_series():
    frame = hourly_frame()
    start = pd.Timestamp(frame["close_time"].iloc[24]).to_pydatetime()
    end = (pd.Timestamp(frame["close_time"].iloc[-1]) + pd.to_timedelta(1, unit="s")).to_pydatetime()

    expected = hist.compile_hourly_ticker_series(frame, "TESTUSDT", start, end)
    actual = bounded.compile_hourly_ticker_frame(frame, "TESTUSDT", start, end)

    assert isinstance(actual, pd.DataFrame)
    assert len(actual) == len(expected)
    assert list(actual.columns) == list(bounded._COMPILED_COLUMNS)

    for idx, item in enumerate(expected):
        row = actual.iloc[idx]
        assert pd.Timestamp(row["available_at"]) == pd.Timestamp(item["available_at"])
        ticker = bounded.ticker_from_compiled_row("TESTUSDT", row)
        for key in (
            "lastPrice",
            "priceChangePercent",
            "quoteVolume",
            "volume",
            "count",
            "highPrice",
            "lowPrice",
        ):
            assert float(ticker[key]) == pytest.approx(float(item["ticker"][key]))


def _fake_runtime() -> dict:
    return {
        "CONFIG": {
            "GAINER_PERSISTENCE_MAX_GAP_MINUTES": 45,
            "GAINER_PERSISTENCE_HISTORY_LIMIT": 20,
        },
        "build_main_admission_policy": lambda tickers, _limit: (object(), list(tickers)),
        "select_gainer_diagnostic_candidates": lambda _tickers: [],
        "build_leader_rotation_candidates": lambda _tickers, _persisted: {"candidates": []},
        "pump_universe_eligible": lambda _change, _volume: False,
        "select_pump_candidates": lambda rows, _limit: list(rows),
    }


def test_bounded_build_episodes_matches_validated_v1_on_fixture(tmp_path: Path):
    cache = tmp_path / "cache"
    cache.mkdir()
    symbols = ["AUSDT", "BUSDT"]
    frame = hourly_frame(42)
    for symbol in symbols:
        frame.to_csv(hist.cache_path(cache, symbol), index=False, compression="gzip")

    start = pd.Timestamp(frame["close_time"].iloc[24]).to_pydatetime()
    end = start + timedelta(hours=6)
    runtime = _fake_runtime()

    expected_episodes, expected_metrics = hist.build_episodes(
        runtime=runtime,
        cache_dir=cache,
        universe=symbols,
        start=start,
        end=end,
        checkpoint_minutes=15,
        discovery_scope="FULL_DISCOVERY",
        persistence_path=tmp_path / "persistence-v1.json",
        gap_minutes=90,
        max_hours=72,
    )
    actual_episodes, actual_metrics = bounded.build_episodes_bounded(
        runtime=runtime,
        cache_dir=cache,
        universe=symbols,
        start=start,
        end=end,
        checkpoint_minutes=15,
        discovery_scope="FULL_DISCOVERY",
        persistence_path=tmp_path / "persistence-bounded.json",
        gap_minutes=90,
        max_hours=72,
    )

    assert actual_episodes == expected_episodes
    for key in (
        "checkpoint_count",
        "historically_available_symbol_count",
        "episode_count",
        "selection_source_counts",
        "discovery_scope",
    ):
        assert actual_metrics[key] == expected_metrics[key]

    assert actual_metrics["ticker_series_storage"] == bounded.TICKER_SERIES_STORAGE
    assert actual_metrics["ticker_series_row_count"] > 0
    assert actual_metrics["bounded_memory_runner"] is True
    assert actual_metrics["discovery_semantics_change"] == "NO"


def test_install_patch_replaces_only_episode_builder(monkeypatch):
    original = hist.build_episodes
    try:
        bounded.install_bounded_patch()
        assert hist.build_episodes is bounded.build_episodes_bounded
    finally:
        hist.build_episodes = original
