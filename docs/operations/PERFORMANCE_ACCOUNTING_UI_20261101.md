# Web Performance · M22 PAPER Accounting UI — 1 November 2026

**Status:** patch UI pada branch `fix/performance-accounting-ui-20261101` (belum diklaim aktif di VPS sampai cutover dan acceptance terverifikasi).

## Diagnosis
PR #1846 menambahkan reader `spot_v4_web/performance_accounting.py` dan regression. PR #1847 memverifikasi deploy reader saja. Receipt VPS `presentation/deployments/web-paper-accounting-alloc-bb52090e-20261101.json` menyatakan `frontend_ui_changes=NO` dan `authenticated_data_json=NOT_TESTED`. Karena `/performance` sebelumnya tidak pernah memanggil `/api/v2/performance/accounting`, pengguna tetap melihat UI R3 lama. Bukan masalah browser cache yang dibuktikan.

## Patch
- `spot_v4_web/static/performance.html`: section baru terpisah dari R3 harian, berisi date, day/week/month, lane, quality/coverage, four policy truth, ledger positions, pagination.
- `spot_v4_web/static/performance.accounting.js`: hanya GET privat same-origin, no-store; mengikuti `performance:refreshed`; memvalidasi model; fail-closed pada 401/503/schema; angka hanya dari `summary.by_exit_policy`, `summary.average_closed_net_return_pct`, dan `rows` M22 persisted.
- Tidak ada perubahan `app.py`, `performance_accounting.py`, M20/M21/M22, Web security, Telegram, READY, BE, LIVE, DB, atau historis.
- Angka contoh fixture tidak diiklankan sebagai kinerja. Policy 50/50 dan 60/40 dilabeli **reader siap; M22 belum aktif**, tanpa memalsukan trade. `0` hanya tampil saat endpoint benar-benar melaporkan count 0; rata-rata tanpa posisi selesai tampil `—`.

## Interpretasi laporan
- Periode memakai WIB `fill_at`, bukan tanggal exit atau cash-flow realized per leg.
- State posisi dan net report mencerminkan snapshot terakhir, bukan snapshot historis akhir periode.
- NET closed rata-rata equal-original-notional, bukan return portofolio; ledger missing/invalid diungkap.
- Fee baseline M22 BUY 0,1% + SELL 0,1%, bukan komisi akun Binance sebenarnya.
- Posisi terbuka dengan TP1 parsial tetap `Terbuka / parsial`.

## Acceptance sebelum dinyatakan selesai
1. Review exact `main` SHA dan compare seluruh file patch dengan immutable Web release sebelum cutover.
2. Jalankan targeted `tests/test_spot_v4_performance_accounting_ui_v1.py` bersama S1/S1A reader regressions, plus cek sintaks JS dan frontend rendering.
3. Stage release baru dari active release yang terverifikasi, hanya tambah `performance.accounting.js` dan ganti `performance.html`. Hash manifest, rollback release, no producer mutation.
4. Verifikasi `/health=FRESH` dua kali sebelum, satu kali sesudah cutover; gated restart Web saja. Lindungi `/api/v2/performance/accounting` (401 tanpa sesi).
5. Uji HTTP200 API dengan *sesi valid* untuk day/week/month dan lane, termasuk zero-ledger, partial, invalid-ledger, 50/50/60/40 kosong serta browser desktop/mobile. Pastikan source freshness dan M37 omission guard 0.
6. Simpan receipt; update Git docs dengan exact release, SHA, hashes, rollback dan result. Jika gagal, rollback dan nyatakan belum deployed.

**Sampai seluruh gate PASS, patch Git ini belum mengubah halaman produksi.**
