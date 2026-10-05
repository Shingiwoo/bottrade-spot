from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

import spot_v4_web.app as app_module
from spot_v4_web.focused_position_detail import build_focused_position_detail

ROOT = Path(__file__).resolve().parents[1]


def _packet(position_id: str, symbol: str) -> dict:
    now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return {
        "model": "SPOT_V4_FOCUSED_POSITION_EVIDENCE_V1",
        "schema_version": "1.0.0",
        "built_at": now,
        "focused_position_id": position_id,
        "symbol": symbol,
        "position_type": "ACTIVE_MANUAL_POSITION",
        "position_truth": {
            "truth_model": "SPOT_V4_FOCUSED_POSITION_TRUTH_V1",
            "position_type": "ACTIVE_MANUAL_POSITION",
            "current_price": 0.02416,
            "current_return_pct": 2.50318,
            "mfe_pct": 4.1,
            "mae_pct": -1.2,
            "peak_price": 0.02454,
            "peak_at": now,
            "trough_price": 0.02328,
            "profit_giveback_pp": 1.59682,
            "position_age": {"seconds": 7200, "hours": 2.0},
            "user_invalidation": 0.0228,
        },
        "market_price": {"status": "FRESH", "age_seconds": 1.2},
        "bs_context": {
            "opportunity": {"status": "FRESH", "age_seconds": 10},
            "market_context": {"status": "FRESH", "age_seconds": 12},
            "qualification": {"status": "FRESH", "age_seconds": 15},
        },
        "sonar": {
            "status": "FRESH",
            "age_seconds": 4,
            "data": {"sonar_state": "BUILDING", "sonar_pulse_count": 3, "motion_lane": "SECOND_LEG"},
        },
        "external_intelligence": {"status": "UNAVAILABLE", "age_seconds": None},
        "market_reference": {
            "status": "FRESH",
            "age_seconds": 12,
            "data": {
                "btc": {"stress_state": "MIXED", "ret_1h_pct": -0.3},
                "usdt_d": {"available": True, "transition_state": "NEUTRAL"},
            },
        },
        "source_summary": [],
        "data_quality": "DATA_COMPLETE",
        "state_shadow": {
            "model": "SPOT_V4_FOCUSED_POSITION_STATE_SHADOW_V1",
            "state": "SECOND_IGNITION_ACTIVE",
            "confidence": "MEDIUM",
            "reason_codes": ["STRUCTURE_ACCEPTED", "IMMEDIATE_FLOW_STRONG"],
            "features": {
                "structure_1h_shadow_proxy": {"state": "HEALTHY"},
                "pullback_15m_shadow_proxy": {"state": "RECLAIMED"},
                "immediate_flow_5m": {"state": "STRONG", "ret_3bar_pct": 0.8, "volume_ratio_recent3_vs_prior6": 1.4},
                "relative_strength": {
                    "state_15m": "STRONG",
                    "state_1h": "STRONG",
                    "coin_vs_btc_15m_pp": 1.2,
                    "delta_15m_pp": 0.3,
                    "stable_or_improving": True,
                },
                "internal_sonar": {
                    "current_state": "BUILDING",
                    "current_pulse_count": 3,
                    "prior_state": "NORMAL",
                    "prior_pulse_count": 1,
                    "supportive": True,
                    "reacceleration": True,
                    "major_mover_candidate": True,
                },
                "profit_protection": {"giveback_risk": False},
            },
        },
        "state_engine_shadow_only": True,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def test_fpi7_detail_projection_is_bounded_shadow_and_target_pct():
    position = {
        "focused_position_id": "FP-TEST-SAGA",
        "position_type": "ACTIVE_MANUAL_POSITION",
        "symbol": "SAGAUSDT",
        "actual_entry": 0.02357,
        "entry_at": "2026-10-05T08:15:00Z",
        "mode": "SCALP_HOLD",
        "quantity": None,
        "initial_invalidation": 0.0228,
        "targets": [0.0245, 0.026],
        "created_at": "2026-10-05T08:16:22Z",
        "updated_at": "2026-10-05T08:16:22Z",
    }
    packet = _packet(position["focused_position_id"], position["symbol"])
    detail = build_focused_position_detail(
        position=position,
        packet=packet,
        compact_shadow={
            "ui_state_shadow": "EXTEND",
            "intelligence_summary": "SECOND IGNITION · BUILDING",
        },
    )

    assert detail["model"] == "SPOT_V4_FOCUSED_POSITION_DETAIL_SHADOW_V1"
    assert detail["deep_evidence_loaded"] is True
    assert detail["deep_evidence_scope"] == "BOUNDED_DERIVED_DETAIL"
    assert detail["raw_candles_returned"] is False
    assert detail["browser_binance_connections"] == 0
    assert detail["shadow_only"] is True
    assert detail["automatic_promotion"] is False
    assert detail["decision_authority"] == "NONE_CANONICAL"
    assert detail["execution_effect"] == "NONE"
    assert detail["canonical_ready_mutation"] is False
    assert detail["paper_mutation"] is False
    assert detail["be_mutation"] is False
    assert detail["live_order_change"] is False

    assert detail["decision"]["ui_state_shadow"] == "EXTEND"
    assert detail["decision"]["internal_state"] == "SECOND_IGNITION_ACTIVE"
    assert detail["continuation"]["state"] == "ACTIVE"
    assert detail["continuation"]["second_ignition_state"] == "ACTIVE"
    assert detail["position_health"]["setup_1h"] == "HEALTHY"
    assert detail["position_health"]["pullback_15m"] == "RECLAIMED"
    assert detail["sonar"]["reacceleration"] is True
    assert detail["target_path"][0]["provenance"] == "ADVISORY_CHECKPOINT"
    assert detail["target_path"][0]["pct_from_actual_entry"] == pytest.approx((0.0245 / 0.02357 - 1) * 100)
    assert detail["protection_exit"]["rotation_authority"] == "SHADOW_ADVISORY_ONLY"


class _FakeAdapter:
    def __init__(self, *args, **kwargs):
        pass

    def build(self, position, **kwargs):
        return _packet(position["focused_position_id"], position["symbol"])


def test_fpi7_api_is_lazy_detail_and_does_not_mutate_registry(tmp_path, monkeypatch):
    focused_root = tmp_path / "focused"
    monkeypatch.setattr(app_module, "FOCUSED_POSITION_ROOT", focused_root)
    monkeypatch.setattr(app_module, "FocusedPositionEvidenceAdapter", _FakeAdapter)
    monkeypatch.setattr(
        app_module,
        "_focused_market_price_provider",
        lambda symbol: {
            "symbol": symbol,
            "price": 0.02416,
            "source": "TEST_PRICE",
            "observed_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        },
    )

    store = app_module._focused_position_store()
    position = store.add({
        "position_type": "ACTIVE_MANUAL_POSITION",
        "symbol": "SAGAUSDT",
        "actual_entry": 0.02357,
        "entry_at": "2026-10-05T08:15:00Z",
        "mode": "SCALP_HOLD",
        "initial_invalidation": 0.0228,
        "targets": [0.0245],
    })
    before_events = store.read_events(position["focused_position_id"])

    detail = app_module.focused_position_detail(position["focused_position_id"])
    assert detail["status"] == "FRESH"
    assert detail["deep_evidence_loaded"] is True
    assert detail["symbol"] == "SAGAUSDT"
    assert detail["decision"]["ui_state_shadow"] == "EXTEND"
    assert detail["canonical_ready_mutation"] is False
    assert detail["paper_mutation"] is False
    assert detail["canonical_telegram_signal_mutation"] is False
    assert detail["be_mutation"] is False
    assert detail["live_order_change"] is False

    after_events = store.read_events(position["focused_position_id"])
    assert after_events == before_events


def test_fpi7_ui_opens_lazy_detail_and_has_no_execution_action():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")

    assert 'id="focusedPositionDetailDialog"' in html
    assert 'id="focusedPositionDetailWorkspaceBtn"' in html
    assert 'id="focusedPositionDetailCopyBtn"' in html
    assert 'id="focusedPositionDetailEditBtn"' in html
    assert 'id="focusedPositionDetailStopBtn"' in html
    assert "No SELL · No CLOSE ORDER · No SEND TO BE" in html
    assert 'fetch("/api/v2/focused-positions/" + encodeURIComponent(id)' in js
    assert 'payload?.deep_evidence_loaded !== true' in js
    assert 'payload?.decision_authority !== "NONE_CANONICAL"' in js
    assert "openFocusedPositionDetailDialog(row)" in js
    assert ".focused-detail-sections" in css
    assert ".focused-position-row:focus-visible" in css
