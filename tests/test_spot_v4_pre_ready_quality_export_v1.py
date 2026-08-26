from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4 import pre_ready_quality_export_v1 as export


def evaluated_fixture():
    return {
        "generation_number": 3,
        "entry_reference": 100.0,
        "local_chase_pct": 1.0,
        "local_chase_limit_pct": 2.5,
        "volume_accel": 1.4,
        "volume_accel_min": 1.05,
        "higher_low": {"price": 98.5},
        "structure_valid": True,
        "trigger_valid": True,
        "research_plan": {
            "invalid_below": 98.0,
            "tp1": 104.0,
        },
        "execution_support": {
            "selected": {
                "invalid_below": 98.0,
                "source": "HL_5M",
                "timeframe": "5m",
                "maturity_pass": True,
                "within_mode_risk_cap": True,
            }
        },
        "smc": {
            "ready_direction_gate": {
                "passed": True,
            },
            "structure_score": 0.8,
            "execution_readiness_score": 0.7,
        },

        # Retrospective fields must never leak.
        "ordered_tp1_replay": {
            "state": "TP1_FIRST",
        },
        "mfe_pct": 12.5,
        "mae_pct": -1.2,
    }


def acceptance_fixture():
    return {
        "accepted_at": "2026-08-26T08:00:00+00:00",
        "entry_reference": 100.0,
        "acceptance": {
            "ema13_hold_5m": 5,
            "ema13_hold_15m": 4,
            "opposing_volume_contracting": True,
        },
        "hold_5m": {
            "bars": 5,
        },
        "hold_15m": {
            "bars": 4,
        },
        "opposing_volume": {
            "contracting": True,
        },
    }


def current_fixture():
    return {
        "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
        "room_pct": 6.0,
        "room_minimum_pct": 4.0,
        "open_room_no_active_resistance": True,
    }


def test_pre_ready_record_has_q3_features_without_outcome():
    row = export.build_record(
        symbol="METUSDT",
        state="V4_ARMED",
        generation_id="GEN-1",
        trigger_at="2026-08-26T08:00:00+00:00",
        accepted_at="2026-08-26T08:00:00+00:00",
        rearm_state="V4_ARMED_SHADOW",
        blockers=["ROOM_REVALIDATION_REQUIRED"],
        owner_mode="INCREMENTAL_REPLAY",
        fallback_reason=None,
        evaluated=evaluated_fixture(),
        acceptance=acceptance_fixture(),
        rearm_current=current_fixture(),
    )

    assert row is not None

    q = row["quality_features"]

    assert q["generation_number"] == 3
    assert q["risk_pct"] == 2.0
    assert q["reward_pct"] == 4.0
    assert q["rr_tp1"] == 2.0

    assert q["ema13_hold_max"] == 5
    assert q["chase_utilization"] == 0.4

    assert round(
        q["volume_accel_ratio"],
        6,
    ) == round(
        1.4 / 1.05,
        6,
    )

    assert q["room_headroom_pct"] == 2.0

    encoded = json.dumps(
        row,
        sort_keys=True,
    )

    assert "ordered_tp1_replay" not in encoded
    assert "TP1_FIRST" not in encoded
    assert "mfe_pct" not in encoded
    assert "mae_pct" not in encoded

    assert row["outcome_used_for_selection"] is False
    assert row["outcome_payload_persisted"] is False

    assert row["market_fetch"] == "NO"
    assert row["indicator_recomputation"] == "NO"

    assert row["production_mutation"] is False
    assert row["ready_mutation"] == "NO"
    assert row["ranking_mutation"] == "NO"
    assert row["execution_effect"] == "NONE"
    assert row["telegram_effect"] == "NONE"


def test_ready_is_not_duplicated_into_pre_ready_export():
    row = export.build_record(
        symbol="METUSDT",
        state="V4_SHADOW_READY",
        generation_id="GEN-1",
        trigger_at="2026-08-26T08:00:00+00:00",
        accepted_at="2026-08-26T08:00:00+00:00",
        rearm_state="READY",
        blockers=[],
        owner_mode="INCREMENTAL_REPLAY",
        fallback_reason=None,
        evaluated=evaluated_fixture(),
        acceptance=acceptance_fixture(),
        rearm_current=current_fixture(),
    )

    assert row is None


def test_write_once_is_immutable(tmp_path: Path):
    first = export.build_record(
        symbol="REUSDT",
        state="V4_BLOCKED_CURRENT_GENERATION",
        generation_id="GEN-2",
        trigger_at="2026-08-26T08:05:00+00:00",
        accepted_at="2026-08-26T08:05:00+00:00",
        rearm_state="BLOCKED",
        blockers=["TRIGGER_CONFIRMATION_REQUIRED"],
        owner_mode="INCREMENTAL_REPLAY",
        fallback_reason=None,
        evaluated=evaluated_fixture(),
        acceptance=acceptance_fixture(),
        rearm_current=current_fixture(),
    )

    assert first is not None

    assert export.write_once(
        tmp_path,
        first,
    )

    changed = dict(first)

    changed["blockers"] = [
        "CHANGED_LATER"
    ]

    assert not export.write_once(
        tmp_path,
        changed,
    )

    path = (
        tmp_path
        / "records"
        / f"{first['candidate_key']}.json"
    )

    stored = json.loads(
        path.read_text(
            encoding="utf-8"
        )
    )

    assert stored["blockers"] == [
        "TRIGGER_CONFIRMATION_REQUIRED"
    ]


def test_owner_export_failure_is_non_authoritative():
    source = (
        Path(__file__).resolve().parents[1]
        / "screener_v33"
        / "spot_v4"
        / "incremental_generation_paper_owner_runtime_v1.py"
    ).read_text(
        encoding="utf-8"
    )

    assert (
        "ERROR_NON_BLOCKING"
        in source
    )

    assert (
        "QUALITY_EXPORT.write_once"
        in source
    )

    assert (
        "quality_export_errors"
        in source
    )

    block = source[
        source.index(
            "except Exception as export_exc:"
        ):
        source.index(
            'mode = str(payload.get("mode") or "UNKNOWN")'
        )
    ]

    assert "self.errors.append" not in block
    assert "_canonical_inline" not in block
