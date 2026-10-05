from pathlib import Path

from spot_v4_web.focused_position_watch_contract import (
    AUTHORITY,
    EXISTING_HOLDER_ONLY_STATES,
    POSITION_TYPE,
    SEMANTICS,
    WATCH_ONLY_MATERIAL_EVENTS,
    WATCH_ONLY_PROHIBITED_POSITION_METRICS,
    WATCH_ONLY_PROHIBITED_TRADE_FIELDS,
    WATCH_ONLY_STATES,
    watch_only_contract_snapshot,
)


ROOT = Path(__file__).resolve().parents[1]


def test_watch_only_is_observation_not_existing_holder() -> None:
    assert POSITION_TYPE == "WATCH_ONLY"
    assert SEMANTICS == "MARKET_OPPORTUNITY_OBSERVATION_NOT_EXISTING_HOLDER"
    assert "actual_entry" in WATCH_ONLY_PROHIBITED_TRADE_FIELDS
    assert "mfe_pct" in WATCH_ONLY_PROHIBITED_POSITION_METRICS
    assert "mae_pct" in WATCH_ONLY_PROHIBITED_POSITION_METRICS


def test_watch_only_has_separate_state_vocabulary() -> None:
    assert WATCH_ONLY_STATES == (
        "WATCHING",
        "SETUP_BUILDING",
        "IGNITION_READY",
        "IGNITION_ACTIVE",
        "SETUP_DEGRADED",
        "DATA_STALE",
    )
    assert not set(WATCH_ONLY_STATES).intersection(EXISTING_HOLDER_ONLY_STATES)


def test_watch_only_material_events_are_not_holder_exit_events() -> None:
    assert WATCH_ONLY_MATERIAL_EVENTS == (
        "FOCUSED_WATCH_IGNITION_READY",
        "FOCUSED_WATCH_IGNITION_ACTIVE",
        "FOCUSED_WATCH_SETUP_DEGRADED",
        "FOCUSED_WATCH_DATA_STALE",
    )
    forbidden = {
        "FOCUSED_PROTECT",
        "FOCUSED_EXIT_WARNING",
        "FOCUSED_EXIT_RECOMMENDED",
        "FOCUSED_SECOND_IGNITION",
    }
    assert not forbidden.intersection(WATCH_ONLY_MATERIAL_EVENTS)


def test_watch_only_authority_remains_advisory_and_non_executing() -> None:
    assert AUTHORITY == {
        "authority": "USER_MANUAL_WATCH_ADVISORY",
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "automatic_promotion": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def test_existing_store_already_rejects_holder_trade_fields_for_watch_only() -> None:
    source = (ROOT / "spot_v4_web" / "focused_position_store.py").read_text(encoding="utf-8")
    for marker in (
        "WATCH_ONLY_QUANTITY_NOT_ALLOWED",
        "WATCH_ONLY_ACTUAL_ENTRY_NOT_ALLOWED",
        "WATCH_ONLY_ENTRY_AT_NOT_ALLOWED",
        "WATCH_ONLY_MODE_NOT_ALLOWED",
        "WATCH_ONLY_INVALIDATION_NOT_ALLOWED",
        "WATCH_ONLY_TARGETS_NOT_ALLOWED",
    ):
        assert marker in source


def test_contract_snapshot_is_explicit_for_later_wof_phases() -> None:
    snap = watch_only_contract_snapshot()
    assert snap["position_type"] == "WATCH_ONLY"
    assert snap["decision_authority"] == "NONE_CANONICAL"
    assert snap["execution_effect"] == "NONE"
    assert snap["ready_mutation"] is False
    assert snap["paper_mutation"] is False
    assert snap["be_mutation"] is False
    assert snap["live_order_change"] is False
