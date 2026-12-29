const state = { payload: null, macroWebEvidence: null, selected: null, selectionVersion: 0, moverWindow: "1h", decisionMode: "ALL", decisionLane: "ALL", decisionAction: "ALL", quickLenses: new Set(), blockerAlerts: new Map(), detailSonar: new Map(), detailRequestSeq: 0, recentSonarPayload: null, liveMarketMoverPayload: null, customSignalPayload: null, customSignalLatestKey: null, focusedPositionPayload: null, focusedDetailTarget: null, focusedDetailPayload: null, focusedEditTarget: null, focusedEditInitial: null, focusedStopTarget: null, deepDetailCache: new Map(), deepDetailRequestSeq: 0, deepDetailAbort: null };
const AUTO_REFRESH_MS = 30000;
const MARKET_MOVER_REFRESH_MS = 3000;
const MARKET_MOVER_ERROR_REFRESH_MS = 10000;
const LIVE_ROOT_RECOVERY_REFRESH_MS = 5000;
const CUSTOM_SIGNAL_REFRESH_MS = 10000;
const FOCUSED_POSITION_REFRESH_MS = 30000;
const DEEP_DETAIL_ACTIONS = new Set(["detection", "structure", "targets"]);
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

const GLOSSARY_SECTORS = [
  {
    key: "MARKET_CONTEXT",
    order: "01",
    label: "Market & Macro",
    description: "Konteks pasar dan Weekly Macro. Context-only; tidak membuat entry, READY, atau order.",
    terms: [
      ["Market", "Market context yang menyertai opportunity. Context tidak memiliki authority untuk membuat entry atau Canonical READY."],
      ["BTC Context", "Kondisi BTC point-in-time yang dipakai sebagai konteks causal untuk keputusan BS."],
      ["USDT.D", "USDT Dominance telemetry. Tidak otomatis menjadi hard gate kecuali contract yang dipromosikan menyatakannya."],
      ["Breadth", "Cakupan kekuatan/kelemahan pasar lintas universe pada snapshot; field yang tidak tersedia tetap eksplisit tidak tersedia."],
      ["Weekly Macro Baseline (M1)", "Baseline mingguan frozen untuk konteks macro. decision_authority, ready_effect, dan execution_effect tetap NONE."],
      ["Event State (M2)", "Status event macro resmi: jadwal, actual/revision, WAIT_OFFICIAL, surprise, dan provenance."],
      ["Reaction Snapshot (M3)", "Snapshot causal reaksi BTC/rates/DXY/oil setelah event. Actual macro saja tidak menentukan arah BTC."],
      ["Current Macro Context (M4)", "Proyeksi baseline/event/reaction ke Unified Market Context. Additive context only; bukan core gate BS."],
      ["Macro Presentation (M5)", "Representasi Weekly Macro di Live Monitor. Presentation-only dan tanpa trading authority."],
      ["Macro Alert Context (M6)", "Snapshot macro yang dibekukan setelah trigger P7 nyata; macro tidak menciptakan trigger sendiri."],
      ["Revision / Reforecast (M7)", "Revisi baseline setelah evidence dan validator lolos. REFORECAST_REQUIRED bukan auto-rebase buta."],
      ["Accuracy Audit (M8)", "Audit outcome/akurasi macro secara causal; tidak menulis ulang keputusan historis."],
      ["Macro Automation (M9)", "Orkestrasi source packet, reasoning, publish, event/reaction/revision/audit tanpa trading authority."],
      ["AVAILABLE", "Current Macro Context tersedia dan valid untuk presentation/context."],
      ["STALE", "Macro context tersedia tetapi melewati freshness contract. Macro terdegradasi tanpa otomatis menggagalkan core BS."],
      ["UNAVAILABLE", "Macro context tidak tersedia/aman dipakai. UI harus eksplisit dan tidak boleh mengarang data."],
      ["Event Risk", "Kelas risiko event macro terdekat berdasarkan evidence. Context only; bukan instruksi BUY/SELL."],
      ["Next Event", "Event macro terverifikasi berikutnya beserta countdown. Waktu operator ditampilkan WIB."],
      ["Pre-Priced", "Apakah ekspektasi event tampak sudah tercermin pada market evidence. UNRESOLVED berarti evidence belum cukup."],
      ["Catalyst", "Katalis macro yang sudah memiliki evidence. UNRESOLVED bukan sinyal arah."],
      ["Transmission", "Cara macro/rates/USD/oil ditransmisikan ke BTC/risk assets; conflict tetap ditampilkan jika ada."],
      ["BTC Path", "Skenario base/bull/bear BTC dari baseline causal. Bukan target trade coin."],
      ["Macro Freshness", "Umur dan kelengkapan source macro yang membentuk Current Macro Context."],
      ["Financial Conditions", "Ringkasan tight/neutral/easing dari evidence baseline yang tersedia."],
      ["WAIT_OFFICIAL", "Event jatuh tempo tetapi actual resmi belum tersedia/terverifikasi; sistem menunggu sumber resmi."],
      ["REFORECAST_REQUIRED", "Evidence baru cukup material untuk meminta reasoning/revision; tidak langsung mengaktifkan revision."],
      ["Source Complete", "Source yang diwajibkan contract untuk state tersebut tersedia dan lolos validasi; optional source boleh unavailable."],
      ["Authority NONE", "Macro decision_authority, ready_effect, dan execution_effect harus NONE; macro tidak mengambil alih BS/BE."]
    ]
  },
  {
    key: "DISCOVERY",
    order: "02",
    label: "Discovery & Rotation",
    description: "Menemukan dan mengurutkan kandidat. Discovery/observability tidak sama dengan Canonical READY.",
    terms: [
      ["Rotation", "Tahap rotasi/pergerakan kandidat dari discovery menuju ekspansi."],
      ["HOT", "Rotasi sudah kuat menurut scanner discovery. Bukan berarti READY."],
      ["EARLY", "Rotasi awal mulai terbentuk; masih perlu validasi BS."],
      ["DISCOVERY", "Baru ditemukan scanner. Belum menjadi instruksi entry."],
      ["RESERVE DISCOVERY", "Kandidat cadangan Fresh Rotation dari snapshot yang sama; belum punya Unified Opportunity identity dan bukan READY."],
      ["Market Movers", "Ranking observasional Gainer/Loser Binance Spot pada rolling 1H/4H/24H. Tidak memberi authority BUY/SELL/READY."],
      ["Δ Rank", "Perubahan rank terhadap snapshot mover sebelumnya. Positif berarti rank menguat."],
      ["Sonar Current Pulse", "Top Attention Sonar pulse aktif/recent. Research/observability only; bukan BUY/SELL/READY."],
      ["Sonar Recent Strong", "Bounded memory peak BUILDING/ARMED/IGNITION; detection history tidak menjadi entry authority."],
      ["Decision Horizons", "Ranking relatif Expected Start FAST 15–60m, MEDIUM 2–8h, HOLD/FRESH 8–24h. Read-only."],
      ["Expected Start", "Estimasi kelas waktu ignition/reacceleration bila evidence tetap sehat; bukan janji waktu exact."],
      ["Potential", "Potensi observasional berbasis room current BS snapshot; bukan target profit sintetis."],
      ["Capital Velocity", "Kelas relatif kecepatan modal dari current activation evidence; bukan alasan otomatis entry/exit."],
      ["Freshness", "Seberapa baru setup/rotasi pada snapshot saat ini."],
      ["Flow", "Kekuatan aliran partisipasi/volume yang mendukung kandidat discovery."],
      ["Vol 1H", "Percepatan volume 1 jam relatif terhadap baseline."],
      ["Taker Buy", "Proporsi transaksi market-buy pada observasi 1 jam."],
      ["RS24 / BTC", "Relative Strength 24 jam dibanding pergerakan BTC."],
      ["RS7 / BTC", "Relative Strength 7 hari dibanding BTC."],
      ["BTC↓ LEADER", "Counter-Market Leader saat BTC/risk-off tertekan. Relative-strength evidence; bukan BUY/READY."],
      ["BTC↓ STRONG", "Defensive Outperformer yang bertahan jauh lebih baik daripada BTC saat risk-off. Ranking hint only."],
      ["BTC↓ RS+", "Relative Outperformer yang mengungguli BTC tetapi di bawah STRONG/LEADER. Ranking hint only."],
      ["ACTIVE (BTC Resilience)", "Tes risk-off sedang aktif dan response coin sedang diukur langsung."],
      ["RECENT (BTC Resilience)", "Bukti resilience terbaru dipertahankan sementara dengan TTL bounded; gugur jika tes baru gagal."],
      ["Structure Score", "Skor kualitas struktur discovery. Bukan keputusan READY."],
      ["Flow Score", "Skor flow discovery. Bukan keputusan READY."]
    ]
  },
  {
    key: "OPPORTUNITY",
    order: "03",
    label: "Opportunity & Identity",
    description: "Identity episode/generation yang menjaga continuity dan mencegah join hanya berdasarkan symbol.",
    terms: [
      ["Opportunity", "Episode thesis/discovery dengan identity sendiri. Symbol saja tidak cukup sebagai long-term identity."],
      ["opportunity_id", "Identity canonical satu opportunity episode; dipakai untuk join lintas phase."],
      ["generation_id", "Identity satu entry attempt/generation di dalam opportunity; generation baru tidak selalu opportunity baru."],
      ["Episode", "Rentang continuity opportunity sebelum identity boundary membuat episode baru."],
      ["Requalification", "Evaluasi ulang opportunity/generation saat evidence berubah tanpa mengarang identity baru."],
      ["Source Class", "Asal current opportunity seperti Pure BS, Fresh Rotation, atau BOTH. Perubahan source class tidak otomatis mint opportunity."],
      ["BS Dev", "Status kandidat di pipeline Bottrade Screener sampai Canonical READY."]
    ]
  },
  {
    key: "LANE_STRATEGY",
    order: "04",
    label: "Lane & Strategy",
    description: "Capture horizon dan strategy family. Hanya value promoted yang boleh menjadi canonical dependency.",
    terms: [
      ["Lane", "Lane canonical BS: FAST, MEDIUM, atau SWING. UI hanya menampilkan value canonical yang tersedia."],
      ["FAST", "Lane capture horizon paling pendek; objective research bukan jaminan atau hard threshold."],
      ["MEDIUM", "Lane capture horizon menengah; tidak dipilih dari outcome masa depan."],
      ["SWING", "Lane capture horizon paling panjang; bukan jumlah TP atau fixed-profit bucket."],
      ["Strategy", "Strategy family. Pada contract canonical saat ini value dapat tetap null/unpromoted sampai promotion terpisah."],
      ["Capture Horizon", "Jendela pengelolaan/capture terpisah dari Expected Start. Expected Start ≠ Expected Move ≠ Capture Horizon."],
      ["Rotation Review", "Opportunity-cost review antara economic active position dan kandidat baru. HIGH/MEDIUM/LOW bukan instruksi SELL/BUY."],
      ["HOLD_STALLED", "Posisi belum invalid tetapi belum membuat TP progress setelah melewati setengah capture budget lane."],
      ["HOLD_DEGRADED", "Posisi belum invalid tetapi belum membuat TP progress setelah melewati capture budget lane; perlu review."]
    ]
  },
  {
    key: "PROFILE",
    order: "05",
    label: "Profile",
    description: "Movement/profile annotation dan quality evidence. Research overlay tidak menjadi canonical authority tanpa promotion.",
    terms: [
      ["Profile", "Movement/profile annotation. Active canonical authority saat ini NONE untuk overlay research yang belum dipromosikan."],
      ["Movement Profile", "Karakter jalur pergerakan seperti explosive, continuation, swing, reversal atau delayed ignition bila tersedia sebagai evidence/profile."],
      ["Profile Quality", "Evidence generation-scoped untuk menilai kecocokan karakter setup; tidak boleh memakai future outcome untuk classification point-in-time."],
      ["PROFILE_BLOCKER", "Research class yang hanya dapat menjadi blocker canonical setelah promotion terpisah. Current promoted profile-blocker count dapat tetap zero."]
    ]
  },
  {
    key: "ENTRY",
    order: "06",
    label: "Entry & Structure",
    description: "Geometry entry, structure, trigger, anti-chase dan invalidation untuk exact generation.",
    terms: [
      ["Entry Plan", "Plan exact generation yang mengikat entry model/zone, trigger, invalidation, chase ceiling dan retest/expiry."],
      ["4H / 1H", "Ringkasan struktur harga timeframe 4 jam / 1 jam."],
      ["D1 / EMA50", "Jarak harga terhadap EMA50 pada timeframe Daily."],
      ["HH / HL / LH / LL", "Confirmed structural swing chain sebagai evidence causal bila tersedia."],
      ["Room (obs)", "Jarak observasional ke prior 30D high/resistance. Bukan syarat TP1 4% atau hard gate discovery."],
      ["Anti-Chase", "Guard agar plan tidak mengejar harga terlalu jauh dari entry/retest geometry."],
      ["Invalid / SL", "Harga invalidasi struktural plan. BE tidak boleh mendesain ulang invalidation BS."],
      ["[P3]", "Invalidation / bukti geometri."],
      ["[P4]", "Generation / requalification."],
      ["[P5]", "Final Entry Policy."]
    ]
  },
  {
    key: "QUALIFICATION",
    order: "07",
    label: "Qualification & Blockers",
    description: "Final qualification dan blocker explainability. Hanya owner canonical dapat membuka READY.",
    terms: [
      ["[P6]", "Final Qualification untuk exact generation."],
      ["READY / WAIT / BLOCK", "Output qualification. WAIT/BLOCK tidak boleh diubah menjadi READY oleh presentation/research."],
      ["HARD", "Blocker integritas, safety, atau executability. READY tetap tertutup sampai diperbaiki."],
      ["RESEARCH", "Blocker lifecycle/geometri yang boleh dipantau/requalified tetapi tidak membuat READY."],
      ["INFO", "Anotasi informasi; tidak memblokir Canonical READY."],
      ["*R", "Research continuation: tetap dipantau, Canonical READY tidak dilewati."],
      ["!H", "Hard blocker yang perlu diperbaiki sebelum melanjutkan canonical gate."],
      ["!?", "Taxonomy unavailable/unknown; UI fail-closed dan tidak melewati READY."],
      ["Root Blocker", "Blocker canonical gate paling awal yang benar-benar mempropagasi downstream untuk opportunity yang sama."],
      ["Blocker Chain", "Urutan blocker upstream→downstream; blocker akhir bisa hanya propagation."],
      ["WAIT_LANE_EVIDENCE", "Canonical Lane evidence belum tersedia/layak; fail-closed untuk READY dan tidak boleh diinfer."]
    ]
  },
  {
    key: "TARGET_EXIT",
    order: "08",
    label: "Target, Exit & Risk",
    description: "Target ladder, structural risk dan management evidence milik plan yang sama.",
    terms: [
      ["[P7]", "Target / Exit Plan."],
      ["TP", "Target profit yang berasal dari immutable Canonical BS Plan."],
      ["TP1 4%", "Minimum-edge benchmark pada contract yang berlaku; bukan semua target selalu fixed 4%."],
      ["Target Ladder", "Urutan target dari qualified entry + structural invalidation; tidak boleh diwarisi stale dari plan lama."],
      ["MFE", "Maximum Favorable Excursion: gerak terbaik sejak entry."],
      ["MAE", "Maximum Adverse Excursion: gerak terburuk sejak entry."],
      ["Exit Profile", "Semantics management posisi/runner yang ditentukan BS. BE tidak boleh menciptakan exit thesis baru."]
    ]
  },
  {
    key: "READY_PLAN",
    order: "09",
    label: "READY, Signal Dev & Paper",
    description: "Immutable BS plan dan representasi paper. READY hanya berasal dari owner canonical.",
    terms: [
      ["[P8]", "Canonical READY authority."],
      ["Canonical READY", "BS memiliki plan lengkap exact-generation, immutable, dan lolos final integrity check."],
      ["Immutable Plan", "Plan READY emitted tidak boleh ditulis ulang oleh WAIT baru, Telegram, Paper, atau BE."],
      ["Plan Hash", "Hash immutable plan sebagai provenance/audit identity."],
      ["Signal Dev", "Representasi PAPER dari Canonical READY. Bukan authority keputusan baru."],
      ["Paper", "Simulasi lifecycle/position management plan canonical; bukan order live."],
      ["Trigger xN", "x1 signal awal; x2/x3/x4 READY ulang saat owner sama masih aktif. Confirmation/evidence saja."]
    ]
  },
  {
    key: "TELEGRAM",
    order: "10",
    label: "Alert & Telegram",
    description: "Presentation/delivery saja. Telegram tidak memutuskan READY atau mengubah plan.",
    terms: [
      ["DETEKSI", "Topik publik discovery/detection sesuai presentation contract; bukan READY."],
      ["PEMANTAUAN", "Topik publik monitoring lifecycle; bukan authority entry."],
      ["SIAP ENTRY", "Presentasi Canonical READY yang sudah ada; Telegram tidak menciptakan READY."],
      ["General fallback", "Pengiriman Telegram tanpa thread eksplisit. Pada Signal Dev canonical: dilarang."],
      ["Event-only alert", "Alert dikirim saat trigger event nyata; armed state sendiri tidak otomatis mengirim pesan publik."],
      ["Public Signal ID", "ID presentation singkat BS#...; internal MSP identity tetap canonical untuk state/audit/handoff."]
    ]
  },
  {
    key: "BE_HANDOFF",
    order: "11",
    label: "BS → BE Handoff",
    description: "Boundary WHAT vs HOW: BS membuat immutable plan, BE mengeksekusinya ke exchange.",
    terms: [
      ["BS", "Bottrade Screener menentukan WHAT: coin/opportunity layak dan immutable trading plan."],
      ["BE", "Bottrade Execute menentukan HOW: routing/account/filter/order construction sesuai immutable BS plan."],
      ["BS → BE Handoff", "Transport artifact canonical READY ke BE. Handoff tidak memberi BE hak mendesain ulang plan."],
      ["Execution Authority", "Authority mekanik order exchange; tidak mengizinkan BE memilih coin atau mengubah entry/SL/TP BS."],
      ["LIVE", "Order live ke exchange; terpisah dari Signal Dev/Paper dan hanya melalui cutover yang direview."]
    ]
  },
  {
    key: "OBSERVABILITY",
    order: "12",
    label: "Observability & UI",
    description: "Istilah tampilan untuk membantu operator memahami data tanpa authority baru.",
    terms: [
      ["Presentation Only", "Field/label hanya untuk tampilan/explainability; tidak ikut menentukan selection, blocker, READY, atau execution."],
      ["Quick Lens", "Filter visual kandidat di browser. Bukan canonical filter dan tidak mengubah candidate pool."],
      ["Primary-4", "Empat kandidat prioritas dari reconciliation presentation. Tetap bukan authority entry."],
      ["WIB", "Zona waktu operator Asia/Jakarta. Timestamp machine tetap canonical/ISO sesuai contract."]
    ]
  }
];

const GLOSSARY = GLOSSARY_SECTORS.flatMap(sector => sector.terms);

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

function renderGlossary(query = "") {
  const body = $("glossaryBody");
  const nav = $("glossarySectorNav");
  const count = $("glossaryResultCount");
  const empty = $("glossaryEmpty");
  if (!body || !nav) return;

  const needle = String(query || "").trim().toLocaleLowerCase("id-ID");
  const visibleSectors = GLOSSARY_SECTORS.map(sector => {
    const sectorNeedle = (sector.label + " " + sector.description).toLocaleLowerCase("id-ID");
    const terms = sector.terms.filter(([term, meaning]) => {
      if (!needle) return true;
      return sectorNeedle.includes(needle)
        || String(term).toLocaleLowerCase("id-ID").includes(needle)
        || String(meaning).toLocaleLowerCase("id-ID").includes(needle);
    });
    return { ...sector, terms };
  }).filter(sector => sector.terms.length);

  nav.innerHTML = GLOSSARY_SECTORS.map(sector =>
    '<button class="glossary-sector-chip" type="button" data-glossary-sector="' + safeText(sector.key) + '">' +
      safeText(sector.order) + " · " + safeText(sector.label) +
    "</button>"
  ).join("");

  body.innerHTML = visibleSectors.map(sector =>
    '<section id="glossary-sector-' + safeText(sector.key) + '" class="glossary-sector" data-glossary-key="' + safeText(sector.key) + '">' +
      '<div class="glossary-sector-head">' +
        '<div class="glossary-sector-order">' + safeText(sector.order) + '</div>' +
        '<div><h3>' + safeText(sector.label) + '</h3><p>' + safeText(sector.description) + '</p></div>' +
      '</div>' +
      '<dl class="glossary-sector-grid">' +
        sector.terms.map(([term, meaning]) =>
          '<div class="glossary-row"><dt>' + safeText(term) + '</dt><dd>' + safeText(meaning) + '</dd></div>'
        ).join("") +
      '</dl>' +
    '</section>'
  ).join("");

  const resultCount = visibleSectors.reduce((sum, sector) => sum + sector.terms.length, 0);
  if (count) count.textContent = needle
    ? resultCount + " istilah · " + visibleSectors.length + " sector"
    : GLOSSARY.length + " istilah · " + GLOSSARY_SECTORS.length + " sector";
  if (empty) empty.hidden = resultCount !== 0;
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

function isCapitalActiveState(value) {
  return ["OPEN", "PARTIAL_TP1_60", "RUNNER_ACTIVE_20"]
    .includes(String(value || "").toUpperCase());
}

function economicPositionLabel(row) {
  const position = String(row?.position_state || "").toUpperCase();
  const accounting = row?.paper_position_accounting || {};
  if (position === "PARTIAL_TP1_60") {
    const remaining = Number(accounting.remaining_fraction);
    return "TP1 60% REALIZED · SISA " + (Number.isFinite(remaining) ? Math.round(remaining * 100) : 40) + "%";
  }
  if (position === "RUNNER_ACTIVE_20") {
    const remaining = Number(accounting.remaining_fraction);
    return "RUNNER " + (Number.isFinite(remaining) ? Math.round(remaining * 100) : 20) + "% AKTIF";
  }
  return statusLabel(row?.ui_status || row?.position_state || "UNKNOWN");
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
    if (isCapitalActiveState(row.position_state)) return;
    byId.set(id, row);
  });

  return sortPinnedFirst([...byId.values()]);
}

let autoRefreshTimer = null;
let nextRefreshAt = Date.now() + AUTO_REFRESH_MS;

const $ = (id) => document.getElementById(id);

function safeText(value) {
  return String(value == null ? "" : value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}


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

function formatWibDateTime(iso, { seconds = false } = {}) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (!Number.isFinite(d.getTime())) return "INVALID TIME";
  return d.toLocaleString("id-ID", {
    timeZone: "Asia/Jakarta",
    year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit",
    ...(seconds ? { second: "2-digit" } : {}),
    hour12: false,
  }) + " WIB";
}

function localTime(iso) {
  return formatWibDateTime(iso, { seconds: true });
}

function focusedUpdatedParts(iso) {
  if (!iso) return { date: "—", time: "—" };
  const d = new Date(iso);
  if (!Number.isFinite(d.getTime())) return { date: "INVALID", time: "TIME" };

  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Jakarta",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hourCycle: "h23",
    }).formatToParts(d).map(part => [part.type, part.value])
  );

  return {
    date: [parts.day, parts.month, parts.year].join("/"),
    time: [parts.hour, parts.minute, parts.second].join(".") + " WIB",
  };
}

function durationMinutesText(value) {
  const raw = Number(value);
  if (!Number.isFinite(raw)) return "—";
  const total = Math.max(0, Math.round(raw));
  const days = Math.floor(total / 1440);
  const hours = Math.floor((total % 1440) / 60);
  const mins = total % 60;
  if (days) return days + " hari " + hours + "j " + mins + "m";
  if (hours) return hours + "j " + mins + "m";
  return mins + "m";
}

const MACRO_TOKEN_LABELS = {
  RATES_RESTRICTIVE: "Rates Restrictive",
  RATES_SUPPORTIVE: "Rates Supportive",
  BTC_RECOVERY_UNDER_RESISTANCE: "BTC Recovery",
  BTC_RECOVERY: "BTC Recovery",
  POLICY_MINUTES_EVENT_RISK: "FOMC Minutes Risk",
  FOMC_MINUTES_EVENT_RISK: "FOMC Minutes Risk",
  EVENT_RISK: "Event Risk",
  MIXED: "Mixed",
  TIGHT: "Tight",
  EASING: "Easing",
  NEUTRAL: "Neutral",
  UNRESOLVED: "Unresolved",
  UNAVAILABLE: "Unavailable",
};

function humanizeMacroToken(value) {
  const raw = String(value ?? "").trim();
  if (!raw) return "—";
  const upper = raw.toUpperCase();
  if (MACRO_TOKEN_LABELS[upper]) return MACRO_TOKEN_LABELS[upper];
  return upper
    .split("_")
    .filter(Boolean)
    .map(part => {
      if (["BTC", "ETH", "CPI", "PPI", "FOMC", "DXY", "OPEC", "USDT"].includes(part)) return part;
      return part.charAt(0) + part.slice(1).toLowerCase();
    })
    .join(" ");
}

function macroRegimeTokens(value) {
  if (Array.isArray(value)) return value.map(String).filter(Boolean);
  if (value == null || value === "") return [];
  return String(value).split(",").map(part => part.trim()).filter(Boolean);
}

function compactMacroRegime(value, limit = 2) {
  const labels = macroRegimeTokens(value).map(humanizeMacroToken);
  if (!labels.length) return "—";
  const visible = labels.slice(0, Math.max(1, limit));
  const hidden = labels.length - visible.length;
  return visible.join(" · ") + (hidden > 0 ? " · +" + hidden : "");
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
  const liveBtc = ref.btc_usdt_price == null ? null : Number(ref.btc_usdt_price);
  const d1Close = state.macroWebEvidence?.d1Close;
  if (btc) {
    if (liveBtc != null && Number.isFinite(liveBtc) && liveBtc > 0) {
      btc.textContent = "$" + liveBtc.toLocaleString("en-US",{maximumFractionDigits:2});
      btc.title = "Canonical BTC spot price";
    } else if (Number.isFinite(d1Close)) {
      btc.textContent = "$" + d1Close.toLocaleString("en-US",{maximumFractionDigits:2});
      btc.title = "Macro BTC D1 close; NOT a live BTC spot price";
    } else {
      btc.textContent = "NO LIVE PRICE";
      btc.title = "Canonical BTC spot price unavailable";
    }
  }
  const btc1h = ref?.btc_context?.btc_ret_1h_pct;
  if (btcMove) btcMove.textContent = (liveBtc == null && Number.isFinite(d1Close) ? "D1 CLOSE · " : "") +
    (btc1h == null ? "1H —" : "1H " + fmtPct(btc1h));
  const usdtCtx = ref?.usdt_d_context || ref?.usdt_d || {};
  const availableUsdt = usdtCtx.usdt_d_available === true && usdtCtx.usdt_d_freshness !== "EXPIRED";
  if (usdt) {
    usdt.textContent = availableUsdt && ref.usdt_d_pct != null && Number.isFinite(Number(ref.usdt_d_pct))
      ? Number(ref.usdt_d_pct).toFixed(4) + "%"
      : usdtCtx.usdt_d_unavailable_reason === "CAUSAL_SAMPLE_STALE" ? "STALE" : "UNAVAILABLE";
    usdt.title = availableUsdt ? "Canonical USDT.D telemetry" :
      "Canonical USDT.D sample stale/unavailable; no live figure asserted";
  }
  const u1h = ref.usdt_d_1h_change_pct ?? usdtCtx?.usdt_d_frames?.["1h"]?.change_pct;
  if (usdtMove) usdtMove.textContent = !availableUsdt
    ? (usdtCtx.usdt_d_unavailable_reason || "NO VALID SAMPLE").replaceAll("_"," ")
    : u1h == null ? "1H —" : "1H " + fmtPct(u1h);
  if (refTime) refTime.textContent = ref.updated_at ? `ref ${localTime(ref.updated_at)}` : "ref —";
}


const WIB_SESSION_PRIORS = [
  { code: "A", start: 6, end: 9, label: "06:00–08:59 WIB" },
  { code: "B", start: 12, end: 15, label: "12:00–14:59 WIB" },
  { code: "C", start: 18, end: 21, label: "18:00–20:59 WIB" },
  { code: "D", start: 21, end: 24, label: "21:00–23:59 WIB" },
];

function reconciliationRows(payload) {
  const rows = payload?.candidate_reconciliation?.rows;
  return Array.isArray(rows) ? rows : [];
}

function wibHour(iso) {
  const d = iso ? new Date(iso) : new Date();
  if (!Number.isFinite(d.getTime())) return null;
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Jakarta",
    hour: "2-digit",
    hour12: false
  }).formatToParts(d);
  const raw = Number(parts.find(part => part.type === "hour")?.value);
  return Number.isFinite(raw) ? raw % 24 : null;
}

function currentSessionPrior(payload) {
  const sourceAt = payload?.ui?.served_at_utc || payload?.candidate_reconciliation?.evaluated_at;
  const hour = wibHour(sourceAt);
  const match = WIB_SESSION_PRIORS.find(item => hour != null && hour >= item.start && hour < item.end) || null;
  return {
    hour,
    match,
    label: match ? `WINDOW ${match.code} · ACTIVE PRIOR` : "OUTSIDE A–D PRIOR",
    evidence: match
      ? `${match.label} · historical operator context only`
      : "Clock prior only · outside A–D is not NO-TRADE",
  };
}

// P3 presentation guard: K2 NEAR_ENTRY is a reconciliation proximity
// disposition, not an independently verified current BS entry opportunity.
// Share the exact-generation NEAR verdict with Trade Decision Board rather
// than elevating symbol-only or historical K2 rows in Primary-4/Quick Lens.
function verifiedNearForPresentation(row, payload, nowMs=Date.now()) {
  if (String(row?.current_disposition || "") !== "NEAR_ENTRY"
      || row?.canonical_lane_source !== "CURRENT_BS_EXACT_GENERATION"
      || !["FAST","MEDIUM","SWING"].includes(row?.canonical_lane)
      || !row?.opportunity_id || !row?.generation_id) return false;
  const candidates = Array.isArray(payload?.rotation_candidates) ? payload.rotation_candidates : [];
  const matches = candidates.filter(c => c?.symbol === row.symbol
    && c?.opportunity_id === row.opportunity_id);
  if (matches.length !== 1) return false;
  const owner = decisionCurrentGenerationForCandidate(matches[0], payload, nowMs);
  return Boolean(owner && owner.generation_id === row.generation_id
    && decisionActionForCandidate(matches[0], decisionPrimaryMode(matches[0]), owner).filter === "NEAR");
}

function operatorReconciliationDisposition(row, payload) {
  if (row?.current_disposition === "NEAR_ENTRY" && !verifiedNearForPresentation(row, payload)) {
    return {label:"WATCH · BS NEAR UNVERIFIED", className:"watch_building", verified:false};
  }
  return {
    label:statusLabel(row?.current_disposition),
    className:String(row?.current_disposition || "watch_building").toLowerCase(),
    verified:true
  };
}

function primaryTradeabilityPresentation(row, payload) {
  const state = String(row?.primary4_tradeability_state || "");
  if (state === "READY") {
    return {label:"READY · CANONICAL", className:"priority_now", verified:true};
  }
  if (state === "NEAR_ENTRY") {
    return {label:"NEAR ENTRY · M19 QUALIFIED", className:"near_entry", verified:true};
  }
  if (state === "REENTRY") {
    return {label:"REENTRY · M19 RECLAIM", className:"reentry_watch", verified:true};
  }
  return operatorReconciliationDisposition(row, payload);
}

function quickLensMatches(row, payload) {
  if (!state.quickLenses.size) return true;
  const disposition = String(row?.current_disposition || "");
  const sources = new Set(row?.source_membership || []);
  const blockers = Array.isArray(row?.current_blockers) ? row.current_blockers : [];
  for (const lens of state.quickLenses) {
    if (lens === "BEST_NOW" && row?.included_in_primary_4 !== true) return false;
    if (lens === "NEAR_ENTRY" && !["NEAR_ENTRY","REENTRY"].includes(String(row?.primary4_tradeability_state || ""))) return false;
    if (lens === "ONE_BLOCKER" && blockers.length !== 1) return false;
    if (lens === "MULTI_SOURCE" && sources.size < 2) return false;
    if (lens === "NON_CHASE" && (disposition === "CAPTURED_BUT_EXTENDED" || row?.extension_flag)) return false;
    if (lens === "EXTERNAL_LEAD" && !sources.has("COINSONAR_V2")) return false;
  }
  return true;
}

function renderQuickLensState() {
  document.querySelectorAll("[data-quick-lens]").forEach(button => {
    button.classList.toggle("active", state.quickLenses.has(button.dataset.quickLens));
  });
  const status = $("quickLensStatus");
  if (!status) return;
  const labels = [...state.quickLenses].map(x => ({BEST_NOW:"Prioritas",NEAR_ENTRY:"Dekat Entry",ONE_BLOCKER:"1 Hambatan",MULTI_SOURCE:"Multi-Sumber",NON_CHASE:"Anti-Kejar",EXTERNAL_LEAD:"Sumber Eksternal"}[x] || x.replaceAll("_", " ")));
  status.textContent = labels.length
    ? "Filter aktif: " + labels.join(" · ") + " · kandidat yang tidak cocok hanya diredupkan, bukan dihapus."
    : "Tidak ada filter aktif · kandidat prioritas tetap terlihat.";
}

function macroWebReadOnlyEvidence(data) {
  // The working /macro M1/M2 feed must NOT be promoted to a missing M4 authority.
  const day = data?.daily_today || {}, snap = day.snapshot || {};
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone:"Asia/Jakarta", year:"numeric", month:"2-digit", day:"2-digit"
  }).formatToParts(new Date());
  const part = key => parts.find(p => p.type === key)?.value || "";
  const today = part("year")+"-"+part("month")+"-"+part("day");
  const close = Number(snap.last_closed_btc);
  if (!["PARTIAL","AVAILABLE"].includes(data?.status)
      || day.status !== "PUBLISHED" || day.date_wib !== today
      || !Number.isFinite(close) || close <= 0
      || data?.decision_authority !== "NONE"
      || data?.ready_effect !== "NONE"
      || data?.execution_effect !== "NONE") return null;
  return {status:data.status, d1Close:close, dateWib:today};
}
async function refreshMacroPresentation() {
  // Same-origin read-only UI context, never injected into live-root/BS decisions.
  try {
    const response = await fetch("/api/v3/macro-roadmap", {cache:"no-store"});
    if (!response.ok) throw new Error("MACRO_WEB_SOURCE_UNAVAILABLE");
    state.macroWebEvidence = macroWebReadOnlyEvidence(await response.json());
  } catch (_) { state.macroWebEvidence = null; }
}

function macroPresentationContext(payload) {
  const macro = payload?.current_macro_context || {};
  const rawStatus = String(macro.status || "UNAVAILABLE").toUpperCase();
  const web = state.macroWebEvidence;
  if (rawStatus === "UNAVAILABLE" && web
      && Array.isArray(macro.degraded_sources)
      && macro.degraded_sources.includes("ACTIVE_BASELINE_MISSING")) {
    return {macro, status:web.status,
      label:"MACRO BTC · "+web.status+" (M1/M2)",
      tone:"partial",
      sourceDetail:"M1/M2 Web available; canonical M4 baseline missing",
      hasEventMismatch:false, presentationFallback:true};
  }
  const degraded = Array.isArray(macro.degraded_sources) ? macro.degraded_sources : [];
  const hasIncompleteEvidence = degraded.length > 0 || macro.source_complete === false;
  // AVAILABLE is baseline validity, NOT proof that event and reaction agree.
  const status = rawStatus === "AVAILABLE" && hasIncompleteEvidence ? "PARTIAL" : rawStatus;
  const catalyst = String(macro.catalyst_state || "").toUpperCase();
  const conflict = String(macro.transmission_conflict_state || "").toUpperCase();
  const risk = String(macro.event_risk || macro.macro_risk || "").toUpperCase();
  const eventName = String(macro.next_event_name || "").trim();
  const minsRaw = macro.minutes_to_event;
  const mins = minsRaw == null || minsRaw === "" ? null : Number(minsRaw);
  let label = "MACRO · " + humanizeMacroToken(status);
  if (status === "AVAILABLE" && catalyst && !["UNRESOLVED", "UNAVAILABLE"].includes(catalyst)) {
    label = "MACRO · " + humanizeMacroToken(catalyst);
  } else if (status === "AVAILABLE" && eventName && mins != null && Number.isFinite(mins) && mins >= 0 && mins <= 240) {
    label = "MACRO · " + humanizeMacroToken(risk || "EVENT_RISK") + " · " + durationMinutesText(mins);
  } else if (status === "AVAILABLE" && conflict && !["UNRESOLVED", "UNAVAILABLE"].includes(conflict)) {
    label = "MACRO · " + humanizeMacroToken(conflict);
  } else if (status === "AVAILABLE" && macro.weekly_regime) {
    label = "MACRO · " + compactMacroRegime(macro.weekly_regime, 2);
  }
  const hasEventMismatch = degraded.includes("REACTION_EVENT_MISMATCH");
  const sourceDetail = hasEventMismatch
    ? "EVENT/REACTION MISMATCH · " + degraded.filter(x => x !== "REACTION_EVENT_MISMATCH").join(" · ")
    : degraded.length ? degraded.join(" · ") : (macro.source_complete ? "SOURCE COMPLETE" : "SOURCE PARTIAL");
  return {
    macro,
    status,
    label,
    tone: status === "AVAILABLE" ? "available" : status === "PARTIAL" ? "partial" : status === "STALE" ? "stale" : "unavailable",
    sourceDetail: sourceDetail.replace(/ · $/, ""),
    hasEventMismatch,
  };
}

function macroFreshnessText(macro) {
  const rows = Array.isArray(macro?.source_freshness) ? macro.source_freshness : [];
  const ref = new Date(state.payload?.ui?.served_at_utc || Date.now()).getTime();
  const now = Math.max(Date.now(), Number.isFinite(ref) ? ref : 0);
  const row = rows.find(x => x?.source === "MACRO_EVENT_STATE")
    || rows.find(x => x?.source === "MACRO_BASELINE");
  if (!row?.observed_at) return "DATA TIME —";
  const stamp = new Date(row.observed_at).getTime();
  if (!Number.isFinite(stamp) || stamp > now + 60000) return "INVALID SOURCE TIME";
  const minutes = Math.floor((now - stamp) / 60000);
  const label = row.source === "MACRO_EVENT_STATE" ? "EVENT" : "BASELINE";
  return label + " " + durationMinutesText(minutes) + " lalu";
}

function renderSessionPrior(payload) {
  const prior = currentSessionPrior(payload);
  const label = $("windowPriorLabel");
  const evidence = $("windowPriorEvidence");
  if (label) label.textContent = prior.label;
  if (evidence) { evidence.textContent = prior.evidence; evidence.title = prior.evidence; }
}

function primaryRowForSlot(payload, slot) {
  return reconciliationRows(payload).find(row => Number(row?.primary4_slot) === Number(slot) && row?.included_in_primary_4 === true) || null;
}

function reconciliationSources(row) {
  const sources = Array.isArray(row?.source_membership) ? row.source_membership : [];
  return sources.length ? sources.map(source => source.replace("CURRENT_CANONICAL_", "")).join(" · ") : "—";
}

function operationalExplanation(row) {
  const explanation = row?.operational_explanation || {};
  return {
    why: explanation?.why?.text || row?.disposition_reason || "Current reconciliation evidence.",
    blocker: explanation?.blocker?.text || (row?.current_blocker ? blockerText(row.current_blocker) : "Tidak ada blocker current yang teridentifikasi."),
    next: explanation?.next?.text || "Pantau perubahan state current; keputusan tetap mengikuti Canonical BS.",
    blockerCode: explanation?.blocker?.normalized_code || row?.current_blocker || "NO_ACTIVE_BLOCKER",
    nextCondition: explanation?.next?.condition || "MONITOR_CURRENT_STATE",
  };
}

const BLOCKER_ALERT_PRESETS = {
  CHASE_EXTENDED: "CHASE RESET",
  WAIT_RETEST: "RETEST READY",
  WAIT_RECLAIM: "RECLAIM CONFIRMED",
  WAIT_BOS: "BREAKOUT CONFIRMED",
  WAIT_15M_HL: "15M HL CONFIRMED",
  NO_ROOM: "ROOM REOPENED",
  FLOW_WEAK: "FLOW RECOVERY",
  RS_WEAK: "RS RECOVERY",
  WAIT_REQUALIFICATION: "REQUALIFICATION",
  WAIT_GEOMETRY: "BLOCKER CLEARED",
  STALE_EVIDENCE: "FRESH BS REVALIDATION",
  CURRENT_INVALID: "REQUALIFICATION",
  CANONICAL_PLAN_INCOMPLETE: "BLOCKER CLEARED",
};

function blockerAlertSpec(row) {
  const op = operationalExplanation(row);
  const blockerCode = String(op.blockerCode || "").toUpperCase();
  const opportunityId = String(row?.opportunity_id || "").trim();
  const symbol = String(row?.symbol || "").toUpperCase();
  const preset = BLOCKER_ALERT_PRESETS[blockerCode];
  if (!symbol || !opportunityId || !preset) return null;
  if (["NO_CANONICAL_ENTRY_BLOCKER", "NO_SPECIFIC_BLOCKER_EXPOSED"].includes(blockerCode)) return null;
  const rawId = `K5.${symbol}.${opportunityId}.${blockerCode}`;
  const id = rawId.replace(/[^A-Za-z0-9._-]/g, "_").slice(0, 128);
  return {
    id,
    symbol,
    alert_type: "BS_CONDITION",
    condition: "BLOCKER_CLEARED",
    opportunity_id: opportunityId,
    expected_blocker_code: blockerCode,
    expected_next_condition: String(op.nextCondition || "CURRENT_BLOCKER_TRANSITION").toUpperCase(),
    preset: preset.replaceAll(" ", "_"),
    target_dispositions: ["PRIORITY_NOW", "NEAR_ENTRY", "REENTRY_WATCH", "WATCH_BUILDING"],
  };
}

async function armBlockerAlert(row, button) {
  const spec = blockerAlertSpec(row);
  if (!spec || !button) return;
  const original = button.textContent;
  button.disabled = true;
  button.textContent = "CHECKING…";
  try {
    const query = new URLSearchParams({opportunity_id: spec.opportunity_id, reconciliation_only:"true"});
    const snapshotResponse = await fetch(
      "/api/v2/candidate-alert-snapshot/" + encodeURIComponent(spec.symbol) + "?" + query.toString(),
      {cache:"no-store"}
    );
    const snapshot = await snapshotResponse.json();
    if (!snapshotResponse.ok) throw new Error(snapshot?.detail || ("HTTP_" + snapshotResponse.status));
    const reconciliation = snapshot?.reconciliation || {};
    if (reconciliation.stale !== false || reconciliation.exact_identity !== true) {
      throw new Error("CURRENT_RECONCILIATION_UNAVAILABLE");
    }
    const currentCode = String(reconciliation?.operational_explanation?.blocker?.normalized_code || "");
    if (currentCode !== spec.expected_blocker_code) {
      throw new Error("BLOCKER_CHANGED_REFRESH_REQUIRED");
    }

    const now = Date.now();
    const alert = {
      ...spec,
      status: "ARMED",
      created_at: new Date(now).toISOString(),
      armed_at: new Date(now).toISOString(),
      expires_at: new Date(now + 24 * 3600 * 1000).toISOString(),
      repeat: true,
      baseline_price: null,
      arm_price: null,
      decision_authority: "NONE",
      execution_effect: "NONE",
    };
    const response = await bsPrivateFetch("/api/v2/custom-signal/manual-event", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      cache:"no-store",
      body:JSON.stringify({action:"UPSERT", alert}),
    });
    const payload = await response.json();
    if (!response.ok || payload?.status !== "QUEUED") {
      throw new Error(payload?.detail || ("HTTP_" + response.status));
    }
    state.blockerAlerts.set(spec.id, {
      state:"QUEUED",
      eventId:payload.event_id,
      armedAt:new Date(now).toISOString(),
    });
    button.textContent = "SERVER ARMED";
    button.title = "Server evaluated · Telegram only after an actual trigger event.";
  } catch (error) {
    state.blockerAlerts.set(spec.id, {state:"ERROR", detail:String(error?.message || error)});
    button.disabled = false;
    button.textContent = "ARM RETRY";
    button.title = String(error?.message || error);
    return;
  }
  button.disabled = true;
  if (original && original.includes("ARM")) button.dataset.originalLabel = original;
}

function milestoneDate(iso) {
  if (!iso || Number.isNaN(Date.parse(iso))) return "WAKTU DATA_UNAVAILABLE";
  return new Intl.DateTimeFormat("id-ID", {
    timeZone:"Asia/Jakarta", day:"2-digit", month:"short",
    hour:"2-digit", minute:"2-digit", hourCycle:"h23"
  }).format(new Date(iso)) + " WIB";
}
function sonarTraderState(raw) {
  const code = String(raw || "").trim().toUpperCase();
  const text = {
    DIRECT_ENTRY:"indikasi entry langsung (historis)",
    BREAKOUT_CONFIRMATION:"indikasi konfirmasi breakout",
    SECOND_LEG_ARMED:"indikasi gelombang lanjutan",
    WAIT_RECLAIM:"menunggu reclaim",
    WAIT_RETEST:"menunggu retest",
    WAIT_PULLBACK:"menunggu pullback",
    REACCEL_WATCH:"memantau akselerasi ulang",
    INVALID:"setup tidak valid",
    CHASE:"harga terlalu jauh untuk dikejar",
    WAIT:"menunggu konfirmasi",
  };
  return text[code] || (code ? "status " + code.replaceAll("_", " ").toLowerCase() : "status tidak tersedia");
}
function historyMilestoneLabel(row) {
  const source = String(row?.source || "");
  const event = String(row?.event || "").toUpperCase();
  if (source === "SONAR_DECISION" || source === "SONAR_QUALIFICATION") {
    const value = row.to || row.event;
    return "Sonar: " + sonarTraderState(value);
  }
  if (source === "CANONICAL_PLAN") return event.includes("READY_EMITTED")
    ? "Rencana trading READY historis tercatat"
    : event.includes("PENDING") ? "Rencana trading historis masih pending"
    : "Evaluasi rencana trading historis tercatat";
  if (source === "GENERATION") return "Catatan generasi trading historis";
  if (source === "UNIFIED_OPPORTUNITY") return "Kandidat masuk jurnal Unified BS";
  if (source === "FAST_STRENGTH") return event.includes("CLOSED")
    ? "Pemantauan FAST berakhir" : "Pemantauan FAST tercatat";
  return "Catatan historis " + (source || "tidak diketahui");
}
function compactMilestones(packet) {
  // Selected events are an excerpt from the *current bounded retained page*,
  // not a continuous episode and never "the first detection ever".
  const rows = (Array.isArray(packet?.events) ? packet.events : []).filter(row =>
    row?.observed_at && Number.isFinite(Date.parse(row.observed_at)));
  const score = row => {
    const source = String(row.source || "");
    const event = String(row.event || "").toUpperCase();
    const to = String(row.to || "").toUpperCase();
    if (source === "SONAR_DECISION" && event === "ENTRY_DECISION_CHANGED") {
      if (to === "DIRECT_ENTRY") return 120;
      if (to === "BREAKOUT_CONFIRMATION" || to === "SECOND_LEG_ARMED") return 110;
      if (row.from !== row.to) return 85;
      return 20;
    }
    if (source === "SONAR_QUALIFICATION" && row.from !== row.to)
      return ["BREAKOUT_CONFIRMATION","SECOND_LEG_ARMED"].includes(to) ? 100 : 72;
    if (source === "FAST_STRENGTH" && event.includes("OPENED")) return 80;
    if (source === "CANONICAL_PLAN" && event === "CANONICAL_READY_EMITTED"
        && ["opportunity_id","generation_id","signal_id","plan_hash"].every(k => row[k]))
      return 95; // historical plan only
    if (source === "CANONICAL_PLAN" && event.includes("PENDING")) return 40;
    if (source === "GENERATION") return 35;
    if (source === "UNIFIED_OPPORTUNITY") return 30;
    return 10;
  };
  // One salient event per source where possible; allow a second Sonar
  // transition to surface DIRECT_ENTRY → WAIT_RETEST after the first entry.
  const ranked = rows.map((row, index) => ({row,index,score:score(row)}))
    .sort((a,b) => b.score-a.score ||
      Date.parse(b.row.observed_at)-Date.parse(a.row.observed_at) || a.index-b.index);
  const selected=[],sources=new Set();
  const add = x => {
    if (!x || selected.some(y => y.index===x.index) || selected.length>=3) return;
    selected.push(x);sources.add(x.row.source);
  };
  add(ranked[0]);
  // Preserve latest Sonar decision even when unchanged (STRK WAIT_RECLAIM),
  // and its later WAIT_RETEST after an older actionable shadow (CHIP).
  const latestSonar=ranked.filter(x=>x.row.source==="SONAR_DECISION")
    .sort((a,b)=>Date.parse(b.row.observed_at)-Date.parse(a.row.observed_at))[0];
  add(latestSonar);
  add(ranked.find(x=>x.row.source==="FAST_STRENGTH"
    && String(x.row.event || "").includes("OPENED")));
  ranked.filter(x => !sources.has(x.row.source) && x.score>=35).forEach(add);
  ranked.forEach(add);
  const picked=selected.map(({row})=>({
    observed_at:row.observed_at,
    label:historyMilestoneLabel(row),
    source:row.source,
    event:row.event,
    from:row.from,
    to:row.to,
    state:row.to || row.event,
    kind:"event",
    price:row.price_source==="VERIFIED_HISTORICAL_PRICE" && Number(row.historical_detection_price)>0
      ? Number(row.historical_detection_price):null,
    source_identity:row.fast_episode_id || row.sonar_decision_id ||
      (row.opportunity_id && row.generation_id
        ? row.opportunity_id+" / "+row.generation_id : row.opportunity_id || null)
  }));
  // These ordinals describe chronology ONLY, not STEP 1/2/3, READY or PAPER.
  return picked.sort((a,b)=>Date.parse(a.observed_at)-Date.parse(b.observed_at)).slice(0,3);
}
function compactConclusion(packet, items) {
  const sonar = items.find(r=>r.source==="SONAR_DECISION" && r.kind==="event");
  if (sonar) {
    return "Catatan Sonar yang diperiksa menunjukkan " + sonarTraderState(sonar.state)
      + "; kelayakan entry pada kondisi sekarang belum diverifikasi.";
  }
  if (items.length) return "Coin ini memiliki catatan dalam jurnal historis; tidak tersedia bukti cukup untuk menyimpulkan entry saat ini.";
  return packet.history_status === "EVIDENCE_UNAVAILABLE"
    ? "Belum ada bukti histori pada jurnal yang diperiksa; kelayakan entry tidak dapat disimpulkan."
    : "Histori belum dapat diverifikasi; tidak ada keputusan entry yang dihasilkan.";
}

/* P4 S3 root modal and Step evidence, independent from BUY/READY authority. */

const primarySonarCache = new Map();
const PRIMARY_SONAR_TTL_MS = 120000;
const PRIMARY_SONAR_SETUP = new Set(["BREAKOUT_CONFIRMATION","DIRECT_ENTRY","SECOND_LEG_ARMED"]);
let primarySonarSelection = null;
let primarySonarDialogSeq = 0;
function primarySonarValidPacket(p,symbol,source){
 return p && p.symbol===symbol && p.read_only===true
   && p.execution_effect==="NONE" && p.current_ready_authority==="NONE"
   && p.historical_price_status==="HISTORICAL_PRICE_UNAVAILABLE"
   && p.selected_source===source && Array.isArray(p.events);
}
async function primarySonarPage(symbol,source,offset,limit=60) {
 const query=new URLSearchParams({source,offset:String(offset),limit:String(limit)});
 const response=await fetch("/api/v2/candidate-workspace/"+encodeURIComponent(symbol)+"/history?"+query.toString(),{cache:"no-store"});
 if(!response.ok)throw new Error("HISTORY_HTTP_"+response.status);
 const packet=await response.json();
 if(!primarySonarValidPacket(packet,symbol,source))throw new Error("HISTORY_UNVERIFIED");
 return packet;
}
function primarySonarReadyEvent(row) {
 // Complete event identity is a source-local historical fact; NO current READY.
 return row?.source==="CANONICAL_PLAN" && row.event==="CANONICAL_READY_EMITTED"
   && ["opportunity_id","generation_id","signal_id","plan_hash"].every(k=>
     typeof row[k]==="string" && row[k].trim().length>0);
}
function primarySonarSetupEvent(row) {
 return row?.source==="SONAR_DECISION" && row.event==="ENTRY_DECISION_CHANGED"
   && PRIMARY_SONAR_SETUP.has(String(row.to||"").toUpperCase())
   && typeof row.sonar_decision_id==="string" && row.sonar_decision_id.length>0;
}
function primarySonarClassification(packet,sonarRows,canonicalRows) {
 const coverage=Array.isArray(packet?.coverage)?packet.coverage:[];
 const observed=coverage.some(r=>["FAST_STRENGTH","SONAR_DECISION","SONAR_QUALIFICATION"].includes(r.source) && Number(r.events_for_symbol_in_inspected_bytes||0)>0);
 const ready=canonicalRows.find(primarySonarReadyEvent);
 const setup=sonarRows.find(primarySonarSetupEvent);
 if(ready)return {step:3,label:"STEP 3 · RENCANA TERCATAT",source:"CANONICAL_PLAN",
    evidence:ready,proof:"READY historis diterbitkan · identitas event lengkap · bukan current READY"};
 if(setup)return {step:2,label:"STEP 2 · SETUP TERDETEKSI",source:"SONAR_DECISION",
    evidence:setup,proof:"Keputusan setup Sonar historis · tidak membuktikan kesinambungan episode"};
 if(observed)return {step:1,label:"STEP 1 · TERDETEKSI",source:"JURNAL HISTORIS",
    evidence:null,proof:"Rekaman terdeteksi pada sumber historis yang diperiksa"};
 return {step:null,label:"STEP BELUM TERVERIFIKASI",source:"NONE",
    evidence:null,proof:"Belum ada event historis terverifikasi"};
}
async function collectPrimarySonarEvidence(symbol) {
 const summary=await primarySonarPage(symbol,"ALL",0,60);
 // Search source-specific history, not the most recent 60 ALL events.
 // At most 360 rows/source. Uninspected older pages are reported as partial.
 const collect=async(source,predicate)=>{
  let found=null,total=0,remaining=false,scanned=0;
  for(let page=0;page<6;page++){
   const body=await primarySonarPage(symbol,source,page*60,60);
   scanned+=body.events.length;
   total=body.total_retained_in_projection||0;
   found=body.events.find(predicate);
   remaining=body.has_more===true;
   if(found||!remaining)break;
  }
  return {found,scanned,total,partial:!found&&remaining};
 };
 const [sonar,canonical]=await Promise.all([
  collect("SONAR_DECISION",primarySonarSetupEvent),
  collect("CANONICAL_PLAN",primarySonarReadyEvent)
 ]);
 const cls=primarySonarClassification(summary,
   sonar.found?[sonar.found]:[],canonical.found?[canonical.found]:[]);
 return {symbol,summary,classification:cls,
   inspectedOnly:cls.step!==3&&(sonar.partial||canonical.partial),
   sonar,canonical,receivedAt:Date.now()};
}
function primarySonarEvidence(symbol,force=false){
 const previous=primarySonarCache.get(symbol);
 if(!force&&previous&&(previous.pending||Date.now()-previous.at<PRIMARY_SONAR_TTL_MS))
   return previous.promise;
 const promise=collectPrimarySonarEvidence(symbol),entry={pending:true,at:Date.now(),promise};
 primarySonarCache.set(symbol,entry);
 promise.then(evidence=>{
  if(primarySonarCache.get(symbol)===entry){
   entry.pending=false;entry.at=Date.now();entry.data=evidence;
  }
 }).catch(()=>{
  if(primarySonarCache.get(symbol)===entry)primarySonarCache.delete(symbol);
 });
 return promise;
}
function applyPrimarySonarBadge(el,evidence){
 if(!el?.isConnected)return;
 el.textContent=evidence.classification.label;
 el.dataset.step=String(evidence.classification.step??"unknown");
 el.title=evidence.classification.proof+" · "+evidence.classification.source+
   (evidence.inspectedOnly?" · histori lebih lama belum seluruhnya diperiksa":"");
}
// The Priority-4 card must never remain in an endless "Memeriksa…" state.
// If a bounded history scan stalls, fail closed at UI level; still accept
// late verified evidence only for the same symbol and connected card.
const PRIMARY_SONAR_BADGE_WAIT_MS = 16000;
function attachPrimarySonarBadge(symbol,el){
 if(!el)return;
 let settled=false;
 const isCurrent=()=>el.isConnected&&el.dataset.sonarStepSymbol===symbol;
 const unavailable=reason=>{
  if(!isCurrent())return;
  el.dataset.step="unknown";
  el.textContent="STEP DATA_UNAVAILABLE · RECHECK";
  el.title=reason+" · klik OPEN untuk melihat riwayat atau perbarui data";
 };
 // The card is recreated on every Web refresh. Its fallback deadline must
 // be anchored to the ONE cached symbol request, not reset per DOM element.
 const pendingEvidence=primarySonarEvidence(symbol);
 const entry=primarySonarCache.get(symbol);
 const elapsed=entry?.pending ? Math.max(0, Date.now()-entry.at) : 0;
 const remaining=Math.max(0, PRIMARY_SONAR_BADGE_WAIT_MS-elapsed);
 if(entry?.pending && remaining===0)unavailable("Bukti Sonar belum selesai dalam 16 detik");
 const timer=setTimeout(()=>{
  if(!settled)unavailable("Bukti Sonar belum selesai dalam 16 detik");
 },remaining);
 pendingEvidence.then(evidence=>{
  settled=true;
  clearTimeout(timer);
  if(isCurrent())applyPrimarySonarBadge(el,evidence);
 }).catch(()=>{
  settled=true;
  clearTimeout(timer);
  unavailable("Jurnal Sonar belum dapat diverifikasi");
 });
}
function renderPrimarySonarDialog(evidence){
 if(primarySonarSelection?.symbol!==evidence.symbol)return;
 const cls=evidence.classification;
 $("primarySonarStatus").textContent=cls.label+
  (evidence.inspectedOnly?" · halaman lama belum seluruhnya diperiksa":"")+
  " · bukti historis, bukan keputusan READY terkini.";
 const entries=compactMilestones(evidence.summary);
 // If the validated Step proof is older than the latest ALL-source page,
 // show that actual event as one milestone (not a fabricated causal link).
 const proof=cls.evidence;
 if(proof && Number.isFinite(Date.parse(proof.observed_at))) {
  const verifiedStep=cls.step===3 ? "Rencana trading READY historis diterbitkan"
   : cls.step===2 ? "Sonar: "+sonarTraderState(proof.to) : null;
  if(verifiedStep) {
   const m={observed_at:proof.observed_at,label:verifiedStep,
     source:cls.source,kind:"event",state:proof.to||proof.event,
     event:proof.event,from:proof.from,to:proof.to,
     price:proof.price_source==="VERIFIED_HISTORICAL_PRICE" && Number(proof.historical_detection_price)>0
       ? Number(proof.historical_detection_price):null,
     source_identity:proof.sonar_decision_id || proof.opportunity_id || null};
   const existing=entries.findIndex(x=>x.source===cls.source&&x.kind==="event");
   if(existing>=0)entries.splice(existing,1,m);
   else if(entries.length>=3)entries[entries.length-1]=m;
   else entries.push(m);
   entries.sort((a,b)=>Date.parse(a.observed_at)-Date.parse(b.observed_at));
  }
 }
 const ol=$("primarySonarMilestones");
 ol.replaceChildren(...entries.map(x=>{
  const li=document.createElement("li"),date=document.createElement("time"),
    group=document.createElement("div"),title=document.createElement("strong"),
    proof=document.createElement("small");
  date.dateTime=x.observed_at;date.textContent=milestoneDate(x.observed_at);
  title.textContent=x.label;
  proof.textContent=String(x.source || "SUMBER DATA_UNAVAILABLE").replaceAll("_"," ")
    + (x.from || x.to ? " · "+String(x.from || "—")+" → "+String(x.to || "—") : "")
    + " · "+(x.price!=null ? "T0: "+fmtPrice(x.price) : "HARGA T0 DATA_UNAVAILABLE")
    + " · EPISODE LINTAS SUMBER UNLINKED";
  group.className="primary-sonar-event-copy";
  group.append(title,proof);
  li.append(date,group);
  li.title="EVENT historis (bukan STEP trading). "+(x.source_identity || "Source identity belum tersedia");
  return li;
 }));
 if(!entries.length)ol.textContent="Belum ada milestone historis terverifikasi.";
 const conclusion=compactConclusion(evidence.summary,entries);
 $("primarySonarConclusion").textContent=cls.step===3
   ? conclusion+" Ada catatan READY historis dengan identitas event lengkap; ini bukan READY untuk entry sekarang."
   : conclusion;
 $("primarySonarRefreshBtn").disabled=false;
}
async function loadPrimarySonarCurrentStatus(symbol,seq){
  const output=$("primarySonarCurrentStatus");
  if(!output)return;
  try{
    const response=await fetch("/api/v2/candidate-workspace/"+encodeURIComponent(symbol),
      {cache:"no-store"});
    const packet=await response.json();
    if(seq!==primarySonarDialogSeq || primarySonarSelection?.symbol!==symbol)return;
    if(!response.ok || packet.symbol!==symbol || packet.ui?.decision_authority!=="NONE"
       || packet.ui?.execution_effect!=="NONE")
      throw new Error("CURRENT_CONTEXT_UNVERIFIED");
    const at=Date.parse(packet.bs?.source_evaluated_at || "");
    if(packet.bs?.source_status!=="FRESH" || !Number.isFinite(at)
      || at>Date.now()+60000 || Date.now()-at>300000){
      output.textContent="CURRENT BS · RECHECK_REQUIRED · data belum fresh; READY tidak dikonfirmasi.";
      return;
    }
    const member=packet.bs?.current_reconciliation_member;
    const membership=member===true ? "tercatat di reconciliation"
      : member===false ? "tidak ada di reconciliation" : "membership DATA_UNAVAILABLE";
    output.textContent="CURRENT BS ("+milestoneDate(packet.bs.source_evaluated_at)+") · "
      +membership+" · plan "+String(packet.bs?.current_plan||"DATA_UNAVAILABLE")
      +" (ketersediaan ≠ READY) · canonical READY/PAPER belum diverifikasi dalam modal histori.";
  }catch(_){
    if(seq===primarySonarDialogSeq && primarySonarSelection?.symbol===symbol)
      output.textContent="CURRENT BS · RECHECK_REQUIRED · status READY belum dapat diverifikasi.";
  }
}
function openPrimarySonarSummary(row){
 const symbol=String(row?.symbol||"").toUpperCase();
 if(!/^[A-Z0-9]+USDT$/.test(symbol))return;
 const dialog=$("primarySonarDialog");
 if(!dialog)return;
 const seq=++primarySonarDialogSeq;
 primarySonarSelection={symbol,row,source:"PRIMARY4",seq};
   $("primarySonarDialogTitle").textContent=symbol.replace(/USDT$/," / USDT")+" · Detail Kandidat & Riwayat Sonar";
  const detailFacts=$("primarySonarDetailFacts");
  if(detailFacts)detailFacts.innerHTML=primaryDetailFactsHtml(row);
  $("primarySonarStatus").textContent="Membaca bukti historis yang tersedia…";
 $("primarySonarMilestones").textContent="Memuat ringkasan…";
 $("primarySonarConclusion").textContent="Kelayakan entry saat ini belum diverifikasi.";
 $("primarySonarCurrentStatus").textContent="CURRENT BS · RECHECK_REQUIRED · memuat snapshot terbaru…";
 void loadPrimarySonarCurrentStatus(symbol,seq);
 $("primarySonarDetailBtn").disabled=false;
 $("primarySonarRefreshBtn").disabled=true;
 if(!dialog.open)dialog.showModal();
 primarySonarEvidence(symbol).then(evidence=>{
  if(seq===primarySonarDialogSeq&&dialog.open)renderPrimarySonarDialog(evidence);
 }).catch(()=>{
  if(seq===primarySonarDialogSeq&&dialog.open){
   $("primarySonarStatus").textContent="Bukti jurnal tidak dapat diverifikasi.";
   $("primarySonarMilestones").textContent="Histori belum tersedia.";
   $("primarySonarConclusion").textContent="Tidak ada keputusan entry dari data yang gagal diverifikasi.";
   $("primarySonarRefreshBtn").disabled=false;
  }
 });
}
function closePrimarySonarDialog(){
 ++primarySonarDialogSeq;
 $("primarySonarDialog")?.close();
}
function refreshPrimarySonarDialog(){
 const selected=primarySonarSelection;
 if(!selected)return;
 const seq=++primarySonarDialogSeq;
 $("primarySonarRefreshBtn").disabled=true;
 $("primarySonarStatus").textContent="Memperbarui data historis… bukan analisis SOP.";
 Promise.all([
  primarySonarEvidence(selected.symbol,true),
  fetch("/api/v2/candidate-workspace/"+encodeURIComponent(selected.symbol),
    {cache:"no-store"}).then(async response=>{
      if(!response.ok)throw new Error("CURRENT_CONTEXT_HTTP_"+response.status);
      const packet=await response.json();
      if(packet.symbol!==selected.symbol||packet.ui?.execution_effect!=="NONE")
        throw new Error("CURRENT_CONTEXT_NOT_VERIFIED");
      return packet;
    })
 ]).then(([evidence,context])=>{
  if(seq===primarySonarDialogSeq&&$("primarySonarDialog")?.open){
   renderPrimarySonarDialog(evidence);
   const member=context.bs?.current_reconciliation_member;
   $("primarySonarStatus").textContent+=" · konteks terkini diperbarui (reconciliation: "+
     (member===true?"terdaftar":member===false?"tidak terdaftar":"belum terverifikasi")+
     "). Tidak membuat sinyal.";
  }
 }).catch(()=>{
  if(seq===primarySonarDialogSeq&&$("primarySonarDialog")?.open){
   $("primarySonarStatus").textContent="Pembaruan data gagal; tidak menghasilkan sinyal.";
   $("primarySonarRefreshBtn").disabled=false;
  }
 });
}
function lifecycleTfText(row, name) {
  const x = row?.current_structure?.timeframes?.[name] || {};
  const bits = [x.latest_high_label, x.latest_low_label, x.last_event_kind, x.last_event_direction].filter(Boolean);
  if (x.status === "EXACT_CURRENT_OBSERVATIONAL" && x.observation_only === true && x.decision_authority === "NONE") return (bits.join("/") || "closed candle verified") + " · OBS ONLY";
  if (x.status === "EXACT_CURRENT" && bits.length) return bits.join("/");
  if (x.availability === "STALE") return "STALE · " + (x.reason || "M10 stale");
  return "UNAVAILABLE · " + (x.reason || "M10 not published");
}
function lifecycleLaneText(row, lane) {
  const tfs = lane === "SWING" ? ["1w","1d","4h"] : lane === "INTRADAY" ? ["4h","1h","15m"] : ["15m","5m","1m"];
  return tfs.map(tf => tf.toUpperCase() + " " + lifecycleTfText(row, tf)).join(" · ");
}
function lifecycleSrText(row) {
  const source = row?.current_structure || {};
  const sr = source?.support_resistance || {};
  const readiness = source?.execution_readiness || {};
  if (source.status !== "EXACT_CURRENT_M10_STRUCTURE") return "UNAVAILABLE · exact-current M10 structure";
  const room = Number(sr.nearest_resistance_room_pct);
  const roomText = Number.isFinite(room) ? room.toFixed(2) + "%" : "—";
  return ["room " + roomText,
    sr.inside_active_resistance === true ? "inside resistance" : "outside active resistance",
    sr.resistance_gate_state || "resistance gate —",
    readiness.resistance_breakout_accepted === true ? "breakout/retest accepted" : "breakout/retest not accepted",
    readiness.state || "execution —"].join(" · ");
}
function lifecycleSonarText(row) {
  const sonar = row?.sonar_context || {};
  if (!String(sonar.status || "").includes("EXACT_CURRENT_OPPORTUNITY")) return "INTERNAL UNAVAILABLE · EXTERNAL UNAVAILABLE";
  const internal = sonar?.internal || {};
  const external = sonar?.external || {};
  const i = internal.state || internal.sonar_state || internal.activity_state || "UNAVAILABLE";
  const extState = external?.state || {};
  const e = extState.event_type
    ? [extState.event_type, extState.dominant_side, extState.dominant_pct != null ? extState.dominant_pct + "%" : null].filter(Boolean).join("/")
    : (Array.isArray(external.sources) && external.sources.length ? external.sources.join("+") : "UNAVAILABLE");
  return "INTERNAL " + i + " · EXTERNAL " + e + " · " + String(sonar.freshness || "UNAVAILABLE");
}
function lifecycleRsText(row) {
  const rs = row?.relative_strength_vs_btc || {};
  if (rs.status !== "EXACT_OPPORTUNITY_OBSERVATIONAL") return "UNAVAILABLE · exact-opportunity RS";
  const pp = (v) => Number.isFinite(Number(v)) ? (Number(v) >= 0 ? "+" : "") + Number(v).toFixed(2) + "pp" : "—";
  return "1H " + pp(rs.rs_1h_pp) + " · 4H " + pp(rs.rs_4h_pp) + " · 24H " + pp(rs.rs_24h_pp) + " · observational";
}
function lifecycleQualificationText(row) {
  const q = row?.current_qualification || {};
  if (q.status === "EXACT_CURRENT_M19_QUALIFICATION")
    return (q.qualification_status || "UNAVAILABLE") + " · " + (q.entry_policy_status || "entry policy —") + " · gen " + (q.generation_id || "—");
  if (q.status === "EXACT_CURRENT_M19_WAIT_NO_ACTIVE_GENERATION")
    return (q.qualification_status || "WAIT") + " · " + (q.entry_policy_status || "entry policy —") + " · NO ACTIVE GENERATION";
  return "UNAVAILABLE · " + (q.reason || "exact-current M19 not verified");
}
function lifecycleFreshnessText(row) {
  const f = row?.lifecycle_freshness || {};
  const structureAt = f.structure_as_of ? localTime(f.structure_as_of) : "—";
  const qualAt = f.qualification_as_of ? localTime(f.qualification_as_of) : "—";
  return (f.status || "UNAVAILABLE") + " · structure " + structureAt + " · qualification " + qualAt;
}
function lifecycleHistoryText(row) {
  const events = Array.isArray(row?.history_timeline) ? row.history_timeline : [];
  if (!events.length) return "NONE";
  return events.map(event => {
    const when = event.observed_at ? localTime(event.observed_at) : "time —";
    if (event.kind === "STAGE") return when + " · STAGE " + (event.previous || "—") + "→" + (event.label || "—");
    return when + " · " + (event.label || event.kind || "HISTORY") + (event.same_current_opportunity === false ? " · OLD OPPORTUNITY" : "");
  }).join(" | ");
}
function lifecycleRadarBriefFacts(row) {
  const sources = Array.isArray(row?.source_membership) && row.source_membership.length ? row.source_membership.join(" · ") : "UNAVAILABLE";
  const sourceFirst = row?.source_first_seen || {};
  const firstBySource = Object.entries(sourceFirst).map(([source, at]) => source + " " + localTime(at)).join(" · ") || "UNAVAILABLE";
  const first = row?.first_seen_at ? localTime(row.first_seen_at) + " · " + (row.first_seen_scope || "scope unavailable") : "UNAVAILABLE";
  return '<div><dt>FIRST SEEN (BS)</dt><dd>' + safeText(first) + '</dd></div>'
    + '<div><dt>SOURCE FIRST SEEN</dt><dd>' + safeText(firstBySource) + '</dd></div>'
    + '<div><dt>SOURCE MEMBERSHIP</dt><dd>' + safeText(sources) + '</dd></div>'
    + '<div><dt>OPPORTUNITY / EPISODE</dt><dd>' + safeText((row?.opportunity_id || "UNAVAILABLE") + " / " + (row?.episode_index ?? "—")) + '</dd></div>';
}
function lifecycleRadarExtraFacts(row) {
  const stage = row?.movement_stage_current || ("UNAVAILABLE · " + (row?.movement_stage_reason || "source not published"));
  const ready = row?.canonical_ready === true ? "YES · CANONICAL" : "NO";
  return '<div><dt>SWING · 1W / 1D / 4H</dt><dd>' + safeText(lifecycleLaneText(row, "SWING")) + '</dd></div>'
    + '<div><dt>INTRADAY · 4H / 1H / 15M</dt><dd>' + safeText(lifecycleLaneText(row, "INTRADAY")) + '</dd></div>'
    + '<div><dt>FAST · 15M / 5M / 1M</dt><dd>' + safeText(lifecycleLaneText(row, "FAST")) + '</dd></div>'
    + '<div><dt>S/R · BREAKOUT / RETEST</dt><dd>' + safeText(lifecycleSrText(row)) + '</dd></div>'
    + '<div><dt>SONAR INTERNAL / EXTERNAL</dt><dd>' + safeText(lifecycleSonarText(row)) + '</dd></div>'
    + '<div><dt>RS VS BTC</dt><dd>' + safeText(lifecycleRsText(row)) + '</dd></div>'
    + '<div><dt>MOVEMENT STAGE</dt><dd>' + safeText(stage) + '</dd></div>'
    + '<div><dt>SMC PATTERN</dt><dd>' + safeText(row?.patterns_status === "AVAILABLE" && Array.isArray(row?.patterns) && row.patterns.length ? row.patterns.map(p => p.label).filter(Boolean).join(" · ") : "UNAVAILABLE · source not published") + '</dd></div>'
    + '<div><dt>CURRENT QUALIFICATION</dt><dd>' + safeText(lifecycleQualificationText(row)) + '</dd></div>'
    + '<div><dt>READY</dt><dd>' + safeText(ready) + '</dd></div>'
    + '<div><dt>FRESHNESS / AS-OF</dt><dd>' + safeText(lifecycleFreshnessText(row)) + '</dd></div>'
    + '<div class="lifecycle-history"><dt>HISTORY TIMELINE</dt><dd>' + safeText(lifecycleHistoryText(row)) + ' · historical only, not current confirmation</dd></div>';
}
function lifecycleRadarFacts(row) {
  return lifecycleRadarBriefFacts(row) + lifecycleRadarExtraFacts(row);
}

function primaryMtfBriefFacts(row) {
  const m = row?.mtf_presentation || {};
  const s = row?.current_structure || {};
  const change = (tf) => {
    const n = Number(m.returns_pct?.[tf]);
    return Number.isFinite(n) ? (n > 0 ? "+" : "") + n.toFixed(2) + "%" : "—";
  };
  const tf = (name) => {
    const x = s?.timeframes?.[name] || {};
    const bits = [
      x.latest_high_label,
      x.latest_low_label,
      x.last_event_kind,
      x.last_event_direction,
    ].filter(Boolean);
    if (x.status === "EXACT_CURRENT_OBSERVATIONAL" && x.observation_only === true && x.decision_authority === "NONE") return (bits.join(" / ") || "closed candle verified") + " · OBS ONLY";
    if (x.status === "EXACT_CURRENT" && bits.length) return bits.join(" / ");
    if (x.availability === "STALE") return "STALE · " + (x.reason || "M10 timeframe stale");
    return "UNAVAILABLE · " + (x.reason || "M10 timeframe not published");
  };
  const returns = m.status === "VERIFIED_RETURNS_ONLY"
    ? '<div><dt>RETURN OBS · 24H / 4H / 1H</dt><dd>'
      + safeText(change("24h") + " / " + change("4h") + " / " + change("1h")) + '</dd></div>'
      + '<div><dt>RETURN OBS · 15M / 5M</dt><dd>'
      + safeText(change("15m") + " / " + change("5m")) + '</dd></div>'
    : '<div><dt>RETURN OBS</dt><dd>UNAVAILABLE · verified closed-candle returns missing</dd></div>';
  const exactStructure = s.status === "EXACT_CURRENT_M10_STRUCTURE"
    ? '<div><dt>HTF M10 · 1D</dt><dd>' + safeText(tf("1d")) + '</dd></div>'
      + '<div><dt>HTF M10 · 4H</dt><dd>' + safeText(tf("4h")) + '</dd></div>'
      + '<div><dt>HTF M10 · 1H</dt><dd>' + safeText(tf("1h")) + '</dd></div>'
      + '<div><dt>LTF M10 · 15M</dt><dd>' + safeText(tf("15m")) + '</dd></div>'
      + '<div><dt>LTF M10 · 5M</dt><dd>' + safeText(tf("5m")) + '</dd></div>'
    : '<div><dt>STRUCTURE M10</dt><dd>UNAVAILABLE · exact-current identity not verified</dd></div>';
  return returns + exactStructure;
}
function primaryMtfExtraFacts(row) {
  const s = row?.current_structure || {};
  const q = row?.current_qualification || {};
  const tf = (name) => {
    const x = s?.timeframes?.[name] || {};
    const bits = [
      x.latest_high_label,
      x.latest_low_label,
      x.last_event_kind,
      x.last_event_direction,
    ].filter(Boolean);
    if (x.status === "EXACT_CURRENT_OBSERVATIONAL" && x.observation_only === true && x.decision_authority === "NONE") return (bits.join(" / ") || "closed candle verified") + " · OBS ONLY";
    if (x.status === "EXACT_CURRENT" && bits.length) return bits.join(" / ");
    if (x.availability === "STALE") return "STALE · " + (x.reason || "M10 timeframe stale");
    return "UNAVAILABLE · " + (x.reason || "M10 timeframe not published");
  };
  const laneGap = s.status === "EXACT_CURRENT_M10_STRUCTURE"
    ? '<div><dt>' + safeText(["1w","1m"].some(k => s?.timeframes?.[k]?.status === "EXACT_CURRENT_OBSERVATIONAL") ? "LANE OBS · 1W / 1M" : "LANE GAP · 1W / 1M") + '</dt><dd>' + safeText(tf("1w") + " · " + tf("1m")) + '</dd></div>'
    : '';
  const exactQualification = q.status === "EXACT_CURRENT_M19_QUALIFICATION"
    ? '<div><dt>QUALIFICATION M19</dt><dd>'
      + safeText((q.qualification_status || "UNAVAILABLE") + " · execution " + (q.entry_execution_readiness?.state || "UNAVAILABLE")) + '</dd></div>'
    : '<div><dt>QUALIFICATION M19</dt><dd>UNAVAILABLE · exact M14/M19 generation not verified</dd></div>';
  return laneGap + exactQualification;
}
function primaryMtfFacts(row) {
  return primaryMtfBriefFacts(row) + primaryMtfExtraFacts(row);
}
function primaryDetailFactsHtml(row) {
  const op = operationalExplanation(row);
  const smc = row?.patterns_status === "AVAILABLE" && Array.isArray(row?.patterns) && row.patterns.length ? row.patterns.map(p => p.label).filter(Boolean).join(" · ") : "UNAVAILABLE · source not published";
  const lane = row.canonical_lane_source === "CURRENT_BS_EXACT_GENERATION" && row.canonical_lane ? row.canonical_lane : "UNCLASSIFIED";
  const native = row.native_watch_status === "EXACT_CURRENT_OWNER_WATCH_ONLY" && row.native_pattern_lane_watch
    ? '<div><dt>POLA NATIVE · PANTAU</dt><dd>' + safeText((row.native_pattern_lane_watch.pattern_evidence || []).filter(p => p?.status === "CONFIRMED").map(p => p.label + " · " + p.timeframe).join(" · ") || "—") + '</dd></div>'
    : '';
  const history = Array.isArray(row.movement_stage_history) && row.movement_stage_history.length
    ? '<div><dt>RIWAYAT TAHAP · PANTAU</dt><dd>' + safeText(row.movement_stage_history.map(e => e.stage).join(" → ")) + ' · historical, not current</dd></div>'
    : '';
  return lifecycleRadarExtraFacts(row)
    + primaryMtfExtraFacts(row)
    + '<div><dt>TAHAP PERGERAKAN</dt><dd>' + safeText(row.movement_stage_current || "UNAVAILABLE · source not published") + '</dd></div>'
    + history
    + '<div><dt>POLA SMC</dt><dd>' + safeText(smc) + '</dd></div>'
    + native
    + '<div><dt>GAYA</dt><dd>' + safeText(lane) + '</dd></div>'
    + '<div><dt>ALASAN</dt><dd>' + safeText(op.why) + '</dd></div>'
    + '<div><dt>HAMBATAN</dt><dd>' + safeText(op.blocker) + '</dd></div>'
    + '<div><dt>PEMICU</dt><dd>' + safeText(op.next) + '</dd></div>'
    + '<div><dt>KODE</dt><dd>' + safeText(op.blockerCode + " · " + op.nextCondition) + '</dd></div>';
}

function readyPlanFacts(row) {
  const plan = row?.ready_plan;
  if (!plan) return "";
  const targets = Array.isArray(plan.targets) ? plan.targets.slice(0, 3) : [];
  const tpText = targets.map(t => {
    const label = t.label || ("TP" + (t.level ?? ""));
    const net = t.net_return_pct != null ? " (net " + fmtPct(t.net_return_pct) + ")" : "";
    return label + " " + fmtPrice(t.price) + " " + fmtPct(t.return_pct) + net;
  }).join(" · ");
  const paper = plan.paper_position || {};
  const paperState = paper.position_state || "TIDAK ADA DATA PAPER";
  return `<div><dt>ENTRY · READY PLAN</dt><dd>${safeText(fmtPrice(plan.entry_reference))}</dd></div>`
    + `<div><dt>INVALIDASI</dt><dd>${safeText(fmtPrice(plan.invalid_below))}${plan.risk_pct != null ? " · risiko " + safeText(fmtPct(plan.risk_pct, 2)) : ""}</dd></div>`
    + `<div><dt>TARGET TP1–TP3</dt><dd>${safeText(tpText || "—")}</dd></div>`
    + `<div><dt>STATUS PAPER</dt><dd>${safeText(paperState)}</dd></div>`;
}

function renderPrimary4(payload) {
  const target = $("primary4Grid");
  if (!target) return;
  target.replaceChildren();
  const selection = payload?.candidate_reconciliation?.selection || {};
  const macroView = macroPresentationContext(payload);
  // Preserve authoritative M37 slot numbers; never fill empty slots with WATCH rows.
  const filledSlots = [];
  for (let slot = 1; slot <= 4; slot += 1) {
    const row = primaryRowForSlot(payload, slot);
    if (row) filledSlots.push({ slot, row });
  }
  if (!filledSlots.length) {
    const empty = document.createElement("div");
    empty.className = "primary-empty";
    empty.textContent = "Belum ada kandidat prioritas yang memenuhi syarat saat ini.";
    target.appendChild(empty);
  }

  for (const { slot, row } of filledSlots) {
    const card = document.createElement("article");
    card.className = "primary-candidate-card";
    if (!quickLensMatches(row, payload)) card.classList.add("lens-dim");
    const presentation = primaryTradeabilityPresentation(row, payload);
    const disposition = presentation.label;
    const op = operationalExplanation(row);
    card.innerHTML = `
      <div class="primary-card-top">
        <span class="primary-slot">#${slot}</span>
        <span class="primary-disposition ${presentation.className}">${safeText(disposition)}</span>
      </div>
      <div class="primary-symbol">${safeText(row.symbol)}</div>
      <div class="primary-source-line">${safeText(reconciliationSources(row))}</div>
      <dl class="primary-facts operational-facts">
        ${lifecycleRadarBriefFacts(row)}
        ${readyPlanFacts(row)}
        ${primaryMtfBriefFacts(row)}
      </dl>
      <div class="primary-card-footer">
        <div class="primary-card-actions">
          <button class="btn mini primary-arm-alert" type="button">${blockerAlertSpec(row) ? "PASANG ALARM" : "ALARM TIDAK TERSEDIA"}</button>
          <button class="btn mini primary-open-candidate" type="button">LIHAT DETAIL</button>
        </div>
      </div>`;
    const sonarBadge = document.createElement("div");
    sonarBadge.className = "primary-sonar-step";
    sonarBadge.dataset.sonarStepSymbol = row.symbol;
    sonarBadge.textContent = "Memeriksa bukti Sonar…";
    card.querySelector(".primary-source-line")?.insertAdjacentElement("afterend",sonarBadge);
    attachPrimarySonarBadge(row.symbol,sonarBadge);
    const macroLine = document.createElement("div");
    macroLine.className = "primary-macro-line " + macroView.tone;
    macroLine.textContent = macroView.label;
    macroLine.title = "Konteks macro hanya untuk tampilan; tidak mengubah prioritas, hambatan, alarm, atau READY.";
    card.querySelector(".primary-source-line")?.insertAdjacentElement("afterend", macroLine);

    const alertSpec = blockerAlertSpec(row);
    const alertButton = card.querySelector(".primary-arm-alert");
    if (alertButton) {
      if (!alertSpec) {
        alertButton.disabled = true;
        alertButton.title = "Tidak ada blocker current yang bisa dipetakan secara aman.";
      } else {
        const known = state.blockerAlerts.get(alertSpec.id);
        if (known && ["QUEUED", "ARMED"].includes(known.state)) {
          alertButton.disabled = true;
          alertButton.textContent = known.state === "ARMED" ? "SERVER ARMED" : "SERVER QUEUED";
          alertButton.title = known.serverEval
            ? "Server eval: " + known.serverEval + " · Telegram: " + (known.telegram || "EVENT ONLY · WAIT")
            : "Server queued · Telegram hanya setelah event benar-benar trigger.";
        } else {
          alertButton.title = `${BLOCKER_ALERT_PRESETS[alertSpec.expected_blocker_code]} · Telegram hanya saat event benar-benar trigger.`;
          alertButton.addEventListener("click", () => void armBlockerAlert(row, alertButton));
        }
      }
    }
    card.querySelector(".primary-open-candidate")?.addEventListener("click", () => openPrimarySonarSummary(row));
    target.appendChild(card);
  }

  const status = $("reconciliationStripStatus");
  if (status) status.textContent =
    `${selection.selected_count ?? 0}/4 prioritas · ${selection.eligible_count ?? 0} memenuhi syarat · pemeriksaan kelengkapan ${selection.omitted_without_reason_count === 0 ? "PASS" : "FAIL"}`;
  const nativeStatus = $("reconciliationNativeWatchStatus");
  if (nativeStatus) {
    // Only source-validated, exact-current original-owner WATCH packets.
    // This line does not change Primary-4 selection or the 16 secondary rows.
    const nativeRows = reconciliationRows(payload).filter(row =>
      row?.native_watch_status === "EXACT_CURRENT_OWNER_WATCH_ONLY"
      && row?.native_pattern_lane_watch && typeof row.symbol === "string");
    const symbols = nativeRows.map(row => row.symbol).sort();
    nativeStatus.textContent = symbols.length
      ? `Native Pattern/Lane WATCH current (${symbols.length}): ${symbols.join(" · ")} · observational, NOT READY · Stage current unchanged`
      : "Native Pattern/Lane WATCH current: 0 · no exact-current owner evidence · NOT READY";
  }
}

function reconciliationGroup(row) {
  const disposition = String(row?.current_disposition || "");
  if (disposition === "REENTRY_WATCH") return "REENTRY";
  if (disposition === "CAPTURED_BUT_EXTENDED") return "CAPTURED";
  if (["CURRENTLY_INVALID", "STALE_OR_SUPERSEDED", "HISTORY_ONLY"].includes(disposition)) return "NOT NOW";
  return "WATCH";
}

function updateWatchCandidateViewport() {
  // Limit the mobile Watch list to four *actual* card heights, not four records.
  // The existing maximum of 16 cards remains available by internal scrolling.
  const target = $("reconciliationGroupRows");
  const panel = $("secondaryWatchDetails");
  if (!target || !panel) return;
  const cards = Array.from(target.children).filter(node => node.className === "reconciliation-mini-row");
  const mobile = window.matchMedia("(max-width: 680px)").matches;
  const scrollable = mobile && cards.length > 4;
  target.classList.toggle("watch-four-card-scroll", scrollable);
  const hint = $("watchListScrollHint");
  if (hint) hint.hidden = !scrollable;
  if (!scrollable || !panel.open) {
    target.style.maxHeight = "";
    return;
  }
  const top = target.getBoundingClientRect().top;
  const fourthBottom = cards[3].getBoundingClientRect().bottom;
  const exactFourCardHeight = Math.ceil(fourthBottom - top);
  if (exactFourCardHeight > 0 && Number.isFinite(exactFourCardHeight)) {
    target.style.maxHeight = exactFourCardHeight + "px";
  }
}

function renderReconciliationGroups(payload) {
  const target = $("reconciliationGroupRows");
  if (!target) return;
  const rows = reconciliationRows(payload)
    .filter(row => row?.included_in_primary_4 !== true)
    .filter(row => quickLensMatches(row, payload))
    .sort((a, b) => {
      const order = {"REENTRY": 0, "WATCH": 1, "CAPTURED": 2, "NOT NOW": 3};
      const delta = order[reconciliationGroup(a)] - order[reconciliationGroup(b)];
      return delta || String(a.symbol || "").localeCompare(String(b.symbol || ""));
    })
    .slice(0, 16);

  // Candidate cards stay directly visible. Four outer sections own the collapses.
  target.replaceChildren();
  rows.forEach(row => {
    const item = document.createElement("button");
    item.type = "button";
    item.className = "reconciliation-mini-row";
    const op = operationalExplanation(row);
    const presentation = operatorReconciliationDisposition(row, payload);
    item.innerHTML = `
      <span class="reconciliation-group">${safeText(({WATCH:"Dipantau · WATCH",REENTRY:"Entry Ulang · REENTRY",CAPTURED:"Sudah Bergerak · CAPTURED","NOT NOW":"Belum Layak · NOT NOW"}[reconciliationGroup(row)] || reconciliationGroup(row)))}</span>
      <strong>${safeText(row.symbol)}</strong>
      <span>${safeText(presentation.label)}</span>
      <dl class="reconciliation-lifecycle-facts">${lifecycleRadarFacts(row)}</dl>
      <small><b>ALASAN / WHY</b> ${safeText(op.why)}</small>
      <small><b>HAMBATAN / BLOCKER</b> ${safeText(op.blocker)}</small>
      <small><b>PEMICU / NEXT</b> ${safeText(op.next)}</small>`;
    item.title = `WHY: ${op.why}\nBLOCKER: ${op.blocker}\nNEXT: ${op.next}`;
    item.addEventListener("click", () => openCandidateWorkspace(row, "RECONCILIATION_" + reconciliationGroup(row).replace(" ", "_")));
    target.appendChild(item);
  });
  if (!rows.length) {
    const empty = document.createElement("div");
    empty.className = "primary-empty";
    empty.textContent = state.quickLenses.size ? "Tidak ada kandidat lain yang cocok dengan Filter Cepat." : "Belum ada kandidat tambahan untuk ditampilkan.";
    target.appendChild(empty);
  }
  if (typeof window !== "undefined") {
    window.requestAnimationFrame(updateWatchCandidateViewport);
  }
}

function renderLiveFunnel(payload) {
  renderSessionPrior(payload);
  renderQuickLensState();
  renderPrimary4(payload);
  renderReconciliationGroups(payload);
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
  const value = String(text || "");
  if (!value) return false;
  try {
    if (!navigator.clipboard?.writeText) throw new Error("CLIPBOARD_UNAVAILABLE");
    await navigator.clipboard.writeText(value);
    showToast("Copied");
    return true;
  } catch (_) {
    // document.execCommand() may be denied and returns false without throwing.
    // Never claim copy success unless the fallback explicitly succeeded.
    let copied = false;
    const el = document.createElement("textarea");
    el.value = value;
    el.readOnly = true;
    el.style.position = "fixed";
    el.style.opacity = "0";
    document.body.appendChild(el);
    try {
      el.select();
      copied = document.execCommand("copy") === true;
    } catch (_) {
      copied = false;
    } finally {
      el.remove();
    }
    if (copied) {
      showToast("Copied");
      return true;
    }
    showToast("Clipboard unavailable · salin manual", 3500);
    if (typeof window.prompt === "function") {
      window.prompt("Pilih teks dan salin manual", value);
    }
    return false;
  }
}

function showToast(msg, duration=1400) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => el.classList.remove("show"), duration);
}

function updateAutoRefreshStatus() {
  const el = $("autoRefreshStatus");
  if (!el) return;
  const remaining = Math.max(0, Math.ceil((nextRefreshAt - Date.now()) / 1000));
  el.textContent = `Auto ${state.payload ? "30s" : "5s recovery"} · next ${remaining}s · Unified BS`;
}

function scheduleAutoRefresh() {
  clearTimeout(autoRefreshTimer);
  // Fail-closed API outages are checked sooner, never busy-looped.
  const interval = state.payload ? AUTO_REFRESH_MS : LIVE_ROOT_RECOVERY_REFRESH_MS;
  nextRefreshAt = Date.now() + interval;
  updateAutoRefreshStatus();
  autoRefreshTimer = setTimeout(async () => {
    await loadData(false);
    scheduleAutoRefresh();
  }, interval);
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
    `Status: ${economicPositionLabel(s)}`,
    `Lifecycle: ${statusLabel(s.lifecycle_state)}`,
    `Exposure: realized ${Math.round(Number(s.paper_position_accounting?.realized_fraction || 0) * 100)}% · remaining ${Math.round(Number(s.paper_position_accounting?.remaining_fraction ?? 1) * 100)}%`,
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
    "SIGNAL DEV — ECONOMIC ACTIVE POSITIONS",
    `Rows: ${rows.length}`,
    ""
  ];
  rows.forEach((s, i) => lines.push(activeSignalText(s, i + 1), ""));
  if (!rows.length) lines.push("Tidak ada economic active position.");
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
      openCandidateWorkspace(row, "SONAR_CURRENT_PULSE");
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
    if (state.payload) {
      renderHorizonDecisionModel(state.payload);
      renderDecisionBoard(state.payload);
    }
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


let recentSonarRefreshInFlight = false;

function recentStrongGate(row) {
  const plan = activePlanForSymbol(row?.symbol);
  if (planHasValidGeometry(plan) && isCapitalActiveState(plan.position_state)) {
    return { label: "ACTIVE POSITION · NO DUPLICATE ENTRY", className: "open-position" };
  }

  const candidate = rotationCandidateForSymbol(row?.symbol);
  if (candidate) {
    const blocker = rootBlocker(candidate);
    if (blocker?.code) {
      return {
        label: `ENTRY GATE BLOCKED · ${blockerPhase(blocker)} ${blockerText(blocker.code)}`,
        className: "blocked"
      };
    }
    return {
      label: `CURRENT BS CANDIDATE · ${bsDevLabel(candidate)}`,
      className: "blocked"
    };
  }

  return {
    label: "DETECTED · NO CURRENT BS CANDIDATE",
    className: "observational"
  };
}

function renderRecentStrongSonar(payload) {
  state.recentSonarPayload = payload;
  const tbody = $("recentSonarRows");
  const status = $("recentSonarStatus");
  if (!tbody || !status) return;

  const rows = payload?.rows || [];
  tbody.replaceChildren();

  rows.forEach((row, index) => {
    const gate = recentStrongGate(row);
    const tr = document.createElement("tr");
    if (state.selected?.symbol === row.symbol) tr.classList.add("selected");
    tr.innerHTML = `
      <td>${index + 1}</td>
      <td class="coin">${row.symbol || "—"}</td>
      <td><span class="recent-sonar-peak"><strong>${row.peak_state || "—"}</strong><span>${row.peak_score ?? "—"}</span><span>${row.peak_pulse_label || ""}</span></span></td>
      <td>${localTime(row.peak_detected_at)}</td>
      <td><span class="recent-sonar-now"><strong>${row.current_state || "NO CURRENT"}</strong><span>${row.current_score ?? "—"}</span></span></td>
      <td><span class="recent-sonar-gate ${gate.className}">${gate.label}</span></td>
    `;
    tr.title = `${row.symbol || "—"} · peak ${row.peak_state || "—"} ${row.peak_score ?? "—"} · detection history only`;
    tr.addEventListener("click", () => openCandidateWorkspace(row, "SONAR_RECENT_STRONG"));
    tbody.appendChild(tr);
  });

  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="loading">Belum ada recent strong detection di bounded memory.</td></tr>';
  }

  const sourceTime = payload?.source_evaluated_at ? localTime(payload.source_evaluated_at) : "—";
  status.textContent = `${rows.length} shown · ${payload?.window_hours ?? 24}h memory · peak ≥${payload?.min_peak_score ?? 44} · excludes Current Top 8 · ${sourceTime}`;
}

async function loadLiveRecentStrong() {
  if (recentSonarRefreshInFlight) return;
  recentSonarRefreshInFlight = true;
  try {
    const response = await fetch(
      "/api/v2/sonar/recent-strong?limit=12&min_peak_score=44&exclude_current_top=true",
      { cache: "no-store" }
    );
    if (!response.ok) throw new Error("recent sonar unavailable");
    renderRecentStrongSonar(await response.json());
    if (state.selected?.external && state.selected.source === "SONAR_RECENT_STRONG") renderSelectedDetail();
  } catch (_) {
    const tbody = $("recentSonarRows");
    const status = $("recentSonarStatus");
    if (tbody) tbody.innerHTML = '<tr><td colspan="6" class="loading">Recent Strong sementara tidak tersedia.</td></tr>';
    if (status) status.textContent = "Recent Strong unavailable · Current Pulse tetap aktif";
  } finally {
    recentSonarRefreshInFlight = false;
  }
}


let liveMarketMoverRefreshInFlight = false;
let liveMarketMoverTimer = null;
let liveMarketMoverLastFailure = false;

async function loadLiveMarketMovers() {
  if (liveMarketMoverRefreshInFlight) return;
  if (!state.payload) {
    // Never present an independent live mover as a canonical replacement.
    state.liveMarketMoverPayload = null;
    return;
  }
  liveMarketMoverRefreshInFlight = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 6000);
  try {
    const response = await fetch("/api/v2/market-movers/live?top_n=10", {
      cache: "no-store", signal: controller.signal
    });
    if (!response.ok) throw new Error("live market movers unavailable");
    const live = await response.json();
    if (!state.payload) return; // canonical failed while request was pending
    state.liveMarketMoverPayload = live;
    liveMarketMoverLastFailure = false;
    renderMarketMovers(state.payload);
    if (
      state.selected?.external
      && (state.selected.source === "MARKET_GAINER" || state.selected.source === "MARKET_LOSER")
    ) {
      renderSelectedDetail();
    }
  } catch (_) {
    liveMarketMoverLastFailure = true;
    state.liveMarketMoverPayload = null;
    renderMarketMovers(state.payload || {});
  } finally {
    clearTimeout(timeout);
    liveMarketMoverRefreshInFlight = false;
  }
}

function scheduleLiveMarketMoverRefresh(delay) {
  clearTimeout(liveMarketMoverTimer);
  const interval = delay ?? (liveMarketMoverLastFailure
    ? MARKET_MOVER_ERROR_REFRESH_MS : MARKET_MOVER_REFRESH_MS);
  liveMarketMoverTimer = setTimeout(async () => {
    if (!document.hidden) await loadLiveMarketMovers();
    scheduleLiveMarketMoverRefresh();
  }, interval);
}


function renderMeta(payload) {
  const m = payload.metadata || {};
  const setText = (id, value) => {
    const node = $(id);
    if (node) node.textContent = value;
  };
  const setHtml = (id, value) => {
    const node = $(id);
    if (node) node.innerHTML = value;
  };

  setHtml("captured", capturedMarkup(m.captured_at_utc));
  setText("universe", m.canonical_crypto_universe ?? "—");
  setText("stage1", m.stage1_selected ?? "—");
  const stage1Pass = m.stage1_pass_rate_pct == null ? "" : ` · ${Number(m.stage1_pass_rate_pct).toFixed(1)}%`;
  setText("stage2", `${m.stage2_selected ?? "—"}${stage1Pass}`);
  const flowPass = m.flow_pass_rate_pct == null ? "" : ` · ${Number(m.flow_pass_rate_pct).toFixed(1)}%`;
  setText("flowpool", `${m.flow_qualified ?? "—"}${flowPass}`);
  setText("topn", m.top_n ?? (payload.candidates || []).length);
  setText("activeCount", payload.ui?.open_position_count ?? (payload.open_positions || []).length);
  setText("observationCount", payload.ui?.observation_active_count ?? (payload.observation_active_signals || payload.active_signals || []).length);
  const ui = payload.ui || {};
  const updating = ui.status === "UPDATING";
  const sourceAge = Number(ui.last_completed_snapshot_age_seconds);
  setText("subtitle", updating
    ? "Unified BS · UPDATING · last completed snapshot · read-only"
    : `Unified BS · ${ui.status || "UNKNOWN"} · Signal Dev / PAPER`);
  setText("bsFreshnessCompact", ui.status || "UNKNOWN");
  setText("sourceStatus", updating
    ? `UPDATING · completed source ${localTime(ui.source_evaluated_at)} · age ${Math.round(sourceAge)}s / 600s · bukan sinyal baru`
    : (ui.source_evaluated_at
      ? `source ${localTime(ui.source_evaluated_at)}`
      : (ui.message || "source —")));
  for (const id of ["copyTopBtn", "copyActiveBtn"]) {
    const button = $(id);
    if (button) button.disabled = updating;
  }
  setText("servedAt", `UI served: ${localTime(payload.ui?.served_at_utc)}`);
  renderMarketReference(payload);
}

function effectiveMarketMovers(payload) {
  const live = state.liveMarketMoverPayload?.market_movers;
  const freshness = live?.freshness || {};
  if (live?.model && freshness.ready && !freshness.stale) return live;
  return payload?.market_movers || {};
}

function moverWindowData(payload, windowName) {
  const movers = effectiveMarketMovers(payload);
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
  tbody.replaceChildren();
  const visible = (rows || []).slice(0, 10);
  visible.forEach((row, index) => {
    const tr = document.createElement("tr");
    const symbol = copyCoinSymbol(row?.symbol);
    const safeSymbol = symbol.replace(/[^A-Z0-9]/g, "");
    tr.innerHTML = `
      <td>${moverRank(row, side, windowName) ?? (index + 1)}</td>
      <td class="coin"><span class="mover-symbol">${safeSymbol || "—"}</span><button class="btn mini icon-only mover-copy-one" type="button" title="Copy ${safeSymbol}" aria-label="Copy ${safeSymbol}">⧉</button></td>
      <td class="${pctClass(row.change_1h_pct)}">${fmtPct(row.change_1h_pct)}</td>
      <td class="${pctClass(row.change_4h_pct)}">${fmtPct(row.change_4h_pct)}</td>
      <td class="${pctClass(row.change_24h_pct)}">${fmtPct(row.change_24h_pct)}</td>
    `;
    tr.title = `${row.window_alignment || "PARTIAL WINDOW DATA"} · observational only`;
    if (state.selected?.symbol === row.symbol) tr.classList.add("selected");
    tr.addEventListener("click", () => {
      openCandidateWorkspace(row, side === "gainer" ? "MARKET_GAINER" : "MARKET_LOSER");
    });
    const copyOne = tr.querySelector(".mover-copy-one");
    copyOne?.addEventListener("click", (ev) => {
      ev.stopPropagation();
      copyText(symbol);
    });
    tbody.appendChild(tr);
  });
  if (!visible.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="loading">Window belum tersedia.</td></tr>';
  }
}

// Use currently visible per-horizon symbols only. If clipboard permission
// is denied, offer a manual copy dialog and never report false success.
async function copyMoverSymbols(symbols, label) {
  const text = (Array.isArray(symbols) ? symbols : [])
    .map(copyCoinSymbol).filter(Boolean).slice(0, 10).join("\n");
  if (!text) return false;
  try {
    if (!navigator.clipboard?.writeText) throw new Error("CLIPBOARD_UNAVAILABLE");
    await navigator.clipboard.writeText(text);
    showToast("Copied " + label);
    return true;
  } catch (_) {
    if (typeof window.prompt === "function") {
      window.prompt("Salin manual " + label + " (clipboard tidak tersedia)", text);
    }
    return false;
  }
}

function renderMarketMovers(payload) {
  const movers = effectiveMarketMovers(payload);
  const windowName = state.moverWindow || "1h";
  const selected = moverWindowData(payload, windowName);
  renderMoverSide(selected.gainers, "gainer", windowName, "gainerRows");
  renderMoverSide(selected.losers, "loser", windowName, "loserRows");

  for (const [side, control, rows, label] of [
    ["gainer", "gainerCopyAll", selected.gainers, "Top Gainers"],
    ["loser", "loserCopyAll", selected.losers, "Top Losers"]
  ]) {
    const button = $(control);
    if (!button) continue;
    const symbols = (Array.isArray(rows) ? rows : [])
      .slice(0, 10)
      .map(row => copyCoinSymbol(row?.symbol))
      .filter(Boolean);
    button.disabled = symbols.length === 0;
    button.title = `Copy ${symbols.length} nama ${label} ${windowName.toUpperCase()}`;
    button.setAttribute("aria-label", button.title);
    button.onclick = event => {
      event.stopPropagation();
      void copyMoverSymbols(symbols, label + " " + windowName.toUpperCase());
    };
  }

  document.querySelectorAll("[data-mover-window]").forEach((button) => {
    button.classList.toggle("active", button.dataset.moverWindow === windowName);
  });

  const status = $("moverStatus");
  const compact = $("marketFreshnessCompact");
  const compactDetail = $("marketFreshnessDetail");
  if (!movers.model) {
    if (status) status.textContent = !state.payload
      ? "Market Movers ditahan: canonical unavailable · tidak memakai data lama."
      : "Market Mover telemetry belum tersedia; tidak memengaruhi pipeline trading.";
    if (compact) compact.textContent = "UNAVAILABLE";
    if (compactDetail) compactDetail.textContent = "stream —";
    return;
  }
  const shortCoverage = ["1h", "4h"].map((w) => {
    const data = moverWindowData(payload, w);
    return `${w.toUpperCase()} ${data.available_count ?? 0}${data.complete ? " ✓" : ""}`;
  }).join(" · ");
  const selectedError = selected.fetch_error ? ` · ${windowName.toUpperCase()} error: ${selected.fetch_error}` : "";
  const freshness = movers.freshness || {};
  const liveActive = movers.model === "SPOT_V4_WEB_MARKET_MOVER_STREAM_V1";
  const ageText = freshness.max_event_age_ms == null ? "age —" : `age ${Math.round(Number(freshness.max_event_age_ms))}ms`;
  const transport = liveActive
    ? `LIVE WS · ${freshness.connected ? "CONNECTED" : "RECOVERING"} · ${ageText}`
    : liveMarketMoverLastFailure
      ? "PRODUCER FALLBACK · LIVE API UNAVAILABLE"
      : state.liveMarketMoverPayload
        ? "PRODUCER FALLBACK · LIVE WS STALE/BOOTSTRAP"
        : "PRODUCER SNAPSHOT";
  if (status) {
    status.textContent =
      `${transport} · ${shortCoverage} · 24H ${movers.eligible_count ?? "—"} · selected ${windowName.toUpperCase()}${selectedError} · observational only`;
  }
  if (compact) {
    compact.textContent = liveActive
      ? (freshness.connected && !freshness.stale ? "LIVE" : "RECOVERING")
      : "FALLBACK";
  }
  if (compactDetail) compactDetail.textContent = ageText;
}

// Bind operator actions once: never from the 30s Movers re-render.
document.querySelectorAll("[data-quick-lens]").forEach((button) => {
  button.addEventListener("click", () => {
    const lens = button.dataset.quickLens;
    if (!lens) return;
    if (state.quickLenses.has(lens)) state.quickLenses.delete(lens);
    else state.quickLenses.add(lens);
    renderLiveFunnel(state.payload || {});
  });
});

$("quickLensReset")?.addEventListener("click", () => {
  state.quickLenses.clear();
  renderLiveFunnel(state.payload || {});
});

// P1 navigation: native <details> preserves keyboard semantics; close on Escape/outside.
const navMenu = $("navMenu");
const navMenuTrigger = $("navMenuTrigger");
navMenu?.addEventListener("toggle", () => {
  navMenuTrigger?.setAttribute("aria-expanded", String(navMenu.open));
});
document.addEventListener("pointerdown", (event) => {
  if (navMenu?.open && !navMenu.contains(event.target)) navMenu.open = false;
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && navMenu?.open) {
    navMenu.open = false;
    navMenuTrigger?.focus();
  }
});


function rotationSourceContract(row) {
  const scope = String(row?.presentation_scope || "").toUpperCase();
  const hasCanonicalIdentity = row?.canonical_identity_available === true;
  const reserve = row?.reserve_discovery === true;
  const opportunityId = String(row?.opportunity_id || "");

  if (
    scope === "UNIFIED_OPPORTUNITY"
    && hasCanonicalIdentity
    && !reserve
    && opportunityId
  ) {
    return { valid: true, kind: "UNIFIED", className: "unified" };
  }

  if (
    scope === "FRESH_ROTATION_RESERVE"
    && !hasCanonicalIdentity
    && reserve
    && !opportunityId
  ) {
    return { valid: true, kind: "RESERVE", className: "reserve" };
  }

  return { valid: false, kind: "INVALID_SOURCE", className: "invalid" };
}

function rotationSourceRows(payload) {
  if (!Array.isArray(payload?.rotation_candidates)) return [];
  return payload.rotation_candidates
    .filter(row => row?.symbol)
    .filter(row => rotationSourceContract(row).valid);
}

function rotationSourceOrderStable(rows) {
  let previous = 0;
  for (const row of rows) {
    const rank = Number(row?.presentation_rank);
    if (!Number.isFinite(rank) || rank < previous) return false;
    previous = rank;
  }
  return true;
}

function rotationSourceProvenanceText(c) {
  const contract = rotationSourceContract(c);
  const presentationRank = Number(c?.presentation_rank);
  const sourceRank = Number(c?.source_rotation_rank ?? c?.rotation_rank);
  const sourceRankText = Number.isFinite(sourceRank) ? `SRC#${sourceRank}` : "SRC#—";
  const presentationText = Number.isFinite(presentationRank) ? `P#${presentationRank}` : "P#—";
  const identity = c?.canonical_identity_available ? "CANONICAL ID" : "NO CANONICAL ID";
  return `${contract.kind} · ${presentationText} · ${sourceRankText} · ${identity}`;
}

function renderRows(payload) {
  const tbody = $("rows");
  if (!tbody) return;
  tbody.innerHTML = "";

  const rawRows = Array.isArray(payload?.rotation_candidates) ? payload.rotation_candidates : [];
  const validRows = rotationSourceRows(payload);
  const rows = validRows.slice(0, 10);

  rows.forEach((c, idx) => {
    const contract = rotationSourceContract(c);
    const tr = document.createElement("tr");
    if (state.selected?.symbol === c.symbol) tr.classList.add("selected");

    const movement = [
      c.change_1h_pct == null ? null : `1H ${fmtPct(c.change_1h_pct)}`,
      c.change_4h_pct == null ? null : `4H ${fmtPct(c.change_4h_pct)}`,
      c.room_to_30d_high_pct == null ? null : `Room ${fmtPct(c.room_to_30d_high_pct)}`,
    ].filter(Boolean).join(" · ") || "—";

    const presentationRank = c.presentation_rank ?? (idx + 1);
    const sourceRank = c.source_rotation_rank ?? c.rotation_rank ?? "—";
    const bsGate = rootBlocker(c);
    const bsGateCaption = bsGate?.label && String(bsGate.status || "").startsWith("WAIT_")
      ? '<span class="rotation-source-sub">BS ' + safeText(String(bsGate.status).replaceAll("_", " "))
        + ' · ' + safeText(bsGate.label) + '</span>'
      : "";
    tr.dataset.presentationRank = String(presentationRank);
    tr.dataset.sourceRotationRank = String(sourceRank);
    tr.dataset.presentationScope = String(c.presentation_scope || "");
    tr.dataset.opportunityId = String(c.opportunity_id || "");

    tr.innerHTML = `
      <td>${presentationRank}</td>
      <td class="coin">${c.symbol}${resilienceBadge(c)}</td>
      <td class="score">${fmtNum(c.total_score, 1)}</td>
      <td>
        <strong>${statusLabel(c.status)}</strong>
        <span class="rotation-source-sub">${bsDevLabel(c)}</span>
        ${bsGateCaption}
        <span class="rotation-source-provenance ${contract.className}">${contract.kind} · SRC#${sourceRank}</span>
      </td>
      <td>${c.flow_state || "—"}</td>
      <td>${c.freshness_state || "—"}</td>
      <td>${movement}</td>
    `;

    const rank = presentationRank;
    tr.title = `${rotationSourceProvenanceText(c)} · PRE-SIGNAL source candidate · open Candidate Workspace`;
    tr.addEventListener("click", () => openCandidateWorkspace(c, "ROTATION_SOURCE"));
    tbody.appendChild(tr);
  });

  if (!rows.length) {
    const unavailable = rawRows.length && !validRows.length
      ? "Rotation source contract tidak valid; panel fail-closed."
      : "Belum ada Rotation Candidate.";
    tbody.innerHTML = `<tr><td colspan="7" class="loading">${unavailable}</td></tr>`;
  }

  const status = $("rotationSourceStatus");
  if (status) {
    const unified = validRows.filter(row => rotationSourceContract(row).kind === "UNIFIED").length;
    const reserve = validRows.filter(row => rotationSourceContract(row).kind === "RESERVE").length;
    const invalid = rawRows.length - validRows.length;
    const order = rotationSourceOrderStable(validRows) ? "source order preserved" : "SOURCE ORDER WARNING";
    const invalidText = invalid ? ` · ${invalid} invalid source excluded` : "";
    status.textContent = `${rows.length}/${validRows.length} shown · UNIFIED ${unified} · RESERVE ${reserve} · ${order} · PRE-SIGNAL${invalidText}`;
  }
}

function readyPendingRows(payload) {
  const openSymbols = new Set(openPositionRows(payload).map(row => row.symbol));
  return (Array.isArray(payload?.ready_pending_positions) ? payload.ready_pending_positions : [])
    .filter(row => row?.symbol)
    .filter(row => String(row.position_state || "").toUpperCase() === "READY")
    .filter(row => !openSymbols.has(row.symbol))
    .filter(planHasValidGeometry);
}



function earlyEvidenceSourceContract(row) {
  const valid = Boolean(
    row?.symbol &&
    row.attention_only === true &&
    row.decision_authority === "NONE" &&
    row.execution_effect === "NONE" &&
    row.automatic_promotion === false &&
    row.ready_mutation === false &&
    row.paper_mutation === false &&
    row.telegram_mutation === false &&
    row.be_mutation === false &&
    row.live_order_change === false
  );
  return {valid, kind: valid ? "EARLY_EVIDENCE" : "INVALID_EARLY_EVIDENCE"};
}

function earlyEvidenceRows(payload) {
  return (Array.isArray(payload?.early_evidence_candidates) ? payload.early_evidence_candidates : [])
    .filter(row => earlyEvidenceSourceContract(row).valid);
}

function earlyEvidenceForSymbol(payload, symbol) {
  const wanted = String(symbol || "").toUpperCase();
  return earlyEvidenceRows(payload).find(row => String(row.symbol || "").toUpperCase() === wanted) || null;
}

function earlyEvidencePersistent(row) {
  return Boolean(row?.external_persistence?.persistent);
}

function decisionActionForEarlyEvidence(row) {
  return {
    status: earlyEvidencePersistent(row) ? "WATCH" : "DETECTED",
    filter: "WATCH",
    className: "watch"
  };
}

function decisionEarlyEvidenceWhy(row) {
  const tokens = ["EXT↑"];
  if (earlyEvidencePersistent(row)) tokens.push("PERSIST✓");
  tokens.push(row?.current_bs_joined ? "BS✓" : "BS—");
  if (String(row?.freshness_state || "").toUpperCase() === "FRESH") tokens.push("FRESH✓");
  return tokens.slice(0,4).join(" · ");
}

function decisionEarlyEvidenceNext(row) {
  if (row?.current_bs_joined && row?.current_blocker) return "BS · " + row.current_blocker;
  return "WAIT CURRENT BS QUALIFICATION";
}

function decisionEvidenceAuthorityRank(row) {
  if (row?.kind === "EARLY_EVIDENCE") return 1;
  return 0;
}

function decisionLaneMode(plan) {
  const lane = String(plan?.lane || "").toUpperCase();
  if (lane.includes("FAST")) return "FAST";
  if (lane.includes("MEDIUM")) return "MEDIUM";
  if (lane.includes("SWING")) return "HOLD";
  return "HOLD";
}

function decisionImmediateFlow(c) {
  const taker = horizonNum(c?.taker_buy_ratio_1h, 0.5);
  const volume = horizonNum(c?.volume_accel_1h, 1);
  if (taker >= 0.5 && volume >= 1.5) return { rank: 0, label: "FLOW✓" };
  if (taker >= 0.5 || volume >= 1.5) return { rank: 1, label: "FLOW△" };
  return { rank: 2, label: "FLOW×" };
}

function decisionStructureRank(c) {
  const structure = String(c?.structure_1h || "").toUpperCase();
  if (structure.includes("BOS")) return 0;
  if (structure.includes("HL")) return 1;
  if (structure.includes("BASE")) return 2;
  return 3;
}

function decisionSonarSupport(c) {
  const sonar = currentSonarForSymbol(c?.symbol);
  const stateName = String(sonar?.sonar_state || "").toUpperCase();
  return ["IGNITION", "ARMED", "BUILDING"].some(token => stateName.includes(token));
}

function decisionFreshnessRank(value) {
  const stateName = String(value || "").toUpperCase();
  if (stateName === "FRESH") return 0;
  if (stateName === "DEVELOPING") return 1;
  if (stateName === "LATE_FRESH") return 2;
  if (stateName.includes("STALE")) return 4;
  return 3;
}

function decisionPrimaryMode(c) {
  const fast = horizonExpectedStart(c, "FAST");
  const medium = horizonExpectedStart(c, "MEDIUM");
  const hold = horizonExpectedStart(c, "HOLD");
  if (["HIGH", "MEDIUM"].includes(String(fast?.velocity || ""))) return "FAST";
  if (String(medium?.velocity || "") === "MEDIUM") return "MEDIUM";
  if (String(hold?.velocity || "") === "SLOW") return "HOLD";
  const h1 = horizonNum(c?.change_1h_pct, NaN);
  const h4 = horizonNum(c?.change_4h_pct, NaN);
  if (Number.isFinite(h1) && h1 >= 0.25) return "FAST";
  if (Number.isFinite(h4) && h4 >= 0) return "MEDIUM";
  return "HOLD";
}

function decisionCandidateModes(c, payload) {
  const tags = [];
  const fast = horizonExpectedStart(c, "FAST");
  const medium = horizonExpectedStart(c, "MEDIUM");
  const hold = horizonExpectedStart(c, "HOLD");
  if (["HIGH", "MEDIUM"].includes(String(fast?.velocity || ""))) tags.push("FAST");
  if (String(medium?.velocity || "") === "MEDIUM") tags.push("MEDIUM");
  if (String(hold?.velocity || "") === "SLOW") tags.push("HOLD");
  if (!tags.length) tags.push(decisionPrimaryMode(c));
  if (openPositionRows(payload).length) tags.push("ROTATION");
  return [...new Set(tags)];
}

function decisionExpectedStart(c, mode) {
  const effective = mode === "ROTATION" ? decisionPrimaryMode(c) : mode;
  const label = String(horizonExpectedStart(c, effective)?.label || "");
  if (effective === "FAST") {
    if (label.startsWith("15–30m")) return "15–30m";
    if (label.startsWith("30–60m")) return "30–60m";
    if (label.includes("EVIDENCE GAP")) return "UNKNOWN";
    return "BUILDING";
  }
  if (effective === "MEDIUM") {
    if (label.startsWith("2–4h")) return "2–4h";
    if (label.startsWith("4–8h")) return "4–8h";
    if (label.includes("EVIDENCE GAP")) return "UNKNOWN";
    return "BUILDING";
  }
  if (effective === "HOLD") return "8–24h";
  return "UNKNOWN";
}

function decisionStartRank(label) {
  const order = {"ACTIVE NOW":0,"<15m":1,"15–30m":2,"30–60m":3,"1–2h":4,"2–4h":5,"4–8h":6,"8–24h":7,"BUILDING":8,"UNKNOWN":9};
  return order[label] ?? 9;
}

function decisionRoomRank(c) {
  const room = horizonNum(c?.room_to_30d_high_pct, NaN);
  if (!Number.isFinite(room)) return 3;
  if (room >= 20) return 0;
  if (room >= 10) return 1;
  return 2;
}

// Exact current opportunity+generation is necessary before a "NEAR ENTRY"
// operator label. Legacy horizon/flow and symbol-only Sonar cannot grant it.
function decisionCurrentGenerationForCandidate(c, payload, nowMs=Date.now()) {
  const symbol = String(c?.symbol || "").toUpperCase();
  const opportunityId = String(c?.opportunity_id || "");
  if (!symbol || !opportunityId) return null;
  const fresh = timestamp => {
    const at = Date.parse(String(timestamp || ""));
    return Number.isFinite(at) && at <= nowMs + 60000 && nowMs - at <= 300000;
  };
  if (!fresh(payload?.ui?.source_evaluated_at)) return null;
  const candidates = Array.isArray(payload?.candidate_reconciliation?.rows)
    ? payload.candidate_reconciliation.rows : [];
  const matches = candidates.filter(row =>
    row?.symbol === symbol
    && row?.opportunity_id === opportunityId
    && typeof row?.generation_id === "string" && row.generation_id.length > 0
    && (!c?.generation_id || row.generation_id === c.generation_id)
    // Reconciliation generation can also originate from external early
    // evidence or recent historical signals. Require P2's independent
    // exact-generation canonical BS lane authority, not mere membership.
    && row?.canonical_lane_source === "CURRENT_BS_EXACT_GENERATION"
    && ["FAST","MEDIUM","SWING"].includes(row?.canonical_lane)
    && row?.identity_quality === "EXACT_OPPORTUNITY"
    && Array.isArray(row?.source_membership)
    && row.source_membership.includes("CURRENT_CANONICAL_PLAN")
    && row.current_disposition !== "STALE_OR_SUPERSEDED"
    && row.current_disposition !== "HISTORY_ONLY"
    && fresh(row.evaluated_at)
  );
  return matches.length === 1 ? matches[0] : null;
}

function decisionActionForCandidate(c, mode, currentGeneration=null) {
  const blocker = rootBlocker(c);
  const code = String(blocker?.code || "").toUpperCase();
  const gate = String(blocker?.status || "").toUpperCase();
  // MICRO_INVALIDATION_NOT_ACCEPTED is a WAIT_RETEST blocker, not an INVALID verdict.
  const terminalInvalid = ["INVALID", "INVALIDATED"].includes(gate)
    || /(?:^|_)(?:INVALID|INVALIDATED)(?:_|$)/.test(code);
  if (terminalInvalid) return {status:"INVALID",filter:"SKIP",className:"invalid"};

  const antiChase = candidateRotationStrength(c).antiChase;
  if (antiChase) return {status:"EXTENDED",filter:"SKIP",className:"extended"};

  const expected = decisionExpectedStart(c, mode);
  const immediate = decisionImmediateFlow(c);
  const ownerBlocker = currentGeneration?.operational_explanation?.blocker || {};
  const acceptedNear = currentGeneration?.current_disposition === "NEAR_ENTRY"
    && currentGeneration?.canonical_ready !== true
    && currentGeneration?.current_plan_available !== true
    && ["WAIT_RETEST","WAIT_REQUALIFICATION"].includes(gate)
    && ["WAIT_RETEST","WAIT_REQUALIFICATION"].includes(String(ownerBlocker?.code || "").toUpperCase())
    && ownerBlocker?.specific === true
    && String(blocker?.blocker_class || "").toUpperCase() !== "RESEARCH";
  if (acceptedNear && decisionStartRank(expected) <= 5 && immediate.rank <= 1) {
    return {status:"NEAR ENTRY",filter:"NEAR",className:"near-entry"};
  }

  // Strong flow without exact current generation can still warrant attention,
  // but can never be promoted to NEAR/READY.
  const rsPositive = horizonNum(c?.rs_24h_vs_btc_pct) > 0;
  const structureSupport = decisionStructureRank(c) <= 1;
  if ((immediate.rank <= 1 && (rsPositive || structureSupport)) || decisionSonarSupport(c)) {
    return {status:"WATCH",filter:"WATCH",className:"watch"};
  }
  return {status:"WAIT",filter:"WAIT",className:"wait"};
}

// P3 read-only execution guard: READY is an immutable BS/PAPER state, but
// actionability additionally requires exact current identity + executable quote.
// Missing provenance must suppress ENTRY NOW rather than guessing.
function decisionActionForReady(plan, payload, nowMs=Date.now()) {
  const wait = (reason, next) => ({status:"WAIT",filter:"WAIT",className:"wait",reason,next});
  const skip = (reason, next) => ({status:"SKIP",filter:"SKIP",className:"invalid",reason,next});
  if (String(plan?.position_state || "").toUpperCase() !== "READY" || !planHasValidGeometry(plan))
    return wait("READY PLAN / GEOMETRY UNVERIFIED", "verify current canonical plan");
  if (!plan?.symbol || !plan?.opportunity_id || !plan?.generation_id || !plan?.signal_id || !plan?.plan_hash)
    return wait("PLAN IDENTITY INCOMPLETE", "verify exact generation / plan hash");
  // Two independent current read-model collections must be present. A
  // missing/malformed OPEN feed is UNKNOWN, not proof that no position exists.
  if (!Array.isArray(payload?.open_positions) || !Array.isArray(payload?.ready_pending_positions))
    return wait("CURRENT POSITION SOURCE UNVERIFIED", "verify OPEN and READY read-model collections");
  if (payload.open_positions.some(p => p?.symbol === plan.symbol))
    return wait("ALREADY OPEN", "review existing PAPER position");
  const peers = payload.ready_pending_positions.filter(p =>
    p?.symbol === plan.symbol && String(p?.position_state || "").toUpperCase() === "READY");
  if (peers.length !== 1 || !["opportunity_id","generation_id","signal_id","plan_hash"].every(
    key => String(peers[0][key] || "") === String(plan[key] || "")))
    return wait("AMBIGUOUS PAPER READY PLAN", "verify unique exact current READY owner");
  if (plan.invalid_at || Number(plan.highest_tp_hit || 0) > 0)
    return skip("PLAN NO LONGER ENTRYABLE", "review terminal / consumed TP");

  // Require the current reconciliation owner to independently agree on the
  // same symbol, generation, signal ID and immutable plan hash.
  const reconciled = Array.isArray(payload?.candidate_reconciliation?.rows)
    ? payload.candidate_reconciliation.rows : [];
  const owners = reconciled.filter(r => r?.symbol === plan.symbol && r?.canonical_ready === true);
  const owner = owners.length === 1 ? owners[0] : null;
  if (!owner || owner.opportunity_id !== plan.opportunity_id || owner.generation_id !== plan.generation_id
      || owner.signal_id !== plan.signal_id || owner.plan_hash !== plan.plan_hash
      || owner.current_plan_available !== true
      || owner.plan_status !== "CANONICAL_READY"
      || owner.current_ready_identity_source !== "EXACT_ACTIVE_BS_AND_PAPER_READY"
      || owner.canonical_lane_source !== "CURRENT_BS_EXACT_GENERATION"
      || !["FAST","MEDIUM","SWING"].includes(owner.canonical_lane)
      || owner.identity_quality !== "EXACT_OPPORTUNITY"
      || !Array.isArray(owner.source_membership)
      || !owner.source_membership.includes("CURRENT_CANONICAL_PLAN"))
    return wait("CURRENT BS PLAN NOT VERIFIED", "wait exact active BS/PAPER plan provenance");

  const fresh = (timestamp, maxAgeMs) => {
    const at = Date.parse(String(timestamp || ""));
    return Number.isFinite(at) && at <= nowMs + 60000 && nowMs - at <= maxAgeMs;
  };
  if (!fresh(payload?.ui?.source_evaluated_at, 300000) || !fresh(owner.evaluated_at, 300000))
    return wait("CURRENT BS SOURCE STALE", "refresh current BS evidence");

  // Observational mover price is not sufficient without a timestamp and
  // exact symbol; never use PAPER fill/PnL or future high as a live quote.
  const movers = payload?.market_movers || {};
  const quotes = [
    ...(Array.isArray(movers.gainers) ? movers.gainers : []),
    ...(Array.isArray(movers.losers) ? movers.losers : [])
  ].filter(r => r?.symbol === plan.symbol && Number.isFinite(Number(r.price)) && Number(r.price) > 0)
    .map(r => Number(r.price));
  if (!fresh(movers.captured_at_utc, 120000) || !quotes.length
      || !quotes.every(price => price === quotes[0]))
    return wait("CURRENT QUOTE NOT VERIFIED", "verify fresh market price");

  const price = quotes[0];
  const entry = Number(plan.entry_reference);
  const invalid = Number(plan.invalid_below);
  const tp1 = Number(plan.targets?.[0]?.price);
  if (!(entry > invalid && tp1 > entry))
    return wait("ENTRY / TP1 STRUCTURE INVALID", "verify canonical entry / invalidation / target");
  if (price <= invalid || price >= tp1)
    return skip("ENTRY INVALIDATED OR TP1 CONSUMED", "wait new canonical opportunity");
  // A reference is not an executable zone. Accept only an explicit zone
  // from the immutable plan; never synthesize a band around entry_reference.
  const zoneLow = Number(plan.entry_zone_low);
  const zoneHigh = Number(plan.entry_zone_high);
  if (!Number.isFinite(zoneLow) || !Number.isFinite(zoneHigh)
      || !(zoneLow > invalid && zoneHigh >= zoneLow && zoneHigh < tp1))
    return wait("ENTRY ZONE NOT VERIFIED", "verify frozen canonical entry zone");
  if (price < zoneLow || price > zoneHigh)
    return wait("PRICE OUTSIDE ENTRY ZONE", "wait price inside frozen entry zone");
  // The current mover stream exposes observational last price, not a
  // validated Spot best ask/available quantity. Even perfect plan parity
  // cannot authorize ENTRY NOW from this feed alone (P3 executable-quote gap).
  return wait("EXECUTABLE BUY QUOTE NOT VERIFIED",
    "verify a fresh Binance Spot best ask and available quantity before entry");
}

function decisionActionForOpen(plan) {
  const health = positionRotationHealth(plan);
  if (health.state === "INVALID") return {status:"INVALID",filter:"OTHER",className:"invalid",health};
  if (["HOLD_DEGRADED","HOLD_STALLED"].includes(health.state)) return {status:"WATCH",filter:"WATCH",className:"watch",health};
  return {status:"WAIT",filter:"WAIT",className:"wait",health};
}

function decisionPlanPotential(plan) {
  const targets = (plan?.targets || []).filter(target => Number.isFinite(Number(target?.price)) && Number(target.price) > 0);
  if (!targets.length) return "CURRENT PLAN";
  const returns = targets.map(target => Number(target?.return_pct)).filter(Number.isFinite);
  if (!returns.length) return "TP1 " + fmtPrice(targets[0]?.price);
  return "TP1 " + fmtPct(returns[0]) + " · MAX " + fmtPct(returns[returns.length - 1]);
}

function decisionCandidatePotential(c) {
  const label = String(horizonPotential(c)?.label || "BUILDING").split(" · ")[0];
  return label === "—" ? "BUILDING" : label;
}

function decisionWhy(row) {
  if (row.kind === "CANONICAL_WAIT") {
    return safeText(row.reconciliation?.operational_explanation?.why?.text || "Canonical BS belum READY");
  }
  if (row.kind === "READY") return row.action?.reason || "CURRENT PLAN UNVERIFIED";
  if (row.kind === "OPEN_CONTEXT") return "OPEN · " + (row.action?.health?.state || positionRotationHealth(row.plan).state);
  if (row.kind === "EARLY_EVIDENCE") return decisionEarlyEvidenceWhy(row.earlyEvidence);
  if (row.action?.filter === "NEAR" && row.reconciliation?.operational_explanation?.why?.text)
    return safeText(row.reconciliation.operational_explanation.why.text);
  const flow = decisionImmediateFlow(row.candidate).label;
  const rs = horizonNum(row.candidate?.rs_24h_vs_btc_pct);
  const rsLabel = rs > 0 ? "RS↑" : rs < 0 ? "RS↓" : "RS—";
  const third = decisionSonarSupport(row.candidate) ? "SONAR↑" : decisionStructureRank(row.candidate) <= 1 ? "STRUCT✓" : "STRUCT△";
  const tokens = row.earlyEvidence ? ["EXT↑"] : [];
  if (row.earlyEvidence && earlyEvidencePersistent(row.earlyEvidence)) tokens.push("PERSIST✓");
  tokens.push(flow, rsLabel, third);
  return tokens.slice(0,4).join(" · ");
}

function decisionNext(row) {
  if (row.kind === "CANONICAL_WAIT") {
    return safeText(row.reconciliation?.operational_explanation?.next?.text || "Tunggu evaluasi BS berikutnya");
  }
  if (row.kind === "READY") return row.action?.next || "verify current plan";
  if (row.kind === "EARLY_EVIDENCE") return decisionEarlyEvidenceNext(row.earlyEvidence);
  if (row.kind === "OPEN_CONTEXT") {
    const health = row.action?.health || positionRotationHealth(row.plan);
    if (health.state === "INVALID") return "review invalidation / rotation";
    if (["HOLD_DEGRADED","HOLD_STALLED"].includes(health.state)) return "compare replacement";
    return "hold current plan";
  }
  if (row.action?.status === "EXTENDED") return "avoid chase";
  if (row.action?.status === "INVALID") return "wait valid setup";
  if (row.action?.filter === "NEAR" && row.reconciliation?.operational_explanation?.next?.text)
    return safeText(row.reconciliation.operational_explanation.next.text);
  if (row.rotationAnchor) return "compare vs " + row.rotationAnchor.plan.symbol + " · " + row.rotationAnchor.health.state;
  const code = String(rootBlocker(row.candidate)?.code || "").toUpperCase();
  if (code.includes("FRESH_5M_REQUALIFICATION")) return "fresh 5M reclaim";
  if (code.includes("MICRO_INVALIDATION")) return "structural stop confirm";
  if (code.includes("RETEST")) return "break + retest";
  if (code.includes("PULLBACK")) return "fresh pullback";
  if (code.includes("FLOW")) return "flow confirm";
  return "wait canonical gate";
}


function decisionVerifiedLaneForCandidate(candidate, payload) {
  const opportunityId = String(candidate?.opportunity_id || "");
  const symbol = String(candidate?.symbol || "");
  if (!opportunityId || !symbol) return null;
  const rows = Array.isArray(payload?.candidate_reconciliation?.rows) ? payload.candidate_reconciliation.rows : [];
  const matches = rows.filter(row =>
    row?.symbol === symbol
    && String(row?.opportunity_id || "") === opportunityId
    && Boolean(row?.generation_id)
    && row?.canonical_lane_source === "CURRENT_BS_EXACT_GENERATION"
    && ["FAST", "MEDIUM", "SWING"].includes(row?.canonical_lane)
  );
  return matches.length === 1 ? matches[0].canonical_lane : null;
}

function decisionVerifiedLaneForReady(plan) {
  return plan?.opportunity_id && plan?.generation_id
    && ["FAST", "MEDIUM", "SWING"].includes(plan?.lane)
    ? plan.lane : null;
}

function decisionLaneLabel(lane) {
  return ({FAST:"SCALPING · FAST", MEDIUM:"DAY TRADING · MEDIUM", SWING:"SWING TRADING · SWING"})[lane]
    || "BELUM TERKLASIFIKASI";
}

function decisionBoardBaseRows(payload) {
  const openSymbols = new Set(openPositionRows(payload).map(row => row.symbol));
  const bySymbol = new Map();
  (payload?.rotation_candidates || payload?.candidates || [])
    .filter(c => c?.symbol && !openSymbols.has(c.symbol))
    .forEach((candidate, index) => {
      bySymbol.set(candidate.symbol, {
        kind:"CANDIDATE", symbol:candidate.symbol, candidate, plan:null,
        earlyEvidence:earlyEvidenceForSymbol(payload,candidate.symbol),
        lane:decisionVerifiedLaneForCandidate(candidate,payload),
        modes:decisionCandidateModes(candidate,payload), primaryMode:decisionPrimaryMode(candidate),
        sourceRank:Number(candidate.presentation_rank ?? candidate.rotation_rank ?? (index + 1))
      });
    });

  earlyEvidenceRows(payload).forEach((evidence,index) => {
    if (!evidence?.symbol || openSymbols.has(evidence.symbol)) return;
    const existing = bySymbol.get(evidence.symbol);
    if (existing) {
      existing.earlyEvidence = evidence;
      return;
    }
    if (evidence.standalone_attention_eligible !== true) return;
    bySymbol.set(evidence.symbol, {
      kind:"EARLY_EVIDENCE", symbol:evidence.symbol, candidate:null, plan:null,
      earlyEvidence:evidence, lane:null, modes:["FAST"], primaryMode:"FAST",
      sourceRank:1000 + Number(evidence.early_evidence_rank ?? (index + 1))
    });
  });

  readyPendingRows(payload).forEach((plan, index) => {
    const existing = bySymbol.get(plan.symbol);
    const candidate = existing?.candidate || null;
    const earlyEvidence = existing?.earlyEvidence || earlyEvidenceForSymbol(payload,plan.symbol);
    const laneMode = decisionLaneMode(plan);
    const modes = [laneMode];
    if (openPositionRows(payload).length) modes.push("ROTATION");
    bySymbol.set(plan.symbol, {
      kind:"READY", symbol:plan.symbol, candidate, plan, earlyEvidence,
      lane:decisionVerifiedLaneForReady(plan), modes:[...new Set(modes)],
      primaryMode:laneMode, sourceRank:Number(candidate?.presentation_rank ?? candidate?.rotation_rank ?? (index + 1))
    });
  });
  // P2: the canonical Lane owner may qualify WAIT rows beyond the rotation Top-10.
  // Add only exact-identity current BS WAIT evidence, never anonymous market movers
  // or historical READY, and never collide with a symbol already represented.
  const reconciliationRows = Array.isArray(payload?.candidate_reconciliation?.rows)
    ? payload.candidate_reconciliation.rows : [];
  reconciliationRows.forEach((row, index) => {
    if (!row?.symbol || !row?.opportunity_id || !row?.generation_id
        || row?.canonical_lane_source !== "CURRENT_BS_EXACT_GENERATION"
        || !["FAST", "MEDIUM", "SWING"].includes(row?.canonical_lane)
        || !String(row?.plan_status || "").startsWith("WAIT_")
        || row?.canonical_ready === true
        || openSymbols.has(row.symbol) || bySymbol.has(row.symbol)) return;
    bySymbol.set(row.symbol, {kind:"CANONICAL_WAIT", symbol:row.symbol, candidate:null,
      plan:null, reconciliation:row, lane:row.canonical_lane, modes:[],
      primaryMode:"UNKNOWN", sourceRank:2000 + index});
  });
  return [...bySymbol.values()];
}

function decisionOpenContextRows(payload) {
  return openPositionRows(payload).map((plan,index) => ({
    kind:"OPEN_CONTEXT", symbol:plan.symbol, candidate:null, plan, modes:["ROTATION"], primaryMode:"ROTATION", sourceRank:index + 1
  }));
}

function decisionRotationAnchor(payload) {
  const rank = { INVALID: 0, HOLD_DEGRADED: 1, HOLD_STALLED: 2, HOLD_HEALTHY: 3 };
  return openPositionRows(payload)
    .map((plan, index) => ({ plan, health: positionRotationHealth(plan), index }))
    .sort((a, b) => (rank[a.health.state] ?? 9) - (rank[b.health.state] ?? 9) || a.index - b.index)[0] || null;
}

function decisionActionBucket(status) {
  if (status === "ENTRY NOW") return 0;
  if (status === "NEAR ENTRY") return 1;
  if (status === "WATCH" || status === "DETECTED") return 2;
  if (status === "WAIT") return 3;
  return 4;
}

function decisionBoardComparator(mode) {
  return (a,b) => {
    if (mode === "ROTATION") {
      const contextDelta = Number(b.kind === "OPEN_CONTEXT") - Number(a.kind === "OPEN_CONTEXT");
      if (contextDelta) return contextDelta;
    }
    let delta = decisionActionBucket(a.action.status) - decisionActionBucket(b.action.status);
    if (delta) return delta;
    delta = decisionEvidenceAuthorityRank(a) - decisionEvidenceAuthorityRank(b);
    if (delta) return delta;
    if (["FAST","MEDIUM","HOLD"].includes(mode)) {
      delta = Number(b.primaryMode === mode) - Number(a.primaryMode === mode);
      if (delta) return delta;
    }
    delta = (a.kind === "CANDIDATE" ? decisionFreshnessRank(a.candidate?.freshness_state) : 0) - (b.kind === "CANDIDATE" ? decisionFreshnessRank(b.candidate?.freshness_state) : 0);
    if (delta) return delta;
    delta = decisionStartRank(a.expectedStart) - decisionStartRank(b.expectedStart);
    if (delta) return delta;
    delta = (a.candidate && candidateRotationStrength(a.candidate).antiChase ? 1 : 0) - (b.candidate && candidateRotationStrength(b.candidate).antiChase ? 1 : 0);
    if (delta) return delta;
    delta = (a.candidate ? decisionImmediateFlow(a.candidate).rank : 0) - (b.candidate ? decisionImmediateFlow(b.candidate).rank : 0);
    if (delta) return delta;
    delta = (a.candidate && horizonNum(a.candidate.rs_24h_vs_btc_pct) > 0 ? 0 : 1) - (b.candidate && horizonNum(b.candidate.rs_24h_vs_btc_pct) > 0 ? 0 : 1);
    if (delta) return delta;
    delta = (a.candidate ? decisionStructureRank(a.candidate) : 0) - (b.candidate ? decisionStructureRank(b.candidate) : 0);
    if (delta) return delta;
    delta = (a.candidate && decisionSonarSupport(a.candidate) ? 0 : 1) - (b.candidate && decisionSonarSupport(b.candidate) ? 0 : 1);
    if (delta) return delta;
    delta = (a.candidate ? decisionRoomRank(a.candidate) : 0) - (b.candidate ? decisionRoomRank(b.candidate) : 0);
    if (delta) return delta;
    const aLiq = Number.isFinite(Number(a.candidate?.score_liquidity)) ? Number(a.candidate.score_liquidity) : -1;
    const bLiq = Number.isFinite(Number(b.candidate?.score_liquidity)) ? Number(b.candidate.score_liquidity) : -1;
    delta = bLiq - aLiq;
    if (delta) return delta;
    delta = a.sourceRank - b.sourceRank;
    if (delta) return delta;
    return String(a.symbol).localeCompare(String(b.symbol));
  };
}

function decisionBoardView(payload) {
  const mode = state.decisionMode || "ALL";
  const actionFilter = state.decisionAction || "ALL";
  const canonicalLaneFilter = state.decisionLane || "ALL";
  let rows = decisionBoardBaseRows(payload);
  if (canonicalLaneFilter !== "ALL") rows = rows.filter(row => row.lane === canonicalLaneFilter);
  if (mode === "ROTATION") rows = [...decisionOpenContextRows(payload), ...rows.filter(row => row.modes.includes("ROTATION"))];
  else if (mode !== "ALL") rows = rows.filter(row => row.modes.includes(mode));

  const rotationAnchor = mode === "ROTATION" ? decisionRotationAnchor(payload) : null;
  rows = rows.map(row => {
    const renderMode = mode === "ALL" ? row.primaryMode : mode === "ROTATION" ? (row.kind === "OPEN_CONTEXT" ? "ROTATION" : row.primaryMode) : mode;
    const currentGeneration = row.kind === "CANDIDATE"
      ? decisionCurrentGenerationForCandidate(row.candidate, payload) : null;
    const action = row.kind === "CANONICAL_WAIT"
      ? {status:"WAIT",filter:"WAIT",className:"wait"}
      : row.kind === "READY"
      ? decisionActionForReady(row.plan, payload)
      : row.kind === "OPEN_CONTEXT"
        ? decisionActionForOpen(row.plan)
        : row.kind === "EARLY_EVIDENCE"
          ? decisionActionForEarlyEvidence(row.earlyEvidence)
          : decisionActionForCandidate(row.candidate,renderMode,currentGeneration);
    const expectedStart = row.kind === "CANONICAL_WAIT" ? "WAIT BS"
      : row.kind === "READY" || row.kind === "OPEN_CONTEXT"
      ? "ACTIVE NOW"
      : row.kind === "EARLY_EVIDENCE"
        ? "WAIT BS"
        : decisionExpectedStart(row.candidate,renderMode);
    return {...row,renderMode,action,expectedStart,
      reconciliation: currentGeneration || row.reconciliation || null,
      rotationAnchor: row.kind === "OPEN_CONTEXT" ? null : rotationAnchor};
  });

  if (actionFilter !== "ALL") rows = rows.filter(row => row.action.filter === actionFilter);
  rows.sort(decisionBoardComparator(mode));
  return rows.slice(0,8);
}

function renderDecisionFilterState() {
  document.querySelectorAll("[data-decision-lane]").forEach(button => button.classList.toggle("active", button.dataset.decisionLane === state.decisionLane));
  document.querySelectorAll("[data-decision-action]").forEach(button => button.classList.toggle("active", button.dataset.decisionAction === state.decisionAction));
}

// P2/P3 operator presentation: keep exact BS/PAPER authority separate from UI.
function decisionBoardOperatorWhy(row) {
  if (row.kind === "CANONICAL_WAIT") return decisionWhy(row);
  if (row.kind === "READY") return row.action?.reason || "Rencana BS menunggu verifikasi.";
  if (row.kind === "OPEN_CONTEXT") return "Posisi sudah OPEN; pemantauan, bukan entry baru.";
  if (row.kind === "EARLY_EVIDENCE") return "Deteksi awal terpantau, belum menjadi entry BS.";
  if (row.action?.filter === "SKIP") return row.action?.status === "EXTENDED"
    ? "Harga sudah terlalu jauh; risiko mengejar entry."
    : "Bukti struktur belum memenuhi syarat entry.";
  const sourceBlocker = rootBlocker(row.candidate);
  if (String(sourceBlocker?.status || "").startsWith("WAIT_") && sourceBlocker?.label)
    return "BS " + String(sourceBlocker.status).replaceAll("_", " ") + " · " + String(sourceBlocker.label);
  if (row.action?.filter === "NEAR" && row.reconciliation?.operational_explanation?.why?.text)
    return safeText(row.reconciliation.operational_explanation.why.text);
  if (decisionSonarSupport(row.candidate)) return "Sonar mendeteksi momentum; entry BS belum terverifikasi.";
  if (decisionImmediateFlow(row.candidate).rank <= 1)
    return "Aktivitas transaksi terdeteksi; entry menunggu konfirmasi BS.";
  return "Kandidat terpantau; bukti entry BS masih belum cukup.";
}
function decisionBoardOperatorNext(row) {
  if (row.kind === "CANONICAL_WAIT") return decisionNext(row);
  if (row.kind === "READY") return row.action?.next || "Verifikasi harga dan rencana BS current.";
  if (row.kind === "OPEN_CONTEXT") return "Pantau posisi dan invalidasi rencana semula.";
  if (row.kind === "EARLY_EVIDENCE") return "Tunggu BS mengonfirmasi setup current.";
  if (row.action?.filter === "SKIP") return "Lewati; evaluasi hanya setelah setup baru.";
  const sourceBlocker = rootBlocker(row.candidate);
  if (sourceBlocker?.status === "WAIT_RETEST")
    return "Tunggu retest dan BS menyetujui stop/invalidation final; belum entry.";
  if (sourceBlocker?.status === "WAIT_REQUALIFICATION")
    return "Tunggu requalification BS pada data baru; belum entry.";
  if (sourceBlocker?.status === "WAIT_GEOMETRY")
    return "Tunggu geometri setup tervalidasi BS; belum entry.";
  if (row.action?.filter === "NEAR" && row.reconciliation?.operational_explanation?.next?.text)
    return safeText(row.reconciliation.operational_explanation.next.text);
  const code=String(rootBlocker(row.candidate)?.code || "").toUpperCase();
  if (code.includes("RETEST")) return "Tunggu retest struktur dan evaluasi BS.";
  if (code.includes("PULLBACK")) return "Tunggu pullback baru dan konfirmasi BS.";
  if (code.includes("FLOW")) return "Tunggu aktivitas beli/volume menguat.";
  return "Tunggu bukti canonical BS terbaru sebelum entry.";
}
// Display canonical plan geometry only on independent current BS + PAPER exact
// identity and freshness; this does NOT relax P3's ENTRY NOW quote guard.
function decisionBoardVerifiedPlan(row, payload, nowMs=Date.now()) {
  const p=row.plan;
  if (row.kind !== "READY" || !p || !planHasValidGeometry(p)
      || String(p.position_state || "").toUpperCase()!=="READY"
      || !["FAST","MEDIUM","SWING"].includes(p.lane)
      || !p.symbol || !p.opportunity_id || !p.generation_id || !p.signal_id || !p.plan_hash
      || p.invalid_at || Number(p.highest_tp_hit || 0)>0
      || !Array.isArray(payload?.open_positions)
      || !Array.isArray(payload?.ready_pending_positions)
      || payload.open_positions.some(x=>x?.symbol===p.symbol)) return false;
  const match=x=>["symbol","opportunity_id","generation_id","signal_id","plan_hash"]
    .every(k=>String(x?.[k]||"")===String(p[k]||""));
  const peers=payload.ready_pending_positions.filter(x=>
    x?.symbol===p.symbol && String(x.position_state||"").toUpperCase()==="READY");
  if (peers.length!==1 || !match(peers[0])) return false;
  const owners=(Array.isArray(payload?.candidate_reconciliation?.rows) ? payload.candidate_reconciliation.rows:[])
    .filter(x=>x?.symbol===p.symbol && x.canonical_ready===true);
  if (owners.length!==1 || !match(owners[0])) return false;
  const o=owners[0];
  if (o.current_plan_available!==true || o.plan_status!=="CANONICAL_READY"
      || o.current_ready_identity_source!=="EXACT_ACTIVE_BS_AND_PAPER_READY"
      || o.canonical_lane_source!=="CURRENT_BS_EXACT_GENERATION"
      || o.canonical_lane!==p.lane || o.identity_quality!=="EXACT_OPPORTUNITY"
      || !Array.isArray(o.source_membership)
      || !o.source_membership.includes("CURRENT_CANONICAL_PLAN")) return false;
  const fresh=t=>{const n=Date.parse(String(t||""));return Number.isFinite(n) && n<=nowMs+60000 && nowMs-n<=300000;};
  return fresh(o.evaluated_at) && fresh(payload?.ui?.source_evaluated_at);
}
// P2-A: show only provenance-verified P6 WAIT *explanation* on Board.
// This has no input to decisionAction/filters/ranking, and never creates a
// canonical plan, executable SL, RR or BUY from research geometry.
function decisionBoardExactP6WaitEvidence(row,payload,nowMs=Date.now()) {
  if (!["CANDIDATE","CANONICAL_WAIT"].includes(row?.kind)) return null;
  const owner=row?.reconciliation;
  if (!owner || owner.identity_quality!=="EXACT_OPPORTUNITY"
      || owner.canonical_lane_source!=="CURRENT_BS_EXACT_GENERATION"
      || !["FAST","MEDIUM","SWING"].includes(owner.canonical_lane)
      || owner.current_ready_identity_source==="EXACT_ACTIVE_BS_AND_PAPER_READY"
      || !Array.isArray(owner.source_membership)
      || !owner.source_membership.includes("PURE_BS")
      || !owner.symbol || !owner.opportunity_id || !owner.generation_id
      || owner.symbol!==row.symbol) return null;
  // The Python comparison producer already performs exact P6→MC→Generation
  // causal verification. Recheck matching identity and timestamps at render.
  const compared=payload?.candidate_reconciliation?.comparative_selection?.primary4_compared;
  if (!Array.isArray(compared)) return null;
  const matches=compared.filter(c=>
    c?.symbol===owner.symbol && c?.opportunity_id===owner.opportunity_id
    && c?.generation_id===owner.generation_id
    && c?.identity_verified===true
    && c?.p6_entry_evidence_exact_current_generation===true
    && c?.canonical_ready_identity_verified===false
    && c?.entry_plan_authorized===false
  );
  if(matches.length!==1) return null;
  const p=matches[0].p6_entry_evidence_source_observational;
  if (!p || p.source!=="ORIGINAL_BS_P6_EXACT_GENERATION_SAME_MARKET_CONTEXT_RESEARCH"
      || p.opportunity_id!==owner.opportunity_id
      || p.generation_id!==owner.generation_id
      || typeof p.market_context_id!=="string" || !p.market_context_id
      || p.evidence_only!==true || p.decision_authority!=="NONE"
      || p.execution_effect!=="NONE" || p.ready_authority!==false
      || p.qualification_pass!==false
      || !["WAIT_RETEST","WAIT_GEOMETRY","WAIT_REQUALIFICATION","WAIT_THESIS_RESET"].includes(p.entry_policy_status)
      || !["15m","5m","1h"].includes(p.entry_structure_timeframe)
      || !["5m","15m","1h"].includes(p.execution_timeframe)
      || !/^WAIT_[A-Z0-9_]{1,70}$/.test(p.entry_execution_readiness_state||"")
      || p.structural_risk_not_authorized!==true) return null;
  const t=Date.parse(String(p.p6_evaluated_at||""));
  const mc=Date.parse(String(p.market_context_observed_at||""));
  const ui=Date.parse(String(payload?.ui?.source_evaluated_at||""));
  if (![t,mc,ui,nowMs].every(Number.isFinite) || mc>t
      || t>nowMs+60000 || ui>nowMs+60000 || ui>t+60000
      || nowMs-t>300000 || nowMs-ui>300000) return null;
  return {policy:p.entry_policy_status,structure:p.entry_execution_readiness_state};
}

function decisionBoardCurrentEvidence(row,payload) {
  if (row.kind==="OPEN_CONTEXT") return ["OPEN PAPER","Monitoring posisi · bukan entry baru"];
  if (row.kind==="EARLY_EVIDENCE") return ["EARLY EVIDENCE","Observasional · belum READY"];
  if (row.kind==="READY") return decisionBoardVerifiedPlan(row,payload)
    ? ["BS READY VERIFIED","Plan current · harga eksekusi tetap perlu verifikasi"]
    : ["BELUM DIVERIFIKASI","Identitas / freshness READY belum lengkap"];
  const o=row.reconciliation || {};
  const p6=decisionBoardExactP6WaitEvidence(row,payload);
  if (p6) return ["BS CURRENT · P6 RESEARCH",
    p6.policy+" / "+p6.structure+" · WAIT saja; SL/RR belum disahkan"];
  if (row.kind==="CANONICAL_WAIT" && o.canonical_lane_source==="CURRENT_BS_EXACT_GENERATION"
      && o.opportunity_id && o.generation_id)
    return ["BS CURRENT GENERATION","WAIT · "+String(o.plan_status||"belum READY").replaceAll("_"," ")];
  if (o.canonical_lane_source==="CURRENT_BS_EXACT_GENERATION"
      && o.identity_quality==="EXACT_OPPORTUNITY" && o.opportunity_id && o.generation_id)
    return ["BS SOURCE MATCH","Belum ada rencana READY terverifikasi"];
  return ["BELUM DIVERIFIKASI","Pra-sinyal · bukan entry NOW"];
}
function decisionBoardPlanLines(row,payload) {
  if (!decisionBoardVerifiedPlan(row,payload)) return null;
  const p=row.plan, tp=(Array.isArray(p.targets)?p.targets:[]).find(x=>Number(x?.price)>0);
  if (!tp || !(Number(p.entry_reference)>Number(p.invalid_below))
      || !(Number(tp.price)>Number(p.entry_reference))) return null;
  return ["Entry "+fmtPrice(p.entry_reference),
    "SL "+fmtPrice(p.invalid_below)+" · TP1 "+fmtPrice(tp.price),
    row.action?.filter==="ENTRY" ? "ENTRY NOW tervalidasi" : "BELUM ENTRY NOW · quote belum diverifikasi"];
}
function decisionBoardAppend(parent,tag,cls,value) {
  const x=document.createElement(tag);
  if(cls)x.className=cls;
  x.textContent=String(value==null?"—":value);
  parent.appendChild(x);
  return x;
}
function renderDecisionBoard(payload) {
  const tbody = $("decisionBoardRows");
  if (!tbody) return;
  const rows = decisionBoardView(payload);
  tbody.replaceChildren();

  rows.forEach((row,index) => {
    const tr = document.createElement("tr");
    if (state.selected?.symbol === row.symbol) tr.classList.add("selected");
    const cell = (cls="") => {
      const td=document.createElement("td");if(cls)td.className=cls;
      tr.appendChild(td);return td;
    };
    const c=cell("decision-cell-coin");
    decisionBoardAppend(c,"strong","coin",row.symbol);
    decisionBoardAppend(c,"span","decision-sub",decisionLaneLabel(row.lane));
    const a=cell("decision-cell-action");
    const displayStatus=row.action?.filter==="SKIP" ? "SKIP"
      : row.action?.status==="DETECTED" ? "WATCH" : row.action.status;
    const visibleStatus = {"WATCH":"Dipantau · WATCH","WAIT":"Menunggu · WAIT",
      "SKIP":"Lewati · SKIP","NEAR ENTRY":"Mendekati Entry · NEAR",
      "ENTRY NOW":"Entry Sekarang · ENTRY NOW"}[displayStatus] || displayStatus;
    decisionBoardAppend(a,"span","decision-status "+row.action.className,visibleStatus);
    decisionBoardAppend(a,"span","decision-sub",
      row.action?.filter==="SKIP"?row.action.status:row.expectedStart);
    decisionBoardAppend(cell("decision-cell-explanation"),"span","decision-explanation",decisionBoardOperatorWhy(row));
    decisionBoardAppend(cell("decision-cell-explanation"),"span","decision-explanation",decisionBoardOperatorNext(row));
    const e=cell("decision-cell-evidence"), ev=decisionBoardCurrentEvidence(row,payload);
    decisionBoardAppend(e,"span","decision-evidence-title",ev[0]);
    decisionBoardAppend(e,"span","decision-sub",ev[1]);
    const plan=cell("decision-cell-plan"),lines=decisionBoardPlanLines(row,payload);
    if (lines) {
      const badge = decisionBoardAppend(plan,"span","decision-plan-badge valid","Rencana BS Terverifikasi");
      badge.title = "CURRENT CANONICAL PLAN";
      lines.forEach(line=>decisionBoardAppend(plan,"span","decision-sub",line));
    } else {
      const badge = decisionBoardAppend(plan,"span","decision-plan-badge","Rencana Entry Belum Tersedia");
      badge.title = "NO CANONICAL PLAN";
      decisionBoardAppend(plan,"span","decision-sub","Entry / SL / TP tidak tersedia");
    }

    tr.title = row.kind === "CANONICAL_WAIT"
      ? "Exact current BS generation, pre-READY · WAIT only"
      : row.kind === "OPEN_CONTEXT"
      ? "Current economic active position · rotation context only"
      : row.kind === "READY"
        ? "Current canonical READY plan · manual decision only"
        : row.kind === "EARLY_EVIDENCE"
          ? "Early evidence attention only · open Candidate Workspace explanation"
          : "PRE-SIGNAL decision support · canonical gate unchanged";
    if (row.kind === "CANONICAL_WAIT") {
      tr.addEventListener("click", () => openCandidateWorkspace(row.reconciliation,"DECISION_CANONICAL_WAIT"));
    } else if (row.kind === "READY") {
      tr.addEventListener("click", () => openCandidateWorkspace(row.plan,"READY_PENDING"));
    } else if (row.kind === "OPEN_CONTEXT") {
      tr.addEventListener("click", () => openCandidateWorkspace(row.plan,"OPEN_PAPER_POSITION"));
    } else if (row.kind === "CANDIDATE") {
      tr.addEventListener("click", () => openCandidateWorkspace(row.candidate,"DECISION_" + row.renderMode));
    } else if (row.kind === "EARLY_EVIDENCE") {
      tr.addEventListener("click", () => openCandidateWorkspace(row.earlyEvidence,"EARLY_EVIDENCE"));
      tr.classList.add("attention-only");
    }
    tbody.appendChild(tr);
  });

  if (!rows.length) tbody.innerHTML = '<tr><td colspan="6" class="loading">' +
    (state.decisionLane !== "ALL"
      ? "Belum ada kandidat dengan Lane canonical yang valid untuk filter ini."
      : state.decisionAction === "NEAR"
        ? "Belum ada NEAR dengan generation, freshness, dan trigger BS yang terverifikasi. Pantau WATCH/WAIT."
        : state.decisionAction === "ENTRY"
          ? "Belum ada ENTRY NOW: current immutable plan dan executable quote belum terverifikasi."
          : "Tidak ada row untuk filter current evidence.") +
    '</td></tr>';
  const status = $("decisionBoardStatus");
  if (status) {
    const baseRows = decisionBoardBaseRows(payload);
    const earlyOnly = baseRows.filter(row => row.kind === "EARLY_EVIDENCE").length;
    status.textContent = rows.length + " shown · " + baseRows.length + " opportunity/attention · " + earlyOnly + " early-only · " + openPositionRows(payload).length + " OPEN context · " + "Lane " + state.decisionLane + " / Horizon " + state.decisionMode + " / Action " + state.decisionAction + " · read-only";
  }
  const footer=$("decisionBoardFooter");
  if(footer){
    const entry=rows.filter(r=>r.action?.filter==="ENTRY").length;
    footer.textContent=rows.length+" baris · "+entry
      +" current ENTRY NOW terverifikasi · tidak ada order action · klik coin untuk detail BS.";
  }
  renderDecisionFilterState();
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
      <td><span class="pill ${statusClassName}">${economicPositionLabel(s)}</span></td>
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
      openCandidateWorkspace(s, "OPEN_PAPER_POSITION");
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
    tbody.innerHTML = '<tr><td colspan="17" class="loading">Tidak ada economic active position.</td></tr>';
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
    tbody.innerHTML = '<tr><td colspan="10" class="loading">Tidak ada observation-active signal di luar economic active position.</td></tr>';
  }
}

function activePlanForSymbol(symbol) {
  if (!symbol) return null;
  return openPositionRows(state.payload || {}).find(row => row.symbol === symbol) || null;
}

function currentRealPlan(plan) {
  if (!plan) return false;
  const positionState = String(plan.position_state || "").toUpperCase();
  const hasIdentity = Boolean(plan.signal_id || plan.plan_hash || plan.generation_id || plan.opportunity_id);
  return (positionState === "READY" || isCapitalActiveState(positionState)) && hasIdentity;
}

function currentRealPlanForSymbol(symbol) {
  if (!symbol) return null;
  return activePlanForSymbol(symbol)
    || readyPendingRows(state.payload || {}).find(row => row.symbol === symbol)
    || null;
}

function planHasValidGeometry(plan) {
  if (!plan) return false;
  const entry = Number(plan.entry_reference);
  const invalid = Number(plan.invalid_below);
  const targets = Array.isArray(plan.targets) ? plan.targets : [];
  return Number.isFinite(entry) && entry > 0
    && Number.isFinite(invalid) && invalid > 0
    && targets.some(target => Number.isFinite(Number(target?.price)) && Number(target.price) > 0);
}



function detailEarlyEvidenceRow(symbol, sourceRow=null) {
  if (
    sourceRow?.attention_only === true
    && sourceRow?.episode_id
    && String(sourceRow?.symbol || "").toUpperCase() === String(symbol || "").toUpperCase()
  ) return sourceRow;
  return earlyEvidenceForSymbol(state.payload || {}, symbol);
}

function detailEarlyInternalDetected(early) {
  if (!early) return "UNKNOWN";
  if (early.internal_peak_state || early.internal_bridge_first_seen_at) return "YES";
  if (early.internal_detected_now === true) return "YES";
  return "UNKNOWN";
}

function detailEarlyInternalCurrent(early) {
  const current = early?.internal_current_state || {};
  const parts = [];
  if (current.micro_state) parts.push("Micro " + current.micro_state);
  if (current.sonar_state) parts.push("Sonar " + current.sonar_state);
  if (current.activity_state) parts.push("Activity " + current.activity_state);
  if (current.attention_score != null) parts.push("score " + current.attention_score);
  return parts.join(" · ") || null;
}

function detailEarlyPeakText(early) {
  if (!early?.external_peak_at) return null;
  const parts = [];
  if (early.external_peak_micro_move_pct != null) parts.push(fmtPct(early.external_peak_micro_move_pct));
  if (early.external_peak_alerts_this_hour != null) parts.push("alert " + early.external_peak_alerts_this_hour + "/h");
  if (early.external_peak_dominant_side) {
    parts.push(String(early.external_peak_dominant_side).replace(/S$/, "") + " " + (early.external_peak_dominant_pct == null ? "" : fmtNum(early.external_peak_dominant_pct, 0) + "%"));
  }
  return [localTime(early.external_peak_at), parts.filter(Boolean).join(" · ")].filter(Boolean).join(" · ");
}

function detailEarlyPersistenceText(early) {
  if (!early) return null;
  const p = early.external_persistence || {};
  const count = Number(p.event_count ?? early.external_event_count ?? 0);
  if (!Number.isFinite(count)) return null;
  const state = p.multi_hit ? "MULTI-HIT" : p.persistent ? "PERSISTENT" : "SINGLE";
  return state + " · " + count + " event";
}

function detailEarlyCurrentBsLabel(early) {
  if (!early) return "UNKNOWN";
  if (early.current_bs_present === true) {
    return early.current_bs_joined ? "YES · CAUSAL JOIN" : "YES · JOIN NOT PROVEN";
  }
  if (early.current_bs_present === false) return "NO";
  return "UNKNOWN";
}

function detailConsumerState(early) {
  const consumer = early?.consumer_state;
  return consumer && typeof consumer === "object" ? consumer : null;
}

function detailConsumerReason(consumer) {
  if (!consumer) return null;
  const reasons = Array.isArray(consumer.paper_rejection_reasons)
    ? consumer.paper_rejection_reasons.filter(Boolean)
    : [];
  if (reasons.length) return reasons.join(", ");
  return consumer.consumer_actionability_state
    || consumer.paper_admission_state
    || consumer.paper_position_state
    || null;
}

function detailEarlyActionability(early, plan) {
  if (planHasValidGeometry(plan) && isCapitalActiveState(plan.position_state)) {
    return detailActionability(null, plan);
  }
  if (planHasValidGeometry(plan) && String(plan.position_state || "").toUpperCase() === "READY") {
    return detailActionability(null, plan);
  }
  if (!early) return detailActionability(null, null);

  const consumer = (
    early?.consumer_state && typeof early.consumer_state === "object"
      ? early.consumer_state
      : null
  );
  if (
    consumer?.exact_identity_complete === true
    && consumer?.exact_identity_match === true
    && consumer?.canonical_ready === true
  ) {
    const admission = String(consumer.paper_admission_state || "").toUpperCase();
    const position = String(consumer.paper_position_state || "").toUpperCase();
    const consumerState = String(consumer.consumer_actionability_state || "").toUpperCase();
    const rejectionReasons = Array.isArray(consumer.paper_rejection_reasons)
      ? consumer.paper_rejection_reasons.filter(Boolean)
      : [];
    const reason = rejectionReasons.length
      ? rejectionReasons.join(", ")
      : consumer.consumer_actionability_state
        || consumer.paper_admission_state
        || consumer.paper_position_state
        || null;

    if (admission === "SUPPRESSED") {
      return {
        entryNow: "NO",
        status: "CANONICAL READY · PAPER SUPPRESSED",
        reason: "PAPER admission suppressed" + (reason ? " · " + reason : "")
      };
    }
    if (consumerState === "PAPER_TERMINAL" || position.startsWith("CLOSED_")) {
      return {
        entryNow: "NO",
        status: "CANONICAL READY · PAPER TERMINAL",
        reason: "PAPER terminal · " + (position || reason || "TERMINAL")
      };
    }
    if (admission === "PENDING_DECISION") {
      return {
        entryNow: "NO",
        status: "CANONICAL READY · PAPER DECISION PENDING",
        reason: reason ? "Pending exact consumer decision · " + reason : "Pending exact consumer decision"
      };
    }
    if (admission === "ADMITTED" && position === "READY") {
      return {
        entryNow: "NO",
        status: "PAPER READY · CURRENT GEOMETRY NOT AVAILABLE",
        reason: "Exact PAPER READY consumer state exists, tetapi ENTRY NOW tetap membutuhkan current real ready_pending_positions geometry."
      };
    }
    if (admission === "ADMITTED" && isCapitalActiveState(position)) {
      return {
        entryNow: "NO · POSITION ALREADY ACTIVE",
        status: statusLabel(position),
        reason: "Exact PAPER consumer menunjukkan economic exposure masih aktif."
      };
    }
    return {
      entryNow: "NO",
      status: "CANONICAL READY · NOT PAPER-ACTIVE",
      reason: "Canonical geometry exists, tetapi exact downstream PAPER consumer belum memberi current actionable READY state."
    };
  }

  if (early.current_ready === true || early.current_plan_available === true) {
    return {
      entryNow: "NO",
      status: early.current_ready === true
        ? "READY MIRROR · PLAN GEOMETRY NOT AVAILABLE"
        : "PLAN MIRROR · CURRENT GEOMETRY NOT AVAILABLE",
      reason: "Early Evidence hanya memirror current BS; ENTRY NOW membutuhkan exact current real READY plan dari ready_pending_positions dengan geometry valid."
    };
  }
  return {
    entryNow: "NO",
    status: statusLabel(early.current_bs_status || (early.external_persistence?.persistent ? "WATCH" : "DETECTED")),
    reason: early.current_blocker
      ? "Current BS blocker · " + early.current_blocker
      : early.current_bs_present === true
        ? "Current BS belum menyediakan current actionable plan."
        : "WAIT CURRENT BS QUALIFICATION"
  };
}

function detailEarlyNextConditions(early, plan) {
  if (planHasValidGeometry(plan)) return detailNextConditions(null, plan);
  if (!early) return detailNextConditions(null, null);

  const consumer = (
    early?.consumer_state && typeof early.consumer_state === "object"
      ? early.consumer_state
      : null
  );
  if (
    consumer?.exact_identity_complete === true
    && consumer?.exact_identity_match === true
    && consumer?.canonical_ready === true
  ) {
    const admission = String(consumer.paper_admission_state || "").toUpperCase();
    const position = String(consumer.paper_position_state || "").toUpperCase();
    const consumerState = String(consumer.consumer_actionability_state || "").toUpperCase();
    if (admission === "SUPPRESSED") {
      return [
        consumer.current_fast_strength_episode_id
          ? "Wait fresh exact Sonar decision for the current FAST-strength episode"
          : "Wait a new current FAST-strength episode + fresh exact Sonar decision",
        "Do not reuse stale Canonical READY; require a new causal/current qualification path"
      ];
    }
    if (consumerState === "PAPER_TERMINAL" || position.startsWith("CLOSED_")) return [
      "Wait a new opportunity / generation; terminal PAPER state is not re-entry authority",
      "Require a newly admitted exact current PAPER READY plan before ENTRY NOW"
    ];
    if (admission === "PENDING_DECISION") return [
      "Wait exact pending Sonar / FAST admission evaluation for this identity",
      "Do not treat pending decision as READY or ENTRY NOW"
    ];
    return [
      "Require exact current PAPER-active READY state for this identity",
      "Require valid ready_pending_positions geometry before ENTRY NOW"
    ];
  }

  if (early.current_ready === true || early.current_plan_available === true) return [
    "Require exact current real READY plan from ready_pending_positions",
    "Require valid entry / invalidation / target geometry before ENTRY NOW"
  ];
  if (early.current_blocker) return [
    "Resolve current BS blocker · " + early.current_blocker,
    "Revalidate current BS qualification; Early Evidence tetap attention-only"
  ];
  if (early.current_bs_present === true) return [
    "Tunggu current BS menghasilkan qualification / current plan yang valid",
    "Early Evidence tidak boleh membuat plan geometry"
  ];
  return [
    "WAIT CURRENT BS QUALIFICATION",
    "Early Evidence tidak boleh membuat NEAR ENTRY / ENTRY NOW / READY"
  ];
}

function detailSonarRow(symbol) {
  const cached = state.detailSonar.get(symbol);
  if (cached?.row) return cached.row;
  const current = currentSonarForSymbol(symbol);
  if (current) return current;
  const recent = (state.recentSonarPayload?.rows || []).find(row => row.symbol === symbol);
  if (!recent) return null;
  return {
    symbol: recent.symbol,
    sonar_state: recent.current_state,
    attention_score: recent.current_score,
    sonar_pulse_label: recent.current_pulse_label,
    last_seen_at: recent.current_last_seen_at,
    peak_state: recent.peak_state,
    peak_score: recent.peak_score,
    peak_detected_at: recent.peak_detected_at
  };
}

function detailSonarPeak(row) {
  return {
    state: row?.peak_sonar_state ?? row?.peak_state ?? null,
    score: row?.peak_attention_score ?? row?.peak_score ?? null,
    detectedAt: row?.peak_detected_at ?? row?.peak_at ?? null
  };
}


function detailSonarDetectionStatus(c, plan, sonar, peak) {
  const symbol = c?.symbol || plan?.symbol || sonar?.symbol;
  const currentTop = liveSonarRankedRows(state.liveSonarPayload || {})
    .some(row => row.symbol === symbol);

  if (!sonar && !peak?.state) return "SONAR MISSED · NO DETECTION IN CURRENT 24H MEMORY";
  if (currentTop) return "SONAR DETECTED · CURRENT TOP";
  if (c && rootBlocker(c)?.code) return "SONAR DETECTED · CURRENT ENTRY GATE BLOCKED";
  if (planHasValidGeometry(plan) && isCapitalActiveState(plan.position_state)) {
    return "SONAR DETECTED · CURRENT POSITION";
  }
  return "SONAR DETECTED · NO LONGER CURRENT TOP";
}

function detailHorizonContext(c, plan, source) {
  let horizon = null;
  if (source === "HORIZON_FAST" || source === "DECISION_FAST") horizon = "FAST";
  else if (source === "HORIZON_MEDIUM" || source === "DECISION_MEDIUM") horizon = "MEDIUM";
  else if (source === "HORIZON_HOLD" || source === "DECISION_HOLD") horizon = "HOLD";
  else if (source === "ROTATION_REVIEW" || source === "EARLY_EVIDENCE") horizon = "FAST";
  else if (source === "DECISION_ROTATION" && c) horizon = decisionPrimaryMode(c);
  else if (["ROTATION", "ROTATION_SOURCE", "MARKET_GAINER", "MARKET_LOSER"].includes(source) && c) horizon = decisionPrimaryMode(c);
  else if (plan?.lane === "FAST") horizon = "FAST";
  else if (plan?.lane === "MEDIUM") horizon = "MEDIUM";
  else if (plan?.lane === "SWING") horizon = "HOLD";

  if (!horizon) return null;
  if (!c && currentRealPlan(plan)) {
    return { horizon, start: { label: "ACTIVE NOW", velocity: "CURRENT" }, meta: horizonProjectionMeta(horizon) };
  }
  if (!c) return null;
  const start = horizonExpectedStart(c, horizon);
  const meta = horizonProjectionMeta(horizon);
  return { horizon, start, meta };
}

function detailActionability(c, plan) {
  if (planHasValidGeometry(plan) && isCapitalActiveState(plan.position_state)) {
    return {
      entryNow: "NO · POSITION ALREADY ACTIVE",
      status: economicPositionLabel(plan),
      reason: "Canonical plan masih memiliki economic exposure aktif; jangan membuat duplicate entry."
    };
  }

  if (planHasValidGeometry(plan) && String(plan.position_state || "").toUpperCase() === "READY") {
    const verdict = decisionActionForReady(plan, state.payload || {});
    return {
      entryNow: verdict.filter === "ENTRY" ? "YES · CURRENT PLAN" : "NO · VERIFY CURRENT PRICE / PLAN",
      status: statusLabel(plan.ui_status || plan.lifecycle_state || "READY"),
      reason: verdict.reason || "Current plan actionability not verified."
    };
  }

  if (c) {
    const blocker = rootBlocker(c);
    return {
      entryNow: "NO",
      status: bsDevLabel(c) || statusLabel(c.status),
      reason: blocker
        ? `${blockerPhase(blocker)} ${blockerText(blocker.code)}`
        : "Belum ada immutable current plan pada presentation source."
    };
  }

  return {
    entryNow: "NO",
    status: "OBSERVATIONAL ONLY",
    reason: "Coin belum memiliki current Rotation/BS opportunity pada Live snapshot."
  };
}

function detailNextConditions(c, plan) {
  if (planHasValidGeometry(plan) && isCapitalActiveState(plan.position_state)) {
    const next = plan.next_target || {};
    return [
      next.price != null ? `Manage existing plan menuju ${next.label || "next target"} ${fmtPrice(next.price)}` : "Manage existing canonical exposure",
      `Invalidation tetap ${fmtPrice(plan.invalid_below)}`,
      `No duplicate entry while economic exposure remains ${String(plan.position_state || "ACTIVE")}`
    ];
  }

  if (planHasValidGeometry(plan) && String(plan.position_state || "").toUpperCase() === "READY") {
    const verdict = decisionActionForReady(plan, state.payload || {});
    if (verdict.filter !== "ENTRY") return [
      verdict.next || "Verify current canonical plan", "No actionable entry until fresh quote and exact plan parity"
    ];
    return [
      `Current canonical entry reference ${fmtPrice(plan.entry_reference)}`,
      `Invalidation ${fmtPrice(plan.invalid_below)}`,
      "Manual decision only · no UI auto-execution"
    ];
  }

  if (!c) {
    return [
      "Tunggu coin masuk current BS / Rotation opportunity set",
      "Tidak ada plan geometry untuk entry dari surface observasional ini"
    ];
  }

  const items = [];
  const blocker = rootBlocker(c);
  const trigger = horizonTriggerHint(c);
  if (blocker?.code) items.push(`${blockerPhase(blocker)} ${blockerText(blocker.code)}`);
  if (trigger !== "—" && !items.includes(trigger)) items.push(trigger);
  if (String(c.flow_state || "").toUpperCase() !== "STRONG") items.push(`Flow confirmation · current ${c.flow_state || "—"}`);
  if (c.freshness_state) items.push(`Maintain/revalidate freshness · current ${c.freshness_state}`);
  if (!items.length) items.push("Await next canonical BS qualification");
  return items;
}

function detailKvRows(rows) {
  return rows
    .filter(([, value]) => value !== null && value !== undefined && value !== "" && value !== "—")
    .map(([label, value]) => `<span>${label}</span><strong>${value}</strong>`)
    .join("");
}

function detailAntiChaseText(c) {
  if (!c) return null;
  return candidateRotationStrength(c).antiChase ? "FAIL · EXTENDED / ROOM" : "PASS";
}

// Do not copy/render a READY plan as an entry instruction while its current
// owner, executable price, or entry zone remains unverified. Economic active position
// management retains historic plan geometry for risk supervision.
function detailPlanEvidenceSafe(plan, payload=state.payload || {}) {
  if (!currentRealPlan(plan)) return false;
  const position = String(plan.position_state || "").toUpperCase();
  if (isCapitalActiveState(position)) return true;
  if (position !== "READY") return false;
  return decisionActionForReady(plan, payload).filter === "ENTRY";
}

function detailExpectedMoveText(c, plan) {
  if (c) {
    const potential = horizonPotential(c)?.label;
    return potential && potential !== "—" ? potential : null;
  }
  if (detailPlanEvidenceSafe(plan) && planHasValidGeometry(plan)) {
    const targets = (plan.targets || []).filter(target => Number.isFinite(Number(target?.price)) && Number(target.price) > 0);
    const returns = targets.map(target => Number(target?.return_pct)).filter(Number.isFinite);
    if (returns.length) return `CURRENT PLAN · TP1 ${fmtPct(returns[0])} · MAX ${fmtPct(returns[returns.length - 1])}`;
  }
  return null;
}

function detailSignalPlanHtml(plan) {
  if (!detailPlanEvidenceSafe(plan)) return "";
  const targets = (plan.targets || []).filter(t => Number.isFinite(Number(t?.price)) && Number(t.price) > 0);
  const t1 = targets[0];
  const t2 = targets[1];
  const entry = Number(plan.entry_reference);
  const fill = Number(plan.fill_price);
  const invalid = Number(plan.invalid_below);
  const rows = [
    ["Status", statusLabel(plan.ui_status || plan.lifecycle_state || plan.position_state)],
    ["Lane", canonicalLane(plan)],
    ["Public Signal", plan.public_signal_id || null],
    ["Strategy", plan.strategy_id || null],
    ["Profile", plan.profile_id || null],
    ["Entry Reference", Number.isFinite(entry) && entry > 0 ? fmtPrice(entry) : null],
    ["Fill", Number.isFinite(fill) && fill > 0 ? fmtPrice(fill) : null],
    ["Invalidation", Number.isFinite(invalid) && invalid > 0 ? fmtPrice(invalid) : null],
    ["TP1", t1 ? `${fmtPrice(t1.price)} · ${t1.return_pct == null ? "return —" : fmtPct(t1.return_pct)}` : null],
    ["TP2", t2 ? `${fmtPrice(t2.price)} · ${t2.return_pct == null ? "return —" : fmtPct(t2.return_pct)}` : null],
    ["Plan Observed", plan.observed_at || plan.decision_at ? localTime(plan.observed_at || plan.decision_at) : null],
  ];
  const body = detailKvRows(rows);
  if (!body) return "";
  return `
    <section class="candidate-section signal-plan" data-detail-section="05">
      <div class="candidate-section-head"><span class="candidate-section-index">05</span><span class="candidate-section-title">SIGNAL / TRADE PLAN</span></div>
      <div class="candidate-kv">${body}</div>
    </section>
  `;
}

function detailRiskHtml(c, plan) {
  if (!detailPlanEvidenceSafe(plan) || !planHasValidGeometry(plan)) return "";
  const entry = Number(plan.entry_reference);
  const invalid = Number(plan.invalid_below);
  const risk = Math.abs(entry - invalid) / entry * 100;
  const targets = (plan.targets || []).filter(t => Number.isFinite(Number(t?.price)) && Number(t.price) > 0);
  const t1 = targets[0];
  const tp1Edge = t1?.return_pct != null
    ? Number(t1.return_pct)
    : (Number(t1?.price) - entry) / entry * 100;
  const rows = [
    ["Structural Risk", fmtPct(risk)],
    ["TP1 Edge", Number.isFinite(tp1Edge) ? fmtPct(tp1Edge) : null],
    ["Room (obs)", c?.room_to_30d_high_pct == null ? null : fmtPct(c.room_to_30d_high_pct)],
    ["Liquidity Score", c?.score_liquidity == null ? null : fmtNum(c.score_liquidity, 1)],
    ["TP Progress", `${plan.highest_tp_hit || 0}/${plan.target_count || targets.length}`],
    ["MFE / MAE", plan.mfe_pct !== null && plan.mfe_pct !== undefined && plan.mfe_pct !== ""
      && plan.mae_pct !== null && plan.mae_pct !== undefined && plan.mae_pct !== ""
      && Number.isFinite(Number(plan.mfe_pct)) && Number.isFinite(Number(plan.mae_pct))
      ? `${fmtPct(plan.mfe_pct)} / ${fmtPct(plan.mae_pct)}`
      : null],
  ];
  return `
    <section class="candidate-section risk-target" data-detail-section="06">
      <div class="candidate-section-head"><span class="candidate-section-index">06</span><span class="candidate-section-title">RISK / TARGET / ROOM</span></div>
      <div class="candidate-kv">${detailKvRows(rows)}</div>
    </section>
  `;
}

function currentDeepDetail(symbol) {
  const cached = state.deepDetailCache.get(symbol);
  if (!cached?.payload || state.selected?.symbol !== symbol) return null;
  const currentSource = state.payload?.ui?.source_evaluated_at || null;
  if (currentSource && cached.sourceEvaluatedAt !== currentSource) return null;
  if (!deepPayloadMatchesSelection(state.selected, cached.payload)) return null;
  return cached;
}

function cancelDeepDetailRequest() {
  state.deepDetailRequestSeq += 1;
  if (state.deepDetailAbort) {
    state.deepDetailAbort.abort();
    state.deepDetailAbort = null;
  }
}

function deepListText(values) {
  const rows = Array.isArray(values) ? values.filter(Boolean) : [];
  return rows.length ? rows.map(value => "• " + value).join("\n") : "—";
}

function deepBlockerText(blocker) {
  if (!blocker?.code) return "—";
  return `[${blocker.phase || "—"}] ${blocker.code} · ${blocker.label || blockerText(blocker.code)}`;
}

function renderDeepDetailPayload(payload, section="detection") {
  const content = $("deepDetailContent");
  const status = $("deepDetailStatus");
  if (!content || !status || !DEEP_DETAIL_ACTIONS.has(section)) return;

  const detection = payload?.detection_evidence || {};
  const early = detection.early_evidence || {};
  const consumer = early.consumer_state || {};
  const sonar = detection.sonar || {};
  const mover = detection.market_mover || {};
  const structure = payload?.full_structure || {};
  const targets = payload?.extended_targets || {};

  const earlyInternal = early.internal_current_state || {};
  const earlyPeak = early.external_peak || {};
  const detectionText = [
    `Candidate Present: ${detection.candidate_present ? "YES" : "NO"}`,
    `Reasons:\n${deepListText(detection.reasons)}`,
    `Early Expansion: ${detection.early_spot_expansion_state || "—"} · candidate=${detection.early_spot_expansion_candidate ?? "—"}`,
    `External Detected: ${early.available ? "YES" : "NO"}`,
    `External First / Last: ${localTime(early.external_first_seen_at)} / ${localTime(early.external_last_seen_at)}`,
    `External Runtime First Ingested: ${localTime(early.external_runtime_first_ingested_at)}`,
    `External Peak: ${localTime(early.external_peak_at)} · move ${fmtPct(earlyPeak.micro_move_pct)} · alert ${earlyPeak.alerts_this_hour ?? "—"}/h · ${earlyPeak.dominant_side || "—"} ${earlyPeak.dominant_pct == null ? "—" : fmtPct(earlyPeak.dominant_pct)}`,
    `External Persistence: ${early.external_persistent ? "YES" : "NO"} · multi_hit=${early.external_multi_hit ? "YES" : "NO"} · count=${early.external_event_count ?? 0}`,
    `Internal Detected: ${early.internal_peak_state || early.internal_bridge_first_seen_at || early.internal_detected_now === true ? "YES" : "UNKNOWN"}`,
    `Internal First Seen: ${early.internal_first_seen_at ? localTime(early.internal_first_seen_at) : early.internal_first_seen_status || "NOT AVAILABLE"}`,
    `Internal Bridge First Seen: ${localTime(early.internal_bridge_first_seen_at)}`,
    `Internal Peak: ${early.internal_peak_state || "—"} · ${localTime(early.internal_peak_at)}`,
    `Internal Current: Micro ${earlyInternal.micro_state || "—"} · Sonar ${earlyInternal.sonar_state || "—"} · Activity ${earlyInternal.activity_state || "—"} · score ${earlyInternal.attention_score ?? "—"}`,
    `Current BS Candidate: ${early.current_bs_present === true ? "YES" : early.current_bs_present === false ? "NO" : "UNKNOWN"}`,
    `Current BS Join: ${early.current_bs_joined ? "CAUSAL" : "NO"} · ${early.join_relation || "—"}`,
    `Current Gate: ${early.current_bs_status || "—"}`,
    `Current Blocker: ${early.current_blocker || "—"}`,
    `Current Plan / READY: ${early.current_plan_available ? "PLAN YES" : "PLAN NO"} / ${early.current_ready ? "READY YES" : "READY NO"}`,
    `Canonical Geometry: ${consumer.canonical_plan_geometry_available === true ? "AVAILABLE · NOT ENTRY AUTHORITY" : consumer.available ? "NOT AVAILABLE" : "—"}`,
    `PAPER Admission / Position: ${consumer.paper_admission_state || "—"} / ${consumer.paper_position_state || "—"}`,
    `PAPER Rejection Reasons:\n${deepListText(consumer.paper_rejection_reasons)}`,
    `FAST Admission Lifecycle: ${consumer.fast_admission_lifecycle_state || "—"}`,
    `Current FAST Episode: ${consumer.available ? consumer.current_fast_strength_episode_id || "NONE" : "—"}`,
    `Pending Decision: ${consumer.pending_decision_state || "—"}`,
    `Consumer Actionability: ${consumer.consumer_actionability_state || "—"}`,
    `Consumer Identity: ${consumer.exact_identity_complete === true && consumer.exact_identity_match === true ? "EXACT" : consumer.available ? "INCOMPLETE / MISMATCH" : "—"}`,
    `Sonar Current: ${sonar.current_state || "—"} · score ${sonar.current_score ?? "—"} · ${sonar.current_pulse || "—"}`,
    `Sonar First / Last: ${localTime(sonar.first_seen_at)} / ${localTime(sonar.last_seen_at)}`,
    `Sonar Peak: ${sonar.peak_state || "—"} · score ${sonar.peak_score ?? "—"} · ${localTime(sonar.peak_detected_at)}`,
    `Peak Flags:\n${deepListText(sonar.peak_evidence_flags)}`,
    `Mover Rank 1H / 4H / 24H: ${mover.gainer_rank_1h ?? "—"} / ${mover.gainer_rank_4h ?? "—"} / ${mover.gainer_rank_24h ?? "—"}`,
    `Mover Δ 1H / 4H / 24H: ${mover.gainer_rank_delta_1h ?? "—"} / ${mover.gainer_rank_delta_4h ?? "—"} / ${mover.gainer_rank_delta_24h ?? "—"}`,
    `Window Alignment: ${mover.window_alignment || "—"}`,
  ].join("\n");

  const blockerChain = (structure.blocker_chain || []).map(item => {
    const codes = Array.isArray(item.codes) ? item.codes.join(",") : "—";
    return `[${item.phase || "—"}] ${item.label || "—"} · ${item.status || "—"} · ${codes}`;
  });
  const structureText = [
    `4H / 1H: ${structure.structure_4h || "—"} / ${structure.structure_1h || "—"}`,
    `Score Structure / Flow / Freshness: ${structure.score_structure ?? "—"} / ${structure.score_flow ?? "—"} / ${structure.score_freshness ?? "—"}`,
    `Score RS / Room / Liquidity: ${structure.score_relative_strength ?? "—"} / ${structure.score_room ?? "—"} / ${structure.score_liquidity ?? "—"}`,
    `RS24 / RS7 vs BTC: ${fmtPct(structure.rs_24h_vs_btc_pct)} / ${fmtPct(structure.rs_7d_vs_btc_pct)}`,
    `Flow / Freshness: ${structure.flow_state || "—"} / ${structure.freshness_state || "—"}`,
    `Magnitude Room (obs): ${fmtPct(structure.room_to_30d_high_pct)}`,
    `Vol accel 1H / 4H: ${fmtNum(structure.volume_accel_1h,2)}x / ${fmtNum(structure.volume_accel_4h,2)}x`,
    `Taker Buy 1H: ${structure.taker_buy_ratio_1h == null ? "—" : fmtPct(Number(structure.taker_buy_ratio_1h) * 100)}`,
    `Structure Reasons:\n${deepListText(structure.structure_reasons)}`,
    `Root Blocker: ${deepBlockerText(structure.root_blocker)}`,
    `Blocker Chain:\n${deepListText(blockerChain)}`,
  ].join("\n");

  const targetRows = Array.isArray(targets.targets) ? targets.targets : [];
  const targetsHtml = targets.available
    ? `
      <div class="candidate-kv">
        <span>Plan State</span><strong>${targets.plan_state || "—"}</strong>
        <span>Entry Reference</span><strong>${fmtPrice(targets.entry_reference)}</strong>
        <span>Invalidation</span><strong>${fmtPrice(targets.invalid_below)}</strong>
        <span>TP Progress</span><strong>${targets.highest_tp_hit ?? 0}/${targets.target_count ?? targetRows.length}</strong>
      </div>
      <ul class="deep-target-list">
        ${targetRows.map(target => `<li><strong>${target.label || "TP" + (target.level ?? "")}</strong> · ${fmtPrice(target.price)} · ${target.return_pct == null ? "return —" : fmtPct(target.return_pct)}</li>`).join("")}
      </ul>
    `
    : `<p class="deep-empty">Extended targets tidak tersedia: ${targets.reason || "NO_CURRENT_PLAN_GEOMETRY"}. MAGNITUDE ROOM bukan ACTIVE TARGET PATH.</p>`;

  let title = "Detection Evidence";
  let body = `<pre>${detectionText}</pre>`;
  if (section === "structure") {
    title = "Full Structure";
    body = `<pre>${structureText}</pre>`;
  } else if (section === "targets") {
    title = "Extended Targets";
    body = targetsHtml;
  }

  content.className = "candidate-deep-grid candidate-deep-single";
  content.innerHTML = `
    <details open data-deep-section="${section}">
      <summary>${title}</summary>
      ${body}
    </details>
  `;
  status.textContent = `Loaded · ${title} · ${payload?.model || "—"} · ${localTime(payload?.source_evaluated_at)} · presentation only`;
}

function setDeepActionButtonsDisabled(disabled) {
  $("showDetectionEvidenceBtn").disabled = disabled;
  $("showFullStructureBtn").disabled = disabled;
  $("showExtendedTargetsBtn").disabled = disabled;
}

function renderDeepDetailState(symbol) {
  const content = $("deepDetailContent");
  const status = $("deepDetailStatus");
  if (!content || !status) return;
  const cached = currentDeepDetail(symbol);
  if (cached?.lastSection && DEEP_DETAIL_ACTIONS.has(cached.lastSection)) {
    renderDeepDetailPayload(cached.payload, cached.lastSection);
    return;
  }
  content.className = "deep-empty";
  content.textContent = "Deep detail belum dimuat. Gunakan salah satu aksi Detection Evidence / Full Structure / Extended Targets.";
  status.textContent = "Lazy · no deep request yet";
}

async function loadCandidateDeepDetail(section) {
  if (!DEEP_DETAIL_ACTIONS.has(section)) return;
  const selected = state.selected;
  const symbol = selected?.symbol;
  if (!symbol) return;
  const selectionVersion = state.selectionVersion;

  const cached = currentDeepDetail(symbol);
  if (cached) {
    cached.lastSection = section;
    renderDeepDetailPayload(cached.payload, section);
    return;
  }

  cancelDeepDetailRequest();
  const requestSeq = state.deepDetailRequestSeq;
  const controller = new AbortController();
  state.deepDetailAbort = controller;
  const status = $("deepDetailStatus");
  if (status) status.textContent = `Loading ${section} · bounded per-symbol…`;

  try {
    const response = await fetch("/api/v2/candidate-detail/" + encodeURIComponent(symbol), {
      cache: "no-store",
      signal: controller.signal,
    });
    if (!response.ok) throw new Error("deep detail unavailable");
    const payload = await response.json();
    if (requestSeq !== state.deepDetailRequestSeq || selectionVersion !== state.selectionVersion || state.selected?.symbol !== symbol) return;
    if (String(payload.symbol || "").toUpperCase() !== String(symbol).toUpperCase()) return;
    if (!deepPayloadMatchesSelection(state.selected, payload)) return;
    const currentSource = state.payload?.ui?.source_evaluated_at || null;
    if (currentSource && payload.source_evaluated_at !== currentSource) return;

    state.deepDetailCache.set(symbol, {
      payload,
      sourceEvaluatedAt: payload.source_evaluated_at || null,
      fetchedAt: Date.now(),
      lastSection: section,
    });
    renderDeepDetailPayload(payload, section);
  } catch (error) {
    if (error?.name === "AbortError") return;
    if (requestSeq !== state.deepDetailRequestSeq || selectionVersion !== state.selectionVersion || state.selected?.symbol !== symbol) return;
    const content = $("deepDetailContent");
    if (content) {
      content.className = "deep-empty";
      content.textContent = "Deep detail sementara tidak tersedia. Basic Candidate Detail tetap authoritative.";
    }
    if (status) status.textContent = "Deep detail unavailable";
  } finally {
    if (requestSeq === state.deepDetailRequestSeq) state.deepDetailAbort = null;
  }
}

function copyDetailValuePresent(value) {
  return value !== null
    && value !== undefined
    && value !== ""
    && value !== "—"
    && value !== "-";
}

function copyDetailField(rows, label, value) {
  if (copyDetailValuePresent(value)) rows.push(`${label}: ${value}`);
}

function copyDetailSection(lines, title, rows) {
  const values = rows.filter(copyDetailValuePresent);
  if (!values.length) return;
  lines.push("", title, ...values);
}

function copyDetailCurrentContext(selection) {
  if (!selection?.symbol) return null;
  const symbol = selection.symbol;
  if (selection.external) {
    const sourceRow = currentExternalRow(selection);
    if (!sourceRow || !selectionIdentityMatches(selection.selectionIdentity, sourceRow, selection.source)) return null;
    return {
      symbol,
      candidate: rotationCandidateForSymbol(symbol),
      sourceRow,
      plan: selection.source === "READY_PENDING" && currentRealPlan(sourceRow)
        ? sourceRow
        : currentRealPlanForSymbol(symbol),
    };
  }

  const candidate = rotationCandidateForSymbol(symbol);
  if (!candidate || !selectionIdentityMatches(selection.selectionIdentity, candidate, selection.source)) return null;
  return {
    symbol,
    candidate,
    sourceRow: candidate,
    plan: currentRealPlanForSymbol(symbol),
  };
}

function copyDetailMarketFreshness() {
  const movers = effectiveMarketMovers(state.payload || {});
  if (!movers?.model) return null;
  const freshness = movers.freshness || {};
  if (movers.model === "SPOT_V4_WEB_MARKET_MOVER_STREAM_V1") {
    const status = freshness.connected && !freshness.stale ? "LIVE" : "RECOVERING";
    const age = freshness.max_event_age_ms == null ? null : `${Math.round(Number(freshness.max_event_age_ms))}ms`;
    return [status, age].filter(Boolean).join(" · ");
  }
  return "PRODUCER FALLBACK";
}

function candidateHumanReadableDetailText(selection) {
  const context = copyDetailCurrentContext(selection);
  if (!context) return "";

  const { symbol, candidate, sourceRow, plan } = context;
  const early = detailEarlyEvidenceRow(symbol, sourceRow);
  const consumer = detailConsumerState(early);
  const sonar = detailSonarRow(symbol);
  const peak = detailSonarPeak(sonar);
  const useEarlyActionability = Boolean(early && selection.source === "EARLY_EVIDENCE");
  const action = useEarlyActionability
    ? detailEarlyActionability(early, plan)
    : candidate
      ? detailActionability(candidate, plan)
      : early
        ? detailEarlyActionability(early, plan)
        : detailActionability(candidate, plan);
  const next = useEarlyActionability
    ? detailEarlyNextConditions(early, plan)
    : candidate
      ? detailNextConditions(candidate, plan)
      : early
        ? detailEarlyNextConditions(early, plan)
        : detailNextConditions(candidate, plan);
  const horizon = detailHorizonContext(candidate, plan, selection.source);
  const deepCached = currentDeepDetail(symbol);
  const deep = deepCached?.payload || null;
  const deepSection = deepCached?.lastSection || null;
  const price = plan?.current_price
    ?? candidate?.price
    ?? sourceRow?.current_price
    ?? sourceRow?.price
    ?? sourceRow?.external_current_state?.price
    ?? null;
  const observedAt = plan?.observed_at
    || plan?.decision_at
    || candidate?.observed_at
    || sourceRow?.observed_at
    || state.payload?.ui?.source_evaluated_at
    || null;

  const lines = ["BOTTRADE SPOT — CANDIDATE DETAIL", "", `Symbol: ${symbol}`];
  copyDetailField(lines, "Observed At", observedAt ? localTime(observedAt) : null);
  copyDetailField(lines, "Market Freshness", copyDetailMarketFreshness());
  copyDetailField(lines, "BS Freshness", candidate?.freshness_state || state.payload?.ui?.status || null);
  copyDetailField(lines, "Selected From", selectionSourceLabel(selection.source));

  const structure = [
    candidate?.structure_4h ? `4H ${candidate.structure_4h}` : null,
    candidate?.structure_1h ? `1H ${candidate.structure_1h}` : null,
  ].filter(Boolean).join(" · ");
  const rs = [
    candidate?.rs_24h_vs_btc_pct != null ? `24H ${fmtPct(candidate.rs_24h_vs_btc_pct)}` : null,
    candidate?.rs_7d_vs_btc_pct != null ? `7D ${fmtPct(candidate.rs_7d_vs_btc_pct)}` : null,
    !candidate && sonar?.features?.rs_1h_vs_btc_pct != null ? `1H ${fmtPct(sonar.features.rs_1h_vs_btc_pct)}` : null,
  ].filter(Boolean).join(" · ");
  const flow = [
    candidate?.flow_state || null,
    candidate?.taker_buy_ratio_1h != null ? `taker ${fmtPct(Number(candidate.taker_buy_ratio_1h) * 100)}` : null,
  ].filter(Boolean).join(" · ");
  const stage = candidate?.rotation_state
    || candidate?.status
    || sourceRow?.ui_status
    || sourceRow?.lifecycle_state
    || sourceRow?.current_bs_status
    || sourceRow?.window_alignment
    || sourceRow?.sonar_state
    || null;

  const currentRows = [];
  copyDetailField(currentRows, "Price", price == null ? null : fmtPrice(price));
  copyDetailField(currentRows, "Rotation / Status", stage ? statusLabel(stage) : null);
  copyDetailField(currentRows, "Structure", structure || null);
  copyDetailField(currentRows, "RS vs BTC", rs || null);
  copyDetailField(currentRows, "Flow", flow || null);
  copyDetailField(currentRows, "Anti-Chase", detailAntiChaseText(candidate));
  copyDetailField(currentRows, "Horizon", horizon?.horizon || null);
  copyDetailField(currentRows, "Expected Start", horizon?.start?.label || null);
  copyDetailField(currentRows, "Expected Move", detailExpectedMoveText(candidate, plan));
  copyDetailSection(lines, "01 CURRENT CONDITION", currentRows);

  const sonarRows = [];
  copyDetailField(sonarRows, "External Detected", early ? "YES" : "NO");
  copyDetailField(sonarRows, "External First Seen", early?.external_first_seen_at ? localTime(early.external_first_seen_at) : null);
  copyDetailField(sonarRows, "External Peak", detailEarlyPeakText(early));
  copyDetailField(sonarRows, "External Persistence", detailEarlyPersistenceText(early));
  copyDetailField(sonarRows, "Internal Detected", early ? detailEarlyInternalDetected(early) : null);
  copyDetailField(sonarRows, "Internal First Seen", early
    ? early.internal_first_seen_at
      ? localTime(early.internal_first_seen_at)
      : early.internal_first_seen_status || "NOT AVAILABLE"
    : null);
  copyDetailField(sonarRows, "Internal Peak", early?.internal_peak_state
    ? `${early.internal_peak_state}${early.internal_peak_at ? " · " + localTime(early.internal_peak_at) : ""}`
    : null);
  copyDetailField(sonarRows, "Internal Current", detailEarlyInternalCurrent(early));
  copyDetailField(sonarRows, "Current BS Candidate", early ? detailEarlyCurrentBsLabel(early) : null);
  copyDetailField(sonarRows, "Current Gate", early?.current_bs_status || null);
  copyDetailField(sonarRows, "Canonical Geometry", consumer
    ? consumer.canonical_plan_geometry_available === true
      ? "AVAILABLE · NOT ENTRY AUTHORITY"
      : "NOT AVAILABLE"
    : null);
  copyDetailField(sonarRows, "PAPER Admission", consumer?.paper_admission_state || null);
  copyDetailField(sonarRows, "PAPER Position", consumer?.paper_position_state || null);
  copyDetailField(sonarRows, "PAPER Reason", consumer ? detailConsumerReason(consumer) : null);
  copyDetailField(sonarRows, "FAST Admission Lifecycle", consumer?.fast_admission_lifecycle_state || null);
  copyDetailField(sonarRows, "Current FAST Episode", consumer
    ? consumer.current_fast_strength_episode_id || "NONE"
    : null);
  copyDetailField(sonarRows, "Pending Decision", consumer?.pending_decision_state || null);
  copyDetailField(sonarRows, "Consumer State", consumer?.consumer_actionability_state || null);
  copyDetailField(sonarRows, "Detection", detailSonarDetectionStatus(candidate, plan, sonar, peak));
  copyDetailField(sonarRows, "First Detected", sonar?.first_seen_at ? localTime(sonar.first_seen_at) : null);
  copyDetailField(sonarRows, "Peak", peak.state
    ? `${peak.state}${peak.score == null ? "" : " · score " + peak.score}`
    : null);
  copyDetailField(sonarRows, "Peak Detected", peak.detectedAt ? localTime(peak.detectedAt) : null);
  copyDetailField(sonarRows, "Current", sonar?.sonar_state
    ? `${sonar.sonar_state}${sonar.attention_score == null ? "" : " · score " + sonar.attention_score}`
    : null);
  copyDetailField(sonarRows, "Pulse", sonar?.sonar_pulse_label || null);
  copyDetailSection(lines, "02 SONAR / EARLY DETECTION", sonarRows);

  const actionRows = [];
  copyDetailField(actionRows, "Entry Now", action.entryNow);
  copyDetailField(actionRows, "Status", action.status);
  copyDetailField(actionRows, "Main Reason", action.reason);
  copyDetailSection(lines, "03 CURRENT ACTIONABILITY", actionRows);

  copyDetailSection(lines, "04 NEXT CONDITION", next.filter(Boolean).map(item => "• " + item));

  if (detailPlanEvidenceSafe(plan)) {
    const targets = (plan.targets || []).filter(target => Number.isFinite(Number(target?.price)) && Number(target.price) > 0);
    const planRows = [];
    copyDetailField(planRows, "Status", statusLabel(plan.ui_status || plan.lifecycle_state || plan.position_state));
    const lane = canonicalLane(plan);
    copyDetailField(planRows, "Lane", lane === "—" ? null : lane);
    copyDetailField(planRows, "Public Signal", plan.public_signal_id || null);
    copyDetailField(planRows, "Signal ID", plan.signal_id || null);
    copyDetailField(planRows, "Strategy", plan.strategy_id || null);
    copyDetailField(planRows, "Profile", plan.profile_id || null);
    const entry = Number(plan.entry_reference);
    const fill = Number(plan.fill_price);
    const invalid = Number(plan.invalid_below);
    copyDetailField(planRows, "Entry Reference", Number.isFinite(entry) && entry > 0 ? fmtPrice(entry) : null);
    copyDetailField(planRows, "Fill", plan.fill_price != null && Number.isFinite(fill) && fill > 0 ? fmtPrice(fill) : null);
    copyDetailField(planRows, "Invalidation", Number.isFinite(invalid) && invalid > 0 ? fmtPrice(invalid) : null);
    targets.slice(0, 2).forEach((target, index) => {
      const label = target.label || "TP" + (target.level ?? index + 1);
      const value = target.return_pct == null
        ? fmtPrice(target.price)
        : `${fmtPrice(target.price)} · ${fmtPct(target.return_pct)}`;
      copyDetailField(planRows, label, value);
    });
    copyDetailField(planRows, "Plan Observed", plan.observed_at || plan.decision_at ? localTime(plan.observed_at || plan.decision_at) : null);
    copyDetailSection(lines, "05 SIGNAL / TRADE PLAN", planRows);
  }

  if (detailPlanEvidenceSafe(plan) && planHasValidGeometry(plan)) {
    const entry = Number(plan.entry_reference);
    const invalid = Number(plan.invalid_below);
    const targets = (plan.targets || []).filter(target => Number.isFinite(Number(target?.price)) && Number(target.price) > 0);
    const t1 = targets[0];
    const risk = Math.abs(entry - invalid) / entry * 100;
    const tp1Edge = t1?.return_pct != null
      ? Number(t1.return_pct)
      : (Number(t1?.price) - entry) / entry * 100;
    const riskRows = [];
    copyDetailField(riskRows, "Structural Risk", fmtPct(risk));
    copyDetailField(riskRows, "TP1 Edge", Number.isFinite(tp1Edge) ? fmtPct(tp1Edge) : null);
    copyDetailField(riskRows, "Magnitude Room (obs)", candidate?.room_to_30d_high_pct == null ? null : fmtPct(candidate.room_to_30d_high_pct));
    copyDetailField(riskRows, "Liquidity Score", candidate?.score_liquidity == null ? null : fmtNum(candidate.score_liquidity, 1));
    copyDetailField(riskRows, "TP Progress", `${plan.highest_tp_hit ?? 0}/${plan.target_count ?? targets.length}`);
    const hasMfe = plan.mfe_pct !== null && plan.mfe_pct !== undefined && plan.mfe_pct !== "" && Number.isFinite(Number(plan.mfe_pct));
    const hasMae = plan.mae_pct !== null && plan.mae_pct !== undefined && plan.mae_pct !== "" && Number.isFinite(Number(plan.mae_pct));
    copyDetailField(riskRows, "MFE / MAE", hasMfe && hasMae ? `${fmtPct(plan.mfe_pct)} / ${fmtPct(plan.mae_pct)}` : null);
    copyDetailSection(lines, "06 RISK / TARGET / ROOM", riskRows);
  }

  if (deep && deepSection === "detection") {
    const d = deep.detection_evidence || {};
    const s = d.sonar || {};
    const rows = [];
    copyDetailField(rows, "Reasons", (d.reasons || []).filter(Boolean).join(", ") || null);
    copyDetailField(rows, "Early Expansion", d.early_spot_expansion_state || null);
    copyDetailField(rows, "Sonar Current", s.current_state || null);
    copyDetailField(rows, "Sonar Peak", s.peak_state || null);
    copyDetailSection(lines, "DEEP DETAIL — DETECTION EVIDENCE", rows);
  } else if (deep && deepSection === "structure") {
    const st = deep.full_structure || {};
    const rows = [];
    copyDetailField(rows, "4H Structure", st.structure_4h || null);
    copyDetailField(rows, "1H Structure", st.structure_1h || null);
    copyDetailField(rows, "Magnitude Room", st.room_to_30d_high_pct == null ? null : fmtPct(st.room_to_30d_high_pct));
    copyDetailField(rows, "Structure Reasons", (st.structure_reasons || []).filter(Boolean).join(", ") || null);
    copyDetailField(rows, "Root Blocker", st.root_blocker?.code ? deepBlockerText(st.root_blocker) : null);
    copyDetailSection(lines, "DEEP DETAIL — FULL STRUCTURE", rows);
  } else if (deep && deepSection === "targets") {
    const t = deep.extended_targets || {};
    const rows = [];
    copyDetailField(rows, "Plan State", t.plan_state || null);
    if (t.available) {
      copyDetailField(rows, "Entry Reference", t.entry_reference == null ? null : fmtPrice(t.entry_reference));
      copyDetailField(rows, "Invalidation", t.invalid_below == null ? null : fmtPrice(t.invalid_below));
      copyDetailField(rows, "Active Target Path", (t.targets || []).map(x => {
        const label = x.label || "TP" + (x.level ?? "");
        return `${label} ${fmtPrice(x.price)}`;
      }).join(" · ") || null);
    } else {
      copyDetailField(rows, "Active Target Path", "NOT ACTIVE / NO CURRENT PLAN GEOMETRY");
    }
    copyDetailSection(lines, "DEEP DETAIL — EXTENDED TARGETS", rows);
  }

  lines.push("", "Presentation only · Detection / ranking ≠ BUY / READY / execution.");
  return lines.join("\n");
}

function renderCandidateDetailV2(c, source="ROTATION", sourceRow=null) {
  const symbol = c?.symbol || sourceRow?.symbol || state.selected?.symbol || "—";
  const sourceReadyPlan = source === "READY_PENDING" && currentRealPlan(sourceRow) ? sourceRow : null;
  const plan = sourceReadyPlan || currentRealPlanForSymbol(symbol);
  const early = detailEarlyEvidenceRow(symbol, sourceRow);
  const consumer = detailConsumerState(early);
  const sonar = detailSonarRow(symbol);
  const peak = detailSonarPeak(sonar);
  const detectionStatus = detailSonarDetectionStatus(c, plan, sonar, peak);
  const useEarlyActionability = Boolean(early && source === "EARLY_EVIDENCE");
  const action = useEarlyActionability
    ? detailEarlyActionability(early, plan)
    : c
      ? detailActionability(c, plan)
      : early
        ? detailEarlyActionability(early, plan)
        : detailActionability(c, plan);
  const nextConditions = useEarlyActionability
    ? detailEarlyNextConditions(early, plan)
    : c
      ? detailNextConditions(c, plan)
      : early
        ? detailEarlyNextConditions(early, plan)
        : detailNextConditions(c, plan);
  const horizon = detailHorizonContext(c, plan, source);
  const price = plan?.current_price
    ?? c?.price
    ?? sourceRow?.current_price
    ?? sourceRow?.price
    ?? sourceRow?.external_current_state?.price
    ?? null;
  const movement = c?.rotation_state
    || c?.status
    || sourceRow?.current_bs_status
    || sourceRow?.window_alignment
    || sourceRow?.sonar_state
    || null;

  const structureParts = [];
  if (c?.structure_4h) structureParts.push(`4H ${c.structure_4h}`);
  if (c?.structure_1h) structureParts.push(`1H ${c.structure_1h}`);

  const rsParts = [];
  if (c?.rs_24h_vs_btc_pct != null) rsParts.push(`24H ${fmtPct(c.rs_24h_vs_btc_pct)}`);
  if (c?.rs_7d_vs_btc_pct != null) rsParts.push(`7D ${fmtPct(c.rs_7d_vs_btc_pct)}`);
  if (!rsParts.length && sonar?.features?.rs_1h_vs_btc_pct != null) {
    rsParts.push(`1H ${fmtPct(sonar.features.rs_1h_vs_btc_pct)}`);
  }

  const flowParts = [];
  if (c?.flow_state) flowParts.push(c.flow_state);
  if (c?.taker_buy_ratio_1h != null) flowParts.push(`taker ${fmtPct(Number(c.taker_buy_ratio_1h) * 100)}`);

  const conditionRows = [
    ["Price", price == null ? null : fmtPrice(price)],
    ["Selected From", selectionSourceLabel(source)],
    ["Rotation / Status", movement ? statusLabel(movement) : null],
    ["Structure", structureParts.length ? structureParts.join(" · ") : null],
    ["RS vs BTC", rsParts.length ? rsParts.join(" · ") : null],
    ["Flow", flowParts.length ? flowParts.join(" · ") : null],
    ["Anti-Chase", detailAntiChaseText(c)],
    ["Horizon", horizon?.horizon || null],
    ["Expected Start", horizon?.start?.label || null],
    ["Expected Move", detailExpectedMoveText(c, plan)],
  ];

  const sonarRows = [
    ["External Detected", early ? "YES" : "NO"],
    ["External First Seen", early?.external_first_seen_at ? localTime(early.external_first_seen_at) : null],
    ["External Peak", detailEarlyPeakText(early)],
    ["External Persistence", detailEarlyPersistenceText(early)],
    ["External Freshness", early?.freshness_state || null],
    ["Internal Detected", early ? detailEarlyInternalDetected(early) : null],
    ["Internal First Seen", early
      ? early.internal_first_seen_at
        ? localTime(early.internal_first_seen_at)
        : early.internal_first_seen_status || "NOT AVAILABLE"
      : null],
    ["Internal Peak", early?.internal_peak_state
      ? `${early.internal_peak_state}${early.internal_peak_at ? " · " + localTime(early.internal_peak_at) : ""}`
      : null],
    ["Internal Current", detailEarlyInternalCurrent(early)],
    ["Current BS Candidate", early ? detailEarlyCurrentBsLabel(early) : null],
    ["Current Gate", early?.current_bs_status || null],
    ["Canonical Geometry", consumer
      ? consumer.canonical_plan_geometry_available === true
        ? "AVAILABLE · NOT ENTRY AUTHORITY"
        : "NOT AVAILABLE"
      : null],
    ["PAPER Admission", consumer?.paper_admission_state || null],
    ["PAPER Position", consumer?.paper_position_state || null],
    ["PAPER Reason", consumer ? detailConsumerReason(consumer) : null],
    ["FAST Admission Lifecycle", consumer?.fast_admission_lifecycle_state || null],
    ["Current FAST Episode", consumer
      ? consumer.current_fast_strength_episode_id || "NONE"
      : null],
    ["Pending Decision", consumer?.pending_decision_state || null],
    ["Consumer State", consumer?.consumer_actionability_state || null],
    ["Detection", detectionStatus],
    ["First Detected", sonar?.first_seen_at ? localTime(sonar.first_seen_at) : null],
    ["Peak", peak.state ? `${peak.state}${peak.score == null ? "" : " · score " + peak.score}` : null],
    ["Peak Detected", peak.detectedAt ? localTime(peak.detectedAt) : null],
    ["Current", sonar?.sonar_state ? `${sonar.sonar_state}${sonar.attention_score == null ? "" : " · score " + sonar.attention_score}` : null],
    ["Pulse", sonar?.sonar_pulse_label || (sonar ? "x" + Number(sonar.sonar_pulse_count || 0) : null)],
  ];

  const actionRows = [
    ["Entry Now", action.entryNow],
    ["Status", action.status],
    ["Main Reason", action.reason],
  ];

  $("candidateDetailTitle").textContent = `Candidate Detail — ${symbol}`;
  $("detail").className = "detail candidate-detail-v2 candidate-detail-v3";
  $("detail").innerHTML = `
    <section class="candidate-section" data-detail-section="01">
      <div class="candidate-section-head"><span class="candidate-section-index">01</span><span class="candidate-section-title">CURRENT CONDITION</span></div>
      <div class="candidate-kv">${detailKvRows(conditionRows)}</div>
    </section>

    <section class="candidate-section" data-detail-section="02">
      <div class="candidate-section-head"><span class="candidate-section-index">02</span><span class="candidate-section-title">SONAR / EARLY DETECTION</span></div>
      <div class="candidate-kv">${detailKvRows(sonarRows)}</div>
      <p class="candidate-note">${early
        ? "Early Evidence + Sonar are read-only detection context; historical detection never becomes entry authority."
        : sonar || peak.state
          ? "Sonar evidence is read-only detection context; history never becomes entry authority."
          : "No bounded Early Evidence / current strong Sonar evidence."}</p>
    </section>

    <section class="candidate-section" data-detail-section="03">
      <div class="candidate-section-head"><span class="candidate-section-index">03</span><span class="candidate-section-title">CURRENT ACTIONABILITY</span></div>
      <div class="candidate-kv">${detailKvRows(actionRows)}</div>
    </section>

    <section class="candidate-section" data-detail-section="04">
      <div class="candidate-section-head"><span class="candidate-section-index">04</span><span class="candidate-section-title">NEXT CONDITION</span></div>
      <ul class="candidate-next">
        ${nextConditions.map(item => `<li>${item}</li>`).join("")}
      </ul>
    </section>

    ${detailSignalPlanHtml(plan)}
    ${detailRiskHtml(c, plan)}
    <section class="candidate-deep-shell" aria-label="Lazy deep detail">
      <div class="candidate-deep-head">
        <strong>Deep Detail</strong>
        <span id="deepDetailStatus" class="candidate-deep-status">Lazy · not fetched</span>
      </div>
      <div id="deepDetailContent" class="deep-empty">Deep detail belum dimuat. Pilih Detection Evidence, Full Structure, atau Extended Targets bila diperlukan.</div>
    </section>
  `;
  setDeepActionButtonsDisabled(false);
  $("copyDetailBtn").disabled = false;
  $("clearDetailBtn").disabled = false;
  renderDeepDetailState(symbol);
}

async function loadCandidateSonar(symbol) {
  if (!symbol) return;
  const selectionVersion = state.selectionVersion;
  const cached = state.detailSonar.get(symbol);
  if (cached && Date.now() - cached.fetchedAt < AUTO_REFRESH_MS) return;

  const requestSeq = ++state.detailRequestSeq;
  try {
    const response = await fetch("/api/v2/sonar/" + encodeURIComponent(symbol), { cache: "no-store" });
    if (response.status === 404) {
      state.detailSonar.set(symbol, { row: null, fetchedAt: Date.now(), unavailable: false });
    } else {
      if (!response.ok) throw new Error("sonar detail unavailable");
      const data = await response.json();
      const peak = data.peak || {};
      const row = data.row ? {
        ...data.row,
        peak_state: peak.peak_state ?? null,
        peak_score: peak.peak_score ?? null,
        peak_detected_at: peak.peak_detected_at ?? null,
        peak_pulse_label: peak.peak_pulse_label ?? null,
        peak_current_top8: peak.current_top8 ?? false
      } : null;
      state.detailSonar.set(symbol, { row, fetchedAt: Date.now(), unavailable: false });
    }
  } catch (_) {
    state.detailSonar.set(symbol, { row: null, fetchedAt: Date.now(), unavailable: true });
  }

  if (
    requestSeq !== state.detailRequestSeq
    || selectionVersion !== state.selectionVersion
    || state.selected?.symbol !== symbol
  ) return;

  const selected = state.selected;
  let candidate = selected?.external ? rotationCandidateForSymbol(symbol) : selected;
  let row = selected;
  if (selected?.external) {
    row = currentExternalRow(selected);
    if (!row || !selectionIdentityMatches(selected.selectionIdentity, row, selected.source)) return;
  }
  renderCandidateDetailV2(candidate, selected?.source || "ROTATION", row);
}

function selectCandidate(c, rank, source="ROTATION") {
  const selectionVersion = nextSelectionVersion();
  cancelDeepDetailRequest();
  state.selected = {
    ...c,
    rank,
    source,
    external: false,
    selectionIdentity: selectionIdentity(c, source),
    selectionVersion,
  };
  renderRows(state.payload || {});
  renderDecisionBoard(state.payload || {});
  renderMarketMovers(state.payload || {});
  renderHorizonDecisionModel(state.payload || {});
  renderRotationReview(state.payload || {});
  renderActiveRows(state.payload || {});
  if (state.liveSonarPayload) renderLiveSonar(state.liveSonarPayload);
  if (state.recentSonarPayload) renderRecentStrongSonar(state.recentSonarPayload);
  renderCandidateDetailV2(c, source, c);
  syncCandidateWorkspaceButton();
  void loadCandidateSonar(c.symbol);
}

function liveAlertActive(row) {
  const current = String(row?.state || "").toUpperCase();
  const type = String(row?.alert_type || "").toUpperCase();
  if (type === "FOCUSED_POSITION_EVENT") return true;
  if (type === "CUSTOM_PLAN") return current === "ARMED" || current === "OPEN" || current.startsWith("TP");
  return current === "ARMED" || (Number(row?.trigger_count || 0) > 0 && current === "TRIGGERED");
}

function liveAlertServerEval(row) {
  return String(row?.last_eval_result || row?.tracker_state || row?.state || "—")
    .replaceAll("_", " ");
}

function liveAlertTelegram(row) {
  if (String(row?.alert_type || "").toUpperCase() === "FOCUSED_POSITION_EVENT") return "UI ONLY";
  const action = String(row?.telegram?.action || "").toUpperCase();
  if (action === "SENT" || action === "SEND_EVENT_NOTIFICATION") return "SENT";
  if (action === "EDIT_EVENT_NOTIFICATION") return "UPDATED";
  if (action === "NOOP_NON_MATERIAL") return "NO CHANGE";
  if (action === "NOOP_WAIT_EVENT" || (!action && String(row?.state || "").toUpperCase() === "ARMED")) return "WAIT";
  if (action === "NOOP_SUPERSEDED_NO_PRIOR") return "NO SEND";
  if (action === "DISABLED" || action === "TELEGRAM_DISABLED") return "DISABLED";
  if (action) return action.replaceAll("_", " ");
  return "—";
}

function liveAlertEntryDecision(row) {
  if (String(row?.alert_type || "").toUpperCase() !== "CUSTOM_PLAN") return null;
  const state = String(row?.state || "").toUpperCase();
  if (state === "ARMED") return "WAIT TRIGGER";
  if (state === "OPEN") {
    const status = String(row?.entry_recheck?.status || "WAIT_RECHECK").toUpperCase();
    if (status === "ENTRY_CONFIRMED") return "ENTRY CONFIRMED · cek manual";
    if (status === "ENTRY_WINDOW_EXPIRED") return "ENTRY EXPIRED · jangan BUY";
    if (status === "DATA_UNAVAILABLE") return "DATA UNAVAILABLE · jangan BUY";
    return "WAIT RECHECK · jangan BUY";
  }
  if (state.startsWith("TP")) return "TP TRACKING · bukan fill riil";
  return null;
}

function liveAlertWebDelivery(row) {
  return row ? "VISIBLE" : "—";
}

function liveAlertFamily(row) {
  const type = String(row?.alert_type || "").toUpperCase();
  const source = String(row?.source || "").toUpperCase();
  if (type === "FOCUSED_POSITION_EVENT" || source === "FOCUSED_POSITION_MANUAL_EVENT") return "FOCUSED POSITION · MANUAL";
  if (type === "BS_CONDITION" || source === "LIVE_FUNNEL_ONE_CLICK_ALERT") return "K6";
  return "CUSTOM";
}

function liveAlertKind(row) {
  const type = String(row?.alert_type || "").toUpperCase();
  if (type === "FOCUSED_POSITION_EVENT") return String(row?.event_label || "FOCUSED UPDATE");
  if (type === "BS_ENTRY") return "SIGNAL · BS ENTRY";
  if (type === "CUSTOM_PLAN") return "SIGNAL · CUSTOM";
  return "ALERT";
}

function liveAlertBannerSummary(row) {
  const symbol = String(row?.symbol || "—");
  const family = liveAlertFamily(row);
  const stateText = String(row?.state || "UPDATE").replaceAll("_", " ");
  if (family === "FOCUSED POSITION · MANUAL") {
    const summary = String(row?.intelligence_summary || row?.event_label || "UPDATE");
    return symbol + " · " + String(row?.event_label || "FOCUSED UPDATE") + " · " + summary;
  }
  if (family === "K6" && Number(row?.trigger_count || 0) > 0) {
    return symbol + " · K6 · BLOCKER CLEARED · trigger #" + Number(row.trigger_count || 0);
  }
  return symbol + " · " + family + " · " + stateText;
}

function liveAlertDetailItem(label, value) {
  const wrap = document.createElement("div");
  wrap.className = "live-alert-detail-item";
  const dt = document.createElement("span");
  dt.textContent = label;
  const dd = document.createElement("strong");
  dd.textContent = value == null || value === "" ? "—" : String(value);
  wrap.append(dt, dd);
  return wrap;
}

function liveAlertConditionText(condition) {
  if (!condition || typeof condition !== "object") return "—";
  const type = String(condition.type || "CONDITION");
  if (type === "PRICE_IN_ZONE") return "Harga masuk entry zone";
  if (condition.price != null) return type.replaceAll("_", " ") + " · " + fmtPrice(condition.price);
  if (condition.pct != null) return type.replaceAll("_", " ") + " · " + fmtPct(condition.pct);
  if (Array.isArray(condition.states)) return "BS status: " + condition.states.join(" / ");
  const suffix = [condition.timeframe, condition.within_bars ? "within " + condition.within_bars + " bars" : ""].filter(Boolean).join(" · ");
  return type.replaceAll("_", " ") + (suffix ? " · " + suffix : "");
}

function openLiveAlertDetail(row) {
  const dialog = $("liveAlertDetailDialog");
  const summary = $("liveAlertDetailSummary");
  const planSection = $("liveAlertDetailPlanSection");
  const planBox = $("liveAlertDetailPlan");
  const targetBox = $("liveAlertDetailTargets");
  const conditionBox = $("liveAlertDetailConditions");
  if (!dialog || !summary || !planSection || !planBox || !targetBox || !conditionBox) return;

  const kind = liveAlertKind(row);
  const family = liveAlertFamily(row);
  $("liveAlertDetailTitle").textContent = String(row.symbol || "—") + " · " + family;
  $("liveAlertDetailSubtitle").textContent = [row.public_signal_id || "—", kind, row.rule || "—"].join(" · ");

  summary.replaceChildren(
    liveAlertDetailItem("Source", family),
    liveAlertDetailItem("Status", row.state),
    liveAlertDetailItem("Type", row.alert_type),
    liveAlertDetailItem("Server Eval", liveAlertServerEval(row)),
    liveAlertDetailItem("Web Delivery", liveAlertWebDelivery(row)),
    liveAlertDetailItem("Telegram", liveAlertTelegram(row)),
    liveAlertDetailItem("Current Price", fmtPrice(row.current_price)),
    liveAlertDetailItem("Arm Price", fmtPrice(row.arm_price)),
    liveAlertDetailItem("Trigger Count", row.trigger_count || 0),
    liveAlertDetailItem("Triggered", localTime(row.triggered_at)),
    liveAlertDetailItem("Last Event", localTime(row.last_event_at)),
    liveAlertDetailItem("Updated", localTime(row.updated_at)),
    liveAlertDetailItem("Expires", localTime(row.expires_at))
  );
  if (String(row?.alert_type || "").toUpperCase() === "CUSTOM_PLAN") {
    const check = row.entry_recheck || {};
    summary.append(liveAlertDetailItem("Entry Decision", liveAlertEntryDecision(row)));
    if (Array.isArray(check.reason_codes) && check.reason_codes.length) {
      summary.append(liveAlertDetailItem("Alasan recheck", check.reason_codes.join(", ").replaceAll("_", " ")));
    }
    if (check.coin_5m_close != null) summary.append(liveAlertDetailItem("Coin 5M closed", fmtPrice(check.coin_5m_close)));
    if (check.btc_15m_close != null && check.btc_15m_ema21 != null) {
      summary.append(liveAlertDetailItem("BTC 15M / EMA21", fmtPrice(check.btc_15m_close) + " / " + fmtPrice(check.btc_15m_ema21)));
    }
    if (check.spot_buy_share_pct != null) summary.append(liveAlertDetailItem("Spot Buyer 5M", fmtPct(check.spot_buy_share_pct)));
    if (check.checked_at) summary.append(liveAlertDetailItem("Entry Recheck @", localTime(check.checked_at)));
  }
  if (family === "K6") {
    summary.append(
      liveAlertDetailItem("Opportunity", row.opportunity_id),
      liveAlertDetailItem("Expected Blocker", row.expected_blocker_code),
      liveAlertDetailItem("Expected Next", row.expected_next_condition)
    );
  }
  if (family === "FOCUSED POSITION · MANUAL") {
    summary.append(
      liveAlertDetailItem("Focused Position", row.focused_position_id),
      liveAlertDetailItem("Position Type", row.position_type),
      liveAlertDetailItem("Event", row.event_label),
      liveAlertDetailItem("Previous State", row.previous_internal_state),
      liveAlertDetailItem("Current State", row.internal_state),
      liveAlertDetailItem("Shadow UI", row.ui_state_shadow),
      liveAlertDetailItem("Confidence", row.confidence),
      liveAlertDetailItem("Return", row.current_return_pct == null ? "—" : fmtPct(row.current_return_pct, 2)),
      liveAlertDetailItem("MFE", row.mfe_pct == null ? "—" : fmtPct(row.mfe_pct, 2)),
      liveAlertDetailItem("MAE", row.mae_pct == null ? "—" : fmtPct(row.mae_pct, 2)),
      liveAlertDetailItem("Summary", row.intelligence_summary)
    );
  }

  const plan = row.custom_plan && typeof row.custom_plan === "object" ? row.custom_plan : null;
  // An alert's tracker OPEN / entry_filled_at does NOT mean an actual Binance BUY.
  if (plan && Number(row.trigger_count || 0) > 0 && row.custom_signal_id) {
    const btcReview = document.createElement("button");
    btcReview.type = "button";
    btcReview.className = "btn mini";
    btcReview.textContent = "Cek BTC Gate (sebelum entry)";
    btcReview.addEventListener("click", async () => {
      btcReview.disabled = true;
      try {
        const response = await fetch(
          "/api/v2/custom-signal/revalidation/" + encodeURIComponent(String(row.custom_signal_id)),
          { cache: "no-store" }
        );
        const result = await response.json();
        if (!response.ok) throw new Error(result?.detail || "REVALIDATION_FAILED");
        if (result?.entry_authorized !== false || result?.execution_effect !== "NONE"
            || result?.be_mutation !== false) throw new Error("AUTHORITY_INVALID");
        const label = document.createElement("p");
        label.className = "muted";
        const current = result.current_btc || {};
        const historical = result.historical_btc || {};
        label.textContent = "BTC Gate: " + String(result.status) +
          " · BTC sekarang " + (current.current_price == null ? "DATA STALE" : fmtPrice(current.current_price)) +
          " · Saat alarm " + String(historical.btc_gate_at_trigger || "UNKNOWN") +
          " · Coin RS/flow/OI/room BELUM divalidasi. BUKAN izin entry.";
        summary.appendChild(label);
      } catch (error) {
        showToast("BTC gate tidak tersedia: " + String(error?.message || error), 5500);
      } finally {
        btcReview.disabled = false;
      }
    });
    summary.appendChild(btcReview);
  }
  planSection.hidden = !plan;
  planBox.replaceChildren();
  targetBox.replaceChildren();
  if (plan) {
    const entry = plan.entry || {};
    planBox.replaceChildren(
      liveAlertDetailItem("Side", plan.side),
      liveAlertDetailItem("Timeframe", plan.timeframe),
      liveAlertDetailItem("Entry Zone", fmtPrice(entry.low) + " – " + fmtPrice(entry.high)),
      liveAlertDetailItem("Tracker Fill (SIM, bukan Binance)", fmtPrice(row.fill_price)),
      liveAlertDetailItem("Invalidation / SL", fmtPrice(plan.invalidation)),
      liveAlertDetailItem("TP Progress", "TP" + Number(row.highest_tp_hit || 0) + " / " + Number((plan.targets || []).length)),
      liveAlertDetailItem("MFE", fmtPct(row.mfe_pct || 0)),
      liveAlertDetailItem("MAE", fmtPct(row.mae_pct || 0))
    );
    const heading = document.createElement("strong");
    heading.textContent = "Targets";
    targetBox.appendChild(heading);
    (row.targets || []).forEach(target => {
      const chip = document.createElement("span");
      const hit = Number(target.level || 0) <= Number(row.highest_tp_hit || 0);
      chip.className = "live-alert-target-chip" + (hit ? " is-hit" : "");
      chip.textContent = String(target.label || ("TP" + target.level)) + " · " + fmtPrice(target.price) + (hit ? " · HIT" : "");
      targetBox.appendChild(chip);
    });
    if (plan.note) {
      const note = document.createElement("p");
      note.className = "muted live-alert-note";
      note.textContent = "Note: " + String(plan.note);
      targetBox.appendChild(note);
    }
  }

  conditionBox.replaceChildren();
  const conditions = plan?.conditions?.all;
  if (family === "FOCUSED POSITION · MANUAL") {
    const reasonCodes = Array.isArray(row?.reason_codes) ? row.reason_codes : [];
    if (reasonCodes.length) {
      reasonCodes.forEach(reason => {
        const item = document.createElement("div");
        item.className = "live-alert-condition-item";
        item.textContent = String(reason).replaceAll("_", " ");
        conditionBox.appendChild(item);
      });
    } else {
      const item = document.createElement("div");
      item.className = "live-alert-condition-item";
      item.textContent = String(row?.intelligence_summary || row?.event_label || "Focused update");
      conditionBox.appendChild(item);
    }
  } else if (Array.isArray(conditions) && conditions.length) {
    conditions.forEach(condition => {
      const item = document.createElement("div");
      item.className = "live-alert-condition-item";
      item.textContent = liveAlertConditionText(condition);
      conditionBox.appendChild(item);
    });
  } else {
    const item = document.createElement("div");
    item.className = "live-alert-condition-item";
    item.textContent = String(row.rule || "—");
    conditionBox.appendChild(item);
  }

  dialog.showModal();
}

// UI-only pagination: do not truncate server-side feed, alert authority or read-model.
const LIVE_ALERT_PAGE_SIZE = 3;
let liveAlertPageIndex = 0;
function moveLiveAlertPage(delta) {
  const pager = $("liveAlertPager");
  if (!pager || !state.customSignalPayload || !Number.isInteger(delta)) return;
  liveAlertPageIndex += delta;
  renderCustomSignalFeed(state.customSignalPayload);
}

// Live event feed and server-armed workspace alerts are separate API lanes.
// Join them for presentation only; never promote ARMED to an event/Telegram send.
function liveAlertVisibleServerRows(payload) {
  const events = Array.isArray(payload?.rows) ? payload.rows : [];
  const eventIds = new Set(events.map(x => String(x?.custom_signal_id || x?.id || "")).filter(Boolean));
  const armed = (Array.isArray(payload?.active_alerts) ? payload.active_alerts : [])
    .filter(x => x?.status === "ARMED" && x?.decision_authority === "NONE"
      && x?.execution_effect === "NONE")
    .filter(x => String(x?.id || "") && !eventIds.has(String(x.id)))
    .map(x => ({
      ...x,
      custom_signal_id: x.id,
      state: "ARMED",
      tracker_state: x.server_sync_state || "WAIT_TRIGGER",
      telegram: { action: "NOOP_WAIT_EVENT" },
      updated_at: x.last_eval_at || x.edited_at || x.armed_at || x.created_at,
      last_event_at: x.last_eval_at || x.armed_at || x.created_at,
    }));
  return [...events, ...armed];
}

function renderCustomSignalFeed(payload) {
  const rows = liveAlertVisibleServerRows(payload);
  const ordered = rows.filter(liveAlertActive).sort((a, b) =>
    (Date.parse(b.updated_at || b.last_event_at || "") || 0) -
    (Date.parse(a.updated_at || a.last_event_at || "") || 0));
  const seen = new Set();
  const activeRows = ordered.filter(row => {
    const key = [row.alert_type, row.source, row.symbol, row.state,
      row.public_signal_id, row.updated_at || row.last_event_at,
      row.last_eval_result, row.telegram?.action].join("|");
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
  const target = $("customSignalRows");
  const status = $("customSignalStatus");
  const banner = $("liveAlertBanner");
  const bannerKind = $("liveAlertBannerKind");
  const bannerText = $("liveAlertBannerText");
  const bannerTime = $("liveAlertBannerTime");
  if (!target || !status) return;

  if (
    payload?.decision_authority !== "NONE"
    || payload?.execution_effect !== "NONE"
    || payload?.signal_dev_mixed !== false
  ) {
    target.innerHTML = '<tr><td class="loading">Custom Signal feed blocked · authority invariant.</td></tr>';
    status.textContent = "FAIL CLOSED";
    if (banner) banner.hidden = true;
    const prev = $("liveAlertPrevBtn");
    const next = $("liveAlertNextBtn");
    const pageLabel = $("liveAlertPageStatus");
    if (prev) prev.disabled = true;
    if (next) next.disabled = true;
    if (pageLabel) pageLabel.textContent = "Tidak tersedia";
    return;
  }

  const totalPages = Math.max(1, Math.ceil(activeRows.length / LIVE_ALERT_PAGE_SIZE));
  liveAlertPageIndex = Math.max(0, Math.min(liveAlertPageIndex, totalPages - 1));
  const prev = $("liveAlertPrevBtn");
  const next = $("liveAlertNextBtn");
  const pageLabel = $("liveAlertPageStatus");
  if (prev) prev.disabled = liveAlertPageIndex === 0;
  if (next) next.disabled = liveAlertPageIndex >= totalPages - 1;
  if (pageLabel) pageLabel.textContent =
    "Halaman " + (liveAlertPageIndex + 1) + " / " + totalPages + " · " + activeRows.length + " alert";

  target.replaceChildren();
  if (!activeRows.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 1;
    td.className = "loading";
    td.textContent = "Belum ada notifikasi aktif.";
    tr.appendChild(td);
    target.appendChild(tr);
    if (banner) banner.hidden = true;
  } else {
    const start = liveAlertPageIndex * LIVE_ALERT_PAGE_SIZE;
    for (const row of activeRows.slice(start, start + LIVE_ALERT_PAGE_SIZE)) {
      const tr = document.createElement("tr");
      tr.className = "live-alert-row";
      tr.tabIndex = 0;
      tr.setAttribute("role", "button");
      tr.setAttribute("aria-label", "Buka detail " + String(row.symbol || "signal"));
      tr.addEventListener("click", () => openLiveAlertDetail(row));
      tr.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          openLiveAlertDetail(row);
        }
      });
      const kind = liveAlertKind(row);
      const family = liveAlertFamily(row);
      const fields = [
        ["Alert", family === "FOCUSED POSITION · MANUAL" ? "Focused Position" : family],
        ["Coin", row.symbol || "—"],
        ["State", String(row.state || "—").replaceAll("_", " ")],
        ["Server Eval", liveAlertServerEval(row)],
        ["Telegram", liveAlertTelegram(row)],
        ["Update", localTime(row.updated_at || row.last_event_at)]
      ];
      const entryDecision = liveAlertEntryDecision(row);
      if (entryDecision) fields.splice(3, 0, ["Entry Decision", entryDecision]);
      const td = document.createElement("td");
      const card = document.createElement("dl");
      card.className = "ops-alert-card";
      for (const [label, value] of fields) {
        const dt = document.createElement("dt");
        const dd = document.createElement("dd");
        dt.textContent = label;
        dd.textContent = value;
        card.append(dt, dd);
      }
      td.appendChild(card);
      tr.appendChild(td);
      target.appendChild(tr);
    }
  }

  const signalCount = activeRows.filter(row => liveAlertKind(row).startsWith("SIGNAL")).length;
  const alertCount = activeRows.length - signalCount;
  const armedCount = activeRows.filter(row => String(row.state || "").toUpperCase() === "ARMED").length;
  const telegramSent = activeRows.filter(row =>
    Number(row?.telegram?.message_id || 0) > 0
    || ["SENT", "SEND_EVENT_NOTIFICATION"].includes(String(row?.telegram?.action || "").toUpperCase())
  ).length;
  status.textContent =
    activeRows.length + " server-visible · " +
    armedCount + " armed · " +
    telegramSent + " Telegram sent · event-only";

  const latest = activeRows.find(row =>
    String(row?.alert_type || "").toUpperCase() === "FOCUSED_POSITION_EVENT"
    || Number(row?.trigger_count || 0) > 0
    || String(row?.state || "").toUpperCase() === "OPEN"
    || String(row?.state || "").toUpperCase().startsWith("TP")
  ) || null;
  if (latest && banner && bannerKind && bannerText && bannerTime) {
    const kind = liveAlertKind(latest);
    banner.hidden = false;
    banner.dataset.kind = kind.startsWith("SIGNAL")
      ? "SIGNAL"
      : (liveAlertFamily(latest) === "FOCUSED POSITION · MANUAL" ? "FOCUSED" : "ALERT");
    bannerKind.textContent = liveAlertFamily(latest) === "K6"
      ? "EVENT · K6"
      : (liveAlertFamily(latest) === "FOCUSED POSITION · MANUAL" ? "FOCUSED POSITION · MANUAL" : kind);
    bannerText.textContent = liveAlertBannerSummary(latest);
    bannerTime.textContent = localTime(latest.last_event_at || latest.updated_at);
  }

  const latestKey = latest
    ? [latest.public_signal_id, latest.state, latest.last_event_at].join("|")
    : null;
  if (state.customSignalLatestKey && latestKey && latestKey !== state.customSignalLatestKey) {
    showToast(
      liveAlertKind(latest) + " · " +
      String(latest.symbol || latest.public_signal_id || "") + " · " +
      String(latest.state || "UPDATE"),
      5000
    );
  }
  state.customSignalLatestKey = latestKey;
  state.customSignalPayload = payload;

  for (const row of activeRows) {
    if (String(row?.alert_type || "").toUpperCase() !== "BS_CONDITION") continue;
    const id = String(row?.custom_signal_id || "");
    if (!id) continue;
    state.blockerAlerts.set(id, {
      state: String(row?.state || "UNKNOWN").toUpperCase(),
      serverEval: liveAlertServerEval(row),
      telegram: liveAlertTelegram(row),
      updatedAt: row?.updated_at || null,
    });
  }
  if (state.payload) renderPrimary4(state.payload);
}

async function loadCustomSignalFeed() {
  try {
    const response = await fetch("/api/v2/custom-signal/feed?limit=20", {cache:"no-store"});
    const payload = await response.json();
    if (!response.ok) throw new Error(payload?.detail || ("HTTP_" + response.status));
    renderCustomSignalFeed(payload);
  } catch (err) {
    const target = $("customSignalRows");
    const status = $("customSignalStatus");
    if (target) target.innerHTML = '<tr><td colspan="8" class="loading">Custom Signal feed unavailable.</td></tr>';
    if (status) status.textContent = "UNAVAILABLE";
    if ($("liveAlertPrevBtn")) $("liveAlertPrevBtn").disabled = true;
    if ($("liveAlertNextBtn")) $("liveAlertNextBtn").disabled = true;
    if ($("liveAlertPageStatus")) $("liveAlertPageStatus").textContent = "Tidak tersedia";
  }
}

$("liveAlertPrevBtn")?.addEventListener("click", () => moveLiveAlertPage(-1));
$("liveAlertNextBtn")?.addEventListener("click", () => moveLiveAlertPage(1));

let customSignalRefreshTimer = null;
function scheduleCustomSignalRefresh() {
  clearInterval(customSignalRefreshTimer);
  customSignalRefreshTimer = setInterval(() => void loadCustomSignalFeed(), CUSTOM_SIGNAL_REFRESH_MS);
}

function renderFocusedPositions(payload) {
  const target = $("focusedPositionRows");
  const status = $("focusedPositionStatus");
  if (!target || !status) return;

  if (
    payload?.decision_authority !== "MANUAL_ADVISORY"
    || payload?.execution_effect !== "NONE"
    || payload?.deep_evidence_loaded !== false
    || Number(payload?.browser_binance_connections || 0) !== 0
  ) {
    target.innerHTML = '<tr><td colspan="2" class="loading">Focused Positions blocked · authority invariant.</td></tr>';
    status.textContent = "FAIL CLOSED";
    state.focusedPositionPayload = null;
    return;
  }

  const rows = Array.isArray(payload?.rows) ? payload.rows : [];
  target.replaceChildren();
  if (!rows.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 2;
    td.className = "loading";
    td.textContent = "Belum ada posisi manual yang dimonitor.";
    tr.appendChild(td);
    target.appendChild(tr);
  } else {
    for (const row of rows.slice(0, 12)) {
      const tr = document.createElement("tr");
      tr.className = "focused-position-row";
      tr.tabIndex = 0;
      tr.setAttribute("role", "button");
      tr.setAttribute("aria-label", "Open detail " + String(row.symbol || "focused position"));
      tr.addEventListener("click", (event) => {
        if (event.target?.closest?.("button")) return;
        void openFocusedPositionDetailDialog(row);
      });
      tr.addEventListener("keydown", (event) => {
        if (event.target?.closest?.("button")) return;
        if (event.key !== "Enter" && event.key !== " ") return;
        event.preventDefault();
        void openFocusedPositionDetailDialog(row);
      });

      const info = document.createElement("td");
      info.className = "focused-position-summary";
      const symbol = document.createElement("strong");
      symbol.textContent = String(row.symbol || "—");
      info.appendChild(symbol);
      const detail = document.createElement("dl");
      detail.className = "focused-ops-facts";
      const addFact = (label, value) => {
        const dt = document.createElement("dt");
        dt.textContent = label;
        const dd = document.createElement("dd");
        dd.textContent = value;
        detail.append(dt, dd);
      };
      const hasLivePrice = row.price_status === "FRESH" && row.current_price != null;
      addFact("Now", hasLivePrice ? fmtPrice(row.current_price) : "—");
      addFact("P/L", row.position_type === "WATCH_ONLY" || row.return_pct == null
        ? "—" : fmtPct(row.return_pct, 2));
      addFact("Type / Mode", row.position_type === "WATCH_ONLY"
        ? "WATCH ONLY" : String(row.mode || "—").replaceAll("_", " "));
      const intelligenceStatus = String(row.intelligence_status || "SHADOW_WARMING_UP").toUpperCase();
      const shadowState = String(row.shadow_ui_state || "").toUpperCase();
      const displayState = intelligenceStatus === "SHADOW_STALE"
        ? "WATCH" : shadowState || (row.position_type === "WATCH_ONLY" ? "WATCH" : "WARMING");
      addFact("Monitoring", "SHADOW · " + displayState +
        (intelligenceStatus === "SHADOW_STALE" ? " · DATA STALE" : ""));
      addFact("Updated", localTime(row.updated_at || row.created_at));
      info.appendChild(detail);
      if (row.position_type === "ACTIVE_MANUAL_POSITION" && row.manual_custom_signal_link) {
        const linked = document.createElement("small");
        linked.textContent = "CUSTOM LINKED · " + String(row.manual_custom_signal_link.btc_gate_at_trigger || "REVIEW");
        info.appendChild(linked);
      }
      const action = document.createElement("td");
      action.className = "focused-position-actions";
      const actionStack = document.createElement("div");
      actionStack.className = "focused-action-stack";
      const actionIcons = document.createElement("div");
      actionIcons.className = "focused-action-icons";
      const detailsButton = document.createElement("button");
      detailsButton.type = "button";
      detailsButton.className = "btn mini focused-detail-btn";
      detailsButton.textContent = "Details";
      detailsButton.addEventListener("click", (event) => {
        event.stopPropagation();
        void openFocusedPositionDetailDialog(row);
      });

      const editButton = document.createElement("button");
      editButton.type = "button";
      editButton.className = "btn mini focused-edit-btn";
      editButton.textContent = "✎";
      editButton.title = "Edit input Focused Position";
      editButton.setAttribute("aria-label", "Edit input " + String(row.symbol || "position"));
      editButton.addEventListener("click", (event) => { event.stopPropagation(); openFocusedPositionEditDialog(row); });

      const stopButton = document.createElement("button");
      stopButton.type = "button";
      stopButton.className = "btn mini focused-stop-btn";
      stopButton.textContent = "🗑";
      stopButton.title = "Stop Monitor — tidak menjual posisi";
      stopButton.setAttribute("aria-label", "Hapus " + String(row.symbol || "position") + " dari Focused Monitoring");
      stopButton.addEventListener("click", (event) => { event.stopPropagation(); openFocusedPositionStopDialog(row); });

      if (row.position_type === "ACTIVE_MANUAL_POSITION" && !row.manual_custom_signal_link) {
        const linkButton = document.createElement("button");
        linkButton.type = "button";
        linkButton.className = "btn mini focused-link-btn";
        linkButton.textContent = "↗";
        linkButton.title = "Hubungkan alarm Custom yang terpicu ke posisi manual ini (tanpa order)";
        linkButton.setAttribute("aria-label", "Hubungkan alarm ke " + String(row.symbol));
        linkButton.addEventListener("click", (event) => {
          event.stopPropagation();
          void linkFocusedManualSignal(row);
        });
        actionIcons.appendChild(linkButton);
      }
      actionIcons.append(editButton, stopButton);
      actionStack.append(detailsButton, actionIcons);
      action.appendChild(actionStack);

      [info, action].forEach(td => tr.appendChild(td));
      target.appendChild(tr);
    }
  }

  const partial = String(payload?.status || "").toUpperCase() === "PARTIAL";
  const stateCounts = new Map();
  for (const row of rows) {
    const stateName = String(row?.shadow_ui_state || "").toUpperCase();
    if (!stateName) continue;
    stateCounts.set(stateName, (stateCounts.get(stateName) || 0) + 1);
  }
  const stateSummary = ["HOLD", "EXTEND", "WATCH", "PROTECT", "EXIT WARN", "EXIT"]
    .filter(name => stateCounts.get(name))
    .map(name => String(stateCounts.get(name)) + " " + name)
    .join(" · ");
  status.textContent =
    String(rows.length) + " focused" +
    (stateSummary ? " · " + stateSummary : "") +
    (partial ? " · price partial" : "") +
    " · SHADOW";
  state.focusedPositionPayload = payload;
}

async function linkFocusedManualSignal(row) {
  // Explicit user action only. Tracker OPEN/filled_at is NOT an actual exchange fill.
  if (row?.position_type !== "ACTIVE_MANUAL_POSITION" || !row?.focused_position_id) return;
  try {
    const id = encodeURIComponent(String(row.focused_position_id));
    const reply = await fetch("/api/v2/custom-signal/focused-candidates/" + id, { cache: "no-store" });
    const payload = await reply.json();
    if (!reply.ok) throw new Error(payload?.detail || "HANDOFF_CANDIDATES_UNAVAILABLE");
    if (
      payload?.execution_effect !== "NONE" || payload?.be_mutation !== false
      || payload?.live_order_change !== false
    ) throw new Error("HANDOFF_AUTHORITY_INVALID");
    if (Array.isArray(payload.linked) && payload.linked.length) {
      showToast("Posisi ini sudah terhubung dengan Custom Signal", 4000);
      return;
    }
    const rows = Array.isArray(payload.rows) ? payload.rows : [];
    if (!rows.length) {
      showToast("Belum ada CUSTOM_PLAN terpicu yang cocok untuk " + row.symbol, 5500);
      return;
    }
    let choice = rows[0];
    if (rows.length > 1) {
      const answer = window.prompt(
        "Pilih alarm yang benar (nomor):\n" +
        rows.map((item, i) => (i + 1) + ". " + item.alert_id + " · " + String(item.triggered_at)).join("\n"),
        "1"
      );
      if (answer === null) return;
      const n = Number(answer);
      if (!Number.isInteger(n) || n < 1 || n > rows.length) throw new Error("PILIHAN_ALARM_TIDAK_VALID");
      choice = rows[n - 1];
    }
    const gate = String(choice.btc_gate_at_trigger || "DATA_STALE");
    const currentBtcGate = String(payload?.btc_watch_current?.status || "DATA_STALE");
    const currentBtcPrice = payload?.btc_watch_current?.current_price == null
      ? "—" : fmtPrice(payload.btc_watch_current.current_price);
    const confirmed = window.confirm(
      "Hubungkan alarm " + choice.alert_id + " ke posisi " + row.symbol +
      "?\n\nBTC saat alarm: " + gate +
      "\nBTC watch terbaru: " + currentBtcGate + " · " + currentBtcPrice +
      "\nBTC & coin terbaru masih perlu evaluasi ulang." +
      "\n\nSaya mengonfirmasi posisi ini memang SUDAH dibeli manual." +
      "\nTidak ada order, BE, TP/SL otomatis, atau transaksi baru."
    );
    if (!confirmed) return;
    const response = await bsPrivateFetch("/api/v2/custom-signal/focused-link", {
      method: "POST",
      cache: "no-store",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        focused_position_id: row.focused_position_id,
        custom_alert_id: choice.alert_id,
        confirmed_manual_entry: true,
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result?.detail || "HANDOFF_LINK_FAILED");
    if (
      !["LINKED", "ALREADY_LINKED"].includes(result?.status) ||
      result?.execution_effect !== "NONE" ||
      result?.be_mutation !== false ||
      result?.created_new_position !== false
    ) throw new Error("HANDOFF_LINK_AUTHORITY_INVALID");
    showToast("Custom Signal terhubung · " + row.symbol + " · tanpa order", 4500);
    await loadFocusedPositions();
  } catch (error) {
    showToast("Gagal hubungkan alarm: " + String(error?.message || error), 5500);
  }
}

async function loadFocusedPositions() {
  try {
    const response = await fetch("/api/v2/focused-positions", { cache: "no-store" });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload?.detail || ("HTTP_" + response.status));
    renderFocusedPositions(payload);
  } catch (err) {
    const target = $("focusedPositionRows");
    const status = $("focusedPositionStatus");
    if (target) target.innerHTML = '<tr><td colspan="6" class="loading">Focused Positions unavailable.</td></tr>';
    if (status) status.textContent = "UNAVAILABLE";
    state.focusedPositionPayload = null;
  }
}

let focusedPositionRefreshTimer = null;
function scheduleFocusedPositionRefresh() {
  clearInterval(focusedPositionRefreshTimer);
  focusedPositionRefreshTimer = setInterval(
    () => void loadFocusedPositions(),
    FOCUSED_POSITION_REFRESH_MS
  );
}


function focusedDetailValue(value, formatter = null) {
  if (value === null || value === undefined || value === "") return "—";
  if (formatter) return formatter(value);
  if (typeof value === "boolean") return value ? "YES" : "NO";
  return String(value).replaceAll("_", " ");
}

function focusedAgeText(seconds) {
  const value = Number(seconds);
  if (!Number.isFinite(value)) return "—";
  if (value < 90) return Math.round(value) + "s";
  if (value < 7200) return Math.round(value / 60) + "m";
  return (value / 3600).toFixed(1) + "h";
}

function renderFocusedDetailList(id, rows) {
  const target = $(id);
  if (!target) return;
  target.replaceChildren();
  for (const [label, value] of rows) {
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = focusedDetailValue(value);
    target.append(dt, dd);
  }
}

function focusedDetailAnalysisText(payload) {
  const decision = payload?.decision || {};
  const current = payload?.current_position || {};
  const health = payload?.position_health || {};
  const continuation = payload?.continuation || {};
  const protection = payload?.protection_exit || {};
  const targets = Array.isArray(payload?.target_path) ? payload.target_path : [];
  return [
    String(payload?.symbol || "FOCUSED POSITION"),
    String(decision?.ui_state_shadow || "WATCH") + " · SHADOW",
    String(decision?.intelligence_summary || "—"),
    "",
    "Entry: " + focusedDetailValue(current.actual_entry),
    "Now: " + focusedDetailValue(current.current_price),
    "Return: " + (current.current_return_pct == null ? "—" : fmtPct(current.current_return_pct, 2)),
    "MFE / MAE: " + (current.mfe_pct == null ? "—" : fmtPct(current.mfe_pct, 2)) + " / " + (current.mae_pct == null ? "—" : fmtPct(current.mae_pct, 2)),
    "1H Setup: " + focusedDetailValue(health.setup_1h),
    "15M Pullback: " + focusedDetailValue(health.pullback_15m),
    "5M Flow: " + focusedDetailValue(health.immediate_flow_5m),
    "Continuation: " + focusedDetailValue(continuation.state),
    "Second Ignition: " + focusedDetailValue(continuation.second_ignition_state),
    "Targets: " + (targets.length ? targets.map(item => item.checkpoint + " " + fmtPrice(item.price) + (item.pct_from_actual_entry == null ? "" : " (" + fmtPct(item.pct_from_actual_entry, 2) + ")")).join(" · ") : "—"),
    "Protection: " + focusedDetailValue(protection.profit_protection_state),
    "Warning: " + focusedDetailValue(protection.warning_level),
    "Invalidation: " + focusedDetailValue(protection.hard_invalidation),
    "Rotation: " + focusedDetailValue(protection.rotation_eligibility),
    "",
    "Advisory SHADOW only · no order effect."
  ].join("\n");
}

function renderFocusedPositionDetail(payload) {
  state.focusedDetailPayload = payload;
  const decision = payload?.decision || {};
  const current = payload?.current_position || {};
  const health = payload?.position_health || {};
  const sonar = payload?.sonar || {};
  const continuation = payload?.continuation || {};
  const protection = payload?.protection_exit || {};
  const freshness = payload?.freshness || {};
  const targets = Array.isArray(payload?.target_path) ? payload.target_path : [];

  $("focusedPositionDetailTitle").textContent = String(payload?.symbol || "Focused Position");
  $("focusedPositionDetailSubtitle").textContent =
    focusedDetailValue(payload?.mode) + " · " + focusedDetailValue(payload?.position_type) + " · SHADOW";

  const badge = $("focusedPositionDetailState");
  const uiState = String(decision?.ui_state_shadow || "WATCH").toUpperCase();
  badge.textContent = uiState;
  badge.dataset.state = uiState.replaceAll(" ", "_");
  $("focusedPositionDetailSummary").textContent = focusedDetailValue(decision?.intelligence_summary);

  const trace = $("focusedPositionDetailTrace");
  trace.replaceChildren();
  for (const line of Array.isArray(decision?.trace) ? decision.trace : []) {
    const li = document.createElement("li");
    li.textContent = line;
    trace.appendChild(li);
  }

  renderFocusedDetailList("focusedDetailCurrent", [
    ["Actual Entry", current.actual_entry == null ? null : fmtPrice(current.actual_entry)],
    ["Current Price", current.current_price == null ? null : fmtPrice(current.current_price)],
    ["Return", current.current_return_pct == null ? null : fmtPct(current.current_return_pct, 2)],
    ["MFE", current.mfe_pct == null ? null : fmtPct(current.mfe_pct, 2)],
    ["MAE", current.mae_pct == null ? null : fmtPct(current.mae_pct, 2)],
    ["Peak", current.peak_price == null ? null : fmtPrice(current.peak_price)],
    ["Giveback", current.profit_giveback_pp == null ? null : Number(current.profit_giveback_pp).toFixed(2) + " pp"],
    ["Age", focusedAgeText(current.age_seconds)],
  ]);

  renderFocusedDetailList("focusedDetailHealth", [
    ["1H Setup", health.setup_1h],
    ["15M Pullback", health.pullback_15m],
    ["5M Immediate Flow", health.immediate_flow_5m],
    ["RS 15M", health.rs_state_15m],
    ["RS 1H", health.rs_state_1h],
    ["RS vs BTC 15M", health.rs_coin_vs_btc_15m_pp == null ? null : Number(health.rs_coin_vs_btc_15m_pp).toFixed(3) + " pp"],
    ["BTC Context", health.btc_context?.stress_state],
    ["BTC 1H", health.btc_context?.ret_1h_pct == null ? null : fmtPct(health.btc_context.ret_1h_pct, 2)],
    ["USDT.D", health.usdt_d_context?.transition_state || (health.usdt_d_context?.available === false ? "UNAVAILABLE" : null)],
  ]);

  renderFocusedDetailList("focusedDetailSonar", [
    ["Source", sonar.source_status],
    ["Internal State", sonar.internal_state],
    ["Pulse", sonar.pulse_count == null ? null : "x" + sonar.pulse_count],
    ["Prior State", sonar.prior_state],
    ["Supportive", sonar.supportive],
    ["Reacceleration", sonar.reacceleration],
    ["Major Mover", sonar.major_mover_candidate],
    ["Score", sonar.score],
    ["Motion Lane", sonar.motion_lane],
    ["Activity", sonar.activity_state],
  ]);

  renderFocusedDetailList("focusedDetailContinuation", [
    ["Continuation", continuation.state],
    ["Next Ignition", continuation.next_ignition_level == null ? null : fmtPrice(continuation.next_ignition_level)],
    ["Second Ignition", continuation.second_ignition_state],
  ]);

  const targetBox = $("focusedDetailTargets");
  targetBox.replaceChildren();
  if (!targets.length) {
    const empty = document.createElement("p");
    empty.className = "muted";
    empty.textContent = "Belum ada checkpoint manual/canonical yang tersedia untuk posisi ini.";
    targetBox.appendChild(empty);
  } else {
    for (const item of targets) {
      const row = document.createElement("div");
      row.className = "focused-detail-target-row";
      const left = document.createElement("strong");
      left.textContent = String(item.checkpoint || "TP");
      const middle = document.createElement("span");
      middle.textContent = fmtPrice(item.price);
      const right = document.createElement("small");
      right.textContent = (item.pct_from_actual_entry == null ? "—" : fmtPct(item.pct_from_actual_entry, 2)) + " · " + focusedDetailValue(item.provenance);
      row.append(left, middle, right);
      targetBox.appendChild(row);
    }
  }

  renderFocusedDetailList("focusedDetailProtection", [
    ["Profit Protection", protection.profit_protection_state],
    ["Warning", protection.warning_level],
    ["Hard Invalidation", protection.hard_invalidation == null ? null : fmtPrice(protection.hard_invalidation)],
    ["Rotation Eligibility", protection.rotation_eligibility],
    ["Authority", protection.rotation_authority],
    ["Exit Evidence", Array.isArray(protection.exit_evidence) && protection.exit_evidence.length ? protection.exit_evidence.join(" · ") : "—"],
  ]);

  renderFocusedDetailList("focusedDetailFreshness", [
    ["Registry", freshness.registry_timestamp],
    ["Market Price Age", focusedAgeText(freshness.market_price_age_seconds)],
    ["BS Snapshot Age", focusedAgeText(freshness.bs_snapshot_age_seconds)],
    ["Sonar Age", focusedAgeText(freshness.sonar_age_seconds)],
    ["Macro Age", focusedAgeText(freshness.macro_age_seconds)],
    ["External Intel Age", focusedAgeText(freshness.external_intelligence_age_seconds)],
  ]);
}

let focusedDetailRequestVersion = 0;

function closeFocusedPositionDetailDialog() {
  // Invalidate any asynchronous detail fetch when the operator closes,
  // changes, or reopens a position. No server-side mutation occurs.
  focusedDetailRequestVersion += 1;
  state.focusedDetailPayload = null;
  state.focusedDetailTarget = null;
  const copy = $("focusedPositionDetailCopyBtn");
  if (copy) copy.disabled = true;
  $("focusedPositionDetailDialog")?.close();
}

async function openFocusedPositionDetailDialog(row) {
  const id = String(row?.focused_position_id || "").trim();
  const symbol = String(row?.symbol || "").trim().toUpperCase();
  if (!id || !symbol) return;
  const requestVersion = ++focusedDetailRequestVersion;
  state.focusedDetailTarget = row;
  state.focusedDetailPayload = null;
  const copy = $("focusedPositionDetailCopyBtn");
  if (copy) copy.disabled = true;
  const manualLink = $("focusedPositionDetailLinkBtn");
  if (manualLink) {
    const canLink = row.position_type === "ACTIVE_MANUAL_POSITION"
      && !row.manual_custom_signal_link;
    manualLink.hidden = !canLink;
    manualLink.style.display = canLink ? "" : "none";
  }
  const dialog = $("focusedPositionDetailDialog");
  const error = $("focusedPositionDetailError");
  if (error) {
    error.hidden = true;
    error.textContent = "";
  }
  $("focusedPositionDetailTitle").textContent = String(row?.symbol || "Focused Position");
  $("focusedPositionDetailSummary").textContent = "Memuat deep intelligence…";
  $("focusedPositionDetailTrace").replaceChildren();
  if (dialog && !dialog.open) dialog.showModal();
  const isCurrentRequest = () => (
    requestVersion === focusedDetailRequestVersion
    && dialog?.open === true
    && String(state.focusedDetailTarget?.focused_position_id || "") === id
  );
  try {
    const response = await fetch("/api/v2/focused-positions/" + encodeURIComponent(id), { cache: "no-store" });
    const payload = await response.json();
    if (!isCurrentRequest()) return;
    if (!response.ok) throw new Error(payload?.detail || ("HTTP_" + response.status));
    if (
      String(payload?.focused_position_id || "") !== id
      || String(payload?.symbol || "").toUpperCase() !== symbol
      || payload?.shadow_only !== true
      || payload?.automatic_promotion !== false
      || payload?.deep_evidence_loaded !== true
      || payload?.decision_authority !== "NONE_CANONICAL"
      || payload?.execution_effect !== "NONE"
      || Number(payload?.browser_binance_connections || 0) !== 0
      || payload?.canonical_ready_mutation !== false
      || payload?.paper_mutation !== false
      || payload?.be_mutation !== false
      || payload?.live_order_change !== false
    ) {
      throw new Error("DETAIL_AUTHORITY_INVARIANT_FAILED");
    }
    if (!isCurrentRequest()) return;
    renderFocusedPositionDetail(payload);
    if (copy) copy.disabled = false;
  } catch (err) {
    if (!isCurrentRequest()) return;
    state.focusedDetailPayload = null;
    if (copy) copy.disabled = true;
    if (error) {
      error.hidden = false;
      error.textContent = "Focused detail unavailable · " + String(err?.message || err);
    }
    $("focusedPositionDetailSummary").textContent = "Detail unavailable";
  }
}


function focusedLocalDateTimeValue(value) {
  const date = value ? new Date(value) : null;
  if (!date || !Number.isFinite(date.getTime())) return "";
  const pad = (number) => String(number).padStart(2, "0");
  return [
    date.getFullYear(),
    "-",
    pad(date.getMonth() + 1),
    "-",
    pad(date.getDate()),
    "T",
    pad(date.getHours()),
    ":",
    pad(date.getMinutes()),
  ].join("");
}

// UI acknowledgment is not an exchange fill: enforce the actual Web
// Focused Position intake/edit/stop read-model contract before showing success.
function focusedPositionMutationReceiptValid(result, model, status, requireHistory=false) {
  if (!result || result.model !== model || result.status !== status
      || result.decision_authority !== "NONE_CANONICAL"
      || result.execution_effect !== "NONE"
      || result.canonical_ready_mutation !== false
      || result.paper_mutation !== false
      || result.be_mutation !== false
      || result.live_order_change !== false) return false;
  if (requireHistory && (result.history_preserved !== true
      || result.exchange_position_changed !== false
      || result.canonical_telegram_signal_mutation !== false)) return false;
  return true;
}

function focusedEditFormSnapshot() {
  return {
    actual_entry: String($("focusedPositionEditEntry")?.value || ""),
    mode: String($("focusedPositionEditMode")?.value || ""),
    entry_at: String($("focusedPositionEditEntryAt")?.value || ""),
    quantity: String($("focusedPositionEditQuantity")?.value || ""),
    initial_invalidation: String($("focusedPositionEditInvalidation")?.value || ""),
    targets: String($("focusedPositionEditTargets")?.value || ""),
    note: String($("focusedPositionEditNote")?.value || ""),
  };
}

function closeFocusedPositionEditDialog() {
  state.focusedEditTarget = null;
  state.focusedEditInitial = null;
  $("focusedPositionEditDialog")?.close();
}

function openFocusedPositionEditDialog(row) {
  const id = String(row?.focused_position_id || "").trim();
  const symbol = String(row?.symbol || "").trim();
  if (!id || !symbol) return;

  state.focusedEditTarget = row;
  if ($("focusedPositionEditSymbol")) $("focusedPositionEditSymbol").textContent = symbol;

  const watchOnly = row?.position_type === "WATCH_ONLY";
  document.querySelectorAll(".focused-edit-trade-field").forEach((field) => {
    field.hidden = watchOnly;
  });

  if ($("focusedPositionEditEntry")) $("focusedPositionEditEntry").value = row?.actual_entry ?? "";
  if ($("focusedPositionEditMode")) $("focusedPositionEditMode").value = row?.mode || "HOLD";
  if ($("focusedPositionEditEntryAt")) $("focusedPositionEditEntryAt").value = focusedLocalDateTimeValue(row?.entry_at);
  if ($("focusedPositionEditQuantity")) $("focusedPositionEditQuantity").value = row?.quantity ?? "";
  if ($("focusedPositionEditInvalidation")) $("focusedPositionEditInvalidation").value = row?.initial_invalidation ?? "";
  if ($("focusedPositionEditTargets")) $("focusedPositionEditTargets").value = Array.isArray(row?.targets) ? row.targets.join(", ") : "";
  if ($("focusedPositionEditNote")) $("focusedPositionEditNote").value = row?.note || "";

  const error = $("focusedPositionEditError");
  if (error) {
    error.hidden = true;
    error.textContent = "";
  }

  state.focusedEditInitial = focusedEditFormSnapshot();
  $("focusedPositionEditDialog")?.showModal();
}

async function submitFocusedPositionEdit(event) {
  event.preventDefault();
  const target = state.focusedEditTarget;
  const initial = state.focusedEditInitial || {};
  const error = $("focusedPositionEditError");
  const submit = $("focusedPositionEditSubmitBtn");

  if (error) {
    error.hidden = true;
    error.textContent = "";
  }
  if (!target?.focused_position_id) return;

  try {
    const current = focusedEditFormSnapshot();
    const payload = {};
    const watchOnly = target.position_type === "WATCH_ONLY";

    if (current.note !== initial.note) payload.note = current.note;

    if (!watchOnly) {
      if (current.actual_entry !== initial.actual_entry) {
        const value = Number(current.actual_entry);
        if (!Number.isFinite(value) || value <= 0) throw new Error("ACTUAL_ENTRY_INVALID");
        payload.actual_entry = value;
      }
      if (current.mode !== initial.mode) payload.mode = current.mode;
      if (current.entry_at !== initial.entry_at) {
        const parsed = new Date(current.entry_at);
        if (!Number.isFinite(parsed.getTime())) throw new Error("ENTRY_AT_INVALID");
        payload.entry_at = parsed.toISOString();
      }
      if (current.quantity !== initial.quantity) {
        if (!current.quantity) payload.quantity = null;
        else {
          const value = Number(current.quantity);
          if (!Number.isFinite(value) || value <= 0) throw new Error("QUANTITY_INVALID");
          payload.quantity = value;
        }
      }
      if (current.initial_invalidation !== initial.initial_invalidation) {
        if (!current.initial_invalidation) payload.initial_invalidation = null;
        else {
          const value = Number(current.initial_invalidation);
          if (!Number.isFinite(value) || value <= 0) throw new Error("INITIAL_INVALIDATION_INVALID");
          payload.initial_invalidation = value;
        }
      }
      if (current.targets !== initial.targets) {
        payload.targets = parseFocusedTargets(current.targets);
      }
    }

    if (!Object.keys(payload).length) throw new Error("EDIT_NO_CHANGE");
    if (submit) submit.disabled = true;

    const response = await bsPrivateFetch(
      "/api/v2/focused-positions/" + encodeURIComponent(target.focused_position_id),
      {
        method: "PATCH",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    );
    const result = await response.json();
    if (!response.ok) throw new Error(result?.detail || ("HTTP_" + response.status));
    if (!focusedPositionMutationReceiptValid(result, "SPOT_V4_FOCUSED_POSITION_EDIT_V1", "UPDATED", true)
        || String(result?.row?.focused_position_id || "") !== String(target.focused_position_id)
        || String(result?.row?.symbol || "").toUpperCase() !== String(target.symbol).toUpperCase()) {
      throw new Error("EDIT_POSITION_AUTHORITY_INVARIANT");
    }

    const symbol = target.symbol;
    closeFocusedPositionEditDialog();
    await loadFocusedPositions();
    showToast("Focused Position updated · " + symbol, 4000);
  } catch (err) {
    if (error) {
      error.hidden = false;
      error.textContent = String(err?.message || err || "EDIT_POSITION_FAILED").replaceAll("_", " ");
    }
  } finally {
    if (submit) submit.disabled = false;
  }
}

function closeFocusedPositionStopDialog() {
  state.focusedStopTarget = null;
  $("focusedPositionStopDialog")?.close();
}

function openFocusedPositionStopDialog(row) {
  const id = String(row?.focused_position_id || "").trim();
  const symbol = String(row?.symbol || "").trim();
  if (!id || !symbol) return;

  state.focusedStopTarget = {
    focused_position_id: id,
    symbol,
  };
  if ($("focusedPositionStopSymbol")) $("focusedPositionStopSymbol").textContent = symbol;
  if ($("focusedPositionStopReason")) $("focusedPositionStopReason").value = "ROTATE_TO_STRONGER_COIN";
  if ($("focusedPositionStopNote")) $("focusedPositionStopNote").value = "";

  const error = $("focusedPositionStopError");
  if (error) {
    error.hidden = true;
    error.textContent = "";
  }
  $("focusedPositionStopDialog")?.showModal();
}

async function submitFocusedPositionStop(event) {
  event.preventDefault();
  const target = state.focusedStopTarget;
  const error = $("focusedPositionStopError");
  const submit = $("focusedPositionStopSubmitBtn");

  if (error) {
    error.hidden = true;
    error.textContent = "";
  }
  if (!target?.focused_position_id) return;

  try {
    const reason = String($("focusedPositionStopReason")?.value || "ROTATE_TO_STRONGER_COIN").trim();
    const note = String($("focusedPositionStopNote")?.value || "").trim();
    const payload = { reason };
    if (note) payload.note = note;

    if (submit) submit.disabled = true;
    const response = await bsPrivateFetch(
      "/api/v2/focused-positions/" + encodeURIComponent(target.focused_position_id) + "/stop",
      {
        method: "POST",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    );
    const result = await response.json();
    if (!response.ok) throw new Error(result?.detail || ("HTTP_" + response.status));
    if (!focusedPositionMutationReceiptValid(result, "SPOT_V4_FOCUSED_POSITION_STOP_V1", "STOPPED", true)
        || String(result?.row?.focused_position_id || "") !== String(target.focused_position_id)
        || String(result?.row?.symbol || "").toUpperCase() !== String(target.symbol).toUpperCase()) {
      throw new Error("STOP_MONITORING_AUTHORITY_INVARIANT");
    }

    const symbol = target.symbol;
    closeFocusedPositionStopDialog();
    await loadFocusedPositions();
    showToast("Stop Monitoring · " + symbol + " · posisi exchange tidak diubah", 5000);
  } catch (err) {
    if (error) {
      error.hidden = false;
      error.textContent = String(err?.message || err || "STOP_MONITORING_FAILED").replaceAll("_", " ");
    }
  } finally {
    if (submit) submit.disabled = false;
  }
}


function syncFocusedSelectHelp(selectId, helpId) {
  const select = $(selectId);
  const help = $(helpId);
  const selected = select?.selectedOptions?.[0];
  const copy = String(selected?.dataset?.help || "").trim();
  if (select) select.title = copy;
  if (help) {
    help.dataset.tooltip = copy;
    help.title = copy;
    help.setAttribute("aria-label", copy ? ("Penjelasan: " + copy) : "Penjelasan pilihan");
  }
}

function syncFocusedPositionOptionHelp() {
  syncFocusedSelectHelp("focusedPositionType", "focusedPositionTypeHelp");
  syncFocusedSelectHelp("focusedPositionMode", "focusedPositionModeHelp");
}

function syncFocusedPositionForm() {
  const watchOnly = $("focusedPositionType")?.value === "WATCH_ONLY";
  document.querySelectorAll(".focused-trade-field").forEach((field) => {
    field.hidden = watchOnly;
    field.querySelectorAll("input,select").forEach((control) => {
      control.disabled = watchOnly;
    });
  });
  const entry = $("focusedPositionEntry");
  if (entry) entry.required = !watchOnly;
  syncFocusedPositionOptionHelp();
}

function closeFocusedPositionAddDialog() {
  $("focusedPositionAddDialog")?.close();
}

function openFocusedPositionAddDialog() {
  const form = $("focusedPositionAddForm");
  form?.reset();
  if ($("focusedPositionType")) $("focusedPositionType").value = "ACTIVE_MANUAL_POSITION";
  if ($("focusedPositionMode")) $("focusedPositionMode").value = "HOLD";
  const error = $("focusedPositionFormError");
  if (error) {
    error.hidden = true;
    error.textContent = "";
  }
  syncFocusedPositionForm();
  $("focusedPositionAddDialog")?.showModal();
  setTimeout(() => $("focusedPositionSymbol")?.focus(), 0);
}

function parseFocusedTargets(value) {
  const raw = String(value || "").trim();
  if (!raw) return [];
  const rows = raw.split(",").map(item => Number(item.trim()));
  if (rows.some(item => !Number.isFinite(item) || item <= 0)) {
    throw new Error("TARGETS_INVALID");
  }
  return rows;
}

async function submitFocusedPosition(event) {
  event.preventDefault();
  const error = $("focusedPositionFormError");
  const submit = $("focusedPositionSubmitBtn");
  if (error) {
    error.hidden = true;
    error.textContent = "";
  }

  try {
    const positionType = $("focusedPositionType")?.value || "ACTIVE_MANUAL_POSITION";
    const payload = {
      position_type: positionType,
      symbol: String($("focusedPositionSymbol")?.value || "").trim().toUpperCase(),
    };
    const note = String($("focusedPositionNote")?.value || "").trim();
    if (note) payload.note = note;

    if (positionType === "ACTIVE_MANUAL_POSITION") {
      const entry = Number($("focusedPositionEntry")?.value);
      if (!Number.isFinite(entry) || entry <= 0) throw new Error("ACTUAL_ENTRY_INVALID");
      payload.actual_entry = entry;
      payload.mode = $("focusedPositionMode")?.value || "HOLD";

      const entryAt = $("focusedPositionEntryAt")?.value;
      if (entryAt) {
        const parsed = new Date(entryAt);
        if (!Number.isFinite(parsed.getTime())) throw new Error("ENTRY_AT_INVALID");
        payload.entry_at = parsed.toISOString();
      }

      const quantityRaw = $("focusedPositionQuantity")?.value;
      if (quantityRaw) {
        const quantity = Number(quantityRaw);
        if (!Number.isFinite(quantity) || quantity <= 0) throw new Error("QUANTITY_INVALID");
        payload.quantity = quantity;
      }

      const invalidRaw = $("focusedPositionInvalidation")?.value;
      if (invalidRaw) {
        const invalidation = Number(invalidRaw);
        if (!Number.isFinite(invalidation) || invalidation <= 0) throw new Error("INITIAL_INVALIDATION_INVALID");
        payload.initial_invalidation = invalidation;
      }

      const targets = parseFocusedTargets($("focusedPositionTargets")?.value);
      if (targets.length) payload.targets = targets;
    }

    if (!payload.symbol) throw new Error("SYMBOL_REQUIRED");
    if (submit) submit.disabled = true;
    const response = await bsPrivateFetch("/api/v2/focused-positions", {
      method: "POST",
      cache: "no-store",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result?.detail || ("HTTP_" + response.status));
    if (!focusedPositionMutationReceiptValid(result, "SPOT_V4_FOCUSED_POSITION_INTAKE_V1", "ADDED")
        || !String(result?.row?.focused_position_id || "").trim()
        || String(result?.row?.symbol || "").toUpperCase() !== payload.symbol
        || result?.row?.position_type !== payload.position_type)
      throw new Error("ADD_POSITION_AUTHORITY_INVARIANT");

    closeFocusedPositionAddDialog();
    await loadFocusedPositions();
    showToast("Focused Position added · " + payload.symbol, 4000);
  } catch (err) {
    if (error) {
      error.hidden = false;
      error.textContent = String(err?.message || err || "ADD_POSITION_FAILED").replaceAll("_", " ");
    }
  } finally {
    if (submit) submit.disabled = false;
  }
}

const LIVE_ROOT_MAX_ATTEMPTS = 3;
const LIVE_ROOT_RETRYABLE_HTTP = new Set([502, 503, 504]);
const LIVE_ROOT_RETRY_DELAY_MS = [0, 250, 750];
const LIVE_ROOT_FETCH_TIMEOUT_MS = 8000;
let liveRootRefreshInFlight = false;

function verifyLiveRootPresentation(payload) {
  const ui = payload?.ui;
  if (!ui || !["FRESH", "UPDATING"].includes(ui.status)
      || ui.decision_authority !== "NONE" || ui.execution_effect !== "NONE") {
    throw Object.assign(new Error("LIVE_ROOT_PRESENTATION_CONTRACT_INVALID"), {retryable: false});
  }
  if (ui.status === "UPDATING") {
    const age = ui.last_completed_snapshot_age_seconds;
    if (ui.presentation_snapshot_mode !== "LAST_COMPLETED_CANONICAL"
        || typeof age !== "number" || !Number.isFinite(age)
        || age < 0 || age > 600 || !ui.source_evaluated_at) {
      throw Object.assign(new Error("LIVE_ROOT_COMPLETED_SNAPSHOT_INVALID"), {retryable: false});
    }
  }
  return payload;
}

async function fetchLiveRootWithRetry() {
  let lastError = null;
  for (let attempt = 0; attempt < LIVE_ROOT_MAX_ATTEMPTS; attempt += 1) {
    if (attempt > 0) {
      await new Promise((resolve) => setTimeout(resolve, LIVE_ROOT_RETRY_DELAY_MS[attempt]));
    }
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), LIVE_ROOT_FETCH_TIMEOUT_MS);
    try {
      const response = await fetch("/api/v3/live-root", {
        cache: "no-store", signal: controller.signal
      });
      if (!response.ok) {
        const detail = await response.text();
        const error = new Error("LIVE_ROOT_HTTP_" + response.status + ": " + detail.slice(0, 200));
        error.status = response.status;
        lastError = error;
        if (!LIVE_ROOT_RETRYABLE_HTTP.has(response.status)) throw error;
      } else {
        return verifyLiveRootPresentation(await response.json());
      }
    } catch (err) {
      lastError = err;
      const status = Number(err?.status);
      const retryable = err?.retryable !== false
        && (!Number.isFinite(status) || status === 0 || LIVE_ROOT_RETRYABLE_HTTP.has(status));
      if (!retryable || attempt === LIVE_ROOT_MAX_ATTEMPTS - 1) throw err;
    } finally {
      clearTimeout(timeout);
    }
  }
  throw lastError || new Error("LIVE_ROOT_UNAVAILABLE");
}

async function loadData(show=false) {
  if (liveRootRefreshInFlight) return;
  liveRootRefreshInFlight = true;
  try {
  void loadLiveSonarWatch();
  void loadLiveRecentStrong();
  void loadCustomSignalFeed();

  let payload;
  try {
    payload = await fetchLiveRootWithRetry();
  } catch (err) {
    console.warn("SPOT_V4_LIVE_ROOT_UNAVAILABLE", err);
    state.payload = null;
    state.liveMarketMoverPayload = null;
    invalidateSelection();
    renderMeta({});
    renderLiveFunnel({});
    renderMarketMovers({});
    renderHorizonDecisionModel({});
    renderRotationReview({});
    renderRows({});
    renderDecisionBoard({});
    renderActiveRows({});
    renderObservationRows({});
    for (const id of ["copyTopBtn", "copyActiveBtn"]) {
      const button = $(id);
      if (button) button.disabled = true;
    }
    $("sourceStatus").textContent = "UNAVAILABLE · canonical gagal setelah retry terbatas · tidak memakai data lama · recovery 5s.";
    $("subtitle").textContent = "Unified BS · API UNAVAILABLE · no trading authority";
    return;
  }

  state.payload = payload;
  try {
    await refreshMacroPresentation();
    reconcileSelectedCurrentRow();

    renderMeta(state.payload);
    renderLiveFunnel(state.payload);
    renderMarketMovers(state.payload);
    renderHorizonDecisionModel(state.payload);
    renderRotationReview(state.payload);
    renderRows(state.payload);
    renderDecisionBoard(state.payload);
    renderActiveRows(state.payload);
    renderObservationRows(state.payload);
    if (state.recentSonarPayload) renderRecentStrongSonar(state.recentSonarPayload);
    if (show) showToast(payload.ui?.status === "UPDATING"
      ? "Canonical UPDATING · menunggu generation selesai" : "Data refreshed");
  } catch (err) {
    console.error("SPOT_V4_WEB_RENDER_ERROR", err);
    $("sourceStatus").textContent = "Data canonical tersedia, tetapi presentasi UI gagal dirender lengkap. Jangan gunakan panel yang belum lengkap.";
    $("subtitle").textContent = "UI render error";
    for (const id of ["copyTopBtn", "copyActiveBtn"]) {
      const button = $(id);
      if (button) button.disabled = true;
    }
  }
  } finally {
    liveRootRefreshInFlight = false;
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
      openCandidateWorkspace(c, meta.source);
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



function rotationLaneBudgetHours(lane) {
  const normalized = String(lane || "").toUpperCase();
  if (normalized.includes("FAST")) return 12;
  if (normalized.includes("MEDIUM")) return 48;
  if (normalized.includes("SWING")) return 168;
  return null;
}

function positionAgeHours(plan, nowMs=Date.now()) {
  const raw = plan?.fill_at || plan?.decision_at || plan?.observed_at;
  const started = raw ? Date.parse(raw) : NaN;
  if (!Number.isFinite(started)) return null;
  return Math.max(0, (nowMs - started) / 3600000);
}

function positionTimeToTargetState(plan, nowMs=Date.now()) {
  const highest = Number(plan?.highest_tp_hit || 0);
  if (highest > 0) return "PROGRESSING";
  const age = positionAgeHours(plan, nowMs);
  if (age == null) return "UNKNOWN";
  const budget = rotationLaneBudgetHours(plan?.lane);
  if (budget == null) return "UNKNOWN";
  if (age > budget) return "DETERIORATED";
  if (age > budget * 0.5) return "SLOWING";
  return "WITHIN_CAPTURE";
}

function positionRotationHealth(plan, nowMs=Date.now()) {
  const current = Number(plan?.current_price);
  const invalid = Number(plan?.invalid_below);
  if (Number.isFinite(current) && Number.isFinite(invalid) && current <= invalid) {
    return { state: "INVALID", className: "invalid", reason: "current price <= structural invalidation" };
  }
  const timeState = positionTimeToTargetState(plan, nowMs);
  if (timeState === "DETERIORATED") {
    return { state: "HOLD_DEGRADED", className: "degraded", reason: "no TP progress beyond lane capture budget" };
  }
  if (timeState === "SLOWING") {
    return { state: "HOLD_STALLED", className: "stalled", reason: "no TP progress past half lane capture budget" };
  }
  if (timeState === "UNKNOWN") {
    return { state: "HOLD_HEALTHY", className: "healthy", reason: "time/lane evidence unavailable; rotation escalation suppressed" };
  }
  return { state: "HOLD_HEALTHY", className: "healthy", reason: "within current capture budget / progressing" };
}

function candidateRotationStrength(c) {
  const h1 = horizonNum(c?.change_1h_pct);
  const h4 = horizonNum(c?.change_4h_pct);
  const room = horizonNum(c?.room_to_30d_high_pct);
  const rs24 = horizonNum(c?.rs_24h_vs_btc_pct);
  const flow = String(c?.flow_state || "").toUpperCase();
  const freshness = String(c?.freshness_state || "").toUpperCase();
  const start = horizonExpectedStart(c, "FAST");
  const antiChase = h1 > 5 || room < 4;
  let points = 0;
  if (flow === "STRONG") points += 2;
  else if (flow === "BUILDING") points += 1;
  if (h1 > 0) points += 1;
  if (h4 > 0) points += 1;
  if (room >= 10) points += 1;
  if (rs24 > 0) points += 1;
  if (freshness === "FRESH" || freshness === "DEVELOPING") points += 1;
  if (start.velocity === "HIGH") points += 2;
  else if (start.velocity === "MEDIUM") points += 1;
  if (antiChase) points -= 3;

  const label = points >= 7 ? "STRONG" : points >= 4 ? "BUILDING" : "MIXED";
  return { points, label, start, antiChase };
}

function rotationCandidateRankScore(c) {
  const strength = candidateRotationStrength(c);
  return horizonProjectionScore(c, "FAST") + horizonProjectionScore(c, "MEDIUM") * 0.35 + strength.points * 4;
}

function bestReplacementCandidate(payload, currentSymbol) {
  const openSymbols = new Set(openPositionRows(payload).map(row => row.symbol));
  const candidates = (payload?.rotation_candidates || payload?.candidates || [])
    .filter(c => c?.symbol && c.symbol !== currentSymbol && !openSymbols.has(c.symbol))
    .map(c => ({ c, score: rotationCandidateRankScore(c) }))
    .sort((a, b) => b.score - a.score);
  return candidates[0]?.c || null;
}

function rotationReviewPriority(plan, candidate, nowMs=Date.now()) {
  const health = positionRotationHealth(plan, nowMs);
  if (!candidate) {
    return { priority: "NONE", className: "none", health, why: "No current replacement candidate." };
  }

  const strength = candidateRotationStrength(candidate);
  const blocker = rootBlocker(candidate);
  const gate = blocker?.code
    ? `${blockerPhase(blocker)} ${blockerText(blocker.code)}`
    : "Await canonical qualification";
  let priority = "LOW";
  if (!strength.antiChase && health.state === "INVALID" && strength.label !== "MIXED") priority = "HIGH";
  else if (!strength.antiChase && health.state === "HOLD_DEGRADED" && strength.label === "STRONG") priority = "HIGH";
  else if (!strength.antiChase && ["HOLD_DEGRADED", "HOLD_STALLED"].includes(health.state) && strength.label !== "MIXED") priority = "MEDIUM";

  const reasons = [
    `current ${health.state}: ${health.reason}`,
    `candidate ${strength.label} · ${strength.start.label}`,
    `flow ${candidate.flow_state || "—"} · RS24 ${fmtPct(candidate.rs_24h_vs_btc_pct)} · room ${fmtPct(candidate.room_to_30d_high_pct)}`,
    strength.antiChase ? "anti-chase/room check prevents priority escalation" : `candidate gate: ${gate}`,
  ];
  return { priority, className: priority.toLowerCase(), health, strength, gate, why: reasons.join(" · ") };
}

function renderRotationReview(payload) {
  const tbody = $("rotationReviewRows");
  const status = $("rotationReviewStatus");
  if (!tbody || !status) return;

  const positions = openPositionRows(payload);
  tbody.replaceChildren();

  if (!positions.length) {
    tbody.innerHTML = '<tr><td colspan="10" class="loading">Tidak ada OPEN PAPER position. Replacement review tidak diperlukan; market-wide discovery tetap berjalan.</td></tr>';
    status.textContent = "0 OPEN slots · UI_ROTATION_REVIEW_V1 · no execution authority";
    return;
  }

  positions.forEach(plan => {
    const candidate = bestReplacementCandidate(payload, plan.symbol);
    const review = rotationReviewPriority(plan, candidate);
    const timeState = positionTimeToTargetState(plan);
    const age = positionAgeHours(plan);
    const blocker = candidate ? rootBlocker(candidate) : null;
    const currentMove = Number.isFinite(Number(plan.current_move_pct)) ? fmtPct(plan.current_move_pct) : "—";
    const progress = `${plan.highest_tp_hit || 0}/${plan.target_count || (plan.targets || []).length}`;
    const tr = document.createElement("tr");
    if (candidate) tr.dataset.candidate = candidate.symbol;
    tr.innerHTML = `
      <td><strong>${plan.symbol || "—"}</strong><span class="rotation-review-sub">${canonicalLane(plan)} · move ${currentMove}</span></td>
      <td><strong class="rotation-review-health ${review.health.className}">${review.health.state}</strong><span class="rotation-review-sub">${review.health.reason}</span></td>
      <td><strong>${timeState}</strong><span class="rotation-review-sub">TP ${progress} · ${age == null ? "age —" : age.toFixed(1) + "h"} · MFE ${fmtPct(plan.mfe_pct || 0)} / MAE ${fmtPct(plan.mae_pct || 0)}</span></td>
      <td><strong>1 OPEN SLOT</strong><span class="rotation-review-sub">nominal unavailable in current presentation payload</span></td>
      <td><strong>${candidate?.symbol || "—"}</strong><span class="rotation-review-sub">${candidate ? `${candidate.structure_1h || "—"} / ${candidate.structure_4h || "—"}` : "No candidate"}</span></td>
      <td><strong>${review.strength?.label || "—"}</strong><span class="rotation-review-sub">${candidate ? `flow ${candidate.flow_state || "—"} · RS24 ${fmtPct(candidate.rs_24h_vs_btc_pct)} · room ${fmtPct(candidate.room_to_30d_high_pct)}` : "—"}</span></td>
      <td><strong>${review.strength?.start?.label || "—"}</strong><span class="rotation-review-sub">Expected Start ≠ exit timing</span></td>
      <td><strong>${candidate ? (blocker?.code ? blockerText(blocker.code) : bsDevLabel(candidate)) : "—"}</strong><span class="rotation-review-sub">pre-signal gate remains authoritative</span></td>
      <td><span class="rotation-review-priority ${review.className}">${review.priority}</span><span class="rotation-review-sub">review only · no auto rotate</span></td>
      <td>${review.why}</td>
    `;
    if (candidate) {
      tr.addEventListener("click", () => openCandidateWorkspace(candidate, "ROTATION_REVIEW"));
    }
    tbody.appendChild(tr);
  });

  status.textContent = `${positions.length} OPEN slot(s) reviewed · opportunity-cost only · no automatic sell/buy`;
}



function selectionIdentity(row, source) {
  const identity = row?.identity || {};
  return {
    source: String(source || "LIVE"),
    symbol: String(row?.symbol || identity.symbol || "").toUpperCase(),
    opportunityId: String(row?.opportunity_id || identity.opportunity_id || ""),
    generationId: String(row?.generation_id || identity.generation_id || ""),
    signalId: String(row?.signal_id || identity.signal_id || ""),
    planHash: String(row?.plan_hash || identity.plan_hash || ""),
    episodeId: String(row?.episode_id || identity.episode_id || ""),
    viewContext: source === "MARKET_GAINER" || source === "MARKET_LOSER" ? String(state.moverWindow || "1h") : "",
  };
}

function selectionIdentityMatches(expected, row, source) {
  if (!expected) return false;
  const current = selectionIdentity(row, source);
  if (expected.source !== current.source || expected.symbol !== current.symbol || expected.viewContext !== current.viewContext) return false;
  for (const key of ["opportunityId", "generationId", "signalId", "planHash", "episodeId"]) {
    if (expected[key] && current[key] !== expected[key]) return false;
  }
  return true;
}

function deepPayloadMatchesSelection(selection, payload) {
  if (!selection?.selectionIdentity || !payload) return false;
  const identity = payload.identity || {};
  const current = {
    source: selection.selectionIdentity.source,
    symbol: String(payload.symbol || identity.symbol || "").toUpperCase(),
    opportunityId: String(identity.opportunity_id || ""),
    generationId: String(identity.generation_id || ""),
    signalId: String(identity.signal_id || ""),
    planHash: String(identity.plan_hash || ""),
    episodeId: String(identity.episode_id || ""),
    viewContext: selection.selectionIdentity.viewContext || "",
  };
  const expected = selection.selectionIdentity;
  if (expected.symbol !== current.symbol) return false;
  for (const key of ["opportunityId", "generationId", "signalId", "planHash", "episodeId"]) {
    if (expected[key] && current[key] !== expected[key]) return false;
  }
  return true;
}

function nextSelectionVersion() {
  state.selectionVersion += 1;
  state.detailRequestSeq += 1;
  return state.selectionVersion;
}

function invalidateSelection() {
  nextSelectionVersion();
  cancelDeepDetailRequest();
  state.selected = null;
}

function reconcileSelectedCurrentRow() {
  const selected = state.selected;
  if (!selected) return true;

  if (selected.external) {
    const current = currentExternalRow(selected);
    if (!current || !selectionIdentityMatches(selected.selectionIdentity, current, selected.source)) {
      invalidateSelection();
      return false;
    }
    state.selected = { ...selected, row: { ...current } };
    return true;
  }

  const visible = rotationSourceRows(state.payload || {});
  const replacement = visible.find(row => row.symbol === selected.symbol) || null;
  if (!replacement || !selectionIdentityMatches(selected.selectionIdentity, replacement, selected.source)) {
    invalidateSelection();
    return false;
  }
  state.selected = {
    ...replacement,
    rank: replacement.presentation_rank ?? (visible.indexOf(replacement) + 1),
    source: selected.source || "ROTATION_SOURCE",
    external: false,
    selectionIdentity: selected.selectionIdentity,
    selectionVersion: selected.selectionVersion,
  };
  return true;
}

function selectionSourceLabel(source) {
  const labels = {
    ROTATION: "Rotation Candidates",
    ROTATION_SOURCE: "Rotation Candidates · Source Pool",
    MARKET_GAINER: "Top Gainers",
    MARKET_LOSER: "Top Losers",
    SONAR_CURRENT_PULSE: "Sonar Current Pulse",
    SONAR_RECENT_STRONG: "Sonar Recent Strong Detection",
    OPEN_PAPER_POSITION: "Open PAPER Positions",
    HORIZON_FAST: "FAST · Next 15–60m",
    HORIZON_MEDIUM: "MEDIUM · Next 2–8h",
    HORIZON_HOLD: "HOLD / Fresh Today · 8–24h",
    ROTATION_REVIEW: "Rotation / Replacement Review",
    READY_PENDING: "Trade Decision Board · Current READY Plan",
    DECISION_FAST: "Trade Decision Board · FAST",
    DECISION_MEDIUM: "Trade Decision Board · MEDIUM",
    DECISION_HOLD: "Trade Decision Board · HOLD",
    DECISION_ROTATION: "Trade Decision Board · ROTATION",
    EARLY_EVIDENCE: "Trade Decision Board · Early Evidence"
  };
  return labels[source] || statusLabel(source || "LIVE");
}

function rotationCandidateForSymbol(symbol) {
  const rows = rotationSourceRows(state.payload || {});
  return rows.find(row => row.symbol === symbol) || null;
}

function currentExternalRow(selection) {
  if (!selection?.symbol) return null;
  if (selection.source === "OPEN_PAPER_POSITION") {
    return openPositionRows(state.payload || {}).find(row => row.symbol === selection.symbol) || null;
  }
  if (selection.source === "READY_PENDING") {
    return readyPendingRows(state.payload || {}).find(row => row.symbol === selection.symbol) || null;
  }
  if (selection.source === "EARLY_EVIDENCE") {
    const rows = earlyEvidenceRows(state.payload || {});
    const expectedEpisode = selection.selectionIdentity?.episodeId || "";
    return rows.find(row =>
      row.symbol === selection.symbol
      && (!expectedEpisode || String(row.episode_id || "") === expectedEpisode)
    ) || null;
  }
  if (selection.source === "SONAR_CURRENT_PULSE") {
    return (state.liveSonarPayload?.rows || []).find(row => row.symbol === selection.symbol) || null;
  }
  if (selection.source === "SONAR_RECENT_STRONG") {
    return (state.recentSonarPayload?.rows || []).find(row => row.symbol === selection.symbol) || null;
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
  } else if (source === "SONAR_RECENT_STRONG") {
    lines.splice(3, 0, `Peak Sonar: ${row?.peak_state || "-"} · Score ${row?.peak_score ?? "-"} · ${localTime(row?.peak_detected_at)}`);
    lines.splice(4, 0, `Current Sonar: ${row?.current_state || "NO CURRENT"} · Score ${row?.current_score ?? "-"}`);
  } else if (source === "OPEN_PAPER_POSITION") {
    lines.splice(3, 0, `Lane / Lifecycle: ${canonicalLane(row)} / ${statusLabel(row?.lifecycle_state)}`);
    lines.splice(4, 0, `Entry / Invalid: ${fmtPrice(row?.entry_reference)} / ${fmtPrice(row?.invalid_below)}`);
  } else if (source === "READY_PENDING") {
    lines.splice(3, 0, `Status: ENTRY NOW · ${statusLabel(row?.ui_status || row?.lifecycle_state || "READY")}`);
    lines.splice(4, 0, `Entry / Invalid: ${fmtPrice(row?.entry_reference)} / ${fmtPrice(row?.invalid_below)}`);
    lines.splice(5, 0, "Current canonical READY plan geometry · manual decision only.");
  }
  return lines.join("\n");
}

function renderExternalCandidate(row, source) {
  const symbol = row?.symbol || state.selected?.symbol || "—";
  renderCandidateDetailV2(null, source, { ...(row || {}), symbol });
}

function selectExternalCandidate(row, source) {
  if (!row?.symbol) return;
  const candidate = rotationCandidateForSymbol(row.symbol);
  if (candidate && source !== "READY_PENDING" && source !== "OPEN_PAPER_POSITION") {
    const rows = rotationSourceRows(state.payload || {});
    const rank = candidate.presentation_rank ?? (rows.indexOf(candidate) + 1);
    selectCandidate(candidate, rank, source);
    return;
  }

  const selectionVersion = nextSelectionVersion();
  cancelDeepDetailRequest();
  state.selected = {
    symbol: row.symbol,
    source,
    external: true,
    row: { ...row },
    selectionIdentity: selectionIdentity(row, source),
    selectionVersion,
  };
  renderRows(state.payload || {});
  renderDecisionBoard(state.payload || {});
  renderMarketMovers(state.payload || {});
  renderHorizonDecisionModel(state.payload || {});
  renderRotationReview(state.payload || {});
  renderActiveRows(state.payload || {});
  if (state.liveSonarPayload) renderLiveSonar(state.liveSonarPayload);
  if (state.recentSonarPayload) renderRecentStrongSonar(state.recentSonarPayload);
  renderExternalCandidate(row, source);
  syncCandidateWorkspaceButton();
  void loadCandidateSonar(row.symbol);
}

function renderSelectedDetail() {
  if (!state.selected) {
    $("candidateDetailTitle").textContent = "Candidate Detail";
    $("detail").className = "detail-empty";
    $("detail").textContent = "Belum ada coin dipilih.";
    setDeepActionButtonsDisabled(true);
    $("copyDetailBtn").disabled = true;
    $("clearDetailBtn").disabled = true;
    syncCandidateWorkspaceButton();
    return;
  }

  if (state.selected.external) {
    const current = currentExternalRow(state.selected);
    if (!current || !selectionIdentityMatches(state.selected.selectionIdentity, current, state.selected.source)) {
      invalidateSelection();
      renderSelectedDetail();
      return;
    }
    state.selected = { ...state.selected, row: { ...current } };
    renderExternalCandidate(current, state.selected.source);
    return;
  }

  const current = rotationCandidateForSymbol(state.selected.symbol);
  if (!current || !selectionIdentityMatches(state.selected.selectionIdentity, current, state.selected.source)) {
    invalidateSelection();
    renderSelectedDetail();
    return;
  }
  renderCandidateDetailV2(current, state.selected.source || "ROTATION_SOURCE", current);
}

function candidateWorkspaceUrl(selection) {
  const symbol = String(selection?.symbol || "").trim().toUpperCase();
  if (!symbol || !/^[\p{L}\p{N}]+USDT$/u.test(symbol) || symbol.length > 36) return null;
  const source = String(selection?.source || "SEARCH");
  const params = new URLSearchParams({ symbol, source });
  const identity = selection?.selectionIdentity || selection?.identity || {};
  const values = {
    opportunity_id: selection?.opportunity_id || selection?.opportunityId || identity.opportunity_id || identity.opportunityId,
    generation_id: selection?.generation_id || selection?.generationId || identity.generation_id || identity.generationId,
    signal_id: selection?.signal_id || selection?.signalId || identity.signal_id || identity.signalId,
    plan_hash: selection?.plan_hash || selection?.planHash || identity.plan_hash || identity.planHash,
  };
  const tupleComplete = Object.values(values).every(value => String(value || "").trim());
  // Market Movers, Sonar and Rotation are discovery, NOT immutable-plan
  // authority. Never forward a partial historical tuple as a canonical join.
  const exactPlanSource = source === "READY_PENDING" || source === "OPEN_PAPER_POSITION";
  const decisionSource = source.startsWith("DECISION_");
  if (exactPlanSource) params.set("require_exact_identity", "1");
  if (tupleComplete && (exactPlanSource || decisionSource)) {
    for (const [key, value] of Object.entries(values)) params.set(key, String(value).trim());
  }
  // Missing READY/PAPER identity stays explicitly strict: the Workspace must
  // reject it, not silently reinterpret it as observational symbol browsing.
  return "/candidate?" + params.toString();
}

function openCandidateWorkspace(row, source) {
  const symbol = String(row?.symbol || row?.identity?.symbol || "").toUpperCase();
  const href = candidateWorkspaceUrl({ ...(row || {}), symbol, source });
  if (!href) return;
  window.location.assign(href);
}

function syncCandidateWorkspaceButton() {
  const button = $("openCandidateWorkspaceBtn");
  if (!button) return;
  const href = candidateWorkspaceUrl(state.selected);
  button.disabled = !href;
  button.dataset.href = href || "";
}

function clearCandidateSelection() {
  invalidateSelection();
  renderRows(state.payload || {});
  renderDecisionBoard(state.payload || {});
  renderMarketMovers(state.payload || {});
  renderActiveRows(state.payload || {});
  renderSelectedDetail();
}

$("secondaryWatchDetails")?.addEventListener("toggle", () => {
  window.requestAnimationFrame(updateWatchCandidateViewport);
});
window.addEventListener("resize", () => {
  window.requestAnimationFrame(updateWatchCandidateViewport);
});

renderGlossary();
$("glossarySearch")?.addEventListener("input", (ev) => renderGlossary(ev.target?.value || ""));
$("glossarySectorNav")?.addEventListener("click", (ev) => {
  const button = ev.target?.closest?.("[data-glossary-sector]");
  if (!button) return;
  const search = $("glossarySearch");
  if (search?.value) {
    search.value = "";
    renderGlossary();
  }
  const key = button.dataset.glossarySector;
  requestAnimationFrame(() => {
    $("glossary-sector-" + key)?.scrollIntoView({ behavior: "smooth", block: "start" });
  });
});
$("focusedPositionDetailCloseBtn")?.addEventListener("click", closeFocusedPositionDetailDialog);
$("focusedPositionDetailDoneBtn")?.addEventListener("click", closeFocusedPositionDetailDialog);
$("focusedPositionDetailDialog")?.addEventListener("click", (event) => {
  if (event.target === $("focusedPositionDetailDialog")) closeFocusedPositionDetailDialog();
});
$("focusedPositionDetailWorkspaceBtn")?.addEventListener("click", () => {
  const row = state.focusedDetailTarget;
  if (!row) return;
  const href = candidateWorkspaceUrl({ symbol: row.symbol, source: "FOCUSED_POSITION" });
  if (href) window.location.assign(href);
});
$("focusedPositionDetailCopyBtn")?.addEventListener("click", () => {
  const payload = state.focusedDetailPayload;
  const selected = state.focusedDetailTarget;
  if (!$("focusedPositionDetailDialog")?.open
      || !payload || !selected
      || String(payload.focused_position_id || "") !== String(selected.focused_position_id || "")
      || String(payload.symbol || "").toUpperCase() !== String(selected.symbol || "").toUpperCase()) return;
  void copyText(focusedDetailAnalysisText(payload));
});
$("focusedPositionDetailLinkBtn")?.addEventListener("click", () => {
  const row = state.focusedDetailTarget;
  if (!row || row.position_type !== "ACTIVE_MANUAL_POSITION"
      || row.manual_custom_signal_link) return;
  closeFocusedPositionDetailDialog();
  void linkFocusedManualSignal(row);
});
$("focusedPositionDetailEditBtn")?.addEventListener("click", () => {
  const row = state.focusedDetailTarget;
  closeFocusedPositionDetailDialog();
  if (row) openFocusedPositionEditDialog(row);
});
$("focusedPositionDetailStopBtn")?.addEventListener("click", () => {
  const row = state.focusedDetailTarget;
  closeFocusedPositionDetailDialog();
  if (row) openFocusedPositionStopDialog(row);
});
$("focusedPositionAddBtn")?.addEventListener("click", openFocusedPositionAddDialog);
$("focusedPositionAddCloseBtn")?.addEventListener("click", closeFocusedPositionAddDialog);
$("focusedPositionAddCancelBtn")?.addEventListener("click", closeFocusedPositionAddDialog);
$("focusedPositionType")?.addEventListener("change", syncFocusedPositionForm);
$("focusedPositionMode")?.addEventListener("change", syncFocusedPositionOptionHelp);
$("focusedPositionAddForm")?.addEventListener("submit", submitFocusedPosition);
$("focusedPositionAddDialog")?.addEventListener("click", (event) => {
  if (event.target === $("focusedPositionAddDialog")) closeFocusedPositionAddDialog();
});
$("focusedPositionEditCloseBtn")?.addEventListener("click", closeFocusedPositionEditDialog);
$("focusedPositionEditCancelBtn")?.addEventListener("click", closeFocusedPositionEditDialog);
$("focusedPositionEditForm")?.addEventListener("submit", submitFocusedPositionEdit);
$("focusedPositionEditDialog")?.addEventListener("click", (event) => {
  if (event.target === $("focusedPositionEditDialog")) closeFocusedPositionEditDialog();
});
$("focusedPositionStopCloseBtn")?.addEventListener("click", closeFocusedPositionStopDialog);
$("focusedPositionStopCancelBtn")?.addEventListener("click", closeFocusedPositionStopDialog);
$("focusedPositionStopForm")?.addEventListener("submit", submitFocusedPositionStop);
$("focusedPositionStopDialog")?.addEventListener("click", (event) => {
  if (event.target === $("focusedPositionStopDialog")) closeFocusedPositionStopDialog();
});
$("liveAlertDetailCloseBtn")?.addEventListener("click", () => $("liveAlertDetailDialog")?.close());
$("liveAlertDetailDialog")?.addEventListener("click", (ev) => {
  if (ev.target === $("liveAlertDetailDialog")) $("liveAlertDetailDialog").close();
});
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

document.querySelectorAll("[data-decision-lane]").forEach((button) => {
  button.addEventListener("click", () => {
    state.decisionLane = button.dataset.decisionLane || "ALL";
    renderDecisionBoard(state.payload || {});
  });
});

document.querySelectorAll("[data-decision-action]").forEach((button) => {
  button.addEventListener("click", () => {
    state.decisionAction = button.dataset.decisionAction || "ALL";
    renderDecisionBoard(state.payload || {});
  });
});

document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    void loadLiveMarketMovers();
    scheduleLiveMarketMoverRefresh();
  }
});

$("refreshBtn").addEventListener("click", async () => {
  await loadData(true);
  scheduleAutoRefresh();
});
$("copyTopBtn").addEventListener("click", () => copyText(top10Text()));
$("copyActiveBtn").addEventListener("click", () => copyText(activeSignalsText()));


$("primarySonarCloseBtn")?.addEventListener("click",closePrimarySonarDialog);
$("primarySonarDialog")?.addEventListener("click",ev=>{
  if(ev.target === $("primarySonarDialog")) closePrimarySonarDialog();
});
$("primarySonarDetailBtn")?.addEventListener("click",()=>{
  if(primarySonarSelection)openCandidateWorkspace(primarySonarSelection.row,"PRIMARY4");
});
$("primarySonarRefreshBtn")?.addEventListener("click",refreshPrimarySonarDialog);
$("primarySonarDialog")?.addEventListener("close",()=>{primarySonarDialogSeq++;});
loadData().finally(scheduleAutoRefresh);
void loadLiveMarketMovers();
scheduleLiveMarketMoverRefresh();
void loadCustomSignalFeed();
scheduleCustomSignalRefresh();
void loadFocusedPositions();
scheduleFocusedPositionRefresh();
updateAutoRefreshStatus();
setInterval(updateAutoRefreshStatus, 1000);
