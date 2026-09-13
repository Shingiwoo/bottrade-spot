from __future__ import annotations

import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
import sys

import pytest

from screener_v33.spot_v4 import generation_rearm_v2 as rearm
from screener_v33.spot_v4 import incremental_generation_paper_owner_runtime_v1 as runtime


ROOT = Path(__file__).resolve().parents[1]
WRAPPER_PATH = ROOT / "scripts" / "spot_v4_paper_rearm_rc1_1_canary_v1.py"


def load_wrapper():
    name = "spot_v4_paper_rearm_rc1_1_canary_v1_test_dep"
    spec = importlib.util.spec_from_file_location(name, WRAPPER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_runtime_status_is_source_only_bounded_and_policy_neutral():
    status = runtime.status_payload()
    assert status["model"] == runtime.MODEL
    assert status["production_installed"] is False
    assert status["live_owner"] is False
    assert status["default_enabled"] is False
    assert status["default_max_canary_symbols"] == 3
    assert status["non_canary_owner"] == "UNTOUCHED_INLINE_CANONICAL_OWNER"
    assert status["interceptor_exception_fallback"] == "UNTOUCHED_INLINE_CANONICAL_OWNER"
    assert status["checkpoint_write_failure_fallback"] == "UNTOUCHED_INLINE_CANONICAL_OWNER"
    for key in (
        "strategy_qualification_changed",
        "risk_policy_changed",
        "room_policy_changed",
        "smc_policy_changed",
        "anti_chase_policy_changed",
        "freshness_policy_changed",
        "scheduler_policy_changed",
        "fair_policy_changed",
        "max_symbols_changed",
        "telegram_policy_changed",
        "live_order_changed",
    ):
        assert status[key] is False


def test_environment_selection_is_default_off_and_requires_explicit_allowlist(monkeypatch):
    monkeypatch.delenv("SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED", raising=False)
    monkeypatch.delenv("SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS", raising=False)
    enabled, selection = runtime.selection_from_environment()
    assert enabled is False
    assert selection.enabled_symbols == ()

    monkeypatch.setenv("SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED", "1")
    with pytest.raises(RuntimeError, match="CANARY_ENABLED_REQUIRES_EXPLICIT_SYMBOL_ALLOWLIST"):
        runtime.selection_from_environment()

    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS",
        "bomeusdt,ONGUSDT,peopleusdt",
    )
    enabled, selection = runtime.selection_from_environment()
    assert enabled is True
    assert selection.enabled_symbols == ("BOMEUSDT", "ONGUSDT", "PEOPLEUSDT")

    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS",
        "AUSDT,BUSDT,CUSDT,DUSDT",
    )
    with pytest.raises(ValueError, match="CANARY_ALLOWLIST_EXCEEDS_LIMIT"):
        runtime.selection_from_environment()


def test_projection_spec_preserves_ready_projection():
    result = {
        "latest_stage": {
            "symbol": "BOMEUSDT",
            "state": "V4_SHADOW_READY",
            "generation_id": "G1",
            "trigger_at": "2026-08-21T12:00:00+00:00",
            "blockers": [],
        },
        "latest_feed": {
            "symbol": "BOMEUSDT",
            "generation_id": "G1",
            "entry_reference": 1.0,
            "invalid_below": 0.9,
            "tp1": 1.04,
        },
        "prior_after": {
            "generation_id": "G1",
            "state": "V4_READY_CANDIDATE_SHADOW",
            "blockers": [],
        },
        "strategy_ready": True,
        "qualified": True,
        "rearm_state": "V4_READY_CANDIDATE_SHADOW",
        "accepted_at": "2026-08-21T12:00:00+00:00",
        "generation_id": "G1",
        "plan_snapshot_id": "P1",
    }
    spec = runtime.projection_spec(result)
    assert spec.kind == "V4_SHADOW_READY"
    assert spec.generation_id == "G1"
    assert spec.qualified is True
    assert spec.strategy_ready is True
    assert spec.plan_snapshot_id == "P1"
    assert spec.latest_feed is not None
    assert spec.latest_feed["tp1"] == 1.04


def test_projection_spec_supports_watch_and_rejects_unknown_state():
    watch = runtime.projection_spec(
        {
            "latest_stage": {
                "state": "V4_WATCH",
                "generation_id": "RAW1",
                "trigger_at": "2026-08-21T11:00:00+00:00",
                "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
            },
            "latest_feed": None,
            "prior_after": {
                "state": "WAIT_ACCEPTANCE",
                "blockers": ["PERSISTENT_ACCEPTANCE_NOT_FOUND"],
            },
            "strategy_ready": False,
            "qualified": False,
            "rearm_state": "WAIT_ACCEPTANCE",
            "accepted_at": None,
            "generation_id": "RAW1",
            "plan_snapshot_id": None,
        }
    )
    assert watch.kind == "V4_WATCH"
    assert watch.generation_id == "RAW1"
    assert watch.accepted_at is None

    with pytest.raises(RuntimeError, match="CANARY_PROJECTION_STATE_UNSUPPORTED"):
        runtime.projection_spec(
            {
                "latest_stage": {"state": "V4_UNKNOWN", "generation_id": "X"},
                "prior_after": {},
            }
        )


def test_wrapper_default_off_preserves_rc11_patch(monkeypatch):
    wrapper = load_wrapper()
    monkeypatch.delenv("SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED", raising=False)
    monkeypatch.delenv("SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS", raising=False)
    calls = []
    monkeypatch.setattr(wrapper, "_ORIGINAL_PATCH", lambda live: calls.append(("rc11", live)))
    monkeypatch.setattr(wrapper.OWNER_RUNTIME, "install", lambda *args, **kwargs: calls.append(("runtime", args, kwargs)))
    fake_live = SimpleNamespace()
    wrapper.patch_live_module(fake_live)
    assert calls == [("rc11", fake_live)]


def test_wrapper_enabled_suppresses_phase_c_install_and_installs_runtime(monkeypatch):
    wrapper = load_wrapper()
    monkeypatch.setenv("SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED", "1")
    monkeypatch.setenv("SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS", "BOMEUSDT,ONGUSDT")
    calls = []

    def original_patch(live):
        calls.append("rc11")
        wrapper.RC11.INCREMENTAL_SHADOW.install(live)

    original_shadow = wrapper.RC11.INCREMENTAL_SHADOW.install
    monkeypatch.setattr(wrapper, "_ORIGINAL_PATCH", original_patch)
    monkeypatch.setattr(
        wrapper.OWNER_RUNTIME,
        "install",
        lambda live, *, selection: calls.append(("runtime", selection.enabled_symbols)),
    )
    fake_live = SimpleNamespace()
    wrapper.patch_live_module(fake_live)
    assert calls == ["rc11", ("runtime", ("BOMEUSDT", "ONGUSDT"))]
    assert wrapper.RC11.INCREMENTAL_SHADOW.install is original_shadow


def test_d4c_sources_do_not_change_output_policy_or_live_order_contract():
    runtime_source = (
        ROOT / "screener_v33" / "spot_v4" / "incremental_generation_paper_owner_runtime_v1.py"
    ).read_text(encoding="utf-8")
    wrapper_source = WRAPPER_PATH.read_text(encoding="utf-8")
    combined = runtime_source + "\n" + wrapper_source

    assert "DEFAULT_MAX_CANARY_SYMBOLS = 3" in runtime_source
    assert '"UNTOUCHED_INLINE_CANONICAL_OWNER"' in runtime_source
    assert "CANARY_ENABLED_REQUIRES_EXPLICIT_SYMBOL_ALLOWLIST" in runtime_source
    assert "PRODUCTION_INSTALLED = False" in runtime_source
    assert "LIVE_OWNER = False" in runtime_source
    assert "DEFAULT_ENABLED = False" in runtime_source
    assert "incremental_generation_paper_owner_runtime_v1 as OWNER_RUNTIME" in wrapper_source

    for forbidden in (
        "create_order(",
        "place_order(",
        "DEFAULT_MAX_SYMBOLS =",
        "DEFAULT_MAX_CANDIDATE_AGE_MINUTES =",
        "DEFAULT_ACCEPTANCE_WINDOW_MINUTES =",
    ):
        assert forbidden not in combined


def test_lsk_post_terminal_fresh_generation_can_use_mtf_bridge_without_reusing_old_stop():
    """Golden regression: terminal G1 must not poison a causally fresh LSK generation."""
    terminal_at = datetime(2026, 9, 10, 9, 24, tzinfo=UTC)
    candidate_at = terminal_at + timedelta(hours=3)
    accepted_at = candidate_at + timedelta(minutes=10)
    candidate = {
        "symbol": "LSKUSDT",
        "setup_id": "LSK-POST-TERMINAL-G2",
        "candidate_at": candidate_at.isoformat(),
        "stage": "W3_ENTRY_CANDIDATE",
        "phase": "ENTRY_CANDIDATE",
    }
    entry = 0.1248
    invalid = 0.123552  # fresh 1% structural stop; not G1's 0.1085548
    evaluated = {
        "symbol": "LSKUSDT",
        "trigger_at": accepted_at.isoformat(),
        "trigger_valid": False,
        "strategy_ready_executable_shadow": False,
        "entry_reference": entry,
        "execution_support": {
            "selected": {
                "invalid_below": invalid,
                "within_mode_risk_cap": True,
                "source": "FRESH_15M_HIGHER_LOW",
            }
        },
        "research_plan": {
            "state": "COUNTERFACTUAL_NOT_READY",
            "failures": ["ROOM_NOT_OPEN"],
            "entry_reference": entry,
            "invalid_below": invalid,
            "tp1": 0.129792,
            "room_state": "BLOCK",
        },
        "support_resistance": {
            "room_state": "BLOCK",
            "room_gate_pass": False,
            "nearest_resistance_room_pct": 3.0,
            "minimum_room_pct": 4.0,
        },
        "target_intelligence_v2_features": {
            "support_resistance": {
                "room_state": "BLOCK",
                "room_gate_pass": False,
                "nearest_resistance_room_pct": 3.0,
                "inside_active_resistance": False,
            }
        },
    }
    bridged, provenance = runtime.requalify_owner_evaluation(
        evaluated,
        candidate,
        {"accepted_at": accepted_at.isoformat()},
    )
    assert provenance is not None
    assert provenance["trigger_override_applied"] is True
    assert bridged["strategy_ready_executable_shadow"] is True
    assert bridged["research_plan"]["invalid_below"] == invalid
    assert bridged["research_plan"]["invalid_below"] != 0.1085548
    assert bridged["mtf_target_aware_entry_geometry"]["pass"] is True
    assert bridged["support_resistance"]["nearest_resistance_room_pct_actual"] == 3.0

    prior = {
        "generation_id": "LSK-G1",
        "state": "INVALIDATED",
        "observed_at": terminal_at.isoformat(),
        "blockers": ["STOP_FIRST"],
    }
    current = {
        "generation_id": "LSK-G2",
        "evaluated_at": accepted_at.isoformat(),
        "trigger_at": accepted_at.isoformat(),
        "fresh_structure": True,
        "higher_low": True,
        "ema13_hold_15m": 4,
        "fresh_continuation_trigger": True,
        "opposing_volume_contracting": True,
        "room_recomputed": True,
        "room_generation_id": "LSK-G2",
        "room_evidence_at": accepted_at.isoformat(),
        "room_valid": True,
        "room_pct": bridged["support_resistance"]["nearest_resistance_room_pct"],
        "trigger_valid": bridged["trigger_valid"],
        "support_valid": True,
        "support_mature": True,
        "risk_valid": True,
        "stop_safety_valid": True,
        "smc_valid": True,
        "market_guard_valid": True,
        "data_fresh": True,
        "chase_valid": True,
        "late_chase": False,
    }
    decision = rearm.evaluate_fresh_generation_rearm(prior, current)
    assert decision.qualified is True
    assert decision.state == rearm.V4_READY_CANDIDATE_SHADOW
    assert decision.prior_generation_id == "LSK-G1"
    assert decision.current_generation_id == "LSK-G2"


def test_incremental_owner_mtf_bridge_preserves_non_room_safety_failure():
    now = datetime(2026, 9, 13, 6, 0, tzinfo=UTC)
    candidate = {
        "symbol": "LSKUSDT",
        "setup_id": "LSK-G3",
        "candidate_at": (now - timedelta(minutes=5)).isoformat(),
        "stage": "W3_ENTRY_CANDIDATE",
        "phase": "ENTRY_CANDIDATE",
    }
    evaluated = {
        "symbol": "LSKUSDT",
        "trigger_at": now.isoformat(),
        "trigger_valid": False,
        "strategy_ready_executable_shadow": False,
        "entry_reference": 0.20,
        "execution_support": {"selected": {"invalid_below": 0.198, "within_mode_risk_cap": True}},
        "research_plan": {
            "state": "COUNTERFACTUAL_NOT_READY",
            "failures": ["ROOM_NOT_OPEN", "SMC_DIRECTION_NOT_CONFIRMED"],
            "entry_reference": 0.20,
            "invalid_below": 0.198,
            "tp1": 0.208,
            "room_state": "BLOCK",
        },
        "support_resistance": {"room_state": "BLOCK", "nearest_resistance_room_pct": 3.0},
        "target_intelligence_v2_features": {
            "support_resistance": {
                "room_state": "BLOCK",
                "nearest_resistance_room_pct": 3.0,
                "inside_active_resistance": False,
            }
        },
    }
    bridged, provenance = runtime.requalify_owner_evaluation(
        evaluated,
        candidate,
        {"accepted_at": now.isoformat()},
    )
    assert provenance is not None
    assert bridged["trigger_valid"] is True
    assert bridged["research_plan"]["failures"] == ["SMC_DIRECTION_NOT_CONFIRMED"]
    assert bridged["strategy_ready_executable_shadow"] is False
