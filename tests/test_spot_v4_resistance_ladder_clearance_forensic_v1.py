from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_resistance_ladder_clearance_forensic_v1.py"

spec = importlib.util.spec_from_file_location("spot_v4_resistance_ladder_clearance_forensic_v1_test", SCRIPT)
assert spec is not None and spec.loader is not None
MOD = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def stamp(minute: int) -> pd.Timestamp:
    return pd.Timestamp(f"2026-08-06T00:{minute:02d}:00Z")


def zone(**overrides):
    payload = {
        "zone_id": "5m:RESISTANCE:PIVOT:1:100",
        "direction": "RESISTANCE",
        "state": "ACTIVE",
        "timeframe": "5m",
        "base_price": 101.0,
        "bottom": 100.8,
        "top": 101.2,
        "available_at": "2026-08-05T23:55:00+00:00",
        "strength_score": 20.0,
        "role_reversed_from": None,
    }
    payload.update(overrides)
    return payload


def test_active_resistance_band_filters_direction_state_strength_and_price() -> None:
    by_tf = {
        "5m": {
            "zones": [
                zone(zone_id="keep", bottom=100.5, top=101.0),
                zone(zone_id="support", direction="SUPPORT", bottom=99.0, top=100.0),
                zone(zone_id="broken", state="BROKEN", bottom=101.0, top=101.5),
                zone(zone_id="weak", strength_score=1.0, bottom=101.0, top=101.5),
                zone(zone_id="far", bottom=104.1, top=104.5),
                zone(zone_id="below", bottom=98.0, top=99.9),
            ]
        },
        "15m": {"zones": []},
        "1h": {"zones": []},
        "4h": {"zones": []},
    }
    result = MOD.active_resistance_zones_within_band(by_tf, entry_reference=100.0)
    assert [item["zone_id"] for item in result] == ["keep"]
    assert result[0]["distance_to_zone_pct"] == 0.5


def test_cluster_resistance_zones_merges_only_price_overlap() -> None:
    zones = [
        zone(zone_id="a", bottom=100.5, top=101.0, timeframe="5m"),
        zone(zone_id="b", bottom=100.8, top=101.3, timeframe="1h"),
        zone(zone_id="c", bottom=102.0, top=102.4, timeframe="15m"),
    ]
    clusters = MOD.cluster_resistance_zones(zones, entry_reference=100.0)
    assert len(clusters) == 2
    assert clusters[0]["zone_count"] == 2
    assert clusters[0]["multi_timeframe"] is True
    assert clusters[0]["timeframes"] == ["1h", "5m"]
    assert clusters[1]["zone_count"] == 1


def test_ladder_features_preserve_raw_and_cluster_views() -> None:
    zones = [
        zone(zone_id="a", bottom=100.2, top=100.8, timeframe="5m", strength_score=60.0),
        zone(zone_id="b", bottom=100.4, top=101.0, timeframe="1h", strength_score=40.0, role_reversed_from="old"),
        zone(zone_id="c", bottom=102.0, top=102.2, timeframe="15m", strength_score=30.0),
    ]
    for item in zones:
        item["distance_to_zone_pct"] = max(0.0, (item["bottom"] / 100.0 - 1.0) * 100.0)
        item["zone_width_pct"] = (item["top"] - item["bottom"]) / 100.0 * 100.0
    clusters = MOD.cluster_resistance_zones(zones, entry_reference=100.0)
    result = MOD.ladder_features(zones, clusters, entry_reference=100.0)
    assert result["raw_zone_count_within_4pct"] == 3
    assert result["cluster_count_within_4pct"] == 2
    assert result["overlap_excess_zone_count"] == 1
    assert result["ltf_zone_count"] == 2
    assert result["htf_zone_count"] == 1
    assert result["role_reversal_zone_count"] == 1
    assert result["diagnostic_strength_ge_50_zone_count"] == 1
    assert result["first_strong_resistance_timeframe"] == "5m"


def test_outcome_proxy_orders_target4_before_invalidation() -> None:
    data = pd.DataFrame([
        {"high": 103.0, "low": 99.0, "close_time": stamp(5)},
        {"high": 104.1, "low": 99.5, "close_time": stamp(10)},
        {"high": 105.0, "low": 97.0, "close_time": stamp(15)},
    ])
    result = MOD.ordered_target4_vs_invalid(
        data,
        accepted_at=stamp(0).to_pydatetime(),
        end_at=stamp(20).to_pydatetime(),
        entry_reference=100.0,
        structural_invalid=98.0,
    )
    assert result["state"] == "TARGET4_FIRST"
    assert result["event_at"] == stamp(10).to_pydatetime().isoformat()
    assert result["canonical_tp1"] is False


def test_outcome_proxy_marks_same_bar_ambiguity() -> None:
    data = pd.DataFrame([
        {"high": 104.2, "low": 97.9, "close_time": stamp(5)},
    ])
    result = MOD.ordered_target4_vs_invalid(
        data,
        accepted_at=stamp(0).to_pydatetime(),
        end_at=stamp(10).to_pydatetime(),
        entry_reference=100.0,
        structural_invalid=98.0,
    )
    assert result["state"] == "BOTH_SAME_BAR"


def test_frozen_zone_break_requires_strict_close_above_buffer(monkeypatch) -> None:
    data = pd.DataFrame([
        {"close": 100.10, "close_time": stamp(5)},
        {"close": 100.11, "close_time": stamp(10)},
    ])
    monkeypatch.setattr(MOD.snr, "_atr", lambda frame, period: pd.Series([1.0, 1.0]))
    result = MOD.first_frozen_zone_break(
        data,
        zone=zone(top=100.0),
        accepted_at=stamp(0).to_pydatetime(),
        end_at=stamp(20).to_pydatetime(),
    )
    assert result is not None
    assert result["break_threshold"] == 100.1
    assert result["break_at"] == stamp(10).to_pydatetime().isoformat()


def test_replay_initial_ladder_requires_all_members_for_cluster_clearance(monkeypatch) -> None:
    zones = [
        zone(zone_id="a", top=100.0, bottom=99.5, timeframe="5m"),
        zone(zone_id="b", top=101.0, bottom=100.5, timeframe="5m"),
    ]
    clusters = [{
        "cluster_number": 1,
        "zone_ids": ["a", "b"],
        "timeframes": ["5m"],
    }]
    frame = pd.DataFrame([
        {"close": 100.2, "close_time": stamp(5)},
        {"close": 100.3, "close_time": stamp(10)},
    ])
    monkeypatch.setattr(MOD.snr, "_atr", lambda data, period: pd.Series([0.1, 0.1]))
    result = MOD.replay_initial_ladder_clearance(
        zones,
        clusters,
        {"5m": frame},
        accepted_at=stamp(0).to_pydatetime(),
        end_at=stamp(10).to_pydatetime(),
    )
    assert result["broken_zone_count"] == 1
    assert result["cleared_cluster_count"] == 0
    assert result["all_initial_clusters_cleared"] is False


def test_emergent_resistance_only_counts_zones_available_after_acceptance() -> None:
    results = {
        "5m": {
            "zones": [
                zone(zone_id="old", available_at=stamp(0).isoformat(), bottom=101.0, top=101.2),
                zone(zone_id="new", available_at=stamp(10).isoformat(), bottom=102.0, top=102.2, state="BROKEN"),
            ]
        },
        "15m": {"zones": []},
        "1h": {"zones": []},
        "4h": {"zones": []},
    }
    result = MOD.posthoc_emergent_resistance(
        results,
        accepted_at=stamp(5).to_pydatetime(),
        entry_reference=100.0,
    )
    assert result["posthoc_only"] is True
    assert result["emergent_zone_count_within_4pct"] == 1
    assert result["emergent_broken_zone_count"] == 1
    assert result["zones"][0]["zone_id"] == "new"


def test_context_overlay_is_diagnostic_only() -> None:
    result = MOD.context_resistance_overlay(
        {"zones": [zone(bottom=102.0, top=103.0)]},
        entry_reference=100.0,
        timeframe="12h",
    )
    assert result["gate_effect"] == "NONE"
    assert result["room_pct"] == 2.0
    assert result["within_4pct"] is True


def test_requested_cohorts_and_timeframes_are_frozen() -> None:
    assert MOD.PRIMARY == ("TUTUSDT", "REDUSDT", "LAUSDT", "XAIUSDT")
    assert MOD.CONTROLS == ("ACEUSDT", "EDENUSDT", "GPSUSDT", "ONGUSDT", "OPNUSDT")
    assert MOD.CANONICAL_TIMEFRAMES == ("5m", "15m", "1h", "4h")
    assert MOD.CONTEXT_TIMEFRAMES == ("6h", "8h", "12h", "1d", "1w")
    assert MOD.ACTIVE_ROOM_MIN_PCT == 4.0
    assert MOD.TARGET_PCT == 4.0
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"
    assert MOD.THRESHOLD_CHANGE == "NO"


def test_group_summary_separates_initial_clearance_and_emergent_features() -> None:
    rows = [{
        "symbol": "TUTUSDT",
        "outcome_proxy": {"state": "TARGET4_FIRST"},
        "initial_ladder_features": {
            "raw_zone_count_within_4pct": 4,
            "cluster_count_within_4pct": 2,
            "overlap_excess_zone_count": 2,
            "ltf_zone_count": 3,
            "htf_zone_count": 1,
            "role_reversal_zone_count": 1,
            "max_strength": 60.0,
            "first_resistance_distance_pct": 0.1,
        },
        "initial_clearance": {
            "zone_clearance_ratio": 0.75,
            "cluster_clearance_ratio": 0.5,
            "clearance_velocity_zones_per_hour": 3.0,
            "all_initial_clusters_cleared": False,
        },
        "emergent_resistance": {
            "emergent_zone_count_within_4pct": 5,
            "emergent_cluster_count_within_4pct": 3,
        },
    }]
    result = MOD.summarize_group(rows)
    assert result["outcomes"] == {"TARGET4_FIRST": 1}
    assert result["median_initial_raw_zone_count"] == 4.0
    assert result["median_zone_clearance_ratio"] == 0.75
    assert result["median_emergent_zone_count"] == 5.0
