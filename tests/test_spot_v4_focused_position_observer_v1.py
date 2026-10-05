from __future__ import annotations

from datetime import datetime, timezone
import json

from spot_v4_web.focused_position_observer import (
    MODEL,
    observe_once,
    project_shadow_packet,
    read_compact_snapshot,
)
from spot_v4_web.focused_position_store import FocusedPositionStore


def _packet(state: str) -> dict:
    return {
        "focused_position_id": "FP-TEST-SAGA",
        "symbol": "SAGAUSDT",
        "position_type": "ACTIVE_MANUAL_POSITION",
        "built_at": "2026-10-05T11:00:00Z",
        "data_quality": "DATA_FRESH",
        "position_truth": {
            "current_return_pct": 3.2,
            "mfe_pct": 4.1,
            "mae_pct": -0.8,
            "profit_giveback_pp": 0.9,
        },
        "state_shadow": {
            "state": state,
            "confidence": "MEDIUM",
            "reason_codes": ["TEST"],
            "features": {
                "pullback_15m_shadow_proxy": {"state": "HEALTHY"},
                "immediate_flow_5m": {"state": "STRONG"},
                "internal_sonar": {
                    "available": True,
                    "current_state": "BUILDING",
                    "supportive": True,
                    "reacceleration": state == "SECOND_IGNITION_ACTIVE",
                },
            },
        },
    }


def test_shadow_state_ui_mapping_is_advisory_only():
    expected = {
        "HOLD_HEALTHY": "HOLD",
        "CONTINUATION_READY": "HOLD",
        "CONTINUATION_ACTIVE": "HOLD",
        "SECOND_IGNITION_READY": "WATCH",
        "SECOND_IGNITION_ACTIVE": "EXTEND",
        "HOLD_STALLED": "WATCH",
        "PROFIT_PROTECTION": "PROTECT",
        "HOLD_DEGRADED": "EXIT WARN",
        "EXIT_WARNING": "EXIT WARN",
        "INVALID": "EXIT",
        "DATA_STALE": "WATCH",
    }
    for internal, ui in expected.items():
        row = project_shadow_packet(_packet(internal))
        assert row["internal_state"] == internal
        assert row["ui_state_shadow"] == ui
        assert row["shadow_only"] is True
        assert row["automatic_promotion"] is False
        assert row["recommendation"] is None
        assert row["user_visible_action"] is None
        assert row["decision_authority"] == "NONE_CANONICAL"
        assert row["execution_effect"] == "NONE"
        assert row["ready_mutation"] is False
        assert row["paper_mutation"] is False
        assert row["be_mutation"] is False
        assert row["live_order_change"] is False


class FakeAdapter:
    def __init__(self):
        self.recorded = []

    def build(self, position, **kwargs):
        packet = _packet("CONTINUATION_ACTIVE")
        packet["focused_position_id"] = position["focused_position_id"]
        packet["symbol"] = position["symbol"]
        packet["built_at"] = kwargs["now"].isoformat().replace("+00:00", "Z")
        return packet

    def record_current_fuel(self, packet):
        self.recorded.append(packet["focused_position_id"])


def test_observe_once_writes_bounded_compact_shadow_snapshot(tmp_path):
    store = FocusedPositionStore(tmp_path / "registry")
    position = store.add(
        {
            "position_type": "ACTIVE_MANUAL_POSITION",
            "symbol": "SAGAUSDT",
            "actual_entry": 0.02357,
            "entry_at": "2026-10-05T08:15:00Z",
            "mode": "SCALP",
        }
    )
    adapter = FakeAdapter()
    output = tmp_path / "intelligence_latest.json"
    now = datetime(2026, 10, 5, 11, 0, tzinfo=timezone.utc)

    payload = observe_once(
        store=store,
        adapter=adapter,
        output_path=output,
        market_price_provider=lambda symbol: {
            "symbol": symbol,
            "price": 0.02416,
            "source": "TEST",
            "observed_at": "2026-10-05T11:00:00Z",
        },
        now=now,
    )

    assert payload["model"] == MODEL
    assert payload["status"] == "FRESH"
    assert payload["active_count"] == 1
    assert payload["cadence_target_seconds"] == 60
    assert payload["new_market_collector"] is False
    assert payload["shadow_only"] is True
    assert payload["automatic_promotion"] is False
    assert adapter.recorded == [position["focused_position_id"]]

    persisted = json.loads(output.read_text())
    assert persisted["rows"][0]["ui_state_shadow"] == "HOLD"
    assert persisted["rows"][0]["intelligence_summary"].startswith("CONTINUATION")

    readback = read_compact_snapshot(output, now=now)
    assert readback is not None
    assert readback["snapshot_fresh"] is True
    assert readback["age_seconds"] == 0.0
