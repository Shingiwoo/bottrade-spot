# BOTTRADE-SPOT — HANDOFF EKSEKUSI TERARAH: 3 FUNGSI UTAMA WEB UI

**Tanggal:** 15 Oktober 2026, Asia/Jakarta (WIB)  
**Prioritas tunggal:** hasil nyata dan aman pada Web UI hari ini, bukan memperpanjang penelitian P1  
**Repositori:** https://github.com/Shingiwoo/bottrade-spot  
**Status dokumen:** handoff operasional; BUKAN bukti implementasi/deploy atau persetujuan cutover  
**Kontrol utama:** `BOTTRADE_SPOT_MASTER_PLAN_P0_P5_3_TUJUAN_UI_2026-10-13.md`, architecture freeze, `CHANGE_CONTROL.md`; desain tampilan `BOTTRADE_SPOT_FINAL_LIVE_UI_TRADING_LANE_MASTER_PLAN_2026-10-09.md`. Jika berbeda, kontrak canonical Git dan keselamatan runtime berlaku.

## 0. Perintah untuk pelaksana sesi berikutnya

**KERJAKAN, JANGAN MENULIS MASTER PLAN BARU.** Mulai dari checkpoint terukur dalam dokumen ini. Periksa ulang latest Git/runtime SHA sebelum perubahan. Seluruh perubahan harus terarah ke hasil tiga fungsi berikut yang *terlihat* pada existing Live Monitor/Candidate Workspace/Trade Decision Board. Pakai source dan owner yang sudah ada. Jangan menambah G2.x/Txx, scanner, scheduler, dashboard lain, root-broker penelitian, READY owner, atau definisi strategi baru. Jangan mengulang P0.

**Tujuan dan batas waktu:** target delivery **15 Oktober 2026 sebelum 23:59 WIB**, bukan janji bahwa semua gate eksternal pasti lulus. Rangkaian sesi dapat berlanjut sepanjang hari **hanya ketika pelaksana aktif dalam percakapan**, tidak berjalan otomatis di latar belakang. Kebijakan Git saat ini membatasi **perubahan/repair maksimum 20 menit tiap sesi**. Permintaan pemilik agar satu blok kerja dapat sampai 60 menit diterapkan sebagai **3 sub-sesi maksimum 20 menit dengan STOP + laporan di tiap batas**, sampai pengecualian 60 menit benar-benar disahkan pada Change Control. Tidak boleh diam-diam mengabaikan aturan canonical.

**Kondisi selesai yang sah:** `DEPLOYED_AND_VERIFIED` per scope yang benar-benar lulus, atau `BLOCKED_ONE_PROVEN_CAUSE` dengan operator action spesifik. Jangan menyamakan 1.400+ pytest PASS, dokumen Git, HEAD branch, maupun symlink staging dengan hasil pengguna.

## 1. Tiga fungsi wajib — definisi penerimaan yang dapat diuji

| Fungsi | Wajib ada di Web UI | Otoritas data dan negative control |
|---|---|---|
| **1. Deteksi pergerakan** | `FIRST SEEN` sesuai cakupan jurnal; current + previous **8 Movement Stages**, waktu transisi, closed candle provenance; **14 Pattern** per koin dengan status/TF/level/evidence ketika tersedia; history/candidate search. | Existing BS Stage/SMC owner. Jika belum dibuktikan, `UNAVAILABLE/UNVERIFIED` eksplisit. Tidak mengklaim Rotation sebagai Stage, tidak memalsukan transisi atau mengisi semua 14 pola dari satu koin. |
| **2. Kelayakan trading sekarang** | Status `WATCH/NEAR/WAIT/SKIP/READY` sesuai BS, BTC/USDT.D, regime, RS, flow, struktur/SR, active resistance, room/risk; **WHY / BLOCKER / NEXT** dan waktu data, ranking kandidat pada snapshot yang sama. | Existing Market Context, Qualification/Final Plan. History READY tidak menjadi READY kini. Jika data tidak ada/stale, tampilkan status data, bukan BUY. |
| **3. Lane dan rencana entry** | FAST/Scalping, MEDIUM/Day Trading, SWING/Swing; masing-masing WATCH thesis bila benar; satu canonical Lane hanya dengan exact authority; entry zone, SL, TP, RR, exit hanya dari canonical READY immutable; trigger 5M/15M/1H & recheck. | Existing Lane owner dan BS plan; BE executor terpisah. `RECHECK_ENTRY_NOW` V2.2 adalah advisory, BUKAN BUY. `canonical_lane=null` tetap unclassified. |

**Source behavior:** 8 Stage = `PRE_GAINER`, `EARLY_IGNITION`, `ACTIVE_MOVER`, `HEALTHY_PULLBACK`, `SECOND_LEG_REACCELERATION`, `POST_EXPANSION`, `POST_EXPANSION_REJECTION`, `FAILED_IGNITION`. 14 Pattern = `DOUBLE_BOTTOM`, `INVERSE_HEAD_AND_SHOULDERS`, `FALLING_WEDGE`, `DOUBLE_TOP`, `HEAD_AND_SHOULDERS`, `RISING_WEDGE`, `BULLISH_FLAG`, `ASCENDING_TRIANGLE`, `CUP_AND_HANDLE`, `BEARISH_FLAG`, `DESCENDING_TRIANGLE`, `BEARISH_PENNANT`, `SYMMETRICAL_TRIANGLE`, `SYMMETRICAL_PENNANT`. 8/14 adalah cakupan engine + fixture, bukan keharusan setiap pattern/stage muncul alami hari ini.

**UI existing yang harus dipertahankan:** header Market Status; pada desktop 3 panel **Live Alerts + Focused Positions + Market Movers** SEJAJAR, Movers sekali saja dengan Top Gainers/Losers 1H/4H/24H; Primary-4 setelahnya; Trade Decision Board di bawah Primary-4; Candidate Detail, Searchable History, Macro risk warning, Rotation/PAPER, tujuh rute/menu; responsif pada 390/768/1200/1440 px. Tidak merusak Add/Edit/Stop Focused Positions dan halaman lama.

## 2. Bukti konkret terakhir: jangan audit ulang hal yang sudah terbukti

**Git (dicek 15 Oktober 2026):**

- `main` exact: `aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6` (periksa ulang sebelum commit).
- **UI #1057/#1058/#1060, Candidate Workspace #1063 sudah MERGED** (bukan Draft lagi); jangan membuat ulang UI dari nol.
- **Stage/Pattern/Lane PR #1153** HEAD `2748d767650b23ac066686e9d56daba4580c8bf1`, Open/unmerged, 45 files.
- **Consolidated root security PR #1200** HEAD `55f5aed34650e6c6940eed571d8a27a21b69338d`, Draft/unmerged, 174 files, review independen 0. **FREEZE**: bukan jalur wajib Web-only.
- **UI enhancements PR #1168** HEAD `f3bd1c37e753179a407397927a68968013646e55`, Draft/unmerged, 5 files, base historis; rebase/ambil diff hanya jika dibutuhkan.

**VPS control-plane (`vmi3305168`) — read-only evidence 15 Oktober 2026:**

- Existing loopback Web `http://127.0.0.1:8877/` **HTTP 200**; `/api/v3/live-root` **HTTP 200**, sekitar **381,344 B**.
- `/`, `/static/app.js`, `/static/app.css`: **3/3 SHA256 cocok** dengan `/home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/static/`.
- `presentation/current` -> release `cee42cc16e7e41e54b0a9df23cf5c53f38c09354`; receipt bernama `PASS_P4_P8_M1B_ROOT_STAGED_NO_CUTOVER` menyatakan **production_cutover=false**. Meskipun asetnya sedang tersaji di port 8877, jangan mengartikan receipt staging sebagai bukti public-cutover final. **URL publik belum terverifikasi.**
- API reconciliation **73 rows**: `NEAR_ENTRY=37`, `WATCH_BUILDING=34`, `CAPTURED_BUT_EXTENDED=2`; current `canonical_ready=0`, Generation ID hanya **3/73**, verified FAST Lane **2/73**, Lane kosong **71/73**. Itu *bukan* bukti bahwa seluruh 71 harus diberi Lane.
- API `candidate_reconciliation.rows` **tidak memiliki field `first_seen`, `stage`, atau `pattern`**. Inilah blocker data utama fungsi #1. Sebagian rows `EARLY_EVIDENCE=STALE`; jangan mencampur snapshot/episode berbeda.
- Candidate History existing `/api/v2/candidate-workspace/MAGICUSDT/history?limit=1&source=ALL` **HTTP 200** dalam **1,601 detik** pada pengujian ulang, 3,307 historical events dalam bounded projection dan `history_status=PARTIAL` (FAST source truncated). Timeout pengujian pertama tidak mewakili status final.
- `/candidate` **HTTP 200**; Candidate Workspace context `ACEUSDT` **HTTP 200**; **Stage/Pattern tidak muncul** di root read model yang diperiksa. HTML `ops-trio` ada, belum dibuktikan visual 4 viewport.
- Legacy BS pada audit 14 Oktober aktif menghasilkan 71 snapshot fresh. S8 PAPER inactive/disabled, 67 snapshot stale. Cohort berbeda; jangan copy data Legacy ke S8. Status systemd hari ini belum diverifikasi penuh karena SentinelX service/journal allowlist terbatas.

## 3. Cara mengerjakan: satu jalur delivery dan dua kelas rilis

**R1 `WEB_OBSERVATION_ONLY`:** lakukan segera untuk **read-model GET-only** dan Web UI berdasarkan evidence yang sudah sah. Canonical `CHANGE_CONTROL.md` sudah mengizinkan scope split Web vs trading decision sejak 10–11 Oktober; **ini bukan izin untuk melewati** exact SHA, import-closure/allowlist, browser/API negative tests, host trust, backup+restore, rollback, branch rules, dan persetujuan exact deploy. Rilis Web boleh dianggap `OBSERVATIONAL_UI_DEPLOYED_PARTIAL` bila Stage data belum ada; tampilkan `UNAVAILABLE` yang jujur.

**R2 `BS_SHARED_OBSERVATION/PRODUCER`:** diperlukan **hanya** untuk memperbaiki publisher Stage/Pattern/Native Lane pada existing owner jika source tidak bisa dibaca secara aman oleh Web. Gunakan #1153 dan source Stage/Lane proven, **bukan** #1200 174-file root research secara borongan. Pastikan 8 Stage/14 Pattern/3 Lane fixture, exact identity, closed bar, ledger dedup dan S7 relevant regressions. Perubahan writer/proses root mensyaratkan reviewed merged exact SHA, immutable release, affected writers, backup koheren + isolated restore, bounded natural cycle, rollback dan otorisasi operator yang eksplisit. Tidak boleh downgrade safety atau mengaktifkan PAPER/BE/LIVE/Telegram. Jika izin tak tersedia, R2 diberi `BLOCKED_OPERATOR_APPROVAL` dan R1 tetap dapat dikerjakan.

**Jangan tambahkan fitur baru:** tidak perlu membuat signer/market broker/daemon baru hanya untuk mengisi layar. Jika provenance dari current BS belum sah, kirim `UNAVAILABLE` + reason/freshness daripada rekayasa nilai. Jika diperlukan root/ACL, berikan **satu perintah operator exact-SHA scoped, tanpa membaca secret**; tidak membypass kebijakan.

## 4. Paket eksekusi berurutan — Selesaikan, tes, lalu rilis

**BLOK A — Baseline & diagnosis sempit (maksimum 20 menit repair):**

1. Refresh latest `main`, PR #1153/#1168/#1200, runtime release pointer, API snapshot T0, dan `docs/canonical/CHANGE_CONTROL.md`.
2. Lakukan crosswalk **hanya** existing Stage/SMC/Lane source -> authoritative BS outputs -> existing `spot_v4_web` adapter -> API current rows. Catat **tepat satu penyebab** absennya `first_seen/stage/pattern` di 73 row dan apakah Lane null adalah korrekt WAIT atau kehilangan projection. Jangan mengulang audit S8 global.
3. Tampilkan matriks field `SOURCE EXISTS | BS PUBLISHES | WEB READS | UI RENDERS | REASON`; pilih perubahan file sekecil mungkin. Gunakan `ops-trio`, workspace, board existing.

**BLOK B — Implementasi API/read-model minimum (satu atau lebih sub-sesi ≤20 menit):**

1. Jika authoritative Stage/Pattern/first_seen **sudah dipublikasikan** dan aksesnya aman: tambahkan projection GET-only ke existing `spot_v4_web` + `/api/v3/live-root` (bukan endpoint/worker baru), exact `symbol + opportunity_id + episode + generation_id + market_context_id` bila ada; `stage_current/previous`, `stage_as_of`, pattern array evidence, data status dan age. Tanpa exact binding, `UNAVAILABLE`.
2. Jika **belum dipublikasikan**: gunakan smallest **existing** Stage owner writer integration melalui R2 *hanya setelah* governance/backup/approval. Jangan membuat current Stage dari candle masa depan atau hasil hindsight di UI.
3. Tampilkan WHY/BLOCKER/NEXT dari gate BS terdekat, bukan inferensi JS; Lane hanya yang berotoritas, plan numeric hanya READY yang current. Payload/budget normal tetap <500 KB sebagai target, jaga backward compatibility.
4. Test: T0/T1 replay, wrong generation, future candle, stale BTC/USDT.D, missing pattern, unqualified lane, false READY, cross-source symbol-only join, duplicate. Assert fail-closed.

**BLOK C — UI existing (sub-sesi ≤20 menit):**

1. Reuse merged UI dan diff minimal #1168. Tambahkan detail FIRST SEEN, Stage/current/history, Pattern+TF+status, WHY/BLOCKER/NEXT + data age, FAST/MEDIUM/SWING dan trigger. Tidak ada UI scoring/BUY.
2. Pertahankan layout 3 panel dan fungsi 10+10 Movers, copy, Primary-4, Focused Add/Edit/Stop, tujuh routes, Searchable History. Tampilkan unclassified, partial, stale dan no-READY dengan jujur.
3. Tes browser/DOM 390, 768, 1200, 1440 px, keyboard, no JS errors, candidate/detail exact identities, request timing/size.

**BLOK D — Review dan RELEASE (sub-sesi ≤20 menit, dengan GO/NO-GO):**

1. Pisahkan R1 Web-only SHA/file allowlist/dependency closure dari R2 producer SHA. `git diff --name-status`, source changed-file scope dan smoke tests; offline pytest + Canonical Governance + Documentation Sync, tidak memakai paid Actions.
2. Periksa existing root trusted deploy/rollback operator, actual Web service owner/path, baseline pointer, backup + tested restore; verifikasi Git branch protection dan prasyarat reviewer benar-benar diperlukan.
3. **Deploy R1 Web-only setelah explicit exact-SHA authorization dan preflight PASS.** Periksa endpoint publik (URL benar harus ditemukan, bukan diasumsikan), `/`, `/candidate`, API, history, assets SHA, CPU/RAM, 5xx, identity parity, browser 4 viewport. Bila gagal, segera rollback sesuai operator yang disetujui. Jangan mengubah Legacy BS/PAPER.
4. R2 observation bisa dideploy **terpisah** hanya setelah seluruh gate-nya PASS. Tidak ada copy snapshot Legacy->S8, marker palsu, synthetic READY, root writer tanpa approval.

**BLOK E — Acceptance per-koin dan penutupan (sub-sesi ≤20 menit):**

- Verifikasi empat kondisi nyata/causal-frozen T0: PRE_GAINER, expansion/continuation, pullback/second-leg, failed/post-expansion. Jika tidak tersedia alami, tandai fixture/replay, bukan live proof.
- Verifikasi 9-symbol History negative/positive: `MAGIC, KAIA, BAT, ZK, RLC, PIXEL, C98, ALT, LUMIA`; history availability dibatasi retention, tidak klaim first-ever.
- Untuk tiap kandidat cocokkan BS source native, API JSON, DOM/screenshot, timestamps, exact ID, market context, provenance; GET only, 0 BUY palsu.
- Update Git `CHANGELOG.md`, docs/operations receipt, PR body; jika ada deployment, tulis exact deploy SHA + rollback proof + URL publik dan screenshot.

## 5. Kelulusan hasil hari ini: jangan menipu status

| Kriteria | PASS bila | Jika tidak |
|---|---|---|
| Live Web layout | 3 panel visual benar, 10+10 Movers bila source ada, 7 routes, 4 viewport, Focused actions aman | `UI_VISUAL_HOLD` |
| Goal #1 | First Seen, Stage+Pattern source-native pada sampel terverifikasi, T0/T1 atau natural evidence; absent benar-benar UNAVAILABLE | `STAGE_PATTERN_SOURCE_HOLD`, **bukan** PASS |
| Goal #2 | Market/tradability WHY/BLOCKER/NEXT serta freshness/risk dari BS exact T0 | `TRADABILITY_DATA_HOLD` |
| Goal #3 | 3 Lane WATCH where evidenced; canonical Lane/entry numbers hanya yang sah, null tetap UNCLASSIFIED, 0 fake READY | `LANE_PLAN_SOURCE_HOLD` |
| R1 release | Git SHA = deployed trusted Web hashes; API/HTTP/browser/rollback proven; no BS/PAPER/BE mutation | `WEB_RELEASE_HOLD` |
| R2 producer | reviewed source, exact root-trusted release, provenance, 1+ natural or explicitly accepted frozen causal replay, no concurrent writer risk | `P1_RUNTIME_HOLD` |

**Definisi status:** `P0_PASS`, `P1_SOURCE_PASS` (jika sesuai QA), `P1_RUNTIME_HOLD/PASS` terpisah, `P2_API_PASS/HOLD`, `P3_UI_PASS/HOLD`, `P4_WEB_DEPLOYED_PARTIAL/FULL/HOLD`, `P5_ACCEPTED/HOLD`. `FULL_3_OBJECTIVES_PASS` hanya jika bukti ketiga tujuan nyata pada runtime+Web yang disetujui. Tuntaskan rilis parsial aman bila R2 eksternal blocked, tetapi **jangan klaim memenuhi semua permintaan**.

## 6. STOP RULES agar tidak menjadi DEV ABADI

- **STOP memperbesar PR #1200**; tidak membuat G2.13/T23, root-broker prototipe lagi, atau PR baru tanpa hubungan langsung ke Web deliverable. Existing PR boleh direview/diambil diff selektif, bukan di-merge otomatis.
- Setiap sub-sesi harus mengubah produk, menguji/merilis perubahan yang sudah ada, atau menemukan **satu blocker faktual**. Bila tidak ada jalur menuju salah satunya, hentikan dan koreksi tindakan, bukan menerbitkan runbook spekulatif.
- Bila block **review, permission, or root**: sebut exact file/service/command SHA + persetujuan operator yang diperlukan. Jangan meminta konfirmasi umum yang sama berulang kali.
- **No shortcut:** Jangan melemahkan hard trading gates, memaksa WAIT jadi READY, mengaktifkan S8 PAPER, memodifikasi order atau LIVE, atau menyebarkan secrets.
- Gunakan dua kelas release R1/R2, tidak mengikat Web-only pada S7-sensitive producer jika transitive dependencies tidak terlibat dan isolasi telah dibuktikan.
- Jika waktu sesi habis, STOP; laporkan DONE, PENDING, TEST, GIT, VPS, BLOCKER, NEXT secara ringkas. Jangan menyatakan akan lanjut otomatis.

## 7. Template final tiap sub-sesi (wajib isi dari hasil nyata)

    DATE_WIB=
    SESSION=; SCOPE=R1_WEB_ONLY|R2_BS_SHARED|READ_ONLY
    TARGET_GOAL=1|2|3|RELEASE
    MAIN_SHA=; SOURCE_TESTED_SHA=; PR=; DEPLOYED_SHA=; ROLLBACK_SHA=
    DONE=; NOT_DONE=
    TESTS=focused N/N; regression N/N; governance PASS/HOLD; docsync PASS/HOLD
    VPS=verified runtime pointer, HTTP+API status, current owner, live status
    UI=public URL (if tested), screenshot 1440/1200/768/390, API-vs-DOM parity
    RELEASE=NOT_ATTEMPTED|GO|DEPLOYED_AND_VERIFIED|ROLLED_BACK|BLOCKED
    BLOCKER=ONE_CONCRETE_CAUSE_OR_NONE
    REQUIRED_OPERATOR_ACTION=exact scoped command or NONE
    NEXT=ONE_ACTION_ONLY
    PAPER_BE_LIVE=UNCHANGED

## 8. Referensi wajib, tidak perlu membuat roadmap baru

- Master P0–P5: `BOTTRADE_SPOT_MASTER_PLAN_P0_P5_3_TUJUAN_UI_2026-10-13.md` (file Library/attachment; benar untuk tiga target).
- Final UI V4: `BOTTRADE_SPOT_FINAL_LIVE_UI_TRADING_LANE_MASTER_PLAN_2026-10-09.md` (tata letak tiga panel, route dan Lane labels).
- `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `docs/canonical/CHANGE_CONTROL.md` (Git main).
- `docs/operations/SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_20261012.md` (R0/R1/R2 dan batas deployment).
- Existing PRs: https://github.com/Shingiwoo/bottrade-spot/pull/1153 , https://github.com/Shingiwoo/bottrade-spot/pull/1168 , https://github.com/Shingiwoo/bottrade-spot/pull/1200 .
- SOP Library `SOP-ANALISIS-CRYPTO-v2.1.md`; addendum V2.2 bersifat advisory/shadow.

**Pesan terakhir kepada pelaksana:** Pada respons pertama, lakukan tindakan terukur dari BLOK A dengan Git/VPS yang ada; jangan sekadar mengulangi dokumen ini. Hasil prioritas adalah Web UI yang bisa digunakan dan diverifikasi, bukan pekerjaan source-only tanpa rilis.