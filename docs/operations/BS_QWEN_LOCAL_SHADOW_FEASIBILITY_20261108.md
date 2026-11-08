# BOTTRADE-SPOT — Qwen Lokal: Feasibility, Cakupan, dan Shadow Acceptance

**Tanggal:** 2026-11-08 WIB  
**Status:** RESEARCH/DESIGN_ONLY — NOT_INSTALLED / NOT_BENCHMARKED / NOT_CONNECTED / NOT_PROMOTED  
**Target:** `Shingiwoo/bottrade-spot`; VPS `vmi3305168`.  
**Otoritas:** NONE; tidak mengubah M21 READY, M22 PAPER, M23 Telegram, M37 Web, M24 BE, atau LIVE.

## 1. Latar belakang dan status yang benar

Operator meminta alternatif **Qwen3.5 2B Q4_K_M** dan **Qwen3 4B Instruct 2507 Q4_K_M** untuk cadangan reasoning Weekly Macro BTC serta pemanfaatan observasional lain di BS. Ini **belum** persetujuan perubahan contract/provider canonical, pengaktifan failover, pemasangan service/timer/daemon, atau penyalinan data produksi ke provider lain.

Canonical freeze (`docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `AGENTS.md`, `docs/canonical/CHANGE_CONTROL.md`) melarang modul fungsional baru, komponen independen, feeder, service, timer, dan authority baru. Implementasi masa depan **harus** ditinjau sebagai integrasi dalam pemilik existing M9C/observation, bukan AI signal engine/READY owner terpisah. Dokumen ini tidak mengubah freeze tersebut.

### Audit kemampuan VPS — SentinelX, 2026-11-08

- Host: `vmi3305168` (control-plane), 6 vCPU AMD EPYC, RAM `11955 MiB` (~11.7 GiB), `MemAvailable 7604 MiB` (~7.4 GiB) pada sampel terakhir, swap 0, disk kosong ~205 GiB.
- Beban produksi: Python process terbesar ~2.6 GiB RSS pada audit sebelumnya; ada observasi Web S4 `WEB_MEMORY_HIGH`. `nvidia-smi` dan `ollama` tidak ditemukan; tidak ada bukti inference GPU.
- `/home/bottrade-spot-sync` Git snapshot HEAD `b716b014`, detached dan clean, tetapi **bukan** executable immutable BS/PAPER/Web release. M9C existing module tersedia di Git; pembacaan tree `screener_v33` lewat identitas SentinelX nonroot dibatasi Unix permission.
- Tidak aman menjalankan dua model bersamaan pada mesin ini. Tidak boleh mengalokasikan seluruh `MemAvailable` ke AI (headroom scanner/Web/PAPER harus dipertahankan).
- Probe isolasi tambahan: host menggunakan **cgroup v2** (`cgroup2fs`) dengan controller `cpu` dan `memory` tersedia; `systemd-run`, `prlimit`, `taskset`, `timeout` ditemukan, Docker binary ada; `llama-cli` dan Ollama binary **belum** tersedia. Ini baru membuktikan primitive OS ada, **bukan** izin delegasi cgroup/sudo atau lulus isolasi model. Agent SentinelX adalah user `sentinelx` nonroot.
- Temuan kapasitas bersifat point-in-time, **bukan** hasil benchmark latency/model atau jaminan stabilitas.

### Dua model yang akan dibandingkan

| Model | Identitas exact untuk evaluasi | Download Q4 (sekitar) | Aplikasi awal |
| --- | --- | ---: | --- |
| Qwen3.5 2B | `qwen3.5:2b-q4_K_M` | 1.9 GB | penjelasan bounded, laporan quality, klasifikasi evidence |
| Qwen3 4B Instruct | `qwen3:4b-instruct-2507-q4_K_M` | 2.5 GB | reasoning multi-evidence, macro scenario shadow |

Ukuran disk bukan RAM inferensi. Context window 256K yang diiklankan **bukan** instruksi untuk mengalokasikannya pada VPS ini; pengujian awal harus memakai konteks kecil, input evidence yang dibatasi, satu request pada satu waktu. Model digest harus dipin sebelum setiap benchmark atau promotion; jangan memakai tag `latest` untuk validasi yang harus reproducible.

Sumber model: https://ollama.com/library/qwen3.5/tags dan https://ollama.com/library/qwen3/tags. Ollama `/api/generate` mendukung JSON/schema output, `stream=false`, `keep_alive=0` untuk unload, tetapi itu **tidak** membuktikan schema valid tanpa validator: https://docs.ollama.com/api/generate.

## 2. Kontrak M9C yang tidak boleh dilangkahi

Baca `screener_v33/spot_v4/macro_reasoning_bridge_v1.py` dan `docs/SPOT_V4_WEEKLY_MACRO_M9C_REASONING_BRIDGE_V1_20261004.md`.

M9C `PROVIDERS` saat ini **hanya**:
`EXTERNAL_CHATGPT_AUTOMATION`, `APPROVED_OPENAI_API_PROVIDER`, `OPERATOR_FALLBACK`.

`LOCAL_QWEN` **belum** ada. M9C juga **tidak memanggil network atau menjalankan LLM**. Dilarang menyamarkan automatic Qwen output sebagai `OPERATOR_FALLBACK` atau `APPROVED_OPENAI_API_PROVIDER`. Scope future yang sah memerlukan review eksplisit exact provider contract, model identity/digest, executor/process isolation, input/output schema, provenance, hash, audit log, security dan rollback; tetap dalam existing M9C owner, tanpa memodifikasi M21/BE.

Wajib mematuhi SOP Library `SOP-Weekly-Macro-BTC-v1.4.md` dan `SOP-ANALISIS-CRYPTO-v2.1.md`, addendum `SOP-ENTRY-TIMING-RECHECK-v2.2-2026-10-09.md` tetap SHADOW/OBS.

Pipeline yang diusulkan untuk gate, **bukan** topologi produksi yang diaktifkan:

```text
existing M9B timestamped packet + source manifest
  -> existing M9C reasoning request (cutoff/hash/deadline)
  -> PRIMARY: current operator/ChatGPT task (existing)
  -> SHADOW ONLY: isolated sequential Qwen 2B vs 4B evaluation, untrusted JSON
  -> existing M9C strict validation (NO auto-publish)
  -> offline comparison / immutable audit evidence
  -> after explicit gates/change-control only: M9D -> M1
```

`M9B WAIT_SOURCE` dan `FAIL_CLOSED` **tidak** boleh dilewati; `PARTIAL_READY_FOR_REASONING` hanya bila explicit allow dan berpenalti. `M9C` forecast-first mewajibkan event HIGH punya expected direction UP/DOWN/FLAT versus sourced previous, numeric low/point/high with units/confidence, exact sourced consensus/as-of, source-bound rationale, BEFORE event T0, BTC base direction + BULL/BEAR scenario + daily paths/invalidation. Data official actual yang muncul setelah source cutoff **tidak boleh** menjadi forecast history. W45 frozen.

## 3. Cakupan BS yang diizinkan untuk dievaluasi

Semua fitur AI di bawah bersifat **read-only advisory atau shadow research**, tidak pernah mengeluarkan aksi `BUY`, `CANONICAL_READY`, memodifikasi plan, mengirim pesan broker, membuka posisi, atau menulis Web canonical.

| Urutan | Existing owner | Tugas kandidat AI | Penempatan |
| --- | --- | --- | --- |
| P0 | M9B/M9C/M9D/M1 Weekly Macro | forecast range+direction, BTC BASE/BULL/BEAR, risiko event | Qwen3 4B shadow, Qwen3.5 2B comparator |
| P1 | M4/UMC market context | menguraikan interaksi BTC/USDT.D/DXY/yield/flow; status missing | 4B advisory, tidak mengganti deterministic market gate |
| P1 | M9E/M2/M3/M7 event/reforecast | komentar surprise/reaction and revision reason based on verified official actual | 4B shadow; actual tetap deterministic original-source |
| P2 | Sonar / Early Detection / Unified Discovery | penjelasan mover vs watch/WAIT, alasan anti-chase, precursor false-negative | 2B summarizer, 4B audit; tidak memfilter admission |
| P2 | M19/M20 final qualification / SOP v2.2 | penjelasan WAIT, SKIP, early entry vs chase dan timing miss | 2B explanation-only, no requalification |
| P2 | M22 PAPER / Observation / M8 accuracy | postmortem STOP-first/TP1, capture gap, lane audit dengan exact trade identity | 4B synthesis; WR/PF/expectancy tetap dihitung Python |
| P3 | existing S4/M9B source monitoring | ringkasan `STALE`, `UNAVAILABLE`, `WAIT_SOURCE`, anomalous statuses | 2B; tidak mengubah timer/incident management |
| P3 | M37 Web / M23 Telegram presentation | penjelasan existing canonical status/card saja | 2B; tidak mengirim/EDIT message baru |

Batas fundamental: `LANE != STRATEGY != SETUP != ENTRY POLICY != EXIT PROFILE`. FAST 15m bias/5m confirm/1m OBS only, MEDIUM 4H/1H/15m, SWING 1W/1D/4H. LLM boleh menjelaskan keputusan canonical tetapi tidak menyusun plan baru, menghapus gate, mengubah skor, atau memberi BUY saat technical FAIL. Untuk perubahan strategi, wajib forward causal evidence dan promotion terpisah.

## 4. Bench/proteksi yang diwajibkan sebelum instalasi atau aktivasi

**Phase A — Gate check / no model loaded:** verifikasi cgroup v2, exact available RAM saat BS cycle aktif, Web S4 warning, GPU availability, model license/digest, FRED/M9B source packet, shutdown/cancel path. Jika belum ada izolasi limit keras, **STOP**.

**Phase B — Isolated one-shot candidate, no timer/service:** hanya setelah review change control, satu model pada satu waktu; CPU-only start, context kecil (mis. 2048 token), concurrency 1, suhu deterministic, bounded prompt & output, hard wall timeout, memory ceiling dan cleanup. Ambang awal yang diusulkan untuk uji (belum tervalidasi): CPU <= 2 vCPU, Qwen2B RSS <= 3.5 GiB, Qwen4B RSS <= 4.5 GiB, headroom `MemAvailable` pasca-load >= 3 GiB, no OOM/swap; hentikan saat miss. Limit harus ditegakkan oleh OS/cgroup, bukan hanya prompt. Kegagalan tidak boleh mempengaruhi BS/paper/Web.

**Phase C — Shadow regression:** replay snapshots yang **tersimpan sebelum cutoff**; tanpa backfill hindsight. Track per model:
- JSON/schema validity dan complete forecast-first M9C gate;
- verified source citation identity; 0 fabricated previous/consensus/actual/cutoff;
- direction/range accuracy hanya ketika actual official datang setelah T0, tidak dihitung sebelum;
- latency cold-start, tokens/sec, peak RSS, CPU saturation, P99 BS cycles, Web S4 memory, OOM;
- same-input reproducibility, malformed input, stale packet, mismatch hashes, timeouts, wrong week, response truncation;
- artifact `SHADOW_ONLY`, `NOT_PUBLISHED`, `authority=NONE` di luar canonical state.
- Tidak boleh mengeklaim accuracy superiority sebelum sample dan before/after comparison ada.

**Phase D — Decision gate:** jika kedua model gagal M9C atau menggangu VPS, tidak ada production promotion; arah alternatif ialah mesin terpisah. Jika satu lulus, review owner M9C provider contract dan failover semantics dalam PR terpisah, lalu exact source/deploy/rollback/natural acceptance. `SPOT_V4_MACRO_WEEKLY_AUTO=false` dan `SPOT_V4_MACRO_AUTO_PUBLISH=false` tidak dibalik oleh dokumen atau pilot ini.

## 5. Immediate status dan langkah tersisa

- **DONE (this session):** Git M9C/M9A/canonical contracts reviewed; SOP Library located; VPS RAM/CPU/swap/disk probe; exact Qwen tags + API and Binance market documentation reviewed; proposed shadow-only use-case matrix documented.
- **NOT DONE:** tidak mengunduh atau menjalankan kedua model, tidak mengukur inference runtime, tidak menulis executor, tidak membuka provider allowlist M9C, tidak menginstal Ollama/llama.cpp, tidak membuat timer/service, tidak mengaktifkan scheduler atau publish; tidak mengubah trading authority.
- **Next bounded implementation only after change-control review:** read-only baseline collection plus isolated one-shot Qwen3.5 2B Q4 benchmark first; stop if resource headroom fails; Qwen3 4B comparison only after pass. No simultaneous load.


## 6. NEW — Source-recovery research 8 Nov 2026 (VPS HTTPS proofs, NOT automatic admission)

Requested intent: when M9B calendar/consensus/evidence is missing, use Qwen to **help find and compare alternative current sources**. **Technical distinction:** local Qwen is not an Internet browser; existing M9B, or its explicitly approved in-owner retrieval/verification logic, must perform bounded HTTPS requests. Qwen may label/reconcile evidence and propose approved-source links, never invent publisher timestamps nor mark verification complete.

### Read-only direct-VPS source probes

Host `vmi3305168` agent `sentinelx`, capture 2026-11-08 01:02 UTC (08:02 WIB). SHA256 is of directly fetched raw HTTP response **for diagnostic purposes only**; no immutable production archive or M9B provider admission was written. All values are per single sample, not uptime guarantees.

| Source | HTTP observation | Raw bytes | Raw SHA256 | Interpretasi |
| --- | --- | ---: | --- | --- |
| U.S. Census, https://www.census.gov/economic-indicators/2026-calendar-listview.html | 200 | 79,658 | `926d0b5b85a44e572d3017f47ac1f4300d00b7f61b380010e7ed1108c574fd6b` | candidate for official calendar cross-check |
| NY Fed, https://www.newyorkfed.org/research/calendars/i-nov26.html | 200 | 111,417 | `b8c8360a8bc19fefc6be129d13066e320cc31deb9f41ad0d256c657fb7cf5336` | official cross-agency event inventory, not first-party authority for BLS actual |
| TD Economics, https://economics.td.com/domains/economics.td.com/documents/reports/bottom-line/tables/2026-11-06/upcoming.htm | 200 | 32,822 | `5f9d9eb128e5a3763ec6a3081bee7ba8c248a665a9d50e0ee132e9cbe037a42a` | published 6 Nov weekly public calendar; **consensus CANDIDATE only**, source Bloomberg/TD Economics, intraday survey as-of not verified |
| BLS official .ics, https://www.bls.gov/schedule/news_release/bls.ics | 403 | — | — | VPS access blocked in this sample. Do not equate public Web accessibility with VPS admission |
| ADP https://mediacenter.adp.com/2026-10-27-ADP-National-Employment-Report-Preliminary-Estimate-for-October-10%2C-2026 | read timeout | — | — | one-time timeout, not evidence that ADP is permanently unavailable |

### W46 2026-11-09/2026-11-15 discovered source roles

- **Official BLS (agency calendar)**: CPI Oct, Real Earnings Oct at Tue 10 Nov 08:30 **EST = 20:30 WIB**; PPI Oct Fri 13 Nov 08:30 EST = 20:30 WIB. BLS official schedule: https://www.bls.gov/schedule/2026/11_sched_list.htm. HTTPS direct VPS .ics failed 403, but existing approved M9B BLS raw archive has past verified evidence. Reuse exact current snapshot where valid; don't imply today's proof approved.
- **Census and NY Fed**: Wholesale Trade / Wholesale Inventories 9 Nov 10:00 EST (22:00 WIB), plus NY Fed Survey of Consumer Expectations 9 Nov 11:00 EST (23:00 WIB); 12 Nov Existing Home Sales 10:00 EST (22:00 WIB). Cross-check exact publisher per event and don't treat all as HIGH automatically. https://www.census.gov/economic-indicators/2026-calendar-listview.html, https://www.newyorkfed.org/research/calendars/i-nov26.html
- **Official DoL**: 12 Nov claims 08:30 EST = 20:30 WIB, current M9B already discovered as recurring/publisher rule and still PARTIAL calendar. No first-party actual before T0.
- **Official ADP**: prior press states weekly NER Pulse scheduled Tue 10 Nov 08:15 EST = 20:15 WIB, **not monthly ADP NER**. Existing M9B optional prior press-link fetch is appropriate when reachable. https://mediacenter.adp.com/2026-10-27-ADP-National-Employment-Report-Preliminary-Estimate-for-October-10%2C-2026
- **TD Economics** Nov6 published calendar shows CPI MoM 0.3% vs previous 0.6%, Claims 195k vs 189k, PPI MoM 0.4% vs 1.3% (plus other data). These are **secondary estimates / consensus candidates**, not verified source-as-of licensed survey sample. Existing BiQuote/ShowMyTrades CPI 0.5% vs 0.3% conflict still remains; secondary agreement is not enough to auto-promote to original M9B `survey_consensus`. Source: https://economics.td.com/domains/economics.td.com/documents/reports/bottom-line/tables/2026-11-06/upcoming.htm
- **Trading Economics** commercial API markets calendar forecast/consensus/PIT, which may resolve provenance if **access/licensing and pre-cutoff PIT** are approved; no subscription/API entitlement verified. https://tradingeconomics.com/api/calendar.aspx

### Allowed design inside existing M9B (NOT active)

```text
M9B existing official primary schedule or reference fails/returns PARTIAL
 -> Existing M9B source discovery checks approved publisher list (Census/BLS/DoL/BEA/Fed/ADP),
    then approved secondary references with provenance/capture
 -> Bounded HTTPS (fixed host+path, HTTPS, no external redirects/SSRF, size/time/rate caps)
 -> Raw SHA256, captured_at UTC, publisher/as_of/release_id/week_id, revision policy
 -> Deterministic original-publisher identity/time/metric/unit matching
 -> Qwen shadow: source extraction classification, conflicting evidence explanation,
    missing-source search suggestions restricted to approved hosts
 -> Existing M9B independent validation:
      OFFICIAL_SCHEDULE_VERIFIED only with true first-party proof;
      SECONDARY_CONSENSUS_CANDIDATE until licensed survey and point-in-time proven;
      PROXY_CONFLICT stays unresolved; missing status WAIT_SOURCE/PARTIAL
 -> Existing M9C forecast-first only for eligible snapshot
 -> M9D and M1 only after original mandatory gates
```

No unrestricted browser shell / speculative Google snippets are promoted to M9B; no new timer, collector, LLM-owned source truth or direct M1 publisher. Qwen's tool-capability claims do not imply a network tool exists; a bounded executor and its authorization are prerequisites.

### Non-goals and acceptance

- Do not replace **true DXY** with the FRED broad USD index, do not confuse broker consensus with model forecast, do not use post-event official actual for pre-event prediction.
- A corrected calendar subset must still be marked partial until a validated whole-week inventory exists. Weekly completeness also depends on verified historical/financial/cross-market/liquidity/pricing inputs, not just event count.
- Success metric for a future change: source gaps reduced with source-specific primary/secondary proof and exact cutoff, conflicts acknowledged, no fabricated verification, no accidental 403 retries/host bans, no Web/BS load impact, no canon/BE mutation.
- 2026-11-08 audit = **INTERNET_FALLBACK_RESEARCH_PASS / VERIFIED_W46_FULL_M9B=NO / AUTO_SOURCE_RECOVERY=NOT_IMPLEMENTED**.

## 7. Confirmed tool restrictions and safe CPU-only alternative (8 Nov)

- `systemd-run --user --scope ...`: fails `DBUS_SESSION_BUS_ADDRESS/XDG_RUNTIME_DIR` not defined.
- `systemd-run --scope ...`: fails interactive privilege required for system transient unit; no operator root privilege was escalated.
- Docker CLI exists but Docker socket not connected (`unix:///var/run/docker.sock`).
- For **single-shot nonservice benchmark** an OS-enforced `prlimit --as=...` virtual-memory ceiling, `prlimit --cpu=...`, `taskset` CPU affinity, `nice`, and a watchdog aborting on low `MemAvailable` can be tested. This is **less isolation than a dedicated cgroup service**, with accounting limitations, and is NOT a recommendation to activate ongoing Qwen inference on production.
- Any future production failover requires operator-authorized systemd/cgroup resource isolation, a rollback plan, exact M9C provider contract review and natural BS/PAPER regression before activation.
