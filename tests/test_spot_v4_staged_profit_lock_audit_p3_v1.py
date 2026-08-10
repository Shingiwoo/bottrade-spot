from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_staged_profit_lock_audit_p3_v1.py"
spec = importlib.util.spec_from_file_location("spot_v4_p3_audit_test_dep", SCRIPT)
assert spec is not None and spec.loader is not None
MOD = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def payload(*, delta: float, outcome: str = "TP1_FIRST", state: str = "RUNNER_LOCK_EXIT", ambiguity: int = 0) -> dict:
    return {
        "scored": True,
        "canonical_outcome": outcome,
        "net_return_pct": 5.0 + delta,
        "benchmark_net_return_pct": 5.0,
        "delta_vs_full_tp1_benchmark_pct": delta,
        "runner_state": state,
        "same_bar_ambiguity_count": ambiguity,
    }


def row(deltas: dict[str, float], *, outcome: str = "TP1_FIRST") -> dict:
    return {
        "policies": {
            policy: payload(delta=deltas[policy], outcome=outcome)
            for policy in MOD.POLICIES
        }
    }


def test_policy_summary_keeps_all_frozen_policies_separate() -> None:
    rows = [row({policy: float(index + 1) for index, policy in enumerate(MOD.POLICIES)})]
    summary = MOD.summarize_policy_rows(rows)
    assert set(summary) == set(MOD.POLICIES)
    assert all(summary[policy]["scored_count"] == 1 for policy in MOD.POLICIES)


def test_policy_summary_counts_positive_and_negative_tp1_winner_deltas() -> None:
    rows = [
        row({policy: 2.0 for policy in MOD.POLICIES}),
        row({policy: -1.0 for policy in MOD.POLICIES}),
    ]
    summary = MOD.summarize_policy_rows(rows)
    for policy in MOD.POLICIES:
        assert summary[policy]["tp1_winner_positive_delta_count"] == 1
        assert summary[policy]["tp1_winner_negative_delta_count"] == 1


def test_stop_first_rows_remain_flat_against_benchmark_when_management_not_activated() -> None:
    rows = [row({policy: 0.0 for policy in MOD.POLICIES}, outcome="STOP_FIRST")]
    summary = MOD.summarize_policy_rows(rows)
    for policy in MOD.POLICIES:
        assert summary[policy]["total_delta_vs_benchmark_pct"] == 0.0
        assert summary[policy]["tp1_winner_scored_count"] == 0


def test_policy_summary_exposes_same_bar_ambiguity_without_hiding_it() -> None:
    rows = [{
        "policies": {
            policy: payload(delta=1.0, ambiguity=1 if policy == MOD.POLICIES[0] else 0)
            for policy in MOD.POLICIES
        }
    }]
    summary = MOD.summarize_policy_rows(rows)
    assert summary[MOD.POLICIES[0]]["same_bar_ambiguity_count"] == 1
    assert sum(summary[policy]["same_bar_ambiguity_count"] for policy in MOD.POLICIES) == 1
