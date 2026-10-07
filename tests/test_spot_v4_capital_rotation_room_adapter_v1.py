from __future__ import annotations

from screener_v33.spot_v4.capital_rotation_room_adapter_v1 import (
    MODEL,
    build_room_adapter_snapshot,
)


def _row(
    symbol: str = "AAAUSDT",
    *,
    room_pct: float | None = 8.0,
    timeframe: str = "4h",
    authority_state: str = "NO_ACTIVE_RESISTANCE",
    hard_block: bool = False,
    inside: bool = False,
    nearest: bool = True,
) -> dict:
    resistance = {
        "direction": "RESISTANCE",
        "timeframe": timeframe,
        "state": "ACTIVE",
        "bottom": 10.5,
        "top": 10.8,
        "base_price": 10.6,
        "zone_id": f"{timeframe}:RESISTANCE:PIVOT:1:10.6",
    } if nearest else None
    return {
        "symbol": symbol,
        "evaluated_at": "2026-10-08T00:00:00Z",
        "support_resistance": {
            "inside_active_resistance": inside,
            "nearest_resistance_room_pct": room_pct,
            "nearest_resistance": resistance,
            "fast_resistance_gate_pass": not hard_block,
            "fast_resistance_authority": {
                "state": authority_state,
                "gate_pass": not hard_block,
                "hard_block": hard_block,
            },
        },
        "target_feasibility": {
            "status": (
                "BLOCKED_MATURE_ACTIVE_RESISTANCE"
                if hard_block
                else "STRUCTURALLY_FEASIBLE"
            ),
            "target_edge_pct": 6.0,
            "tp1_floor_pct": 4.0,
            "structural_risk_pct": 3.0,
            "room_distance_hard_gate": False,
        },
    }


def _payload(*rows: dict) -> dict:
    return {
        "model": "SPOT_V4_SONAR_FAST_QUALIFICATION_V1",
        "schema_version": "1.5.0",
        "evaluated_at": "2026-10-08T00:00:01Z",
        "rows": list(rows),
    }


def test_maps_existing_room_and_4h_nearest_supply():
    out = build_room_adapter_snapshot(
        fast_qualification=_payload(_row()),
    )
    row = out["rows"]["AAAUSDT"]

    assert out["model"] == MODEL
    assert row["source_status"] == "AVAILABLE"
    assert row["room_pct"] == 8.0
    assert row["nearest_supply"]["timeframe"] == "4h"
    assert row["major_htf_supply"]["timeframe"] == "4h"
    assert row["resistance_authority_state"] == "NO_ACTIVE_RESISTANCE"
    assert row["hard_block"] is False
    assert row["move_consumed_pct"] is None
    assert (
        row["source_provenance"]["move_consumed_pct_owner"]
        == "CAPITAL_ROTATION_SECTOR_MAP_V1"
    )


def test_15m_supply_is_not_relabelled_as_major_htf_supply():
    out = build_room_adapter_snapshot(
        fast_qualification=_payload(_row(timeframe="15m")),
    )
    row = out["rows"]["AAAUSDT"]

    assert row["nearest_supply"]["timeframe"] == "15m"
    assert row["major_htf_supply"] is None


def test_open_room_without_nearest_supply_is_explicit():
    out = build_room_adapter_snapshot(
        fast_qualification=_payload(
            _row(
                room_pct=None,
                nearest=False,
                authority_state="NO_ACTIVE_RESISTANCE",
            )
        ),
    )
    row = out["rows"]["AAAUSDT"]

    assert row["room_pct"] is None
    assert row["nearest_supply"] is None
    assert row["open_room_no_active_resistance"] is True


def test_hard_block_resistance_is_preserved_not_inferred():
    out = build_room_adapter_snapshot(
        fast_qualification=_payload(
            _row(
                room_pct=0.0,
                authority_state="HARD_BLOCK_MATURE_RESISTANCE",
                hard_block=True,
                inside=True,
            )
        ),
    )
    row = out["rows"]["AAAUSDT"]

    assert row["hard_block"] is True
    assert row["inside_active_resistance"] is True
    assert row["target_feasibility_status"] == (
        "BLOCKED_MATURE_ACTIVE_RESISTANCE"
    )


def test_room_adapter_has_no_trading_authority():
    out = build_room_adapter_snapshot(
        fast_qualification=_payload(_row()),
    )
    row = out["rows"]["AAAUSDT"]

    assert out["decision_authority"] == "NONE"
    assert out["execution_effect"] == "NONE"
    assert row["decision_authority"] == "NONE"
    assert row["execution_effect"] == "NONE"
    assert row["ready_mutation"] is False
    assert row["live_order_change"] is False
