# BOTTRADE-SPOT AI Agent Instructions

## PRINSIP UTAMA OWNER — SATU PERBAIKAN TUNTAS DI PRODUKSI (24 Oktober 2026)

**WAJIB bagi Codex, semua AI/agen, operator, dan pengerjaan VPS; prioritas tertinggi bersama larangan absolut fitur/sistem baru.**

**SATU MASALAH, SATU PENYELESAIAN TUNTAS:** Audit → Repair → Test → Deploy → Verify. Tidak boleh memulai masalah atau audit berikutnya sebelum satu masalah yang sedang dikerjakan terverifikasi di produksi. Aturan keras:
1. **AUDIT:** identifikasi satu gejala konkret dan akar masalah melalui API/UI/log/source/service existing; tentukan acceptance yang dapat diperiksa.
2. **REPAIR:** modifikasi minimal pada komponen existing. DILARANG menambah atau menawarkan fitur, sistem, modul, feeder, service, timer, pipeline atau jalur baru, bahkan dengan persetujuan jika keluar dari sistem yang ada. Tidak memperluas pekerjaan.
3. **TEST:** uji positif dan negatif/regresi minimal yang relevan dengan perbaikan tersebut. Jangan mengulang ratusan tes yang tidak terkait.
4. **DEPLOY:** segera deploy setelah acceptance perbaikan terpenuhi, lewat release/rollback existing. Jangan menunggu roadmap lain. PR merged dan test PASS bukan deploy.
5. **VERIFY:** cocokkan hasil aktual di VPS produksi melalui UI/API/service/data/log terhadap gejala awal. Jika gagal, perbaiki masalah yang sama atau rollback. Jangan mengklaim PASS atas staging atau test lokal.
6. **GIT DOCS:** setelah VPS VERIFY PASS, perbarui dokumentasi Git existing dengan akar masalah, patch, tes, versi/deploy, bukti verifikasi VPS dan rollback. Untuk perubahan policy/dokumentasi murni, deploy berarti perubahan sudah merged ke Git authoritative yang digunakan Codex/operator dan diverifikasi pada checkout nyata di VPS; tidak perlu restart service aplikasi.

**DEFINISI SELESAI (semuanya wajib):** REPAIR PASS → TEST PASS → DEPLOY PASS → VPS VERIFY PASS → GIT DOCS UPDATED. Jika satu tahap belum lulus, hasil wajib BLOCKED / BELUM SELESAI, bukan PASS.

**BATAS SESI:** maksimal 20–30 menit per sesi. Bila belum selesai, laporkan akar blocker aktual, tahap terakhir yang lulus, dan status rollback/aman; jangan mengaku pekerjaan selesai atau menjanjikan proses latar belakang.

**TUJUAN TUNGGAL:** perbaiki data/info pasar dan scanner/strategi yang sudah ada sampai informasi fresh dan sinyal READY SIAP TRADE valid sesuai SOP/konfirmasi BTC–USDT.D/R:R/anti-chase/risk guard existing. Jangan memalsukan READY atau membuka LIVE tanpa gate yang berlaku.

**JANGAN MEMPERSULIT:** hindari rencana paralel, penambahan audit, persyaratan, approval baru, pekerjaan baru, sistem cadangan, atau pekerjaan di luar masalah yang sedang diperbaiki. Pilih solusi sederhana pada kode/konfigurasi existing.

---


## INSTRUKSI OWNER — HARD FREEZE, PERBAIKAN EXISTING SAJA (24 Oktober 2026)

**WAJIB / TIDAK ADA PENGECUALIAN BERDASARKAN PERSETUJUAN / BERLAKU UNTUK SEMUA AI, CODEX, AGEN, PR, DAN PEKERJAAN VPS.**

**DILARANG KERAS** membuat, menawarkan, merancang untuk implementasi, mengaktifkan, atau menyisipkan sistem baru, fitur baru, modul fungsional baru, service/systemd unit baru, scheduler/timer/cron baru, bot baru, feeder/collector baru, pipeline/jalur data baru atau paralel, gateway/proxy baru, database baru, dashboard/radar baru, strategi/signal engine baru, ataupun workaround berupa komponen tambahan. Larangan berlaku sekalipun dikemas sebagai "fix", "MVP", "cadangan", "observasi saja", "sementara", "lebih aman", "refactor", atau "integrasi".

**MESKI ADA PERSETUJUAN SEKALIPUN**, jika perubahan tersebut keluar dari **sistem dan modul yang SUDAH ADA saat perintah 24 Oktober 2026**, pekerjaan harus **DITOLAK / NO-GO**. Persetujuan, permintaan baru, atau proposal dari AI **tidak menjadi pengecualian**. Jangan menawarkan pilihan untuk membuat fitur baru. Jangan mengubah lingkup dengan mengganti nama komponen; bukti keberadaan aktual wajib didasarkan pada source dan runtime yang sudah ada, bukan mock/staging/rencana.

**SATU-SATUNYA FOKUS YANG DIPERBOLEHKAN:** memperbaiki bug, mengembalikan fungsi yang pernah berjalan, mengoptimalkan, memperbaiki kualitas data, menghubungkan kembali antarmuka yang **sudah ada**, menertibkan sumber otoritatif existing, menyederhanakan/mengonsolidasikan/menonaktifkan duplikasi yang terbukti, serta menguji dan memulihkan operasi modul yang sudah ada. Lakukan perubahan minimal **di tempat** (in-place) dengan sumber, owner, kode, service, penyimpanan dan jadwal yang sudah ada; jangan menambah lifecycle owner, command/service, atau ketergantungan baru. Dokumentasi dan tes pada file/struktur yang sudah ada diperbolehkan untuk menjaga aturan ini, bukan untuk menyelundupkan fitur.

**HASIL WAJIB DITUJU:** seluruh informasi pasar yang sudah menjadi fungsi sistem terbaca akurat, tersedia sesuai jadwal, bersumber jelas dan fresh; scanner/strategi/plan **yang sudah ada** menghasilkan kandidat dan sinyal **READY SIAP TRADE** *hanya jika* seluruh validasi serta pengaman entry, BTC/USDT.D, risk/reward dan anti-chase existing lulus. **DILARANG memalsukan READY**, melemahkan kontrol risiko, atau membuka LIVE/trade otomatis tanpa gate yang berlaku. Jika belum valid, tampilkan blocker aktual dan perbaiki komponen existing yang menyebabkan blocker.

**ALUR KERJA WAJIB:** (1) periksa gejala real dari UI/API/log/DB/timer existing; (2) temukan penyebab sampai ke akar; (3) pilih modifikasi paling kecil di komponen existing; (4) uji negatif dan regresi; (5) rilis dengan backup/rollback dan verifikasi hasil pada runtime sebenarnya; (6) laporkan apa yang sudah pulih, apa yang masih gagal, dan dampaknya pada READY. Jangan menumpuk rencana, audit, PR atau lapisan keamanan baru yang tidak menyelesaikan kegagalan aktual.

**AUTOMATIC NO-GO / TOLAK:** setiap perubahan yang menambah komponen/fungsi/jalur baru di luar inventory 24 Oktober 2026; setiap "perbaikan" yang menambah service, timer, feeder, gateway, framework, alur approval atau feature flag baru; setiap solusi yang meminta pembangunan subsistem pengganti alih-alih memperbaiki yang existing. Jika perbaikan murni pada komponen lama belum mungkin, jawab **BLOCKED: <akar masalah>**, nyatakan kebutuhan pada komponen lama, dan jangan membangun pengganti.

**PRESEDENSI:** Instruksi owner ini memperketat arsitektur freeze 2026-10-09 dan menggantikan klausul/perilaku terdahulu yang memperbolehkan fitur baru melalui izin operator atau penambahan internal module pada komponen existing. Approval/deployment gate keamanan yang sah tetap berlaku untuk *perbaikan existing*; approval bukan celah untuk memperluas produk.

---

Read README.md, docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md, docs/canonical/SECTOR_REGISTRY.md, docs/canonical/CHANGE_CONTROL.md, and docs/canonical/EVIDENCE_DEPTH_AND_CAUSAL_REPLAY_RULES_V1_20261011.md.

Inside the already approved project goal, proactively seek deeper relevant NON-SECRET read-only Git, VPS, source history, public market data and existing causal replay. Do not stop at a shallow audit or LUMIA-only generalization when multi-coin proof is needed. Distinguish T0-known evidence, later outcomes and synthetic fixtures.

NEVER read API keys, .env/EnvironmentFile contents, private keys, passwords, auth tokens or sensitive Telegram routing and process environment values. For necessary sudo/root non-secret checks, provide an exact safe operator command. Do not run root on untrusted mutable files. Production changes require existing specific approval and real rollback gates.

No unrelated audit paralysis, new service/scheduler/strategy/decision owner, paid CI, unapproved stage carryover or READY/PAPER/BE/LIVE mutation. Implementation sessions max 20 minutes. Update Git docs for changes.

## Chat-independent technical execution

`SELF_SERVICE_RELEASE_OWNER_CHAT_INDEPENDENCE_20261011`: Chat A/B/C are organizational labels, **not mutual approval gates**. A task-owning agent may check non-secret Git/VPS/history, run appropriate isolated tests and prepare/execute the smallest *explicitly operator-authorized* deployment once existing real release gates PASS. Do not require a signoff from another chat merely by name. Genuine S7/S8 source-integrity, affected-writer backup/restore, rollback and PAPER/LIVE safety gates still apply. Root required? Give the user exact safe operator command, no secret reads. Avoid repeated audits and unrelated services.

## Fast deployment path R0/R1/R2 — required

[Fast Deployment Runbook](docs/operations/SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_20261012.md) (`SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_V1_20261012`): classify real changed files plus transitive writers; R0 isolated (not deployed), R1 independent read-only observation, R2 shared root BS/Stage/PAPER. Reuse exact-SHA evidence and one 20-minute release transaction, not repetitive scans/PRs. No Chat B/C mutual signoff; actual source/rollback/S7/S8/PAPER/LIVE/operator gates remain. No secret access or paid Actions.


## Mandatory deployment policy — PAPER vs PROD LIVE

[Permanent Deployment Policy](docs/canonical/DEPLOYMENT_POLICY_PAPER_EPOCH_AND_LIVE_V1_20261012.md) (`SPOT_V4_PAPER_EPOCH_LIVE_DEPLOY_POLICY_V1_20261012`). Use PAPER_NEW_EPOCH only after current active PAPER positions=0 and signals=0, preserving immutable legacy archives and Telegram dedup/public IDs, with no old signal replay. LIVE must preserve exchange positions/orders and reconciled OMS/BE state, exact reviewed SHA/tag and rollback; no reset. Classify actual shared root imports before cutover; no unrelated audit chain. Root command goes to operator; never access secrets.

