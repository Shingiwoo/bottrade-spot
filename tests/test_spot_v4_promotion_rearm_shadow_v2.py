from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_promotion_rearm_shadow_v2.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_promotion_rearm_shadow_v2_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def gen(number: int, *, ready: bool, state: str = "NO_REPLAY", accepted: bool = False, **extra):
    row = {
        "generation_number": number,
        "strategy_ready_executable_shadow": ready,
        "ordered_tp1_replay": {"state": state},
        "persistent_acceptance": {"accepted_at": "2026-08-08T00:00:00+00:00"} if accepted else None,
        "trigger_valid": True,
        "execution_support": {"selected": {"source": "ACCEPTED_ROLE_REVERSAL_SUPPORT"}},
        "support_resistance": {
            "room_gate_pass": True,
            "support_maturity_gate_pass": True,
        },
        "smc": {"ready_direction_gate": {"passed": True}},
        "research_plan": {"state": "COUNTERFACTUAL_READY", "failures": []},
    }
    row.update(extra)
    return row


def report(symbol_rows):
    return {
        "model": "SYNTHETIC",
        "rows": [
            {"symbol": symbol, "generations": rows}
            for symbol, rows in symbol_rows.items()
        ],
    }


def test_baseline_ready_is_preserved_when_v1_replay_loses_it() -> None:
    r5 = report({"ZBTUSDT": [gen(1, ready=True, state="TP1_FIRST")]})
    v1 = report({"ZBTUSDT": [gen(1, ready=False, accepted=True)]})
    result = MOD.build_report(r5, v1)
    assert result["baseline"]["ready_generation_count"] == 1
    assert result["combined"]["ready_generation_count"] == 1
    assert result["combined"]["tp1_first_count"] == 1
    assert result["identity_audit"]["baseline_ready_dropped_count"] == 0


def test_v1_ready_is_additive_only_for_baseline_non_ready_generation() -> None:
    r5 = report({
        "TUTUSDT": [gen(1, ready=True, state="TP1_FIRST"), gen(2, ready=False)],
        "BICOUSDT": [gen(1, ready=False)],
    })
    v1 = report({
        "TUTUSDT": [gen(1, ready=True, state="STOP_FIRST", accepted=True), gen(2, ready=False, accepted=True)],
        "BICOUSDT": [gen(1, ready=True, state="TP1_FIRST", accepted=True)],
    })
    result = MOD.build_report(r5, v1)
    assert result["baseline"]["ready_generation_count"] == 1
    assert result["v4_new_ready_only"]["ready_generation_count"] == 1
    assert result["v4_new_ready_only"]["tp1_first_count"] == 1
    assert result["combined"]["ready_generation_count"] == 2
    assert result["combined"]["ready_symbol_count"] == 2
    assert result["identity_audit"]["v1_ready_already_baseline_ready_count"] == 1


def test_duplicate_v1_ready_does_not_replace_baseline_outcome() -> None:
    r5 = report({"HMSTRUSDT": [gen(3, ready=True, state="TP1_FIRST")]})
    v1 = report({"HMSTRUSDT": [gen(3, ready=True, state="STOP_FIRST", accepted=True)]})
    result = MOD.build_report(r5, v1)
    assert result["combined"]["tp1_first_count"] == 1
    assert result["combined"]["stop_first_count"] == 0
    assert result["v4_new_ready_only"]["ready_generation_count"] == 0


def test_blocker_attribution_reports_post_acceptance_gate_failures() -> None:
    r5 = report({"DODOUSDT": [gen(1, ready=False)]})
    blocked = gen(
        1,
        ready=False,
        accepted=True,
        trigger_valid=False,
        execution_support={"selected": None},
        support_resistance={"room_gate_pass": False, "support_maturity_gate_pass": False},
        smc={"ready_direction_gate": {"passed": False}},
        research_plan={"state": "COUNTERFACTUAL_NOT_READY", "failures": ["MODE_RISK_CAP_EXCEEDED", "LOCAL_CHASE_EXCEEDED"]},
        local_chase_pct=3.0,
        local_chase_limit_pct=2.5,
    )
    v1 = report({"DODOUSDT": [blocked]})
    result = MOD.build_report(r5, v1)
    combos = result["post_acceptance_blocker_audit"]["blocker_combinations"]
    assert result["post_acceptance_blocker_audit"]["accepted_non_ready_count"] == 1
    key = next(iter(combos))
    assert "TRIGGER" in key
    assert "SUPPORT" in key
    assert "ROOM" in key
    assert "SMC" in key
    assert "RISK" in key
    assert "CHASE" in key


def test_single_blocker_only_is_counted_separately() -> None:
    r5 = report({"NOMUSDT": [gen(1, ready=False)]})
    blocked = gen(1, ready=False, accepted=True, trigger_valid=False)
    v1 = report({"NOMUSDT": [blocked]})
    result = MOD.build_report(r5, v1)
    assert result["post_acceptance_blocker_audit"]["single_blocker_only"] == {"TRIGGER": 1}
