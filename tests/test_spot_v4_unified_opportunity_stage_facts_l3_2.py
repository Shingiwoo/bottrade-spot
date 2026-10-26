"""L3.2 contract tests against actual Native HTF/Generation packet field names."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest

from screener_v33.spot_v4.unified_opportunity_v1 import (
    derive_movement_stage_facts_v1,
    replay_movement_stages_v1,
)

UTC = timezone.utc
NOW = datetime(2026, 10, 11, 11, 2, tzinfo=UTC)
CURRENT_CLOSE = datetime(2026, 10, 11, 11, 0, tzinfo=UTC)
PAST_CLOSE = CURRENT_CLOSE - timedelta(hours=1)
PREV = CURRENT_CLOSE - timedelta(hours=2)
OPP = {
    "opportunity_id": "UO-causal-LUMIA-episode-A",
    "symbol": "LUMIAUSDT",
    "market_context_id": "MC-current-episode",
}


def iso(time):
    return time.isoformat()


def pattern(status="UNAVAILABLE", *, direction="BULLISH",
            confirmed=PAST_CLOSE, pivot=CURRENT_CLOSE, label="DOUBLE_BOTTOM"):
    return {
        "pattern_label": label,
        "timeframe": "1h",
        "pattern_status": status,
        "direction": direction,
        "causal_boundary_verified": True,
        "source_close_time": iso(CURRENT_CLOSE),
        "pivot_confirmation_time": iso(pivot) if status != "UNAVAILABLE" else None,
        "confirmation_close_time": iso(confirmed) if status == "CONFIRMED" else None,
        "pivot_anchors": [
            {"kind": "LOW", "price": 101, "confirmed_at": iso(PREV)},
            {"kind": "HIGH", "price": 117, "confirmed_at": iso(pivot)},
        ] if status != "UNAVAILABLE" else [],
        "neckline": 107,
        "decision_authority": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
    }


def packet():
    from screener_v33.spot_v4.unified_opportunity_v1 import _L32_BULLISH_SHAPES

    def tf(name, stamp):
        return {
            "timeframe": name,
            "status": "PASS",
            "available": True,
            "causal_boundary_verified": True,
            "closed_bar_cutoff": iso(stamp),
            "latest_close": 112.0,
            "structure": {
                "latest_high": {"price": 118, "label": "HH",
                                "confirmed_at": iso(PREV)},
                "latest_low": {"price": 102, "label": "HL",
                               "confirmed_at": iso(PREV)},
                "last_event": None,
                "bias": "BULLISH",
            },
            "pattern_evidence": {
                label: pattern(label=label) for label in _L32_BULLISH_SHAPES
            } if name == "1h" else {},
        }
    return {
        "model": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
        "symbol": OPP["symbol"],
        "market_data_as_of": iso(NOW),
        "status": "PASS",
        "complete": True,
        "causal_boundary_verified": True,
        "decision_authority": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "timeframes": {
            "1h": tf("1h", CURRENT_CLOSE),
            "4h": tf("4h", CURRENT_CLOSE-timedelta(hours=2)),
            "1d": tf("1d", CURRENT_CLOSE-timedelta(hours=20)),
        },
        "closed_bar_cutoffs": {
            "1h": iso(CURRENT_CLOSE),
            "4h": iso(CURRENT_CLOSE-timedelta(hours=2)),
            "1d": iso(CURRENT_CLOSE-timedelta(hours=20)),
        },
    }


def prior(stage):
    facts = [
        ("BASE_CONFIRMED", PREV, 101.0, None),
        ("FIRST_RECLAIM_ACCEPTED", PREV+timedelta(minutes=15), 107.0, "G1"),
        ("IMPULSE_CONTINUATION_ACCEPTED", PREV+timedelta(minutes=30), 112.0, None),
        ("PULLBACK_SUPPORT_HELD", PREV+timedelta(minutes=45), 110.0, None),
    ]
    limit = {
        "PRE_GAINER": 1, "EARLY_IGNITION": 2,
        "ACTIVE_MOVER": 3, "HEALTHY_PULLBACK": 4,
    }[stage]
    observations = []
    for kind, at, price, gen in facts[:limit]:
        value = {
            "event_kind": kind, "symbol": OPP["symbol"],
            "opportunity_id": OPP["opportunity_id"],
            "market_context_id": OPP["market_context_id"],
            "source_close_time": iso(at), "timeframe": "1h",
            "close_price": price, "closed_bar_validated": True,
            "generation_id": gen,
        }
        if kind == "IMPULSE_CONTINUATION_ACCEPTED":
            value["first_leg_high"] = 118.0
        if kind == "PULLBACK_SUPPORT_HELD":
            value["base_support"] = 102.0
        observations.append(value)
    return replay_movement_stages_v1(OPP, observations, evaluated_at=PAST_CLOSE)


def gen_registry(name="G2", parent="G1", *, start=PAST_CLOSE):
    return {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "decision_authority": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "evaluated_at": iso(NOW),
        "contexts": [{
            **OPP, "generation_alive": True,
            "generation": {
                "generation_id": name, "parent_generation_id": parent,
                "started_at": iso(start),
                "status": "ACTIVE_RESEARCH",
            },
        }],
    }


def bridge(native=None, *, current_prior=None, generation=None, opp=None, at=None):
    return derive_movement_stage_facts_v1(
        opp or OPP, native if native is not None else packet(),
        evaluated_at=at or NOW,
        prior_stage=current_prior, generation_state=generation,
    )


def assert_read_only(out):
    assert out["decision_authority"] == "NONE"
    assert out["execution_effect"] == "NONE"
    for key in ("generation_mutation", "ready_mutation", "paper_mutation",
                "telegram_mutation", "be_mutation", "live_order_change"):
        assert out[key] is False


def test_full_m11_lifecycle_progression_is_event_sourced_not_return_inferred():
    def fact(kind, at, price, **extra):
        return {
            "event_kind": kind,
            "symbol": OPP["symbol"],
            "opportunity_id": OPP["opportunity_id"],
            "market_context_id": OPP["market_context_id"],
            "source_close_time": iso(at),
            "timeframe": "1h",
            "close_price": price,
            "closed_bar_validated": True,
            **extra,
        }

    observations = [
        fact("BASE_CONFIRMED", PREV, 101.0),
        fact(
            "FIRST_RECLAIM_ACCEPTED",
            PREV + timedelta(minutes=15),
            107.0,
            generation_id="G1",
        ),
        fact(
            "IMPULSE_CONTINUATION_ACCEPTED",
            PREV + timedelta(minutes=30),
            112.0,
            first_leg_high=118.0,
        ),
        fact(
            "PULLBACK_SUPPORT_HELD",
            PREV + timedelta(minutes=45),
            110.0,
            base_support=102.0,
        ),
        fact(
            "SECOND_LEG_RECLAIM_ACCEPTED",
            PAST_CLOSE,
            112.0,
            generation_id="G2",
            reclaim_level=107.0,
        ),
        fact(
            "EXPANSION_EXTENDED",
            PAST_CLOSE + timedelta(minutes=15),
            121.0,
        ),
        fact(
            "EXPANSION_REJECTED",
            PAST_CLOSE + timedelta(minutes=30),
            116.0,
        ),
    ]
    state = replay_movement_stages_v1(
        OPP,
        observations,
        evaluated_at=NOW,
    )
    assert [row["to"] for row in state["transitions"]] == [
        "PRE_GAINER",
        "EARLY_IGNITION",
        "ACTIVE_MOVER",
        "HEALTHY_PULLBACK",
        "SECOND_LEG_REACCELERATION",
        "POST_EXPANSION",
        "POST_EXPANSION_REJECTION",
    ]
    assert state["stage"] == "POST_EXPANSION_REJECTION"
    assert state["first_generation_id"] == "G1"
    assert state["second_leg_generation_id"] == "G2"
    assert state["decision_authority"] == "NONE"
    assert state["ready_mutation"] is False

    failed = replay_movement_stages_v1(
        OPP,
        [
            fact("BASE_CONFIRMED", PREV, 101.0),
            fact(
                "FIRST_RECLAIM_ACCEPTED",
                PREV + timedelta(minutes=15),
                107.0,
                generation_id="G1",
            ),
            fact(
                "IGNITION_FAILED",
                PREV + timedelta(minutes=30),
                99.0,
            ),
        ],
        evaluated_at=NOW,
    )
    assert failed["stage"] == "FAILED_IGNITION"
    assert [row["to"] for row in failed["transitions"]] == [
        "PRE_GAINER",
        "EARLY_IGNITION",
        "FAILED_IGNITION",
    ]
    assert failed["decision_authority"] == "NONE"
    assert failed["ready_mutation"] is False


def test_no_real_source_trigger_is_not_invented():
    out=bridge()
    assert out["status"] == "NO_NEW_VERIFIED_STAGE_EVENT"
    assert out["facts"] == []
    assert_read_only(out)


def test_forming_new_right_confirmed_pivot_creates_base_only():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"] = pattern("FORMING")
    out=bridge(snap)
    assert out["status"]=="PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
    assert len(out["facts"]) == 1
    assert out["facts"][0]["event_kind"]=="BASE_CONFIRMED"
    assert out["facts"][0]["pattern_label"]=="DOUBLE_BOTTOM"
    assert out["facts"][0]["source_close_time"]==iso(CURRENT_CLOSE)
    assert_read_only(out)
    replay=replay_movement_stages_v1(OPP,out["facts"],evaluated_at=NOW)
    assert replay["stage"]=="PRE_GAINER"
    assert replay["ready_mutation"] is False


def test_new_closed_confirmed_breakout_uses_prior_pre_gainer():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"] = pattern(
        "CONFIRMED",confirmed=CURRENT_CLOSE,pivot=PAST_CLOSE
    )
    old=prior("PRE_GAINER")
    out=bridge(snap,current_prior=old)
    assert out["status"]=="PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
    assert out["facts"][0]["event_kind"]=="FIRST_RECLAIM_ACCEPTED"
    assert out["facts"][0]["generation_id"] is None
    evolved=replay_movement_stages_v1(OPP,out["facts"],prior_stage=old,evaluated_at=NOW)
    assert evolved["stage"]=="EARLY_IGNITION"
    assert evolved["first_generation_id"] is None
    assert evolved["ready_mutation"] is False


def test_closed_bos_with_confirmed_earlier_pivot_matures_active_mover():
    snap=packet()
    snap["timeframes"]["1h"]["structure"]["last_event"] = {
        "event_at":iso(CURRENT_CLOSE),"pivot_confirmed_at":iso(PAST_CLOSE),
        "kind":"BOS","direction":"BULLISH","level":108.0,
    }
    old=prior("EARLY_IGNITION")
    out=bridge(snap,current_prior=old)
    assert out["status"]=="PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
    assert out["facts"][0]["event_kind"]=="IMPULSE_CONTINUATION_ACCEPTED"
    assert out["facts"][0]["first_leg_high"]==118.0
    assert replay_movement_stages_v1(
        OPP,out["facts"],prior_stage=old,evaluated_at=NOW
    )["stage"]=="ACTIVE_MOVER"


def test_just_confirmed_higher_low_matures_healthy_pullback():
    snap=packet()
    snap["timeframes"]["1h"]["structure"]["latest_low"]["confirmed_at"]=iso(CURRENT_CLOSE)
    old=prior("ACTIVE_MOVER")
    out=bridge(snap,current_prior=old)
    assert out["facts"][0]["event_kind"]=="PULLBACK_SUPPORT_HELD"
    assert out["facts"][0]["base_support"]==102.0
    assert replay_movement_stages_v1(
        OPP,out["facts"],prior_stage=old,evaluated_at=NOW
    )["stage"]=="HEALTHY_PULLBACK"


def test_second_leg_has_generation_parent_and_accepted_breakout():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        "CONFIRMED", confirmed=CURRENT_CLOSE,pivot=PAST_CLOSE
    )
    old=prior("HEALTHY_PULLBACK")
    out=bridge(snap,current_prior=old,generation=gen_registry())
    assert out["facts"][0]["event_kind"]=="SECOND_LEG_RECLAIM_ACCEPTED"
    assert out["facts"][0]["generation_id"]=="G2"
    assert out["facts"][0]["reclaim_level"]==107
    evolved=replay_movement_stages_v1(OPP,out["facts"],prior_stage=old,evaluated_at=NOW)
    assert evolved["stage"]=="SECOND_LEG_REACCELERATION"
    assert evolved["second_leg_generation_id"]=="G2"
    assert_read_only(out)


def test_second_leg_without_generation_is_watch_only_not_ready():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        "CONFIRMED", confirmed=CURRENT_CLOSE,pivot=PAST_CLOSE
    )
    old=prior("HEALTHY_PULLBACK")
    out=bridge(snap,current_prior=old)
    assert out["facts"][0]["generation_id"] is None
    evolved=replay_movement_stages_v1(OPP,out["facts"],prior_stage=old,evaluated_at=NOW)
    assert evolved["fresh_generation_recheck_required"] is True
    assert evolved["ready_mutation"] is False


@pytest.mark.parametrize("name,parent", [
    ("G1","G1"),("G2","UNKNOWN"),("G2",""),("G-OLD","G-OLDER"),
])
def test_second_leg_generation_identity_parent_reused_or_unknown_rejected(name,parent):
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        "CONFIRMED", confirmed=CURRENT_CLOSE,pivot=PAST_CLOSE
    )
    out=bridge(snap,current_prior=prior("HEALTHY_PULLBACK"),
               generation=gen_registry(name,parent))
    assert out["facts"]==[]
    assert out["blockers"]==["SECOND_LEG_GENERATION_PARENT_LINEAGE_INVALID"]


def test_old_breakout_never_becomes_new_ignition():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        "CONFIRMED",confirmed=PAST_CLOSE,pivot=PREV
    )
    assert bridge(snap,current_prior=prior("PRE_GAINER"))["facts"]==[]


def test_old_pivot_does_not_invent_new_base():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        "FORMING",pivot=PAST_CLOSE
    )
    assert bridge(snap)["facts"]==[]


@pytest.mark.parametrize("change", [
    lambda n:n.update(complete=False),
    lambda n:n.update(causal_boundary_verified=False),
    lambda n:n.update(model="OTHER"),
    lambda n:n.update(symbol="BTCUSDT"),
    lambda n:n.update(status="WAIT_HTF_STRUCTURE"),
    lambda n:n.update(ready_mutation=True),
])
def test_native_packet_bad_model_identity_completion_fail_closed(change):
    snap=packet()
    change(snap)
    out=bridge(snap)
    assert out["facts"]==[]
    assert out["blockers"]==["NATIVE_PACKET_IDENTITY_OR_CAUSAL_GATE_FAILED"]


def test_asof_packet_cannot_be_future():
    snap=packet()
    snap["market_data_as_of"]=iso(NOW+timedelta(hours=1))
    out=bridge(snap)
    assert out["blockers"]==["NATIVE_PACKET_ASOF_MISSING_OR_FUTURE"]


@pytest.mark.parametrize("tf",["1h","4h","1d"])
def test_future_closed_bar_rejected_for_each_timeframe(tf):
    snap=packet()
    snap["timeframes"][tf]["closed_bar_cutoff"]=iso(NOW+timedelta(hours=1))
    snap["closed_bar_cutoffs"][tf]=iso(NOW+timedelta(hours=1))
    out=bridge(snap)
    assert out["facts"]==[]
    assert out["blockers"]==["NATIVE_TIMEFRAME_FUTURE_OR_MISSING:"+tf]


@pytest.mark.parametrize("tf",["1h","4h","1d"])
def test_unavailable_timeframe_blocks_inference(tf):
    snap=packet()
    snap["timeframes"][tf]["causal_boundary_verified"]=False
    out=bridge(snap)
    assert out["facts"]==[]
    assert out["blockers"]==["NATIVE_TIMEFRAME_UNATTESTED:"+tf]


def test_stale_1h_source_cannot_be_promoted():
    snap=packet()
    stale=CURRENT_CLOSE-timedelta(hours=4)
    snap["timeframes"]["1h"]["closed_bar_cutoff"]=iso(stale)
    snap["closed_bar_cutoffs"]["1h"]=iso(stale)
    out=bridge(snap)
    assert out["blockers"]==["NATIVE_TIMEFRAME_STALE:1h"]


def test_mismatched_top_level_cutoff_is_not_provenance():
    snap=packet()
    snap["closed_bar_cutoffs"]["1h"]=iso(PAST_CLOSE)
    assert bridge(snap)["blockers"]==["NATIVE_TOP_LEVEL_CUTOFF_PARITY_MISMATCH:1h"]


def test_mismatched_prior_opportunity_id_is_blocked():
    old=prior("PRE_GAINER")
    old["opportunity_id"]="UO-wrong"
    assert bridge(current_prior=old)["blockers"]==["PRIOR_STAGE_PROVENANCE_MISMATCH"]


def test_prior_same_bar_is_idempotent():
    old=prior("PRE_GAINER")
    old["last_source_close_time"]=iso(CURRENT_CLOSE)
    out=bridge(current_prior=old)
    assert out["status"]=="NO_NEW_CLOSED_HTF_BAR"
    assert out["facts"]==[]


def test_opposite_pattern_bearish_not_bullish_stage():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        "CONFIRMED",direction="BEARISH",confirmed=CURRENT_CLOSE,pivot=PAST_CLOSE
    )
    assert bridge(snap,current_prior=prior("PRE_GAINER"))["facts"]==[]


def test_pattern_confirmation_from_future_rejected():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        "CONFIRMED",confirmed=NOW+timedelta(minutes=10),pivot=PAST_CLOSE
    )
    assert bridge(snap,current_prior=prior("PRE_GAINER"))["blockers"]==[
        "PATTERN_BREAKOUT_TIME_INVALID:DOUBLE_BOTTOM"
    ]


def test_unconfirmed_pivot_from_future_rejected():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern(
        "FORMING",pivot=NOW+timedelta(minutes=10)
    )
    assert bridge(snap)["blockers"]==["PATTERN_PIVOT_CONFIRMATION_INVALID:DOUBLE_BOTTOM"]


def test_future_structure_low_confirmation_rejected():
    snap=packet()
    snap["timeframes"]["1h"]["structure"]["latest_low"]["confirmed_at"]=iso(
        NOW+timedelta(hours=1)
    )
    assert bridge(snap)["blockers"]==["NATIVE_LOW_PIVOT_CONFIRMATION_FROM_FUTURE"]


def test_future_bos_rejected():
    snap=packet()
    snap["timeframes"]["1h"]["structure"]["last_event"]={
        "event_at":iso(NOW+timedelta(minutes=1))
    }
    assert bridge(snap)["blockers"]==["NATIVE_BOS_EVENT_FROM_FUTURE"]


@pytest.mark.parametrize("change,reason",[
    (lambda g:g.update(model="SPOOF"),"GENERATION_PACKET_MODEL_OR_ASOF_INVALID"),
    (lambda g:g.update(evaluated_at=iso(NOW+timedelta(minutes=1))),"GENERATION_PACKET_MODEL_OR_ASOF_INVALID"),
    (lambda g:g["contexts"][0].update(symbol="BTCUSDT"),"GENERATION_EXACT_OPPORTUNITY_CONTEXT_JOIN_FAILED"),
    (lambda g:g["contexts"][0].update(market_context_id="MC-OTHER"),"GENERATION_EXACT_OPPORTUNITY_CONTEXT_JOIN_FAILED"),
])
def test_generation_packet_identity_asof_guards(change,reason):
    state=gen_registry()
    change(state)
    assert bridge(generation=state)["blockers"]==[reason]


def test_generation_started_after_source_bar_does_not_backdate():
    out=bridge(generation=gen_registry(start=NOW))
    assert out["blockers"]==["GENERATION_STARTED_AFTER_SOURCE_BAR"]


def test_injected_outcome_fields_are_not_consumed():
    snap=packet()
    snap["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=pattern("FORMING")
    expected=bridge(snap)
    snap["future_max_gain_pct"]=9999
    snap["future_profit"]=1e8
    snap["timeframes"]["1h"]["future_tp1_first"]=True
    assert bridge(snap)==expected


def test_source_mirror_packet_has_no_synthetic_positive_inference():
    # An actual builder call must produce the same Native HTF field contract,
    # and a normal price snapshot must not be mistaken for a fabricated event.
    import importlib.util
    from pathlib import Path
    from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure
    path=Path(__file__).with_name("test_spot_v4_native_htf_structure_v1.py")
    spec=importlib.util.spec_from_file_location("native_fixture",path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    produced=build_native_htf_structure(
        client=module.HTFClient(),symbol=OPP["symbol"],
        as_of=module.AS_OF
    )
    effective=module.AS_OF
    out=derive_movement_stage_facts_v1(
        OPP,produced,evaluated_at=effective
    )
    assert out["decision_authority"]=="NONE"
    assert out["ready_mutation"] is False
    assert len(out["facts"]) <= 1
    assert out["status"] in ("NO_NEW_VERIFIED_STAGE_EVENT",
                             "PASS_CAUSAL_STAGE_FACT_WATCH_ONLY")



def test_future_high_pivot_is_not_causal():
    snap = packet()
    snap["timeframes"]["1h"]["structure"]["latest_high"]["confirmed_at"] = iso(NOW+timedelta(minutes=15))
    assert bridge(snap)["blockers"] == ["NATIVE_HIGH_PIVOT_CONFIRMATION_FROM_FUTURE"]


def test_bilateral_direction_must_be_matched_to_actual_closed_breakout():
    snap=packet()
    bad=pattern("CONFIRMED",direction="BULLISH",confirmed=CURRENT_CLOSE,
                pivot=PAST_CLOSE,label="SYMMETRICAL_TRIANGLE")
    bad["breakout_direction"]="BEARISH"
    snap["timeframes"]["1h"]["pattern_evidence"]["SYMMETRICAL_TRIANGLE"]=bad
    out=bridge(snap,current_prior=prior("PRE_GAINER"))
    assert out["facts"]==[]
    assert out["blockers"] == ["BILATERAL_BREAKOUT_DIRECTION_MISMATCH:SYMMETRICAL_TRIANGLE"]


def test_future_prior_evaluated_time_fails_closed():
    current=prior("PRE_GAINER")
    current["evaluated_at"]=iso(NOW+timedelta(minutes=15))
    assert bridge(current_prior=current)["blockers"]==["PRIOR_STAGE_ASOF_FROM_FUTURE"]


def test_future_prior_source_time_fails_closed():
    current=prior("PRE_GAINER")
    current["last_source_close_time"]=iso(NOW+timedelta(minutes=15))
    assert bridge(current_prior=current)["blockers"]==["PRIOR_STAGE_SOURCE_FROM_FUTURE"]


def test_generation_invalid_rows_payload_fails_closed():
    state=gen_registry()
    state["contexts"]="NOT_A_LIST"
    assert bridge(generation=state)["blockers"]==["GENERATION_CONTEXT_ROWS_INVALID"]


def test_generation_duplicate_same_opportunity_context_is_rejected():
    state=gen_registry()
    state["contexts"].append(deepcopy(state["contexts"][0]))
    assert bridge(generation=state)["blockers"]==["GENERATION_EXACT_OPPORTUNITY_CONTEXT_JOIN_FAILED"]


def test_bearish_pole_does_not_auto_infer_bullish_pre_gainer():
    snap=packet()
    bearish=pattern("FORMING",direction="UNRESOLVED",label="SYMMETRICAL_PENNANT")
    bearish["pole"]={"direction":"BEARISH"}
    snap["timeframes"]["1h"]["pattern_evidence"]["SYMMETRICAL_PENNANT"]=bearish
    out=bridge(snap)
    assert out["facts"]==[]
    assert out["status"]=="NO_NEW_VERIFIED_STAGE_EVENT"
    assert out["decision_authority"]=="NONE"



@pytest.mark.parametrize("field", ["ready_mutation","paper_mutation","be_mutation","live_order_change"])
def test_no_native_execution_mutation_contract_is_accepted(field):
    snap=packet()
    snap[field]=True
    assert bridge(snap)["blockers"]==["NATIVE_PACKET_IDENTITY_OR_CAUSAL_GATE_FAILED"]


@pytest.mark.parametrize("field", ["ready_mutation","paper_mutation","be_mutation","live_order_change"])
def test_no_generation_execution_mutation_contract_is_accepted(field):
    gen=gen_registry()
    gen.update(paper_mutation=False,be_mutation=False,live_order_change=False)
    gen[field]=True
    assert bridge(generation=gen)["blockers"]==["GENERATION_PACKET_MODEL_OR_ASOF_INVALID"]


def test_missing_required_bullish_pattern_evidence_fails_closed():
    snap=packet()
    del snap["timeframes"]["1h"]["pattern_evidence"]["FALLING_WEDGE"]
    assert bridge(snap)["blockers"]==["PATTERN_EVIDENCE_MISSING:FALLING_WEDGE"]
