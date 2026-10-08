from __future__ import annotations

from screener_v33.spot_v4.capital_rotation_base_adapter_v1 import (
    MODEL,
    build_base_adapter_snapshot,
)


def _fast(
    symbol: str = "AAAUSDT",
    *,
    accepted_retest: bool = True,
    accepted_15m: bool = True,
    micro_hl: bool = True,
    recovery_lane: bool = True,
    support_state: str = "ACTIVE",
    mitigated_at=None,
    method: str = "ROLE_REVERSAL",
    last_touch_at: str | None = "2026-10-07T23:00:00Z",
) -> dict:
    return {
        "symbol": symbol,
        "evaluated_at": "2026-10-07T23:05:00Z",
        "decision_snapshot": {
            "ema13_15m_acceptance": accepted_15m,
            "micro_higher_low_5m": micro_hl,
            "recovery_lane": recovery_lane,
        },
        "support_resistance": {
            "nearest_support": {
                "accepted_retest": accepted_retest,
                "state": support_state,
                "mitigated_at": mitigated_at,
                "method": method,
                "timeframe": "15m",
                "zone_id": "15m:SUPPORT:1",
                "origin_at": "2026-10-07T22:30:00Z",
                "available_at": "2026-10-07T22:45:00Z",
                "last_touch_at": last_touch_at,
            }
        },
    }


def _fq(*rows: dict) -> dict:
    return {
        "model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1",
        "schema_version": "1.5.0",
        "evaluated_at": "2026-10-07T23:05:01Z",
        "rows": list(rows),
    }


def _sonar(symbol: str = "AAAUSDT", *, reaccel: bool = True) -> dict:
    return {
        "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
        "schema_version": "1.0.0",
        "rows": [{
            "symbol": symbol,
            "evaluated_at": "2026-10-07T23:05:00Z",
            "motion_lane": "REACCEL" if reaccel else "FRESH",
            "activity_state": "REACCELERATION" if reaccel else "ACTIVE",
            "features": {
                "leader_memory": {
                    "reacceleration_context": reaccel,
                }
            },
        }],
    }


def test_confirmed_reaccumulation_reuses_accepted_support_retest():
    out = build_base_adapter_snapshot(
        fast_qualification=_fq(_fast()),
        unified_sonar=_sonar(),
    )
    row = out["rows"]["AAAUSDT"]

    assert out["model"] == MODEL
    assert row["base_type"] == "ROLE_REVERSAL_RETEST"
    assert row["base_timestamp"] == "2026-10-07T23:00:00Z"
    assert row["base_valid"] is True
    assert row["reaccumulation_state"] == "REACCUMULATION_CONFIRMED"


def test_no_accepted_retest_does_not_fabricate_base():
    out = build_base_adapter_snapshot(
        fast_qualification=_fq(_fast(accepted_retest=False)),
        unified_sonar=_sonar(),
    )
    row = out["rows"]["AAAUSDT"]

    assert row["base_type"] is None
    assert row["base_timestamp"] is None
    assert row["base_valid"] is None
    assert (
        row["reaccumulation_state"]
        == "REACCUMULATION_WATCH_NO_CONFIRMED_BASE"
    )


def test_accepted_retest_without_current_acceptance_is_invalid_not_confirmed():
    out = build_base_adapter_snapshot(
        fast_qualification=_fq(_fast(accepted_15m=False)),
        unified_sonar=_sonar(),
    )
    row = out["rows"]["AAAUSDT"]

    assert row["base_valid"] is False
    assert row["reaccumulation_state"] == "RESET_INVALIDATED"


def test_base_timestamp_is_not_backfilled_from_origin():
    out = build_base_adapter_snapshot(
        fast_qualification=_fq(_fast(last_touch_at=None)),
        unified_sonar=_sonar(),
    )
    row = out["rows"]["AAAUSDT"]

    assert row["base_valid"] is True
    assert row["base_timestamp"] is None
    assert (
        row["source_provenance"]["base_timestamp_semantics"]
        == "ACCEPTED_RETEST_LAST_TOUCH_AT_ONLY"
    )


def test_non_reaccel_valid_base_is_structural_base_confirmed():
    out = build_base_adapter_snapshot(
        fast_qualification=_fq(_fast(recovery_lane=False)),
        unified_sonar=_sonar(reaccel=False),
    )
    row = out["rows"]["AAAUSDT"]

    assert row["base_valid"] is True
    assert row["reaccumulation_state"] == "STRUCTURAL_BASE_CONFIRMED"


def test_breakout_origin_is_not_promoted_to_base():
    fast = _fast(accepted_retest=False, recovery_lane=False)
    fast["candidate_stage"] = "ACCELERATION"
    fast["decision_snapshot"]["breakout_1h"] = True
    out = build_base_adapter_snapshot(
        fast_qualification=_fq(fast),
        unified_sonar=_sonar(reaccel=False),
    )
    row = out["rows"]["AAAUSDT"]

    assert row["base_type"] is None
    assert row["base_valid"] is None
    assert row["source_provenance"]["breakout_origin_as_base"] is False


def test_adapter_has_no_trading_authority():
    out = build_base_adapter_snapshot(
        fast_qualification=_fq(_fast()),
        unified_sonar=_sonar(),
    )
    row = out["rows"]["AAAUSDT"]

    assert out["decision_authority"] == "NONE"
    assert out["execution_effect"] == "NONE"
    assert row["decision_authority"] == "NONE"
    assert row["execution_effect"] == "NONE"
    assert row["ready_mutation"] is False
    assert row["paper_mutation"] is False
    assert row["telegram_mutation"] is False
    assert row["be_mutation"] is False
    assert row["live_order_change"] is False
