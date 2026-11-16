# BOTTRADE-SPOT — Rencana Uji Historis AI Lokal Macro BTC (Point-in-Time Replay) V1

**Tanggal perencanaan:** 17 November 2026 WIB  
**Status:** PLAN_ONLY / GIT_DOCUMENTATION_ONLY / NOT_IMPLEMENTED / NO_VPS_ACCESS  
**Repo:** \`Shingiwoo/bottrade-spot\`  
**Owner fungsional:** existing Weekly Macro M9B (source packet) → M9C (reasoning bridge) → M9D/M1 (publication); M2/M3/M7/M8 untuk evaluasi historis  
**Tujuan:** memilih AI lokal yang secara terukur dapat membuat *forecast-first* mingguan berdasarkan informasi yang tersedia **pada saat forecast dibuat**, tanpa membaca actual ekonomi, market reaction, atau revisi data masa depan.

> **Tidak melakukan uji model, perubahan kode executable, download model, koneksi VPS, merge provider M9C, deploy, setup service/timer, atau perubahan M1/READY/PAPER/BE/LIVE dalam pekerjaan perencanaan ini.** Rencana ini baru boleh dieksekusi setelah akses VPS tersedia, ada pemeriksaan sumber dan kapasitas terkini, serta change-control yang sesuai. Jangan menginterpretasikan status plan sebagai bukti benchmark telah berhasil.

## 1. Source of truth dan aturan tidak boleh dilanggar

Urutan aturan:
1. Library \`SOP-Weekly-Macro-BTC-v1.4.md\` (canonical, termasuk addendum forecast-first 29 Oktober), \`SOP-ANALISIS-CRYPTO-v2.1.md\` (canonical saat ditelaah), dan \`AGENTS.md\`.
2. Addendum \`SOP-ENTRY-TIMING-RECHECK-v2.2-2026-10-09.md\` berstatus **EXPERIMENTAL/SHADOW/NOT CANONICAL**, bukan pengganti SOP analisis.
3. Kontrak existing M9B/M9C/M9D/M1, \`docs/canonical/CHANGE_CONTROL.md\`, \`docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md\`.
4. Dokumen \`docs/SPOT_V4_WEEKLY_MACRO_M9C_REASONING_BRIDGE_V1_20261004.md\`, \`docs/plans/SPOT_V4_WEEKLY_MACRO_M9_FULL_AUTOMATION_V1_20261004.md\`, \`docs/operations/BS_QWEN_LOCAL_SHADOW_FEASIBILITY_20261108.md\`.

Kondisi baseline yang direkam Git 8 Nov (historical evidence, **bukan status VPS 17 Nov**): 6 vCPU, 11,955 MiB RAM, swap 0, GPU tidak terverifikasi; Qwen3.5 2B yang sudah terpasang hanya **M9B source-only advisory**, bukan approved M9C provider. W45 frozen masih \`source_complete=false\`; W46 operator run menghasilkan \`WAIT_SOURCE\`, tanpa M9C/M9D/M1 publication. Model lokal tidak bisa memperbaiki missing source/consensus hanya dengan reasoning.

**Immutable:** W41–W45 atau baseline lain yang sudah FROZEN tidak ditambal dengan forecast backdated. Eksperimen ini memakai dataset penelitian dan hasil prediksi baru berlabel \`HISTORICAL_REPLAY_ONLY\`, tidak pernah ditulis menjadi M1 historis yang mengaku dibuat sebelum T0.

## 2. Pertanyaan eksperimen

- Model mana paling konsisten menghasilkan prediksi arah indikator (\`UP/DOWN/FLAT\`) **relatif previous**, numeric low/point/high, surprise relatif **point-in-time consensus**, dan reasoning yang mengutip hanya bukti pre-release?
- Apakah model memberi nilai tambah dibanding baseline sederhana: (a) previous/no-change, (b) public consensus yang memang tersedia saat cutoff, dan (c) trend/rolling-median causal?
- Apakah skenario BTC BASE/BULL/BEAR menyebut trigger, close/retest, invalidation, target nominal **beserta % dari BTC reference**, dan sesuai perubahan BTC sesudah event secara lebih baik dari baseline sederhana?
- Bagaimana validitas schema, hallucination, latency, RAM, dan dampak ke BS/Web/PAPER bila suatu hari dijalankan di host existing?
- Apakah keberhasilan pada sejarah bertahan pada **out-of-sample forward**? Replay historis tidak boleh dianggap membuktikan model benar-benar tidak tahu masa lalu melalui pretraining.

## 3. Kandidat, fairness, dan identitas model

| Lane | Kandidat | Peran uji | Status saat rencana dibuat |
|---|---|---|---|
| Non-Qwen A | Microsoft Phi-4 Mini Instruct (varian quantized CPU-friendly) | reasoning numerik dan output JSON | *proposal*, model file/digest belum diverifikasi |
| Non-Qwen B | Ministral 3 3B Instruct (varian quantized CPU-friendly) | scenario synthesis dan instruction-following | *proposal*, model file/digest belum diverifikasi |
| Non-Qwen C | Gemma 4 E2B (varian quantized CPU-friendly) | reasoning pembanding | *proposal*, resource/license/digest belum diverifikasi |
| Existing control | Qwen3.5 2B yang tercatat sebagai M9B advisory | baseline kecil, diujikan secara terpisah bila cocok dengan task | bukan M9C provider |
| Optional comparator | Qwen3 4B Instruct 2507 atau Qwen3.5 4B | kontrol lintas-keluarga *hanya jika* resource gate dan lisensi lulus | bukan kandidat wajib |

Nama adalah **candidate labels**, bukan klaim model telah dipasang atau teruji. Saat implementasi, pin model repository/revision, GGUF filename, quantization, SHA256, license, tokenizer/chat template, inference binary SHA, dan context setting; jangan gunakan tag \`latest\`. Cek kompatibilitas model serta ukuran aktual sebelum download. Semua model menggunakan source packet/prompt dan parameter yang sama, tidak saling membaca output. Set temperature rendah/deterministik jika supported, seed tetap bila tersedia, concurrency 1; catat ketidakdeterministikan.

## 4. Dataset dua jalur: weekly primer dan event diagnostik

**A. WEEKLY_PREWEEK (PRIMARY)**: posisi waktu Minggu sebelum minggu target dimulai. Ambil snapshot sumber dengan cutoff yang identik untuk seluruh model; evaluasi arah/range setiap event HIGH minggu depan sekaligus BTC BASE/BULL/BEAR dan daily path. Ini yang paling dekat dengan SOP M9. Jika preweek snapshot tidak tersedia, **jangan** gantikan dengan snapshot malam sebelum masing-masing event lalu tetap mengklaim weekly result.

**B. EVENT_PRET0 (DIAGNOSTIC ONLY)**: cutoff tepat sebelum T0 (misalnya T0−60 menit, configurable, ditetapkan sebelum pengujian); uji event individual untuk memisahkan kualitas model dari kekurangan kalender mingguan. Tidak dihitung sebagai keberhasilan preweek/M1.

Keluarga event yang dicari: CPI headline/core, PPI headline/core, Employment Situation (NFP, unemployment, AHE), FOMC rate/statement, ADP, ISM, initial claims, JOLTS, GDP/ECI sesuai ketersediaan. **Satuan, periode, definisi indikator, dan definisi surprise harus disimpan eksplisit.** Jangan menggabungkan point bps, %, MoM, YoY, K, M tanpa konversi verified.

Target perencanaan: inventaris awal 24 bulan atau lebih, **bukan janji sample valid**. Target untuk perbandingan awal ≥100 *scoreable event instances* dan ≥12 weekly cutoffs dengan sebaran keluarga, jika data PIT mencukupi. Jika tidak: laporkan denominator yang sebenarnya serta \`INSUFFICIENT_EVIDENCE\`, jangan membuat synthetic historical macro menjadi seolah data asli. Event satu rilis yang menghasilkan beberapa indikator perlu \`release_group_id\` agar tidak dihitung independen secara palsu.

### 4.1 Kelas bukti

- **GOLD_PIT:** asli diarsip/diterbitkan sebelum cutoff, dengan URL/publisher, captured/updated/valid-as-of, original bytes atau authoritative vintage, SHA256; boleh dipakai scoring.
- **SILVER_RECONSTRUCTED:** rekonstruksi yang kelihatan masuk akal tetapi as-of/published value/survey PIT tidak dapat dibuktikan; **diagnostic-only, tidak masuk headline accuracy**.
- **EXCLUDE_LEAKAGE:** ada nilai post-cutoff, revisi yang tidak berlaku saat cutoff, reaksi market masa depan, consensus diubah sesudah T0, atau sumber identitas tidak cocok; reject.
- **WAIT_SOURCE:** bukti fundamental tidak cukup; keluaran uji harus fail closed tanpa menghasilkan forecast lengkap.

Usulan sumber pada tahap implementasi (belum diambil dalam rencana): arsip rilis BLS/BEA/DoL/Fed/Census, FRED/ALFRED *vintage* sesuai tanggal untuk seri yang dapat direvisi, original pre-T0 consensus source dengan \`as_of\`, historical Binance BTC closed klines sampai cutoff, snapshot yield/DXY/ETF/liquidity yang dapat dibuktikan PIT. **Current revised history bukan PIT**. Arsip post-hoc dan layar kalender sekarang tidak membuktikan apa yang dilihat pelaku pasar pada waktu lama.

### 4.2 Identitas dan berkas penelitian (proposal, belum dibuat)

Contoh hirarki dataset terpisah di storage penelitian terisolasi (bukan canonical macro-state):
~~~text
research/macro_local_llm_pit/
  manifest.json
  cases/{case_id}/input_asof.json
  cases/{case_id}/precutoff_evidence_manifest.json
  cases/{case_id}/raw_sha256_manifest.json
  gold/official_actual_post_t0.json   # terpisah; inaccessible ke model executor
  runs/{model_digest}/{case_id}/forecast.json
  runs/{model_digest}/{case_id}/receipt.json
  reports/comparison.json
  reports/comparison.md
~~~

Contoh kontrak \`case\`: \`case_id, week_id, lane, event_id, release_group_id, T0_utc, cutoff_utc, cutoff_wib, source_packet_sha256, source_manifest_sha256, source_class, previous_original, previous_revised, previous_basis_frozen, previous_period, consensus_value, consensus_source, consensus_as_of_utc, historical_series_vintage, market_bar_close_max_utc, btc_reference_price, btc_reference_timestamp, unit, event_importance\`. Metrik official gold hidup di store lain dan *tidak pernah* masuk prompt/inference container.

## 5. Pencegahan future leak dan model memorization

1. **Python PIT builder** hanya melewatkan records dengan \`published_at <= cutoff_utc\` **dan** \`captured/as-of <= cutoff\` yang didukung bukti. Recorded time tidak dapat diganti dengan timestamp baru yang dikarang. Untuk candle gunakan \`close_time <= cutoff\`; jangan gunakan candle yang masih berjalan ketika target memakai closed bar.
2. Model **tidak dapat** mengakses external web/browser, true official actual pasca-cutoff, future klines, post-release reviews, ringkasan GPT, label hasil, atau publikasi M1 setelah T0. Input strictly typed verified evidence, bukan raw untrusted HTML. Prompt anti-injection plus Python source allowlist; Python/validator, bukan model, menentukan provenance.
3. **Prediction locked before reveal:** tulis forecast JSON, model digest, prompt hash, source hashes, generated_at (waktu pelaksanaan replay nyata), historical simulated_cutoff, run ID, parameter, stdout/error, output SHA; baru setelah berhasil ditulis scorer membaca \`gold\`. Jangan menyebut generated_at replay sebagai forecast real-time sebelum T0.
4. \`actual_first_release\` yang tersedia tepat setelah T0 dibedakan dari \`actual_revised_later\`. Score utama memakai first-release official value. Previous untuk arah adalah basis original/revised yang **tersedia sebelum cutoff** dan dikunci.
5. **Model memorization contamination:** menyembunyikan nama dan tanggal event tidak menjamin lupa sejarah. Lakukan unmasked PIT test serta masked-identity sensitivity test di subset yang tidak merusak unit/seasonality, recognition/adversarial prompts, repeated sampling, dan tandai \`PRETRAINING_CONTAMINATION_RISK\` untuk hasil historis. **Tidak ada klaim truly blind** dari historical replay. Confirmatory test harus pada event baru sesudah benchmark, dengan input/output frozen sebelum rilis.
6. Prevent target leakage via features: jangan gunakan \"revised history\" series final, headline berita T0+1m, return 24h setelah event, volume sesudah T0, atau source list yang memuat actual. Validator harus punya negative fixtures yang sengaja menyisipkan semua ini.
7. Test split chronological: development/tuning lebih awal → validation pertengahan → **holdout waktu terakhir**, di-lock sebelum eksperimen. Model/prompt selection tidak boleh melihat holdout gold. Jika tuning menggunakan holdout, invalidate lalu buat holdout baru; share release-group identity tidak boleh bocor antar split.

## 6. Format output dan evaluasi yang sesuai SOP

Output \`forecast\` **tidak** bebas narasi. Untuk tiap event HIGH:
- \`expected_direction = UP|DOWN|FLAT\` vs previous frozen yang sama; jika evidence tidak cukup, \`ARAH_BELUM_TERKONFIRMASI\` sebagai **blocker**, bukan \`FLAT\` palsu.
- \`predicted_actual_range = [low, high]\`, numeric \`point\`, \`unit\`, \`confidence\`, \`method\`, \`evidence_ids[]\`, \`source_cutoff_utc\`, \`forecast_created_at_utc\` (waktu replay sesungguhnya, jangan backdate), dan predicted surprise vs verified PIT consensus.
- \`btc_path.base_direction = UP|DOWN|SIDEWAYS\`; \`base/bull/bear\` conditional scenario paths, trigger, weekly/daily checkpoints, close-retest confirmation, invalidation, market conditions, targets nominal **serta % terhadap entry/reference**, \`btc_reference_price\`, \`btc_reference_at\`.
- \`decision_authority=NONE\`, \`publish_status=NOT_PUBLISHED\`, \`replay_only=true\`. No BUY/READY or trading guidance as authority.

Gunakan *existing M9C format* bila memungkinkan; perbedaan \`simulation cutoff\` vs \`real generation time\` **jangan diloloskan ke M9C production validator** dengan timestamp palsu. Scorer eksperimen boleh meniru semantic gate secara isolasi tetapi harus membedakan \`SCHEMA_VALID_REPLAY\` dari \`M9C_PRODUCTION_VALID\`. Provider baru tetap **UNAPPROVED** sampai change-control eksplisit. M9B \`WAIT_SOURCE\` atau \`FAIL_CLOSED\` tidak boleh dilewati untuk skor headline valid.

**Score terpisah, jangan campur denominator:**

| Group | Evaluasi | Satuan/catatan |
|---|---|---|
| Coverage | eligible / blocked / generated / scoreable per family & week | exact N dan missing reasons |
| DIRECTION | UP/DOWN/FLAT actual-vs-previous dibanding frozen prediksi | accuracy, confusion matrix; flat tolerance fixed ex ante |
| POINT | point forecast vs official first-release actual | MAE, median absolute error, per-unit/per-family |
| RANGE | actual di dalam low–high | coverage **bersama** width dan interval score; range sangat lebar bukan otomatis bagus |
| SURPRISE | actual vs PIT consensus & predicted surprise | accuracy dan magnitude error, hanya jika survey PIT verified |
| BTC BASE | closed return sign, directional accuracy, MFE/MAE, timing | predeclare 1H/4H/24H after T0 dan weekly close; SIDEWAYS noise threshold fixed ex ante |
| BTC SCENARIO | conditional triggers & invalidation | score only if trigger happened; jangan memilih winning path post-hoc |
| QUALITY | schema, hashes, fabricated refs/actual, time leakage | count 0 fabricated fact ideal hard gate |
| OPERATIONS | wall time, cold/warm latency, tokens/s, peak RSS, CPU | model by model, no parallel load; VPS impact separately |

Baseline pembanding: \`previous/no_change\`, \`verified_PIT_consensus\`, simple causal trend/seasonal (jika cukup data), dan *optional* external independent operator forecast **hanya jika** as-of tersedia. Tidak membandingkan MAE CPI (%) dengan NFP (K) secara rata-rata mentah; tampilkan per-family dan normalisasi valid. Hitung uncertainty / confidence interval dan jangan menyebut pemenang absolut dari N kecil. Laporkan selection bias untuk event yang excluded.

## 7. Tahapan implementasi **nanti**, setelah akses VPS ada

| Fase | Keluaran nyata | Gate |
|---|---|---|
| P0 — Git + permission preflight | latest main/SOP/AGENTS/CHANGE_CONTROL; existing provider & freeze; review hardware/licensing/current headroom via SentinelX | no write, owner scope valid |
| P1 — Frozen dataset audit | index historical source, first-release actual archive terpisah; event/weekly identity, PIT evidence hashes, exclusions | GOLD subset cukup, tidak ada T0+ |
| P2 — Replay harness offline | isolated dataset loader, typed prompt, model adapter noncanonical, immutable forecast receipts, independent scorer | adversarial leak fixtures + schema tests PASS |
| P3 — Model single-shot benchmark | Phi-4 Mini, Ministral 3 3B, Gemma 4 E2B; controls jika layak; exact model/binary digests | no OOM / resource guard PASS |
| P4 — Historical walk-forward | same frozen inputs + model settings; weekly primary, event diagnostic; output JSON freeze then gold scoring | no leakage, reported N correct |
| P5 — Audit and model selection | per-event family metrics, baseline comparison, confidence intervals, report winners/weakness | quality + performance gates, not cosmetic winner |
| P6 — Forward shadow | forecast pada event masa depan sebelum T0, actual setelah rilis; minimal 4 weekly cycles **sebagai usulan**, tambah jika sample belum cukup | accuracy survives genuine blind prospective |
| P7 — Separate production proposal | only if robust; explicit owner change-control for existing M9C provider, release strategy, rollback | not authorized by this planning PR |

**P0/P1 boleh STOP jika permissions/data/capacity belum memenuhi syarat.** Jangan membuat timer/daemon baru, provider alias palsu, atau source completion paksa. Jika feature freeze tidak memberi cakupan, minta scoped exception dalam change control lebih dahulu — pengecualian Qwen2B di M9B **tidak otomatis berlaku** untuk M9C atau model baru.

## 8. Batas kapasitas VPS dan aturan keamanan (draft, harus diverifikasi ulang)

Dari evidence Git 8 Nov: 6 vCPU, RAM ~11.7 GiB, tanpa GPU terverifikasi, swap 0, ada histori Web memory warning. **Bukan asumsi kapasitas real-time.** Saat sudah ada izin SentinelX, ukur bersamaan cycle BS/Web/PAPER; gunakan one-shot CPU-only 1 model pada satu waktu, <=2 vCPU, bounded context misalnya 2048 tokens untuk pilot, timeout keras, cgroup/memory hard limit, pinned GGUF+inference binary, controlled nice, bounded logging, tmp cleanup, kill/cancel. Usulan konservatif: hanya start ketika \`MemAvailable >= 5.2 GiB\`, kill when \`MemAvailable < 3.5 GiB\`, pertahankan minimum 3 GiB pasca-load, **tunduk pada actual host measurements**. Jangan menjalankan model 4B/lebih berat bersamaan dengan Qwen2B. \`max RSS\` tidak sama dengan GGUF disk size. Jika memory guard/cgroup tidak terbukti, STOP dan sarankan host terpisah.

Guardrail operasional: tidak ada dampak terhadap M21 READY, M22 PAPER, M23 Telegram, M24 BE, M37 Web, LIVE; Macro tetap \`authority=NONE\`; preview/source-only tidak menaikkan \`survey_consensus_verified\`. Uji hanya pada isolated research state, jangan menulis runtime macro. Tidak ada penggunaan key rahasia atau token di Git artifacts. Semua akses host pada tahap berikutnya **SentinelX** saja.

## 9. Definisi kelulusan dan kegagalan

**Hard fail → NO_GO:**
- invented/future actual, consensus tanpa \`as_of\`, referensi source palsu, wrong event/period/unit, forged generated-at/cutoff, hash mismatch, atau kontaminasi gold;
- 1 pun write to canonical M1 pointer/README runtime trading state, order, READY, PAPER, BE, LIVE; out-of-scope module/service/timer;
- OOM/BS regression/Web instability, model concurrency uncontrolled, resource guards missing;
- failure to produce machine-verifiable exact forecast direction+range+BTC base/scenarios when packet is complete.

**Provisional promotion review (bukan otomatis):**
- 100% auditable provenance for **scored GOLD** cases; **zero critical leakage/hallucination** detected, explicit unknowns rather than fabrication; schema/format success target >=99% evaluated on eligible cases;
- point/range/direction/BTC performance per family **not worse than causal baselines overall**, preferably statistically/materially better on pre-registered primary metrics; tidak membuat satu threshold akurasi universal dari data yang belum ada;
- report exact N and confidence interval; enough GOLD weekly primary and independent releases. \`INSUFFICIENT_EVIDENCE\` jika sample di bawah target;
- resource and stability PASS under representative simultaneous production loads *without* making any trading changes;
- prospective forward shadow confirms directional and range consistency; no override to \`AUTO_PUBLISH_DISABLED\` without separate approved M9D/M1 change-control.

Kategori outcome: \`GO_SHADOW_ONLY\`, \`NEED_MORE_DATA\`, \`NO_GO_HALLUCINATION\`, \`NO_GO_RESOURCE\`, \`NO_GO_NO_EDGE\`. Tidak ada \`PRODUCTION_READY\` berdasarkan replay historis saja.

## 10. Checklist saat pekerjaan dilanjutkan

- [ ] Periksa lagi latest Git main/AGENTS/SOP dan kontrak provider; baca rencana ini.
- [ ] Dapatkan izin sesuai change-control sebelum VPS execution; akses VPS **SentinelX** saja.
- [ ] Rekam current runtime BS/PAPER/Web resource snapshot read-only dan source-vs-runtime SHA.
- [ ] Verifikasi model repo/revision/license/GGUF/digest serta CPU-only inference compatibility.
- [ ] Kumpulkan raw PIT evidence dan actual first-release ke lokasi terpisah; audit timestamp/SHA.
- [ ] Kunci split chronological, baseline, prompts, metric thresholds, outcome denominator sebelum scoring.
- [ ] Implement isolated offline loader/scorer & anti-leak fixtures lewat Git PR terpisah; no canonical writes.
- [ ] Jalankan satu model per proses; catat real RSS/latency/cycle impact dan fail-closed.
- [ ] Score weekly primary dan event diagnostic terpisah; hasil terformat JSON+Markdown.
- [ ] Lakukan future-event shadow sebelum mempertimbangkan provider M9C.
- [ ] Minta review scope/provider/failover/rollback tersendiri; jangan langsung aktifkan weekly_auto/auto_publish.

## 11. Definition of done untuk **dokumen plan ini**

**DONE bila** dokumen tersimpan di Git dengan exact commit/PR, mereferensikan canonical SOP dan existing architecture, menyatakan batas no VPS/no runtime, mendefinisikan jalur GOLD_PIT vs SILVER, leak prevention, dataset, output, metrics, model benchmark, hardware gate, forward validation, rollback/governance serta fase implementasi. **Bukan** DONE untuk dataset, AI benchmarking, atau M9C integration.

**Sumber Git utama**:
- \`docs/operations/BS_QWEN_LOCAL_SHADOW_FEASIBILITY_20261108.md\`
- \`docs/SPOT_V4_WEEKLY_MACRO_M9B_CURRENT_HANDOFF_20261008.md\`
- \`docs/SPOT_V4_WEEKLY_MACRO_M9C_REASONING_BRIDGE_V1_20261004.md\`
- \`docs/plans/SPOT_V4_WEEKLY_MACRO_M9_FULL_AUTOMATION_V1_20261004.md\`
- \`docs/canonical/CHANGE_CONTROL.md\`, \`AGENTS.md\`
- Library \`SOP-Weekly-Macro-BTC-v1.4.md\`, \`SOP-ANALISIS-CRYPTO-v2.1.md\`, \`SOP-ENTRY-TIMING-RECHECK-v2.2-2026-10-09.md\`.
