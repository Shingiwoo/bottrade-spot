from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

from spot_v4_web.focused_position_observer import observe_once
from spot_v4_web.focused_position_store import FocusedPositionStore

NOW = datetime(2026, 10, 6, 10, 30, tzinfo=timezone.utc)


class FailingAdapter:
    def build(self, position, **kwargs):
        raise ValueError("EVIDENCE_FAIL_FOR_TEST")

    def record_current_fuel(self, packet):
        raise AssertionError("must not record failed packet")


class MinimalAdapter:
    def __init__(self):
        self.recorded = []

    def build(self, position, **kwargs):
        return {
            "focused_position_id": position["focused_position_id"],
            "symbol": position["symbol"],
            "position_type": position["position_type"],
            "built_at": kwargs["now"].isoformat().replace("+00:00", "Z"),
            "data_quality": "DATA_PARTIAL",
            "position_truth": {
                "current_return_pct": None,
                "mfe_pct": None,
                "mae_pct": None,
                "profit_giveback_pp": None,
            },
            "state_shadow": {
                "state": "WATCHING",
                "confidence": "LOW",
                "reason_codes": [],
                "features": {},
            },
            "watch_evidence": {},
        }

    def record_current_fuel(self, packet):
        self.recorded.append(packet["focused_position_id"])


def _price(symbol: str):
    return {
        "symbol": symbol,
        "price": 1.0,
        "source": "TEST",
        "observed_at": NOW.isoformat().replace("+00:00", "Z"),
    }


def test_registry_driven_demand_is_written_before_evidence_and_survives_adapter_failure(tmp_path: Path):
    store = FocusedPositionStore(tmp_path / "registry")
    watch = store.add({"position_type": "WATCH_ONLY", "symbol": "ONEUSDT"})
    holder = store.add(
        {
            "position_type": "ACTIVE_MANUAL_POSITION",
            "symbol": "DYMUSDT",
            "actual_entry": 0.02057,
            "entry_at": "2026-10-06T09:00:00Z",
            "mode": "HOLD",
        }
    )
    demand = tmp_path / "mi_demand_latest.json"
    snapshot = tmp_path / "intelligence_latest.json"

    payload = observe_once(
        store=store,
        adapter=FailingAdapter(),
        output_path=snapshot,
        market_price_provider=_price,
        demand_output_path=demand,
        now=NOW,
    )

    saved = json.loads(demand.read_text(encoding="utf-8"))
    assert saved["model"] == "SPOT_V4_FOCUSED_POSITION_DEMAND_V1"
    assert saved["symbols"] == ["ONEUSDT", "DYMUSDT"]
    assert {row["focused_position_id"] for row in saved["rows"]} == {
        watch["focused_position_id"],
        holder["focused_position_id"],
    }
    assert all(row["source_name"] == "SPOT_FOCUSED_POSITIONS" for row in saved["rows"])
    assert all(row["priority_class"] == "CURRENT_MONITORED" for row in saved["rows"])
    assert all(row["priority_hint"] == 20 for row in saved["rows"])
    assert payload["error_count"] == 2
    assert payload["focused_demand_continuity"]["status"] == "FRESH"
    assert payload["focused_demand_continuity"]["symbol_count"] == 2
    assert payload["focused_demand_continuity"]["independent_of_discovery_ranking"] is True


def test_demand_refresh_uses_current_cycle_timestamp_and_drops_stopped_symbol(tmp_path: Path):
    store = FocusedPositionStore(tmp_path / "registry")
    watch = store.add({"position_type": "WATCH_ONLY", "symbol": "ONEUSDT"})
    demand = tmp_path / "mi_demand_latest.json"
    output = tmp_path / "intelligence_latest.json"

    first = observe_once(
        store=store,
        adapter=MinimalAdapter(),
        output_path=output,
        market_price_provider=_price,
        demand_output_path=demand,
        now=NOW,
    )
    first_saved = json.loads(demand.read_text(encoding="utf-8"))
    assert first_saved["observed_at"] == "2026-10-06T10:30:00Z"
    assert first_saved["symbols"] == ["ONEUSDT"]
    assert first["focused_demand_continuity"]["status"] == "FRESH"

    store.stop_monitoring(watch["focused_position_id"])
    later = datetime(2026, 10, 6, 10, 31, tzinfo=timezone.utc)
    second = observe_once(
        store=store,
        adapter=MinimalAdapter(),
        output_path=output,
        market_price_provider=_price,
        demand_output_path=demand,
        now=later,
    )
    second_saved = json.loads(demand.read_text(encoding="utf-8"))
    assert second_saved["observed_at"] == "2026-10-06T10:31:00Z"
    assert second_saved["symbols"] == []
    assert second["focused_demand_continuity"]["symbol_count"] == 0
