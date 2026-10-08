"""Causal no-order leader radar integration with existing Market Movers + BTC context."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Mapping
from .independent_leader_radar_shadow_v1 import build_snapshot, stamp

MODEL="SPOT_V4_INDEPENDENT_LEADER_CYCLE_SHADOW_V2"
HORIZONS=(15,60,180)

def _utc(value: Any) -> datetime | None:
    return stamp(value)

def _current_btc_sample(market: Mapping[str, Any], *, now: datetime) -> dict[str,Any] | None:
    observed=_utc(market.get("observed_at"))
    if not observed or observed>now or (now-observed).total_seconds()>1200:
        return None
    for row in (market.get("contexts") or []):
        btc=row.get("btc") if isinstance(row,dict) else None
        if not isinstance(btc,dict) or btc.get("btc_context_complete") is not True:
            continue
        cutoff=_utc(btc.get("btc_closed_bar_cutoff_at"))
        change=btc.get("btc_ret_1h_pct")
        if (not cutoff or cutoff>observed or
            not isinstance(change,(int,float)) or isinstance(change,bool)):
            continue
        return {"closed_bar_cutoff_at":cutoff.isoformat(),
                "btc_change_1h_pct":float(change),
                "context_observed_at":observed.isoformat()}
    return None

def same_clock_btc(
    mover: Mapping[str,Any], market: Mapping[str,Any], *,
    now: datetime, history: list[Mapping[str,Any]] | None=None
) -> dict[str,Any]:
    captured=_utc((mover.get("market_movers") or {}).get("captured_at_utc"))
    base={"status":"BTC_UNVERIFIED","btc_change_1h_pct":None,"btc_observed_at":None,
          "btc_closed_bar_cutoff_at":None,"reason":"MISSING_OR_UNALIGNED_SOURCE"}
    if not captured or captured>now or (now-captured).total_seconds()>1200:
        return dict(base,reason="MARKET_MOVERS_STALE")
    current=_current_btc_sample(market,now=now)
    candidates=[x for x in (history or []) if isinstance(x,Mapping)]
    if current:
        candidates.append(current)
    matching=[]
    for sample in candidates:
        cutoff=_utc(sample.get("closed_bar_cutoff_at"))
        observed=_utc(sample.get("context_observed_at"))
        change=sample.get("btc_change_1h_pct")
        if (not cutoff or not observed or observed>now or cutoff>observed
            or not isinstance(change,(int,float)) or isinstance(change,bool)):
            continue
        gap=(captured-cutoff).total_seconds()
        if 0<=gap<=900:
            matching.append((cutoff,float(change),observed,gap))
    if not matching:
        return dict(base,reason="BTC_CANDLE_AFTER_MOVERS_OR_OUTSIDE_15M",
                    btc_closed_bar_cutoff_at=current["closed_bar_cutoff_at"] if current else None)
    cutoff,change,observed,gap=max(matching,key=lambda x:x[0])
    return {"status":"VERIFIED_SAME_CLOCK","btc_change_1h_pct":change,
            "btc_observed_at":cutoff.isoformat(),"btc_closed_bar_cutoff_at":cutoff.isoformat(),
            "btc_context_observed_at":observed.isoformat(),
            "market_movers_at":captured.isoformat(),"separation_seconds":round(gap,1),
            "reason":"CLOSED_BTC_BAR_NOT_AFTER_MARKET_MOVERS"}


def cycle(mover: Mapping[str,Any], market: Mapping[str,Any], *,
          sonar: Mapping[str,Any] | None=None, state: Mapping[str,Any] | None=None,
          now: datetime | None=None) -> tuple[dict[str,Any],dict[str,Any]]:
    ref=(now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    prior=state if isinstance(state,dict) and state.get("model")==MODEL else {}
    btc_history=list(prior.get("btc_samples") or [])
    latest_btc=_current_btc_sample(market,now=ref)
    if latest_btc and not any(x.get("closed_bar_cutoff_at")==latest_btc["closed_bar_cutoff_at"]
                          for x in btc_history):
        btc_history.append(latest_btc)
    btc_history=btc_history[-48:]
    btc=same_clock_btc(mover,market,now=ref,history=btc_history)
    ctx_time=_utc(btc["btc_observed_at"])
    radar=build_snapshot(mover,sonar=sonar or {},evaluated_at=ref,
                         btc_change_1h_pct=btc["btc_change_1h_pct"],
                         btc_observed_at=ctx_time)
    active=dict(prior.get("active") or {})
    closed=list(prior.get("closed") or [])[-500:]
    market_prices=(mover.get("market_movers") or {}).get("rank_index") or {}
    captured=_utc((mover.get("market_movers") or {}).get("captured_at_utc"))
    fresh=bool(radar["source_fresh"] and captured and captured<=ref)
    for key,episode in list(active.items()):
        # Record actual sampled prices only; never interpolate missing intrabar highs.
        raw=market_prices.get(episode["symbol"]) if fresh else None
        value=raw.get("price") if isinstance(raw,dict) else None
        try: price=float(value)
        except (ValueError,TypeError): price=0.
        if price<=0 or not captured: continue
        if _utc(episode["registered_at"])>=captured: continue
        # Multiple sonar cycles may reuse the same mover snapshot. Sample once per timestamp.
        if _utc(episode.get("last_observed_at")) and _utc(episode["last_observed_at"])>=captured:
            continue
        elapsed=(captured-_utc(episode["registered_at"])).total_seconds()/60.
        move_pct=100*(price/episode["reference_price"]-1)
        episode["sample_count"]=episode.get("sample_count",0)+1
        episode["sampled_mfe_pct"]=round(max(episode.get("sampled_mfe_pct",0),move_pct),3)
        episode["sampled_mae_pct"]=round(min(episode.get("sampled_mae_pct",0),move_pct),3)
        episode["last_observed_at"]=captured.isoformat()
        episode["last_sampled_price"]=price
        # One checkpoint each, first observed sample after its target horizon.
        checkpoints=episode.setdefault("checkpoints",{})
        for period in HORIZONS:
            name=str(period)+"m"
            if elapsed>=period and name not in checkpoints:
                tolerance={15:5,60:15,180:30}[period]
                if elapsed>period+tolerance:
                    checkpoints[name]={"status":"CENSORED_LATE_SAMPLE",
                        "minutes_after_registration":round(elapsed,1),
                        "return_pct":None,"hit_plus_4pct_observed":None,
                        "hit_plus_10pct_observed":None,"hit_plus_20pct_observed":None}
                else:
                    checkpoints[name]={"status":"OBSERVED_NEAR_HORIZON",
                        "observed_at":captured.isoformat(),
                        "minutes_after_registration":round(elapsed,1),
                        "return_pct":round(move_pct,3),
                        "sampled_mfe_pct":episode["sampled_mfe_pct"],
                        "sampled_mae_pct":episode["sampled_mae_pct"],
                        "hit_plus_4pct_observed":episode["sampled_mfe_pct"]>=4,
                        "hit_plus_10pct_observed":episode["sampled_mfe_pct"]>=10,
                        "hit_plus_20pct_observed":episode["sampled_mfe_pct"]>=20}
        if elapsed>=180:
            episode["status"]="MATURED_OBSERVED"
            closed.append(episode)
            del active[key]
    registered=0
    # No retroactive early-leader registration from an old mover snapshot.
    registration_fresh=bool(fresh and radar.get("source_age_seconds") is not None and
                            radar["source_age_seconds"]<=180)
    if registration_fresh and btc["status"]=="VERIFIED_SAME_CLOCK" and btc["btc_change_1h_pct"]<0:
        for row in radar["rows"]:
            if registered>=10: break
            if row["stage"] not in {"EARLY_LEADER_WATCH","SECOND_LEG_RETEST_REQUIRED"}: continue
            if row["rank_1h"]>20:continue
            if row["relative_strength_vs_btc_1h_pp"] is None or row["relative_strength_vs_btc_1h_pp"]<3:continue
            symbol=row["symbol"]
            if any(x["symbol"]==symbol for x in active.values()):continue
            # Do not repeatedly register the same leader at each recurring Sonar cycle.
            if any(x.get("symbol")==symbol and _utc(x.get("registered_at")) and
                   0<=(captured-_utc(x["registered_at"])).total_seconds()<6*3600
                   for x in closed[-500:]):
                continue
            key=symbol+"@"+ref.isoformat()
            active[key]={"episode_id":key,"symbol":symbol,"registered_at":ref.isoformat(),
              "reference_price_as_of":captured.isoformat(),
              "reference_price":row["market_price"],"registration_stage":row["stage"],
              "btc_1h_change_at_registration":btc["btc_change_1h_pct"],
              "forward_rs_pp_at_registration":row["relative_strength_vs_btc_1h_pp"],
              "sample_count":0,"sampled_mfe_pct":0.,"sampled_mae_pct":0.,
              "checkpoints":{},"status":"WAIT_FORWARD_SAMPLES"}
            registered+=1
    # Bound unresolved episodes, never invent forward outcomes.
    for key,episode in list(active.items()):
        registered_at=_utc(episode.get("registered_at"))
        if registered_at and (ref-registered_at).total_seconds()>6*3600:
            for period in HORIZONS:
                episode.setdefault("checkpoints",{}).setdefault(str(period)+"m",{
                    "status":"CENSORED_NO_SOURCE","return_pct":None,
                    "hit_plus_4pct_observed":None,"hit_plus_10pct_observed":None,
                    "hit_plus_20pct_observed":None})
            episode["status"]="CENSORED_NO_FUTURE_QUOTE"
            closed.append(episode)
            del active[key]
    cohorts=[x["checkpoints"].get("180m",{}) for x in closed
             if x.get("checkpoints",{}).get("180m",{}).get("status")=="OBSERVED_NEAR_HORIZON"]
    summary={"matured_with_180m_price":len(cohorts),
             "closed_episodes_total":len(closed),
             "censored_count":len(closed)-len(cohorts),
             "hit_4pct_count":sum(bool(c["hit_plus_4pct_observed"]) for c in cohorts),
             "hit_10pct_count":sum(bool(c["hit_plus_10pct_observed"]) for c in cohorts),
             "hit_20pct_count":sum(bool(c["hit_plus_20pct_observed"]) for c in cohorts),
             "comparable_baseline":"NOT_AVAILABLE","uplift":"NOT_COMPUTED"}
    output={"model":MODEL,"schema_version":"2.0.0","evaluated_at":ref.isoformat(),
       "source_fresh":fresh,"btc_alignment":btc,
       "radar":radar,"registered_this_cycle":registered,"active_episodes":len(active),
       "matured_total_stored":len(closed),"forward_summary":summary,
       "forward_validation_status":"WAIT_SAMPLE" if len(cohorts)<30 else "REVIEW_SAMPLE_NO_UPLIFT_CLAIM",
       "limitations":["ONLY_MARKET_MOVER_OBSERVED_PRICES","NO_INTRABAR_HI_LO",
          "ONLY_FIRST_SAMPLED_PRICE_AFTER_HORIZON","NO_BACKFILL","NO_ENTRY_AUTHORITY"],
       "decision_authority":"NONE","execution_effect":"NONE","entry_authorized":False,
       "paper_mutation":False,"be_mutation":False,"live_order_change":False}
    future={"model":MODEL,"schema_version":"2.0.0","active":active,"closed":closed[-500:],
      "btc_samples":btc_history,"updated_at":ref.isoformat()}
    return output,future
