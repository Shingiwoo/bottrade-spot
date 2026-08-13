from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace


def load_script():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_paper_rearm_rc1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_paper_rearm_rc1_tested", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_live():
    def feed(**kwargs):
        return {
            "model": "OLD",
            "symbol": kwargs["symbol"],
            "generation_id": kwargs["generation_id"],
            "ready_at": kwargs["accepted_at"],
            "trigger_at": kwargs["accepted_at"],
            "status": "V4_SHADOW_READY",
            "canonical_ready": False,
            "control_v3335_first_discovered_at": "old",
            "control_v3335_first_ready_at": "old",
        }

    def atomic_json(path, payload):
        fake_live.written = (path, payload)

    return SimpleNamespace(
        MODEL="OLD",
        EXECUTION_EFFECT="NONE",
        DISCOVERY_SOURCE_POLICY="OLD",
        _generation_feed_record=feed,
        _format_alert=lambda event: "old",
        atomic_json=atomic_json,
    )


def test_patch_makes_v4_paper_ready_canonical_without_live_order():
    mod = load_script()
    live = fake_live()
    mod.patch_live_module(live)
    row = live._generation_feed_record(
        symbol="TUTUSDT",
        generation_id="GEN-2",
        plan_snapshot_id="PLAN-2",
        accepted_at="2026-08-13T04:00:00+00:00",
        evaluated={},
        decision={},
        observation={"first_discovered_at": "2026-08-13T03:00:00+00:00"},
    )
    assert row["status"] == "READY_SIGNAL"
    assert row["event_type"] == "READY_SIGNAL"
    assert row["canonical_ready"] is True
    assert row["paper_execution_eligible"] is True
    assert row["live_execution_eligible"] is False
    assert row["v4_paper_owner"] is True
    assert row["v3335_runtime_dependency"] is False
    assert row["strategy_version"] == "4.0.0-rc1-paper"
    assert row["signal_id"].startswith("V4R1-")
    assert not any(key.startswith("control_v3335_") for key in row)
    assert row["v4_first_discovered_at"] == "2026-08-13T03:00:00+00:00"


def test_patch_relabels_telegram_as_active_v4_paper_owner():
    mod = load_script()
    live = fake_live()
    mod.patch_live_module(live)
    text = live._format_alert({
        "state": "V4_SHADOW_READY",
        "symbol": "TUTUSDT",
        "generation_id": "GEN-2",
        "entry_reference": 0.1,
        "invalid_below": 0.09,
        "tp1": 0.105,
        "blockers": [],
    })
    assert "V4 RC1 PAPER READY" in text
    assert "paper signal owner aktif" in text
    assert "live order tetap diblokir" in text
    assert "v3.3.35 tetap production" not in text


def test_signal_id_is_stable_and_version_scoped():
    mod = load_script()
    a = mod.signal_id("TUTUSDT", "GEN-2", "2026-08-13T04:00:00+00:00")
    b = mod.signal_id("TUTUSDT", "GEN-2", "2026-08-13T04:00:00+00:00")
    c = mod.signal_id("TUTUSDT", "GEN-3", "2026-08-13T04:00:00+00:00")
    assert a == b
    assert a != c
    assert a.startswith("V4R1-")


def test_normalized_status_no_longer_claims_shadow_read_only_ownership(tmp_path):
    mod = load_script()
    live = fake_live()
    source = {
        "read_only": True,
        "execution_effect": "NONE",
        "tracker": "/home/coin_screener_v4_0_0_rc1/state/forward_high_mover_v4.json",
        "safety": {
            "canonical_ready_changed": False,
            "paper_executor_changed": False,
            "v3335_used_as_symbol_discovery_only": True,
        },
    }
    status = mod.normalize_status(live, source, tmp_path)
    assert "read_only" not in status
    assert status["execution_effect"] == "PAPER_ONLY"
    assert status["market_data_access"] == "PUBLIC_READ_ONLY"
    assert status["paper_state_writes"] is True
    assert status["paper_owner"] is True
    assert status["safety"]["v3335_runtime_dependency"] is False
    assert status["safety"]["v3335_used_as_symbol_discovery_only"] is False
    assert status["safety"]["v4_native_discovery_owned"] is True
    assert status["safety"]["v4_paper_canonical_ready_owner"] is True
    assert status["safety"]["v4_paper_ledger_owned"] is True
    assert status["safety"]["live_order_enabled"] is False
    assert "canonical_ready_changed" not in status["safety"]
    assert "paper_executor_changed" not in status["safety"]


def test_rc1_contract_is_paper_only():
    mod = load_script()
    assert mod.VERSION == "4.0.0-rc1-paper"
    assert mod.EXECUTION_EFFECT == "PAPER_ONLY"
    assert "v3335" not in str(mod.DEFAULT_RUNTIME_ROOT).lower()
