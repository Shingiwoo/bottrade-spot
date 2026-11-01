/* Read-only M22 PAPER accounting: never infer a policy or compute profits client-side. */
(() => {
  "use strict";
  const MODEL = "SPOT_V4_WEB_PERFORMANCE_ACCOUNTING_COHORT_V1";
  const PROFILES = [
    ["FULL_TP1_V1", "TP1 100%", false],
    ["TP1_TP2_50_50_V1", "TP1/TP2 50/50", true],
    ["TP1_TP2_60_40_V1", "TP1/TP2 60/40", true],
    ["STANDARD_60_20_20_REFERENCE_V1", "TP1/TP2/Runner 60/20/20", false],
  ];
  const $ = id => document.getElementById(id);
  const dateInput = $("accountingDate");
  if (!dateInput) return;

  let page = 1;
  let requestId = 0;
  let lastData = null;
  const toDateWib = () => {
    const values = Object.fromEntries(
      new Intl.DateTimeFormat("en-US", {
        timeZone: "Asia/Jakarta", year: "numeric", month: "2-digit", day: "2-digit"
      }).formatToParts(new Date()).filter(p => p.type !== "literal").map(p => [p.type, p.value])
    );
    return values.year + "-" + values.month + "-" + values.day;
  };
  const count = value => typeof value === "number" && Number.isFinite(value) ? value.toLocaleString("id-ID") : "—";
  const percent = value => typeof value === "number" && Number.isFinite(value)
    ? (value > 0 ? "+" : "") + value.toLocaleString("id-ID", {maximumFractionDigits: 4}) + "%"
    : "—";
  const set = (id, value) => { const el = $(id); if (el) el.textContent = value; };
  const td = (tr, value) => {
    const cell = document.createElement("td");
    cell.textContent = value;
    tr.appendChild(cell);
    return cell;
  };
  const clearData = () => {
    lastData = null;
    ["accountingFilled", "accountingValid", "accountingClosed", "accountingNet",
     "accountingWin", "accountingCoverage", "accountingLedgerQuality"].forEach(id => set(id, "—"));
    $("accountingPolicyRows").replaceChildren();
    $("accountingPositionRows").replaceChildren();
    set("accountingPages", "Halaman —");
    $("accountingPrev").disabled = true;
    $("accountingNext").disabled = true;
  };
  const showWarning = message => { set("accountingStatus", message); clearData(); };
  const render = data => {
    if (!data || data.model !== MODEL || !data.summary || !data.pagination ||
        !data.data_quality || !data.summary.by_exit_policy) {
      showWarning("Kontrak data Performance Accounting tidak sesuai; hasil tidak ditampilkan.");
      return;
    }
    lastData = data;
    const summary = data.summary;
    const quality = data.data_quality;
    const paging = data.pagination;
    set("accountingFilled", count(summary.filled_count));
    set("accountingValid", count(summary.ledger_valid_count));
    set("accountingClosed", count(summary.fully_closed_with_valid_ledger));
    set("accountingNet", percent(summary.average_closed_net_return_pct));
    set("accountingWin", percent(summary.closed_win_rate_pct));
    set("accountingCoverage", percent(summary.ledger_coverage_pct));
    set("accountingLedgerQuality", "Ledger hilang: " + count(summary.ledger_missing_count) +
      " · ledger invalid: " + count(summary.ledger_invalid_count));
    set("accountingStatus",
      "PAPER saja · Cohort berdasarkan tanggal fill WIB · perhitungan dari ledger M22 pada snapshot terkini." +
      (summary.accounting_coverage_status !== "COMPLETE" ? " Cakupan ledger belum lengkap." : "") +
      " Bukan PnL akun Binance atau return portofolio.");

    const policyBody = $("accountingPolicyRows");
    policyBody.replaceChildren();
    const producer = new Set(quality.current_m22_supported_policies || []);
    const future = new Set(quality.reporting_only_future_policies || []);
    for (const [policy, label, planned] of PROFILES) {
      const item = summary.by_exit_policy[policy];
      const tr = document.createElement("tr");
      td(tr, label);
      td(tr, producer.has(policy) ? "Aktif M22" : (planned && future.has(policy) ? "Reader siap; M22 belum aktif" : "Belum terverifikasi"));
      td(tr, item ? count(item.valid_ledger) : "—");
      td(tr, item ? count(item.closed) : "—");
      td(tr, item && item.closed ? percent(item.average_closed_net_return_pct) : "—");
      td(tr, item && item.closed ? count(item.wins) + " / " + count(item.losses) : "—");
      policyBody.appendChild(tr);
    }

    const rowBody = $("accountingPositionRows");
    rowBody.replaceChildren();
    const positions = Array.isArray(data.rows) ? data.rows : [];
    if (!positions.length) {
      const tr = document.createElement("tr");
      td(tr, "Belum ada posisi dengan ledger tervalidasi pada cohort ini.").colSpan = 7;
      rowBody.appendChild(tr);
    }
    for (const pos of positions) {
      const tr = document.createElement("tr");
      td(tr, pos.symbol == null ? "—" : String(pos.symbol));
      td(tr, pos.lane == null ? "—" : String(pos.lane));
      td(tr, PROFILES.find(p => p[0] === pos.exit_policy_id)?.[1] || String(pos.exit_policy_id || "—"));
      td(tr, pos.closed_as_of_snapshot ? "Selesai" : "Terbuka / parsial");
      td(tr, percent(pos.realized_net_return_pct_on_initial_notional));
      td(tr, percent(typeof pos.realized_fraction === "number" ? pos.realized_fraction * 100 : null));
      td(tr, pos.fill_at ? new Date(pos.fill_at).toLocaleString("id-ID", {
        timeZone: "Asia/Jakarta", day:"2-digit", month:"short", year:"numeric",
        hour:"2-digit", minute:"2-digit"
      }) : "—");
      rowBody.appendChild(tr);
    }
    page = Number(paging.page || 1);
    set("accountingPages", "Halaman " + page + " / " + Number(paging.pages || 1));
    $("accountingPrev").disabled = page <= 1;
    $("accountingNext").disabled = page >= Number(paging.pages || 1);
    set("accountingBasis", "Basis: tanggal fill (" + (data.period?.start_wib || "—") +
      " sampai sebelum " + (data.period?.end_wib_exclusive || "—") +
      "). Nilai NET hanya pada bagian yang sudah benar-benar dijual menurut ledger PAPER; " +
      "posisi parsial tidak dianggap sudah selesai. Fee model PAPER 0,10% per sisi. " +
      "Tanpa rekonstruksi transaksi lama. Tidak tersedia return portofolio.");
  };
  const refresh = async () => {
    const wanted = ++requestId;
    const date = dateInput.value;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) {
      showWarning("Pilih tanggal valid terlebih dahulu.");
      return;
    }
    set("accountingStatus", "Memuat ledger PAPER yang tervalidasi…");
    const query = new URLSearchParams({
      date, period: $("accountingPeriod").value, lane: $("accountingLane").value,
      page: String(page), page_size: "25"
    });
    try {
      const response = await fetch("/api/v2/performance/accounting?" + query.toString(),
        {cache: "no-store", credentials: "same-origin"});
      if (wanted !== requestId) return;
      if (!response.ok) {
        showWarning(response.status === 401 ? "Akses privat membutuhkan sesi login aktif."
          : "Accounting tidak tersedia (HTTP " + response.status + "). Tidak ada angka perkiraan.");
        return;
      }
      const data = await response.json();
      if (wanted === requestId) render(data);
    } catch (error) {
      if (wanted === requestId) showWarning("Gagal mengambil accounting PAPER. Tidak menggunakan angka lama atau estimasi.");
    }
  };
  const reset = () => {page = 1; refresh();};
  dateInput.value = toDateWib();
  dateInput.max = dateInput.value;
  dateInput.addEventListener("change", reset);
  $("accountingPeriod").addEventListener("change", reset);
  $("accountingLane").addEventListener("change", reset);
  $("accountingApply").addEventListener("click", reset);
  $("accountingToday").addEventListener("click", () => {
    dateInput.value = toDateWib();
    dateInput.max = dateInput.value;
    reset();
  });
  $("accountingPrev").addEventListener("click", () => {page = Math.max(1, page - 1); refresh();});
  $("accountingNext").addEventListener("click", () => {page += 1; refresh();});
  window.addEventListener("performance:refreshed", refresh);
  refresh();
})();
