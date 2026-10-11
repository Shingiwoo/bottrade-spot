"""L3.1 observational stage transitions: no synthetic market facts or READY."""
from datetime import datetime, timedelta, timezone

import pytest

from screener_v33.spot_v4.unified_opportunity_v1 import (
    MOVEMENT_STAGES_V1,
    replay_movement_stages_v1,
)

START = datetime(2026, 10, 10, 0, 0, tzinfo=timezone.utc)
IDENTITY = {"symbol": "LUMIAUSDT", "opportunity_id": "UO-example-episode-1"}


def fact(kind, minute, **overrides):
    result = {
        **IDENTITY, "event_kind": kind,
        "source_close_time": (START + timedelta(minutes=minute)).isoformat(),
        "timeframe": "15m", "closed_bar_validated": True,
        "close_price": 1.0,
    }
    result.update(overrides)
    return result


def replay(events, *, prior=None, at_minutes=500, opp=None):
    return replay_movement_stages_v1(
        opp or IDENTITY, events,
        evaluated_at=START + timedelta(minutes=at_minutes),
        prior_stage=prior,
    )


BASE = fact("BASE_CONFIRMED", 15, close_price=1.0)
FIRST = fact("FIRST_RECLAIM_ACCEPTED", 30, close_price=1.05, generation_id="G-FIRST")
IMPULSE = fact("IMPULSE_CONTINUATION_ACCEPTED", 45, close_price=1.30, first_leg_high=1.35)
PULLBACK = fact("PULLBACK_SUPPORT_HELD", 60, close_price=1.20, base_support=1.14)
SECOND = fact("SECOND_LEG_RECLAIM_ACCEPTED", 75, close_price=1.32, reclaim_level=1.26, generation_id="G-NEW")
EXTENDED = fact("EXPANSION_EXTENDED", 90, close_price=1.60, first_leg_high=1.65)
REJECTION = fact("EXPANSION_REJECTED", 105, close_price=1.40)
NEW_BASE = fact("BASE_CONFIRMED", 120, close_price=1.22, base_support=1.18)


def test_exact_eight_stages_contract():
    assert MOVEMENT_STAGES_V1 == {
        "PRE_GAINER", "EARLY_IGNITION", "ACTIVE_MOVER", "HEALTHY_PULLBACK",
        "SECOND_LEG_REACCELERATION", "POST_EXPANSION",
        "POST_EXPANSION_REJECTION", "FAILED_IGNITION",
    }


@pytest.mark.parametrize("facts,stage", [
    ([BASE], "PRE_GAINER"),
    ([BASE,FIRST], "EARLY_IGNITION"),
    ([BASE,FIRST,IMPULSE], "ACTIVE_MOVER"),
    ([BASE,FIRST,IMPULSE,PULLBACK], "HEALTHY_PULLBACK"),
    ([BASE,FIRST,IMPULSE,PULLBACK,SECOND], "SECOND_LEG_REACCELERATION"),
    ([BASE,FIRST,IMPULSE,PULLBACK,SECOND,EXTENDED], "POST_EXPANSION"),
    ([BASE,FIRST,IMPULSE,PULLBACK,SECOND,EXTENDED,REJECTION], "POST_EXPANSION_REJECTION"),
    ([BASE,FIRST,fact("IGNITION_FAILED",45,close_price=.88)], "FAILED_IGNITION"),
])
def test_each_stage_from_causal_closed_bar_event(facts,stage):
    o=replay(facts)
    assert o["stage"] == stage
    assert not o["blockers"]
    assert o["last_source_close_time"] == facts[-1]["source_close_time"]
    assert o["transition_count"] == len(facts)
    assert o["decision_authority"] == "NONE"
    assert o["execution_effect"] == "NONE"
    for k in ("generation_mutation","strategy_mutation","ready_mutation",
              "paper_mutation","telegram_mutation","be_mutation","live_order_change"):
        assert o[k] is False


def test_post_expansion_base_reset_returns_healthy_pullback():
    o=replay([BASE,FIRST,IMPULSE,PULLBACK,SECOND,EXTENDED,REJECTION,NEW_BASE])
    assert o["stage"]=="HEALTHY_PULLBACK"
    assert o["base_confirmed_at"] == NEW_BASE["source_close_time"]
    assert o["first_leg_high"]==1.65
    assert o["recheck"]=="WAIT_FRESH_GENERATION_AND_ACCEPTED_RECLAIM"


def test_post_expansion_reset_and_fresh_second_leg_has_new_generation():
    second_again=fact("SECOND_LEG_RECLAIM_ACCEPTED",135,close_price=1.50,
                      reclaim_level=1.37,generation_id="G-NEW-2")
    o=replay([BASE,FIRST,IMPULSE,PULLBACK,SECOND,EXTENDED,REJECTION,NEW_BASE,second_again])
    assert o["stage"]=="SECOND_LEG_REACCELERATION"
    assert o["second_leg_generation_id"]=="G-NEW-2"


def test_no_stage_before_first_base():
    out=replay([])
    assert out["stage"]=="UNAVAILABLE"
    assert out["recheck"]=="WAIT_CAUSAL_STAGE_FACTS"


def test_second_leg_requires_real_new_generation():
    prior=replay([BASE,FIRST,IMPULSE,PULLBACK])
    stale=dict(SECOND,generation_id="G-FIRST")
    out=replay([stale],prior=prior)
    assert out["stage"]=="HEALTHY_PULLBACK"
    assert out["blockers"]==["STALE_OR_UNBOUND_SECOND_LEG_GENERATION"]
    assert out["second_leg_generation_id"] is None


def test_second_leg_observational_watch_without_generation_never_reuses_ready():
    prior=replay([BASE,FIRST,IMPULSE,PULLBACK])
    missing=dict(SECOND,generation_id="")
    out=replay([missing],prior=prior)
    assert out["stage"]=="SECOND_LEG_REACCELERATION"
    assert out["fresh_generation_recheck_required"] is True
    assert out["second_leg_generation_id"] is None
    assert out["recheck"]=="WATCH_ONLY_WAIT_FRESH_GENERATION_NO_READY_REUSE"
    assert out["ready_mutation"] is False


def test_second_leg_requires_close_above_reclaim_level():
    prior=replay([BASE,FIRST,IMPULSE,PULLBACK])
    early=dict(SECOND,close_price=1.21,reclaim_level=1.24)
    out=replay([early],prior=prior)
    assert out["stage"]=="HEALTHY_PULLBACK"
    assert "FRESH_RECLAIM_REQUIRED" in out["blockers"]


def test_pullback_below_support_breaks_structure():
    prior=replay([BASE,FIRST,IMPULSE])
    invalid=dict(PULLBACK,close_price=1.10)
    out=replay([invalid],prior=prior)
    assert out["stage"]=="ACTIVE_MOVER"
    assert "MISSING_OR_BROKEN_FIRST_LEG_BASE_STRUCTURE" in out["blockers"]


def test_no_first_leg_high_does_not_fake_healthy_pullback():
    out=replay([BASE,FIRST,PULLBACK])
    assert out["stage"]=="EARLY_IGNITION"
    assert "MISSING_OR_BROKEN_FIRST_LEG_BASE_STRUCTURE" in out["blockers"]


def test_fake_direct_stage_transition_blocked():
    out=replay([BASE,SECOND])
    assert out["stage"]=="PRE_GAINER"
    assert "STAGE_TRANSITION_NOT_SUPPORTED:SECOND_LEG_RECLAIM_ACCEPTED" in out["blockers"]


def test_second_leg_on_new_opportunity_id_does_not_reuse_old_episode():
    prior=replay([BASE,FIRST,IMPULSE,PULLBACK])
    newopp={"symbol":"LUMIAUSDT","opportunity_id":"UO-new-episode"}
    newfirst={**FIRST, "opportunity_id":"UO-new-episode"}
    newbase={**BASE, "opportunity_id":"UO-new-episode"}
    out=replay([newbase,newfirst],prior=prior,opp=newopp)
    assert out["stage"]=="EARLY_IGNITION"
    assert out["first_generation_id"]=="G-FIRST"
    assert "PRIOR_OPPORTUNITY_EPISODE_MISMATCH_DISCARDED" in out["blockers"]
    assert out["second_leg_generation_id"] is None
    assert out["transition_count"]==2


def test_mixed_symbol_evidence_does_not_contaminate_episode():
    wrong=dict(FIRST,symbol="BTCUSDT")
    out=replay([BASE,wrong])
    assert out["stage"]=="PRE_GAINER"
    assert "OPPORTUNITY_EPISODE_IDENTITY_MISMATCH" in out["blockers"]


def test_future_event_exact_prefix_equality():
    earlier=replay([BASE,FIRST,IMPULSE],at_minutes=45)
    later=replay([BASE,FIRST,IMPULSE,PULLBACK,SECOND,EXTENDED],at_minutes=45)
    assert earlier==later


def test_event_from_future_cannot_fabricate_past_stage():
    out=replay([BASE,FIRST,IMPULSE,PULLBACK],at_minutes=15)
    assert out["stage"]=="PRE_GAINER"
    assert out["transition_count"]==1


def test_invalid_or_unattested_closed_bar_cannot_stage():
    bad=dict(FIRST,closed_bar_validated=False)
    out=replay([BASE,bad])
    assert out["stage"]=="PRE_GAINER"
    assert "UNATTESTED_CLOSED_BAR_FACT" in out["blockers"]


def test_duplicate_closed_time_is_not_double_counted():
    duplicate=dict(FIRST,source_close_time=BASE["source_close_time"])
    out=replay([BASE,duplicate])
    assert out["stage"]=="PRE_GAINER"
    assert out["transition_count"]==1
    assert "NON_MONOTONIC_OR_DUPLICATE_CLOSED_BAR" in out["blockers"]


def test_out_of_order_input_is_not_sorted_using_future_information():
    out=replay([BASE,FIRST,IMPULSE,PULLBACK,dict(FIRST,source_close_time=FIRST["source_close_time"])])
    assert out["stage"]=="HEALTHY_PULLBACK"
    assert "NON_MONOTONIC_OR_DUPLICATE_CLOSED_BAR" in out["blockers"]


def test_injected_future_outcome_ignored():
    contaminated=dict(IMPULSE,future_max_profit_pct=99999,realized_trade_pnl=100)
    assert replay([BASE,FIRST,IMPULSE])==replay([BASE,FIRST,contaminated])


def test_prior_state_round_trip_equals_single_replay():
    earlier=replay([BASE,FIRST,IMPULSE,PULLBACK])
    later=replay([SECOND,EXTENDED],prior=earlier)
    direct=replay([BASE,FIRST,IMPULSE,PULLBACK,SECOND,EXTENDED])
    for k in ("stage","stage_observed_at","first_generation_id",
              "second_leg_generation_id","first_leg_high","base_support",
              "last_source_close_time","transition_count","blockers"):
        assert later[k]==direct[k]


def test_old_prior_from_future_is_ignored_fail_closed():
    prior=replay([BASE,FIRST,IMPULSE,PULLBACK],at_minutes=500)
    prior["last_source_close_time"]=(START+timedelta(minutes=700)).isoformat()
    out=replay([BASE],prior=prior,at_minutes=100)
    assert out["stage"]=="UNAVAILABLE"
    assert "INVALID_PRIOR_CAUSAL_TIMESTAMP" in out["blockers"]


def test_missing_first_leg_generation_allows_only_observational_watch():
    bad=dict(FIRST,generation_id="")
    out=replay([BASE,bad])
    assert out["stage"]=="EARLY_IGNITION"
    assert out["first_generation_id"] is None
    assert out["ready_mutation"] is False


def test_unknown_stage_event_rejected_without_authority():
    out=replay([BASE, fact("WISHFUL_RALLY",30)])
    assert out["stage"]=="PRE_GAINER"
    assert "UNRECOGNIZED_MOVEMENT_EVENT" in out["blockers"]


def test_invalid_input_identity_raises():
    with pytest.raises(ValueError,match="IDENTITY"):
        replay_movement_stages_v1({"symbol":"BTCUSDT"},[],evaluated_at=START)


def test_missing_timeframe_rejected():
    out=replay([dict(BASE,timeframe="")])
    assert out["stage"]=="UNAVAILABLE"
    assert "TIMEFRAME_PROVENANCE_REQUIRED" in out["blockers"]


def test_bad_price_rejected():
    out=replay([dict(BASE,close_price=float("nan"))])
    assert out["stage"]=="UNAVAILABLE"
    assert "INVALID_CLOSED_PRICE" in out["blockers"]


def test_read_only_transitions_do_not_mutate_input():
    observations=[BASE,FIRST,IMPULSE,PULLBACK]
    old=[x.copy() for x in observations]
    opportunity=IDENTITY.copy()
    out=replay(observations)
    assert observations==old
    assert opportunity==IDENTITY
    assert out["transition_count"]==4



def test_new_second_leg_may_break_old_first_leg_high_without_chase_authority():
    out = replay([BASE,FIRST,IMPULSE,PULLBACK,
                  dict(SECOND,close_price=1.46,reclaim_level=1.39)])
    assert out["stage"] == "SECOND_LEG_REACCELERATION"
    assert out["ready_mutation"] is False


def test_opportunity_context_identity_must_match_current_market_context():
    opp = dict(IDENTITY,market_context_id="MC-NEW")
    correct = dict(BASE,market_context_id="MC-NEW")
    wrong = dict(FIRST,market_context_id="MC-OLD")
    out = replay([correct,wrong],opp=opp)
    assert out["stage"] == "PRE_GAINER"
    assert out["blockers"] == ["OPPORTUNITY_EPISODE_IDENTITY_MISMATCH"]


def test_market_context_change_discards_prior_stage_even_if_opportunity_same():
    original = dict(IDENTITY,market_context_id="MC-ONE")
    prior = replay([dict(BASE,market_context_id="MC-ONE")],opp=original)
    updated = dict(IDENTITY,market_context_id="MC-TWO")
    out = replay([dict(BASE,market_context_id="MC-TWO")],opp=updated,prior=prior)
    assert out["stage"] == "PRE_GAINER"
    assert out["transition_count"] == 1
    assert out["blockers"] == ["PRIOR_OPPORTUNITY_EPISODE_MISMATCH_DISCARDED"]


def test_prior_evaluated_in_future_fails_closed_even_when_source_close_old():
    prior = replay([BASE,FIRST],at_minutes=500)
    out = replay([IMPULSE],prior=prior,at_minutes=80)
    assert out["stage"] == "UNAVAILABLE"
    assert "INVALID_PRIOR_CAUSAL_TIMESTAMP" in out["blockers"]



def test_prior_with_forged_trading_authority_discarded():
    prior = replay([BASE,FIRST,IMPULSE,PULLBACK])
    prior["decision_authority"] = "READY"
    o = replay([BASE], prior=prior)
    assert o["stage"] == "PRE_GAINER"
    assert o["transition_count"] == 1
    assert "PRIOR_OPPORTUNITY_EPISODE_MISMATCH_DISCARDED" in o["blockers"]


def test_prior_without_exact_model_discarded():
    prior = replay([BASE,FIRST,IMPULSE,PULLBACK])
    prior["model"] = "LEGACY_STAGE_NOT_PROVENANCED"
    out = replay([BASE], prior=prior)
    assert out["stage"] == "PRE_GAINER"
    assert out["transition_count"] == 1


def test_normal_pre_gainer_does_not_need_generation_or_new_ready():
    out = replay([BASE])
    assert out["first_generation_id"] is None
    assert out["stage"] == "PRE_GAINER"
    assert out["ready_mutation"] is False
    assert out["recheck"] == "WAIT_CAUSAL_STAGE_FACTS"
