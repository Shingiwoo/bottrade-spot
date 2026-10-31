# Performance R2 — Backend laporan harian WIB (31 Oktober 2026)

**Status sesi: `R2_CODE_MERGED / QA_PASS / DEPLOY_BLOCKED_CANONICAL_UPDATING / NO_RUNTIME_CHANGE`.** Jangan menganggap endpoint baru sudah dapat diakses produksi. Ini sesi R2 dari R1–R3; frontend kalender adalah R3 dan **belum dikerjakan**.

## Audit dan sumber kontrak

- Repo `Shingiwoo/bottrade-spot`, implementasi [PR #1828](https://github.com/Shingiwoo/bottrade-spot/pull/1828), exact merge SHA **`2f2176af4f99f9dc1de917c881831365fb67a3ef`**.
- Source dibaca: `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/canonical/DATA_CONTRACTS.md`, `docs/operations/PERFORMANCE_R1_UI_20261031.md`; existing `spot_v4_web/app.py` API `/api/v2/performance` + `/api/v2/performance/evidence`, `adapter.py` `project_signal`, `web_access.py`.
- Snapshot canon Signal Dev `_snapshot_cached().signal_history` dipakai apa adanya: post-activation M21/M22 PAPER, bukan account trading nyata atau A2 READY research. Produksi diaudit read-only: **297 sinyal PAPER** di `/var/lib/bottrade-spot-s8/paper/signals`; producer menyediakan `decision_at`, `fill_at`, `first_hit_at.TP1`, dan `invalid_at` (sebagian sinyal belum memiliki event tertentu). Tidak ada data historis sebelum aktivasi yang dibuat-buat.
- Existing `period=24/168/720` memakai `fill_at` sebagai cohort; R2 **tidak mengubah** endpoint/angka tersebut, melainkan menambahkan endpoint aktivitas berdasarkan timestamp kejadian yang dipisah.

## Kontrak API baru, merge di Git namun BELUM deployed

`GET /api/v2/performance/daily?date=YYYY-MM-DD&page=1&page_size=25`

- Private oleh prefix `/api/v2/performance` pada `web_access.private_path`. Query `date` wajib, format ISO tanggal valid harus tepat `YYYY-MM-DD`; tidak valid => HTTP 422. Kalender `Asia/Jakarta`, batas `[00:00:00 WIB, 00:00:00 WIB berikutnya)`, waktu UTC eksplisit. Max `page_size=100`, min10, pagination stabil.
- `SIGNAL_ISSUED`: `decision_at`; `PAPER_FILLED`: `fill_at`; `TP1_QUALIFIED`: **timestamp** `first_hit_at.TP1` **dan** producer `execution_tp1_hit is True`; `TP1_OBSERVED_UNQUALIFIED`: timestamp TP1 ada, tetapi belum memenuhi kualifikasi execution; `INVALIDATED`: `invalid_at` semua invalidasi, bukan asumsi pre-TP1.
- `summary` berisi jumlah masing-masing event tanggal itu, `event_count`, jumlah sinyal unik dengan aktivitas, pembagian FAST/MEDIUM/SWING/UNCLASSIFIED. **Satu sinyal bisa menyumbang banyak event pada tanggal berlainan.** KPI event tidak dibagi penyebut cohort filled atau diartikan win rate.
- `rows`: satu baris per event dengan timestamp UTC/WIB, `signal_id`, `public_signal_id`, symbol, lane, status lifecycle **CURRENT**, entry reference/fill, dan kualifikasi TP1 bila ada. Urutan waktu menurun; semua data berada di endpoint privat.
- `issued_cohort_current` memisahkan cohort yang **diterbitkan pada tanggal pilihan** dan **hasil terakhir saat snapshot terbaru**, termasuk filled/TP1/terminal, dengan `scope` eksplisit `NOT_END_OF_DAY`. Tidak ada rekonstruksi status akhir tanggal lampau dari status terkini.
- `data_quality` mengekspos source missing/invalid timestamp; TP1 qualified tanpa timestamp **tidak ditempatkan secara spekulatif pada tanggal tertentu**, dan raw observed TP1 tidak dipromosikan ke qualified. Tidak menghitung realized PnL/equity curve.
- `ui` mempertahankan status `FRESH/UPDATING` dari source; `decision_authority=NONE`, `execution_effect=NONE`, `market_fetch=False`, `automatic_promotion=False`. Source canonical hilang/incoherent => HTTP503 UNAVAILABLE, bukan statistik nol palsu.
- File runtime yang berubah terhadap R1 hanya `spot_v4_web/app.py` (blob `09f93a7fd688d3f31566b75042bc12b6671bfc20`) dan modul baru pure-standard-library `spot_v4_web/performance_daily.py` (blob `0b70e4d6de33563b8db275ff6b1de8aaf74c389d`). `web_access.py`, static HTML/JS/CSS, page R1, app.js root, M21 READY, M22 PAPER, BS producer, Telegram/BE/LIVE, Binance, dan existing API tidak berubah.

## QA terverifikasi

- Source exact branch `8dd84d46cda631c22fd88b68d6ae3a460a61995b`: **6/6 unit tests khusus R2 PASS** dan Python syntax PASS. Fixture mencakup batas WIB/UTC half-open, leap-date/format tak valid, setiap timestamp kejadian terpisah, valid/invalid TP1, missing data, source missing fail-closed, pagination dan old routes immutable. Tes `web_access` menambahkan path baru ke daftar private yang dijaga.
- **Pengujian endpoint asli** dari salinan Web release terisolasi (tidak memengaruhi produksi) menggunakan interpreter trusted: valid date returns correct events, invalid date => HTTP422 response, simulated source Unavailable => HTTP503, `web_private_path` true, route terdaftar tepat sekali; semuanya PASS.
- HTTP in-process `FastAPI.TestClient` tidak tersedia karena trusted Web venv tidak memiliki paket opsional `httpx2`. Tidak ada dependency diinstal dan tidak ada klaim live authorized 200 JSON telah diuji.
- Akses produksi `/performance` tetap login; prefix privat yang sama menolak GET `/api/v2/performance/daily` tanpa cookie (401), **bahkan sebelum route baru didaftarkan**. Verifikasi penuh setelah deploy tetap diperlukan.

## Deployment tertunda — bukti dan handoff

- Saat audit: `fresh-rotation-web.service` **active**, release tetap `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-r1-c3c1dd83-20261031`.
- Deploy guard: **dua GET `/health` berurutan `FRESH` wajib**. Script R2 preflight di VPS menjalankan **95 kali** dan seluruhnya `UPDATING`; proses berhenti dengan `PREFLIGHT_NOT_TWO_FRESH_NO_CUTOVER`. Pemeriksaan pendek tambahan **12 kali** tetap `UPDATING`. **Tidak ada stage release R2, cutover symlink, restart unit, ataupun perubahan runtime**.
- **Next deployment:** verifikasi source main/blob, release aktif R1, unit active, auth GET 401. Hanya saat dua FRESH berurutan, buat immutable release `web-performance-r2-2f2176af-20261031` dari R1, copy persis dua reviewed file, restart **hanya Web**, posthealth FRESH, HTTP 401 no-login untuk daily+old API+private JS, verify trusted Git module/HTML/CSS parity, root dashboard tetap utuh, M37 `omitted_without_reason_count=0`. Auto-rollback ke R1 bila post-verifikasi gagal. Baru buat receipt `PASS_PERFORMANCE_R2_DEPLOYED_VERIFIED` dan update dokumen.
- Bila health masih `UPDATING` akibat `CANONICAL_CYCLE_IN_PROGRESS`, **jangan bypass, restart BS/M21, mengubah timer, atau memaksa symlink**. Audit producer read-only dalam sesi terpisah jika berlangsung terus.
- R3 **BELUM**: HTML/JS kalender pemilih tanggal, KPI event per tanggal, daftar kejadian, pagination dan integrasi API; tidak otomatis dimulai selama R2.
