from datetime import datetime, timedelta, timezone

from screener_v33.spot_v4.sonar_threshold_shadow_v1 import (
    build_snapshot,
    cell_key,
    symbols_requiring_ema,
)


NOW = datetime(2026, 9, 26, 10, 45, tzinfo=timezone.utc)


def sonar_payload():
    return {
        "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
        "evaluated_at": NOW.isoformat(),
        "rows": [
            {
                "opportunity_id": "A:1",
                "symbol": "AUSDT",
                "sonar_state": "BUILDING",
                "activity_state": "ACTIVE",
                "attention_score": 40,
                "active_pulse_60m": 1,
                "pulse_qualified": True,
                "current_price": 100.0,
            },
            {
                "opportunity_id": "B:1",
                "symbol": "BUSDT",
                "sonar_state": "BUILDING",
                "activity_state": "ACTIVE",
                "attention_score": 38,
                "active_pulse_60m": 1,
                "pulse_qualified": True,
                "current_price": 100.0,
            },
            {
                "opportunity_id": "C:1",
                "symbol": "CUSDT",
                "sonar_state": "WATCH",
                "activity_state": "DORMANT",
                "attention_score": 20,
                "active_pulse_60m": 0,
                "pulse_qualified": False,
                "current_price": 100.0,
            },
        ],
    }


def fresh_payload():
    return {
        "candidate_pool": [
            {
                "symbol": "AUSDT",
                "price": 100.0,
                "ema50_d1_distance_pct": 9.0,
                "change_24h_pct": 9.0,
            },
            {
                "symbol": "BUSDT",
                "price": 100.0,
                "ema50_d1_distance_pct": 14.0,
                "change_24h_pct": 13.0,
            },
        ],
        "funnel_evidence": {
            "prefilter_rejections": [
                {
                    "symbol": "CUSDT",
                    "price": 100.0,
                    "reason_codes": ["CHANGE24_GT_10PCT"],
                    "metrics": {"change_24h_pct": 15.0},
                },
                {
                    "symbol": "DUSDT",
                    "price": 100.0,
                    "reason_codes": ["CHANGE24_GT_10PCT"],
                    "metrics": {"change_24h_pct": 25.0},
                },
            ],
            "stage1_rejections": [],
            "flow_rejections": [],
        },
        "market_movers": {
            "captured_at_utc": NOW.isoformat(),
            "rank_index": {
                "AUSDT": {"price": 100.0, "change_24h_pct": 9.0},
                "BUSDT": {"price": 100.0, "change_24h_pct": 13.0},
                "CUSDT": {"price": 100.0, "change_24h_pct": 15.0},
                "DUSDT": {"price": 100.0, "change_24h_pct": 25.0},
            },
        },
    }


def micro_payload(prices=None, at=NOW):
    prices = prices or {"AUSDT": 100.0, "BUSDT": 100.0, "CUSDT": 100.0}
    return {
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
        "evaluated_at": at.isoformat(),
        "rows": [
            {"symbol": symbol, "price": price}
            for symbol, price in prices.items()
        ],
    }


def test_threshold_shadow_builds_full_4x4_matrix_without_authority():
    c_ema = 100.0 / 1.14
    snapshot, state = build_snapshot(
        sonar_payload(),
        fresh_payload(),
        micro_payload=micro_payload(),
        ema50_overrides={"CUSDT": c_ema},
        now=NOW,
    )

    assert len(snapshot["matrix"]) == 16
    baseline = snapshot["matrix"][cell_key(10.0, 10.0)]
    midpoint = snapshot["matrix"][cell_key(15.0, 15.0)]
    assert baseline["eligible_now"] == 1
    assert baseline["recaptured_vs_10_10_now"] == 0
    assert midpoint["eligible_now"] == 3
    assert midpoint["recaptured_vs_10_10_now"] == 2
    assert snapshot["decision_authority"] == "NONE"
    assert snapshot["changes_admission"] is False
    assert snapshot["ready_mutation"] is False
    assert snapshot["policy"]["room_le_4pct_is_hard_blocker"] is False
    assert state["ema_cache"]["CUSDT"]["source"] == "BINANCE_D1_DETECTED_SYMBOL"


def test_threshold_shadow_tracks_recap_outcome_noise_and_chase_proxy():
    c_ema = 100.0 / 1.14
    _, state1 = build_snapshot(
        sonar_payload(),
        fresh_payload(),
        micro_payload=micro_payload(),
        ema50_overrides={"CUSDT": c_ema},
        now=NOW,
    )

    later = NOW + timedelta(minutes=61)
    snapshot2, _ = build_snapshot(
        sonar_payload(),
        fresh_payload(),
        prior_state=state1,
        micro_payload=micro_payload(
            prices={"AUSDT": 100.0, "BUSDT": 96.0, "CUSDT": 106.0},
            at=later,
        ),
        now=later,
    )
    midpoint = snapshot2["matrix"][cell_key(15.0, 15.0)]
    assert midpoint["matured_60m"] == 3
    assert midpoint["hit_3pct"] == 1
    assert midpoint["hit_5pct"] == 1
    assert midpoint["hit_8pct"] == 0
    assert midpoint["noise_proxy_60m"] == 2
    assert midpoint["chase_proxy_60m"] == 1
    assert midpoint["recaptured_matured_60m"] == 2
    assert midpoint["recaptured_hit_3pct"] == 1
    assert midpoint["recaptured_noise_proxy_60m"] == 1
    assert midpoint["recaptured_chase_proxy_60m"] == 1


def test_missing_ema_requests_only_detected_symbols_inside_max_change24():
    sonar = sonar_payload()
    sonar["rows"].append(
        {
            "opportunity_id": "D:1",
            "symbol": "DUSDT",
            "sonar_state": "WATCH",
            "attention_score": 20,
            "current_price": 100.0,
        }
    )
    missing = symbols_requiring_ema(
        sonar,
        fresh_payload(),
        micro_payload=micro_payload(
            prices={
                "AUSDT": 100.0,
                "BUSDT": 100.0,
                "CUSDT": 100.0,
                "DUSDT": 100.0,
            }
        ),
        now=NOW,
    )
    assert missing == ["CUSDT"]



def test_strategy_matrix_runs_threshold_shadow_after_sonar():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    text = (root / "scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text(
        encoding="utf-8"
    )
    assert "def _run_sonar_threshold_shadow_sidecar" in text
    main = text.split("def main() -> int:", 1)[1]
    assert main.index("_run_unified_attention_sonar_sidecar") < main.index(
        "_run_sonar_threshold_shadow_sidecar"
    )
    assert "SONAR_THRESHOLD_SHADOW_SIDECAR=" in main
