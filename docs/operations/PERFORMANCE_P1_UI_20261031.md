# Performance P1 UI/UX — 2026-10-31

**Status final sesi: CODE_MERGED / SOURCE_QA_PASS / DEPLOY_BLOCKED_HEALTH_UPDATING / NO_RUNTIME_CHANGE.** Jangan menganggap P1 sudah tayang. Ini adalah sesi pertama dari master plan Performance P1–P4 dan hanya menyentuh label/penyajian ringkasan serta filter, tanpa perubahan data, API, kalkulasi, atau aturan trading.

## Sumber dan kontrak

- Repo: `Shingiwoo/bottrade-spot`. PR implementasi [#1817](https://github.com/Shingiwoo/bottrade-spot/pull/1817), merge SHA **`bf87c70a534463341b575be38ff9912cde6a1f44`**.
- Arsitektur terbaru: `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/canonical/DATA_CONTRACTS.md`. M21 sole canonical READY, M22 PAPER only, M37 Web read-only, BE disconnected, LIVE off. Performance adalah laporan Signal Dev dan cohort riset yang terpisah, bukan hasil transaksi akun riil.
- Web aktif saat audit: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-primary4-readable-9933475e-20261031`, `fresh-rotation-web.service`, domain `bot.frixcore.com`.
- `/performance` **privat**. GET tanpa sesi login menampilkan `Akses Privat`. Source-audit dan tes terfokus BUKAN screenshot visual dashboard yang terautentikasi; jangan bypass authentication.

## Satu patch P1 (kode sudah merge; belum terpasang)

- `spot_v4_web/static/performance.html`: judul `Kinerja Sinyal`, filter `Periode / Status / Gaya Trading`, gaya `Scalping (FAST) / Day Trading (MEDIUM) / Swing Trading (SWING)`, label KPI ringkas berbahasa Indonesia, penjelasan TP1 bukan realized win rate dan `Laba/rugi terealisasi — Belum tersedia`. TP3–TP10 tetap tersedia dalam opsi lanjutan.
- Nilai asli semua pilihan `period`, `status`, `lane` dan ID `total / filled / active / terminal / tp1` tetap sama; keenam kartu dipertahankan, tidak ada simulasi nilai profit baru.
- Perbedaan cakupan filter dibuat eksplisit: *ringkasan + riwayat* memakai Periode/Status/Gaya; *evidence strategi* memakai Periode saja; *registry kesiapan bukti* sumber terpisah.
- `spot_v4_web/static/performance.js`: presentasi status sumber menjadi `Data terbaru (FRESH)` / `Sedang diperbarui (UPDATING)` / dst; label `Halaman` dan empty-state bahasa Indonesia. Tidak mengubah fetch endpoint `/api/v2/performance`, `/api/v2/performance/evidence`, `/api/v2/research/evidence`, TP1 calculations, refresh scheduling, navigation, or decision authority.
- `spot_v4_web/static/app.css`: aturan khusus hanya `.performance-page`, KPI 3 kolom desktop/2 mobile, filter 3 kolom desktop/2 tablet/1 HP kecil, teks KPI/filter lebih terbaca. Layout root (enam kartu konteks, Macro BTC kiri, Market Movers kanan) tidak diubah.
- Cache pins pada `performance.html`: `performance-p1-id-20261031-r1` untuk JS/CSS.
- Tes lama yang mengunci pin cache immutable diperbarui, plus regression P1 yang memeriksa nilai filter/ID/rumus API tetap sama.

## Bukti QA

- Di VPS, exact Git source branch `f4062c57150bfe260489f63af4d3eea9608bb7ed` diisolasi dan diuji: **18/18 focused tests PASS** dari foundation, evidence, refresh, observability dan regression P1; `node --check` untuk `performance.js` PASS.
- Blobs hasil merge: `performance.html=2bc443700b634f4eb9ad59647272e99004b6318e`, `performance.js=41cda7113df2b14e83602e3eebd4962a59282e09`, `app.css=f0d2b4e9282af714f075ec1833e5d7a340c4fcdf`. Tiga file runtime ini saja yang berubah dari active Web. `app.js` dan `web_access.py` tidak berubah.
- Tidak ada GUI screenshot langsung browser login, perangkat mobile, atau verifikasi ukuran visual nyata pada sesi ini.

## Pengaman deployment dan alasan penundaan

- Root preflight SHA dan kesetaraan source PASS. GET `/performance` tanpa sesi tetap `Akses Privat` (PASS).
- Deployment mensyaratkan **dua GET `/health` berturut-turut `FRESH`** sebelum stage/cutover. Hasil: 14/14 pemeriksaan pertama `UPDATING`; 8/8 pemeriksaan berikutnya `UPDATING` dengan `ui.update_reason=CANONICAL_CYCLE_IN_PROGRESS:M10,M14,M18,M19,M21`; tambahan 8/8 `UPDATING`. `ok=true` sendiri tidak memenuhi syarat dua `FRESH`.
- **TIDAK ADA** staging release baru, symlink cutover, restart unit, atau perubahan runtime. Release lama `web-primary4-readable-9933475e-20261031` tetap aktif. **Tidak ada receipt PASS**.
- Audit diagnosis M10/M14/M18/M19/M21 harus read-only terlebih dahulu dan terpisah dari patch UI. Jangan memaksa update/restart producer untuk mengakali health gate.

## Handoff sesi berikutnya

1. Periksa Git main SHA dan tiga reviewed blobs, aktif Web release, akses privat, dan nilai M37 omission guard.
2. Jalankan preflight dua `/health=FRESH` berturut-turut; jika belum lulus, berhenti tanpa deploy.
3. Bila lulus, buat immutable Web release `web-performance-p1-bf87c70a-20261031` dari release aktif, ganti tepat tiga file reviewed, rollback ke release aktif sebelumnya, restart hanya `fresh-rotation-web.service`.
4. Postverify: `/health=FRESH`, akses privat tidak bocor, HTTP-served JS/CSS byte parity, `app.js`/auth tidak berubah, root dashboard tetap utuh, M37 omission guard 0; baru buat receipt `PASS_PERFORMANCE_P1_DEPLOYED_VERIFIED` dan pembaruan dokumen status.
5. P2 grafik, P3 riwayat/mobile, dan P4 visual QA belum dimulai; tidak otomatis dikerjakan dalam sesi ini.
