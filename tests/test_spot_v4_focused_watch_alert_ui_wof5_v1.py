from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import pytest

from spot_v4_web.focused_position_events import (
    WATCH_EVENT_LABELS,
    focused_live_alert_feed,
    record_material_events,
)
from spot_v4_web.focused_position_observer import project_shadow_packet

NOW = datetime(2026, 10, 6, 11, 0, tzinfo=timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _watch_row(state: str, *, when: datetime, data_quality: str | None = None) -> dict:
    return {
        "focused_position_id": "FP-WATCH-ONEUSDT-0001",
        "symbol": "ONEUSDT",
        "position_type": "WATCH_ONLY",
        "observed_at": _iso(when),
        "data_quality": data_quality or ("DATA_STALE" if state == "DATA_STALE" else "DATA_FRESH"),
        "internal_state": state,
        "ui_state_shadow": {
            "WATCHING": "WATCH",
            "SETUP_BUILDING": "BUILDING",
            "IGNITION_READY": "IGNITION READY",
            "IGNITION_ACTIVE": "IGNITION ACTIVE",
            "SETUP_DEGRADED": "DEGRADED",
            "DATA_STALE": "DATA STALE",
        }[state],
        "intelligence_summary": {
            "WATCHING": "WATCHING",
            "SETUP_BUILDING": "SETUP BUILDING",
            "IGNITION_READY": "IGNITION READY",
            "IGNITION_ACTIVE": "IGNITION ACTIVE",
            "SETUP_DEGRADED": "SETUP DEGRADED",
            "DATA_STALE": "WATCH DATA STALE",
        }[state],
        "confidence": "MEDIUM",
        "reason_codes": [f"WATCH_{state}"],
        "sonar_state": "BUILDING",
        "continuation": None,
        "current_return_pct": None,
        "mfe_pct": None,
        "mae_pct": None,
        "profit_giveback_pp": None,
        "shadow_only": True,
        "automatic_promotion": False,
        "recommendation": None,
        "user_visible_action": None,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _holder_row(state: str, *, when: datetime) -> dict:
    return {
        "focused_position_id": "FP-HOLDER-AAAUSDT-0001",
        "symbol": "AAAUSDT",
        "position_type": "ACTIVE_MANUAL_POSITION",
        "observed_at": _iso(when),
        "data_quality": "DATA_FRESH",
        "internal_state": state,
        "ui_state_shadow": "HOLD",
        "intelligence_summary": "HEALTHY",
        "confidence": "MEDIUM",
        "reason_codes": ["HOLDER_OK"],
        "current_return_pct": 2.0,
        "mfe_pct": 4.0,
        "mae_pct": -1.0,
        "profit_giveback_pp": 1.0,
        "shadow_only": True,
        "automatic_promotion": False,
        "recommendation": None,
        "user_visible_action": None,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _snapshot(row: dict, *, when: datetime) -> dict:
    return {
        "model": "SPOT_V4_FOCUSED_POSITION_COMPACT_INTELLIGENCE_SHADOW_V1",
        "schema_version": "1.3.0",
        "status": "FRESH",
        "observed_at": _iso(when),
        "rows": [row],
        "shadow_only": True,
        "automatic_promotion": False,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "browser_binance_connections": 0,
        "new_market_collector": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload), encoding="utf-8")


@pytest.mark.parametrize(
    ("state", "event_type", "label"),
    [
        ("IGNITION_READY", "FOCUSED_WATCH_IGNITION_READY", "IGNITION READY"),
        ("IGNITION_ACTIVE", "FOCUSED_WATCH_IGNITION_ACTIVE", "IGNITION ACTIVE"),
        ("SETUP_DEGRADED", "FOCUSED_WATCH_SETUP_DEGRADED", "SETUP DEGRADED"),
        ("DATA_STALE", "FOCUSED_WATCH_DATA_STALE", "WATCH DATA STALE"),
    ],
)
def test_watch_only_material_transitions_use_watch_taxonomy(
    tmp_path: Path,
    state: str,
    event_type: str,
    label: str,
) -> None:
    event_path = tmp_path / "events.json"
    record_material_events(
        event_path,
        _snapshot(_watch_row("WATCHING", when=NOW), when=NOW),
        now=NOW,
    )
    later = NOW + timedelta(minutes=1)
    out = record_material_events(
        event_path,
        _snapshot(_watch_row(state, when=later), when=later),
        now=later,
    )

    assert out["new_event_count"] == 1
    row = out["rows"][0]
    assert row["event_type"] == event_type
    assert row["event_label"] == label
    assert row["position_type"] == "WATCH_ONLY"
    assert row["current_return_pct"] is None
    assert row["mfe_pct"] is None
    assert row["mae_pct"] is None
    assert row["profit_giveback_pp"] is None
    assert not row["event_type"].startswith("FOCUSED_EXIT")
    assert row["event_type"] != "FOCUSED_DATA_STALE"


def test_setup_building_is_not_material_live_alert(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    record_material_events(
        event_path,
        _snapshot(_watch_row("WATCHING", when=NOW), when=NOW),
        now=NOW,
    )
    later = NOW + timedelta(minutes=1)
    out = record_material_events(
        event_path,
        _snapshot(_watch_row("SETUP_BUILDING", when=later), when=later),
        now=later,
    )
    assert out["new_event_count"] == 0
    assert out["rows"] == []


def test_watch_data_quality_stale_without_wof3_data_stale_state_does_not_alert(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    record_material_events(
        event_path,
        _snapshot(_watch_row("WATCHING", when=NOW), when=NOW),
        now=NOW,
    )
    later = NOW + timedelta(minutes=1)
    out = record_material_events(
        event_path,
        _snapshot(
            _watch_row("WATCHING", when=later, data_quality="DATA_STALE"),
            when=later,
        ),
        now=later,
    )
    assert out["new_event_count"] == 0
    assert out["rows"] == []


def test_stale_compact_transport_does_not_synthesize_false_watch_data_stale_event(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    compact_path = tmp_path / "compact.json"
    old = NOW - timedelta(minutes=5)
    baseline = _snapshot(_watch_row("WATCHING", when=old), when=old)
    record_material_events(event_path, baseline, now=old)
    _write(compact_path, baseline)

    feed = focused_live_alert_feed(
        event_path=event_path,
        compact_snapshot_path=compact_path,
        limit=20,
        now=NOW,
    )
    assert feed["status"] == "STALE"
    assert feed["snapshot_status"] == "STALE"
    assert feed["rows"] == []
    assert feed["event_count"] == 0
    assert set(feed["watch_material_event_types"]) == set(WATCH_EVENT_LABELS)


def test_stale_compact_transport_preserves_existing_holder_synthetic_stale_behavior(tmp_path: Path) -> None:
    event_path = tmp_path / "events.json"
    compact_path = tmp_path / "compact.json"
    old = NOW - timedelta(minutes=5)
    baseline = _snapshot(_holder_row("HOLD_HEALTHY", when=old), when=old)
    record_material_events(event_path, baseline, now=old)
    _write(compact_path, baseline)

    feed = focused_live_alert_feed(
        event_path=event_path,
        compact_snapshot_path=compact_path,
        limit=20,
        now=NOW,
    )
    assert len(feed["rows"]) == 1
    assert feed["rows"][0]["event_type"] == "FOCUSED_DATA_STALE"
    assert feed["rows"][0]["position_type"] == "ACTIVE_MANUAL_POSITION"
    assert feed["rows"][0]["synthetic_stale_projection"] is True


@pytest.mark.parametrize(
    ("state", "ui_state", "summary"),
    [
        ("WATCHING", "WATCH", "WATCHING"),
        ("SETUP_BUILDING", "BUILDING", "SETUP BUILDING"),
        ("IGNITION_READY", "IGNITION READY", "IGNITION READY"),
        ("IGNITION_ACTIVE", "IGNITION ACTIVE", "IGNITION ACTIVE"),
        ("SETUP_DEGRADED", "DEGRADED", "SETUP DEGRADED"),
        ("DATA_STALE", "DATA STALE", "WATCH DATA STALE"),
    ],
)
def test_compact_watch_projection_uses_watch_state_semantics(
    state: str,
    ui_state: str,
    summary: str,
) -> None:
    packet = {
        "focused_position_id": "FP-WATCH-ONEUSDT-0001",
        "symbol": "ONEUSDT",
        "position_type": "WATCH_ONLY",
        "built_at": _iso(NOW),
        "data_quality": "DATA_FRESH",
        "position_truth": {
            "current_return_pct": None,
            "mfe_pct": None,
            "mae_pct": None,
            "profit_giveback_pp": None,
        },
        "watch_evidence": {
            "data_quality": "DATA_FRESH",
            "market_price": {
                "status": "FRESH",
                "source_id": "BS_MARKET_STREAM",
                "observed_at": _iso(NOW),
                "price": 0.00142,
            },
        },
        "state_shadow": {
            "state": state,
            "confidence": "MEDIUM",
            "reason_codes": [f"WATCH_{state}"],
            "features": {},
        },
    }
    row = project_shadow_packet(packet)
    assert row["ui_state_shadow"] == ui_state
    assert row["intelligence_summary"] == summary
    assert row["current_price"] == pytest.approx(0.00142)
    assert row["current_return_pct"] is None


def test_frontend_distinguishes_watch_observer_stale_from_watch_data_stale() -> None:
    root = Path(__file__).resolve().parents[1]
    js = (root / "spot_v4_web" / "static" / "app.js").read_text(encoding="utf-8")

    assert '"WATCH ONLY · OBSERVER STALE"' in js
    assert '"WATCH DATA STALE"' not in js  # server summary comes from WOF-3 observer
    assert '" · Now " + fmtPrice(row.current_price)' in js
    assert 'liveAlertDetailItem("Position Type", row.position_type)' in js
