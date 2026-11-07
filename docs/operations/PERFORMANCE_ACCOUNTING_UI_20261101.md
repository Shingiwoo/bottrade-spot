## Production closeout — 1 November 2026

## UPDATE STATUS OPERASIONAL — 7 November 2026, ~20:05 WIB

**Poin follow-up 4 = `CLOSED — USER_VERIFIED_PASS`.** Pemilik/operator mengonfirmasi telah menguji langsung Performance UI dengan akses login yang sah dan menyatakan fitur **sudah dapat digunakan**. Penerimaan ini bersumber dari pengujian pengguna; tidak ada screenshot sesi, log HTTP200 endpoint privat, cookie login atau bukti viewport yang diberikan kepada agen dalam sesi ini. Dengan demikian `DEPLOYED_CONTROLLED_CANARY_PASS_AUTHENTICATED_UI_UNTESTED` di bawah adalah status **historis 1 November**, bukan status acceptance operator terkini. Pengujian otomatis independen dengan sesi browser terautentikasi dan audit aksesibilitas penuh tetap tidak diklaim. **Tidak ada perubahan kode/service/deploy/trading**; hanya dokumentasi yang diperbarui.


**Status: `DEPLOYED_CONTROLLED_CANARY_PASS_AUTHENTICATED_UI_UNTESTED`.**
PR #1849 sudah merged pada exact main `4e9a3a307a701360de239f6f4ba7b0c8900e2b82`. Release immutable Web yang aktif kini `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-accounting-ui-4e9a3a30-20261101`. Ini memperbaiki masalah awal: frontend `/performance` sebelumnya tidak menghubungkan API accounting sama sekali.

- **Change set aplikasi:** `spot_v4_web/static/performance.html` dan file baru `spot_v4_web/static/performance.accounting.js`; sumber backend serta seluruh existing source lain byte-identical dengan release sebelumnya. `app.py`, `web_access.py`, `performance_accounting.py`, M22 producer, M21, Telegram, BE, dan LIVE tidak diubah.
- **Source sha256 UI:** HTML `ba8053957b88f3635526df896dc25637e1a5913d1de763203df357ed4eced7d1`; JS `551c7dc8ae6179dd6b4129c93c8449891fec3d7d245b4fb71765512e7a7886e5`. Release juga memuat `FILES.sha256` yang dibangun ulang dan `WEB_UI_PATCH_PROVENANCE.json`. Source files lama lainnya sudah diperiksa parity.
- **Regression:** S1A allocator 4/4, UI kontrak 3/3; JS `node --check` PASS; total 7/7 tests target PASS. Ini tidak merepresentasikan full browser acceptance.
- **Pre-cutover:** `/health=FRESH` dua kali berturut-turut. Web saja direstart melalui `fresh-rotation-web.service` dengan S2 graceful bound 45 detik tetap ada; PID lama `2605111` → baru `2638188`. Post `/health=FRESH`; `/performance` HTTP200 (login interstitial bagi unauthenticated); private accounting API, new JS, old JS tanpa login sama-sama HTTP401. Session auth boundary tidak dilonggarkan.
- **Receipt:** `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-performance-accounting-ui-4e9a3a30-20261101.json`.
- **Rollback:** ubah hanya symlink `presentation/current` kembali ke `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-paper-accounting-alloc-bb52090e-20261101` secara atomik, restart Web saja, dan verifikasi `/health` serta proteksi 401. Jangan ubah M22/READY/Telegram/BE/LIVE.
- **Belum diverifikasi:** browser desktop/mobile dengan login valid dan HTTP200 dari endpoint `/api/v2/performance/accounting` menggunakan cookie sesi pengguna; M37 omission pasca-deploy belum diukur ulang. Karena itu statusnya **deployed + canary pass**, bukan full authenticated UI acceptance PASS. Tidak ada profit aktual untuk 50/50 atau 60/40 hingga producer M22 benar-benar mengeluarkan policy tersebut.

---

# Web Performance · M22 PAPER Accounting UI — 1 November 2026

**Status implementasi:** patch sudah di-merge dan Web production sudah diperbarui. Rincian dan batas acceptance ada pada closeout di atas.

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

**Catatan:** gate authenticated UI/browser pada checklist ini belum terverifikasi; deployment telah dilakukan dengan canary server, bukan klaim e2e UI penuh.
