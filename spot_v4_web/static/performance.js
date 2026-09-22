"use strict";
let payload = null;
const $ = id => document.getElementById(id);
const value = x => x == null ? "—" : String(x);
const time = x => x ? new Date(x).toLocaleString("id-ID", {timeZone:"Asia/Jakarta"}) + " WIB" : "—";
function render() {
  $("history").replaceChildren();
  $("detail").textContent = "Pilih sinyal untuk melihat rencana dan target.";
  if (!payload) {
    ["total","filled","active","terminal","tp1","shown","watermark"].forEach(id => $(id).textContent = "—");
    return;
  }
  const hours = $("period").value;
  const cutoff = hours === "all" ? -Infinity : Date.now() - Number(hours)*3600000;
  const rows = payload.signal_history.filter(s => new Date(s.decision_at).getTime() >= cutoff);
  const filled = rows.filter(s => s.fill_at != null);
  const tp1 = filled.filter(s => s.highest_tp_hit >= 1);
  $("total").textContent = rows.length;
  $("filled").textContent = filled.length;
  $("active").textContent = rows.filter(s => !s.terminal).length;
  $("terminal").textContent = rows.filter(s => s.terminal).length;
  $("tp1").textContent = filled.length ? tp1.length + "/" + filled.length + " (" + (100*tp1.length/filled.length).toFixed(1) + "%)" : "— (0 filled)";
  const filters = {
    all: () => true, active: s => !s.terminal,
    ready: s => s.ui_status === "SIGNAL_READY", terminal: s => s.terminal,
    tp1: s => s.highest_tp_hit >= 1, invalid: s => s.lifecycle_state === "INVALID",
  };
  const visible = rows.filter(filters[$("filter").value]);
  $("shown").textContent = visible.length + " sinyal ditampilkan";
  $("watermark").textContent = "Aktivasi: " + time(payload.activation_watermark);
  for (const s of visible) {
    const tr = document.createElement("tr");
    [s.symbol,s.public_signal_id,s.lifecycle_state,time(s.decision_at),s.entry_reference,
      s.fill_price,s.invalid_below,s.highest_tp_hit + "/" + s.target_count,
      value(s.mfe_pct) + " / " + value(s.mae_pct)].forEach(x => {
      const td = document.createElement("td"); td.textContent = value(x); tr.append(td);
    });
    const td = document.createElement("td"), button = document.createElement("button");
    button.className = "btn mini"; button.textContent = "Detail";
    button.addEventListener("click", () => {
      $("detail").textContent = JSON.stringify({
        coin:s.symbol, id:s.public_signal_id, status:s.lifecycle_state,
        entry:s.entry_reference, fill:s.fill_price, invalidasi:s.invalid_below,
        target:s.targets, exit_profile:s.exit_profile, lane:s.lane,
        strategy:s.strategy_id, profile:s.profile_id, diamati:time(s.observed_at),
      }, null, 2);
    });
    td.append(button); tr.append(td); $("history").append(tr);
  }
  if (!visible.length) {
    const tr=document.createElement("tr"), td=document.createElement("td");
    td.colSpan=10; td.className="loading"; td.textContent="Belum ada sinyal canonical pada filter ini.";
    tr.append(td); $("history").append(tr);
  }
}
async function load() {
  try {
    const response = await fetch("/api/latest", {cache:"no-store"});
    if (!response.ok) throw new Error("unavailable");
    payload=await response.json();
    $("perfStatus").textContent = payload.ui.status + " · " + time(payload.ui.source_evaluated_at) + " · " + payload.ui.message;
  } catch (_) {
    payload=null;
    $("perfStatus").textContent="Data canonical tidak tersedia atau kedaluwarsa. Tidak memakai snapshot legacy.";
  }
  render();
}
$("refresh").addEventListener("click", load);
$("period").addEventListener("change", render);
$("filter").addEventListener("change", render);
load();
setInterval(load, 30000);
