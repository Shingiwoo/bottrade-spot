from __future__ import annotations

import json

from screener_v33.spot_v4.final_target_exit_plan_research_v1 import (
    FULL_TP1_POLICY_ID,
    STANDARD_EXIT_POLICY_ID,
    UPSTREAM_MODEL,
    _exit_policy,
    build_target_exit_registry,
    full_exit_strategy_ids,
    load_exit_policy_config,
)


NOW = "2026-09-22T10:00:00Z"
QUALIFIED_AT = "2026-09-22T09:59:00Z"


def _row(**overrides):
    row = {
        "qualification_id": "FQ-1",
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "generation_seq": 1,
        "generation_source": "SONAR_ACTIONABLE_CANONICAL_BRIDGE",
        "sonar_request_id": "SGR-S5",
        "sonar_decision_id": "SD-S5",
        "fast_strength_episode_id": "FSI-S5",
        "sonar_action": "DIRECT_ENTRY",
        "sonar_decision_at": QUALIFIED_AT,
        "sonar_evaluated_at": QUALIFIED_AT,
        "symbol": "TESTUSDT",
        "side": "LONG",
        "lane": "FAST",
        "strategy_id": "NEW_STRATEGY_V1",
        "profile_id": "FAST_EXPLOSIVE",
        "evaluated_at": QUALIFIED_AT,
        "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
        "qualification_pass": True,
        "candidate_entry_reference": 100.0,
        "candidate_invalidation": {
            "scope": "GENERATION",
            "anchor": {"price": 98.0, "timeframe": "5m"},
        },
        "generation_risk_pct": 2.0,
        "selected_structural_risk_pct": 2.0,
        "room_evidence": {"room_pct": 12.0, "room_source": "IDENTITY_EVIDENCE"},
        "entry_support_resistance_geometry": {
            "available": True,
            "causal_boundary_verified": True,
            "market_data_as_of": QUALIFIED_AT,
            "nearest_resistance": {
                "direction": "RESISTANCE",
                "state": "ACTIVE",
                "available_at": "2026-09-22T09:58:00Z",
                "bottom": 101.0,
                "base_price": 102.0,
                "top": 103.0,
                "timeframe": "15m",
                "zone_id": "fixture:resistance:1",
            },
        },
    }
    row.update(overrides)
    return row


def _build(row=None, **kwargs):
    return build_target_exit_registry(
        qualification_state={
            "model": UPSTREAM_MODEL,
            "schema_version": "1.0.0",
            "evaluated_at": QUALIFIED_AT,
            "contexts": [row or _row()],
        },
        tick_size_by_symbol={"TESTUSDT": 0.01},
        evaluated_at=NOW,
        prior_state={
            "activation_watermark": "2026-09-22T09:58:00Z",
            "pre_activation_qualified_keys": [],
            "contexts": [],
        },
        **kwargs,
    )


def test_exit_policy_unknown_strategy_stays_standard():
    plan = _exit_policy(
        None,
        target_count=2,
        lane="FAST",
        strategy_id="RUNNING_STRATEGY",
        full_exit_strategy_ids={"NEW_STRATEGY_V1"},
    )
    assert plan["exit_policy_id"] == STANDARD_EXIT_POLICY_ID
    assert plan["runner_allowed"] is True


def test_exit_policy_listed_strategy_gets_full_tp1():
    plan = _exit_policy(
        None,
        target_count=1,
        lane="FAST",
        strategy_id="new_strategy_v1",
        full_exit_strategy_ids={"NEW_STRATEGY_V1"},
    )
    assert plan["exit_policy_id"] == FULL_TP1_POLICY_ID
    assert plan["allocations"] == [{"target_level": 1, "fraction": 1.0}]
    assert plan["allocation_sum"] == 1.0
    assert plan["runner_allowed"] is False
    assert plan["runner_fraction"] == 0.0
    assert plan["trailing_allowed"] is False
    assert plan["forbidden_auto_stop_widening"] is True


def test_exit_policy_null_strategy_never_matches_opt_in():
    plan = _exit_policy(
        None,
        target_count=2,
        lane="FAST",
        strategy_id=None,
        full_exit_strategy_ids={"NEW_STRATEGY_V1", ""},
    )
    assert plan["exit_policy_id"] == STANDARD_EXIT_POLICY_ID


def test_builder_uses_config_file_strategy_list(tmp_path, monkeypatch):
    config = tmp_path / "exit_policy.json"
    config.write_text(
        json.dumps({"full_tp1_strategy_ids": ["NEW_STRATEGY_V1"]}),
        encoding="utf-8",
    )
    monkeypatch.setenv("SPOT_V4_EXIT_POLICY_BY_STRATEGY_CONFIG", str(config))
    state = _build(_row(strategy_id="NEW_STRATEGY_V1"))
    item = state["contexts"][0]
    assert item["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    assert item["exit_plan"]["exit_policy_id"] == FULL_TP1_POLICY_ID
    assert "EXIT_FULL_TP1_100_PCT_NEW_STRATEGY_OPT_IN" in item["reason_codes"]

    running = _build(_row(opportunity_id="UO-2", strategy_id="RUNNING_STRATEGY"))
    running_item = running["contexts"][0]
    assert running_item["exit_plan"]["exit_policy_id"] == STANDARD_EXIT_POLICY_ID


def test_malformed_config_fails_closed(tmp_path, monkeypatch):
    config = tmp_path / "bad.json"
    config.write_text("{not-json", encoding="utf-8")
    monkeypatch.setenv("SPOT_V4_EXIT_POLICY_BY_STRATEGY_CONFIG", str(config))
    monkeypatch.delenv("SPOT_V4_FULL_TP1_STRATEGY_IDS", raising=False)
    assert load_exit_policy_config() == {}
    assert full_exit_strategy_ids({}) == frozenset()
    state = _build(_row(strategy_id="NEW_STRATEGY_V1"))
    assert state["contexts"][0]["exit_plan"]["exit_policy_id"] == STANDARD_EXIT_POLICY_ID


def test_env_strategy_list_is_supported(monkeypatch):
    monkeypatch.delenv("SPOT_V4_EXIT_POLICY_BY_STRATEGY_CONFIG", raising=False)
    monkeypatch.setenv("SPOT_V4_FULL_TP1_STRATEGY_IDS", "new_strategy_v1, OTHER_V2")
    assert full_exit_strategy_ids({}) == frozenset({"NEW_STRATEGY_V1", "OTHER_V2"})
