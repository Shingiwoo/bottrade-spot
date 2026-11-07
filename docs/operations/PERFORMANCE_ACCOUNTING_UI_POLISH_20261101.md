# Performance Accounting UI R2 · Konsistensi desain — 1 November 2026

## PEMBARUAN ACCEPTANCE — 7 November 2026, ~20:05 WIB (supersedes PENDING fungsional)

**Status poin tindak lanjut 4 (Performance UI dengan sesi autentikasi): `CLOSED — USER_VERIFIED_PASS`.** Operator menyatakan pada 7 November 2026 bahwa Performance UI **telah diuji langsung olehnya dan dapat digunakan**, lalu secara eksplisit meminta status PASS. Ini adalah **attestasi pengujian pengguna**; hasil ini bukan pengujian sesi login yang diulang oleh agen, bukan bukti HTTP200 privat yang dikumpulkan dari sesi browser agen, dan tidak disertai screenshot/log/viewport terautentikasi dalam sesi closeout ini. Riwayat 1 November `AUTHENTICATED_VISUAL_UNTESTED` di bawah tetap akurat untuk kondisi saat itu; belum dilakukannya QA independen **tidak mengubah** penerimaan fungsional oleh operator.

**Batas closure:** hanya kebutuhan bukti pengguna bahwa UI Performance dapat dipakai setelah login. Bukan klaim audit desktop/mobile pada seluruh breakpoint, aksesibilitas WCAG 2.2 AA, NVDA/VoiceOver, akurasi seluruh transaksi PnL, hasil regresi baru, atau perubahan semantik M22. Tidak ada bypass autentikasi, cookie/kredensial yang dikumpulkan, patch frontend, deploy, restart, atau modifikasi READY/PAPER/Telegram/BE/LIVE. Jika nanti diperlukan bukti QA visual/a11y independen, perlakukan sebagai lingkup terpisah; jangan membuka kembali acceptance fungsional tanpa bukti regresi.


## Masalah lapangan
Screenshot pengguna pada `https://bot.frixcore.com/performance` membuktikan panel M22 NET PAPER sudah memuat data, tetapi jarak antara filter, metrik, dan tabel tidak mengikuti komponen `Laporan Harian`. Akar penyebab pada kode: filter accounting memakai `performance-daily-date-actions` untuk dua select tanpa grid khusus; kedua tabel juga memakai `.performance-table { min-width: 1420px }` dari stylesheet global, sehingga pembacaan ringkas memburuk.

## Perubahan terbatas Web UI
- `spot_v4_web/static/performance.html`: rapikan struktur panel accounting; pertahankan seluruh ID field dan kontrak JS asli; tambah scoped class `accounting-*`, aria-label dan heading; stylesheet terpisah versi `20261101-ui-r2`.
- `spot_v4_web/static/performance.accounting.css`: hanya rules `#paperAccounting`, memakai token `--panel`, `--border`, `--text`, `--muted` yang sudah ada. Spacing konsisten 12–18px, input min-height 44px, metric cards mengikuti R3, header dan status terpisah jelas, tabel ringkas dan scroll lokal; pada viewport <=720px tabel berubah ke tampilan kartu dengan label kolom yang tetap terbaca, <=380px satu kolom. Focus indicator tetap tersedia.
- `tests/test_spot_v4_performance_accounting_ui_v1.py`: kontrak styling yang terisolasi dan mobile.
- **Tidak mengubah** `performance.accounting.js`, backend API, ledger, policy M22, data historis, Signal Dev, READY, BE, LIVE maupun Telegram. Status producer 50/50 dan 60/40 tetap reporting-only.

## Validasi dan deploy
1. Baca exact SHA Git main sebelum merge, compare hanya perubahan HTML + asset CSS baru + tests/docs.
2. Validasi seluruh 4 tes UI dan 4 tes accounting allocator, CSS syntax/browser statis jika tersedia.
3. Stage immutable Web release dari release aktif, ubah hanya dua aset frontend; hitung sha256 dan FULL parity file lainnya, manifest baru, receipt. Jangan gunakan `/home/bottrade-spot-sync` yang detached/outdated.
4. Sebelum cutover verifikasi `/health=FRESH` dua kali; lakukan restart Web-only; ulangi FRESH, proteksi 401 tanpa login, dan DOM/hash. Rollback symlink atomik jika gagal.
5. Laporkan batasan browser authenticated: origin private UI dan Cloudflare anti-bot dapat menghalangi pengujian end-to-end tanpa sesi yang sah. Jangan mengklaim sudah diuji jika belum.
6. Catat release, commit SHA, hashes, receipt dan rollback pada docs GitHub setelah deployment.

**Status aktual:** deployed dengan canary origin PASS; acceptance visual terautentikasi masih pending (detail di bawah).

## Closeout produksi aktual

**Status: DEPLOYED_CANARY_PASS_AUTHENTICATED_VISUAL_UNTESTED.**

- PR #1851 merged dengan Git main exact SHA `f1b4bd7925fba63cc47ca53f6e77d04196a2787d`. Release Web immutable aktif: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-accounting-polish-f1b4bd79-20261101`.
- Patch HTML sha256: `b6e0ab5000b853c258abba3e203bf9aa9b5f1d96e72ccd180aa6dd368ff175cc`. Stylesheet `performance.accounting.css` sha256: `4fa6aff417e7c7691a6c698720cff865d751a28ca01e06437d02df4d84bfc7fa`.
- Parity: 120 file Web yang telah ada tetap byte-identical kecuali `performance.html`. File JS accounting, app, ledger, dan auth tetap; tidak ada perubahan M22, BE, LIVE, READY, atau Telegram.
- Targeted 8/8 tests PASS (4 accounting allocator dan 4 UI kontrak); `node --check` PASS. CSS/browser rendering dengan sesi login tidak dilakukan karena kredensial sesi tidak tersedia.
- Saat percobaan cutover pertama, `/health` hanya `UPDATING` dan gate sengaja menghentikan proses **tanpa mengganti release**. Setelah proses canonical memberi dua `FRESH` berturut-turut, cutover dilakukan aman. Restart hanya `fresh-rotation-web.service`, proses `2638188` → `2649758`, `NRestarts=0`, lalu `/health` dua `FRESH` pasca-restart. Accounting API, CSS, dan JS tanpa login masih HTTP401, login interstitial HTTP200.
- Receipt permanen VPS: `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-performance-accounting-polish-f1b4bd79-20261101.json`. Release sebelumnya untuk rollback: `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-accounting-ui-4e9a3a30-20261101`. Jika UI bermasalah, arahkan symlink `presentation/current` kembali secara atomik dan restart service Web saja; verifikasi health + auth.
- **Keterbatasan:** belum ada pengujian browser desktop/mobile dengan sesi login asli, termasuk validasi tampilan aktual yang sudah dirender. Pengguna perlu memuat ulang `/performance` dan mengonfirmasi visual baru. Cloudflare dapat mengembalikan 1010 untuk pemeriksaan tanpa konteks browser.
