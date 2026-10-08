from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from starlette.requests import Request
from starlette.responses import JSONResponse

import spot_v4_web.app as app_module
from spot_v4_web.focused_position_store import FocusedPositionStore


def _req(origin: str = "https://testserver") -> Request:
    return Request({
        "type": "http", "http_version": "1.1", "method": "POST",
        "scheme": "https", "path": "/api/v2/custom-signal/focused-link",
        "headers": [(b"host", b"testserver"), (b"origin", origin.encode())],
    })


def test_api_manual_link_and_watch_only_gate_do_not_mutate_positions():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        alert_root = root / "signals-root"
        (alert_root / "signals").mkdir(parents=True)
        focused_root = root / "focused"
        store = FocusedPositionStore(focused_root)
        holder = store.add({
            "position_type": "ACTIVE_MANUAL_POSITION",
            "symbol": "NOMUSDT",
            "actual_entry": 0.002347,
            "entry_at": "2026-10-08T12:10:00+07:00",
            "quantity": 100,
            "mode": "SCALP_HOLD",
            "initial_invalidation": 0.00225,
            "targets": [0.002441, 0.002535],
        })
        watch = store.add({"position_type": "WATCH_ONLY", "symbol": "BTCUSDT"})
        triggered = datetime(2026, 10, 8, 5, 8, tzinfo=timezone.utc)
        signal_id = "manual-nom-alert-v1"
        signal = {
            "custom_signal_id": signal_id,
            "symbol": "NOMUSDT",
            "state": "OPEN",
            "triggered_at": triggered.isoformat(),
            "trigger_count": 1,
            "alert_type": "CUSTOM_PLAN",
            "entry_filled_at": triggered.isoformat(),
            "fill_price": 0.002320,
            "execution_effect": "NONE",
            "be_mutation": False,
            "custom_plan": {
                "schema": "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1",
                "symbol": "NOMUSDT",
                "execution_effect": "NONE",
                "canonical_ready": False,
                "entry": {"type": "ZONE", "low": 0.00229, "high": 0.002325},
            },
            "macro_context_at_trigger": {
                "status": "AVAILABLE",
                "btc_path_state": "PULLBACK_NEAR_REBASE",
                "event_risk": "HIGH",
                "macro_context_as_of": (triggered - timedelta(seconds=30)).isoformat(),
            },
        }
        (alert_root / "signals" / (signal_id + ".json")).write_text(json.dumps(signal), encoding="utf-8")
        with patch.object(app_module, "CUSTOM_SIGNAL_ROOT", alert_root), patch.object(
            app_module, "FOCUSED_POSITION_ROOT", focused_root
        ), patch.object(app_module, "FOCUSED_INTELLIGENCE_SNAPSHOT", root / "missing.json"):
            review = app_module.custom_signal_post_alert_revalidation(signal_id)
            assert review["status"] == "DATA_STALE"
            assert review["entry_authorized"] is False
            assert review["coin_revalidation"] == "REQUIRED_NOT_COMPUTED"
            assert review["historical_btc"]["btc_gate_at_trigger"] == "WAIT_BTC"
            assert review["execution_effect"] == "NONE"
            assert review["be_mutation"] is False
            fresh_btc = {
                "snapshot_fresh": True,
                "rows": [{
                    "symbol": "BTCUSDT", "position_type": "WATCH_ONLY",
                    "execution_effect": "NONE", "current_price": 83510,
                    "price_status": "FRESH", "data_quality": "FRESH",
                    "observed_at": "2026-10-08T09:00:00Z",
                    "internal_state": "WATCHING",
                }],
            }
            with patch.object(app_module, "read_compact_snapshot", return_value=fresh_btc):
                updated = app_module.custom_signal_post_alert_revalidation(signal_id)
            assert updated["status"] == "COIN_REVALIDATION_REQUIRED"
            assert updated["historical_risk_retained"] is True
            assert updated["entry_authorized"] is False
            missing = app_module.custom_signal_post_alert_revalidation("not-present")
            assert isinstance(missing, JSONResponse)
            assert missing.status_code == 400

            preview = app_module.custom_signal_focused_candidates(holder["focused_position_id"])
            assert preview["status"] == "REVIEW_REQUIRED"
            assert preview["rows"][0]["btc_gate_at_trigger"] == "WAIT_BTC"
            assert preview["btc_watch_current"]["status"] == "DATA_STALE"
            assert preview["execution_effect"] == "NONE"

            bad = asyncio.run(app_module.custom_signal_focused_link(
                _req("https://bad.origin"),
                {"focused_position_id": holder["focused_position_id"],
                 "custom_alert_id": signal_id, "confirmed_manual_entry": True},
            ))
            assert isinstance(bad, JSONResponse)
            assert bad.status_code == 403

            watch_attempt = asyncio.run(app_module.custom_signal_focused_link(
                _req(), {
                    "focused_position_id": watch["focused_position_id"],
                    "custom_alert_id": signal_id,
                    "confirmed_manual_entry": True,
                },
            ))
            assert isinstance(watch_attempt, JSONResponse)
            assert watch_attempt.status_code == 400

            payload = {
                "focused_position_id": holder["focused_position_id"],
                "custom_alert_id": signal_id, "confirmed_manual_entry": True,
            }
            linked = asyncio.run(app_module.custom_signal_focused_link(_req(), payload))
            assert linked["status"] == "LINKED"
            assert linked["created_new_position"] is False
            assert linked["be_mutation"] is False
            assert linked["execution_effect"] == "NONE"
            assert linked["link"]["actual_entry_from_focused_registry"] == 0.002347
            assert linked["link"]["broker_fill_verified"] is False
            again = asyncio.run(app_module.custom_signal_focused_link(_req(), payload))
            assert again["status"] == "ALREADY_LINKED"
            assert store.get(holder["focused_position_id"]) == holder
            assert store.get(watch["focused_position_id"]) == watch

            list_response = app_module.focused_positions_compact()
            rows = {x["symbol"]: x for x in list_response["rows"]}
            assert rows["NOMUSDT"]["manual_custom_signal_link"]["custom_alert_id"] == signal_id
            assert rows["BTCUSDT"].get("manual_custom_signal_link") is None
            assert rows["BTCUSDT"]["position_type"] == "WATCH_ONLY"
