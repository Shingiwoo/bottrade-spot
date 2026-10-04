"use strict";
const $ = id => document.getElementById(id);
let refreshInFlight = false;

function num(v){ const n=Number(v); return Number.isFinite(n)?n:null; }
function money(v){ const n=num(v); if(n===null)return '—'; const sign=n>0?'+':''; return `${sign}${n.toFixed(4)} USDT`; }
function plainMoney(v){ const n=num(v); return n===null?'—':`${n.toFixed(4)} USDT`; }
function pct(v){ const n=num(v); return n===null?'—':`${n.toFixed(1)}%`; }
function pnlClass(v){ const n=num(v); return n===null?'neutral':n>0?'positive':n<0?'negative':'neutral'; }
function esc(v){ return String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;'); }

function renderPeriod(name,p){
  const t=p?.trading||{}, c=p?.cashflow||{};
  $(`${name}Label`).textContent=p?.label||'—';
  const pnl=$(`${name}Pnl`); pnl.textContent=money(t.net_realized_trading_result_usdt); pnl.className=`pnl-value ${pnlClass(t.net_realized_trading_result_usdt)}`;
  $(`${name}Meta`).textContent=`${t.realized_sell_fill_count??0} sell fills · WR ${pct(t.win_rate_pct)} · PF ${t.profit_factor??'—'}`;
  $(`${name}Deposit`).textContent=plainMoney(c.direct_usdt_deposit_amount);
  $(`${name}Wd`).textContent=plainMoney(c.total_usdt_cash_out_including_fiat_sell);
}

function renderDaily(rows){
  const el=$('dailyBars');
  if(!rows?.length){ el.innerHTML='<div class="loading">Belum ada realized PnL pada scope ini.</div>'; return; }
  const max=Math.max(...rows.map(r=>Math.abs(num(r.net_realized_trading_result_usdt)||0)),0.0001);
  el.innerHTML=rows.slice(-31).map(r=>{ const n=num(r.net_realized_trading_result_usdt)||0; const width=Math.max(2,Math.abs(n)/max*100); return `<div class="daily-row"><span>${esc(r.date_wib)}</span><div class="bar-track"><i class="bar ${pnlClass(n)}" style="width:${width}%"></i></div><strong class="${pnlClass(n)}">${money(n)}</strong></div>`; }).join('');
}

function render(data){
  const a=data.account_snapshot||{}, s=data.trade_scope||{}, periods=data.periods||{};
  $('nav').textContent=plainMoney(a.account_nav_usdt); $('cash').textContent=plainMoney(a.available_cash_usdt); $('held').textContent=plainMoney(a.held_asset_value_usdt);
  $('scopeStatus').textContent=data.result_scope?.realized_trading_result||'—';
  $('scopeDetail').textContent=`${s.included_realized_pnl_symbol_count??0}/${s.report_symbol_count??0} sold symbols included`;
  renderPeriod('daily',periods.daily); renderPeriod('weekly',periods.weekly); renderPeriod('monthly',periods.monthly);
  renderDaily(data.daily_trade_series||[]);
  $('reportTime').textContent=data.report_end_wib?`As of ${new Date(data.report_end_wib).toLocaleString('id-ID',{timeZone:'Asia/Jakarta'})} WIB`:'—';
  $('scopeCards').innerHTML=[['Report sell symbols',s.report_symbol_count],['Included PnL',s.included_realized_pnl_symbol_count],['Blocked',s.blocked_realized_pnl_symbol_count],['Closed-trade symbols < $1',s.low_price_report_symbol_count],['Closed-trade symbols ≥ $1',s.high_price_report_symbol_count],['Sell fills in cohort',s.report_sell_fill_count_in_a3_2]].map(([k,v])=>`<div><span>${esc(k)}</span><strong>${esc(v??'—')}</strong></div>`).join('');
  const included=(data.included_realized_pnl_symbols||[]).map(x=>`<span class="pill early">${esc(x)}</span>`).join(' ')||'<span class="muted">Tidak ada</span>';
  const blocked=(data.blocked_realized_pnl_symbols||[]).map(x=>`<div class="blocked-symbol"><strong>${esc(x.symbol)}</strong><span>${esc(x.blocker)}</span></div>`).join('')||'<span class="muted">Tidak ada blocked symbol</span>';
  $('symbolScope').innerHTML=`<h3>Included</h3><div class="symbol-pills">${included}</div><h3>Blocked</h3>${blocked}`;
  const ui=data.ui||{}, navFresh=a.freshness||{};
  const age=ui.nav_age_seconds??navFresh.age_seconds;
  const ageText=age===null||age===undefined?'NAV age —':`NAV age ${Math.round(Number(age))}s`;
  $('accountStatus').textContent=`Read only · ${ui.status||navFresh.status||'UNKNOWN'} · ${ageText}`;
  $('footerStatus').textContent=ui.status||navFresh.status||'—';
}

async function load(){
  if(refreshInFlight)return; refreshInFlight=true; $('refresh').disabled=true;
  try{ const r=await fetch('/api/v2/account/performance',{cache:'no-store'}); const d=await r.json(); if(!r.ok)throw new Error(d.detail||`HTTP ${r.status}`); render(d); }
  catch(err){ $('accountStatus').textContent=`Account performance unavailable: ${err.message}`; $('footerStatus').textContent='UNAVAILABLE'; }
  finally{ refreshInFlight=false; $('refresh').disabled=false; }
}
$('refresh').addEventListener('click',load);
load();
