from __future__ import annotations

from screener_v33.spot_v4.capital_rotation_structure_adapter_v1 import (
    MODEL,
    build_structure_adapter_snapshot,
)


def _fast_row(
    symbol: str = "AAAUSDT",
    *,
    breakout_1h: bool = False,
    breakout_15m: bool = True,
    breakout_5m: bool = False,
    reclaim_5m: bool = False,
    accepted_15m: bool = True,
    execution_pass: bool = True,
    failed_reclaim: bool = False,
    trigger: dict | None = None,
) -> dict:
    return {
        "model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1",
        "schema_version": "1.5.0",
        "symbol": symbol,
        "evaluated_at": "2026-10-08T00:00:00Z",
        "qualification_status": "BREAKOUT_CONFIRMATION",
        "candidate_stage": "ACCELERATION",
        "reason_codes": ["FAILED_RECLAIM"] if failed_reclaim else [],
        "decision_snapshot": {
            "price_at_decision": 10.0,
            "breakout_1h": breakout_1h,
            "breakout_15m": breakout_15m,
            "breakout_5m": breakout_5m,
            "reclaim_5m": reclaim_5m,
            "current_reclaim_failure": failed_reclaim,
        },
        "setup_1h": {"pass": True},
        "structure_15m": {
            "pass": accepted_15m,
            "accepted": accepted_15m,
        },
        "execution_5m": {
            "pass": execution_pass,
            "breakout": breakout_5m,
            "reclaim": reclaim_5m,
        },
        "support_resistance": {
            "fast_resistance_gate_pass": True,
            "fast_resistance_authority": {
                "state": "BREAKOUT_ACCEPTED",
                "gate_pass": True,
            },
            "nearest_support": {
                "accepted_retest": True,
                "state": "ACTIVE",
                "mitigated_at": None,
            },
        },
        "major_mover_precursor": {"trigger": trigger or {}},
    }


def _payload(*rows: dict) -> dict:
    return {
        "model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1",
        "schema_version": "1.5.0",
        "evaluated_at": "2026-10-08T00:00:01Z",
        "rows": list(rows),
    }


def _sonar(symbol: str, *, failed_breakout: bool = False) -> dict:
    return {
        "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
        "schema_version": "1.0.0",
        "evaluated_at": "2026-10-08T00:00:02Z",
        "rows": [
            {
                "symbol": symbol,
                "evaluated_at": "2026-10-08T00:00:02Z",
                "decay_flags": ["FAILED_BREAKOUT"] if failed_breakout else [],
            }
        ],
    }


def test_maps_existing_breakout_and_retest_without_recalculation():
    snap = build_structure_adapter_snapshot(
        fast_qualification=_payload(_fast_row()),
        unified_sonar=_sonar("AAAUSDT"),
    )
    row = snap["rows"]["AAAUSDT"]

    assert snap["model"] == MODEL
    assert row["trigger_type"] == "BREAKOUT_15M"
    assert row["breakout_detected"] is True
    assert row["breakout_close_accepted"] is True
    assert row["reclaim_detected"] is False
    assert row["retest_detected"] is True
    assert row["retest_held"] is True
    assert row["failed_breakout"] is False
    assert row["failed_reclaim"] is False
    assert row["trigger_accepted"] is True
    assert row["structure_context"]["structure_1h_pass"] is True
    assert row["structure_context"]["structure_15m_pass"] is True
    assert row["structure_context"]["execution_5m_pass"] is True


def test_failed_breakout_uses_explicit_sonar_decay_evidence():
    snap = build_structure_adapter_snapshot(
        fast_qualification=_payload(_fast_row()),
        unified_sonar=_sonar("AAAUSDT", failed_breakout=True),
    )
    row = snap["rows"]["AAAUSDT"]

    assert row["failed_breakout"] is True
    assert row["trigger_type"] == "FAILED_BREAKOUT"
    assert row["trigger_accepted"] is False
    assert (
        row["source_provenance"]["failed_breakout_source"]
        == "UNIFIED_SONAR_DECAY_FLAGS"
    )


def test_failed_reclaim_has_priority_and_blocks_acceptance():
    snap = build_structure_adapter_snapshot(
        fast_qualification=_payload(
            _fast_row(
                breakout_15m=False,
                reclaim_5m=True,
                failed_reclaim=True,
            )
        ),
        unified_sonar=_sonar("AAAUSDT"),
    )
    row = snap["rows"]["AAAUSDT"]

    assert row["reclaim_detected"] is True
    assert row["failed_reclaim"] is True
    assert row["trigger_type"] == "FAILED_RECLAIM"
    assert row["trigger_accepted"] is False


def test_trigger_price_not_fabricated_from_decision_price():
    snap = build_structure_adapter_snapshot(
        fast_qualification=_payload(_fast_row()),
        unified_sonar=_sonar("AAAUSDT"),
    )
    row = snap["rows"]["AAAUSDT"]

    assert row["trigger_price"] is None
    assert row["trigger_distance_pct"] is None
    assert (
        row["source_provenance"]["trigger_price_semantics"]
        == "EXPLICIT_UPSTREAM_TRIGGER_LEVEL_ONLY"
    )


def test_explicit_upstream_trigger_level_and_distance_preserved():
    snap = build_structure_adapter_snapshot(
        fast_qualification=_payload(
            _fast_row(trigger={"trigger_price": 10.2, "distance_pct": 2.0})
        ),
        unified_sonar=_sonar("AAAUSDT"),
    )
    row = snap["rows"]["AAAUSDT"]

    assert row["trigger_price"] == 10.2
    assert row["trigger_distance_pct"] == 2.0


def test_missing_sonar_keeps_failed_breakout_unknown():
    snap = build_structure_adapter_snapshot(
        fast_qualification=_payload(_fast_row()),
        unified_sonar=None,
    )
    row = snap["rows"]["AAAUSDT"]

    assert row["failed_breakout"] is None
    assert row["trigger_accepted"] is None
    assert row["source_provenance"]["failed_breakout_source"] == "UNAVAILABLE"


def test_lower_tf_breakout_is_not_accepted_when_1h_setup_fails():
    row = _fast_row()
    row["setup_1h"]["pass"] = False
    snap = build_structure_adapter_snapshot(
        fast_qualification=_payload(row),
        unified_sonar=_sonar("AAAUSDT"),
    )
    adapted = snap["rows"]["AAAUSDT"]

    assert adapted["breakout_detected"] is True
    assert adapted["breakout_close_accepted"] is True
    assert adapted["structure_context"]["structure_1h_pass"] is False
    assert adapted["trigger_accepted"] is False


def test_adapter_has_no_trading_authority():
    snap = build_structure_adapter_snapshot(
        fast_qualification=_payload(_fast_row()),
        unified_sonar=_sonar("AAAUSDT"),
    )
    row = snap["rows"]["AAAUSDT"]

    assert snap["decision_authority"] == "NONE"
    assert snap["execution_effect"] == "NONE"
    assert snap["ready_mutation"] is False
    assert snap["paper_mutation"] is False
    assert snap["telegram_mutation"] is False
    assert snap["be_mutation"] is False
    assert snap["live_order_change"] is False
    assert row["decision_authority"] == "NONE"
    assert row["execution_effect"] == "NONE"
