"""Read-only market-mover leader radar; no entry, promotion or order authority."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Mapping, Any

MODEL="SPOT_V4_INDEPENDENT_LEADER_RADAR_SHADOW_V1"

def num(v: Any) -> float | None:
    try:
        return float(v) if v is not None and not isinstance(v,bool) else None
    except (TypeError, ValueError):
        return None

def stamp(v: Any) -> datetime | None:
    try:
        d=datetime.fromisoformat(str(v).replace("Z","+00:00"))
        return d.astimezone(timezone.utc) if d.tzinfo else None
    except (ValueError,TypeError):
        return None

def build_snapshot(mover: Mapping[str,Any], *, sonar: Mapping[str,Any] | None=None,
                   evaluated_at: datetime | None=None, btc_change_1h_pct: float | None=None,
                   btc_observed_at: datetime | None=None, max_age_seconds: int=1200) -> dict[str,Any]:
    now=(evaluated_at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    block=mover.get("market_movers") or {}
    observed=stamp(block.get("captured_at_utc") or (mover.get("metadata") or {}).get("captured_at_utc"))
    age=(now-observed).total_seconds() if observed else None
    fresh=age is not None and 0<=age<=max_age_seconds
    btc_fresh=bool(btc_observed_at and btc_observed_at.tzinfo and 0<=(now-btc_observed_at.astimezone(timezone.utc)).total_seconds()<=300)
    btc=btc_change_1h_pct if btc_fresh else None
    sonar_idx={r["symbol"]:r for r in (sonar or {}).get("rows",[]) if isinstance(r,dict) and r.get("symbol")}
    rows=[]
    for symbol,d in (block.get("rank_index") or {}).items():
        if not isinstance(d,dict) or not isinstance(symbol,str) or not symbol.endswith("USDT") or symbol=="BTCUSDT":
            continue
        p=num(d.get("price"));h1=num(d.get("change_1h_pct"));h4=num(d.get("change_4h_pct"))
        d1=num(d.get("change_24h_pct"));volume=num(d.get("quote_volume_1h"))
        try: rank=int(d.get("gainer_rank_1h"))
        except (ValueError,TypeError): continue
        if not p or h1 is None or d1 is None or h1<3 or rank<1 or rank>50: continue
        anchor=num(sonar_idx.get(symbol,{}).get("current_price"))
        gap=100*(p/anchor-1) if anchor and anchor>0 else None
        rs=h1-btc if btc is not None else None
        flags=[]
        if not fresh:flags.append("SOURCE_STALE")
        if btc is None:flags.append("BTC_1H_UNVERIFIED")
        if volume is None or volume<100000:flags.append("VOLUME_1H_UNVERIFIED")
        if gap is not None and abs(gap)>=5:flags.append("SONAR_ANCHOR_NOT_LIVE_PRICE")
        if btc is not None and btc<0 and rs is not None and rs>=3:flags.append("OUTPERFORMS_FALLING_BTC")
        if not fresh:stage="DATA_STALE"
        elif d1>=25 or h1>=15:stage="EXTENDED_NO_CHASE"
        elif d1>=10:stage="SECOND_LEG_RETEST_REQUIRED"
        elif volume is not None and volume>=100000:stage="EARLY_LEADER_WATCH"
        else:stage="EARLY_LEADER_DATA_INCOMPLETE"
        rows.append({"symbol":symbol,"market_price":p,"market_price_source":"MARKET_MOVERS_SPOT",
             "market_price_observed_at":observed.isoformat() if observed else None,
             "market_price_age_seconds":round(age,1) if age is not None else None,
             "change_1h_pct":h1,"change_4h_pct":h4,"change_24h_pct":d1,
             "quote_volume_1h":volume,"rank_1h":rank,"btc_change_1h_pct":btc,
             "relative_strength_vs_btc_1h_pp":round(rs,3) if rs is not None else None,
             "sonar_episode_anchor_price":anchor,"anchor_vs_market_pct":round(gap,2) if gap is not None else None,
             "stage":stage,"evidence_flags":flags,"entry_authorized":False,
             "needs":["15M_5M_RETEST","FORWARD_RS","IMMEDIATE_FLOW","OI_IMPULSE","ROOM"]})
    ranks={"EARLY_LEADER_WATCH":0,"SECOND_LEG_RETEST_REQUIRED":1,
          "EARLY_LEADER_DATA_INCOMPLETE":2,"EXTENDED_NO_CHASE":3,"DATA_STALE":4}
    rows.sort(key=lambda r:(ranks[r["stage"]],-r["change_1h_pct"],r["rank_1h"]))
    return {"model":MODEL,"schema_version":"1.0.0","evaluated_at":now.isoformat(),
      "source_captured_at":observed.isoformat() if observed else None,
      "source_fresh":fresh,"source_age_seconds":round(age,1) if age is not None else None,
      "btc_verified":btc is not None,"rows_total":len(rows),"rows":rows,
      "decision_authority":"NONE","entry_authorized":False,
      "canonical_ready_mutation":False,"paper_mutation":False,"be_mutation":False,
      "execution_effect":"NONE","live_order_change":False}
