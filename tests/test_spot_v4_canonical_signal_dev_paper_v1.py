from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

import pytest


@pytest.fixture
def mod():
    # Import repo-local Paper decision module under its real package name,
    # not an application runtime copy. Tests never call production services.
    from screener_v33.spot_v4 import canonical_signal_dev_paper_v1
    return canonical_signal_dev_paper_v1


@pytest.fixture
def runner_mod(mod):
    # Same script under test as run_all() with the already imported repo-local
    # canonical module in sys.modules. Import only; no scheduler or network.
    root = Path(__file__).resolve().parents[1]
    script = root / "scripts" / "spot_v4_canonical_signal_dev_paper_v1.py"
    spec = importlib.util.spec_from_file_location("canonical_signal_dev_runner_tested", script)
    assert spec and spec.loader
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    return runner


def _sha(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def _plan():
    plan = {
        "signal_id": "BSP-test",
        "symbol": "AAAUSDT",
        "side": "LONG",
        "opportunity_id": "UO-test",
        "generation_id": "UG-test",
        "canonical_ready": True,
        "immutable": True,
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "lane": None,
        "strategy": None,
        "profile": None,
        "entry_plan": {
            "entry_policy_id": "EP-test",
            "entry_reference": 1.0,
        },
        "invalidation": {
            "structural_price": 0.975,
            "stop_widening": "FORBIDDEN",
        },
        "targets": [
            {
                "level": 1,
                "price": 1.05,
                "return_pct": 5.0,
                "rr": 2.0,
            }
        ],
        "exit_profile": "FULL_TP1_V1",
        "exit_plan": {
            "exit_policy_id": "FULL_TP1_V1",
            "allocations": [{"fraction": 1.0, "target_level": 1}],
            "allocation_sum": 1.0,
            "runner_allowed": False,
            "trailing_allowed": False,
            "forbidden_auto_stop_widening": True,
        },
        "market_context": {
            "context_complete": True,
            "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
            "btc": {"btc_stress_state": "NEUTRAL"},
            "relative_strength": {
                "relative_strength_1h_state": "OUTPERFORMING",
            },
            "market_pressure_resilience": {
                "model": "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2",
                "primary_timeframe": "5m",
                "resilience_class": "RELATIVE_OUTPERFORMER",
                "hard_gate": False,
                "used_for_decision": False,
                "decision_authority": "NONE",
            },
        },
        "source_provenance": {
            "source_class": "FRESH_ROTATION_ONLY",
            "sources": ["FRESH_ROTATION"],
        },
        "sector_authority": {},
    }
    return plan


def _row(signal_id="BSP-test", ready_at="2026-09-23T00:01:00Z"):
    plan = _plan()
    plan["signal_id"] = signal_id
    return {
        "signal_id": signal_id,
        "symbol": "AAAUSDT",
        "side": "LONG",
        "opportunity_id": "UO-test",
        "generation_id": "UG-test",
        "ready_at": ready_at,
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "canonical_ready": True,
        "immutable": True,
        "plan": plan,
        "plan_hash": _sha(plan),
    }


def _standard_runner_row(signal_id="BSP-standard", ready_at="2026-09-23T00:01:00Z"):
    row = _row(signal_id, ready_at)
    plan = deepcopy(row["plan"])
    plan["lane"] = "FAST"
    plan["targets"] = [
        {"level": 1, "price": 1.05, "return_pct": 5.0, "rr": 2.0},
        {"level": 2, "price": 1.10, "return_pct": 10.0, "rr": 4.0},
        {"level": 3, "price": 1.15, "return_pct": 15.0, "rr": 6.0},
    ]
    plan["exit_profile"] = "STANDARD_60_20_20_REFERENCE_V1"
    plan["exit_plan"] = {
        "exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1",
        "policy_source": "P5B_CANONICAL_PROMOTION_EXISTING_REFERENCE_POLICY",
        "policy_complete": True,
        "allocations": [
            {"target_level": 1, "fraction": 0.60},
            {"target_level": 2, "fraction": 0.20},
        ],
        "target_allocation_sum": 0.80,
        "runner_fraction": 0.20,
        "allocation_sum": 1.0,
        "runner_allowed": True,
        "runner_activation_after_target_level": 2,
        "runner_exit_policy_id": "STRUCTURAL_INVALIDATION_ONLY_V1",
        "runner_target_role": "TP3_PLUS_STRUCTURAL_OBJECTIVES_OBSERVATION_ONLY",
        "trailing_allowed": False,
        "break_even_auto_move_allowed": False,
        "stop_management_policy_id": "STRUCTURAL_INVALIDATION_UNCHANGED_UNTIL_EXIT_V1",
        "forbidden_auto_stop_widening": True,
    }
    row["plan"] = plan
    row["plan_hash"] = _sha(plan)
    return row


def _feed(rows):
    return {
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "authority_mode": "CANONICAL_ACTIVE",
        "paper_consumer_connected": False,
        "signals": rows,
    }


def test_baseline_blocks_retroactive(mod):
    now = datetime(2026, 9, 23, 0, 10, tzinfo=UTC)
    old = _row("BSP-old", "2026-09-23T00:00:00Z")
    activation = mod.baseline_activation(_feed([old]), activated_at=now)
    rows = mod.post_activation_rows(
        _feed([old]), activation, already_admitted=set()
    )
    assert rows == []
    assert activation["retroactive_admission"] is False


def test_post_activation_new_ready_only(mod):
    now = datetime(2026, 9, 23, 0, 10, tzinfo=UTC)
    old = _row("BSP-old", "2026-09-23T00:00:00Z")
    new = _row("BSP-new", "2026-09-23T00:11:00Z")
    activation = mod.baseline_activation(_feed([old]), activated_at=now)
    rows = mod.post_activation_rows(
        _feed([old, new]), activation, already_admitted=set()
    )
    assert [row["signal_id"] for row in rows] == ["BSP-new"]


def test_plan_hash_fail_closed(mod):
    row = _row()
    row["plan"]["entry_plan"]["entry_reference"] = 2.0
    ok, failures = mod.validate_ready_row(row)
    assert not ok
    assert "PLAN_HASH_MISMATCH" in failures


def test_signal_dev_lifecycle_headers_are_semantically_distinct(runner_mod, mod):
    signal = mod.make_paper_signal(
        _row("BSP-presentation", "2026-09-23T00:01:00Z"),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    ready = runner_mod._dev_text(signal, "BS#900009999")
    assert "SIGNAL BARU · DEV/PAPER" in ready
    assert "Status: <b>✅ SIAP ENTRY</b>" in ready

    opened = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    open_text = runner_mod._dev_text(opened, "BS#900009999")
    assert "SIGNAL AKTIF · MENUNGGU TP1" in open_text
    assert "PAPER TRADE AKTIF · PRE-TP1" in open_text
    assert "Status: <b>⏳ MENUNGGU TP1</b>" in open_text
    assert "SIGNAL BARU" not in open_text

    pre = dict(opened)
    pre["pre_tp1_failure_exit_at"] = "2026-09-23T00:32:00Z"
    pre["pre_tp1_failure_exit_reason"] = "PRE_TP1_NO_FOLLOW_THROUGH_30M"
    pre["pre_tp1_failure_exit_checkpoint_minutes"] = 30
    pre["pre_tp1_failure_exit_mfe_pct"] = 0.1
    pre["position_state"] = "CLOSED_PRE_TP1_FAILURE"
    pre["position_closed_at"] = "2026-09-23T00:32:00Z"
    pre_text = runner_mod._dev_text(pre, "BS#900009999")
    assert "PRE-TP1 FAILURE · DITUTUP" in pre_text
    assert "PAPER POSITION DITUTUP — PRE-TP1 FAILURE" in pre_text
    assert "✅ SIAP ENTRY" not in pre_text

    tp1 = mod.apply_bar(opened, {
        "open_time": "2026-09-23T00:03:00Z",
        "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05,
    })
    tp1_text = runner_mod._dev_text(tp1, "BS#900009999")
    assert "UPDATE TP1 · POSISI DITUTUP" in tp1_text
    assert "PAPER TRADE DITUTUP — TP1 TERCAPAI" in tp1_text
    assert "RUNNER AKTIF" not in tp1_text

    tp2 = dict(tp1)
    tp2["state"] = "TP2_HIT"
    tp2["highest_tp_hit"] = 2
    tp2_text = runner_mod._dev_text(tp2, "BS#900009999")
    assert "OBSERVASI PASCA-EXIT · TP2" in tp2_text
    assert "POSISI SUDAH DITUTUP DI TP1 · OBSERVASI TP2" in tp2_text
    assert "RUNNER AKTIF" not in tp2_text


def test_presentation_revision_refresh_is_active_only(runner_mod, mod, tmp_path):
    signal = mod.make_paper_signal(
        _row("BSP-refresh-scope", "2026-09-23T00:01:00Z"),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    runner_mod._atomic_json(
        runner_mod._messages_path(tmp_path),
        {
            "model": "CANONICAL_BS_SIGNAL_DEV_TELEGRAM_MESSAGES_V1",
            "schema_version": "1.0.0",
            "messages": {
                signal["signal_id"]: {
                    "message_id": 123,
                    "presentation_model": "OLD_PRESENTATION",
                }
            },
        },
    )
    assert runner_mod._telegram_presentation_needs_refresh(tmp_path, signal) is True

    closed = dict(signal)
    closed["pre_tp1_failure_exit_at"] = "2026-09-23T00:32:00Z"
    closed["position_closed_at"] = "2026-09-23T00:32:00Z"
    closed["position_state"] = "CLOSED_PRE_TP1_FAILURE"
    assert runner_mod._telegram_presentation_needs_refresh(tmp_path, closed) is False


def test_paper_signal_uses_canonical_geometry(mod):
    row = _row()
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC)
    )
    assert signal["entry_reference"] == 1.0
    assert signal["invalid_below"] == 0.975
    assert signal["targets"][0]["price"] == 1.05
    assert signal["targets"][0]["label"] == "TP1"
    assert signal["strategy_id"] is None
    assert signal["lane"] is None
    assert signal["plan_hash"] == row["plan_hash"]
    assert signal["market_context"]["market_pressure_resilience"]["model"] == "SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2"
    assert signal["market_context"]["market_pressure_resilience"]["resilience_class"] == "RELATIVE_OUTPERFORMER"


def test_delayed_admission_never_backfills_fill_before_admission(mod):
    row = _row("BSP-delayed", "2026-09-23T00:01:00Z")
    admitted = datetime(2026, 9, 23, 4, 30, 30, tzinfo=UTC)
    signal = mod.make_paper_signal(row, admitted_at=admitted)
    assert signal["execution_eligible_at"] == "2026-09-23T04:30:30Z"

    before = mod.apply_bar(signal, {
        "open_time": "2026-09-23T04:30:00Z",
        "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    assert before["fill_at"] is None
    assert before["position_state"] == "READY"

    filled = mod.apply_bar(before, {
        "open_time": "2026-09-23T04:31:00Z",
        # This first forward bar is at the immutable reference, so its TP1
        # still has >=4% executable room and >=2R. Chase/edge compression
        # is covered separately by the execution-rejection tests.
        "open": 1.0, "high": 1.03, "low": 0.99, "close": 1.0,
    })
    assert filled["fill_at"] == "2026-09-23T04:31:00Z"
    assert filled["paper_fill_model"] == "FIRST_FORWARD_1M_OPEN_AT_OR_AFTER_PAPER_ADMISSION"
    assert filled["position_state"] == "OPEN"


def test_filled_signal_settlement_anchor_remains_incremental(runner_mod, mod):
    signal = mod.make_paper_signal(
        _row("BSP-existing-filled", "2026-09-23T00:01:00Z"),
        admitted_at=datetime(2026, 9, 23, 4, 30, tzinfo=UTC),
    )
    signal["fill_at"] = "2026-09-23T04:31:00Z"
    signal["observed_at"] = "2026-09-29T04:10:00Z"
    assert runner_mod._settlement_anchor(signal) == datetime(
        2026, 9, 29, 4, 10, tzinfo=UTC
    )


def test_p5b_standard_ready_row_is_valid(mod):
    ok, failures = mod.validate_ready_row(_standard_runner_row())
    assert ok is True
    assert failures == []


def test_p5b_60_20_runner20_lifecycle_and_normalized_pnl(mod):
    signal = mod.make_paper_signal(
        _standard_runner_row(),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    assert signal["position_state"] == "OPEN"
    assert signal["paper_position_accounting"]["remaining_fraction"] == pytest.approx(1.0)

    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:03:00Z",
        "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05,
    })
    accounting = signal["paper_position_accounting"]
    assert signal["position_state"] == "PARTIAL_TP1_60"
    assert accounting["realized_fraction"] == pytest.approx(0.60)
    assert accounting["remaining_fraction"] == pytest.approx(0.40)
    assert accounting["tp1_fraction"] == pytest.approx(0.60)
    assert accounting["runner_active"] is False
    assert accounting["realized_net_return_pct_on_initial_notional"] == pytest.approx(2.877)

    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:04:00Z",
        "open": 1.05, "high": 1.11, "low": 1.04, "close": 1.10,
    })
    accounting = signal["paper_position_accounting"]
    assert signal["state"] == "RUNNER_ACTIVE"
    assert signal["position_state"] == "RUNNER_ACTIVE_20"
    assert signal["highest_tp_hit"] == 2
    assert accounting["realized_fraction"] == pytest.approx(0.80)
    assert accounting["remaining_fraction"] == pytest.approx(0.20)
    assert accounting["runner_active"] is True
    assert accounting["realized_net_return_pct_on_initial_notional"] == pytest.approx(4.835)
    assert accounting["runner_unrealized_net_return_pct"] == pytest.approx(9.79)
    assert accounting["runner_unrealized_contribution_pct"] == pytest.approx(1.958)

    # TP3+ is an objective/milestone only. It never consumes the 20% runner.
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:05:00Z",
        "open": 1.10, "high": 1.16, "low": 1.09, "close": 1.15,
    })
    accounting = signal["paper_position_accounting"]
    assert signal["state"] == "RUNNER_ACTIVE"
    assert signal["observation_state"] == "TARGETS_REACHED"
    assert signal["highest_tp_hit"] == 3
    assert signal["position_state"] == "RUNNER_ACTIVE_20"
    assert accounting["remaining_fraction"] == pytest.approx(0.20)
    assert accounting["runner_active"] is True
    assert accounting["economic_net_return_pct_on_initial_notional"] == pytest.approx(7.792)

    # The original entry invalidation is retired after TP2. Even a 1m wick/close
    # through it does not close the runner; exit is confirmed by the runner TF.
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:06:00Z",
        "open": 1.15, "high": 1.15, "low": 0.96, "close": 0.97,
    })
    assert signal["state"] == "RUNNER_ACTIVE"
    assert signal["position_state"] == "RUNNER_ACTIVE_20"
    assert signal["invalid_at"] is None

    signal = mod.apply_runner_structure(signal, {
        "timeframe": "5m",
        "closed_bar_at": "2026-09-23T00:10:00Z",
        "close": 0.97,
        "structural_invalid_long": None,
        "support_available_at": None,
    })
    accounting = signal["paper_position_accounting"]
    assert signal["state"] == "RUNNER_CLOSED"
    assert signal["position_state"] == "CLOSED_RUNNER"
    assert signal["runner_exit_reason"] == "RUNNER_STRUCTURAL_INVALIDATION"
    assert signal["runner_exit_price"] == pytest.approx(0.97)
    assert accounting["realized_fraction"] == pytest.approx(1.0)
    assert accounting["remaining_fraction"] == pytest.approx(0.0)
    assert accounting["runner_active"] is False
    assert accounting["realized_net_return_pct_on_initial_notional"] == pytest.approx(4.1956)
    assert accounting["legs"][-1]["fraction_of_original"] == pytest.approx(0.20)
    assert accounting["legs"][-1]["role"] == "RESIDUAL_CLOSE"


def test_p5b_invalidation_after_tp1_closes_remaining_40_percent(mod):
    signal = mod.make_paper_signal(
        _standard_runner_row("BSP-standard-partial"),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:03:00Z",
        "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05,
    })
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:04:00Z",
        "open": 1.05, "high": 1.06, "low": 0.96, "close": 0.97,
    })
    accounting = signal["paper_position_accounting"]
    assert signal["position_state"] == "CLOSED_INVALID"
    assert accounting["realized_fraction"] == pytest.approx(1.0)
    assert accounting["legs"][0]["role"] == "TP1"
    assert accounting["legs"][0]["fraction_of_original"] == pytest.approx(0.60)
    assert accounting["legs"][1]["role"] == "RESIDUAL_CLOSE"
    assert accounting["legs"][1]["fraction_of_original"] == pytest.approx(0.40)


def test_conservative_same_bar_invalid_first(mod):
    row = _row()
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC)
    )
    fill_bar = {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0,
        "high": 1.01,
        "low": 0.99,
        "close": 1.0,
    }
    signal = mod.apply_bar(signal, fill_bar)
    both_bar = {
        "open_time": "2026-09-23T00:03:00Z",
        "open": 1.0,
        "high": 1.06,
        "low": 0.96,
        "close": 1.02,
    }
    signal = mod.apply_bar(signal, both_bar)
    assert signal["state"] == "INVALID"
    assert signal["highest_tp_hit"] == 0
    assert signal["same_bar_ambiguity"]["resolution"] == "CONSERVATIVE_INVALID_FIRST"
    assert signal["current_price"] == 1.02
    assert round(signal["current_move_pct"], 8) == 2.0


def test_existing_telegram_surface_and_no_generic_route(mod, runner_mod, tmp_path):
    row = _row()
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC)
    )
    text = runner_mod._dev_text(signal, "BS#900000123")
    assert "🔥 <b>SIGNAL BARU · DEV/PAPER BS#900000123</b>" in text
    assert "Entry plan: <code>1</code>" in text
    assert "Invalid / SL: <code>0.975</code>" in text
    assert "TP1: <code>1.05</code>" in text
    assert "Waktu sinyal: <code>23-09-26 | 07:02 WIB</code>" in text
    assert "Plan dibuat: <code>23-09-26 | 07:01 WIB</code>" in text
    assert "Sumber: Unified BS Canonical Plan" in text
    assert "Trigger:" not in text

    triggered_signal = dict(signal)
    triggered_signal["trigger_count"] = 1
    triggered_text = runner_mod._dev_text(triggered_signal, "BS#900000123")
    assert "Trigger: <b>x2</b>" in triggered_text
    triggered_signal["trigger_count"] = 3
    triggered_text = runner_mod._dev_text(triggered_signal, "BS#900000123")
    assert "Trigger: <b>x4</b>" in triggered_text

    old_legacy = runner_mod.LEGACY_SIGNAL_DEV_ROOT
    try:
        runner_mod.LEGACY_SIGNAL_DEV_ROOT = tmp_path / "no-legacy"
        assert runner_mod._explicit_route(tmp_path / "state") == {}
    finally:
        runner_mod.LEGACY_SIGNAL_DEV_ROOT = old_legacy



def test_full_tp1_closes_position_but_keeps_observation(mod):
    row = _row("BSP-ladder", "2026-09-23T00:01:00Z")
    row["plan"]["targets"] = [
        {"level": 1, "price": 1.05, "return_pct": 5.0, "rr": 2.0},
        {"level": 2, "price": 1.10, "return_pct": 10.0, "rr": 3.33},
        {"level": 3, "price": 1.15, "return_pct": 15.0, "rr": 5.0},
    ]
    row["plan_hash"] = _sha(row["plan"])
    signal = mod.make_paper_signal(row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC))
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z", "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    assert mod.position_is_active(signal)
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:03:00Z", "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05,
    })
    assert signal["state"] == "TP1_HIT"
    assert signal["position_state"] == "CLOSED_TP1"
    assert signal["position_closed_at"] == "2026-09-23T00:03:00Z"
    assert not mod.position_is_active(signal)
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:04:00Z", "open": 1.05, "high": 1.11, "low": 1.04, "close": 1.10,
    })
    assert signal["state"] == "TP2_HIT"
    assert signal["position_state"] == "CLOSED_TP1"
    assert signal["highest_tp_hit"] == 2

    # Observation can later invalidate, but economic exposure was already
    # closed 100% at TP1 and must never be rewritten as CLOSED_INVALID.
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:05:00Z", "open": 1.10, "high": 1.10, "low": 0.96, "close": 0.97,
    })
    assert signal["state"] == "INVALID"
    assert signal["observation_state"] == "INVALID"
    assert signal["invalid_at"] == "2026-09-23T00:05:00Z"
    assert signal["position_state"] == "CLOSED_TP1"
    assert signal["position_closed_at"] == "2026-09-23T00:03:00Z"
    assert mod.position_state(signal) == "CLOSED_TP1"




def test_economic_close_event_uses_first_causal_close(mod):
    base = {
        "fill_at": "2026-09-23T00:01:00Z",
        "state": "INVALID",
        "exit_plan": {"exit_policy_id": "FULL_TP1_V1"},
        "first_hit_at": {"TP1": "2026-09-23T00:03:00Z"},
        "invalid_at": "2026-09-23T00:10:00Z",
    }
    event = mod.economic_close_event(base)
    assert event["position_state"] == "CLOSED_TP1"
    assert event["position_closed_at"] == "2026-09-23T00:03:00Z"
    assert event["reason"] == "FULL_TP1_V1"
    assert mod.position_state(base) == "CLOSED_TP1"

    invalid_first = dict(base)
    invalid_first["invalid_at"] = "2026-09-23T00:02:00Z"
    event = mod.economic_close_event(invalid_first)
    assert event["position_state"] == "CLOSED_INVALID"
    assert event["position_closed_at"] == "2026-09-23T00:02:00Z"
    assert mod.position_state(invalid_first) == "CLOSED_INVALID"

    same_bar = dict(base)
    same_bar["invalid_at"] = "2026-09-23T00:03:00Z"
    event = mod.economic_close_event(same_bar)
    assert event["position_state"] == "CLOSED_INVALID"
    assert event["reason"] == "STRUCTURAL_INVALIDATION"




def test_historical_economic_close_reconciliation_repairs_overwritten_state(
    runner_mod, mod, tmp_path
):
    row = _row("BSP-reconcile-close", "2026-09-23T00:01:00Z")
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC)
    )
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:03:00Z",
        "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05,
    })
    assert signal["position_state"] == "CLOSED_TP1"
    assert signal["position_closed_at"] == "2026-09-23T00:03:00Z"

    corrupted = dict(signal)
    corrupted["state"] = "INVALID"
    corrupted["observation_state"] = "INVALID"
    corrupted["invalid_at"] = "2026-09-23T00:10:00Z"
    corrupted["position_state"] = "CLOSED_INVALID"
    runner_mod._save_signal(tmp_path, corrupted)

    repaired, events = runner_mod._reconcile_historical_economic_close_state(
        tmp_path,
        [corrupted],
        now=datetime(2026, 10, 3, 7, 30, tzinfo=UTC),
    )
    assert len(events) == 1
    assert repaired[0]["state"] == "INVALID"
    assert repaired[0]["position_state"] == "CLOSED_TP1"
    assert repaired[0]["position_closed_at"] == "2026-09-23T00:03:00Z"
    assert events[0]["old_position_state"] == "CLOSED_INVALID"
    assert events[0]["new_position_state"] == "CLOSED_TP1"
    assert events[0]["economic_close_reason"] == "FULL_TP1_V1"
    assert events[0]["canonical_plan_mutation"] is False


def test_p5b_partial_and_runner_exposure_remain_symbol_owner(runner_mod, mod):
    signal = mod.make_paper_signal(
        _standard_runner_row("BSP-standard-owner"),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:03:00Z",
        "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05,
    })
    assert mod.position_state(signal) == "PARTIAL_TP1_60"
    assert runner_mod._active_position_owner([signal], "AAAUSDT")["signal_id"] == "BSP-standard-owner"

    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:04:00Z",
        "open": 1.05, "high": 1.11, "low": 1.04, "close": 1.10,
    })
    assert mod.position_state(signal) == "RUNNER_ACTIVE_20"
    assert runner_mod._active_position_owner([signal], "AAAUSDT")["signal_id"] == "BSP-standard-owner"
    assert runner_mod._duplicate_open_symbols([signal]) == {}


def test_p5b_telegram_text_reports_60_20_runner_state(runner_mod, mod):
    signal = mod.make_paper_signal(
        _standard_runner_row("BSP-standard-text"),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:03:00Z",
        "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05,
    })
    text = runner_mod._dev_text(signal, "BS#900000001")
    assert "TP1 TERCAPAI · 60% REALIZED" in text
    assert "60% JUAL · SISA 40%" in text
    assert "Realized: <b>60%</b> | Sisa: <b>40%</b>" in text

    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:04:00Z",
        "open": 1.05, "high": 1.11, "low": 1.04, "close": 1.10,
    })
    text = runner_mod._dev_text(signal, "BS#900000001")
    assert "TP2 TERCAPAI · RUNNER 20%" in text
    assert "RUNNER 20% AKTIF" in text
    assert "Realized: <b>80%</b> | Sisa: <b>20%</b>" in text
    assert "Runner: <b>20% AKTIF</b>" in text


def test_active_symbol_owner_becomes_trigger_only(runner_mod, mod):
    owner = mod.make_paper_signal(
        _row("BSP-owner", "2026-09-23T00:01:00Z"),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    owner = mod.apply_bar(owner, {
        "open_time": "2026-09-23T00:02:00Z", "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    assert runner_mod._active_position_owner([owner], "AAAUSDT")["signal_id"] == "BSP-owner"
    trigger_row = _row("BSP-trigger", "2026-09-23T00:05:00Z")
    trigger_row["opportunity_id"] = "UO-trigger"
    trigger_row["generation_id"] = "UG-trigger"
    trigger_row["plan"]["opportunity_id"] = "UO-trigger"
    trigger_row["plan"]["generation_id"] = "UG-trigger"
    trigger_row["plan_hash"] = _sha(trigger_row["plan"])
    trigger = runner_mod._build_trigger_only(
        trigger_row, owner, triggered_at=datetime(2026, 9, 23, 0, 5, tzinfo=UTC)
    )
    assert trigger["action"] == "TRIGGER_ONLY_NO_NEW_POSITION"
    assert trigger["owner_signal_id"] == "BSP-owner"
    assert trigger["trigger_signal_id"] == "BSP-trigger"
    assert trigger["additional_capital"] == 0
    assert trigger["trigger_multiplier"] == 2
    assert trigger["trigger_label"] == "x2"
    assert trigger["trigger_event_version"] == "1.1.0"
    assert trigger["minutes_since_owner_admission"] == 3.0

    owner_with_trigger = dict(owner)
    owner_with_trigger["trigger_count"] = 1
    trigger2 = runner_mod._build_trigger_only(
        trigger_row, owner_with_trigger, triggered_at=datetime(2026, 9, 23, 0, 5, tzinfo=UTC)
    )
    assert trigger2["trigger_multiplier"] == 3
    assert trigger2["trigger_label"] == "x3"

    owner_with_two = dict(owner)
    owner_with_two["trigger_count"] = 2
    trigger3 = runner_mod._build_trigger_only(
        trigger_row, owner_with_two, triggered_at=datetime(2026, 9, 23, 0, 5, tzinfo=UTC)
    )
    assert trigger3["trigger_multiplier"] == 4
    assert trigger3["trigger_label"] == "x4"

    owner = mod.apply_bar(owner, {
        "open_time": "2026-09-23T00:06:00Z", "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05,
    })
    assert not mod.position_is_active(owner)
    assert runner_mod._active_position_owner([owner], "AAAUSDT") is None


def test_trigger_evaluation_forward_outcomes(runner_mod, mod, tmp_path):
    baseline = runner_mod._trigger_evaluation(
        tmp_path,
        [],
        evaluated_at=datetime(2026, 9, 23, 0, 5, tzinfo=UTC),
    )
    assert baseline["sample_count"] == 0
    assert baseline["baseline_trigger_count"] == 0
    assert baseline["by_multiplier"]["x2"]["evidence_status"] == "EMPTY"
    assert baseline["by_multiplier"]["x3"]["sample_count"] == 0
    assert baseline["by_multiplier"]["x4"]["sample_count"] == 0

    owner = mod.make_paper_signal(
        _row("BSP-owner-eval", "2026-09-23T00:01:00Z"),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    owner["fill_at"] = "2026-09-23T00:02:00Z"
    owner["position_state"] = "OPEN"
    trigger = {
        "event": "SIGNAL_DEV_TRIGGER_ONLY",
        "schema_version": mod.SCHEMA_VERSION,
        "trigger_event_version": "1.1.0",
        "triggered_at": "2026-09-23T00:10:00Z",
        "trigger_multiplier": 2,
        "trigger_label": "x2",
        "trigger_signal_id": "BSP-trigger-eval",
        "owner_signal_id": "BSP-owner-eval",
        "symbol": "AAAUSDT",
        "plan_hash": "test",
        "trigger_entry_reference": 1.02,
        "owner_entry_reference": 1.0,
        "trigger_vs_owner_entry_pct": 2.0,
        "minutes_since_owner_admission": 8.0,
        "minutes_since_owner_fill": 8.0,
        "telegram": {"action": "EDIT_SIGNAL_DEV"},
    }
    runner_mod._save_trigger(tmp_path, trigger)

    waiting = runner_mod._trigger_evaluation(
        tmp_path,
        [owner],
        evaluated_at=datetime(2026, 9, 23, 0, 11, tzinfo=UTC),
    )
    assert waiting["sample_count"] == 1
    assert waiting["decisive_count"] == 0
    assert waiting["wait_count"] == 1
    assert waiting["by_multiplier"]["x2"]["evidence_status"] == "WAIT_OUTCOME"
    assert waiting["by_multiplier"]["x2"]["mean_trigger_vs_owner_entry_pct"] == 2.0
    assert waiting["rows"][0]["telegram_action"] == "EDIT_SIGNAL_DEV"
    assert waiting["rows"][0]["post_activation_natural"] is True
    events = (tmp_path / "trigger_evaluation" / "events.jsonl").read_text().splitlines()
    assert len(events) == 1
    assert json.loads(events[0])["new_outcome"] == "WAIT"

    # Re-evaluating the same state must not append duplicate outcome events.
    same = runner_mod._trigger_evaluation(
        tmp_path,
        [owner],
        evaluated_at=datetime(2026, 9, 23, 0, 12, tzinfo=UTC),
    )
    assert same["outcome_transition_count"] == 0
    events = (tmp_path / "trigger_evaluation" / "events.jsonl").read_text().splitlines()
    assert len(events) == 1

    owner["first_hit_at"]["TP1"] = "2026-09-23T00:20:00Z"
    owner["position_state"] = "CLOSED_TP1"
    owner["position_closed_at"] = "2026-09-23T00:20:00Z"
    settled = runner_mod._trigger_evaluation(
        tmp_path,
        [owner],
        evaluated_at=datetime(2026, 9, 23, 0, 21, tzinfo=UTC),
    )
    assert settled["decisive_count"] == 1
    assert settled["tp1_count"] == 1
    assert settled["invalid_count"] == 0
    assert settled["by_multiplier"]["x2"]["tp1_rate_decisive_pct"] == 100.0
    assert settled["by_multiplier"]["x2"]["mean_trigger_to_close_minutes_decisive"] == 10.0
    assert settled["by_multiplier"]["x2"]["evidence_status"] == "OBSERVATIONAL"
    assert settled["rows"][0]["trigger_to_close_minutes"] == 10.0
    assert settled["automatic_promotion"] is False
    events = (tmp_path / "trigger_evaluation" / "events.jsonl").read_text().splitlines()
    assert len(events) == 2
    assert json.loads(events[-1])["old_outcome"] == "WAIT"
    assert json.loads(events[-1])["new_outcome"] == "TP1"



def test_trigger_evaluation_counts_pre_tp1_failure_as_economic_failure(
    runner_mod, mod, tmp_path
):
    runner_mod._trigger_evaluation(
        tmp_path,
        [],
        evaluated_at=datetime(2026, 9, 23, 0, 5, tzinfo=UTC),
    )
    owner = mod.make_paper_signal(
        _row("BSP-owner-pre-tp1-eval", "2026-09-23T00:01:00Z"),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    owner["fill_at"] = "2026-09-23T00:02:00Z"
    # Status alone is not an economic close. Give the producer the same
    # timestamped causal event it persists on real pre-TP1 exits.
    owner["pre_tp1_failure_exit_at"] = "2026-09-23T00:32:00Z"
    owner["position_state"] = "CLOSED_PRE_TP1_FAILURE"
    owner["position_closed_at"] = "2026-09-23T00:32:00Z"
    assert mod.position_state(owner) == "CLOSED_PRE_TP1_FAILURE"
    trigger = {
        "event": "SIGNAL_DEV_TRIGGER_ONLY",
        "schema_version": mod.SCHEMA_VERSION,
        "triggered_at": "2026-09-23T00:10:00Z",
        "trigger_multiplier": 2,
        "trigger_label": "x2",
        "trigger_signal_id": "BSP-trigger-pre-tp1-eval",
        "owner_signal_id": "BSP-owner-pre-tp1-eval",
        "symbol": "AAAUSDT",
        "plan_hash": "test-pre-tp1",
        "trigger_entry_reference": 1.01,
        "owner_entry_reference": 1.0,
        "trigger_vs_owner_entry_pct": 1.0,
    }
    runner_mod._save_trigger(tmp_path, trigger)

    result = runner_mod._trigger_evaluation(
        tmp_path,
        [owner],
        evaluated_at=datetime(2026, 9, 23, 0, 33, tzinfo=UTC),
    )
    bucket = result["by_multiplier"]["x2"]
    assert result["decisive_count"] == 0
    assert result["pre_tp1_failure_count"] == 1
    assert result["economic_decisive_count"] == 1
    assert result["economic_failure_count"] == 1
    assert result["economic_tp1_rate_pct"] == 0.0
    assert result["wait_count"] == 0
    assert bucket["decisive_count"] == 0
    assert bucket["pre_tp1_failure_count"] == 1
    assert bucket["economic_decisive_count"] == 1
    assert bucket["economic_failure_count"] == 1
    assert bucket["economic_tp1_rate_pct"] == 0.0
    assert bucket["wait_count"] == 0
    assert bucket["evidence_status"] == "OBSERVATIONAL"
    assert result["rows"][0]["outcome"] == "PRE_TP1_FAILURE"
    assert bucket["mean_trigger_to_close_minutes_economic_decisive"] == 22.0


def test_trigger_evaluation_excludes_pre_activation_baseline(runner_mod, tmp_path):
    legacy = {
        "event": "SIGNAL_DEV_TRIGGER_ONLY",
        "schema_version": "1.2.0",
        "triggered_at": "2026-09-23T00:01:00Z",
        "trigger_signal_id": "BSP-legacy-trigger",
        "owner_signal_id": "BSP-legacy-owner",
        "symbol": "AAAUSDT",
        "plan_hash": "legacy",
    }
    runner_mod._save_trigger(tmp_path, legacy)
    result = runner_mod._trigger_evaluation(
        tmp_path,
        [],
        evaluated_at=datetime(2026, 9, 23, 0, 5, tzinfo=UTC),
    )
    assert result["baseline_trigger_count"] == 1
    assert result["sample_count"] == 0
    activation = json.loads(
        (tmp_path / "trigger_evaluation" / "activation.json").read_text()
    )
    assert activation["retroactive_evaluation"] is False
    assert activation["baseline_trigger_ids"] == ["BSP-legacy-trigger"]



def _filled_signal(mod, signal_id="BSP-pre-tp1"):
    signal = mod.make_paper_signal(
        _row(signal_id, "2026-09-23T00:01:00Z"),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    return mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0,
        "high": 1.001,
        "low": 0.999,
        "close": 1.0,
    })


def test_pre_tp1_failure_30m_closes_paper_exposure(mod):
    signal = _filled_signal(mod, "BSP-pre30")
    signal["trigger_count"] = 1
    signal["trigger_signal_ids"] = ["BSP-fresh-x2"]
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:32:00Z",
        "open": 1.0,
        "high": 1.002,
        "low": 0.995,
        "close": 0.998,
    })
    assert signal["state"] == "OPEN"
    assert signal["position_state"] == "CLOSED_PRE_TP1_FAILURE"
    assert signal["pre_tp1_failure_exit_checkpoint_minutes"] == 30
    assert signal["pre_tp1_failure_exit_reason"] == "PRE_TP1_NO_FOLLOW_THROUGH_30M"
    assert signal["pre_tp1_failure_exit_mfe_pct"] < 0.30
    assert signal["pre_tp1_failure_exit_same_symbol_trigger"] is True
    assert signal["pre_tp1_failure_exit_trigger_count"] == 1
    assert signal["position_closed_at"] == "2026-09-23T00:32:00Z"
    assert not mod.position_is_active(signal)

    # Economic exposure stays closed even if post-exit observation later reaches TP1.
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:40:00Z",
        "open": 1.0,
        "high": 1.06,
        "low": 0.999,
        "close": 1.05,
    })
    assert signal["state"] in {"TP1_HIT", "TARGETS_REACHED"}
    assert signal["highest_tp_hit"] == 1
    assert signal["position_state"] == "CLOSED_PRE_TP1_FAILURE"
    assert signal["position_closed_at"] == "2026-09-23T00:32:00Z"


def test_pre_tp1_failure_60m_closes_low_progress(mod):
    signal = _filled_signal(mod, "BSP-pre60")
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:32:00Z",
        "open": 1.0,
        "high": 1.008,
        "low": 0.995,
        "close": 1.002,
    })
    assert mod.position_is_active(signal)
    assert signal["mfe_pct"] >= 0.30
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T01:02:00Z",
        "open": 1.002,
        "high": 1.009,
        "low": 0.994,
        "close": 0.997,
    })
    assert signal["position_state"] == "CLOSED_PRE_TP1_FAILURE"
    assert signal["pre_tp1_failure_exit_checkpoint_minutes"] == 60
    assert signal["pre_tp1_failure_exit_reason"] == "PRE_TP1_NO_FOLLOW_THROUGH_60M"
    assert signal["pre_tp1_failure_exit_mfe_pct"] < 1.0


def test_pre_tp1_failure_does_not_cut_meaningful_progress(mod):
    signal = _filled_signal(mod, "BSP-pre-healthy")
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:32:00Z",
        "open": 1.0,
        "high": 1.008,
        "low": 0.995,
        "close": 1.003,
    })
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T01:02:00Z",
        "open": 1.003,
        "high": 1.012,
        "low": 0.998,
        "close": 1.006,
    })
    assert signal["pre_tp1_failure_exit_at"] is None
    assert signal["position_state"] == "OPEN"
    assert mod.position_is_active(signal)


def test_pre_tp1_failure_policy_is_forward_only(mod):
    signal = _filled_signal(mod, "BSP-pre-legacy")
    signal.pop("paper_position_management_policy", None)
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T01:02:00Z",
        "open": 1.0,
        "high": 1.002,
        "low": 0.995,
        "close": 0.997,
    })
    assert signal.get("pre_tp1_failure_exit_at") is None
    assert signal["position_state"] == "OPEN"
    assert mod.position_is_active(signal)



def test_pre_tp1_stall_after_progress_180m_closes(mod):
    signal = _filled_signal(mod, "BSP-stall180")
    # Establish meaningful but sub-TP1 progress above the 60m no-follow-through gate.
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T01:02:00Z",
        "open": 1.0,
        "high": 1.015,
        "low": 0.995,
        "close": 1.011,
    })
    assert mod.position_is_active(signal)
    assert 1.0 <= signal["mfe_pct"] < 2.0

    # After 180m the move has given back >=0.75pp and current progress <=0.50%.
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T03:02:00Z",
        "open": 1.004,
        "high": 1.006,
        "low": 0.994,
        "close": 1.004,
    })
    assert signal["position_state"] == "CLOSED_PRE_TP1_FAILURE"
    assert signal["pre_tp1_failure_exit_checkpoint_minutes"] == 180
    assert signal["pre_tp1_failure_exit_reason"] == "PRE_TP1_STALL_AFTER_PROGRESS_180M"
    assert signal["pre_tp1_failure_exit_mode"] == "STALL_AFTER_PROGRESS"
    assert signal["pre_tp1_failure_exit_current_move_pct"] <= 0.50
    assert signal["pre_tp1_failure_exit_giveback_pct"] >= 0.75
    assert not mod.position_is_active(signal)


def test_pre_tp1_stall_180m_keeps_strong_or_not_given_back(mod):
    strong = _filled_signal(mod, "BSP-stall-strong")
    strong = mod.apply_bar(strong, {
        "open_time": "2026-09-23T01:02:00Z",
        "open": 1.0,
        "high": 1.025,
        "low": 0.998,
        "close": 1.015,
    })
    strong = mod.apply_bar(strong, {
        "open_time": "2026-09-23T03:02:00Z",
        "open": 1.005,
        "high": 1.010,
        "low": 0.999,
        "close": 1.004,
    })
    assert strong["mfe_pct"] >= 2.0
    assert strong["pre_tp1_failure_exit_at"] is None
    assert strong["position_state"] == "OPEN"

    healthy = _filled_signal(mod, "BSP-stall-healthy")
    healthy = mod.apply_bar(healthy, {
        "open_time": "2026-09-23T01:02:00Z",
        "open": 1.0,
        "high": 1.015,
        "low": 0.998,
        "close": 1.011,
    })
    healthy = mod.apply_bar(healthy, {
        "open_time": "2026-09-23T03:02:00Z",
        "open": 1.010,
        "high": 1.016,
        "low": 1.007,
        "close": 1.009,
    })
    assert healthy["current_move_pct"] > 0.50
    assert healthy["pre_tp1_failure_exit_at"] is None
    assert healthy["position_state"] == "OPEN"


def test_open_position_policy_migration_v2(runner_mod, mod, tmp_path):
    signal = _filled_signal(mod, "BSP-migrate-v2")
    signal["paper_position_management_policy"] = {
        "policy_id": "PRE_TP1_FAILURE_V1",
    }
    runner_mod._save_signal(tmp_path, signal)
    updated, events = runner_mod._migrate_open_position_management_policy(
        tmp_path,
        [signal],
        now=datetime(2026, 9, 23, 2, 30, tzinfo=UTC),
    )
    assert len(events) == 1
    assert events[0]["old_policy_id"] == "PRE_TP1_FAILURE_V1"
    assert events[0]["new_policy_id"] == "PRE_TP1_FAILURE_V2"
    assert updated[0]["paper_position_management_policy"]["policy_id"] == "PRE_TP1_FAILURE_V2"
    assert updated[0]["plan_hash"] == signal["plan_hash"]
    assert updated[0]["targets_sha256"] == signal["targets_sha256"]


def test_historical_duplicate_owner_reconciliation_closes_all_current_violations(runner_mod, mod, tmp_path):
    # Original owner is open when two later records are admitted. It later closes TP1.
    owner = _filled_signal(mod, "BSP-owner-history")
    owner["admitted_at"] = "2026-09-23T00:02:00Z"
    owner["fill_at"] = "2026-09-23T00:02:00Z"
    owner["first_hit_at"]["TP1"] = "2026-09-23T08:00:00Z"
    owner["position_closed_at"] = "2026-09-23T08:00:00Z"
    owner["position_state"] = "CLOSED_TP1"
    owner["state"] = "TP1_HIT"

    duplicate1 = _filled_signal(mod, "BSP-duplicate-1")
    duplicate1["admitted_at"] = "2026-09-23T01:00:00Z"
    duplicate1["fill_at"] = "2026-09-23T01:00:00Z"
    duplicate1["position_state"] = "OPEN"

    duplicate2 = _filled_signal(mod, "BSP-duplicate-2")
    duplicate2["admitted_at"] = "2026-09-23T07:00:00Z"
    duplicate2["fill_at"] = "2026-09-23T07:00:00Z"
    duplicate2["position_state"] = "OPEN"

    for row in (owner, duplicate1, duplicate2):
        runner_mod._save_signal(tmp_path, row)

    updated, events = runner_mod._reconcile_historical_duplicate_owners(
        tmp_path,
        [owner, duplicate1, duplicate2],
        now=datetime(2026, 9, 23, 9, 0, tzinfo=UTC),
    )
    assert len(events) == 2
    by_id = {row["signal_id"]: row for row in updated}
    assert by_id["BSP-owner-history"]["position_state"] == "CLOSED_TP1"
    for signal_id in ("BSP-duplicate-1", "BSP-duplicate-2"):
        row = by_id[signal_id]
        assert row["position_state"] == "CLOSED_DUPLICATE_OWNER_RECONCILIATION"
        assert row["duplicate_owner_reconciliation_at"] == "2026-09-23T09:00:00Z"
        assert row["duplicate_owner_reconciliation_reason"] == (
            "HISTORICAL_ADMISSION_WHILE_SYMBOL_OWNER_ACTIVE"
        )
        assert not mod.position_is_active(row)
    assert runner_mod._duplicate_open_symbols(updated) == {}






def test_p4_execution_price_prefers_binance_ask(runner_mod):
    price, source = runner_mod._execution_price_from_ticker(
        {"askPrice": "1.0123", "lastPrice": "1.0000"}
    )
    assert price == pytest.approx(1.0123)
    assert source == "BINANCE_SPOT_TICKER_ASK_PRICE"


def test_p4_execution_price_falls_back_to_last_only_when_ask_unavailable(runner_mod):
    price, source = runner_mod._execution_price_from_ticker(
        {"askPrice": "0", "lastPrice": "1.0000"}
    )
    assert price == pytest.approx(1.0)
    assert source == "BINANCE_SPOT_TICKER_LAST_PRICE_FALLBACK"
    with pytest.raises(ValueError, match="EXECUTION_GEOMETRY_MARKET_PRICE_INVALID"):
        runner_mod._execution_price_from_ticker({"askPrice": "0", "lastPrice": "0"})


def test_execution_geometry_rejects_three_percent_stale_entry_without_rebase(mod):
    geometry = mod.evaluate_execution_geometry(
        execution_price=1.03,
        entry_reference=1.0,
        invalid_below=0.97,
        targets=[{"level": 1, "price": 1.08}],
    )
    assert geometry["passed"] is False
    assert geometry["reasons"] == ["EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED"]
    assert geometry["maximum_entry_drift_pct"] == 3.0
    assert geometry["acceptance_checks"]["ENTRY_DISTANCE_OK"] is False
    assert geometry["acceptance_checks"]["ANTI_CHASE_OK"] is False
    assert geometry["planned_tp1_rr"] == pytest.approx(8.0 / 3.0)
    assert geometry["effective_tp1_rr"] == pytest.approx(5.0 / 6.0)
    assert geometry["reward_retention_pct"] == pytest.approx(60.6796116505)
    assert geometry["risk_expansion_ratio"] == pytest.approx(1.941747572815534)


def test_execution_geometry_rejects_when_tp1_net_after_two_market_fees_is_below_one_percent(mod):
    geometry = mod.evaluate_execution_geometry(
        execution_price=1.01,
        entry_reference=1.0,
        invalid_below=0.95,
        targets=[{"level": 1, "price": 1.015}],
    )
    assert geometry["passed"] is False
    assert geometry["reasons"] == ["EXECUTION_TP1_NET_BELOW_MINIMUM"]
    assert geometry["entry_drift_pct"] == pytest.approx(1.0)
    assert geometry["gross_tp1_return_pct"] == pytest.approx(0.4950495049504955)
    assert geometry["net_tp1_return_pct"] == pytest.approx(0.2945544554455497)
    assert geometry["estimated_total_market_fee_pct"] == pytest.approx(0.2004950495049505)
    assert geometry["market_buy_fee_rate"] == pytest.approx(0.001)
    assert geometry["market_sell_fee_rate"] == pytest.approx(0.001)
    assert geometry["acceptance_checks"] == {
        "ENTRY_DISTANCE_OK": True,
        "TP1_NET_OK": False,
        "TP1_EDGE_OK": True,
        "EFFECTIVE_RR_OK": True,
        "ANTI_CHASE_OK": True,
        "CURRENT_RESISTANCE_OK": False,
    }
    assert geometry["minimum_net_tp1_return_pct"] == pytest.approx(1.0)
    assert geometry["gross_edge_hard_gate"] is False
    assert geometry["effective_rr_hard_gate"] is False
    assert geometry["slippage_allowance_pct"] == pytest.approx(2.0)




def test_p4_dodo_good_execution_geometry_stays_actionable(mod):
    geometry = mod.evaluate_execution_geometry(
        execution_price=0.02181,
        entry_reference=0.02132,
        invalid_below=0.02123039,
        targets=[{"level": 1, "price": 0.02307}],
    )
    assert geometry["passed"] is True
    assert geometry["gross_tp1_return_pct"] == pytest.approx(5.777166437414039)
    assert geometry["net_tp1_return_pct"] == pytest.approx(5.571389270976635)
    assert geometry["effective_tp1_rr"] == pytest.approx(2.173875536999013)
    assert all(geometry["acceptance_checks"].values())
    assert geometry["minimum_tp1_edge_pct"] == 0.0
    assert geometry["minimum_tp1_rr"] == 0.0
    assert geometry["minimum_net_tp1_return_pct"] == 1.0
    assert geometry["slippage_allowance_pct"] == pytest.approx(0.701688555347088)


def test_p4_current_trx_passes_when_net_tp1_is_above_one_percent_despite_low_rr(mod):
    geometry = mod.evaluate_execution_geometry(
        execution_price=0.3596,
        entry_reference=0.3512,
        invalid_below=0.3389874,
        targets=[{"level": 1, "price": 0.364}],
    )
    assert geometry["entry_drift_pct"] == pytest.approx(2.3917995444191265)
    assert geometry["gross_tp1_return_pct"] == pytest.approx(1.2235817575083408)
    assert geometry["net_tp1_return_pct"] == pytest.approx(1.022358175750837)
    assert geometry["effective_tp1_rr"] == pytest.approx(0.2134616871549563)
    assert geometry["acceptance_checks"]["ENTRY_DISTANCE_OK"] is True
    assert geometry["acceptance_checks"]["ANTI_CHASE_OK"] is True
    assert geometry["acceptance_checks"]["TP1_NET_OK"] is True
    assert geometry["acceptance_checks"]["EFFECTIVE_RR_OK"] is True
    assert geometry["acceptance_checks"]["CURRENT_RESISTANCE_OK"] is True
    assert geometry["effective_rr_hard_gate"] is False
    assert geometry["passed"] is True
    assert geometry["reasons"] == []


def test_p4_bmt_fails_net_one_percent_but_nil_passes(mod):
    bmt = mod.evaluate_execution_geometry(
        execution_price=0.03004,
        entry_reference=0.02992,
        invalid_below=0.0292,
        targets=[{"level": 1, "price": 0.03023}],
    )
    assert bmt["net_tp1_return_pct"] == pytest.approx(0.43185752330227045)
    assert bmt["passed"] is False
    assert bmt["reasons"] == ["EXECUTION_TP1_NET_BELOW_MINIMUM"]

    nil = mod.evaluate_execution_geometry(
        execution_price=0.08726,
        entry_reference=0.08511,
        invalid_below=0.08438879,
        targets=[{"level": 1, "price": 0.08843}],
    )
    assert nil["net_tp1_return_pct"] == pytest.approx(1.1394797157918801)
    assert nil["effective_tp1_rr"] < 2.0
    assert nil["effective_rr_hard_gate"] is False
    assert nil["passed"] is True


def test_p4_exact_net_one_percent_boundary_uses_two_market_fees(mod):
    # Solve gross ratio from net = gross*(1-sell_fee) - 1 - buy_fee.
    gross_ratio_for_net_1pct = (1.0 + 0.001 + 0.01) / (1.0 - 0.001)
    passing = mod.evaluate_execution_geometry(
        execution_price=100.0,
        entry_reference=100.0,
        invalid_below=95.0,
        targets=[{"level": 1, "price": 100.0 * gross_ratio_for_net_1pct}],
    )
    assert passing["net_tp1_return_pct"] == pytest.approx(1.0)
    assert passing["passed"] is True

    failing = mod.evaluate_execution_geometry(
        execution_price=100.0,
        entry_reference=100.0,
        invalid_below=95.0,
        targets=[{"level": 1, "price": 100.0 * (gross_ratio_for_net_1pct - 0.00001)}],
    )
    assert failing["net_tp1_return_pct"] < 1.0
    assert failing["passed"] is False
    assert failing["reasons"] == ["EXECUTION_TP1_NET_BELOW_MINIMUM"]


def test_first_forward_fill_is_rejected_when_entry_drift_requires_rebase(mod):
    row = _row("BSP-exec-drift-reject", "2026-09-23T00:01:00Z")
    row["plan"]["entry_plan"]["entry_reference"] = 1.0
    row["plan"]["invalidation"]["structural_price"] = 0.97
    row["plan"]["targets"] = [{"level": 1, "price": 1.08, "return_pct": 8.0, "rr": 2.6666667}]
    row["plan_hash"] = _sha(row["plan"])
    signal = mod.make_paper_signal(row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC))
    rejected = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.031, "high": 1.04, "low": 1.03, "close": 1.035,
    })
    assert rejected["state"] == "EXECUTION_REJECTED"
    assert rejected["fill_at"] is None
    assert "EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED" in rejected["execution_rejection_reasons"]


def test_execution_geometry_rejects_stale_consumed_plan(mod):
    geometry = mod.evaluate_execution_geometry(
        execution_price=0.1710,
        entry_reference=0.1642,
        invalid_below=0.1612,
        targets=[{"level": 1, "price": 0.1708, "return_pct": 4.02, "rr": 2.20}],
    )
    assert geometry["passed"] is False
    assert geometry["reasons"] == ["EXECUTION_TP1_CONSUMED"]


def test_first_forward_fill_is_rejected_when_target_consumed(mod):
    row = _row("BSP-exec-reject", "2026-09-23T00:01:00Z")
    row["plan"]["entry_plan"]["entry_reference"] = 0.1642
    row["plan"]["invalidation"]["structural_price"] = 0.1612
    row["plan"]["targets"] = [
        {"level": 1, "price": 0.1708, "return_pct": 4.02, "rr": 2.20}
    ]
    row["plan_hash"] = _sha(row["plan"])
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC)
    )
    rejected = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 0.1710,
        "high": 0.1711,
        "low": 0.1709,
        "close": 0.1710,
    })
    assert rejected["state"] == "EXECUTION_REJECTED"
    assert rejected["fill_at"] is None
    assert rejected["fill_price"] is None
    assert rejected["position_state"] == "CLOSED_EXECUTION_REJECTED"
    assert rejected["execution_rejected_price"] == 0.1710
    assert "EXECUTION_TP1_CONSUMED" in rejected["execution_rejection_reasons"]
    assert not mod.position_is_active(rejected)


def run_all(repo_root: Path):
    module_path = repo_root / "screener_v33" / "spot_v4" / "canonical_signal_dev_paper_v1.py"
    runner_path = repo_root / "scripts" / "spot_v4_canonical_signal_dev_paper_v1.py"

    spec = importlib.util.spec_from_file_location("canonical_signal_dev_paper_v1_tested", module_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # Ensure the runner imports the exact module under test rather than the
    # production APP_ROOT copy that it deliberately prefers at runtime.
    sys.modules["screener_v33.spot_v4.canonical_signal_dev_paper_v1"] = mod

    spec2 = importlib.util.spec_from_file_location("canonical_signal_dev_runner_tested", runner_path)
    assert spec2 and spec2.loader
    runner_mod = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(runner_mod)

    test_baseline_blocks_retroactive(mod)
    test_post_activation_new_ready_only(mod)
    test_plan_hash_fail_closed(mod)
    test_paper_signal_uses_canonical_geometry(mod)
    with tempfile.TemporaryDirectory() as d:
        test_presentation_revision_refresh_is_active_only(runner_mod, mod, Path(d))
    test_signal_dev_lifecycle_headers_are_semantically_distinct(runner_mod, mod)
    test_execution_geometry_rejects_stale_consumed_plan(mod)
    test_first_forward_fill_is_rejected_when_target_consumed(mod)
    test_conservative_same_bar_invalid_first(mod)
    test_full_tp1_closes_position_but_keeps_observation(mod)
    test_economic_close_event_uses_first_causal_close(mod)
    with tempfile.TemporaryDirectory() as d:
        test_historical_economic_close_reconciliation_repairs_overwritten_state(
            runner_mod, mod, Path(d)
        )
    test_pre_tp1_failure_30m_closes_paper_exposure(mod)
    test_pre_tp1_failure_60m_closes_low_progress(mod)
    test_pre_tp1_failure_does_not_cut_meaningful_progress(mod)
    test_pre_tp1_failure_policy_is_forward_only(mod)
    test_pre_tp1_stall_after_progress_180m_closes(mod)
    test_pre_tp1_stall_180m_keeps_strong_or_not_given_back(mod)
    with tempfile.TemporaryDirectory() as d:
        test_open_position_policy_migration_v2(runner_mod, mod, Path(d))
    with tempfile.TemporaryDirectory() as d:
        test_historical_duplicate_owner_reconciliation_closes_all_current_violations(
            runner_mod, mod, Path(d)
        )
    test_active_symbol_owner_becomes_trigger_only(runner_mod, mod)
    with tempfile.TemporaryDirectory() as d:
        test_existing_telegram_surface_and_no_generic_route(mod, runner_mod, Path(d))
    with tempfile.TemporaryDirectory() as d:
        test_trigger_evaluation_forward_outcomes(runner_mod, mod, Path(d))
    with tempfile.TemporaryDirectory() as d:
        test_trigger_evaluation_excludes_pre_activation_baseline(runner_mod, Path(d))


if __name__ == "__main__":
    run_all(Path(__file__).resolve().parents[1])
    print("PHASE9_SIGNAL_DEV_TARGETED_TESTS=24/24 PASS")


def test_s10_telegram_cutover_blocks_pre_cutover_unmapped_signal(
    runner_mod, mod, tmp_path, monkeypatch
):
    cutover_at = datetime(2026, 10, 26, 10, 0, tzinfo=UTC)
    cutover = runner_mod._ensure_telegram_cutover(
        tmp_path,
        activated_at=cutover_at,
        baseline_signal_count=93,
    )
    assert cutover["historical_backfill"] is False
    assert cutover["legacy_message_adoption"] is False

    signal = mod.make_paper_signal(
        _row("BSP-pre-cutover", "2026-10-26T09:00:00Z"),
        admitted_at=datetime(2026, 10, 26, 9, 5, tzinfo=UTC),
    )
    monkeypatch.setattr(runner_mod, "_S8_TRUSTED_ROOT", Path("/trusted"))
    monkeypatch.setattr(runner_mod, "_public_signal_id", lambda *_: "BS#900123456")
    monkeypatch.setattr(
        runner_mod,
        "_explicit_route",
        lambda *_: {"chat_id": "-1001", "message_thread_id": 77},
    )

    called = {"network": 0}

    def should_not_send(*args, **kwargs):
        called["network"] += 1
        raise AssertionError("pre-cutover signal must not reach Telegram broker")

    monkeypatch.setattr(runner_mod, "_s8_telegram_post", should_not_send)
    out = runner_mod._telegram_delivery(
        tmp_path, signal, telegram_mode="live"
    )
    assert out["action"] == "NOOP_PRE_CUTOVER_NOT_BROKER_OWNED"
    assert called["network"] == 0


def test_s10_telegram_cutover_allows_post_cutover_signal_with_existing_text(
    runner_mod, mod, tmp_path, monkeypatch
):
    cutover_at = datetime(2026, 10, 26, 10, 0, tzinfo=UTC)
    cutover = runner_mod._ensure_telegram_cutover(
        tmp_path,
        activated_at=cutover_at,
        baseline_signal_count=93,
    )
    signal = mod.make_paper_signal(
        _row("BSP-post-cutover", "2026-10-26T10:01:00Z"),
        admitted_at=datetime(2026, 10, 26, 10, 2, tzinfo=UTC),
    )
    monkeypatch.setattr(runner_mod, "_S8_TRUSTED_ROOT", Path("/trusted"))
    monkeypatch.setattr(runner_mod, "_public_signal_id", lambda *_: "BS#900123457")
    monkeypatch.setattr(
        runner_mod,
        "_explicit_route",
        lambda *_: {"chat_id": "-1001", "message_thread_id": 77},
    )

    calls = []

    class Response:
        ok = True
        status_code = 200

        @staticmethod
        def json():
            return {"ok": True, "result": {"message_id": 888}}

    def fake_post(operation, payload, token, *, delivery_key=None):
        calls.append((operation, payload, token, delivery_key))
        return Response()

    monkeypatch.setattr(runner_mod, "_s8_telegram_post", fake_post)
    out = runner_mod._telegram_delivery(
        tmp_path, signal, telegram_mode="live"
    )
    assert out["action"] == "SEND_SIGNAL_DEV"
    assert len(calls) == 1
    operation, payload, token, delivery_key = calls[0]
    assert operation == "sendMessage"
    assert token == ""
    assert delivery_key and len(delivery_key) == 64
    assert payload["text"].startswith(
        "🔥 <b>SIGNAL BARU · DEV/PAPER BS#900123457</b>"
    )
    assert "📘 <b>PAPER TRADE · SIAP ENTRY</b>" in payload["text"]
    assert "Jalur: <b>N/A</b>" in payload["text"]
    assert "Plan Authority: <b>CANONICAL BS READY</b>" in payload["text"]

    messages = json.loads((tmp_path / "telegram" / "messages.json").read_text())
    stored = messages["messages"]["BSP-post-cutover"]
    assert stored["broker_owned"] is True
    assert stored["broker_cutover_at"] == cutover["activated_at"]


def test_s10_existing_lane_wording_is_preserved_fast_medium_swing(
    runner_mod, mod
):
    for lane in ("FAST", "MEDIUM", "SWING"):
        row = _row(f"BSP-{lane}", "2026-10-26T10:01:00Z")
        row["plan"]["lane"] = lane
        row["plan_hash"] = _sha(row["plan"])
        signal = mod.make_paper_signal(
            row,
            admitted_at=datetime(2026, 10, 26, 10, 2, tzinfo=UTC),
        )
        text = runner_mod._dev_text(signal, f"BS#900{lane}")
        assert f"Jalur: <b>{lane}</b>" in text
        assert "INTRADAY" not in text
        assert "TRIGGER TF" not in text
        assert "ANTI-CHASE" not in text


def test_s10_pre_cutover_legacy_mapping_is_not_adopted_by_s8_broker(
    runner_mod, mod, tmp_path, monkeypatch
):
    runner_mod._ensure_telegram_cutover(
        tmp_path,
        activated_at=datetime(2026, 10, 26, 10, 0, tzinfo=UTC),
        baseline_signal_count=93,
    )
    signal = mod.make_paper_signal(
        _row("BSP-legacy-map", "2026-10-26T09:00:00Z"),
        admitted_at=datetime(2026, 10, 26, 9, 5, tzinfo=UTC),
    )
    monkeypatch.setattr(runner_mod, "_S8_TRUSTED_ROOT", Path("/trusted"))
    monkeypatch.setattr(runner_mod, "_public_signal_id", lambda *_: "BS#900000001")
    monkeypatch.setattr(
        runner_mod,
        "_explicit_route",
        lambda *_: {"chat_id": "-1001", "message_thread_id": 77},
    )
    (tmp_path / "telegram").mkdir(parents=True, exist_ok=True)
    messages = runner_mod._messages(tmp_path)
    messages["messages"]["BSP-legacy-map"] = {
        "message_id": 19457,
        "chat_id": "-1001",
        "message_thread_id": 77,
        "public_signal_id": "BS#900000001",
        "presentation_model": runner_mod.PRESENTATION_MODEL,
        "lifecycle_signature": ["READY", 0, None],
        "plan_hash": signal["plan_hash"],
        "created_at": "2026-10-11T17:30:49Z",
    }
    runner_mod._atomic_json(runner_mod._messages_path(tmp_path), messages)

    monkeypatch.setattr(
        runner_mod,
        "_s8_telegram_post",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("legacy mapping must not be edited by S8 broker")
        ),
    )
    out = runner_mod._telegram_delivery(
        tmp_path, signal, telegram_mode="live", force=True
    )
    assert out["action"] == "NOOP_PRE_CUTOVER_NOT_BROKER_OWNED"


def test_s10_old_ready_admitted_after_cutover_still_does_not_send(
    runner_mod, mod, tmp_path, monkeypatch
):
    runner_mod._ensure_telegram_cutover(
        tmp_path,
        activated_at=datetime(2026, 10, 26, 10, 0, tzinfo=UTC),
        baseline_signal_count=93,
    )
    signal = mod.make_paper_signal(
        _row("BSP-old-ready-late-admit", "2026-10-26T09:59:00Z"),
        admitted_at=datetime(2026, 10, 26, 10, 2, tzinfo=UTC),
    )
    monkeypatch.setattr(runner_mod, "_S8_TRUSTED_ROOT", Path("/trusted"))
    monkeypatch.setattr(runner_mod, "_public_signal_id", lambda *_: "BS#900123458")
    monkeypatch.setattr(
        runner_mod,
        "_explicit_route",
        lambda *_: {"chat_id": "-1001", "message_thread_id": 77},
    )
    monkeypatch.setattr(
        runner_mod,
        "_s8_telegram_post",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("pre-cutover canonical READY must not be backfilled")
        ),
    )
    out = runner_mod._telegram_delivery(
        tmp_path, signal, telegram_mode="live"
    )
    assert out["action"] == "NOOP_PRE_CUTOVER_NOT_BROKER_OWNED"


def _activate_fast_runner(mod, signal_id="BSP-runner-v2"):
    signal = mod.make_paper_signal(
        _standard_runner_row(signal_id),
        admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC),
    )
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:02:00Z",
        "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0,
    })
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:03:00Z",
        "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05,
    })
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:04:00Z",
        "open": 1.05, "high": 1.11, "low": 1.04, "close": 1.10,
    })
    return signal


def test_runner_v2_forward_upgrade_starts_at_tp2_floor_and_preserves_plan_hash(mod):
    signal = _activate_fast_runner(mod)
    original_hash = signal["plan_hash"]
    assert mod.position_state(signal) == "RUNNER_ACTIVE_20"
    assert signal["runner_management_policy_id"] == "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2"
    assert signal["runner_activated_at"] == "2026-09-23T00:04:00Z"
    assert signal["runner_invalidation_price"] == pytest.approx(1.10)
    assert signal["runner_invalidation_source"] == "TP2_LOCK"
    assert signal["runner_structure_timeframe"] == "5m"
    assert signal["runner_max_hold_until"] == "2026-09-23T04:04:00Z"
    assert signal["plan_hash"] == original_hash
    assert signal["canonical_plan"]["exit_plan"]["runner_exit_policy_id"] == "STRUCTURAL_INVALIDATION_ONLY_V1"


def test_runner_v2_retires_initial_invalidation_after_tp2(mod):
    signal = _activate_fast_runner(mod)
    # Extreme wick through the original entry invalidation must no longer close
    # the runner. Runner exit is confirmed on its closed management timeframe.
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T00:05:00Z",
        "open": 1.10, "high": 1.12, "low": 0.90, "close": 1.11,
    })
    assert signal["invalid_at"] is None
    assert mod.position_state(signal) == "RUNNER_ACTIVE_20"
    assert signal["invalid_below"] == pytest.approx(0.975)


def test_runner_v2_fresh_structure_only_and_monotonic_ratchet(mod):
    signal = _activate_fast_runner(mod)
    stale = mod.apply_runner_structure(signal, {
        "timeframe": "5m",
        "closed_bar_at": "2026-09-23T00:10:00Z",
        "close": 1.14,
        "structural_invalid_long": 1.12,
        "support_available_at": "2026-09-23T00:03:00Z",
    })
    assert stale["runner_invalidation_price"] == pytest.approx(1.10)
    assert stale["runner_invalidation_source"] == "TP2_LOCK"

    raised = mod.apply_runner_structure(stale, {
        "timeframe": "5m",
        "closed_bar_at": "2026-09-23T00:15:00Z",
        "close": 1.15,
        "structural_invalid_long": 1.12,
        "support_available_at": "2026-09-23T00:09:59Z",
    })
    assert raised["runner_invalidation_previous_price"] == pytest.approx(1.10)
    assert raised["runner_invalidation_price"] == pytest.approx(1.12)
    assert raised["runner_invalidation_source"] == "FRESH_CONFIRMED_STRUCTURE"

    lower = mod.apply_runner_structure(raised, {
        "timeframe": "5m",
        "closed_bar_at": "2026-09-23T00:20:00Z",
        "close": 1.16,
        "structural_invalid_long": 1.105,
        "support_available_at": "2026-09-23T00:19:59Z",
    })
    assert lower["runner_invalidation_price"] == pytest.approx(1.12)


def test_runner_v2_closed_management_bar_exits_residual_20_percent(mod):
    signal = _activate_fast_runner(mod)
    signal = mod.apply_runner_structure(signal, {
        "timeframe": "5m",
        "closed_bar_at": "2026-09-23T00:10:00Z",
        "close": 1.11,
        "structural_invalid_long": 1.12,
        "support_available_at": "2026-09-23T00:09:59Z",
    })
    assert signal["runner_invalidation_price"] == pytest.approx(1.12)
    assert signal["runner_exit_reason"] == "RUNNER_STRUCTURAL_INVALIDATION"
    assert signal["position_state"] == "CLOSED_RUNNER"
    accounting = mod.paper_position_accounting(signal)
    assert accounting["realized_fraction"] == pytest.approx(1.0)
    assert accounting["remaining_fraction"] == pytest.approx(0.0)


def test_runner_v2_fast_max_hold_exits_at_four_hours(mod):
    signal = _activate_fast_runner(mod)
    signal = mod.apply_bar(signal, {
        "open_time": "2026-09-23T04:04:00Z",
        "open": 1.20, "high": 1.21, "low": 1.19, "close": 1.20,
    })
    assert signal["runner_exit_reason"] == "RUNNER_MAX_HOLD_EXPIRED"
    assert signal["position_state"] == "CLOSED_RUNNER"
    assert signal["position_closed_at"] == "2026-09-23T04:04:00Z"


def test_runner_v2_medium_no_overnight_and_swing_30d_deadlines(mod):
    medium_row = _standard_runner_row("BSP-medium-runner")
    medium_row["plan"]["lane"] = "MEDIUM"
    medium_row["plan_hash"] = _sha(medium_row["plan"])
    medium = mod.make_paper_signal(
        medium_row, admitted_at=datetime(2026, 9, 23, 16, 48, tzinfo=UTC)
    )
    medium["first_hit_at"]["TP2"] = "2026-09-23T16:50:00Z"  # 23:50 WIB
    medium["fill_at"] = "2026-09-23T16:48:00Z"
    medium["fill_price"] = 1.0
    medium["state"] = "RUNNER_ACTIVE"
    medium = mod.initialize_runner_management(medium)
    assert medium["runner_structure_timeframe"] == "1h"
    assert medium["runner_max_hold_until"] == "2026-09-23T17:00:00Z"

    swing_row = _standard_runner_row("BSP-swing-runner")
    swing_row["plan"]["lane"] = "SWING"
    swing_row["plan_hash"] = _sha(swing_row["plan"])
    swing = mod.make_paper_signal(
        swing_row, admitted_at=datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    )
    swing["first_hit_at"]["TP2"] = "2026-09-23T01:00:00Z"
    swing["fill_at"] = "2026-09-23T00:00:00Z"
    swing["fill_price"] = 1.0
    swing["state"] = "RUNNER_ACTIVE"
    swing = mod.initialize_runner_management(swing)
    assert swing["runner_structure_timeframe"] == "4h"
    assert swing["runner_higher_timeframe_guard"] == "1d"
    assert swing["runner_max_hold_until"] == "2026-10-23T01:00:00Z"


def _standard_runner_v2_row(signal_id="BSP-standard-v2", ready_at="2026-09-23T00:01:00Z"):
    row = _standard_runner_row(signal_id, ready_at)
    plan = deepcopy(row["plan"])
    plan["exit_plan"].update({
        "runner_exit_policy_id": "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2",
        "runner_structure_timeframe": "5m",
        "runner_higher_timeframe_guard": None,
        "runner_invalidation_floor_target_level": 2,
        "runner_invalidation_fresh_after_activation": True,
        "runner_invalidation_ratchet": "NON_DECREASING_LONG",
        "runner_close_confirmation": "CLOSED_RUNNER_TIMEFRAME_BAR",
        "runner_max_hold_mode": "ELAPSED",
        "runner_max_hold_seconds": 4 * 60 * 60,
        "runner_timezone": "Asia/Jakarta",
        "stop_management_policy_id": "RUNNER_FRESH_STRUCTURE_RATCHET_V2",
    })
    row["plan"] = plan
    row["plan_hash"] = _sha(plan)
    return row


def test_runner_v2_ready_plan_validates_in_paper(mod):
    row = _standard_runner_v2_row()
    ok, failures = mod.validate_ready_row(row)
    assert ok is True
    assert failures == []
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 9, 23, 0, 2, tzinfo=UTC)
    )
    assert signal["canonical_plan"]["exit_plan"]["runner_exit_policy_id"] == "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2"


def test_runner_structure_evidence_bridge_uses_existing_snr_and_closed_frame(
    runner_mod, mod, monkeypatch
):
    import pandas as pd

    signal = _activate_fast_runner(mod, "BSP-evidence-bridge")
    frame = pd.DataFrame([{
        "open_time": pd.Timestamp("2026-09-23T00:05:00Z"),
        "close_time": pd.Timestamp("2026-09-23T00:09:59Z"),
        "open": 1.12, "high": 1.16, "low": 1.11, "close": 1.15,
        "volume": 1.0, "quote_volume": 1.0,
    }])

    class FakeClient:
        def get_klines(self, symbol, interval, limit, as_of=None):
            assert symbol == "AAAUSDT"
            assert interval == "5m"
            return frame.copy()

    monkeypatch.setattr(
        runner_mod.snr,
        "build_zones_for_frame",
        lambda *args, **kwargs: {"available": True, "timeframe": "5m", "atr": 0.01, "zones": []},
    )
    monkeypatch.setattr(
        runner_mod.snr,
        "recompute_support_resistance",
        lambda *args, **kwargs: {
            "structural_invalid": 1.12,
            "nearest_support": {
                "available_at": "2026-09-23T00:08:00Z",
                "origin_at": "2026-09-23T00:06:00Z",
                "method": "PIVOT",
            },
        },
    )
    evidence = runner_mod._runner_structure_evidence(
        client=FakeClient(),
        signal=signal,
        now=datetime(2026, 9, 23, 0, 10, tzinfo=UTC),
    )
    assert evidence["timeframe"] == "5m"
    assert evidence["closed_bar_at"].startswith("2026-09-23T00:09:59")
    assert evidence["structural_invalid_long"] == pytest.approx(1.12)
    assert evidence["support_available_at"] == "2026-09-23T00:08:00Z"


def test_runner_v2_telegram_ready_declares_60_20_20_and_lane_rule(runner_mod, mod):
    signal = mod.make_paper_signal(
        _standard_runner_v2_row("BSP-runner-ready-text", "2026-10-26T10:01:00Z"),
        admitted_at=datetime(2026, 10, 26, 10, 2, tzinfo=UTC),
    )
    text = runner_mod._dev_text(signal, "BS#900200001")
    assert "TP1: <b>60%</b> | TP2: <b>20%</b> | Runner: <b>20%</b>" in text
    assert "Runner: <b>AKTIF SETELAH TP2</b>" in text
    assert "TF Runner: <b>5M</b>" in text
    assert "Max hold: <b>4 JAM SEJAK TP2</b>" in text


def test_runner_v2_telegram_active_shows_protection_source_deadline_and_ratchet(runner_mod, mod):
    row = _standard_runner_v2_row("BSP-runner-active-text", "2026-10-26T10:01:00Z")
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 10, 26, 10, 2, tzinfo=UTC)
    )
    for bar in (
        {"open_time": "2026-10-26T10:02:00Z", "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0},
        {"open_time": "2026-10-26T10:03:00Z", "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05},
        {"open_time": "2026-10-26T10:04:00Z", "open": 1.05, "high": 1.11, "low": 1.04, "close": 1.10},
    ):
        signal = mod.apply_bar(signal, bar)
    signal = mod.apply_runner_structure(signal, {
        "timeframe": "5m",
        "closed_bar_at": "2026-10-26T10:10:00Z",
        "close": 1.15,
        "structural_invalid_long": 1.12,
        "support_available_at": "2026-10-26T10:09:59Z",
    })
    text = runner_mod._dev_text(signal, "BS#900200002")
    assert "🏃 <b>RUNNER 20% AKTIF</b>" in text
    assert "Proteksi: <code>1.12</code>" in text
    assert "Sumber: <b>STRUKTUR 5M TERKONFIRMASI</b>" in text
    assert "Proteksi sebelumnya: <code>1.1</code>" in text
    assert "TF proteksi: <b>5M</b>" in text
    assert "Max hold: <b>4 JAM SEJAK TP2</b>" in text
    assert "Batas waktu:" in text


def test_runner_v2_telegram_closed_runner_has_human_exit_reason(runner_mod, mod):
    row = _standard_runner_v2_row("BSP-runner-closed-text", "2026-10-26T10:01:00Z")
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 10, 26, 10, 2, tzinfo=UTC)
    )
    for bar in (
        {"open_time": "2026-10-26T10:02:00Z", "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0},
        {"open_time": "2026-10-26T10:03:00Z", "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05},
        {"open_time": "2026-10-26T10:04:00Z", "open": 1.05, "high": 1.11, "low": 1.04, "close": 1.10},
        {"open_time": "2026-10-26T14:04:00Z", "open": 1.20, "high": 1.21, "low": 1.19, "close": 1.20},
    ):
        signal = mod.apply_bar(signal, bar)
    assert signal["position_state"] == "CLOSED_RUNNER"
    text = runner_mod._dev_text(signal, "BS#900200003")
    assert "RUNNER 20% DITUTUP · MAX HOLD" in text
    assert "Alasan: <b>BATAS WAKTU TERCAPAI</b>" in text
    assert "Harga exit: <code>1.2</code>" in text
    assert "Final: <b>100% REALIZED</b> | Sisa: <b>0%</b>" in text


def test_runner_v2_protection_change_edits_same_telegram_message(
    runner_mod, mod, tmp_path, monkeypatch
):
    runner_mod._ensure_telegram_cutover(
        tmp_path,
        activated_at=datetime(2026, 10, 26, 10, 0, tzinfo=UTC),
        baseline_signal_count=93,
    )
    row = _standard_runner_v2_row("BSP-runner-same-message", "2026-10-26T10:01:00Z")
    signal = mod.make_paper_signal(
        row, admitted_at=datetime(2026, 10, 26, 10, 2, tzinfo=UTC)
    )
    monkeypatch.setattr(runner_mod, "_S8_TRUSTED_ROOT", Path("/trusted"))
    monkeypatch.setattr(runner_mod, "_public_signal_id", lambda *_: "BS#900200004")
    monkeypatch.setattr(
        runner_mod,
        "_explicit_route",
        lambda *_: {"chat_id": "-1001", "message_thread_id": 77},
    )
    calls = []

    class Response:
        ok = True
        status_code = 200

        @staticmethod
        def json():
            return {"ok": True, "result": {"message_id": 888}}

    def fake_post(operation, payload, token, *, delivery_key=None):
        calls.append((operation, payload, delivery_key))
        return Response()

    monkeypatch.setattr(runner_mod, "_s8_telegram_post", fake_post)

    sent = runner_mod._telegram_delivery(tmp_path, signal, telegram_mode="live")
    assert sent["action"] == "SEND_SIGNAL_DEV"
    assert sent["message_id"] == 888

    for bar in (
        {"open_time": "2026-10-26T10:02:00Z", "open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0},
        {"open_time": "2026-10-26T10:03:00Z", "open": 1.0, "high": 1.06, "low": 0.99, "close": 1.05},
        {"open_time": "2026-10-26T10:04:00Z", "open": 1.05, "high": 1.11, "low": 1.04, "close": 1.10},
    ):
        signal = mod.apply_bar(signal, bar)

    activated = runner_mod._telegram_delivery(tmp_path, signal, telegram_mode="live")
    assert activated["action"] == "EDIT_SIGNAL_DEV"
    assert activated["message_id"] == 888

    raised = mod.apply_runner_structure(signal, {
        "timeframe": "5m",
        "closed_bar_at": "2026-10-26T10:10:00Z",
        "close": 1.15,
        "structural_invalid_long": 1.12,
        "support_available_at": "2026-10-26T10:09:59Z",
    })
    edited = runner_mod._telegram_delivery(tmp_path, raised, telegram_mode="live")
    assert edited["action"] == "EDIT_SIGNAL_DEV"
    assert edited["message_id"] == 888
    assert calls[0][0] == "sendMessage"
    assert calls[1][0] == "editMessageText"
    assert calls[1][1]["message_id"] == 888
    assert calls[2][0] == "editMessageText"
    assert calls[2][1]["message_id"] == 888
    assert "Proteksi: <code>1.12</code>" in calls[2][1]["text"]

    saved = json.loads((tmp_path / "telegram" / "messages.json").read_text())
    stored = saved["messages"]["BSP-runner-same-message"]
    assert stored["message_id"] == 888
    assert stored["presentation_revision"] == runner_mod.PRESENTATION_REVISION
