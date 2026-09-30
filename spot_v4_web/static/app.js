const state = { payload: null, selected: null, moverWindow: "1h" };
const AUTO_REFRESH_MS = 30000;
const ACTIVE_PIN_STORAGE_KEY = "canonicalBSActiveSignalPinsV1";

const PHASE_NAMES = {
  P3: "Invalidation / bukti geometri",
  P4: "Generation / requalification",
  P5: "Final Entry Policy",
  P6: "Final Qualification",
  P7: "Target / Exit Plan",
  P8: "Canonical READY"
};

const BLOCKER_ID = {
  PHASE3_UPSTREAM_CONTEXT_INCOMPLETE: "Konteks / geometri Phase 3 belum lengkap",
  PHASE3_GEOMETRY_INCOMPLETE: "Geometri Phase 3 belum lengkap",
  THESIS_INVALIDATED_15M: "Thesis struktur 15M terinvalidasi",
  THESIS_15M_INVALIDATED: "Thesis struktur 15M terinvalidasi",
  GENERATION_INVALIDATED_5M: "Generasi entry 5M terinvalidasi",
  GEOMETRY_NOT_ENTRYABLE: "Geometri entry belum layak dieksekusi",
  PHASE5_NOT_ENTRYABLE: "Final Entry Policy Phase 5 belum entryable",
  PHASE6_NOT_QUALIFIED: "Final Qualification Phase 6 belum lolos",
  PHASE7_NOT_COMPLETE: "Target / Exit Plan Phase 7 belum lengkap",
  UPSTREAM_INTEGRITY_WAIT: "Integritas upstream belum valid",
  ACTIVE_GENERATION_MISSING: "Generasi aktif hilang",
  GENERATION_START_TIME_INVALID: "Waktu mulai generasi tidak valid",
  FROZEN_GENERATION_GEOMETRY_MISSING: "Geometri generasi beku hilang",
  MARKET_CONTEXT_MISSING: "Market context hilang",
  MARKET_CONTEXT_ID_MISMATCH: "Identity market context tidak cocok",
  MARKET_CONTEXT_INCOMPLETE_OR_NONCAUSAL: "Market context belum lengkap/causal",
  GENERATION_RISK_INVALID: "Risk generasi tidak valid",
  ACTIVE_CANONICAL_SYMBOL_OWNER_EXISTS: "Symbol sudah dimiliki plan canonical aktif",
  LIQUIDITY_SNAPSHOT_MISSING: "Snapshot likuiditas hilang",
  SPOT_SYMBOL_NOT_TRADING: "Symbol Spot tidak berstatus TRADING",
  BEST_BID_ASK_INVALID: "Best bid/ask tidak valid",
  ENTRY_OR_STRUCTURAL_INVALIDATION_INVALID: "Entry atau structural invalidation tidak valid",
  RISK_GEOMETRY_MISMATCH: "Geometri risk tidak konsisten",
  PRICE_FILTER_TICK_SIZE_MISSING: "Metadata Binance PRICE_FILTER/tickSize hilang",
  TP1_TICK_NORMALIZATION_FAILED: "Normalisasi tick TP1 gagal",
  TICK_NORMALIZATION_VIOLATED_MINIMUM_TP1: "Normalisasi tick belum memenuhi minimum TP1",
  EXIT_ALLOCATION_SUM_INVALID: "Jumlah alokasi exit tidak valid",
  NO_RETROACTIVE_ENTRY: "Setup lama tidak diaktifkan retroaktif",
  PRE_ACTIVATION_GENERATION: "Generasi berasal dari sebelum activation watermark",
  WAIT_GEOMETRY: "Menunggu geometri entry yang lengkap",
  WAIT_ENTRY_POLICY: "Menunggu Final Entry Policy",
  WAIT_FINAL_QUALIFICATION: "Menunggu Final Qualification",
  WAIT_TARGET_EXIT_PLAN: "Menunggu Target / Exit Plan",
  THESIS_INVALIDATED_RESEARCH: "Thesis 15M invalid; tetap hanya bukti riset"
};

const GLOSSARY = [
  ["Rotation", "Tahap rotasi/pergerakan kandidat dari discovery menuju ekspansi."],
  ["Decision Horizons", "Proyeksi ranking relatif untuk Expected Start FAST 15–60m, MEDIUM 2–8h, dan HOLD/FRESH 8–24h. Read-only; bukan Canonical READY authority."],
  ["Expected Start", "Estimasi kelas waktu relatif kapan ignition/reacceleration dapat mulai bila evidence tetap sehat. Bukan janji waktu exact."],
  ["Potential", "Potensi observasional berbasis room yang memang tersedia di current BS snapshot; bukan target profit sintetis."],
  ["Capture Horizon", "Jendela pengelolaan/capture yang terpisah dari Expected Start. Expected Start ≠ Expected Move ≠ Capture Horizon."],
  ["Capital Velocity", "Kelas relatif kecepatan modal berdasarkan current activation evidence; bukan alasan otomatis entry/exit."],
  ["Market Movers", "Ranking observasional Gainer/Loser Binance Spot pada rolling window 1H, 4H, dan 24H. Tidak memberi authority BUY / SELL / READY."],
  ["Sonar Watch", "Top meaningful Attention Sonar pulse pre-READY di Live Monitor. Urutan: xN terbesar, lalu attention score, lalu evidence terbaru. Research/observability only; bukan BUY / SELL / READY."],
  ["Δ Rank", "Perubahan rank dibanding snapshot mover sebelumnya pada window yang sama. Positif berarti rank menguat (nomor rank mengecil)."],
  ["HOT", "Rotasi sudah kuat menurut scanner discovery. Bukan berarti READY."],
  ["EARLY", "Rotasi awal mulai terbentuk; masih perlu validasi BS."],
  ["DISCOVERY", "Baru ditemukan scanner. Belum menjadi instruksi entry."],
  ["RESERVE DISCOVERY", "Kandidat cadangan dari candidate_pool Fresh Rotation pada snapshot yang sama. Belum memiliki Unified Opportunity identity dan bukan Canonical READY."],
  ["BS Dev", "Status kandidat di pipeline Bottrade Screener sampai Canonical READY."],
  ["Market", "Kondisi pasar/market context yang menyertai opportunity."],
  ["Flow", "Kekuatan aliran partisipasi/volume yang mendukung kandidat."],
  ["Freshness", "Seberapa baru setup/rotasi tersebut pada snapshot saat ini."],
  ["Room (obs)", "Jarak observasional ke prior 30D high/resistance context. Bukan syarat TP1 4% dan bukan hard gate discovery."],
  ["D1 / EMA50", "Jarak harga terhadap EMA50 pada timeframe Daily."],
  ["RS24 / BTC", "Relative Strength 24 jam dibanding pergerakan BTC."],
  ["RS7 / BTC", "Relative Strength 7 hari dibanding BTC."],
  ["BTC↓ LEADER", "Counter-Market Leader. Coin naik atau bertahan paling kuat saat BTC turun dan USDT.D memberi tekanan risk-off. Bukti relative strength terhadap tekanan pasar; bukan instruksi BUY/READY."],
  ["BTC↓ STRONG", "Defensive Outperformer. Coin bertahan sangat baik atau turun jauh lebih kecil daripada BTC saat risk-off. Ranking hint only; bukan BUY/READY."],
  ["BTC↓ RS+", "Relative Outperformer. Coin masih mengungguli BTC saat risk-off, tetapi kekuatannya di bawah kategori STRONG/LEADER. Ranking hint only; bukan BUY/READY."],
  ["ACTIVE (BTC Resilience)", "Tes risk-off sedang aktif pada snapshot terbaru: BTC turun, USDT.D naik pada timeframe terkait, dan response coin sedang diukur langsung."],
  ["RECENT (BTC Resilience)", "Bukti resilience terbaru dipertahankan sementara agar tidak hilang ketika BTC berhenti turun sesaat. TTL: 5M-only 20 menit, 5M+15M 45 menit, confirmed 1H 120 menit. RECENT langsung gugur bila tes risk-off baru menunjukkan coin gagal bertahan."],
  ["Vol 1H", "Percepatan volume 1 jam relatif terhadap baseline."],
  ["Taker Buy", "Proporsi transaksi market-buy pada observasi 1 jam."],
  ["4H / 1H", "Ringkasan struktur harga pada timeframe 4 jam / 1 jam."],
  ["Structure Score", "Skor kualitas struktur discovery. Bukan keputusan READY."],
  ["Flow Score", "Skor flow discovery. Bukan keputusan READY."],
  ["Canonical READY", "BS sudah memiliki plan lengkap dan immutable untuk Signal Dev/PAPER."],
  ["Signal Dev", "Representasi PAPER dari Canonical READY. Bukan authority keputusan baru."],
  ["Lane", "Lane canonical dari BS: FAST, MEDIUM, atau SWING. UI hanya menampilkan nilai canonical yang sudah tersimpan; nilai kosong/historical ditampilkan —."],
  ["Trigger xN", "x1 = signal awal. x2/x3/x4 = READY ulang pada symbol yang sama saat owner masih aktif; confirmation/evidence saja, tidak membuka posisi atau menambah modal."],
  ["MFE", "Maximum Favorable Excursion: gerak terbaik sejak entry."],
  ["MAE", "Maximum Adverse Excursion: gerak terburuk sejak entry."],
  ["Invalid / SL", "Harga invalidasi struktural plan."],
  ["TP", "Target profit yang berasal dari immutable Canonical BS Plan."],
  ["[P3]", "Invalidation / bukti geometri."],
  ["[P4]", "Generation / requalification."],
  ["[P5]", "Final Entry Policy."],
  ["[P6]", "Final Qualification."],
  ["[P7]", "Target / Exit Plan."],
  ["[P8]", "Canonical READY authority."],
  ["HARD", "Blocker integritas, safety, atau executability. Canonical READY tetap tertutup sampai diperbaiki."],
  ["RESEARCH", "Blocker lifecycle/geometri yang tetap boleh dipantau dan direqualifikasi, tetapi tidak membuat READY."],
  ["INFO", "Anotasi informasi; tidak memblokir Canonical READY."],
  ["*R", "Research continuation: tetap dipantau, Canonical READY tidak dilewati."],
  ["!H", "Hard blocker: perlu perbaikan/integritas sebelum dapat melanjutkan canonical gate."],
  ["!?", "Taxonomy belum tersedia/unknown; UI fail-closed dan tidak melewati READY."],
  ["Root Blocker", "Blocker canonical gate paling awal yang benar-benar mempropagasi ke downstream untuk opportunity yang sama."],
  ["Blocker Chain", "Urutan blocker dari upstream ke downstream; blocker akhir seperti PHASE7_NOT_COMPLETE bisa hanya propagasi."],
  ["General fallback", "Pengiriman Telegram tanpa thread eksplisit. Pada Signal Dev canonical: dilarang."]
];

function blockerText(code) {
  if (!code) return "—";
  return BLOCKER_ID[code] || String(code).replaceAll("_", " ");
}

function rootBlocker(c) {
  return c.bs_dev?.root_blocker || null;
}

function researchMarker(c) {
  return c.bs_dev?.research_marker || "";
}

function blockerClass(c) {
  return c.bs_dev?.blocker_class || rootBlocker(c)?.blocker_class || "UNKNOWN";
}

function blockerPhase(root) {
  if (!root?.phase) return "";
  return root.origin_phase && root.origin_phase !== root.phase
    ? `[${root.phase}←${root.origin_phase}]`
    : `[${root.phase}]`;
}

function phaseBadge(c) {
  return blockerPhase(rootBlocker(c));
}

function blockerChainText(c) {
  const chain = c.bs_dev?.blocker_chain || [];
  return chain
    .filter(item => (item.codes || []).length || item.status)
    .map(item => {
      const codes = (item.codes || []).map(code => `${code} — ${blockerText(code)}`).join(", ");
      return `[${item.phase}] ${item.status || "—"}${codes ? " · " + codes : ""}`;
    });
}

function renderGlossary() {
  const body = $("glossaryBody");
  if (!body) return;
  body.innerHTML = GLOSSARY.map(([term, meaning]) => `
    <div class="glossary-row">
      <dt>${term}</dt>
      <dd>${meaning}</dd>
    </div>
  `).join("");
}

function loadActivePins() {
  try {
    const raw = JSON.parse(localStorage.getItem(ACTIVE_PIN_STORAGE_KEY) || "[]");
    return new Set(Array.isArray(raw) ? raw.map(String) : []);
  } catch (_) {
    return new Set();
  }
}

function saveActivePins(pins) {
  localStorage.setItem(ACTIVE_PIN_STORAGE_KEY, JSON.stringify([...pins]));
}

function toggleActivePin(signalId) {
  const pins = loadActivePins();
  if (pins.has(signalId)) pins.delete(signalId);
  else pins.add(signalId);
  saveActivePins(pins);
  renderActiveRows(state.payload || {});
  renderObservationRows(state.payload || {});
}

function sortPinnedFirst(rows) {
  const pins = loadActivePins();
  return [...rows].sort((a, b) => {
    const aPinned = pins.has(String(a.signal_id || "")) ? 1 : 0;
    const bPinned = pins.has(String(b.signal_id || "")) ? 1 : 0;
    if (aPinned !== bPinned) return bPinned - aPinned;
    return String(b.decision_at || "").localeCompare(String(a.decision_at || ""));
  });
}

function openPositionRows(payload) {
  const rows = Array.isArray(payload.open_positions) ? payload.open_positions : [];
  return sortPinnedFirst(rows);
}

function observationRows(payload) {
  const pins = loadActivePins();
  const monitoring = Array.isArray(payload.observation_monitoring)
    ? payload.observation_monitoring
    : [];
  const history = Array.isArray(payload.signal_history)
    ? payload.signal_history
    : [];
  const byId = new Map();

  monitoring.forEach(row => {
    const id = String(row.signal_id || "");
    if (id) byId.set(id, row);
  });

  history.forEach(row => {
    const id = String(row.signal_id || "");
    if (!id || !pins.has(id) || byId.has(id)) return;
    if (String(row.position_state || "").toUpperCase() === "OPEN") return;
    byId.set(id, row);
  });

  return sortPinnedFirst([...byId.values()]);
}

let autoRefreshTimer = null;
let nextRefreshAt = Date.now() + AUTO_REFRESH_MS;

const $ = (id) => document.getElementById(id);

function fmtPct(v, digits=1) {
  if (v == null) return "—";
  const n = Number(v);
  const sign = n > 0 ? "+" : "";
  return `${sign}${n.toFixed(digits)}%`;
}

function pctClass(v) {
  const n = Number(v ?? 0);
  return n > 0 ? "pos" : n < 0 ? "neg" : "";
}

function fmtNum(v, digits=1) {
  return v == null ? "—" : Number(v).toFixed(digits);
}

function fmtPrice(v) {
  if (v === null || v === undefined || v === "") return "—";
  const n = Number(v);
  if (!Number.isFinite(n)) return "—";
  let text;
  if (Math.abs(n) >= 1000) text = n.toFixed(2);
  else if (Math.abs(n) >= 1) text = n.toFixed(4);
  else if (Math.abs(n) >= 0.01) text = n.toFixed(6);
  else text = n.toFixed(8);
  return text.replace(/0+$/, "").replace(/\.$/, "");
}

function localTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString("id-ID", {
    timeZone: "Asia/Jakarta",
    year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit"
  }) + " WIB";
}

function capturedMarkup(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  const date = d.toLocaleDateString("id-ID", {
    timeZone: "Asia/Jakarta", year: "numeric", month: "2-digit", day: "2-digit"
  });
  const time = d.toLocaleTimeString("id-ID", {
    timeZone: "Asia/Jakarta", hour: "2-digit", minute: "2-digit", second: "2-digit"
  });
  return `<span class="captured-date">${date}</span><span class="captured-time">${time} WIB</span>`;
}

function resilienceBadge(row) {
  const badge = row?.btc_resilience_badge;
  if (!badge?.label) return "";
  const frames = (badge.risk_off_frames || []).map(x => String(x).toUpperCase()).join("/");
  const score = badge.resilience_score == null ? "—" : Number(badge.resilience_score).toFixed(0);
  const tfs = badge.timeframes || {};
  const parts = ["5m","15m","1h"].map(tf => {
    const r = tfs[tf] || {};
    return `${tf.toUpperCase()} BTC ${fmtPct(r.btc_return_pct)} · Coin ${fmtPct(r.coin_return_pct)} · RS ${fmtPct(r.coin_vs_btc_pp)}`;
  });
  const evidenceState = badge.evidence_state || "ACTIVE";
  const age = badge.age_minutes == null ? "" : ` · age ${Number(badge.age_minutes).toFixed(0)}m`;
  const ttl = badge.ttl_minutes == null ? "" : `/${Number(badge.ttl_minutes).toFixed(0)}m TTL`;
  const title = `Kuat saat BTC turun · ${evidenceState}${age}${ttl} · score ${score} · pressure ${frames || "—"} · ${badge.confirmation_state || "—"} · ${parts.join(" | ")}`;
  const recent = evidenceState === "RECENT_PROVEN";
  const suffix = recent ? " · RECENT" : "";
  return `<span class="btc-resilience-badge ${badge.level || "relative"} ${recent ? "recent" : "active"}" title="${title}">${badge.label}${suffix}</span>`;
}

function renderMarketReference(payload) {
  const ref = payload?.market_reference || {};
  const btc = $("btcRefPrice");
  const btcMove = $("btcRefMove");
  const usdt = $("usdtRef");
  const usdtMove = $("usdtRefMove");
  const refTime = $("marketRefTime");
  if (btc) btc.textContent = ref.btc_usdt_price == null ? "—" : `$${Number(ref.btc_usdt_price).toLocaleString("en-US",{maximumFractionDigits:2})}`;
  const btc1h = ref?.btc_context?.btc_ret_1h_pct;
  if (btcMove) btcMove.textContent = btc1h == null ? "1H —" : `1H ${fmtPct(btc1h)}`;
  if (usdt) usdt.textContent = ref.usdt_d_pct == null ? "—" : `${Number(ref.usdt_d_pct).toFixed(4)}%`;
  const u1h = ref.usdt_d_1h_change_pct ?? ref?.usdt_d_context?.usdt_d_frames?.["1h"]?.change_pct;
  if (usdtMove) usdtMove.textContent = u1h == null ? "1H —" : `1H ${fmtPct(u1h)}`;
  if (refTime) refTime.textContent = ref.updated_at ? `ref ${localTime(ref.updated_at)}` : "ref —";
}

function signalTerminalAt(s) {
  if (s.invalid_at) return s.invalid_at;
  if (s.window_completed_at) return s.window_completed_at;
  const highest = Number(s.highest_tp_hit || 0);
  if (s.terminal && highest > 0 && s.first_hit_at) {
    return s.first_hit_at[`TP${highest}`] || s.observed_at || null;
  }
  return s.observed_at || null;
}

function durationText(start, end) {
  if (!start || !end) return "—";
  const a = new Date(start).getTime();
  const b = new Date(end).getTime();
  if (!Number.isFinite(a) || !Number.isFinite(b) || b < a) return "—";
  const totalMin = Math.floor((b - a) / 60000);
  const days = Math.floor(totalMin / 1440);
  const hours = Math.floor((totalMin % 1440) / 60);
  const mins = totalMin % 60;
  if (days) return `${days}h ${hours}j ${String(mins).padStart(2,"0")}m`;
  if (hours) return `${hours}j ${String(mins).padStart(2,"0")}m`;
  return `${mins}m`;
}

function activeDuration(s) {
  if (!s.fill_at) return "—";
  const served = state.payload?.ui?.served_at_utc || s.observed_at;
  const end = s.terminal ? signalTerminalAt(s) : served;
  return durationText(s.fill_at, end);
}


function canonicalLane(s) {
  const lane = String(s?.lane || "").toUpperCase();
  return ["FAST", "MEDIUM", "SWING"].includes(lane) ? lane : "—";
}

function laneClass(s) {
  const lane = canonicalLane(s);
  return lane === "—" ? "unknown" : lane.toLowerCase();
}

function triggerLabel(s) {
  const n = Number(s.trigger_multiplier ?? (1 + Number(s.trigger_count || 0)));
  return "x" + (Number.isFinite(n) && n >= 1 ? Math.floor(n) : 1);
}

function triggerTitle(s) {
  const repeats = Number(s.trigger_repeats ?? s.trigger_count ?? 0);
  if (repeats <= 0) return "x1 · signal awal; belum ada repeat trigger";
  const last = s.last_trigger_at ? localTime(s.last_trigger_at) : "waktu trigger belum tersedia";
  return triggerLabel(s) + " · " + repeats + " repeat trigger · terakhir " + last + " · tidak menambah posisi/modal";
}


function statusClass(status) {
  if (status === "HOT_ROTATION") return "hot";
  if (status === "EARLY_ROTATION") return "early";
  if (status === "DISCOVERY") return "discovery";
  return "low";
}

function statusLabel(status) {
  return String(status || "UNKNOWN").replaceAll("_", " ");
}

function bsDevLabel(c) {
  return statusLabel(c.bs_dev?.bs_dev_state || "PENDING");
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch (_) {
    const el = document.createElement("textarea");
    el.value = text;
    document.body.appendChild(el);
    el.select();
    document.execCommand("copy");
    el.remove();
  }
  showToast("Copied");
}

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => el.classList.remove("show"), 1400);
}

function updateAutoRefreshStatus() {
  const el = $("autoRefreshStatus");
  if (!el) return;
  const remaining = Math.max(0, Math.ceil((nextRefreshAt - Date.now()) / 1000));
  el.textContent = `Auto 30s · next ${remaining}s · Unified BS`;
}

function scheduleAutoRefresh() {
  clearTimeout(autoRefreshTimer);
  nextRefreshAt = Date.now() + AUTO_REFRESH_MS;
  updateAutoRefreshStatus();
  autoRefreshTimer = setTimeout(async () => {
    await loadData(false);
    scheduleAutoRefresh();
  }, AUTO_REFRESH_MS);
}

function detailText(c, rank=null) {
  const lines = [
    "FRESH ROTATION",
    rank ? `Display Rank: #${rank}` : null,
    `Source Rank: #${c.source_rotation_rank ?? c.rotation_rank ?? "-"}`,
    `Scope: ${c.presentation_scope || "UNIFIED_OPPORTUNITY"}`,
    `Coin: ${c.symbol}`,
    `Score: ${fmtNum(c.total_score,1)}`,
    `Status: ${statusLabel(c.status)}`,
    `Rotation: ${c.rotation_state || "-"}`,
    `Flow: ${c.flow_state || "-"}`,
    `Freshness: ${c.freshness_state || "-"}`,
    `Room State: ${c.room_state || "-"}`,
    `BS Dev: ${bsDevLabel(c)}`,
    `Market: ${c.bs_dev?.market_state || "-"}`,
    `Market Reason: ${c.bs_dev?.market_reason || "-"}`,
    `BS Plan: ${c.bs_dev?.bs_plan_state || "-"}`,
    `Nearest Resistance Room (obs): ${c.bs_dev?.room_available_pct == null ? "-" : fmtPct(c.bs_dev.room_available_pct)}`,
    `BS Signal ID: ${c.bs_dev?.signal_id || "-"}`,
    `Root Blocker: ${rootBlocker(c) ? `[${rootBlocker(c).phase}] ${rootBlocker(c).code} — ${blockerText(rootBlocker(c).code)}` : "-"}`,
    `Research: ${researchMarker(c) || "-"} ${c.bs_dev?.research_tracking || "-"}`,
    `Blocker Chain: ${blockerChainText(c).join(" -> ") || "-"}`,
    "",
    `24H: ${fmtPct(c.change_24h_pct)}`,
    `7D: ${fmtPct(c.return_7d_pct)}`,
    `D1 / EMA50: ${fmtPct(c.ema50_d1_distance_pct)}`,
    `RS24 vs BTC: ${fmtPct(c.rs_24h_vs_btc_pct)}`,
    `RS7 vs BTC: ${fmtPct(c.rs_7d_vs_btc_pct)}`,
    `Room: ${fmtPct(c.room_to_30d_high_pct)}`,
    `Vol 1H: ${fmtNum(c.volume_accel_1h,2)}x`,
    `Vol 4H: ${fmtNum(c.volume_accel_4h,2)}x`,
    `Taker Buy: ${fmtPct(Number(c.taker_buy_ratio_1h || 0) * 100)}`,
    `4H: ${c.structure_4h}`,
    `1H: ${c.structure_1h}`,
    "",
    `Reasons: ${(c.reasons || []).join(", ") || "-"}`,
    "",
    "Ranking discovery — BUKAN BUY / READY."
  ];
  return lines.filter(v => v !== null).join("\n");
}

function activeSignalText(s, index=null) {
  const next = s.next_target || {};
  const lines = [
    s.terminal ? "SIGNAL DEV — PINNED TERMINAL" : "SIGNAL DEV ACTIVE",
    index ? `#${index}` : null,
    `Coin: ${s.symbol}`,
    `Lane: ${canonicalLane(s)}`,
    `Status: ${statusLabel(s.ui_status)}`,
    `Lifecycle: ${statusLabel(s.lifecycle_state)}`,
    `Trigger: ${triggerLabel(s)}${s.last_trigger_at ? ` · terakhir ${localTime(s.last_trigger_at)}` : ""}`,
    `Signal ID: ${s.signal_id}`,
    `Decision: ${localTime(s.decision_at)}`,
    `Entry Ref: ${fmtPrice(s.entry_reference)}`,
    `Fill: ${s.fill_price == null ? "-" : fmtPrice(s.fill_price)}`,
    `Durasi sejak entry: ${activeDuration(s)}`,
    `Invalid: ${fmtPrice(s.invalid_below)}`,
    `TP Progress: ${s.highest_tp_hit || 0}/${s.target_count || 0}`,
    `Next TP: ${next.label || "-"} ${next.price == null ? "" : fmtPrice(next.price)}`.trim(),
    `Now / MFE / MAE: ${s.current_move_pct == null ? "-" : fmtPct(s.current_move_pct)} / ${fmtPct(s.mfe_pct || 0)} / ${fmtPct(s.mae_pct || 0)}`,
    `Market: ${s.market_state || "-"}`,
    `Macro: ${s.macro_regime || "-"}`,
    "",
    "DEV / PAPER ONLY"
  ];
  return lines.filter(v => v !== null).join("\n");
}

function activeSignalsText() {
  if (!state.payload) return "";
  const rows = openPositionRows(state.payload);
  const lines = [
    "SIGNAL DEV — ECONOMIC OPEN POSITIONS",
    `Rows: ${rows.length}`,
    ""
  ];
  rows.forEach((s, i) => lines.push(activeSignalText(s, i + 1), ""));
  if (!rows.length) lines.push("Tidak ada economic OPEN position.");
  return lines.join("\n").trim();
}

function top10Text() {
  if (!state.payload) return "";
  const meta = state.payload.metadata || {};
  const rows = state.payload.rotation_candidates || state.payload.candidates || [];
  const lines = [
    "FRESH ROTATION TOP 10",
    `Captured: ${localTime(meta.captured_at_utc)}`,
    ""
  ];
  rows.forEach((c, i) => {
    lines.push(
      `${i+1}. ${c.symbol} | ${fmtNum(c.total_score,1)} | ${statusLabel(c.status)} | BS ${bsDevLabel(c)} | Market ${c.bs_dev?.market_state || "-"} | Flow ${c.flow_state || "-"} | Fresh ${c.freshness_state || "-"} | 24H ${fmtPct(c.change_24h_pct)} | 7D ${fmtPct(c.return_7d_pct)} | EMA50 ${fmtPct(c.ema50_d1_distance_pct)} | RS24/BTC ${fmtPct(c.rs_24h_vs_btc_pct)} | Room ${fmtPct(c.room_to_30d_high_pct)} | Vol1H ${fmtNum(c.volume_accel_1h,2)}x | Taker ${fmtPct(Number(c.taker_buy_ratio_1h||0)*100)}`
    );
  });
  lines.push("", "Ranking discovery — BUKAN BUY / READY.");
  return lines.join("\n");
}



let liveSonarRefreshInFlight = false;

function liveSonarSeenMs(row) {
  const value = row?.last_seen_at;
  if (!value) return 0;
  const parsed = new Date(value).getTime();
  return Number.isFinite(parsed) ? parsed : 0;
}

function liveSonarRankedRows(payload) {
  return [...(payload?.rows || [])]
    .filter(row => Number(row?.sonar_pulse_count || 0) > 0)
    .sort((a, b) => {
      const pulse = Number(b.sonar_pulse_count || 0) - Number(a.sonar_pulse_count || 0);
      if (pulse) return pulse;
      const score = Number(b.attention_score || 0) - Number(a.attention_score || 0);
      if (score) return score;
      return liveSonarSeenMs(b) - liveSonarSeenMs(a);
    })
    .slice(0, 8);
}

function renderLiveSonar(payload) {
  state.liveSonarPayload = payload;
  const target = $("liveSonarRows");
  const status = $("liveSonarStatus");
  if (!target || !status) return;

  const rows = liveSonarRankedRows(payload);
  target.replaceChildren();

  if (!rows.length) {
    const empty = document.createElement("div");
    empty.className = "live-sonar-empty";
    empty.textContent = "Belum ada meaningful Sonar pulse.";
    target.appendChild(empty);
    status.textContent = "Menunggu x1+ · ranking x terbesar → score → terbaru";
    return;
  }

  rows.forEach((row, index) => {
    const item = document.createElement("div");
    item.className = "live-sonar-row";
    item.title = (row.symbol || "—") + " · " + (row.sonar_state || "—")
      + " · score " + (row.attention_score ?? "—")
      + " · " + (row.sonar_pulse_label || "—");

    const rank = document.createElement("span");
    rank.className = "live-sonar-rank";
    rank.textContent = String(index + 1);

    const coin = document.createElement("span");
    coin.className = "live-sonar-coin";
    coin.textContent = row.symbol || "—";

    const pulse = document.createElement("span");
    pulse.className = "trigger-badge repeat live-sonar-pulse";
    pulse.textContent = row.sonar_pulse_label || ("x" + Number(row.sonar_pulse_count || 0));

    const score = document.createElement("span");
    score.className = "live-sonar-score";
    score.textContent = row.attention_score == null ? "—" : String(row.attention_score);

    const sonarState = document.createElement("span");
    sonarState.className = "sonar-state " + String(row.sonar_state || "normal").toLowerCase();
    sonarState.textContent = row.sonar_state || "—";

    item.append(rank, coin, pulse, score, sonarState);
    if (state.selected?.symbol === row.symbol) item.classList.add("selected");
    item.addEventListener("click", () => {
      selectExternalCandidate(row, "SONAR_CURRENT_PULSE");
    });
    target.appendChild(item);
  });

  const totalPulseRows = Number(payload?.pagination?.total || rows.length);
  const sourceTime = payload?.source_evaluated_at ? localTime(payload.source_evaluated_at) : "—";
  status.textContent = rows.length + "/" + totalPulseRows
    + " pulse · x terbesar → score → terbaru · " + sourceTime;
}

async function loadLiveSonarWatch() {
  if (liveSonarRefreshInFlight) return;
  liveSonarRefreshInFlight = true;
  try {
    const response = await fetch(
      "/api/v2/sonar?page=1&page_size=25&state=all&min_score=0&pulse_only=true",
      { cache: "no-store" }
    );
    if (!response.ok) throw new Error("sonar unavailable");
    renderLiveSonar(await response.json());
    if (state.payload) renderHorizonDecisionModel(state.payload);
    if (state.selected?.external && state.selected.source === "SONAR_CURRENT_PULSE") renderSelectedDetail();
  } catch (_) {
    const target = $("liveSonarRows");
    const status = $("liveSonarStatus");
    if (target) {
      target.replaceChildren();
      const empty = document.createElement("div");
      empty.className = "live-sonar-empty";
      empty.textContent = "Sonar Watch sementara tidak tersedia.";
      target.appendChild(empty);
    }
    if (status) status.textContent = "Sonar unavailable · Live Monitor canonical tetap aktif";
  } finally {
    liveSonarRefreshInFlight = false;
  }
}


function renderMeta(payload) {
  const m = payload.metadata || {};
  $("captured").innerHTML = capturedMarkup(m.captured_at_utc);
  $("universe").textContent = m.canonical_crypto_universe ?? "—";
  $("stage1").textContent = m.stage1_selected ?? "—";
  const stage1Pass = m.stage1_pass_rate_pct == null ? "" : ` · ${Number(m.stage1_pass_rate_pct).toFixed(1)}%`;
  $("stage2").textContent = `${m.stage2_selected ?? "—"}${stage1Pass}`;
  const flowPass = m.flow_pass_rate_pct == null ? "" : ` · ${Number(m.flow_pass_rate_pct).toFixed(1)}%`;
  $("flowpool").textContent = `${m.flow_qualified ?? "—"}${flowPass}`;
  $("topn").textContent = m.top_n ?? (payload.candidates || []).length;
  $("activeCount").textContent = payload.ui?.open_position_count ?? (payload.open_positions || []).length;
  $("observationCount").textContent = payload.ui?.observation_active_count ?? (payload.observation_active_signals || payload.active_signals || []).length;
  $("subtitle").textContent = `Unified BS · ${payload.ui?.status || "UNKNOWN"} · Signal Dev / PAPER`;
  $("sourceStatus").textContent = payload.ui?.message || "";
  $("servedAt").textContent = `UI served: ${localTime(payload.ui?.served_at_utc)}`;
  renderMarketReference(payload);
}

function moverWindowData(payload, windowName) {
  const movers = payload?.market_movers || {};
  if (movers.windows?.[windowName]) return movers.windows[windowName];
  if (windowName === "24h" && (Array.isArray(movers.gainers) || Array.isArray(movers.losers))) {
    return {
      window: "24h",
      available_count: movers.eligible_count,
      complete: true,
      fetch_error: null,
      gainers: movers.gainers || [],
      losers: movers.losers || []
    };
  }
  return { window: windowName, available_count: 0, complete: false, fetch_error: null, gainers: [], losers: [] };
}

function moverField(side, kind, windowName) {
  const prefix = side === "gainer" ? "gainer" : "loser";
  if (kind === "rank") return `${prefix}_rank_${windowName}`;
  if (kind === "delta") return `${prefix}_rank_delta_${windowName}`;
  return `${prefix}_state_${windowName}`;
}

function moverRank(row, side, windowName) {
  const value = row?.[moverField(side, "rank", windowName)];
  if (value != null) return value;
  if (windowName === "24h") return row?.[side === "gainer" ? "gainer_rank" : "loser_rank"];
  return null;
}

function moverDelta(row, side, windowName) {
  const value = row?.[moverField(side, "delta", windowName)];
  if (value != null) return Number(value);
  if (windowName === "24h") {
    const legacy = row?.[side === "gainer" ? "gainer_rank_delta" : "loser_rank_delta"];
    return legacy == null ? null : Number(legacy);
  }
  return null;
}

function moverState(row, side, windowName) {
  const value = row?.[moverField(side, "state", windowName)];
  if (value) return value;
  if (windowName === "24h") return row?.[side === "gainer" ? "gainer_state" : "loser_state"];
  return "WINDOW_UNAVAILABLE";
}

function fmtRankDelta(value) {
  if (value == null || Number.isNaN(Number(value))) return "—";
  const number = Number(value);
  return `${number > 0 ? "+" : ""}${number}`;
}

function copyCoinSymbol(symbol) {
  return String(symbol || "").trim().toUpperCase();
}

function renderMoverSide(rows, side, windowName, targetId) {
  const tbody = $(targetId);
  if (!tbody) return;
  tbody.innerHTML = "";
  const visible = (rows || []).slice(0, 10);
  visible.forEach((row) => {
    const tr = document.createElement("tr");
    const delta = moverDelta(row, side, windowName);
    const stateText = moverState(row, side, windowName);
    tr.innerHTML = `
      <td>${moverRank(row, side, windowName) ?? "—"}</td>
      <td class="coin">${row.symbol || "—"}${resilienceBadge(row)}${side === "gainer" ? `<button class="btn mini icon-only mover-copy-one" title="Copy ${copyCoinSymbol(row.symbol)}" aria-label="Copy ${copyCoinSymbol(row.symbol)}">⧉</button>` : ""}</td>
      <td class="${pctClass(row.change_1h_pct)}">${fmtPct(row.change_1h_pct)}</td>
      <td class="${pctClass(row.change_4h_pct)}">${fmtPct(row.change_4h_pct)}</td>
      <td class="${pctClass(row.change_24h_pct)}">${fmtPct(row.change_24h_pct)}</td>
      <td class="${delta == null ? "" : delta > 0 ? "positive" : delta < 0 ? "negative" : ""}">${fmtRankDelta(delta)}</td>
      <td><span class="mover-state">${statusLabel(stateText)}</span></td>
    `;
    tr.title = `${row.window_alignment || "PARTIAL WINDOW DATA"} · observational only`;
    if (state.selected?.symbol === row.symbol) tr.classList.add("selected");
    tr.addEventListener("click", () => {
      selectExternalCandidate(row, side === "gainer" ? "MARKET_GAINER" : "MARKET_LOSER");
    });
    const copyOne = tr.querySelector(".mover-copy-one");
    if (copyOne) {
      copyOne.addEventListener("click", (ev) => {
        ev.stopPropagation();
        copyText(copyCoinSymbol(row.symbol));
      });
    }
    tbody.appendChild(tr);
  });
  if (!visible.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="loading">Window belum tersedia.</td></tr>';
  }
}

function renderMarketMovers(payload) {
  const movers = payload?.market_movers || {};
  const windowName = state.moverWindow || "1h";
  const selected = moverWindowData(payload, windowName);
  renderMoverSide(selected.gainers, "gainer", windowName, "gainerRows");
  renderMoverSide(selected.losers, "loser", windowName, "loserRows");

  const copyAll = $("gainerCopyAll");
  if (copyAll) {
    const topNames = (selected.gainers || [])
      .slice(0, 10)
      .map((row) => copyCoinSymbol(row?.symbol))
      .filter(Boolean);
    copyAll.disabled = topNames.length === 0;
    copyAll.title = `Copy ${topNames.length} nama Top Gainers ${windowName.toUpperCase()}`;
    copyAll.setAttribute(
      "aria-label",
      `Copy ${topNames.length} nama Top Gainers ${windowName.toUpperCase()}`
    );
    copyAll.onclick = (ev) => {
      ev.stopPropagation();
      copyText(topNames.join("\n"));
    };
  }

  document.querySelectorAll("[data-mover-window]").forEach((button) => {
    button.classList.toggle("active", button.dataset.moverWindow === windowName);
  });

  const status = $("moverStatus");
  if (!status) return;
  if (!movers.model) {
    status.textContent = "Market Mover telemetry belum tersedia; tidak memengaruhi pipeline trading.";
    return;
  }
  const shortCoverage = ["1h", "4h"].map((w) => {
    const data = moverWindowData(payload, w);
    return `${w.toUpperCase()} ${data.available_count ?? 0}${data.complete ? " ✓" : ""}`;
  }).join(" · ");
  const selectedError = selected.fetch_error ? ` · ${windowName.toUpperCase()} error: ${selected.fetch_error}` : "";
  status.textContent =
    `${movers.model} · ${shortCoverage} · 24H ${movers.eligible_count ?? "—"} · selected ${windowName.toUpperCase()}${selectedError} · observational only`;
}

function renderRows(payload) {
  const tbody = $("rows");
  tbody.innerHTML = "";
  (payload.rotation_candidates || payload.candidates || []).forEach((c, idx) => {
    const tr = document.createElement("tr");
    if (state.selected?.symbol === c.symbol) tr.classList.add("selected");
    tr.innerHTML = `
      <td>${c.presentation_rank ?? (idx + 1)}</td>
      <td class="coin">${c.symbol}${resilienceBadge(c)}</td>
      <td class="score">${fmtNum(c.total_score, 1)}</td>
      <td><span class="pill ${statusClass(c.status)}">${statusLabel(c.status)}</span></td>
      <td>
        <strong>${bsDevLabel(c)}</strong>
        ${phaseBadge(c) ? `<span class="phase-badge" title="Gate ${PHASE_NAMES[rootBlocker(c)?.phase] || ""}; origin ${rootBlocker(c)?.origin_phase || rootBlocker(c)?.phase || ""}">${phaseBadge(c)}</span>` : ""}
        ${researchMarker(c) ? `<span class="research-marker class-${blockerClass(c).toLowerCase()}" title="${blockerClass(c)}; Canonical READY tidak dilewati">${researchMarker(c)}</span>` : ""}
      </td>
      <td><strong>${c.bs_dev?.market_state || "—"}</strong></td>
      <td>${c.flow_state || "—"}</td>
      <td>${c.freshness_state || "—"}</td>
      <td class="${pctClass(c.change_24h_pct)}">${fmtPct(c.change_24h_pct)}</td>
      <td class="${pctClass(c.return_7d_pct)}">${fmtPct(c.return_7d_pct)}</td>
      <td class="${pctClass(c.ema50_d1_distance_pct)}">${fmtPct(c.ema50_d1_distance_pct)}</td>
      <td class="${pctClass(c.rs_24h_vs_btc_pct)}">${fmtPct(c.rs_24h_vs_btc_pct)}</td>
      <td class="${pctClass(c.rs_7d_vs_btc_pct)}">${fmtPct(c.rs_7d_vs_btc_pct)}</td>
      <td>${fmtPct(c.room_to_30d_high_pct)}</td>
      <td>${fmtNum(c.volume_accel_1h, 2)}x</td>
      <td>${fmtPct(Number(c.taker_buy_ratio_1h || 0) * 100)}</td>
      <td>${c.structure_4h || "—"}</td>
      <td>${c.structure_1h || "—"}</td>
      <td class="copy-cell">
        <button class="btn mini coin-copy">Coin</button>
        <button class="btn mini detail-copy">Detail</button>
      </td>
    `;
    const rank = c.presentation_rank ?? (idx + 1);
    tr.addEventListener("click", () => selectCandidate(c, rank));
    tr.querySelector(".coin-copy").addEventListener("click", (ev) => {
      ev.stopPropagation();
      copyText(c.symbol);
    });
    tr.querySelector(".detail-copy").addEventListener("click", (ev) => {
      ev.stopPropagation();
      copyText(detailText(c, rank));
    });
    tbody.appendChild(tr);
  });

  if (!(payload.rotation_candidates || payload.candidates || []).length) {
    tbody.innerHTML = '<tr><td colspan="19" class="loading">Belum ada kandidat.</td></tr>';
  }
}

function renderActiveRows(payload) {
  const tbody = $("activeRows");
  tbody.innerHTML = "";
  const rows = openPositionRows(payload);
  const pins = loadActivePins();

  rows.forEach((s, idx) => {
    const signalId = String(s.signal_id || "");
    const isPinned = pins.has(signalId);
    const isTerminal = Boolean(s.terminal);
    const isInvalid = String(s.lifecycle_state || "").toUpperCase() === "INVALID";
    const next = s.next_target || {};
    const tr = document.createElement("tr");
    if (isPinned) tr.classList.add("user-pinned");
    if (isTerminal) tr.classList.add("terminal-row");
    if (isPinned && isInvalid) tr.classList.add("terminal-invalid");

    let statusClassName = "hot";
    if (s.ui_status === "SIGNAL_READY") statusClassName = "early";
    else if (isInvalid) statusClassName = "invalid";
    else if (isTerminal) statusClassName = "low";

    tr.innerHTML = `
      <td>${idx + 1}</td>
      <td class="pin-cell">
        <button
          class="btn mini pin-toggle ${isPinned ? "pinned" : ""}"
          title="${isPinned ? "Lepas pin posisi saya" : "Pin coin yang saya entry"}"
          aria-label="${isPinned ? "Unpin" : "Pin"} ${s.symbol}"
        >${isPinned ? "📌" : "📍"}</button>
      </td>
      <td class="coin">${isPinned ? "📌 " : ""}${s.symbol}</td>
      <td><span class="lane-badge ${laneClass(s)}">${canonicalLane(s)}</span></td>
      <td><span class="pill ${statusClassName}">${statusLabel(s.ui_status)}</span></td>
      <td><strong>${statusLabel(s.lifecycle_state)}</strong></td>
      <td>
        <span
          class="trigger-badge ${Number(s.trigger_repeats ?? s.trigger_count ?? 0) > 0 ? "repeat" : "initial"}"
          title="${triggerTitle(s)}"
        >${triggerLabel(s)}</span>
        ${s.last_trigger_at ? `<small class="trigger-time">${localTime(s.last_trigger_at)}</small>` : ""}
      </td>
      <td class="mono">${s.public_signal_id || "Belum ditetapkan"}</td>
      <td>${localTime(s.decision_at)}</td>
      <td>${fmtPrice(s.entry_reference)}</td>
      <td>${s.fill_price == null ? "—" : fmtPrice(s.fill_price)}</td>
      <td><strong>${activeDuration(s)}</strong></td>
      <td>${fmtPrice(s.invalid_below)}</td>
      <td>${s.highest_tp_hit || 0}/${s.target_count || 0}</td>
      <td>${next.label || "—"} ${next.price == null ? "" : fmtPrice(next.price)}</td>
      <td>
        <span class="${pctClass(s.current_move_pct)}">${s.current_move_pct == null ? "—" : fmtPct(s.current_move_pct)}</span>
        / ${fmtPct(s.mfe_pct || 0)} / ${fmtPct(s.mae_pct || 0)}
      </td>
      <td class="copy-cell"><button class="btn mini active-copy icon-only" title="Copy signal" aria-label="Copy signal">📋</button></td>
    `;

    if (state.selected?.symbol === s.symbol) tr.classList.add("selected");
    tr.addEventListener("click", () => {
      selectExternalCandidate(s, "OPEN_PAPER_POSITION");
    });
    tr.querySelector(".pin-toggle").addEventListener("click", (ev) => {
      ev.stopPropagation();
      toggleActivePin(signalId);
    });
    tr.querySelector(".active-copy").addEventListener("click", (ev) => {
      ev.stopPropagation();
      copyText(activeSignalText(s, idx + 1));
    });
    tbody.appendChild(tr);
  });

  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="17" class="loading">Tidak ada economic OPEN position.</td></tr>';
  }
}

function observationReason(s) {
  return s.pre_tp1_failure_exit_reason
    || s.duplicate_owner_reconciliation_reason
    || (s.position_state === "CLOSED_TP1" ? "FULL_TP1_V1" : "—");
}

function renderObservationRows(payload) {
  const tbody = $("observationRows");
  if (!tbody) return;
  tbody.innerHTML = "";
  const rows = observationRows(payload);
  const pins = loadActivePins();

  rows.forEach((s, idx) => {
    const signalId = String(s.signal_id || "");
    const isPinned = pins.has(signalId);
    const tr = document.createElement("tr");
    if (isPinned) tr.classList.add("user-pinned");
    tr.innerHTML = `
      <td>${idx + 1}</td>
      <td class="pin-cell">
        <button class="btn mini observation-pin ${isPinned ? "pinned" : ""}" title="${isPinned ? "Lepas pin" : "Pin observasi"}">${isPinned ? "📌" : "📍"}</button>
      </td>
      <td class="coin">${s.symbol}</td>
      <td><span class="lane-badge ${laneClass(s)}">${canonicalLane(s)}</span></td>
      <td><strong>${statusLabel(s.position_state || "—")}</strong></td>
      <td>${statusLabel(s.lifecycle_state)}</td>
      <td>${localTime(s.position_closed_at)}</td>
      <td>${observationReason(s)}</td>
      <td class="${pctClass(s.current_move_pct)}">${s.current_move_pct == null ? "—" : fmtPct(s.current_move_pct)}</td>
      <td>${fmtPct(s.mfe_pct || 0)} / ${fmtPct(s.mae_pct || 0)}</td>
    `;
    tr.querySelector(".observation-pin").addEventListener("click", (ev) => {
      ev.stopPropagation();
      toggleActivePin(signalId);
    });
    tbody.appendChild(tr);
  });

  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="10" class="loading">Tidak ada observation-active signal di luar economic OPEN position.</td></tr>';
  }
}

function selectCandidate(c, rank, source="ROTATION") {
  state.selected = { ...c, rank, source, external: false };
  renderRows(state.payload || {});
  renderMarketMovers(state.payload || {});
  renderHorizonDecisionModel(state.payload || {});
  renderActiveRows(state.payload || {});
  if (state.liveSonarPayload) renderLiveSonar(state.liveSonarPayload);
  const reasons = (c.reasons || []).map(x => `<span class="reason">${x}</span>`).join("");
  $("detail").className = "detail";
  $("detail").innerHTML = `
    <div class="detail-grid">
      <div><span>Coin</span><strong>${c.symbol}</strong></div>
      <div><span>Selected From</span><strong>${selectionSourceLabel(source)}</strong></div>
      <div><span>Display / Source Rank</span><strong>#${rank} / #${c.source_rotation_rank ?? c.rotation_rank ?? "—"} · ${fmtNum(c.total_score,1)}</strong></div>
      <div><span>Scope</span><strong>${statusLabel(c.presentation_scope || "UNIFIED_OPPORTUNITY")}</strong></div>
      <div><span>Status</span><strong>${statusLabel(c.status)}</strong></div>
      <div><span>BS Dev</span><strong>${bsDevLabel(c)}</strong></div>
      <div><span>BS Plan</span><strong>${c.bs_dev?.bs_plan_state || "—"}</strong></div>
      <div><span>Signal Dev ID</span><strong>${c.bs_dev?.signal_id || "—"}</strong></div>
      <div><span>Macro Regime</span><strong>${c.bs_dev?.macro_regime || "—"}</strong></div>

      <div><span>Rotation</span><strong>${c.rotation_state || "—"}</strong></div>
      <div><span>Flow</span><strong>${c.flow_state || "—"} (${c.flow_admission_count ?? "—"}/4)</strong></div>
      <div><span>Freshness</span><strong>${c.freshness_state || "—"}</strong></div>
      <div><span>Room</span><strong>${fmtPct(c.room_to_30d_high_pct)} · ${c.room_state || "—"}</strong></div>
      <div><span>24H / 7D</span><strong>${fmtPct(c.change_24h_pct)} / ${fmtPct(c.return_7d_pct)}</strong></div>
      <div><span>D1 / EMA50</span><strong>${fmtPct(c.ema50_d1_distance_pct)}</strong></div>
      <div><span>RS24 / RS7 BTC</span><strong>${fmtPct(c.rs_24h_vs_btc_pct)} / ${fmtPct(c.rs_7d_vs_btc_pct)}</strong></div>
      <div><span>BTC Downside Resilience</span><strong>${resilienceBadge(c) || "—"}</strong></div>

      <div><span>Market</span><strong>${c.bs_dev?.market_state || "—"} · ${c.bs_dev?.market_reason || "—"}</strong></div>
      <div><span>Nearest R Room (obs)</span><strong>${c.bs_dev?.room_available_pct == null ? "—" : fmtPct(c.bs_dev.room_available_pct)}</strong></div>
      <div><span>Vol 1H / Taker</span><strong>${fmtNum(c.volume_accel_1h,2)}x / ${fmtPct(Number(c.taker_buy_ratio_1h||0)*100)}</strong></div>
      <div><span>4H</span><strong>${c.structure_4h}</strong></div>
      <div><span>1H</span><strong>${c.structure_1h}</strong></div>
      <div><span>Structure Score</span><strong>${fmtNum(c.score_structure,1)}</strong></div>
      <div><span>Flow Score</span><strong>${fmtNum(c.score_flow,1)}</strong></div>
    </div>

    <div class="blocker-explainer">
      <div class="blocker-root">
        <span class="blocker-kicker">Akar blocker terdekat</span>
        <strong>${
          rootBlocker(c)
            ? `${blockerPhase(rootBlocker(c))} ${blockerText(rootBlocker(c).code)}`
            : "Tidak ada blocker canonical yang terdeteksi"
        }</strong>
        <code>${rootBlocker(c)?.code || "—"}</code>
        ${rootBlocker(c) ? `<span class="blocker-class class-${blockerClass(c).toLowerCase()}">${blockerClass(c)}</span>` : ""}
        ${researchMarker(c) ? `<span class="research-marker large class-${blockerClass(c).toLowerCase()}">${researchMarker(c)} ${blockerClass(c)}</span>` : ""}
      </div>
      <div class="blocker-chain">
        ${(c.bs_dev?.blocker_chain || []).map(item => {
          const codes = (item.codes || []);
          const meaningful = codes.length || item.status;
          if (!meaningful) return "";
          return `
            <div class="blocker-step ${codes.length ? "blocked" : ""}">
              <span class="phase-badge">[${item.phase}]</span>
              <span class="blocker-step-name">${PHASE_NAMES[item.phase] || item.label || item.phase}</span>
              <span class="blocker-step-status">${item.status || "—"}</span>
              ${codes.map(code => `<span class="blocker-code" title="${blockerText(code)}">${code}</span>`).join("")}
            </div>
          `;
        }).join("") || '<span class="muted">Evidence blocker belum tersedia.</span>'}
      </div>
      <p class="research-note">
        ${blockerClass(c) === "RESEARCH"
          ? "*R = research continuation; tetap dipantau/requalifikasi, Canonical READY tidak dilewati."
          : blockerClass(c) === "HARD"
            ? "!H = hard blocker; perlu perbaikan/integritas. Tetap tidak ada bypass ke Canonical READY."
            : blockerClass(c) === "UNKNOWN"
              ? "!? = taxonomy belum tersedia; UI fail-closed dan tidak melewati Canonical READY."
              : "INFO / Canonical READY: tidak ada blocker research yang aktif."}
      </p>
    </div>

    <div class="reasons">${reasons || '<span class="muted">No reasons</span>'}</div>
    <div class="reasons" style="margin-top:10px">
      ${(c.bs_dev?.failures || []).map(x => `<span class="reason">BS akhir: ${x}</span>`).join("") || '<span class="muted">BS blockers: none / pending</span>'}
    </div>
  `;
  $("copyDetailBtn").disabled = false;
  $("clearDetailBtn").disabled = false;
}

async function loadData(show=false) {
  void loadLiveSonarWatch();
  try {
    const response = await fetch("/api/latest", { cache: "no-store" });
    if (!response.ok) throw new Error(await response.text());
    const payload = await response.json();

    state.payload = payload;

    if (state.selected && !state.selected.external) {
      const visible = state.payload.rotation_candidates || state.payload.candidates || [];
      const replacement = visible.find(c => c.symbol === state.selected.symbol);
      if (replacement) {
        state.selected = {
          ...replacement,
          rank: replacement.presentation_rank ?? (visible.indexOf(replacement) + 1),
          source: state.selected.source || "ROTATION",
          external: false
        };
      } else {
        state.selected = null;
      }
    }

    renderMeta(state.payload);
    renderMarketMovers(state.payload);
    renderHorizonDecisionModel(state.payload);
    renderRows(state.payload);
    renderActiveRows(state.payload);
    renderObservationRows(state.payload);
    renderSelectedDetail();
    if (show) showToast("Data refreshed");
  } catch (err) {
    state.payload = null;
    state.selected = null;
    renderMeta({});
    renderMarketMovers({});
    renderHorizonDecisionModel({});
    renderRows({});
    renderActiveRows({});
    renderObservationRows({});
    $("detail").textContent = "Data tidak tersedia.";
    $("copyDetailBtn").disabled = true;
    $("clearDetailBtn").disabled = true;
    $("sourceStatus").textContent = "Data canonical tidak tersedia. Tunggu pembaruan; tidak memakai data lama.";
    $("subtitle").textContent = "API unavailable";
  }
}


function horizonNum(value, fallback=0) {
  const number = Number(value);
  return Number.isFinite(number) ? number : fallback;
}

function horizonClamp(value, minValue, maxValue) {
  return Math.min(maxValue, Math.max(minValue, value));
}

function currentSonarForSymbol(symbol) {
  return (state.liveSonarPayload?.rows || []).find(row => row.symbol === symbol) || null;
}

function horizonTriggerHint(c) {
  const reasons = new Set(c?.reasons || []);
  const structure = String(c?.structure_1h || "").toUpperCase();
  if (reasons.has("1H_BOS") || (structure.includes("BOS") && !structure.includes("NEAR"))) {
    return "ACTIVE · 1H BOS";
  }
  if (reasons.has("1H_NEAR_BOS") || structure.includes("NEAR_BOS")) {
    return "NEAR · 1H BOS";
  }
  const blocker = rootBlocker(c);
  if (blocker?.code) return blockerText(blocker.code);
  return "—";
}

function horizonPotential(c) {
  const room = horizonNum(c?.room_to_30d_high_pct, NaN);
  if (!Number.isFinite(room)) return { label: "—", className: "horizon-no-evidence" };
  const band = room >= 20 ? "HIGH ROOM" : room >= 10 ? "MEDIUM ROOM" : "LIMITED ROOM";
  return { label: `${band} · ${fmtPct(room)}`, className: "" };
}

function horizonExpectedStart(c, horizon) {
  const hasH1 = Number.isFinite(Number(c?.change_1h_pct));
  const hasH4 = Number.isFinite(Number(c?.change_4h_pct));
  const h1 = horizonNum(c?.change_1h_pct);
  const h4 = horizonNum(c?.change_4h_pct);
  const vol1 = horizonNum(c?.volume_accel_1h, 1);
  const taker = horizonNum(c?.taker_buy_ratio_1h, 0.5);
  const sonarState = String(currentSonarForSymbol(c?.symbol)?.sonar_state || "").toUpperCase();
  const flow = String(c?.flow_state || "").toUpperCase();
  const freshness = String(c?.freshness_state || "").toUpperCase();
  const room = horizonNum(c?.room_to_30d_high_pct);

  if (horizon === "FAST") {
    if (!hasH1) return { label: "15–60m · EVIDENCE GAP", velocity: "LOW" };
    if (h1 >= 0.5 && vol1 >= 2 && taker >= 0.5) return { label: "15–30m · ACTIVE", velocity: "HIGH" };
    if ((h1 >= 0 && vol1 >= 1.5) || ["IGNITION", "ARMED", "BUILDING"].includes(sonarState)) {
      return { label: "30–60m · BUILDING", velocity: "MEDIUM" };
    }
    return { label: ">60m · WAIT", velocity: "LOW" };
  }

  if (horizon === "MEDIUM") {
    if (!hasH4) return { label: "2–8h · EVIDENCE GAP", velocity: "LOW" };
    if (h4 >= 0.5 && flow === "STRONG") return { label: "2–4h · ACTIVE", velocity: "MEDIUM" };
    if (h4 >= 0 || flow === "BUILDING" || flow === "STRONG") return { label: "4–8h · BUILDING", velocity: "MEDIUM" };
    return { label: ">8h · WAIT", velocity: "LOW" };
  }

  const healthy = ["FRESH", "DEVELOPING"].includes(freshness) && room >= 10;
  return { label: healthy ? "8–24h · HEALTHY" : "8–24h · REVIEW", velocity: healthy ? "SLOW" : "LOW" };
}

function horizonProjectionScore(c, horizon) {
  const base = horizonNum(c?.total_score);
  const structure = horizonNum(c?.score_structure);
  const flowScore = horizonNum(c?.score_flow);
  const freshnessScore = horizonNum(c?.score_freshness);
  const rsScore = horizonNum(c?.score_relative_strength);
  const roomScore = horizonNum(c?.score_room);
  const hasH1 = Number.isFinite(Number(c?.change_1h_pct));
  const hasH4 = Number.isFinite(Number(c?.change_4h_pct));
  const h1 = horizonNum(c?.change_1h_pct);
  const h4 = horizonNum(c?.change_4h_pct);
  const h24 = horizonNum(c?.change_24h_pct);
  const vol1 = horizonNum(c?.volume_accel_1h, 1);
  const vol4 = horizonNum(c?.volume_accel_4h, 1);
  const taker = horizonNum(c?.taker_buy_ratio_1h, 0.5);
  const flow = String(c?.flow_state || "").toUpperCase();
  const sonar = currentSonarForSymbol(c?.symbol);
  const sonarBoost = horizonClamp(horizonNum(sonar?.attention_score) / 20, 0, 5);

  if (horizon === "FAST") {
    const missingImpulsePenalty = hasH1 ? 0 : 8;
    const negativeImpulsePenalty = Math.max(-h1, 0) * 6;
    const antiChase = Math.max(h1 - 5, 0) * 2 + Math.max(h24 - 20, 0) * 0.5;
    return base * 0.35
      + flowScore * 1.2
      + freshnessScore * 0.8
      + rsScore * 0.5
      + structure * 0.4
      + horizonClamp(h1, -4, 4) * 4
      + horizonClamp((vol1 - 1) * 3, -3, 12)
      + horizonClamp((taker - 0.5) * 20, -4, 4)
      + sonarBoost
      - missingImpulsePenalty
      - negativeImpulsePenalty
      - antiChase;
  }

  if (horizon === "MEDIUM") {
    const missingContinuationPenalty = hasH4 ? 0 : 10;
    const negativeContinuationPenalty = Math.max(-h4, 0) * 2;
    const persistentFlowBoost = flow === "STRONG" ? 4 : flow === "BUILDING" ? 1 : 0;
    return base * 0.35
      + structure
      + flowScore * 0.8
      + rsScore * 0.7
      + roomScore * 0.3
      + freshnessScore * 0.3
      + horizonClamp(h4, -8, 8) * 2
      + horizonClamp((vol4 - 1) * 1.5, -3, 6)
      + persistentFlowBoost
      - missingContinuationPenalty
      - negativeContinuationPenalty;
  }

  const extensionPenalty = Math.max(h24 - 15, 0) * 0.8 + Math.max(h1 - 5, 0) * 1.5;
  const deteriorationPenalty = Math.max(-h4, 0) * 0.8;
  return base * 0.4
    + structure
    + rsScore * 0.7
    + roomScore * 0.6
    + freshnessScore * 0.7
    + flowScore * 0.3
    - extensionPenalty
    - deteriorationPenalty;
}

function horizonProjectionMeta(horizon) {
  if (horizon === "FAST") {
    return { role: "FAST_CASHFLOW", capture: "2–12h", source: "HORIZON_FAST", target: "fastHorizonRows" };
  }
  if (horizon === "MEDIUM") {
    return { role: "CONTINUATION_CARRY", capture: "1–2d", source: "HORIZON_MEDIUM", target: "mediumHorizonRows" };
  }
  return { role: "FRESH_EXPANSION", capture: "8–24h review", source: "HORIZON_HOLD", target: "holdHorizonRows" };
}

function renderHorizonRows(payload, horizon) {
  const meta = horizonProjectionMeta(horizon);
  const tbody = $(meta.target);
  if (!tbody) return;

  const rows = [...(payload?.rotation_candidates || payload?.candidates || [])]
    .map(c => ({ c, score: horizonProjectionScore(c, horizon) }))
    .sort((a, b) => b.score - a.score)
    .slice(0, 5);

  tbody.replaceChildren();
  rows.forEach(({ c, score }, index) => {
    const start = horizonExpectedStart(c, horizon);
    const potential = horizonPotential(c);
    const sonar = currentSonarForSymbol(c.symbol);
    const tr = document.createElement("tr");
    if (state.selected?.symbol === c.symbol) tr.classList.add("selected");
    tr.innerHTML = `
      <td>${index + 1}</td>
      <td class="coin">${c.symbol}</td>
      <td>${meta.role}</td>
      <td>${statusLabel(c.status)}<span class="horizon-score">${bsDevLabel(c)}</span></td>
      <td><strong>${start.label}</strong></td>
      <td class="${potential.className}">${potential.label}</td>
      <td>${meta.capture}</td>
      <td>${horizonTriggerHint(c)}</td>
      <td>24H ${fmtPct(c.rs_24h_vs_btc_pct)}<span class="horizon-score">7D ${fmtPct(c.rs_7d_vs_btc_pct)}</span></td>
      <td>${c.flow_state || "—"} · ${fmtPct(horizonNum(c.taker_buy_ratio_1h) * 100)}<span class="horizon-score">Sonar ${sonar?.sonar_state || "—"} ${sonar?.attention_score ?? ""}</span></td>
      <td><span class="horizon-velocity ${String(start.velocity).toLowerCase()}">${start.velocity}</span><span class="horizon-score">${c.freshness_state || "—"}</span></td>
    `;
    tr.title = "UI decision projection only · Canonical READY authority unchanged";
    tr.addEventListener("click", () => {
      selectCandidate(c, c.presentation_rank ?? c.rotation_rank ?? (index + 1), meta.source);
    });
    tbody.appendChild(tr);
  });

  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="11" class="loading">Belum ada evidence candidate untuk horizon ini.</td></tr>';
  }
}

function renderHorizonDecisionModel(payload) {
  renderHorizonRows(payload, "FAST");
  renderHorizonRows(payload, "MEDIUM");
  renderHorizonRows(payload, "HOLD");
  const status = $("horizonModelStatus");
  if (status) status.textContent = "UI_DECISION_PROJECTION_V1 · relative ranking · no READY mutation";
}


function selectionSourceLabel(source) {
  const labels = {
    ROTATION: "Rotation Candidates",
    MARKET_GAINER: "Top Gainers",
    MARKET_LOSER: "Top Losers",
    SONAR_CURRENT_PULSE: "Sonar Current Pulse",
    OPEN_PAPER_POSITION: "Open PAPER Positions",
    HORIZON_FAST: "FAST · Next 15–60m",
    HORIZON_MEDIUM: "MEDIUM · Next 2–8h",
    HORIZON_HOLD: "HOLD / Fresh Today · 8–24h"
  };
  return labels[source] || statusLabel(source || "LIVE");
}

function rotationCandidateForSymbol(symbol) {
  const rows = state.payload?.rotation_candidates || state.payload?.candidates || [];
  return rows.find(row => row.symbol === symbol) || null;
}

function currentExternalRow(selection) {
  if (!selection?.symbol) return null;
  if (selection.source === "OPEN_PAPER_POSITION") {
    return openPositionRows(state.payload || {}).find(row => row.symbol === selection.symbol) || null;
  }
  if (selection.source === "SONAR_CURRENT_PULSE") {
    return (state.liveSonarPayload?.rows || []).find(row => row.symbol === selection.symbol) || null;
  }
  if (selection.source === "MARKET_GAINER" || selection.source === "MARKET_LOSER") {
    const side = selection.source === "MARKET_LOSER" ? "losers" : "gainers";
    const data = moverWindowData(state.payload || {}, state.moverWindow || "1h");
    return (data?.[side] || []).find(row => row.symbol === selection.symbol) || null;
  }
  return null;
}

function externalDetailText(row, source) {
  const lines = [
    "LIVE CANDIDATE SELECTION",
    `Coin: ${row?.symbol || state.selected?.symbol || "-"}`,
    `Selected From: ${selectionSourceLabel(source)}`,
    "Current BS Candidate: NOT IN CURRENT ROTATION BOARD",
    "",
    "Selection shell only — tidak membuat Entry / SL / TP / READY baru."
  ];
  if (source === "MARKET_GAINER" || source === "MARKET_LOSER") {
    lines.splice(3, 0, `1H / 4H / 24H: ${fmtPct(row?.change_1h_pct)} / ${fmtPct(row?.change_4h_pct)} / ${fmtPct(row?.change_24h_pct)}`);
  } else if (source === "SONAR_CURRENT_PULSE") {
    lines.splice(3, 0, `Sonar: ${row?.sonar_state || "-"} · Score ${row?.attention_score ?? "-"} · ${row?.sonar_pulse_label || "-"}`);
  } else if (source === "OPEN_PAPER_POSITION") {
    lines.splice(3, 0, `Lane / Lifecycle: ${canonicalLane(row)} / ${statusLabel(row?.lifecycle_state)}`);
    lines.splice(4, 0, `Entry / Invalid: ${fmtPrice(row?.entry_reference)} / ${fmtPrice(row?.invalid_below)}`);
  }
  return lines.join("\n");
}

function renderExternalCandidate(row, source) {
  const symbol = row?.symbol || state.selected?.symbol || "—";
  let sourceFields = "";
  if (source === "MARKET_GAINER" || source === "MARKET_LOSER") {
    const side = source === "MARKET_LOSER" ? "loser" : "gainer";
    sourceFields = `
      <div><span>1H / 4H / 24H</span><strong>${fmtPct(row?.change_1h_pct)} / ${fmtPct(row?.change_4h_pct)} / ${fmtPct(row?.change_24h_pct)}</strong></div>
      <div><span>Mover State</span><strong>${row ? statusLabel(moverState(row, side, state.moverWindow || "1h")) : "NO LONGER CURRENT"}</strong></div>
    `;
  } else if (source === "SONAR_CURRENT_PULSE") {
    sourceFields = `
      <div><span>Sonar State</span><strong>${row?.sonar_state || "NO LONGER CURRENT"}</strong></div>
      <div><span>Score / Pulse</span><strong>${row ? `${row.attention_score ?? "—"} / ${row.sonar_pulse_label || "—"}` : "—"}</strong></div>
    `;
  } else if (source === "OPEN_PAPER_POSITION") {
    sourceFields = `
      <div><span>Lane / Lifecycle</span><strong>${row ? `${canonicalLane(row)} / ${statusLabel(row.lifecycle_state)}` : "NO LONGER OPEN"}</strong></div>
      <div><span>Entry / Invalid</span><strong>${fmtPrice(row?.entry_reference)} / ${fmtPrice(row?.invalid_below)}</strong></div>
    `;
  }
  $("detail").className = "detail";
  $("detail").innerHTML = `
    <div class="detail-grid">
      <div><span>Coin</span><strong>${symbol}</strong></div>
      <div><span>Selected From</span><strong>${selectionSourceLabel(source)}</strong></div>
      <div><span>Current Source State</span><strong>${row ? "CURRENT" : "NO LONGER IN CURRENT SNAPSHOT"}</strong></div>
      <div><span>Current BS Candidate</span><strong>NOT IN CURRENT ROTATION BOARD</strong></div>
      ${sourceFields}
    </div>
    <div class="reasons">
      <span class="reason">Selection shell only — tidak membuat Entry / SL / TP / READY baru.</span>
    </div>
  `;
  $("copyDetailBtn").disabled = false;
  $("clearDetailBtn").disabled = false;
}

function selectExternalCandidate(row, source) {
  if (!row?.symbol) return;
  const candidate = rotationCandidateForSymbol(row.symbol);
  if (candidate) {
    const rows = state.payload?.rotation_candidates || state.payload?.candidates || [];
    const rank = candidate.presentation_rank ?? (rows.indexOf(candidate) + 1);
    selectCandidate(candidate, rank, source);
    return;
  }
  state.selected = { symbol: row.symbol, source, external: true, row: { ...row } };
  renderRows(state.payload || {});
  renderMarketMovers(state.payload || {});
  renderHorizonDecisionModel(state.payload || {});
  renderActiveRows(state.payload || {});
  if (state.liveSonarPayload) renderLiveSonar(state.liveSonarPayload);
  renderExternalCandidate(row, source);
}

function renderSelectedDetail() {
  if (!state.selected) {
    $("detail").className = "detail-empty";
    $("detail").textContent = "Belum ada coin dipilih.";
    $("copyDetailBtn").disabled = true;
    $("clearDetailBtn").disabled = true;
    return;
  }
  if (state.selected.external) {
    renderExternalCandidate(currentExternalRow(state.selected) || state.selected.row, state.selected.source);
    return;
  }
  selectCandidate(state.selected, state.selected.rank, state.selected.source || "ROTATION");
}

function clearCandidateSelection() {
  state.selected = null;
  renderRows(state.payload || {});
  renderMarketMovers(state.payload || {});
  renderHorizonDecisionModel(state.payload || {});
  renderActiveRows(state.payload || {});
  if (state.liveSonarPayload) renderLiveSonar(state.liveSonarPayload);
  renderSelectedDetail();
}

renderGlossary();
$("glossaryBtn")?.addEventListener("click", () => $("glossaryDialog")?.showModal());
$("glossaryCloseBtn")?.addEventListener("click", () => $("glossaryDialog")?.close());
$("glossaryDialog")?.addEventListener("click", (ev) => {
  if (ev.target === $("glossaryDialog")) $("glossaryDialog").close();
});

document.querySelectorAll("[data-mover-window]").forEach((button) => {
  button.addEventListener("click", () => {
    state.moverWindow = button.dataset.moverWindow || "1h";
    renderMarketMovers(state.payload || {});
    if (state.selected?.external && (state.selected.source === "MARKET_GAINER" || state.selected.source === "MARKET_LOSER")) renderSelectedDetail();
  });
});

$("refreshBtn").addEventListener("click", async () => {
  await loadData(true);
  scheduleAutoRefresh();
});
$("copyTopBtn").addEventListener("click", () => copyText(top10Text()));
$("copyActiveBtn").addEventListener("click", () => copyText(activeSignalsText()));
$("clearDetailBtn").addEventListener("click", clearCandidateSelection);
$("copyDetailBtn").addEventListener("click", () => {
  if (!state.selected) return;
  if (state.selected.external) {
    copyText(externalDetailText(currentExternalRow(state.selected) || state.selected.row, state.selected.source));
    return;
  }
  copyText(detailText(state.selected, state.selected.rank));
});

loadData().finally(scheduleAutoRefresh);
updateAutoRefreshStatus();
setInterval(updateAutoRefreshStatus, 1000);
