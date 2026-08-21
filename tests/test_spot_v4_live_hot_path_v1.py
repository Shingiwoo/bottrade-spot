from __future__ import annotations

from types import SimpleNamespace

import pytest

from screener_v33.spot_v4 import live_hot_path


def make_live(*, ready: bool = True, raise_after_replay: bool = False):
    calls = {"ordered": 0, "evaluate": 0}

    def ordered_replay(*args, **kwargs):
        calls["ordered"] += 1
        return {"state": "TP1_FIRST", "future_evidence": True}

    v3 = SimpleNamespace(ordered_replay=ordered_replay)
    v4 = SimpleNamespace(v3=v3)
    v5 = SimpleNamespace(v4=v4)
    v6 = SimpleNamespace(v5=v5)

    def evaluate_generation(*args, **kwargs):
        calls["evaluate"] += 1
        ordered = None
        if ready:
            ordered = v3.ordered_replay(symbol="TUTUSDT")
        if raise_after_replay:
            raise RuntimeError("boom")
        return {
            "strategy_ready_executable_shadow": ready,
            "research_plan": {
                "state": "COUNTERFACTUAL_READY" if ready else "BLOCKED",
                "risk_pct": 3.0,
                "rr_tp1": 1.5,
            },
            "support_resistance": {
                "room_gate_pass": True,
                "minimum_room_pct": 4.0,
            },
            "smc": {"ready_direction_gate": {"passed": True}},
            "ordered_tp1_replay": ordered,
        }

    r4 = SimpleNamespace(v6=v6, evaluate_generation=evaluate_generation)
    return SimpleNamespace(REPLAY=SimpleNamespace(r4=r4)), r4, v3, calls


def test_install_defers_future_outcome_but_preserves_ready_and_plan():
    live, r4, v3, calls = make_live(ready=True)
    historical_evaluate = r4.evaluate_generation
    historical_ordered = v3.ordered_replay

    historical = historical_evaluate()
    assert historical["strategy_ready_executable_shadow"] is True
    assert historical["ordered_tp1_replay"]["state"] == "TP1_FIRST"
    assert calls["ordered"] == 1

    live_hot_path.install(live)
    patched = r4.evaluate_generation()

    assert patched["strategy_ready_executable_shadow"] is historical["strategy_ready_executable_shadow"]
    assert patched["research_plan"] == historical["research_plan"]
    assert patched["support_resistance"] == historical["support_resistance"]
    assert patched["smc"] == historical["smc"]
    assert patched["ordered_tp1_replay"]["state"] == live_hot_path.DEFERRED_STATE
    assert patched["ordered_tp1_replay"]["outcome_used_for_qualification"] is False
    assert calls["ordered"] == 1
    assert v3.ordered_replay is historical_ordered


def test_non_ready_generation_does_not_invent_outcome_marker():
    live, r4, v3, calls = make_live(ready=False)
    original_ordered = v3.ordered_replay
    live_hot_path.install(live)

    result = r4.evaluate_generation()

    assert result["strategy_ready_executable_shadow"] is False
    assert result["ordered_tp1_replay"] is None
    assert calls["ordered"] == 0
    assert v3.ordered_replay is original_ordered


def test_install_is_idempotent():
    live, r4, _v3, calls = make_live(ready=True)
    live_hot_path.install(live)
    first = r4.evaluate_generation
    live_hot_path.install(live)
    second = r4.evaluate_generation

    assert first is second
    result = second()
    assert result["ordered_tp1_replay"]["state"] == live_hot_path.DEFERRED_STATE
    assert calls["evaluate"] == 1
    assert calls["ordered"] == 0


def test_underlying_ordered_replay_is_restored_when_evaluator_raises():
    live, r4, v3, _calls = make_live(ready=True, raise_after_replay=True)
    original_ordered = v3.ordered_replay
    live_hot_path.install(live)

    with pytest.raises(RuntimeError, match="boom"):
        r4.evaluate_generation()

    assert v3.ordered_replay is original_ordered


def test_status_contract_declares_performance_only_no_policy_change():
    status = live_hot_path.status_payload()
    assert status == {
        "model": live_hot_path.MODEL,
        "schema_version": live_hot_path.SCHEMA_VERSION,
        "execution_effect": "PERFORMANCE_ONLY",
        "ordered_outcome_replay_in_live_qualification": False,
        "paper_settlement_unchanged": True,
        "sequential_evaluator_required": True,
        "strategy_qualification_changed": False,
        "risk_policy_changed": False,
        "room_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
    }


def test_ready_result_contract_requires_deferred_marker():
    with pytest.raises(RuntimeError, match="LIVE_READY_OUTCOME_REPLAY_NOT_DEFERRED"):
        live_hot_path.assert_result_contract({
            "strategy_ready_executable_shadow": True,
            "ordered_tp1_replay": {"state": "TP1_FIRST"},
        })

    live_hot_path.assert_result_contract({
        "strategy_ready_executable_shadow": True,
        "ordered_tp1_replay": live_hot_path.deferred_outcome_marker(),
    })
