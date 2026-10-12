"""One-shot read-only historical T0 preflight, NOT a trading pipeline."""
import json, hashlib, time, math, urllib.request
from pathlib import Path
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import pandas as pd
from screener_v33.smc import alternating_swing_chain, structure_events
from screener_v33.spot_v4.unified_invalidation_research_v1 import _momentum_snapshot, _flow_snapshot

RESEARCH=Path('/home/coin_screener_v4_0_0_rc1_1/research')
COINS=('STRKUSDT','MBLUSDT','CHIPUSDT','LUMIAUSDT')
TFM={'5m':(5,48),'15m':(15,120),'1h':(60,336),'4h':(240,720),'1d':(1440,2160)}
ASOF_END=datetime(2026,10,11,12,45,tzinfo=timezone.utc)
START=datetime(2026,10,10,0,0,tzinfo=timezone.utc)
def utc(v):
 return datetime.fromisoformat(str(v).replace('Z','+00:00')).astimezone(timezone.utc)
def events(name,symbol):
 p=RESEARCH/name/'events.jsonl';allrows=[]
 for l in p.open('rb'):
  if symbol.encode() not in l:continue
  try:x=json.loads(l)
  except ValueError:continue
  if x.get('symbol') != symbol:continue
  st=x.get('observed_at') or x.get('evaluated_at')
  if not st:continue
  try:tm=utc(st)
  except:continue
  if START<=tm<=ASOF_END:allrows.append((tm,x))
 return sorted(allrows,key=lambda z:z[0])
def request(symbol,tf,t0):
 mins,pre_hrs=TFM[tf]
 start=t0-timedelta(hours=pre_hrs)
 p=('https://data-api.binance.vision/api/v3/klines?symbol='+symbol+'&interval='+tf+
 '&startTime='+str(int(start.timestamp()*1000))+'&endTime='+str(int(t0.timestamp()*1000))+'&limit=1000')
 data=None
 for n in range(2):
  try:
   with urllib.request.urlopen(urllib.request.Request(p,headers={'User-Agent':'bottrade-chat-c-source-only'}),timeout=13) as resp:data=json.loads(resp.read());break
  except Exception:
   if n:raise
   time.sleep(.25)
 if not isinstance(data,list): raise RuntimeError('KLINE_NOT_ARRAY:'+str(data)[:150])
 return closed_klines_frame(data, t0, mins)

def closed_klines_frame(data, t0, mins):
 rows=[]
 for d in data:
  end=datetime.fromtimestamp(d[6]/1000,timezone.utc)
  if end>t0:continue
  rows.append({'open_time':pd.Timestamp(d[0],unit='ms',tz='UTC'),
  'close_time':pd.Timestamp(d[6],unit='ms',tz='UTC'),
  'open':float(d[1]),'high':float(d[2]),'low':float(d[3]),'close':float(d[4]),
  'volume':float(d[5]),'quote_volume':float(d[7]),'trades':int(d[8]),
  'taker_buy_base':float(d[9]),'taker_buy_quote':float(d[10])})
 frame=pd.DataFrame(rows)
 gaps=sum((frame['open_time'].diff().iloc[1:]!=pd.Timedelta(minutes=mins))) if len(frame)>1 else 0
 return frame,{'count':len(frame),'first_close':str(frame.iloc[0]['close_time']) if len(frame) else None,
 'last_close':str(frame.iloc[-1]['close_time']) if len(frame) else None,'gaps':int(gaps),
 'last_close_price':float(frame.iloc[-1]['close']) if len(frame) else None,
 'nonzero_quote_volume_bars':int((frame.quote_volume>0).sum()) if len(frame) else 0}
def compact_event(d):
 if not isinstance(d,dict):return None
 return {k:d.get(k) for k in ('direction','kind','event_at','pivot_confirmed_at','level','close') if k in d}
def short_pivot(d):
 if not isinstance(d,dict):return None
 return {k:d.get(k) for k in ('kind','label','price','confirmed_at') if k in d}
def roundopt(x,digits=4):
 try:
  q=float(x)
  return round(q,digits) if math.isfinite(q) else None
 except:return None
def change(xs,n):
 return 100*(xs[-1]/xs[-n-1]-1) if len(xs)>n and xs[-n-1] else None

def main():
    result={'model':'CHAT_C_L3_NATURAL_T0_PRECHECK_V1','market_source':'BINANCE_PUBLIC_SPOT_KLINES',
     'audit_cutoff_utc':ASOF_END.isoformat(),'selection_policy':'EARLIEST_EXISTING_UNIFIED_OPPORTUNITY_EVENT_ON_2026_10_10_PER_SYMBOL_NOT_PRICE_SELECTED',
     'timeframes':['5m','15m','1h','4h','1d'],'trading_authority':'NONE','natural_stage_transition_authorized':False,'coins':[]}
    for symbol in COINS:
     opp=events('spot_v4_unified_opportunity_v1',symbol)
     if not opp:
      result['coins'].append({'symbol':symbol,'status':'UNAVAILABLE_NO_T0'})
      continue
     t0,first=opp[0]
     oid=first.get('opportunity_id')
     item={'symbol':symbol,'t0':t0.isoformat(),'event_type':first.get('event'),'opportunity_id':oid,
     't0_is_opportunity_created':first.get('event')=='OPPORTUNITY_CREATED',
     'market_data':{},'asof_phase_events':{},'structure':{},'momentum':{},'relative_strength':{},
     'stage_transition_result':'UNPROVEN_STAGE_CAUSAL_LINEAGE'}
     bframes={}
     for tf in TFM:
      try:
       f,m=request(symbol,tf,t0)
       bframes[tf]=f;item['market_data'][tf]=m
      except Exception as e:
       item['market_data'][tf]={'error':type(e).__name__+':'+str(e)[:100]}
     for owner in ('spot_v4_unified_market_context_v1','spot_v4_unified_invalidation_research_v1','spot_v4_unified_generation_requalification_v1'):
      matches=[(t,d) for t,d in events(owner,symbol) if t<=t0 and d.get('opportunity_id')==oid]
      item['asof_phase_events'][owner.replace('spot_v4_unified_','')]={
      'known_by_t0':len(matches),'latest_before_t0':matches[-1][0].isoformat() if matches else None,
      'last_event_type':matches[-1][1].get('event') if matches else None,
      'market_context_id':matches[-1][1].get('market_context_id') if matches else None}
     for tf in ('15m','1h','4h'):
      f=bframes.get(tf)
      if f is None or len(f)<20:continue
      left,right=(2,2) if tf=='15m' else ((3,2) if tf=='1h' else (3,3))
      chain=alternating_swing_chain(f,left=left,right=right)
      structures=structure_events(f,left=left,right=right)
      item['structure'][tf]={
       'pivot_count':chain.get('retained_pivot_count'),'last_high':short_pivot(chain.get('latest_high')),
       'last_low':short_pivot(chain.get('latest_low')),'last_event':compact_event(structures.get('last_event')),
       'new_events_last24h':sum(1 for x in structures.get('events',[]) if x.get('event_at') and utc(x['event_at'])>=t0-timedelta(hours=24)),
       'bearish_events_last24h':sum(1 for x in structures.get('events',[]) if x.get('direction')=='BEARISH' and x.get('event_at') and utc(x['event_at'])>=t0-timedelta(hours=24))}
     for tf in ('5m','15m'):
      f=bframes.get(tf)
      if f is None or len(f)<35:continue
      snap=_momentum_snapshot(f)
      item['momentum'][tf]={k:roundopt(snap.get(k),6) if k not in ('available','bars') else snap.get(k)
      for k in ('available','bars','rsi14','rsi_slope','macd_hist','macd_hist_slope','price_vs_ema13_pct')}
     f=bframes.get('5m')
     if f is not None and len(f)>=48:
      flow=_flow_snapshot(f)
      item['flow']={k:roundopt(flow.get(k),5) if k.startswith(('rvol','taker_buy_ratio')) else flow.get(k)
      for k in ('available','source','rvol_1h_vs_prior3h','taker_buy_ratio_1h','taker_positive_bars_last3','taker_last3_complete')}
     btcframes={}
     for tf in ('15m','1h'):
      try:btcframes[tf],item['market_data']['BTC_'+tf]=request('BTCUSDT',tf,t0)
      except Exception as e:item['market_data']['BTC_'+tf]={'error':str(e)}
     for tf,steps in [('15m',1),('1h',1)]:
      f=bframes.get(tf);b=btcframes.get(tf)
      if f is not None and b is not None and len(f)>2 and len(b)>2:
       a=f.set_index('close_time')['close'];v=b.set_index('close_time')['close'];shared=a.index.intersection(v.index)
       if len(shared)>2:
        a=a.loc[shared];v=v.loc[shared]
        item['relative_strength'][tf+'_last_closed_change_pp']=roundopt(100*(a.iloc[-1]/a.iloc[-1-steps]-v.iloc[-1]/v.iloc[-1-steps]),5)
     m=item['market_data']
     item['market_data_cutoff_verified']=all(
      (tf in m and m[tf].get('count',0)>=35 and m[tf].get('gaps',1)==0 and
        utc(m[tf]['last_close'])<=t0) for tf in ('5m','15m','1h','4h','1d'))
     item['status']='PARTIAL_CAUSAL_MARKET_REPLAY_NO_OWNER_STAGE_PROOF' if item['market_data_cutoff_verified'] else 'UNAVAILABLE_MARKET_SOURCE'
     print('DONE',symbol,'T0',item['t0'],'type',item['event_type'],'status',item['status'],
     'lastclosed5m',m.get('5m',{}).get('last_close'),'rsi15',item.get('momentum',{}).get('15m',{}).get('rsi14'),
     'flow',item.get('flow',{}).get('taker_buy_ratio_1h'),flush=True)
     result['coins'].append(item)
    result['natural_confirmed_stage_transitions']=0
    result['stage_carryover_authorized']=False
    result['ready_paper_be_live_mutation']=False
    path=Path('/tmp/chat_c_l3_4coin_natural_t0_replay_20261011.json')
    blob=json.dumps(result,indent=2,sort_keys=True,default=str)
    path.write_text(blob)
    print('RECEIPT_PATH',path,'SHA256',hashlib.sha256(blob.encode()).hexdigest(),'BYTES',len(blob))


if __name__ == '__main__':
    main()
