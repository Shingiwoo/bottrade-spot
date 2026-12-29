"use strict";
const $=id=>document.getElementById(id);
let snapshot=null, selected=null, selectedDetailRow=null, replaySnapshot=null, refreshTimer=null;

function esc(v){return String(v??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#039;");}
function numeric(v){if(v===null||v===undefined||v==="")return null;const n=Number(v);return Number.isFinite(n)?n:null;}
function num(v,d=1){const n=numeric(v);return n===null?"—":n.toFixed(d);}
function rsPp(v){const n=numeric(v);return n===null?"—":(n>=0?"+":"")+n.toFixed(2)+" pp";}
function pct(v){const n=numeric(v);return n===null?"—":(n>=0?"+":"")+n.toFixed(1)+"%";}
function percentValue(v,d=1){const n=numeric(v);return n===null?"—":n.toFixed(d)+"%";}
function ratioPct(v,d=0){const n=numeric(v);return n===null?"—":(n*100).toFixed(d)+"%";}
function coveragePct(meta){const n=numeric(meta?.component_coverage);return n===null?null:Math.max(0,Math.min(100,n*100));}
function coverageLabel(meta){const n=coveragePct(meta);return n===null?"evidence —":n.toFixed(0)+"% evidence";}
function coverageTitle(meta){const n=coveragePct(meta);const missing=(meta?.missing_components||[]).map(x=>String(x).replaceAll("_"," "));return (n===null?"Evidence coverage unavailable":"Evidence coverage "+n.toFixed(0)+"%")+(missing.length?". Missing: "+missing.join(", "):". No missing components reported.");}
function scoreCell(v,meta){return '<div class="cr-score-stack" title="'+esc(coverageTitle(meta))+'"><strong>'+num(v,0)+'</strong><small>'+esc(coverageLabel(meta))+'</small></div>';}
function stateClass(s){s=String(s||"").toUpperCase();if(s==="IGNITION_READY")return"cr-green";if(["PRE_HYPER_WATCH","HYPER_ARMED","FOLLOWER_ACTIVATING"].includes(s))return"cr-yellow";if(s==="ROTATION_WATCH")return"cr-blue";if(["SECOND_LEG_WATCH","REACCELERATION"].includes(s))return"cr-orange";if(["CHASE","LAGGARD_WEAK","INVALID"].includes(s))return"cr-red";return"cr-gray";}
function stateBadge(s){return '<span class="cr-state '+stateClass(s)+'">'+esc(String(s||"UNKNOWN").replaceAll("_"," "))+"</span>";}
function arrow(v){const n=numeric(v);if(n===null)return"—";return n>=67?"↑↑":n>=52?"↑":n>=40?"→":"↓";}
function downstreamBadge(row){const d=row.downstream||{}, a=d.action||"NO DECISION";const cls=d.actionable_entry_shadow?"cr-green":a==="CHASE"||a==="INVALID"?"cr-red":"cr-gray";return '<span class="cr-state '+cls+'">'+esc(a.replaceAll("_"," "))+"</span>";}
function sourceTime(v){if(!v)return"—";const d=new Date(v);return Number.isNaN(d.getTime())?"—":d.toLocaleString("id-ID",{timeZone:"Asia/Jakarta",hour12:false});}

function renderDataQuality(p){const e=$("crDataQuality");if(!e)return;const q=p?.data_quality||{};const btc=q.daily?.BTCUSDT||{},eth=q.daily?.ETHUSDT||{};if(!q.model){e.hidden=false;e.textContent="Kualitas histori belum dapat diverifikasi.";return;}if(!q.warning){e.hidden=true;e.textContent="";return;}const parts=["KUALITAS HISTORI"];parts.push("Memory "+(q.memory?.status||"UNKNOWN")+(q.memory?.age_days!=null?" ("+q.memory.age_days+" hari)":""));for(const [symbol,r] of [["BTC",btc],["ETH",eth]])parts.push(symbol+" D1 "+(r.status||"UNKNOWN")+(r.last_closed_day?" · terakhir "+r.last_closed_day+" UTC":"")+(r.gap_days!=null?" · tertinggal "+r.gap_days+" hari":""));parts.push("Breadth 7D: "+(q.sector_breadth_7d||"UNVERIFIED"));e.textContent=parts.join(" | ");e.hidden=false;}
function renderKpi(p){const c=p.counts||{},s=c.states||{};$("kCandidates").textContent=c.candidates??0;$("kSectors").textContent=c.sectors??0;$("kPreHyper").textContent=s.PRE_HYPER_WATCH??0;$("kArmed").textContent=s.HYPER_ARMED??0;$("kIgnition").textContent=s.IGNITION_READY??0;$("kCoverage").textContent=percentValue(p.taxonomy_coverage_pct,1);}
function renderSectors(p){const root=$("sectorGrid"),rows=(p.sectors||[]).slice(0,12);if(!rows.length){root.innerHTML='<div class="detail-empty">Sector map belum tersedia.</div>';return;}root.innerHTML=rows.map(r=>{const score=numeric(r.sector_strength_score),barScore=score===null?0:score;return '<article class="cr-sector-card"><div class="cr-sector-top"><div><strong>'+esc(r.label||r.sector_id)+'</strong><div>'+stateBadge(r.sector_state)+'</div></div><span class="cr-sector-score">'+num(score,0)+'</span></div><div class="cr-sector-bar" style="color:'+ (barScore>=70?"#69d78e":barScore>=45?"#f0b90b":"#76a7ff") +'"><span style="width:'+Math.max(0,Math.min(100,barScore))+'%"></span></div><div class="cr-sector-meta"><small>Breadth 20 '+percentValue(r.breadth_20,0)+'</small><small>Member coverage '+ratioPct(r.sector_coverage,0)+'</small></div><div class="cr-sector-meta cr-sector-coverage-note"><small>Global taxonomy '+percentValue(p.taxonomy_coverage_pct,1)+'</small><small>'+esc(p.source?.taxonomy_version||"taxonomy —")+'</small></div><div class="cr-sector-list"><strong>Leader:</strong> '+esc((r.leaders||[]).map(x=>x.replace(/USDT$/,"")).join(", ")||"—")+'<br><strong>Follower:</strong> '+esc((r.followers_activating||[]).map(x=>x.replace(/USDT$/,"")).join(", ")||"—")+'</div></article>';}).join("");}
function renderPipeline(p){const s=(p.counts||{}).states||{};const stages=[["ROTATION WATCH",s.ROTATION_WATCH||0,"cr-blue"],["FOLLOWER / PRE",s.PRE_HYPER_WATCH||0,"cr-yellow"],["HYPER ARMED",s.HYPER_ARMED||0,"cr-yellow"],["IGNITION",s.IGNITION_READY||0,"cr-green"],["SECOND LEG",s.SECOND_LEG_WATCH||0,"cr-orange"],["CHASE / WEAK",(s.CHASE||0)+(s.LAGGARD_WEAK||0),"cr-red"]];$("pipeline").innerHTML=stages.map(x=>'<div class="cr-stage"><strong>'+x[1]+'</strong><small class="'+x[2]+'">'+x[0]+"</small></div>").join("");}
function filtered(){const f=$("stateFilter").value,q=($("coinSearch")?.value||"").trim().toUpperCase().replace(/\s+/g,"");return (snapshot?.candidates||[]).filter(r=>{if(f!=="ALL"&&r.rotation_state!==f)return false;if(!q)return true;const symbol=String(r.symbol||"").toUpperCase(),base=symbol.replace(/USDT$/,"");return symbol.includes(q)||base.includes(q);});}
function renderCandidates(){const rows=filtered(),body=$("candidateRows");if(!rows.length){body.innerHTML='<tr><td colspan="13" class="loading">Tidak ada candidate untuk filter ini.</td></tr>';return;}body.innerHTML=rows.slice(0,80).map((r,i)=>{const sc=r.scores||{},live=r.live_context||{},sector=r.sector||{};return '<tr data-symbol="'+esc(r.symbol)+'"><td>'+(i+1)+'</td><td><strong>'+esc(r.symbol.replace(/USDT$/,""))+'</strong></td><td>'+esc(sector.label||r.sector_id||"—")+'</td><td>'+stateBadge(r.rotation_state)+'</td><td class="cr-score">'+scoreCell(sc.rotation_potential,r.rotation_components)+'</td><td class="cr-score">'+scoreCell(sc.ignition_now,r.ignition_components)+'</td><td class="cr-score">'+num(sc.final_priority,0)+'</td><td>'+esc(sc.confidence||"—")+'</td><td title="RS 1H vs BTC · observasi Web, bukan score produsen">'+rsPp(live.rs_observation?.rs_1h_vs_btc_pp)+'</td><td>'+arrow(live.oi_reservoir_score)+'</td><td>'+num(live.room_score,0)+'</td><td>'+downstreamBadge(r)+'</td><td>'+esc(r.health||"—")+'</td></tr>';}).join("");body.querySelectorAll("tr[data-symbol]").forEach(tr=>tr.addEventListener("click",()=>loadDetail(tr.dataset.symbol)));}
function memoryBox(h,k){const v=h["return_30d_"+k];return '<div><small>P'+(k===0?"0":"-"+k)+'</small><strong>'+pct(v)+'</strong></div>';}
function evidenceLine(label,v,suffix=""){return "<div><span>"+esc(label)+"</span><strong>"+esc(v==null?"—":v)+esc(suffix)+"</strong></div>";}
function displayState(v){return v==null||v===""?"—":String(v).replaceAll("_"," ");}
function priceValue(v){const n=numeric(v);if(n===null)return"—";const d=n>=100?2:n>=1?4:n>=0.01?6:n>=0.0001?8:10;return n.toFixed(d);}
function trendMetric(v,d=0){return numeric(v)===null?"—":arrow(v)+" "+num(v,d);}
function booleanText(v){return v===true?"YES":v===false?"NO":"—";}
function cleanText(v){return String(v??"—").replace(/s+/g," ").trim()||"—";}
function textLine(label,value){return label+": "+cleanText(value);}
function candidateCopyText(row){
  if(!row)return"";
  const sc=row.scores||{},h=row.history||{},rs=row.relative_strength_history||{},live=row.live_context||{},d=row.downstream||{},sec=row.sector||{},states=live.source_states||{};
  return [
    "CAPITAL ROTATION — CANDIDATE DETAIL",
    textLine("Coin",row.symbol),
    textLine("Sector",sec.label||row.sector_id),
    textLine("Rotation State",displayState(row.rotation_state)),
    textLine("Health",row.health),
    "",
    "SCORE",
    textLine("Rotation Potential",num(sc.rotation_potential,0)+" · "+coverageLabel(row.rotation_components)),
    textLine("Ignition Now",num(sc.ignition_now,0)+" · "+coverageLabel(row.ignition_components)),
    textLine("Final Priority",num(sc.final_priority,0)),
    textLine("Confidence",sc.confidence),
    "",
    "ROTATION CONTEXT",
    textLine("Sector Strength",num(sec.sector_strength_score,0)),
    textLine("Sector State",displayState(sec.sector_state)),
    textLine("Member Coverage",ratioPct(sec.sector_coverage,0)),
    textLine("RS30 Acceleration",num(rs.rs30_accel_raw,2)),
    textLine("P0 30D",pct(h.return_30d_0)),
    textLine("P-1 30D",pct(h.return_30d_1)),
    textLine("P-2 30D",pct(h.return_30d_2)),
    textLine("P-3 30D",pct(h.return_30d_3)),
    "",
    "LIVE CONFIRMATION",
    textLine("Live RS score (producer)",trendMetric(live.live_rs_score,0)),
    textLine("RS 1H vs BTC (Web observation only)",rsPp(live.rs_observation?.rs_1h_vs_btc_pp)),
    textLine("RS source status",live.rs_observation?.status),
    textLine("RS market data as-of",sourceTime(live.rs_observation?.market_data_as_of)),
    textLine("Rank Velocity",trendMetric(live.rank_velocity_score,0)),
    textLine("Volume Acceleration",trendMetric(live.volume_acceleration_score,0)),
    textLine("Price Persistence",trendMetric(live.price_persistence_score,0)),
    textLine("OI Reservoir",trendMetric(live.oi_reservoir_score,0)),
    textLine("OI Impulse",trendMetric(live.oi_impulse_score,0)),
    textLine("Immediate Buy Flow",trendMetric(live.immediate_buy_flow_score,0)),
    textLine("Flow Evidence",ratioPct(live.flow_present_factor,0)),
    textLine("Sonar State",displayState(states.sonar_state)),
    textLine("Micro State",displayState(states.micro_state)),
    textLine("Major Mover",displayState(states.major_mover_state)),
    textLine("Context Age",num(live.age_seconds,0)+"s"),
    "",
    "STRUCTURE",
    textLine("Memory Close",priceValue(row.latest_close)),
    textLine("Memory Close Source",sourceTime(row.latest_close_source_at)),
    textLine("Base Structure",num(live.base_structure_score,0)),
    textLine("Structure Trigger",num(live.structure_trigger_score,0)),
    textLine("Trigger Accepted",booleanText(row.trigger_accepted)),
    textLine("Room Score",num(live.room_score,0)),
    textLine("Downstream Hint",displayState(row.downstream_hint)),
    textLine("Live Context Authority",displayState(live.decision_authority)),
    "",
    "DOWNSTREAM AUTHORITY",
    textLine("Capital Rotation",displayState(row.rotation_state)),
    textLine("Fast Qualification",displayState(d.qualification_status)),
    textLine("Entry Decision",displayState(d.action)),
    textLine("Entry Status",d.actionable_entry_shadow?"ACTIONABLE SHADOW":"BELUM ENTRY"),
    "",
    "Boundary: Capital Rotation bukan BUY/entry authority. Entry diputuskan downstream; exchange execution tetap domain BE."
  ].join("\n");
}
function replayCopyText(p){
  if(!p||!p.snapshot_day)return"";
  const s=p.state_counts||{},top=p.top_rotation||[],ev=p.evaluation||{},rows=ev.rows||[];
  const lines=[
    "CAPITAL ROTATION — HISTORICAL REPLAY",
    textLine("Snapshot Day",p.snapshot_day),
    textLine("Snapshot At",sourceTime(p.snapshot_at)),
    textLine("No-lookahead",p.no_lookahead?"PASS":"FAIL"),
    textLine("Future Outcome Read By Replay",p.future_outcome_read?"FAIL":"NO"),
    textLine("Candidate",p.candidate_count??0),
    textLine("Pre-Hyper",s.PRE_HYPER_WATCH??0),
    textLine("Hyper Armed",s.HYPER_ARMED??0),
    textLine("Taxonomy Coverage",percentValue(p.taxonomy_coverage_pct,1)),
    "",
    "TOP ROTATION AT T0"
  ];
  if(top.length)top.slice(0,8).forEach((x,i)=>lines.push((i+1)+". "+cleanText(x.symbol?.replace(/USDT$/,""))+" · ROT "+num(x.rotation_potential,0)+" · "+displayState(x.rotation_state)));
  else lines.push("—");
  lines.push("","OUTCOME AFTER T0",textLine("Source",ev.source_model||"UNAVAILABLE"),textLine("Horizon",(ev.outcome_horizon_hours??"—")+"H"),textLine("Feedback To Score",ev.future_outcome_feedback_into_score?"FAIL":"NO"));
  if(rows.length){
    rows.forEach((row,i)=>{
      const o=row.outcome||{};
      lines.push(
        "",
        "Outcome "+(i+1)+" — "+cleanText((row.symbol||"—").replace(/USDT$/,"")),
        textLine("Rotation State",displayState(row.rotation_state)),
        textLine("Rotation Potential",num(row.rotation_potential,0)),
        textLine("Evidence Coverage",ratioPct(row.component_coverage,0)),
        textLine("Entry",priceValue(o.entry_price)),
        textLine("+5%",replayHit(o,"plus_5")),
        textLine("+10%",replayHit(o,"plus_10")),
        textLine("+20%",replayHit(o,"plus_20")),
        textLine("MFE 72H",pct(o.mfe_72h_pct)),
        textLine("MAE 72H",pct(o.mae_72h_pct)),
        textLine("Mature",booleanText(o.mature))
      );
    });
  }else lines.push("","No matured threshold-crossing outcome for this T0.");
  lines.push("","Boundary: outcome setelah T0 hanya untuk evaluasi dan tidak boleh feedback ke scoring.");
  return lines.join("\n");
}
async function copyText(text,button){
  if(!text||!button)return;
  const old=button.textContent;
  try{
    if(navigator.clipboard&&window.isSecureContext)await navigator.clipboard.writeText(text);
    else{
      const ta=document.createElement("textarea");ta.value=text;ta.setAttribute("readonly","");ta.style.position="fixed";ta.style.opacity="0";document.body.appendChild(ta);ta.select();document.execCommand("copy");ta.remove();
    }
    button.textContent="Copied";
    button.classList.add("cr-copy-success");
  }catch(_){button.textContent="Copy gagal";}
  setTimeout(()=>{button.textContent=old;button.classList.remove("cr-copy-success");},1400);
}
function setTermsOpen(open){
  const modal=$("termsModal");
  if(!modal)return;
  modal.hidden=!open;
  modal.setAttribute("aria-hidden",open?"false":"true");
  document.body.classList.toggle("cr-modal-open",open);
  if(open)$("termsCloseBtn")?.focus();
}

function renderDetail(row){selected=row.symbol;selectedDetailRow=row;$("copyCandidateBtn").disabled=false;const sc=row.scores||{},h=row.history||{},rs=row.relative_strength_history||{},live=row.live_context||{},d=row.downstream||{},sec=row.sector||{},states=live.source_states||{};$("candidateDetail").className="";$("candidateDetail").innerHTML='<div class="cr-detail-head"><div><div class="cr-detail-symbol">'+esc(row.symbol)+'</div><div class="muted">'+esc(sec.label||row.sector_id||"—")+' · '+stateBadge(row.rotation_state)+'</div></div><span class="cr-state '+stateClass(row.health)+'">'+esc(row.health||"—")+'</span></div><div class="cr-score-grid"><div class="cr-score-box" title="'+esc(coverageTitle(row.rotation_components))+'"><span>Rotation Potential</span><strong>'+num(sc.rotation_potential,0)+'</strong><small>'+esc(coverageLabel(row.rotation_components))+'</small></div><div class="cr-score-box" title="'+esc(coverageTitle(row.ignition_components))+'"><span>Ignition Now</span><strong>'+num(sc.ignition_now,0)+'</strong><small>'+esc(coverageLabel(row.ignition_components))+'</small></div><div class="cr-score-box"><span>Final Priority</span><strong>'+num(sc.final_priority,0)+'</strong><small>derived priority</small></div><div class="cr-score-box"><span>Confidence</span><strong>'+esc(sc.confidence||"—")+'</strong><small>source confidence</small></div></div><section class="cr-detail-section"><div class="cr-section-title"><strong>ROTATION CONTEXT</strong><small>historical + sector evidence</small></div><div class="cr-detail-summary-grid"><div><span>Sector strength</span><strong>'+num(sec.sector_strength_score,0)+'</strong><small>'+esc(displayState(sec.sector_state))+' · member coverage '+ratioPct(sec.sector_coverage,0)+'</small></div><div><span>RS30 acceleration</span><strong>'+num(rs.rs30_accel_raw,2)+'</strong><small>historical relative-strength acceleration</small></div></div><div class="cr-memory">'+[0,1,2,3].map(k=>memoryBox(h,k)).join("")+'</div></section><section class="cr-detail-section"><div class="cr-section-title"><strong>LIVE CONFIRMATION</strong><small>money entering now?</small></div><div class="cr-evidence-grid">'+evidenceLine("Live RS score (producer)",trendMetric(live.live_rs_score,0))+evidenceLine("RS 1H vs BTC (read-only)",rsPp(live.rs_observation?.rs_1h_vs_btc_pp))+evidenceLine("RS source status",live.rs_observation?.status)+evidenceLine("RS source timestamp",sourceTime(live.rs_observation?.market_data_as_of))+evidenceLine("Rank velocity",trendMetric(live.rank_velocity_score,0))+evidenceLine("Volume acceleration",trendMetric(live.volume_acceleration_score,0))+evidenceLine("Price persistence",trendMetric(live.price_persistence_score,0))+evidenceLine("OI reservoir",trendMetric(live.oi_reservoir_score,0))+evidenceLine("OI impulse",trendMetric(live.oi_impulse_score,0))+evidenceLine("Immediate buy flow",trendMetric(live.immediate_buy_flow_score,0))+evidenceLine("Flow evidence",ratioPct(live.flow_present_factor,0))+evidenceLine("Sonar state",displayState(states.sonar_state))+evidenceLine("Micro state",displayState(states.micro_state))+evidenceLine("Major mover",displayState(states.major_mover_state))+evidenceLine("Context age",num(live.age_seconds,0),"s")+'</div></section><section class="cr-detail-section"><div class="cr-section-title"><strong>STRUCTURE</strong><small>no invented trigger/room data</small></div><div class="cr-evidence-grid">'+evidenceLine("Memory close",priceValue(row.latest_close))+evidenceLine("Memory close source",sourceTime(row.latest_close_source_at))+evidenceLine("Base structure",num(live.base_structure_score,0))+evidenceLine("Structure trigger",num(live.structure_trigger_score,0))+evidenceLine("Trigger accepted",booleanText(row.trigger_accepted))+evidenceLine("Room score",num(live.room_score,0))+evidenceLine("Downstream hint",displayState(row.downstream_hint))+evidenceLine("Live context authority",displayState(live.decision_authority))+'</div></section><div class="cr-downstream"><div class="cr-section-title"><strong>DOWNSTREAM AUTHORITY</strong><small>rotation detection ≠ entry authority</small></div><div class="cr-flow-arrow">Capital Rotation '+esc(displayState(row.rotation_state))+'</div><div class="cr-flow-arrow">↓</div><div class="cr-flow-arrow">Fast Qualification '+esc(displayState(d.qualification_status))+'</div><div class="cr-flow-arrow">↓</div><div class="cr-flow-arrow">Entry Decision '+esc(displayState(d.action))+'</div><div class="cr-warning">ENTRY STATUS: <strong>'+(d.actionable_entry_shadow?"ACTIONABLE SHADOW":"BELUM ENTRY")+'</strong> · rotation score tidak memberi authority.</div></div>';}
async function loadDetail(symbol){const local=(snapshot?.candidates||[]).find(r=>r.symbol===symbol);if(local)renderDetail(local);try{const res=await fetch("/api/v2/capital-rotation/candidate/"+encodeURIComponent(symbol),{cache:"no-store"});if(res.ok){const body=await res.json();if(body.row)renderDetail(body.row);}}catch(_){}}
function durationMin(v){const n=numeric(v);if(n===null)return"—";if(n<60)return Math.round(n)+"m";const h=Math.floor(n/60),m=Math.round(n-h*60);return h+"h"+(m?(" "+m+"m"):"");}
function replayHit(o,key){const x=o?.[key];if(!x)return"—";if(!x.hit)return"NO";return "YES · "+durationMin(x.time_to_hit_min);}
function replayOutcomeCard(row){const o=row.outcome||{};return '<article class="cr-outcome-card"><div class="cr-outcome-head"><strong>'+esc((row.symbol||"—").replace(/USDT$/,""))+'</strong>'+stateBadge(row.rotation_state)+'</div><div class="cr-outcome-meta"><span>ROT '+num(row.rotation_potential,0)+'</span><span>'+ratioPct(row.component_coverage,0)+' evidence</span><span>Entry '+priceValue(o.entry_price)+'</span></div><div class="cr-outcome-grid">'+evidenceLine("+5%",replayHit(o,"plus_5"))+evidenceLine("+10%",replayHit(o,"plus_10"))+evidenceLine("+20%",replayHit(o,"plus_20"))+evidenceLine("MFE 72H",pct(o.mfe_72h_pct))+evidenceLine("MAE 72H",pct(o.mae_72h_pct))+evidenceLine("Mature",booleanText(o.mature))+'</div></article>';}
function renderReplay(p){const root=$("replayDetail");if(!p||!p.snapshot_day){replaySnapshot=null;$("copyReplayBtn").disabled=true;root.className="detail-empty";root.textContent="Replay tidak tersedia.";return;}replaySnapshot=p;$("copyReplayBtn").disabled=false;const s=p.state_counts||{},top=p.top_rotation||[],ev=p.evaluation||{},rows=ev.rows||[];root.className="";root.innerHTML='<section class="cr-replay-section"><div class="cr-section-title"><strong>SNAPSHOT T0</strong><small>causal replay · scoring source only</small></div><div class="cr-replay-card"><div class="cr-replay-line"><span>Snapshot day</span><strong>'+esc(p.snapshot_day)+'</strong></div><div class="cr-replay-line"><span>Snapshot at</span><strong>'+esc(sourceTime(p.snapshot_at))+'</strong></div><div class="cr-replay-line"><span>No-lookahead</span><strong>'+(p.no_lookahead?"PASS":"FAIL")+'</strong></div><div class="cr-replay-line"><span>Future outcome read by replay</span><strong>'+(p.future_outcome_read?"FAIL":"NO")+'</strong></div><div class="cr-replay-line"><span>Candidate</span><strong>'+esc(p.candidate_count??0)+'</strong></div><div class="cr-replay-line"><span>Pre-Hyper</span><strong>'+esc(s.PRE_HYPER_WATCH??0)+'</strong></div><div class="cr-replay-line"><span>Hyper Armed</span><strong>'+esc(s.HYPER_ARMED??0)+'</strong></div><div class="cr-replay-line"><span>Taxonomy</span><strong>'+percentValue(p.taxonomy_coverage_pct,1)+'</strong></div><div class="cr-warning"><strong>Top rotation at T0:</strong><br>'+esc(top.slice(0,8).map(x=>x.symbol.replace(/USDT$/,"")+" ROT "+num(x.rotation_potential,0)+" · "+displayState(x.rotation_state)).join(" | ")||"—")+'</div></div></section><section class="cr-replay-section"><div class="cr-section-title"><strong>OUTCOME AFTER T0</strong><small>evaluation only · never feedback into score</small></div><div class="cr-eval-boundary"><span>Source: '+esc(ev.source_model||"UNAVAILABLE")+'</span><span>Horizon: '+esc(ev.outcome_horizon_hours??"—")+'H</span><span>Feedback to score: '+(ev.future_outcome_feedback_into_score?"FAIL":"NO")+'</span></div>'+(rows.length?'<div class="cr-outcome-list">'+rows.map(replayOutcomeCard).join("")+'</div>':'<div class="cr-replay-empty">No matured threshold-crossing outcome for this T0.</div>')+'<div class="cr-replay-note">Current evaluator provides +5/+10/+20 and MFE/MAE 72H only. +3%, MFE 1H/6H/24H, and Top20/10/5 outcome are not produced yet, so UI does not fabricate them.</div></section>';}
async function loadReplay(){const day=$("replayDay").value;if(!day)return;replaySnapshot=null;$("copyReplayBtn").disabled=true;$("replayDetail").className="detail-empty";$("replayDetail").textContent="Memuat replay "+day+"…";try{const res=await fetch("/api/v2/capital-rotation/replay?day="+encodeURIComponent(day),{cache:"no-store"});if(!res.ok)throw new Error("HTTP "+res.status);renderReplay(await res.json());}catch(e){$("replayDetail").textContent="Replay "+day+" belum tersedia."}}
async function refresh(){try{const res=await fetch("/api/v2/capital-rotation",{cache:"no-store"});if(!res.ok)throw new Error("HTTP "+res.status);snapshot=await res.json();const staleSec=Number(snapshot.ui?.source_age_seconds||0);const staleDays=Number.isFinite(staleSec)?Math.floor(staleSec/86400):0;const isStale=snapshot.ui?.status==="STALE"||staleSec>86400;const staleBanner=$("crStaleBanner");if(staleBanner){staleBanner.hidden=!isStale;staleBanner.textContent=isStale?"OBSERVASI — DATA BASI "+staleDays+" HARI · sumber "+sourceTime(snapshot.evaluated_at)+" · bukan dasar pilih koin hari ini":"";}$("crStatus").textContent=(isStale?"OBSERVASI — DATA BASI "+staleDays+" HARI · ":"")+(snapshot.ui?.status||"FRESH")+" · "+sourceTime(snapshot.evaluated_at)+" · authority NONE";$("crWatermark").textContent="memory "+sourceTime(snapshot.source?.memory_snapshot_at)+" · taxonomy "+(snapshot.source?.taxonomy_version||"—");renderDataQuality(snapshot);renderKpi(snapshot);renderSectors(snapshot);renderPipeline(snapshot);renderCandidates();if(selected){const row=(snapshot.candidates||[]).find(x=>x.symbol===selected);if(row)renderDetail(row);}}catch(e){snapshot=null;$("crStatus").textContent="Capital Rotation shadow belum tersedia · "+e.message;$("candidateRows").innerHTML='<tr><td colspan="13" class="loading">Read model belum tersedia.</td></tr>';}}
$("refreshBtn").addEventListener("click",refresh);$("stateFilter").addEventListener("change",renderCandidates);$("coinSearch").addEventListener("input",renderCandidates);$("loadReplay").addEventListener("click",loadReplay);$("copyCandidateBtn").addEventListener("click",()=>copyText(candidateCopyText(selectedDetailRow),$("copyCandidateBtn")));$("copyReplayBtn").addEventListener("click",()=>copyText(replayCopyText(replaySnapshot),$("copyReplayBtn")));$("termsBtn").addEventListener("click",()=>setTermsOpen(true));$("termsCloseBtn").addEventListener("click",()=>setTermsOpen(false));$("termsModal").addEventListener("click",e=>{if(e.target?.hasAttribute("data-close-terms"))setTermsOpen(false);});document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!$("termsModal").hidden)setTermsOpen(false);});const today=new Date();$("replayDay").value=today.toISOString().slice(0,10);refresh();refreshTimer=setInterval(()=>{if(!document.hidden)refresh();},60000);
