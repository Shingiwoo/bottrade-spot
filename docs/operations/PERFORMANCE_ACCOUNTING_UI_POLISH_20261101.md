# Performance Accounting UI R2 · Konsistensi desain — 1 November 2026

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

**Status awal dokumen:** patch belum dianggap deployed sampai receipt/cutover aktual dinyatakan sukses.
