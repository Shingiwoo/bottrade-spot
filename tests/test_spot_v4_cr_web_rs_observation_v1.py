from __future__ import annotations

from datetime import UTC, datetime, timedelta
from copy import deepcopy
import pytest

from spot_v4_web.cr_live_rs_observation_v1 import project_ui_rs

NOW = datetime(2026, 10, 21, 6, 45, 0, tzinfo=UTC)


def iso(d):
    return d.isoformat().replace("+00:00", "Z")


def row(symbol="AAAUSDT", *, age=30, offset=0, causal=True, rs=1.25):
    data_at = NOW - timedelta(seconds=age) + timedelta(seconds=offset)
    return {
        "symbol": symbol,
        "observed_at": iso(data_at),
        "market_data_as_of": iso(data_at),
        "causal_boundary_verified": causal,
        "source_cutoffs": {
            "coin_closed_bar_cutoff_at": iso(data_at - timedelta(seconds=1)),
            "btc_closed_bar_cutoff_at": iso(data_at - timedelta(seconds=1)),
        },
        "relative_strength": {"coin_vs_btc_1h_pct_points": rs},
    }


def candidate(symbol):
    return {
        "symbol": symbol,
        "scores": {"rotation_potential": 88, "ignition_now": 72},
        "rotation_state": "HYPER_ARMED",
        "live_context": {"live_rs_score": None, "rank_velocity_score": 44},
        "authority": {"decision_authority": "NONE"},
    }


def test_current_valid_source_observes_without_rewriting_producer_fields():
    rows = [candidate("AAAUSDT"), candidate("BBBUSDT")]
    original = deepcopy(rows)
    meta = project_ui_rs(rows, {"model": "UMC", "contexts": [row()]}, now=NOW)
    assert meta["available_count"] == 1
    assert meta["score_recalculated"] is False
    assert meta["historical_T0_modified"] is False
    assert meta["decision_authority"] == "NONE"
    assert rows[0]["live_context"]["rs_observation"]["rs_1h_vs_btc_pp"] == 1.25
    assert rows[0]["live_context"]["rs_observation"]["used_for_scoring"] is False
    assert rows[1]["live_context"]["rs_observation"]["status"] == "MISSING"
    assert all(rows[i]["scores"] == original[i]["scores"] for i in (0, 1))
    assert all(rows[i]["rotation_state"] == original[i]["rotation_state"] for i in (0, 1))
    assert rows[0]["live_context"]["live_rs_score"] is None


@pytest.mark.parametrize("change,expected", [
    ({"age": 901}, "STALE_REJECTED"),
    ({"offset": 120}, "FUTURE_REJECTED"),
    ({"causal": False}, "CAUSAL_BOUNDARY_UNVERIFIED"),
    ({"rs": None}, "RS_VALUE_MISSING"),
    ({"rs": float("nan")}, "RS_VALUE_MISSING"),
])
def test_negative_source_fails_closed(change, expected):
    result = candidate("AAAUSDT")
    project_ui_rs([result], {"contexts": [row(**change)]}, now=NOW)
    obs = result["live_context"]["rs_observation"]
    assert obs["status"] == expected
    assert obs["rs_1h_vs_btc_pp"] is None


def test_missing_or_unparseable_time_or_cutoffs_never_assumed():
    a = row()
    a["observed_at"] = "not-a-time"
    b = row(symbol="BBBUSDT")
    b["source_cutoffs"]["btc_closed_bar_cutoff_at"] = iso(NOW + timedelta(seconds=60))
    rows = [candidate("AAAUSDT"), candidate("BBBUSDT")]
    project_ui_rs(rows, {"contexts": [a, b]}, now=NOW)
    assert rows[0]["live_context"]["rs_observation"]["status"] == "TIMESTAMP_INVALID"
    assert rows[1]["live_context"]["rs_observation"]["status"] == "CUTOFF_INVALID"


def test_prefer_latest_valid_to_newer_stale_record():
    c = candidate("AAAUSDT")
    umc = {"contexts": [row(age=60, rs=3.2), row(age=1000, rs=-8.0)]}
    project_ui_rs([c], umc, now=NOW)
    assert c["live_context"]["rs_observation"]["rs_1h_vs_btc_pp"] == 3.2


def test_source_unavailable_is_explicit_and_preserves_state():
    c = candidate("AAAUSDT")
    before = deepcopy(c)
    meta = project_ui_rs([c], None, now=NOW)
    assert meta["available_count"] == 0
    assert c["live_context"]["rs_observation"]["status"] == "SOURCE_UNAVAILABLE"
    assert c["scores"] == before["scores"]
    assert c["rotation_state"] == before["rotation_state"]
