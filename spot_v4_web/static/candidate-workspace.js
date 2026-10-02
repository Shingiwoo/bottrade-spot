const $ = (id) => document.getElementById(id);
const workspaceState = {
  requestVersion: 0,
  symbol: null,
  source: null,
};

function escapeHtml(value) {
  return String(value ?? "—")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function normalizeCandidateSymbol(value) {
  let raw = String(value || "").trim().toUpperCase().replace(/\s+/g, "");
  if (!raw || !/^[A-Z0-9]+$/.test(raw) || raw.length > 32) return null;
  if (!raw.endsWith("USDT")) raw += "USDT";
  if (raw === "USDT" || raw.length <= 4) return null;
  return raw;
}

function fmtPrice(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return n >= 1000
    ? n.toLocaleString("en-US", { maximumFractionDigits: 2 })
    : n.toLocaleString("en-US", { maximumFractionDigits: 10 });
}

function fmtPct(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return (n >= 0 ? "+" : "") + n.toFixed(2) + "%";
}

function ageText(iso) {
  if (!iso) return "age —";
  const ms = Date.now() - new Date(iso).getTime();
  if (!Number.isFinite(ms)) return "age —";
  const sec = Math.max(0, Math.floor(ms / 1000));
  if (sec < 60) return "age " + sec + "s";
  return "age " + Math.floor(sec / 60) + "m";
}

function renderError(message) {
  const el = $("candidateSearchError");
  el.hidden = !message;
  el.textContent = message || "";
}

function renderMarketContext(payload) {
  const ref = payload?.market_reference || {};
  $("cwBtcPrice").textContent = ref.btc_usdt_price == null ? "—" : "$" + fmtPrice(ref.btc_usdt_price);
  $("cwBtcMove").textContent = "1H " + fmtPct(ref?.btc_context?.btc_ret_1h_pct);
  $("cwUsdtD").textContent = ref.usdt_d_pct == null ? "—" : Number(ref.usdt_d_pct).toFixed(4) + "%";
  const u1h = ref.usdt_d_1h_change_pct ?? ref?.usdt_d_context?.usdt_d_frames?.["1h"]?.change_pct;
  $("cwUsdtDMove").textContent = "1H " + fmtPct(u1h);

  const market = payload?.market_stream || {};
  const freshness = market.freshness || {};
  $("cwMarketStatus").textContent = market.status || "—";
  $("cwMarketAge").textContent = freshness.max_event_age_ms == null
    ? "age —"
    : "age " + Math.round(Number(freshness.max_event_age_ms) / 1000) + "s";

  $("cwBsStatus").textContent = payload?.bs?.source_status || "—";
  $("cwBsAge").textContent = ageText(payload?.bs?.source_evaluated_at);
  $("cwOpenCount").textContent = payload?.open_count ?? "—";
  $("cwUpdatedAt").textContent = payload?.source_evaluated_at
    ? new Date(payload.source_evaluated_at).toLocaleString("id-ID", { timeZone: "Asia/Jakarta" }) + " WIB"
    : "—";
}

function detailRows(rows) {
  return rows
    .filter(([,value]) => value !== null && value !== undefined && value !== "")
    .map(([label,value]) => "<dt>" + escapeHtml(label) + "</dt><dd>" + escapeHtml(value) + "</dd>")
    .join("");
}

function renderCandidateDetail(payload) {
  const detail = payload?.candidate_detail || {};
  const detection = detail.detection_evidence || {};
  const early = detection.early_evidence || {};
  const sonar = detection.sonar || {};
  const structure = detail.full_structure || {};
  const targets = detail.extended_targets || {};
  const identity = detail.identity || {};
  const reasons = Array.isArray(detection.reasons) ? detection.reasons : [];
  const blocker = structure.root_blocker || {};
  const targetRows = Array.isArray(targets.targets) ? targets.targets : [];

  $("candidateDetailSummary").textContent = "Candidate Detail / BS Plan — " + (payload?.symbol || "—");

  const planHtml = targets.available
    ? "<ul>" + targetRows.map(t => "<li><strong>" + escapeHtml(t.label || ("TP" + (t.level ?? ""))) +
        "</strong> · " + escapeHtml(fmtPrice(t.price)) + " · " + escapeHtml(fmtPct(t.return_pct)) + "</li>").join("") + "</ul>"
    : '<div class="detail-empty">CURRENT PLAN = NONE · tidak membuat Entry / SL / TP sintetis.</div>';

  $("workspaceDetail").innerHTML = `
    <div class="workspace-detail-grid">
      <section class="workspace-detail-card">
        <h3>Current BS</h3>
        <dl>${detailRows([
          ["Candidate", payload?.bs?.current_candidate ? "YES" : "NO"],
          ["Plan", payload?.bs?.current_plan || "NONE"],
          ["Opportunity", identity.opportunity_id || "NONE"],
          ["Generation", identity.generation_id || "NONE"],
          ["Sonar", sonar.current_state || "—"],
          ["Sonar Score", sonar.current_score ?? "—"],
        ])}</dl>
      </section>
      <section class="workspace-detail-card">
        <h3>Structure / Qualification</h3>
        <dl>${detailRows([
          ["4H", structure.structure_4h || "—"],
          ["1H", structure.structure_1h || "—"],
          ["Flow", structure.flow_state || "—"],
          ["Freshness", structure.freshness_state || "—"],
          ["Room (obs)", structure.room_to_30d_high_pct == null ? "—" : fmtPct(structure.room_to_30d_high_pct)],
          ["Root Blocker", blocker.code ? ("[" + (blocker.phase || "—") + "] " + blocker.code) : "NONE"],
        ])}</dl>
      </section>
      <section class="workspace-detail-card">
        <h3>Detection Evidence</h3>
        <dl>${detailRows([
          ["Current Rotation", detection.candidate_present ? "YES" : "NO"],
          ["Early Evidence", early.available ? "YES" : "NO"],
          ["External Persistent", early.external_persistent ? "YES" : "NO"],
          ["Current BS Join", early.current_bs_joined ? "CAUSAL" : "NO"],
          ["Reasons", reasons.length ? reasons.slice(0, 8).join(" · ") : "—"],
        ])}</dl>
      </section>
      <section class="workspace-detail-card">
        <h3>Current Canonical Plan</h3>
        ${planHtml}
      </section>
    </div>
  `;
}

function renderWorkspace(payload, source) {
  workspaceState.symbol = payload.symbol;
  workspaceState.source = source || "SEARCH";
  $("candidateSearchInput").value = payload.symbol;
  $("workspaceTitle").textContent = payload.symbol + " · Candidate Workspace";
  $("workspaceSubtitle").textContent = "Focused single-symbol presentation workspace · no execution authority";
  $("cwSymbol").textContent = payload.symbol;
  $("cwProvenance").textContent = "source=" + workspaceState.source + " · presentation provenance only";
  $("cwSource").textContent = "source " + workspaceState.source;
  $("cwValidation").textContent = payload?.symbol_status?.supported ? "BINANCE SPOT USDT · VALID" : "FAIL CLOSED";
  $("cwBsCandidate").textContent = payload?.bs?.current_candidate ? "YES" : "NO";
  $("cwCurrentPlan").textContent = payload?.bs?.current_plan || "NONE";
  renderMarketContext(payload);
  renderCandidateDetail(payload);
  renderError("");
}

async function loadWorkspaceSymbol(symbol, source="SEARCH", {updateUrl=true}={}) {
  const normalized = normalizeCandidateSymbol(symbol);
  if (!normalized) {
    renderError("INVALID SYMBOL · gunakan format seperti MOVR atau MOVRUSDT.");
    return;
  }

  const requestVersion = ++workspaceState.requestVersion;
  renderError("");
  $("cwValidation").textContent = "VALIDATING…";
  if (updateUrl) {
    const params = new URLSearchParams({symbol: normalized, source});
    history.replaceState(null, "", "/candidate?" + params.toString());
  }

  try {
    const response = await fetch("/api/v2/candidate-workspace/" + encodeURIComponent(normalized), {cache:"no-store"});
    const payload = await response.json();
    if (requestVersion !== workspaceState.requestVersion) return;
    if (String(payload?.symbol || "").toUpperCase() !== normalized) return;
    if (!response.ok) {
      const reason = payload?.detail || ("HTTP_" + response.status);
      renderError(reason + " · fail closed.");
      $("cwValidation").textContent = "FAIL CLOSED";
      $("cwBsCandidate").textContent = "—";
      $("cwCurrentPlan").textContent = "—";
      return;
    }
    renderWorkspace(payload, source);
  } catch (err) {
    if (requestVersion !== workspaceState.requestVersion) return;
    renderError("CANDIDATE WORKSPACE UNAVAILABLE · fail closed.");
    $("cwValidation").textContent = "UNAVAILABLE";
  }
}

$("candidateSearchForm").addEventListener("submit", (event) => {
  event.preventDefault();
  const value = $("candidateSearchInput").value;
  void loadWorkspaceSymbol(value, "SEARCH", {updateUrl:true});
});

const initialParams = new URLSearchParams(window.location.search);
const initialSymbol = initialParams.get("symbol");
const initialSource = initialParams.get("source") || "SEARCH";
if (initialSymbol) {
  void loadWorkspaceSymbol(initialSymbol, initialSource, {updateUrl:true});
} else {
  $("candidateSearchInput").focus();
}
