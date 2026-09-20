from datetime import UTC, datetime, timedelta

import pandas as pd

from screener_v33.spot_v4 import early_setup_profile_forward_v1 as e


def kline(open_at: datetime, minutes: int, o: float, h: float, l: float, c: float, qv: float = 1000.0):
    open_ms = int(open_at.timestamp() * 1000)
    close_ms = open_ms + minutes * 60_000 - 1
    return [
        open_ms,
        str(o),
        str(h),
        str(l),
        str(c),
        "100",
        close_ms,
        str(qv),
        10,
        "50",
        str(qv / 2),
        "0",
    ]


def test_plan_geometry_recomputes_target_from_candidate_entry():
    out = e._plan_geometry(
        entry_price=100.0,
        hl_price=98.0,
        break_close=100.5,
        hh_price=100.0,
    )
    assert out["valid"] is True
    assert out["structural_invalid"] == 97.902
    assert round(out["risk_pct"], 3) == 2.098
    assert out["tp1_distance_pct"] == 4.196
    assert out["tp1"] == 104.196
    assert out["research_risk_cap_pass"] is True


def test_frame_parser_excludes_not_yet_closed_bar_but_can_keep_open_bar_for_entry():
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    rows = [
        kline(start, 5, 100, 101, 99, 100.5),
        kline(start + timedelta(minutes=5), 5, 100.5, 102, 100, 101.5),
    ]
    cutoff = start + timedelta(minutes=7)
    closed = e._frame_from_klines(rows, cutoff, closed_only=True)
    available = e._frame_from_klines(rows, cutoff, closed_only=False)
    assert len(closed) == 1
    assert len(available) == 2
    assert float(available.iloc[-1]["open"]) == 100.5


def _candidate_frames(start: datetime):
    f5 = pd.DataFrame(
        [
            {
                "open_time": pd.Timestamp(start + timedelta(minutes=5 * i)),
                "close_time": pd.Timestamp(start + timedelta(minutes=5 * (i + 1)) - timedelta(milliseconds=1)),
                "open": 100 + i * 0.1,
                "high": 101 + i * 0.1,
                "low": 99 + i * 0.1,
                "close": 100 + i * 0.1,
                "quote_volume": 1000,
                "volume": 100,
            }
            for i in range(12)
        ]
    )
    f5.loc[8, "close"] = 105.0
    f5.loc[9, "open"] = 105.1
    f15 = pd.DataFrame(
        [
            {
                "open_time": pd.Timestamp(start + timedelta(minutes=15 * i)),
                "close_time": pd.Timestamp(start + timedelta(minutes=15 * (i + 1)) - timedelta(milliseconds=1)),
                "open": 100,
                "high": 101,
                "low": 99,
                "close": 100,
                "quote_volume": 1000,
                "volume": 100,
            }
            for i in range(5)
        ]
    )
    return f5, f15


def _five_chain(start: datetime):
    return {
        "available": True,
        "points": [
            {"kind": "LOW", "label": "LL", "price": 95.0, "confirmed_at": (start + timedelta(minutes=10)).isoformat()},
            {"kind": "HIGH", "label": "LH", "price": 102.0, "confirmed_at": (start + timedelta(minutes=15)).isoformat()},
            {"kind": "HIGH", "label": "HH", "price": 104.0, "confirmed_at": (start + timedelta(minutes=25)).isoformat()},
            {"kind": "LOW", "label": "HL", "price": 99.0, "confirmed_at": (start + timedelta(minutes=30)).isoformat()},
        ],
    }


def _fifteen_chain(start: datetime, *, supportive: bool = True):
    return {
        "available": True,
        "points": [
            {"kind": "HIGH", "label": "HH" if supportive else "LH", "price": 103.0, "confirmed_at": (start + timedelta(minutes=15)).isoformat()},
            {"kind": "LOW", "label": "HL", "price": 98.0, "confirmed_at": (start + timedelta(minutes=30)).isoformat()},
        ],
    }


def test_candidate_uses_break_time_prefix_not_full_observed_chain(monkeypatch):
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    f5, f15 = _candidate_frames(start)
    seen_5m_lengths = []

    def fake_chain(frame, *, left, right):
        if left == 2:
            seen_5m_lengths.append(len(frame))
            return _five_chain(start) if len(frame) == 9 else {"available": False, "points": []}
        return _fifteen_chain(start, supportive=True)

    monkeypatch.setattr(e.smc, "alternating_swing_chain", fake_chain)
    observed_at = start + timedelta(minutes=45, seconds=30)
    out = e._candidate_geometry(
        closed_5m=f5,
        all_5m=f5,
        closed_15m=f15,
        first_detected_at=start + timedelta(minutes=5),
        observed_at=observed_at,
    )
    assert out["status"] == "CANDIDATE"
    assert out["high"]["label"] == "HH"
    assert out["low"]["label"] == "HL"
    assert out["entry_price"] == 105.1
    assert out["entry_latency_seconds"] == 30.0
    assert out["latency_observability"]["entry_open_age_at_observation_seconds"] == 30.0
    assert out["latency_observability"]["break_to_entry_open_seconds"] == 0.001
    assert out["latency_observability"]["detection_to_break_seconds"] == 2399.999
    assert out["causal_prefix_bars_5m"] == 9
    assert max(seen_5m_lengths) == 9
    assert len(f5) not in seen_5m_lengths


def test_candidate_waits_when_15m_is_not_supportive(monkeypatch):
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    f5, f15 = _candidate_frames(start)

    def fake_chain(frame, *, left, right):
        if left == 2:
            return _five_chain(start) if len(frame) == 9 else {"available": False, "points": []}
        return _fifteen_chain(start, supportive=False)

    monkeypatch.setattr(e.smc, "alternating_swing_chain", fake_chain)
    out = e._candidate_geometry(
        closed_5m=f5,
        all_5m=f5,
        closed_15m=f15,
        first_detected_at=start,
        observed_at=start + timedelta(minutes=45, seconds=30),
    )
    assert out["status"] == "WAIT"
    assert out["reason"] == "NO_CAUSAL_HH_HL_BREAK_CANDIDATE"


def test_candidate_does_not_backdate_stale_next_open_entry(monkeypatch):
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    f5, f15 = _candidate_frames(start)

    def fake_chain(frame, *, left, right):
        if left == 2:
            return _five_chain(start) if len(frame) == 9 else {"available": False, "points": []}
        return _fifteen_chain(start, supportive=True)

    monkeypatch.setattr(e.smc, "alternating_swing_chain", fake_chain)
    out = e._candidate_geometry(
        closed_5m=f5,
        all_5m=f5,
        closed_15m=f15,
        first_detected_at=start,
        observed_at=start + timedelta(minutes=55),
    )
    assert out["status"] == "WAIT"
    assert out["reason"] == "MISSED_ENTRY_OPEN_LATENCY"
    assert out["stale_candidate_count"] == 1
    assert out["max_entry_open_latency_seconds"] == e.MAX_ENTRY_OPEN_LATENCY_SECONDS
    assert out["first_stale_candidate"]["entry_open_age_at_observation_seconds"] == 600.0
    assert out["first_stale_candidate"]["latency_observability"]["break_to_entry_open_seconds"] == 0.001


def test_scheduler_scans_small_active_set_in_same_cycle_and_prevents_newest_first_starvation():
    start = datetime(2026, 9, 20, 5, 0, tzinfo=UTC)
    candidates = []
    episodes = {}
    for i, symbol in enumerate(["AXLUSDT", "HUMAUSDT", "SIGNUSDT", "HYPERUSDT"]):
        detected = start + timedelta(minutes=i * 10)
        episode = f"EPI-{i}"
        candidates.append((detected, symbol, {}, episode))
        episodes[episode] = {
            "last_observed_at": (start + timedelta(minutes=30 + i * 5)).isoformat()
        }

    selected, scheduler = e._schedule_candidates(
        candidates,
        episodes=episodes,
        configured_budget=3,
    )

    assert [row[1] for row in selected] == [
        "AXLUSDT",
        "HUMAUSDT",
        "SIGNUSDT",
        "HYPERUSDT",
    ]
    assert scheduler["active_watch_count"] == 4
    assert scheduler["configured_budget"] == 3
    assert scheduler["effective_budget"] == 4
    assert scheduler["same_cycle_freshness_coverage"] is True
    assert scheduler["max_kline_requests_this_cycle"] == 9
    assert scheduler["max_kline_request_weight_this_cycle"] == 18


def test_scheduler_is_fair_and_bounded_when_watch_set_exceeds_auto_burst():
    start = datetime(2026, 9, 20, 5, 0, tzinfo=UTC)
    candidates = []
    episodes = {}
    for i in range(8):
        detected = start + timedelta(minutes=i)
        episode = f"EPI-{i}"
        candidates.append((detected, f"S{i}USDT", {}, episode))
        episodes[episode] = {
            "last_observed_at": (start + timedelta(minutes=i)).isoformat()
        }

    selected, scheduler = e._schedule_candidates(
        candidates,
        episodes=episodes,
        configured_budget=3,
    )

    assert [row[3] for row in selected] == [f"EPI-{i}" for i in range(6)]
    assert scheduler["effective_budget"] == 6
    assert scheduler["same_cycle_freshness_coverage"] is False
    assert scheduler["max_kline_requests_this_cycle"] == 13
    assert scheduler["max_kline_request_weight_this_cycle"] == 26


def test_frozen_snapshot_is_outcome_free_and_has_no_authority(monkeypatch):
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    rows5 = [
        kline(start + timedelta(minutes=5 * i), 5, 100 + i * 0.05, 101 + i * 0.05, 99 + i * 0.05, 100 + i * 0.05)
        for i in range(60)
    ]
    rows15 = [
        kline(start + timedelta(minutes=15 * i), 15, 100 + i * 0.1, 101 + i * 0.1, 99 + i * 0.1, 100 + i * 0.1)
        for i in range(24)
    ]
    btc5 = [
        kline(start + timedelta(minutes=5 * i), 5, 80000 + i, 80010 + i, 79990 + i, 80000 + i)
        for i in range(60)
    ]
    break_at = start + timedelta(minutes=200) - timedelta(milliseconds=1)
    entry_at = start + timedelta(minutes=200)
    monkeypatch.setattr(
        e,
        "_candidate_geometry",
        lambda **kwargs: {
            "status": "CANDIDATE",
            "high": {"kind": "HIGH", "label": "HH", "price": 108.0, "confirmed_at": (start + timedelta(minutes=150)).isoformat()},
            "low": {"kind": "LOW", "label": "HL", "price": 104.0, "confirmed_at": (start + timedelta(minutes=175)).isoformat()},
            "break_at": break_at,
            "break_close": 108.5,
            "entry_at": entry_at,
            "entry_price": 108.6,
            "zigzag_5m": {"policy": "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1"},
            "zigzag_15m_at_break": {"policy": "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1"},
        },
    )
    monkeypatch.setattr(
        e,
        "_strategy_projection",
        lambda facts: {
            "matched_cells": ["FAST_BREAKOUT", "MEDIUM_MOMENTUM"],
            "matched_lanes": ["FAST", "MEDIUM"],
            "matched_strategy_families": ["BREAKOUT", "MOMENTUM"],
            "selection_uses_outcome": False,
            "authority": "RESEARCH_HYPOTHESIS_ONLY",
        },
    )
    monkeypatch.setattr(
        e.elliott,
        "classify_frame",
        lambda frame: {
            "model": e.elliott.MODEL,
            "stage": "EW_W3_CANDIDATE",
            "structure_profile": "BULLISH_FLIP_HH_HL",
            "reason": "TEST",
        },
    )
    monkeypatch.setattr(
        e,
        "_snr_snapshot",
        lambda **kwargs: {
            "policy": "MERGED_POINT_IN_TIME_ZONE_ENGINE",
            "nearest_support": {"base_price": 104.0},
            "support_maturity_gate_pass": True,
            "nearest_resistance": None,
            "inside_active_resistance": False,
            "nearest_resistance_room_pct": None,
            "room_gate_pass": True,
        },
    )

    out = e.build_candidate_snapshot_from_klines(
        symbol="TESTUSDT",
        episode_id="EPI-1",
        first_detected_at=start + timedelta(minutes=5),
        first_detected_price=101.0,
        observed_at=start + timedelta(minutes=250),
        coin_5m_rows=rows5,
        coin_15m_rows=rows15,
        btc_5m_rows=btc5,
    )
    assert out["status"] == "CANDIDATE_FROZEN"
    assert out["authority"] == "RESEARCH_ONLY"
    assert out["ready_mutation"] is False
    assert out["strategy_mutation"] is False
    assert out["profile_authority_mutation"] is False
    assert out["telegram_mutation"] is False
    assert out["selection_uses_outcome"] is False
    assert out["outcome_fields_frozen"] is False
    assert "outcome" not in out
    assert out["research_plan"]["tp1_distance_pct"] >= 4.0
    assert out["early_profile_axis"]["stage"] == "EW_W3_CANDIDATE"


def test_forward_observer_bootstrap_does_not_backfill(tmp_path):
    root = tmp_path / "runtime"
    (root / "research").mkdir(parents=True)
    result = e.observe_from_tracker(
        runtime_root=root,
        now=datetime(2026, 9, 20, 1, 0, tzinfo=UTC),
    )
    assert result["status"] == "ACTIVATED_NO_BACKFILL"
    assert result["historical_backfill"] is False
    assert result["registration_count"] == 0
    assert result["ready_mutation"] is False


def test_atomic_json_research_artifact_is_world_readable(tmp_path):
    path = tmp_path / "artifact.json"
    e._atomic_json(path, {"ok": True})
    assert path.is_file()
    assert path.stat().st_mode & 0o777 == e.ARTIFACT_FILE_MODE
