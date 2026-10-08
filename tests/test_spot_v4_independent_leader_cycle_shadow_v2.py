from datetime import datetime,timedelta,timezone
from screener_v33.spot_v4.independent_leader_cycle_shadow_v2 import cycle,same_clock_btc

UTC=timezone.utc
T=datetime(2026,10,8,12,30,tzinfo=UTC)

def mover(t=T,price=.022,one_hour=6,daily=8):
    return {"metadata":{"captured_at_utc":t.isoformat()},"market_movers":{
      "captured_at_utc":t.isoformat(),
      "rank_index":{"OGNUSDT":{"price":price,"change_1h_pct":one_hour,
        "change_4h_pct":one_hour,"change_24h_pct":daily,"gainer_rank_1h":6,
        "quote_volume_1h":500000}}}}

def market(observed=T,cutoff=None,delta=-.5):
    cutoff=cutoff or (observed-timedelta(minutes=1))
    return {"observed_at":observed.isoformat(),"contexts":[
      {"symbol":"NOMUSDT","btc":{"btc_context_complete":True,
      "btc_ret_1h_pct":delta,"btc_closed_bar_cutoff_at":cutoff.isoformat()}}]}

def test_btc_same_clock_verified_from_already_closed_bar():
    b=same_clock_btc(mover(),market(),now=T+timedelta(seconds=2))
    assert b["status"]=="VERIFIED_SAME_CLOCK"
    assert b["btc_change_1h_pct"]==-.5

def test_lookahead_btc_cutoff_after_mover_is_rejected():
    b=same_clock_btc(mover(),market(cutoff=T+timedelta(minutes=1)),now=T+timedelta(minutes=3))
    assert b["status"]=="BTC_UNVERIFIED"
    assert b["reason"]=="BTC_CANDLE_AFTER_MOVERS_OR_OUTSIDE_15M"

def test_old_btc_candle_and_future_market_context_are_rejected():
    b=same_clock_btc(mover(),market(cutoff=T-timedelta(minutes=16)),now=T)
    assert b["status"]=="BTC_UNVERIFIED"
    b=same_clock_btc(mover(),market(observed=T+timedelta(minutes=1)),now=T)
    assert b["status"]=="BTC_UNVERIFIED"

def test_one_registration_and_forward_first_observed_checkpoint():
    a,state=cycle(mover(),market(),now=T+timedelta(seconds=2))
    assert a["registered_this_cycle"]==1
    assert a["active_episodes"]==1
    assert a["entry_authorized"] is False
    assert a["be_mutation"] is False
    key=list(state["active"])[0]
    later=T+timedelta(minutes=16)
    b,state=cycle(mover(later,price=.023),market(later),
      state=state,now=later+timedelta(seconds=2))
    assert b["registered_this_cycle"]==0
    x=state["active"][key]
    assert x["checkpoints"]["15m"]["hit_plus_4pct_observed"] is True
    assert x["checkpoints"]["15m"]["return_pct"]>4
    assert x["checkpoints"].get("60m") is None
    assert x["sample_count"]==1

def test_missing_future_price_is_censored_not_fabricated():
    a,state=cycle(mover(),market(),now=T)
    later=T+timedelta(minutes=16)
    mm=mover(later)
    del mm["market_movers"]["rank_index"]["OGNUSDT"]["price"]
    b,state=cycle(mm,market(later),state=state,now=later)
    assert state["active"][next(iter(state["active"]))]["checkpoints"]=={}
    assert b["execution_effect"]=="NONE"

def test_180m_maturity_uses_sample_only():
    a,state=cycle(mover(),market(),now=T)
    later=T+timedelta(minutes=181)
    b,state=cycle(mover(later,price=.021),market(later),state=state,now=later)
    # old context could be fresh, but only a priced observation can mature.
    assert len(state["closed"])==1
    x=state["closed"][0]
    assert x["checkpoints"]["15m"]["status"]=="CENSORED_LATE_SAMPLE"
    assert x["checkpoints"]["15m"]["return_pct"] is None
    assert x["checkpoints"]["60m"]["status"]=="CENSORED_LATE_SAMPLE"
    assert x["checkpoints"]["180m"]["status"]=="OBSERVED_NEAR_HORIZON"
    assert x["checkpoints"]["180m"]["return_pct"]<0
    assert x["sampled_mae_pct"]<0

def test_unknown_btc_and_stale_mover_prohibit_registration():
    out,state=cycle(mover(),market(cutoff=T+timedelta(minutes=2)),now=T+timedelta(minutes=2))
    assert out["registered_this_cycle"]==0
    assert out["btc_alignment"]["status"]=="BTC_UNVERIFIED"
    out,state=cycle(mover(),market(),now=T+timedelta(minutes=25))
    assert out["registered_this_cycle"]==0
    assert out["radar"]["source_fresh"] is False

def test_pump_60pct_not_registered_even_btc_weak():
    out,state=cycle(mover(one_hour=22,daily=60),market(),now=T)
    assert out["radar"]["rows"][0]["stage"]=="EXTENDED_NO_CHASE"
    assert out["registered_this_cycle"]==0

def test_no_retroactive_backfill_and_no_authority():
    out,state=cycle(mover(),market(),now=T)
    assert state["active"]
    assert state["closed"]==[]
    for field in ("entry_authorized","paper_mutation","be_mutation","live_order_change"):
        assert out[field] is False
    assert out["forward_validation_status"]=="WAIT_SAMPLE"


def test_duplicate_mover_cycle_does_not_double_sample():
    _,state=cycle(mover(),market(),now=T)
    later=T+timedelta(minutes=16)
    _,state=cycle(mover(later,price=.023),market(later),state=state,now=later)
    key=next(iter(state["active"]))
    assert state["active"][key]["sample_count"]==1
    result,state=cycle(mover(later,price=.023),market(later),state=state,now=later+timedelta(minutes=1))
    assert state["active"][key]["sample_count"]==1
    assert result["registered_this_cycle"]==0

def test_stale_10m_mover_is_not_backdated():
    result,state=cycle(mover(),market(),now=T+timedelta(minutes=10))
    assert result["source_fresh"] is True
    assert result["registered_this_cycle"]==0

def test_no_quote_after_six_hours_censors_episode():
    _,state=cycle(mover(),market(),now=T)
    later=T+timedelta(minutes=361)
    x=mover(later)
    del x["market_movers"]["rank_index"]["OGNUSDT"]
    output,state=cycle(x,market(later),state=state,now=later)
    assert len(state["active"])==0
    assert len(state["closed"])==1
    assert state["closed"][0]["status"]=="CENSORED_NO_FUTURE_QUOTE"
    assert output["forward_summary"]["matured_with_180m_price"]==0


def test_one_refresh_does_not_register_a_new_episode_every_cycle():
    _,state=cycle(mover(),market(),now=T)
    new_time=T+timedelta(minutes=181)
    _,state=cycle(mover(new_time,price=.023),market(new_time),state=state,now=new_time)
    assert state["closed"]
    later=new_time+timedelta(minutes=1)
    out,state=cycle(mover(later,price=.024),market(later),state=state,now=later)
    assert out["registered_this_cycle"]==0

def test_source_lookup_only_after_capture_and_no_lookahead():
    before=T-timedelta(minutes=2)
    b=same_clock_btc(mover(),market(observed=before,cutoff=before),now=T)
    assert b["status"]=="VERIFIED_SAME_CLOCK"
    future_btc=same_clock_btc(mover(),market(observed=T,cutoff=T+timedelta(seconds=1)),now=T+timedelta(minutes=1))
    assert future_btc["status"]=="BTC_UNVERIFIED"


def test_cached_btc_older_cutoff_recovers_from_future_btc_candle():
    _,state=cycle(mover(),market(),now=T)
    # Current market context candle has advanced beyond the mover source.
    old_cutoff=T-timedelta(minutes=1)
    later=T+timedelta(minutes=2)
    current_market=market(observed=later,cutoff=later)
    matching=same_clock_btc(mover(),current_market,now=later,
                            history=state["btc_samples"])
    assert matching["status"]=="VERIFIED_SAME_CLOCK"
    assert matching["btc_closed_bar_cutoff_at"]==old_cutoff.isoformat()
    assert matching["btc_change_1h_pct"]==-.5

def test_future_or_unobserved_btc_history_does_not_pass():
    bad={"closed_bar_cutoff_at":(T-timedelta(minutes=1)).isoformat(),
         "btc_change_1h_pct":-1.,
         "context_observed_at":(T+timedelta(minutes=30)).isoformat()}
    result=same_clock_btc(mover(),{},now=T,history=[bad])
    assert result["status"]=="BTC_UNVERIFIED"

def test_matured_with_exact_horizon_samples_has_no_fake_censors():
    _,state=cycle(mover(),market(),now=T)
    for offset,px in [(15,.023),(60,.024),(180,.025)]:
        now=T+timedelta(minutes=offset)
        out,state=cycle(mover(now,price=px),market(now),now=now,state=state)
    assert out["forward_summary"]["matured_with_180m_price"]==1
    assert out["forward_summary"]["censored_count"]==0
    assert out["forward_summary"]["hit_10pct_count"]==1
    assert state["closed"][0]["checkpoints"]["15m"]["status"]=="OBSERVED_NEAR_HORIZON"
    assert state["closed"][0]["checkpoints"]["60m"]["status"]=="OBSERVED_NEAR_HORIZON"
    assert state["closed"][0]["checkpoints"]["180m"]["status"]=="OBSERVED_NEAR_HORIZON"


def test_existing_sonar_runner_has_no_new_timer_or_entry_logic():
    from scripts.spot_v4_unified_attention_sonar_v1 import parser
    opts=parser().parse_args([
        "--unified-latest","/tmp/uni.json","--state","/tmp/state.json",
        "--latest","/tmp/latest.json","--events","/tmp/events.jsonl",
        "--disable-independent-leader-shadow"])
    assert opts.disable_independent_leader_shadow is True
    assert opts.independent_leader_shadow_root is None
    assert opts.unified_market_context_latest is None


def test_shadow_executes_before_heavy_forward_tracker_and_output_writes():
    from pathlib import Path
    source=(Path(__file__).resolve().parents[1] /
            "scripts/spot_v4_unified_attention_sonar_v1.py").read_text()
    a=source.index("    # Same cycle, no additional process")
    b=source.index("    prior_forward_state = load_json")
    c=source.index("    atomic_json(args.latest, snapshot)")
    assert a<b<c
    assert source.count("independent_leader_cycle(")==1
    assert "INDEPENDENT_LEADER_SHADOW_DEGRADED" in source
