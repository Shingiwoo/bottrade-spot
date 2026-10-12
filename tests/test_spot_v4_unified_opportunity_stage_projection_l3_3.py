"""L3.3 optional stage continuity read model — no writer or trade authority."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json

import pytest

from screener_v33.spot_v4.unified_opportunity_v1 import (
    build_registry,
    project_movement_stage_registry_v1,
    replay_movement_stages_v1,
)
from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure

BASE = datetime(2026, 10, 10, 10, 0, tzinfo=timezone.utc)


def ts(m):
    return (BASE+timedelta(minutes=m)).isoformat()


def registry(*symbols, minutes=0, previous=None, episodes=None):
    # Uses the real Unified Opportunity builder and its real lineage format.
    rows=[]
    for symbol in symbols:
        row={
            "symbol": symbol, "selected": True,
            "first_discovered_at": ts((episodes or {}).get(symbol,-60)),
            "checkpoint_price": 1.0, "rank": len(rows)+1,
        }
        rows.append(row)
    return build_registry(
        pure_snapshot={
            "model": "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1",
            "observed_at":ts(minutes),
            "candidates":rows,
        },
        fresh_snapshot={
            "metadata":{"model":"FRESH_ROTATION_TOP10_V1_2",
                        "captured_at_utc":ts(minutes)},
            "candidates":[],
        },
        prior_state=previous,evaluated_at=ts(minutes),
    )


def project(state, *, minutes=0, native=None, prior=None, generation=None, at=None):
    return project_movement_stage_registry_v1(
        state, native or {}, evaluated_at=ts(minutes) if at is None else at,
        prior_projection=prior, generation_state=generation,
    )


def build_stage(opportunity, *, current_time=0):
    fact={
        "opportunity_id":opportunity["opportunity_id"],
        "symbol":opportunity["symbol"],
        "event_kind":"BASE_CONFIRMED",
        "timeframe":"1h",
        "close_price":1.0,
        "closed_bar_validated":True,
        "source_close_time":ts(current_time),
    }
    return replay_movement_stages_v1(
        opportunity,[fact],evaluated_at=ts(current_time)
    )


def with_stage(projection, *, symbol, stage, status="NO_NEW_VERIFIED_STAGE_EVENT"):
    output=deepcopy(projection)
    record=next(r for r in output["records"] if r["symbol"]==symbol)
    record["stage_state"]=deepcopy(stage)
    record["stage"]=stage["stage"]
    record["phase_status"]=status
    return output


def test_real_registry_is_valid_and_starts_unknown_without_native_packet():
    source=registry("AAAUSDT",minutes=1)
    result=project(source,minutes=1)
    assert result["records"][0]["presence"]=="ACTIVE"
    assert result["records"][0]["stage"]=="UNAVAILABLE"
    assert result["records"][0]["phase_status"]=="WAIT_NATIVE_PACKET"
    assert result["records"][0]["currently_verified"] is False
    assert result["persistence_effect"]=="NONE_SOURCE_ONLY_PROJECTION"
    assert result["decision_authority"]=="NONE"
    assert result["ready_mutation"] is False
    assert result["counts"]["active"]==1


def test_repeat_without_producer_retains_same_stage_historical_only():
    one=registry("AAAUSDT",minutes=1)
    base=project(one,minutes=1)
    stage=build_stage(one["opportunities"][0])
    prior=with_stage(base,symbol="AAAUSDT",stage=stage)
    two=registry("AAAUSDT",minutes=2,previous=one)
    current=project(two,minutes=2,prior=prior)
    assert current["records"][0]["stage"]=="PRE_GAINER"
    assert current["records"][0]["currently_verified"] is False
    assert current["records"][0]["phase_status"]=="WAIT_NATIVE_PACKET"
    assert current["records"][0]["stage_state"]["transition_count"]==1
    assert current["counts"]["stage_transitions"]==0
    assert prior["records"][0]["stage_state"]["evaluated_at"]==ts(0)


def test_disappearance_marks_dormant_never_active_ready():
    old=registry("AAAUSDT",minutes=1)
    proj=project(old,minutes=1)
    stage=build_stage(old["opportunities"][0])
    proj=with_stage(proj,symbol="AAAUSDT",stage=stage)
    empty=registry(minutes=2,previous=old)
    next_projection=project(empty,minutes=2,prior=proj)
    assert next_projection["records"][0]["presence"]=="DORMANT"
    assert next_projection["records"][0]["stage"]=="PRE_GAINER"
    assert next_projection["records"][0]["phase_status"]=="DORMANT_NOT_ACTIVE_WATCH"
    assert next_projection["records"][0]["currently_verified"] is False
    assert next_projection["counts"]=={"active":0,"dormant":1,"currently_verified":0,"stage_transitions":0}
    assert next_projection["events"][0]["event"]=="OPPORTUNITY_DORMANT"
    assert next_projection["ready_mutation"] is False


def test_same_episode_reappears_within_grace_continuity():
    first=registry("AAAUSDT",minutes=1)
    projected=with_stage(project(first,minutes=1),
                         symbol="AAAUSDT",stage=build_stage(first["opportunities"][0]))
    empty=registry(minutes=2,previous=first)
    dormant=project(empty,minutes=2,prior=projected)
    restored=registry("AAAUSDT",minutes=3,previous=empty)
    assert restored["opportunities"][0]["opportunity_id"] == first["opportunities"][0]["opportunity_id"]
    resumed=project(restored,minutes=3,prior=dormant)
    assert resumed["records"][0]["stage"]=="PRE_GAINER"
    assert resumed["records"][0]["presence"]=="ACTIVE"
    assert resumed["records"][0]["currently_verified"] is False
    assert "OPPORTUNITY_RESUMED_SAME_EPISODE" in [x["event"] for x in resumed["events"]]


def test_episode_reset_after_large_gap_does_not_reuse_stage():
    first=registry("AAAUSDT",minutes=1)
    projected=with_stage(project(first,minutes=1),
                         symbol="AAAUSDT",stage=build_stage(first["opportunities"][0]))
    absent=registry(minutes=2,previous=first)
    dormant=project(absent,minutes=2,prior=projected)
    # Existing owner identity grace is 24 hours, not a trading timeout.
    future=registry("AAAUSDT",minutes=60*25,previous=absent)
    assert future["opportunities"][0]["opportunity_id"] != first["opportunities"][0]["opportunity_id"]
    output=project(future,minutes=60*25,prior=dormant)
    assert output["records"][0]["stage"]=="UNAVAILABLE"
    assert output["records"][0]["stage_state"]["transition_count"]==0
    assert output["events"][0]["event"]=="STAGE_EPISODE_SUPERSEDED"
    assert output["events"][0]["previous_opportunity_id"]==first["opportunities"][0]["opportunity_id"]


def test_context_change_discards_stage_even_if_opportunity_id_matches():
    source=registry("AAAUSDT",minutes=1)
    source["opportunities"][0]["market_context_id"]="MC-A"
    initial=project(source,minutes=1)
    staged=with_stage(initial,symbol="AAAUSDT",
        stage=build_stage(source["opportunities"][0]))
    two=registry("AAAUSDT",minutes=2,previous=source)
    two["opportunities"][0]["market_context_id"]="MC-B"
    output=project(two,minutes=2,prior=staged)
    assert output["records"][0]["stage"]=="UNAVAILABLE"
    assert output["events"][0]["event"]=="STAGE_EPISODE_SUPERSEDED"


def test_independent_symbols_never_share_stage_or_generation():
    one=registry("AAAUSDT","BBBUSDT",minutes=1)
    projected=project(one,minutes=1)
    staged=with_stage(projected,symbol="AAAUSDT",
                      stage=build_stage(next(r for r in one["opportunities"] if r["symbol"]=="AAAUSDT")))
    two=registry("AAAUSDT","BBBUSDT",minutes=2,previous=one)
    out=project(two,minutes=2,prior=staged)
    states={x["symbol"]:x["stage"] for x in out["records"]}
    assert states=={"AAAUSDT":"PRE_GAINER","BBBUSDT":"UNAVAILABLE"}


def test_inactive_history_is_not_spuriously_regained_on_empty_union():
    one=registry("AAAUSDT",minutes=1)
    stage=build_stage(one["opportunities"][0])
    projected=with_stage(project(one,minutes=1),symbol="AAAUSDT",stage=stage)
    empty=registry(minutes=2,previous=one)
    dormant=project(empty,minutes=2,prior=projected)
    empty_again=registry(minutes=3,previous=empty)
    again=project(empty_again,minutes=3,prior=dormant)
    assert again["records"][0]["presence"]=="DORMANT"
    assert again["records"][0]["stage"]=="PRE_GAINER"
    assert again["events"]==[]


def test_json_round_trip_preserves_stage_history():
    one=registry("AAAUSDT",minutes=1)
    stage=build_stage(one["opportunities"][0])
    raw=with_stage(project(one,minutes=1),symbol="AAAUSDT",stage=stage)
    decoded=json.loads(json.dumps(raw))
    two=registry("AAAUSDT",minutes=2,previous=one)
    out=project(two,minutes=2,prior=decoded)
    assert out["records"][0]["stage"]=="PRE_GAINER"
    assert out["records"][0]["stage_state"]["last_source_close_time"]==ts(0)


def test_does_not_mutate_inputs():
    one=registry("AAAUSDT",minutes=1)
    prior=project(one,minutes=1)
    clone_registry=deepcopy(one)
    clone_prior=deepcopy(prior)
    project(one,minutes=2,prior=prior)
    assert one==clone_registry
    assert prior==clone_prior


def test_unknown_prior_stage_is_not_inherited_as_a_fake_confirmed_stage():
    first=registry("AAAUSDT",minutes=1)
    projection=project(first,minutes=1)
    second=registry("AAAUSDT",minutes=2,previous=first)
    projected=project(second,minutes=2,prior=projection)
    assert projected["records"][0]["stage"]=="UNAVAILABLE"
    assert projected["records"][0]["stage_state"]["blockers"]==[]


def test_present_without_previous_history_does_not_retrofit_past():
    first=registry("AAAUSDT",minutes=1)
    gone=registry(minutes=2,previous=first)
    appeared=registry("AAAUSDT",minutes=3,previous=gone)
    output=project(appeared,minutes=3)
    assert output["records"][0]["stage"]=="UNAVAILABLE"
    assert output["events"][0]["event"]=="STAGE_HISTORY_UNAVAILABLE"


@pytest.mark.parametrize("field,bad",[
    ("model","OTHER"),("schema_version","2.0.0"),
    ("execution_effect","TRADE"),("ready_mutation",True),
    ("paper_mutation",True),("live_order_change",True),
])
def test_registry_bad_execution_model_or_schema_rejected(field,bad):
    reg=registry("AAAUSDT",minutes=1)
    reg[field]=bad
    with pytest.raises(ValueError,match="L33_OPPORTUNITY_REGISTRY_CONTRACT_INVALID"):
        project(reg,minutes=1)


def test_future_registry_evaluation_rejected():
    reg=registry("AAAUSDT",minutes=1)
    with pytest.raises(ValueError,match="SOURCE_FUTURE_OR_STALE"):
        project(reg,minutes=0)


def test_stale_registry_evaluation_rejected():
    reg=registry("AAAUSDT",minutes=1)
    with pytest.raises(ValueError,match="SOURCE_FUTURE_OR_STALE"):
        project(reg,minutes=60)


def test_lineage_missing_fails_closed():
    reg=registry("AAAUSDT",minutes=1)
    reg.pop("identity_lineage")
    with pytest.raises(ValueError,match="LINEAGE_REQUIRED"):
        project(reg,minutes=1)


def test_lineage_opportunity_id_mismatch_fails_closed():
    reg=registry("AAAUSDT",minutes=1)
    reg["identity_lineage"]["records"][0]["opportunity_id"]="OTHER"
    with pytest.raises(ValueError,match="LINEAGE_IDENTITY_MISMATCH"):
        project(reg,minutes=1)


def test_lineage_episode_flag_mismatch_fails_closed():
    reg=registry("AAAUSDT",minutes=1)
    reg["identity_lineage"]["records"][0]["active_last_cycle"]=False
    with pytest.raises(ValueError,match="ACTIVE_LINEAGE_FLAG"):
        project(reg,minutes=1)


def test_duplicate_current_symbols_fails_closed():
    reg=registry("AAAUSDT",minutes=1)
    reg["opportunities"].append(deepcopy(reg["opportunities"][0]))
    with pytest.raises(ValueError,match="DUPLICATE_OR_INVALID_OPPORTUNITY"):
        project(reg,minutes=1)


@pytest.mark.parametrize("field,bad",[
    ("model","OTHER"),("schema_version","9"),("decision_authority","BUY"),
    ("ready_mutation",True),("paper_mutation",True),
    ("be_mutation",True),("live_order_change",True),
])
def test_prior_wrong_authority_or_schema_not_allowed(field,bad):
    reg=registry("AAAUSDT",minutes=1)
    prior=project(reg,minutes=1)
    prior[field]=bad
    with pytest.raises(ValueError,match="PRIOR_PROJECTION_CONTRACT_INVALID"):
        project(reg,minutes=2,prior=prior)


def test_prior_future_asof_cannot_be_loaded():
    reg=registry("AAAUSDT",minutes=1)
    prior=project(reg,minutes=1)
    prior["evaluated_at"]=ts(10)
    with pytest.raises(ValueError,match="PRIOR_PROJECTION_FUTURE"):
        project(reg,minutes=2,prior=prior)


def test_prior_duplicate_rows_are_not_loaded():
    reg=registry("AAAUSDT",minutes=1)
    prior=project(reg,minutes=1)
    prior["records"].append(deepcopy(prior["records"][0]))
    with pytest.raises(ValueError,match="PRIOR_DUPLICATE_SYMBOL"):
        project(reg,minutes=2,prior=prior)


def test_prior_source_time_in_future_not_loaded():
    reg=registry("AAAUSDT",minutes=1)
    prior=project(reg,minutes=1)
    prior["records"][0]["stage_state"]["last_source_close_time"]=ts(99)
    with pytest.raises(ValueError,match="PRIOR_STAGE_PROVENANCE_INVALID"):
        project(reg,minutes=2,prior=prior)


def test_stage_with_forged_ready_authority_rejected():
    reg=registry("AAAUSDT",minutes=1)
    prior=project(reg,minutes=1)
    prior["records"][0]["stage_state"]["ready_mutation"]=True
    with pytest.raises(ValueError,match="PRIOR_STAGE_PROVENANCE_INVALID"):
        project(reg,minutes=2,prior=prior)


def test_dormant_stage_cannot_be_promoted_by_supplied_native_packet():
    reg=registry("AAAUSDT",minutes=1)
    prior=project(reg,minutes=1)
    empty=registry(minutes=2,previous=reg)
    output=project(empty,minutes=2,prior=prior,native={"AAAUSDT":{"model":"FAKE"}})
    assert output["records"][0]["presence"]=="DORMANT"
    assert output["records"][0]["currently_verified"] is False


def test_unknown_extra_outcome_columns_do_not_change_projection():
    reg=registry("AAAUSDT",minutes=1)
    original=project(reg,minutes=1)
    reg["opportunities"][0]["future_tp1_first"]=True
    reg["opportunities"][0]["pnl"]="999999"
    assert project(reg,minutes=1)==original


def test_cap_fails_closed_without_keeping_unbounded_state():
    reg=registry("AAAUSDT",minutes=1)
    prior=project(reg,minutes=1)
    many=deepcopy(prior["records"][0])
    prior["records"]= [
        dict(many,symbol=f"SYM{i}USDT",
             stage_state=dict(many["stage_state"],symbol=f"SYM{i}USDT"))
        for i in range(1001)
    ]
    with pytest.raises(ValueError,match="PROJECTION_SYMBOL_CAP"):
        project(reg,minutes=2,prior=prior)


def test_no_new_execution_pipeline_or_writer_modified():
    # The function returns only a source-only read model and no disk side effects.
    reg=registry("AAAUSDT",minutes=1)
    result=project(reg,minutes=1)
    for k in ("strategy_mutation","ready_mutation","paper_mutation",
              "telegram_mutation","be_mutation","live_order_change"):
        assert result[k] is False
    assert result["persistence_effect"]=="NONE_SOURCE_ONLY_PROJECTION"


def _l32_packet():
    source=Path(__file__).with_name("test_spot_v4_unified_opportunity_stage_facts_l3_2.py")
    spec=spec_from_file_location("l32_projection_fixture",source)
    module=module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module, module.packet()


def _l32_minutes(time):
    return int((time-BASE).total_seconds()//60)


def test_actual_l32_adapter_base_fact_persists_as_new_stage():
    l32, native=_l32_packet()
    source=registry("LUMIAUSDT",minutes=_l32_minutes(l32.NOW))
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=l32.pattern("FORMING")
    out=project(source,minutes=_l32_minutes(l32.NOW),native={"LUMIAUSDT":native})
    row=out["records"][0]
    assert row["stage"]=="PRE_GAINER"
    assert row["currently_verified"] is True
    assert row["phase_status"]=="PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
    assert row["stage_state"]["transition_count"]==1
    assert row["stage_state"]["last_source_close_time"]==l32.iso(l32.CURRENT_CLOSE)
    assert out["events"][0]["event"]=="STAGE_TRANSITION_OBSERVED"
    assert out["ready_mutation"] is False


def test_l32_adapter_second_cycle_same_candle_does_not_duplicate_first_stage():
    l32,native=_l32_packet()
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=l32.pattern("FORMING")
    minute=_l32_minutes(l32.NOW)
    first=registry("LUMIAUSDT",minutes=minute)
    first_state=project(first,minutes=minute,native={"LUMIAUSDT":native})
    second=registry("LUMIAUSDT",minutes=minute+1,previous=first)
    second_state=project(second,minutes=minute+1,native={"LUMIAUSDT":native},prior=first_state)
    row=second_state["records"][0]
    assert row["stage"]=="PRE_GAINER"
    assert row["stage_state"]["transition_count"]==1
    assert row["phase_status"]=="NO_NEW_CLOSED_HTF_BAR"
    assert second_state["counts"]["stage_transitions"]==0
    assert row["currently_verified"] is True


def test_l32_accepted_first_closed_reclaim_advances_exact_existing_episode():
    l32, native=_l32_packet()
    minute=_l32_minutes(l32.NOW)
    source=registry("LUMIAUSDT",minutes=minute)
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=l32.pattern("FORMING")
    old=project(source,minutes=minute,native={"LUMIAUSDT":native})
    next_close=l32.CURRENT_CLOSE+timedelta(hours=1)
    next_time=l32.NOW+timedelta(hours=1)
    advanced=deepcopy(native)
    advanced["market_data_as_of"]=l32.iso(next_time)
    advanced["timeframes"]["1h"]["closed_bar_cutoff"]=l32.iso(next_close)
    advanced["closed_bar_cutoffs"]["1h"]=l32.iso(next_close)
    candidate=l32.pattern("CONFIRMED",confirmed=next_close,pivot=l32.CURRENT_CLOSE)
    candidate["source_close_time"]=l32.iso(next_close)
    advanced["timeframes"]["1h"]["pattern_evidence"]={
        k:dict(v,source_close_time=l32.iso(next_close))
        for k,v in advanced["timeframes"]["1h"]["pattern_evidence"].items()
    }
    advanced["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"]=candidate
    next_source=registry("LUMIAUSDT",minutes=_l32_minutes(next_time),previous=source)
    output=project(next_source,minutes=_l32_minutes(next_time),
                   prior=old,native={"LUMIAUSDT":advanced})
    row=output["records"][0]
    assert row["stage"]=="EARLY_IGNITION"
    assert row["stage_state"]["transition_count"]==2
    assert row["stage_state"]["first_generation_id"] is None
    assert row["currently_verified"] is True
    assert row["ready_mutation"] is False


def test_l32_invalid_native_packet_preserves_prior_stage_not_verified():
    l32,native=_l32_packet()
    minute=_l32_minutes(l32.NOW)
    initial=registry("LUMIAUSDT",minutes=minute)
    prior=project(initial,minutes=minute)
    stage=build_stage(initial["opportunities"][0])
    prior=with_stage(prior,symbol="LUMIAUSDT",stage=stage)
    native["status"]="WAIT_HTF_STRUCTURE"
    later=registry("LUMIAUSDT",minutes=minute+1,previous=initial)
    out=project(later,minutes=minute+1,prior=prior,native={"LUMIAUSDT":native})
    row=out["records"][0]
    assert row["stage"]=="PRE_GAINER"
    assert row["currently_verified"] is False
    assert row["phase_status"].startswith("WAIT_VERIFIED_NATIVE_EVIDENCE:")
    assert row["stage_state"]["transition_count"]==1
    assert out["events"]==[]


def test_new_opportunity_episode_discards_old_stage_even_with_old_native_packet():
    l32,native=_l32_packet()
    minute=_l32_minutes(l32.NOW)
    first=registry("LUMIAUSDT",minutes=minute)
    initial=project(first,minutes=minute)
    prior=with_stage(initial,symbol="LUMIAUSDT",
                     stage=build_stage(first["opportunities"][0]))
    gone=registry(minutes=minute+1,previous=first)
    dormant=project(gone,minutes=minute+1,prior=prior)
    next_source=registry("LUMIAUSDT",minutes=minute+1+25*60,previous=gone)
    out=project(next_source,minutes=minute+1+25*60,prior=dormant,
                native={"LUMIAUSDT":native})
    row=out["records"][0]
    assert row["stage"]=="UNAVAILABLE"
    assert row["currently_verified"] is False
    assert out["events"][0]["event"]=="STAGE_EPISODE_SUPERSEDED"
