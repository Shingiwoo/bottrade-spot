from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.lane_entry_timing_v1 import (
    ENTRY_READY,
    build_lane_entry_timing_registry,
    build_swing_holdout_preregistrations,
    _acceptance_15m,
    _precision_state,
)


NOW = datetime(2026, 10, 6, 14, 0, tzinfo=UTC)


def _tf(*, high="HH", low="HL", bias="BULLISH", direction="BULLISH"):
    return {
        "status": "PASS",
        "available": True,
        "causal_boundary_verified": True,
        "latest_close": 100.0,
        "structure": {
            "latest_high_label": high,
            "latest_low_label": low,
            "bias": bias,
            "last_event": {
                "direction": direction,
                "kind": "BOS",
            },
        },
    }


def _execution(
    *,
    high5="HH",
    low5="HL",
    event5="BULLISH",
    high15="HH",
    low15="HL",
    event15="BULLISH",
    above5=True,
    above15=True,
    hold15=4,
    breakout=False,
):
    return {
        "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
        "gate_pass": True,
        "state": "EXECUTION_READY_NORMAL_RETEST",
        "causal_boundary_verified": True,
        "latest_5m_high_label": high5,
        "latest_5m_low_label": low5,
        "latest_15m_high_label": high15,
        "latest_15m_low_label": low15,
        "last_5m_event_direction": event5,
        "last_15m_event_direction": event15,
        "close_5m_above_ema13": above5,
        "close_15m_above_ema13": above15,
        "ema13_hold_bars_15m": hold15,
        "resistance_breakout_accepted": breakout,
    }


def _qualification(
    *,
    lane="MEDIUM",
    generation_id="UG-2",
    market_context_id="MC-2",
    execution=None,
    resistance_pass=True,
    momentum_pass=True,
    support_status="SAFE_OUTSIDE_BUFFERED_ZONE",
):
    return {
        "opportunity_id": "UO-1",
        "generation_id": generation_id,
        "market_context_id": market_context_id,
        "symbol": "TESTUSDT",
        "side": "LONG",
        "lane": lane,
        "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
        "qualification_pass": True,
        "execution_invalidation": {
            "scope": "EXECUTION",
            "timeframe": "15m",
            "anchor": {"price": 97.0, "timeframe": "15m"},
        },
        "execution_invalidation_selection": {
            "support_safe_status": support_status,
        },
        "active_resistance_gate": {
            "gate_pass": resistance_pass,
            "state": "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT" if resistance_pass else "WAIT_INSIDE_ACTIVE_RESISTANCE",
        },
        "momentum_flow_gate": {
            "gate_pass": momentum_pass,
            "state": "MOMENTUM_FLOW_HEALTHY" if momentum_pass else "WAIT_COOLING",
        },
        "execution_readiness_gate": execution or _execution(),
    }


def _qualification_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "schema_version": "1.8.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row or _qualification()],
    }


def _evidence(
    *,
    generation_id="UG-2",
    market_context_id="MC-2",
    lane="MEDIUM",
    side="LONG",
    one_h=None,
):
    return {
        "opportunity_id": "UO-1",
        "generation_id": generation_id,
        "market_context_id": market_context_id,
        "symbol": "TESTUSDT",
        "side": side,
        "lane": lane,
        "lane_structure_compatibility": {
            "status": "PASS",
            "compatible": True,
        },
        "native_htf_structure": {
            "status": "PASS",
            "complete": True,
            "causal_boundary_verified": True,
            "timeframes": {
                "1h": one_h or _tf(),
                "4h": _tf(),
                "1d": _tf(),
            },
        },
    }


def _evidence_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1",
        "schema_version": "1.5.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row or _evidence()],
    }


def _parent(
    *,
    lane="MEDIUM",
    generation_id="UG-2",
    market_context_id="MC-2",
    state="ACTIVE",
    failed_generation_id="UG-1",
    fresh_required=False,
    stale_reuse=False,
    canonical_parent_eligible=None,
):
    eligible = (
        state == "ACTIVE"
        and not fresh_required
        and not stale_reuse
        if canonical_parent_eligible is None
        else canonical_parent_eligible
    )
    thesis_id = "TH-1"
    return {
        "opportunity_id": "UO-1",
        "market_context_id": market_context_id,
        "symbol": "TESTUSDT",
        "lane": lane,
        "thesis_id": thesis_id,
        "thesis_state": state,
        "generation_id": generation_id,
        "execution_failed_generation_id": failed_generation_id,
        "fresh_generation_required": fresh_required,
        "stale_generation_reuse_blocked": stale_reuse,
        "reentry_eligible": False,
        "canonical_parent_eligible": eligible,
        "canonical_identity": {
            "opportunity_id": "UO-1",
            "generation_id": generation_id,
            "market_context_id": market_context_id,
            "lane": lane,
            "thesis_id": thesis_id,
        },
    }


def _parent_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1",
        "schema_version": "1.1.0",
        "evaluated_at": at.isoformat(),
        "decision_authority": "CANONICAL_MEDIUM_SWING_PARENT_THESIS",
        "canonical_dependency": "MEDIUM_SWING_PARENT_THESIS",
        "shadow_only": False,
        "contexts": [row or _parent()],
    }


def _build(*, q=None, e=None, p=None, at=NOW):
    return build_lane_entry_timing_registry(
        qualification_state=_qualification_state(q, at=at),
        qualification_evidence_state=_evidence_state(e, at=at),
        parent_thesis_state=_parent_state(p, at=at),
        evaluated_at=at + timedelta(seconds=5),
    )


def test_medium_uses_4h_1h_then_15m_primary_with_5m_precision():
    row = _build()["contexts"][0]

    assert row["timing_status"] == ENTRY_READY
    assert row["entry_window_open"] is True
    assert row["setup_authority"]["timeframe"] == "4h"
    assert row["thesis_authority"]["timeframe"] == "1h"
    assert row["entry_structure_authority"]["timeframe"] == "15m"
    assert row["entry_structure_authority"]["accepted"] is True
    assert row["execution_precision_authority"]["timeframe"] == "5m"
    assert row["execution_precision_authority"]["required"] is False
    assert row["execution_precision_authority"]["precision_confirmed"] is True
    assert row["entry_timing_mode"] == "15M_PRIMARY_WITH_5M_PRECISION"


def test_medium_allows_optional_5m_when_15m_is_accepted_and_micro_is_not_bearish():
    execution = _execution(
        high5="LH",
        low5="HL",
        event5="",
        above5=False,
    )
    q = _qualification(execution=execution)
    row = _build(q=q)["contexts"][0]

    assert row["timing_status"] == ENTRY_READY
    assert row["entry_window_open"] is True
    assert row["entry_timing_mode"] == "15M_PRIMARY_5M_OPTIONAL"
    assert row["execution_precision_authority"]["precision_confirmed"] is False
    assert row["execution_precision_authority"]["explicit_micro_opposition"] is False


def test_medium_explicit_5m_lh_ll_blocks_child_execution_not_parent():
    execution = _execution(
        high5="LH",
        low5="LL",
        event5="BEARISH",
        above5=False,
    )
    q = _qualification(execution=execution)
    row = _build(q=q)["contexts"][0]

    assert row["timing_status"] == "WAIT_5M_MICRO_EXECUTION"
    assert row["entry_window_open"] is False
    assert row["parent_thesis_state"] == "ACTIVE"
    assert row["reason_codes"] == [
        "5M_EXPLICIT_BEARISH_STRUCTURE_BLOCKS_CHILD_NOT_PARENT"
    ]


def test_medium_15m_ll_requires_reset_even_when_parent_is_healthy():
    q = _qualification(
        execution=_execution(low15="LL", event15="BEARISH")
    )
    row = _build(q=q)["contexts"][0]

    assert row["timing_status"] == "WAIT_15M_RESET"
    assert row["parent_thesis_state"] == "ACTIVE"
    assert row["entry_window_open"] is False


def test_swing_requires_1h_confirmation_before_15m_entry_acceptance():
    mixed_1h = _tf(high="HH", low="LL", bias="NEUTRAL", direction="")
    q = _qualification(lane="SWING")
    e = _evidence(lane="SWING", one_h=mixed_1h)
    p = _parent(lane="SWING")
    row = _build(q=q, e=e, p=p)["contexts"][0]

    assert row["timing_status"] == "WAIT_1H_CONFIRMATION"
    assert row["setup_authority"]["timeframe"] == "1d+4h"
    assert row["thesis_authority"]["timeframe"] == "4h"
    assert row["confirmation_authority"]["timeframe"] == "1h"
    assert row["entry_window_open"] is False


def test_swing_1h_support_plus_15m_acceptance_opens_entry_window():
    q = _qualification(lane="SWING")
    e = _evidence(lane="SWING", one_h=_tf())
    p = _parent(lane="SWING")
    row = _build(q=q, e=e, p=p)["contexts"][0]

    assert row["timing_status"] == ENTRY_READY
    assert row["confirmation_authority"]["supportive"] is True
    assert row["entry_structure_authority"]["accepted"] is True
    assert row["entry_window_open"] is True


def test_parent_invalid_or_degraded_blocks_child_timing():
    for state in ("INVALID", "DEGRADED"):
        row = _build(p=_parent(state=state))["contexts"][0]
        assert row["timing_status"] == "WAIT_PARENT_THESIS"
        assert row["entry_window_open"] is False
        assert row["reason_codes"] == ["PARENT_THESIS_NOT_HEALTHY"]


def test_failed_generation_cannot_be_reused_for_timing():
    p = _parent(
        generation_id="UG-1",
        failed_generation_id="UG-1",
        fresh_required=True,
        stale_reuse=True,
    )
    q = _qualification(generation_id="UG-1")
    e = _evidence(generation_id="UG-1")
    row = _build(q=q, e=e, p=p)["contexts"][0]

    assert row["timing_status"] == "WAIT_PARENT_THESIS"
    assert "STALE_GENERATION_REUSE_BLOCKED" in row["reason_codes"]


def test_exact_generation_market_context_identity_is_required():
    e = _evidence(market_context_id="MC-OLD")
    row = _build(e=e)["contexts"][0]

    assert row["timing_status"] == "WAIT_IDENTITY"
    assert row["entry_window_open"] is False


def test_support_safe_resistance_and_momentum_gates_remain_blocking():
    support = _build(
        q=_qualification(support_status="UNSAFE_NO_LANE_LEGAL_BUFFERED_REPLACEMENT")
    )["contexts"][0]
    assert support["timing_status"] == "WAIT_SUPPORT_SAFE"

    resistance = _build(q=_qualification(resistance_pass=False))["contexts"][0]
    assert resistance["timing_status"] == "WAIT_RESISTANCE"

    momentum = _build(q=_qualification(momentum_pass=False))["contexts"][0]
    assert momentum["timing_status"] == "WAIT_MOMENTUM_FLOW"


def test_fast_is_not_reowned_by_s6():
    state = _build(
        q=_qualification(lane="FAST"),
        e=_evidence(lane="FAST"),
        p=_parent(lane="FAST"),
    )
    assert state["contexts"] == []


def test_registry_exposes_lane_authority_contract_without_execution_effect():
    state = _build()
    assert state["authority_contract"]["MEDIUM"]["entry_structure"] == "15M"
    assert state["authority_contract"]["MEDIUM"]["execution_precision"].startswith("5M_OPTIONAL")
    assert state["authority_contract"]["SWING"]["confirmation"] == "1H"
    assert state["authority_contract"]["SWING"]["entry_structure"] == "15M"
    assert state["decision_authority"] == "CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING"
    assert state["canonical_dependency"] == "MEDIUM_SWING_LANE_ENTRY_TIMING"
    assert state["canonical_consumer_gate"] == "PHASE7_PHASE8_CANONICAL_ADMISSION"
    assert state["shadow_only"] is False
    assert state["execution_effect"] == "NONE"
    assert state["ready_mutation"] is False
    assert state["paper_mutation"] is False
    assert state["live_order_change"] is False


def test_canonical_timing_exposes_exact_identity_and_eligibility():
    row = _build()["contexts"][0]

    assert row["canonical_timing_eligible"] is True
    assert row["canonical_dependency_status"] == "LANE_ENTRY_TIMING_OPEN_EXACT_CHILD"
    assert row["canonical_identity"] == {
        "opportunity_id": "UO-1",
        "generation_id": "UG-2",
        "market_context_id": "MC-2",
        "lane": "MEDIUM",
        "timing_id": row["timing_id"],
        "parent_thesis_id": "TH-1",
    }


def test_parent_generation_and_market_context_must_match_current_child():
    wrong_generation = _build(
        p=_parent(generation_id="UG-OLD", market_context_id="MC-2")
    )["contexts"][0]
    assert wrong_generation["timing_status"] == "WAIT_PARENT_THESIS"
    assert wrong_generation["reason_codes"] == ["PARENT_GENERATION_ID_MISMATCH"]
    assert wrong_generation["canonical_timing_eligible"] is False

    wrong_context = _build(
        p=_parent(generation_id="UG-2", market_context_id="MC-OLD")
    )["contexts"][0]
    assert wrong_context["timing_status"] == "WAIT_PARENT_THESIS"
    assert wrong_context["reason_codes"] == ["PARENT_MARKET_CONTEXT_ID_MISMATCH"]
    assert wrong_context["canonical_timing_eligible"] is False


def test_parent_must_be_canonical_active_and_eligible():
    waiting = _build(
        p=_parent(state="WAIT_ENTRY", canonical_parent_eligible=False)
    )["contexts"][0]
    assert waiting["reason_codes"] == ["PARENT_THESIS_NOT_ACTIVE"]

    not_eligible = _build(
        p=_parent(state="ACTIVE", canonical_parent_eligible=False)
    )["contexts"][0]
    assert not_eligible["reason_codes"] == ["PARENT_CANONICAL_ELIGIBILITY_REQUIRED"]


def test_evidence_lane_symbol_and_side_are_exact_identity_fields():
    wrong_lane = _evidence(lane="SWING")
    row = _build(e=wrong_lane)["contexts"][0]
    assert row["timing_status"] == "WAIT_IDENTITY"

    wrong_symbol = _evidence()
    wrong_symbol["symbol"] = "OTHERUSDT"
    row = _build(e=wrong_symbol)["contexts"][0]
    assert row["timing_status"] == "WAIT_IDENTITY"

    wrong_side = _evidence()
    wrong_side["side"] = "SHORT"
    row = _build(e=wrong_side)["contexts"][0]
    assert row["timing_status"] == "WAIT_IDENTITY"


def test_noncanonical_parent_registry_fails_closed():
    parent = _parent_state()
    parent["decision_authority"] = "RESEARCH_LIFECYCLE_ONLY"
    try:
        build_lane_entry_timing_registry(
            qualification_state=_qualification_state(),
            qualification_evidence_state=_evidence_state(),
            parent_thesis_state=parent,
            evaluated_at=NOW + timedelta(seconds=5),
        )
    except ValueError as exc:
        assert str(exc) == "LANE_TIMING_PARENT_AUTHORITY_NOT_CANONICAL"
    else:
        raise AssertionError("noncanonical parent authority must fail closed")


def test_c1_swing_supportive_1h_without_15m_acceptance_stays_wait_under_current_contract():
    """V2 counterfactual control: 1H confirmation is not yet sufficient in S6."""
    execution = _execution(
        high15="HH",
        low15="HL",
        event15="",
        above15=False,
        hold15=0,
        breakout=False,
    )
    row = _build(
        q=_qualification(lane="SWING", execution=execution),
        e=_evidence(lane="SWING", one_h=_tf()),
        p=_parent(lane="SWING"),
    )["contexts"][0]
    assert row["confirmation_authority"]["supportive"] is True
    assert row["entry_structure_authority"]["accepted"] is False
    assert row["entry_structure_authority"]["hard_reset"] is False
    assert row["timing_status"] == "WAIT_15M_ACCEPTANCE"
    assert row["entry_window_open"] is False
    assert row["canonical_timing_eligible"] is False
    assert row["parent_thesis_state"] == "ACTIVE"


def test_c1_swing_15m_structure_reset_blocks_even_with_supportive_1h():
    """No 1H-only override of 15M structural failure before causal holdout."""
    execution = _execution(
        high15="LH",
        low15="LL",
        event15="BEARISH",
        above15=False,
        hold15=0,
    )
    row = _build(
        q=_qualification(lane="SWING", execution=execution),
        e=_evidence(lane="SWING", one_h=_tf()),
        p=_parent(lane="SWING"),
    )["contexts"][0]
    assert row["confirmation_authority"]["supportive"] is True
    assert row["entry_structure_authority"]["hard_reset"] is True
    assert row["timing_status"] == "WAIT_15M_RESET"
    assert row["entry_window_open"] is False
    assert row["parent_thesis_state"] == "ACTIVE"


def test_c1_medium_15m_primary_stays_required_as_positive_lane_control():
    """V2-compatible MEDIUM timing: HTF confirmation alone never opens the child."""
    row = _build(
        q=_qualification(execution=_execution(low15="HL", event15="", above15=False, hold15=0)),
    )["contexts"][0]
    assert row["lane"] == "MEDIUM"
    assert row["timing_status"] == "WAIT_15M_ACCEPTANCE"
    assert row["canonical_timing_eligible"] is False


def _c1_short_swing(q_execution):
    """Frozen synthetic 1H-confirmed SWING SHORT, no outcome lookahead."""
    q = _qualification(lane="SWING", execution=q_execution)
    q["side"] = "SHORT"
    e = _evidence(
        lane="SWING",
        side="SHORT",
        one_h=_tf(high="LH", low="LL", bias="BEARISH", direction="BEARISH"),
    )
    return _build(q=q, e=e, p=_parent(lane="SWING"))["contexts"][0]


def test_c1_short_missing_all_15m_is_not_ema_acceptance():
    """Bug regression: missing 15M EMA must not be interpreted as below EMA."""
    observed = _acceptance_15m({}, "SHORT")
    assert observed["accepted"] is False
    assert observed["mode"] is None
    assert observed["close_15m_above_ema13"] is None

    # Even with valid 1H and fabricated Phase-6 pass, S6 must fail closed.
    row = _c1_short_swing({
        "causal_boundary_verified": True,
        "gate_pass": True,
    })
    assert row["confirmation_authority"]["supportive"] is True
    assert row["timing_status"] == "WAIT_15M_ACCEPTANCE"
    assert row["entry_window_open"] is False
    assert row["canonical_timing_eligible"] is False


def test_c1_short_explicit_below_ema_positive_and_missing_ema_negative():
    """Same 1H/15M geometry: only explicitly observed EMA-below can pass."""
    geometry = _execution(
        high15="LH", low15="LL", event15="",
        above15=False, hold15=0, high5="LH", low5="LL",
        event5="BEARISH", above5=False,
    )
    positive = _c1_short_swing(geometry)
    assert positive["confirmation_authority"]["supportive"] is True
    assert positive["timing_status"] == ENTRY_READY
    assert positive["canonical_timing_eligible"] is True
    assert positive["entry_structure_authority"]["close_15m_above_ema13"] is False

    from copy import deepcopy
    missing = deepcopy(geometry)
    missing.pop("close_15m_above_ema13")
    negative = _c1_short_swing(missing)
    assert negative["timing_status"] == "WAIT_15M_ACCEPTANCE"
    assert negative["entry_window_open"] is False
    assert negative["entry_structure_authority"]["close_15m_above_ema13"] is None

    # Missing the 15M EMA-hold observation must also fail closed for EMA-only.
    missing_hold = deepcopy(geometry)
    missing_hold.pop("ema13_hold_bars_15m")
    missing_hold["latest_15m_high_label"] = None
    missing_hold["last_15m_event_direction"] = ""
    assert _c1_short_swing(missing_hold)["timing_status"] == "WAIT_15M_ACCEPTANCE"


def test_c1_short_bearish_structural_event_can_replace_missing_ema():
    """A causal directional structure is independently sufficient without EMA."""
    geometry = _execution(
        high15="LH", low15="LL", event15="BEARISH", above15=False,
        high5="LH", low5="LL", event5="BEARISH", above5=False,
    )
    geometry.pop("close_15m_above_ema13")
    row = _c1_short_swing(geometry)
    assert row["timing_status"] == ENTRY_READY
    assert row["entry_structure_authority"]["mode"] == "15M_STRUCTURE_ACCEPTANCE"
    assert row["entry_structure_authority"]["close_15m_above_ema13"] is None


def test_c1_short_missing_5m_ema_does_not_fake_precision():
    geometry = _execution(
        high15="LH",low15="LL",event15="BEARISH",above15=False,
        high5="LH",low5="HL",event5="BEARISH",above5=False,
    )
    geometry.pop("close_5m_above_ema13")
    row = _c1_short_swing(geometry)
    assert row["timing_status"] == ENTRY_READY  # 5M is optional.
    precision = row["execution_precision_authority"]
    assert precision["precision_confirmed"] is False
    assert precision["close_5m_above_ema13"] is None
    assert row["entry_timing_mode"] == "15M_PRIMARY_5M_OPTIONAL"

    explicit = dict(geometry, close_5m_above_ema13=False)
    confirmed = _c1_short_swing(explicit)
    assert confirmed["execution_precision_authority"]["precision_confirmed"] is True


def test_c1_short_15m_hh_reset_blocks_despite_1h_bearish_and_explicit_below():
    geometry = _execution(
        high15="HH",low15="HL",event15="BEARISH",above15=False,
        hold15=0,
    )
    row = _c1_short_swing(geometry)
    assert row["confirmation_authority"]["supportive"] is True
    assert row["timing_status"] == "WAIT_15M_RESET"
    assert row["canonical_timing_eligible"] is False



def _c1_swing_holdout_states():
    """Synthetic predecision fixture: all HTF cutoffs precede as-of NOW."""
    from copy import deepcopy
    q = _qualification(lane="SWING", execution=_execution(
        high15="HH", low15="HL", event15="", above15=False, hold15=0,
        high5="HH", low5="HL", event5="BULLISH", above5=True,
    ))
    q.update({
        "entry_policy_id": "EP-1",
        "qualification_status": "WAIT_EXECUTION_READINESS",
        "qualification_pass": False,
        "candidate_entry_reference": 100.0,
        "anti_chase": {"state": "CLEAR"},
    })
    q["execution_readiness_gate"]["gate_pass"] = False
    q["execution_readiness_gate"]["state"] = "WAIT_15M_ACCEPTANCE"
    e = _evidence(lane="SWING", one_h=_tf())
    e.update({"entry_policy_id": "EP-1", "causal_identity_verified": True,
              "evidence_as_of": NOW.isoformat()})
    native = deepcopy(e["native_htf_structure"])
    native["causal_boundary_verified"] = True
    native["closed_bar_cutoffs"] = {
        tf: (NOW - timedelta(minutes=1)).isoformat()
        for tf in ("1h", "4h", "1d")
    }
    for tf in ("1h", "4h", "1d"):
        native["timeframes"][tf]["available"] = True
        native["timeframes"][tf]["causal_boundary_verified"] = True
    e["native_htf_structure"] = native
    p = _parent(lane="SWING", state="WAIT_ENTRY",
                canonical_parent_eligible=False)
    p.update({
        "side": "LONG",
        "thesis_health": {"state": "HEALTHY"},
        "thesis_invalidation_frozen": True,
        "thesis_invalidation": {"timeframe": "4h", "anchor": {"price": 95.0}},
    })
    return [_qualification_state(q), _evidence_state(e), _parent_state(p)]


def _c1_holdout(*states):
    return build_swing_holdout_preregistrations(
        qualification_state=states[0],
        qualification_evidence_state=states[1],
        parent_thesis_state=states[2],
        evaluated_at=NOW + timedelta(seconds=5),
    )


def test_c1_holdout_positive_exact_swing_parent_wait_and_1h_support():
    states = _c1_swing_holdout_states()
    out = _c1_holdout(*states)
    assert out["counts"]["preregistered"] == 1
    assert out["selection_uses_outcome"] is False
    assert out["automatic_promotion"] is False
    row = out["registrations"][0]
    assert row["denominator_role"] == "REJECTED_BY_15M_ASOF"
    assert row["canonical_ready_eligible"] is False
    assert row["comparison_status"] == "PENDING_INDEPENDENT_OUTCOME"
    assert row["cohort_split"] in {"DEVELOPMENT_80", "HOLDOUT_20"}
    assert row["frozen"]["parent"]["state"] == "WAIT_ENTRY"
    assert row["frozen"]["one_h_confirmation"]["supportive"] is True
    assert row["frozen"]["fifteen_minute_acceptance"]["accepted"] is False
    assert row["frozen"]["phase6_execution_gate"]["gate_pass"] is False
    assert out["future_source_read"] is False
    assert out["outcome_source_read"] is False
    # Existing canonical S6 deliberately stays WAIT_PARENT_THESIS.
    assert _build(
        q=states[0]["contexts"][0], e=states[1]["contexts"][0],
        p=states[2]["contexts"][0],
    )["contexts"][0]["canonical_timing_eligible"] is False


def test_c1_holdout_does_not_select_FAST_or_MEDIUM_or_qualified():
    from copy import deepcopy
    states = _c1_swing_holdout_states()
    for lane in ("FAST", "MEDIUM"):
        item = deepcopy(states)
        for state in item:
            state["contexts"][0]["lane"] = lane
        assert _c1_holdout(*item)["registrations"] == []
    item = deepcopy(states)
    item[0]["contexts"][0]["qualification_status"] = "QUALIFIED_RESEARCH_CANDIDATE"
    assert _c1_holdout(*item)["registrations"] == []


def test_c1_holdout_rejects_identity_mismatch_and_stale_generation():
    from copy import deepcopy
    states = _c1_swing_holdout_states()
    for index,field,value in ((1,"market_context_id","MC-OLD"),
                              (1,"generation_id","UG-OLD"),
                              (2,"generation_id","UG-OLD")):
        item = deepcopy(states)
        item[index]["contexts"][0][field] = value
        assert _c1_holdout(*item)["registrations"] == []
    item = deepcopy(states)
    item[2]["contexts"][0]["stale_generation_reuse_blocked"] = True
    assert _c1_holdout(*item)["registrations"] == []


def test_c1_holdout_rejects_htf_break_and_future_candle():
    from copy import deepcopy
    states = _c1_swing_holdout_states()
    item = deepcopy(states)
    item[1]["contexts"][0]["native_htf_structure"]["timeframes"]["1h"]["structure"]["latest_low_label"]="LL"
    item[1]["contexts"][0]["native_htf_structure"]["timeframes"]["1h"]["structure"]["bias"]="NEUTRAL"
    item[1]["contexts"][0]["native_htf_structure"]["timeframes"]["1h"]["structure"]["last_event"]["direction"]=""
    assert _c1_holdout(*item)["registrations"] == []
    item = deepcopy(states)
    item[1]["contexts"][0]["native_htf_structure"]["closed_bar_cutoffs"]["1h"]=(NOW+timedelta(minutes=1)).isoformat()
    assert _c1_holdout(*item)["registrations"] == []
    item = deepcopy(states)
    item[2]["contexts"][0]["thesis_health"]["state"]="DEGRADED"
    assert _c1_holdout(*item)["registrations"] == []


def test_c1_holdout_excludes_15m_reset_5m_opposition_and_missing_ema():
    from copy import deepcopy
    states = _c1_swing_holdout_states()
    item = deepcopy(states)
    item[0]["contexts"][0]["execution_readiness_gate"]["latest_15m_low_label"]="LL"
    assert _c1_holdout(*item)["registrations"] == []
    item = deepcopy(states)
    gate = item[0]["contexts"][0]["execution_readiness_gate"]
    gate.update({"latest_5m_high_label":"LH","latest_5m_low_label":"LL"})
    assert _c1_holdout(*item)["registrations"] == []
    item = deepcopy(states)
    item[0]["contexts"][0]["execution_readiness_gate"].pop("close_15m_above_ema13")
    assert _c1_holdout(*item)["registrations"] == []
    item = deepcopy(states)
    item[0]["contexts"][0]["active_resistance_gate"]["gate_pass"]=False
    assert _c1_holdout(*item)["registrations"] == []


def test_c1_holdout_selection_does_not_read_postdecision_outcome():
    from copy import deepcopy
    states = _c1_swing_holdout_states()
    old = _c1_holdout(*states)["registrations"][0]
    item = deepcopy(states)
    item[0]["contexts"][0]["future_tp1_first"] = True
    item[1]["contexts"][0]["later_7d_max_high"] = 1_000_000
    item[2]["contexts"][0]["outcome"] = "PROFIT"
    new = _c1_holdout(*item)["registrations"][0]
    assert old == new
    assert "future_tp1_first" not in str(new)
    assert "later_7d_max_high" not in str(new)


def test_c1_holdout_input_staleness_and_noncanonical_parent_fail_closed():
    from copy import deepcopy
    states = _c1_swing_holdout_states()
    item = deepcopy(states)
    item[1]["evaluated_at"] = (NOW-timedelta(minutes=20)).isoformat()
    try:
        _c1_holdout(*item)
        raise AssertionError("stale evidence accepted")
    except ValueError as exc:
        assert "ASOF" in str(exc)
    item = deepcopy(states)
    item[2]["shadow_only"] = True
    try:
        _c1_holdout(*item)
        raise AssertionError("shadow parent accepted")
    except ValueError as exc:
        assert "PARENT_AUTHORITY" in str(exc)



def test_c1_runner_opt_in_freezes_once_without_changing_canonical_timing():
    """Existing runner, manual opt-in only; temporary research output in test."""
    import json
    import tempfile
    from pathlib import Path
    from types import SimpleNamespace
    from scripts.spot_v4_lane_entry_timing_v1 import _run_once

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        q,e,p = _c1_swing_holdout_states()
        for label, state in (("q",q), ("e",e), ("p",p)):
            (root/(label+".json")).write_text(json.dumps(state),encoding="utf-8")
        args = SimpleNamespace(
            qualification_state=root/"q.json", evidence_state=root/"e.json",
            parent_state=root/"p.json", state_root=root/"timing",
            upstream_max_age_min=15.0, preregister_swing_cohort=False,
            holdout_output=None,
        )
        # Use NOW-aligned state timestamps for deterministic runner freshness.
        # _run_once uses wall-clock; pass a local freshness grace for old fixture.
        args.upstream_max_age_min=1_000_000
        assert _run_once(args) == 0
        canonical = json.loads((args.state_root/"latest.json").read_text())
        assert canonical["contexts"][0]["canonical_timing_eligible"] is False
        ledger = args.state_root/"swing_optional_15m_preregistrations_c1.jsonl"
        assert not ledger.exists()
        args.preregister_swing_cohort=True
        assert _run_once(args) == 0
        assert len(ledger.read_text().splitlines()) == 1
        assert _run_once(args) == 0
        assert len(ledger.read_text().splitlines()) == 1
        assert json.loads((args.state_root/"latest.json").read_text())["contexts"][0]["canonical_timing_eligible"] is False
        summary=json.loads((args.state_root/"latest_summary.json").read_text())
        assert summary["swing_optional_15m_research_preregistration"]["already_registered"] == 1


def test_c1_runner_immutable_first_snapshot_wins_and_detects_corrupt_ledger():
    import json
    import tempfile
    from pathlib import Path
    from scripts.spot_v4_lane_entry_timing_v1 import _append_only_preregistrations

    registration=_c1_holdout(*_c1_swing_holdout_states())["registrations"][0]
    with tempfile.TemporaryDirectory() as temp:
        file=Path(temp)/"cohort.jsonl"
        assert _append_only_preregistrations(file,[registration]) == {"new":1,"already_registered":0}
        revised=dict(registration,input_sha256="DELIBERATELY_CHANGED")
        assert _append_only_preregistrations(file,[revised]) == {"new":0,"already_registered":1}
        assert json.loads(file.read_text())["input_sha256"] == registration["input_sha256"]
        with file.open("a") as out:
            out.write(json.dumps(revised)+"\n")
        try:
            _append_only_preregistrations(file,[])
            raise AssertionError("corrupt ledger accepted")
        except ValueError as exc:
            assert "INTEGRITY" in str(exc)



def test_c1_holdout_outcome_policy_freezes_independent_7d_first_touch():
    registration=_c1_holdout(*_c1_swing_holdout_states())["registrations"][0]
    policy=registration["frozen"]["outcome_contract"]
    assert policy["horizon_hours"] == 168
    assert policy["tp1_minimum_pct"] == 6.0  # 3% SL requires >= 2R
    assert policy["stop_reference"] == 97.0
    assert policy["independent_future_closed_bars_required"] is True
    assert policy["outcome_not_available_at_registration"] is True
    assert "AMBIGUOUS_SAME_BAR" in policy["outcome_states"]


def test_c1_holdout_parent_side_entry_anchor_and_missing_anti_chase_fail_closed():
    from copy import deepcopy
    states=_c1_swing_holdout_states()
    item=deepcopy(states)
    item[2]["contexts"][0]["side"]="SHORT"
    assert _c1_holdout(*item)["registrations"] == []
    item=deepcopy(states)
    item[0]["contexts"][0]["anti_chase"].pop("state")
    assert _c1_holdout(*item)["registrations"] == []
    item=deepcopy(states)
    item[0]["contexts"][0]["execution_invalidation"]["anchor"]["price"]=102.0
    assert _c1_holdout(*item)["registrations"] == []
    item=deepcopy(states)
    item[0]["contexts"][0]["candidate_entry_reference"]=None
    assert _c1_holdout(*item)["registrations"] == []
    item=deepcopy(states)
    item[1]["contexts"][0]["evidence_as_of"]=(NOW+timedelta(minutes=1)).isoformat()
    assert _c1_holdout(*item)["registrations"] == []



def test_c1_holdout_does_not_confuse_5m_wait_with_15m_denial():
    from copy import deepcopy
    states=_c1_swing_holdout_states()
    item=deepcopy(states)
    item[0]["contexts"][0]["execution_readiness_gate"]["state"]="WAIT_5M_RECLAIM_OR_HL"
    assert _c1_holdout(*item)["registrations"] == []
    item=deepcopy(states)
    item[0]["contexts"][0]["execution_invalidation_selection"]["support_safe_status"]="UNKNOWN"
    assert _c1_holdout(*item)["registrations"] == []


def test_c1_holdout_first_generation_registration_stable_across_market_context_refresh():
    import json
    import tempfile
    from pathlib import Path
    from copy import deepcopy
    from scripts.spot_v4_lane_entry_timing_v1 import _append_only_preregistrations

    original=_c1_swing_holdout_states()
    first=_c1_holdout(*original)["registrations"][0]
    refreshed=deepcopy(original)
    for state in refreshed:
        state["contexts"][0]["market_context_id"]="MC-LATER"
    later=_c1_holdout(*refreshed)["registrations"][0]
    assert first["registration_id"] == later["registration_id"]
    assert first["input_sha256"] != later["input_sha256"]
    with tempfile.TemporaryDirectory() as temp:
        file=Path(temp)/"first.jsonl"
        assert _append_only_preregistrations(file,[first])["new"] == 1
        assert _append_only_preregistrations(file,[later]) == {"new":0,"already_registered":1}
        records=[json.loads(line) for line in file.read_text().splitlines()]
        assert len(records) == 1
        assert records[0]["frozen"]["identity"]["market_context_id"] == "MC-2"



def test_c1_holdout_missing_15m_cutoff_remains_research_only_and_future_cutoff_rejected():
    from copy import deepcopy
    states=_c1_swing_holdout_states()
    frozen=_c1_holdout(*states)["registrations"][0]["frozen"]
    assert frozen["fifteen_minute_causal_cutoff"]["exact_cutoff_proven"] is False
    assert frozen["fifteen_minute_causal_cutoff"]["policy_promotion_requires_cutoff_provenance"] is True
    future=deepcopy(states)
    future[0]["contexts"][0]["execution_readiness_gate"]["closed_bar_cutoff_15m"]=(NOW+timedelta(minutes=1)).isoformat()
    assert _c1_holdout(*future)["registrations"] == []
    prior=deepcopy(states)
    prior[0]["contexts"][0]["execution_readiness_gate"]["closed_bar_cutoff_15m"]=(NOW-timedelta(minutes=1)).isoformat()
    frozen2=_c1_holdout(*prior)["registrations"][0]["frozen"]
    assert frozen2["fifteen_minute_causal_cutoff"]["exact_cutoff_proven"] is True
