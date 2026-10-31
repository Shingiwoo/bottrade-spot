# Performance R1 — Hierarki halaman dan Analisis Lanjutan (31 Oktober 2026)

**FINAL_STATUS: `PASS_PERFORMANCE_R1_DEPLOYED_VERIFIED`.** R1 dari tiga sesi tambahan R1–R3. Implementasi [PR #1826](https://github.com/Shingiwoo/bottrade-spot/pull/1826) telah di-merge pada Git SHA `c3c1dd83125550664641398a482349b59c1c8105` dan dilepas sebagai **Web-only immutable release** yang diverifikasi di VPS.

## Mengapa perlu R1

Screenshot dashboard Performance yang disuplai pengguna menunjukkan P1–P4 sebelumnya masih memiliki terlalu banyak panel teknis terbuka (Lane evidence, BTC/USDT.D regimes, A2 MFE/MAE, Evidence Readiness) sebelum riwayat sinyal. Teks dan kartu KPI sangat padat dan grafik hasil berada di dalam blok tabel evidence. R1 mengubah **hierarki dan keterbacaan**, tidak mengubah sumber data atau perdagangan.

## Susunan dan kontrak sesudah R1

Urutan aktual dalam `spot_v4_web/static/performance.html`:

1. Filter **Periode / Status / Gaya Trading** dan enam kartu KPI existing.
2. **Perbandingan hasil per gaya trading** sekarang panel primer tersendiri, tetap menggunakan `signal_dev.lane_metrics`, `decisive_tp1_rate_pct` serta label bahwa hasil decisive TP1 bukan win rate ataupun PnL real.
3. **Riwayat Sinyal** dipindahkan tepat setelah grafik, diikuti **Detail rencana**. Tabel 14 kolom desktop, mobile cards `#performanceMobileHistory`, pagination, terjemahan harga rencana vs entry PAPER filled, status pilihan dan auto-refresh tetap dipertahankan.
4. **Analisis Lanjutan**: empat komponen `<details><summary>` HTML native dan independen, **tertutup secara default**: Hasil per Gaya — Data Rinci, Kondisi BTC dan USDT.D, Riset Potensi Pergerakan (MFE/MAE), Kesiapan Bukti Analisis. Tabel dan evidence registry tidak dibuang; semua ID tetap, render JS tetap berlangsung melalui data backend yang sama.

Rules CSS baru di `app.css` dibatasi secara eksplisit ke `.performance-page`, mengangkat ukuran informasi penting serta grafik utama, menambah focus-visible pada ringkasan `<summary>` dan menjaga responsive breakpoint 720px. **Tidak ada JS baru:** `spot_v4_web/static/performance.js` tetap **byte-identical** dengan release P4, begitu juga `app.js` root, `web_access.py`, semua endpoint, kalkulasi, harga/return, TP1, producer dan algoritme seleksi. Hanya CSS pin naik ke `performance-r1-hierarchy-20261031-r1`; JS cache pin tetap `performance-p4-focus-20261031-r1` karena file tidak berubah.

**Kontrak safety:** API dan consumer Performance hanya read-only; M21 READY, M22 PAPER, M37 producer, Telegram, BE/LIVE, Binance dan kalkulasi profit tidak dimodifikasi. Tidak ada perubahan pada 6 kartu root dashboard utama maupun posisi Macro BTC kiri / Market Movers kanan. Perbedaan denominator `TP1 / entry filled` (KPI P1) dan `TP1 / decisive` (evidence grafik P2) dipertahankan dan keterangannya tetap ada.

## QA source dan bukti deployment

- Source QA branch exact SHA `3bff289037266bd5495fdc4d093f01477af4b4b6`: **29/29 targeted PASS**, termasuk P1–P4 sebelumnya dan dua tes R1 (urutan seluruh ID, jumlah panel exactly four, native `summary` direct-child, default closed, data/tables preserved, tidak ada field tanggal baru). `node --check` PASS. Ini *bukan* klaim seluruh suite historis.
- Dua file runtime berubah relatif ke release P4:
  - `spot_v4_web/static/performance.html` Git blob `eb2fc669b3fbe5ba73b9cad7440fa10a6c3c6161`;
  - `spot_v4_web/static/app.css` Git blob `a625763ccb979c93b8c080649349a4fae0026b36`.
- Aset tidak berubah: `performance.js` Git blob `4765d54337b4bda43fe1cc6941adc10ebdcff512`; `app.js` `080010b54f200719e186438926689d6acaf1e18d`; `web_access.py` `76c0ce5201b54a6781c69c110c926ec0f0945fc6`.
- Pre-cutover `/health` dua `FRESH` berturut-turut; immutable stage hanya mengganti dua reviewed file; restart hanya `fresh-rotation-web.service`. Post-cutover `/health=FRESH`, unit active.
- Tanpa login `/performance` tetap `Akses Privat`; private performance JS/API tetap HTTP 401; trusted HTML asset cocok byte dengan Git, publik `/static/app.css` cocok byte dengan release; root Dashboard masih memuat menu dan panduan Primary-4. `/api/v3/live-root` `primary4_active=true`, `omitted_without_reason_count=0`, selected_count=4 saat pengujian.
- Release aktif: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-r1-c3c1dd83-20261031`.
- Rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-p4-d7a66d1f-20261031`.
- Receipt VPS: `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-performance-r1-c3c1dd83-20261031-receipt.json` berstatus `PASS_PERFORMANCE_R1_DEPLOYED_VERIFIED`; `focused_tests=29_PASS`, `public_css_http_parity=PASS`, `M37_omission_guard=0`, `trading_mutation=NO`.

## Batas audit dan kelanjutan sesi

- **Authenticated desktop/mobile screenshots masih NOT_VERIFIED.** Web privat, tidak ada sesi browser login yang disediakan untuk audit langsung. Source/DOM checks bukan bukti pengalaman klik/tampilan produksi maupun kepatuhan WCAG penuh. Verifikasi visual dengan sesi browser sah dibutuhkan untuk penerimaan tampilan secara penuh.
- **R2 BELUM:** backend laporan harian berdasarkan tanggal WIB yang dipilih perlu memisahkan `decision_at` (sinyal terbit), `fill_at` (entry PAPER terisi), dan `first_hit_at.TP1` (kejadian TP1) tanpa mencampurkan kohort/angka real PnL. API existing `period=24/168/720` berjangkar `fill_at`; jangan menganggap itu jumlah sinyal yang diterbitkan pada tanggal itu.
- **R3 BELUM:** frontend kalender pilih tanggal, KPI & aktivitas riil per tanggal, filter tanggal/zone Asia-Jakarta, daftar sinyal serta integrasi backend R2 dan regresi. Tidak ada `input[type=date]` baru pada R1.
- Sesi dibatasi satu perbaikan R1, dokumentasi tertulis dan producer immutable. Jangan otomatis lanjut R2/R3 dalam sesi ini.
