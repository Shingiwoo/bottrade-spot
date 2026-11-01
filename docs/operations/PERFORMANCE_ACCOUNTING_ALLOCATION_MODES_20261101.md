## Production closeout — 1 November 2026

**FINAL_STATUS: `PASS_PERFORMANCE_ALLOCATIONS_DEPLOYED_VERIFIED`.** Code dan dokumen awal [PR #1846](https://github.com/Shingiwoo/bottrade-spot/pull/1846) telah di-merge, source SHA `bb52090e37a642ae5236b654ee171a735bf853fa`. Status ini khusus **reader Performance PAPER**, bukan aktivasi policy trading M22.

- **Satu file runtime** yang diganti: `spot_v4_web/performance_accounting.py`; exact Git blob `99b59eb860b7b823a451ce9d57306237747270d5`. `app.py`, `web_access.py`, `performance_daily.py`, HTML/CSS/JS dan semua producer tetap byte-identical dengan release sebelumnya.
- Pre-cutover `/health` #1 dan #2 **FRESH** berturut-turut; immutable stage only one-file reviewed; restart **hanya** `fresh-rotation-web.service`. Post-cutover `/health=FRESH`. HTTP tanpa sesi ke API accounting, API daily lama, JS privat tetap `401`; CSS HTTP cocok dengan release Web; root UI tersedia; M37 `omitted_without_reason_count=0`.
- **Release aktif:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-paper-accounting-alloc-bb52090e-20261101`.
- **Rollback:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-paper-accounting-s1-962ee03e-20261101`.
- **Receipt:** `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-paper-accounting-alloc-bb52090e-20261101.json` `status=PASS_PERFORMANCE_ALLOCATIONS_DEPLOYED_VERIFIED`, `pre_health=TWO_FRESH`, `post_health=FRESH`, `source_regressions=13_PASS`, `trading_mutation=NO`, `m22_producer_mutation=NO`.
- **Uji regresi:** sembilan tests S1 + empat tests baru = **13/13 PASS** di VPS memakai source Git exact review; aturan 100%, 50/50, 60/40 dan 60/20/20 diverifikasi dengan fixture dan fail-closed pada fee/role/fraction/policy mismatch. Tidak ada klaim UI baru atau HTTP200 API dengan cookie sesi pengguna.
- **Status kebijakan producer tetap:** hanya `FULL_TP1_V1` dan `STANDARD_60_20_20_REFERENCE_V1`; mode `TP1_TP2_50_50_V1` dan `TP1_TP2_60_40_V1` adalah **report-only future policy identifiers**. Saat mengubah strategi, perlu implementation dan acceptance M20/M21/M22 tersendiri. Tidak ada data profit 50/50/60/40 live dalam release ini. `/health` dapat kembali UPDATING pada siklus producer selanjutnya; tidak mengubah hasil cutover FRESH.

---

# Performance Accounting — profile TP1 100%, 50/50, 60/40 dan 60/20/Runner

**Tanggal:** 1 November 2026. **Lingkup:** Web-only, read-only, M22 PAPER persisted accounting. Tidak mengubah strategi, M20/M21 READY, M22 PAPER producer, Telegram, BE/LIVE, maupun aturan pembukaan/penutupan order.

## Interpretasi permintaan pengguna

- **FULL TP1 100%**: TP1 memakai 100% dari kuantitas awal dan posisi selesai (legacy `FULL_TP1_V1`).
- **50/50**: TP1 50% dan TP2 50%; setelah TP2 tidak ada runner.
- **60/40**: TP1 60% dan TP2 40%; setelah TP2 tidak ada runner.
- **Standar 60/20/20**: TP1 60%, TP2 20%, Runner 20%; runner dieksekusi melalui penutupan residual berbasis `FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2`.

Semua persen adalah bagian dari **kuantitas awal filled**, bukan persen dari sisa posisi. Bila terjadi invalidasi sebelum TP1, penutupan residual 100% dinilai dari harga exit aktual milik producer; jika terjadi invalidasi setelah TP1 tetapi sebelum TP2, residual 50%/40% ditutup pada harga yang tersimpan. **TP1 hit tidak menjamin seluruh posisi sudah untung.**

## Kontrak dan batas producer

`docs/canonical/sectors/TARGET_EXIT.md` dan `screener_v33/spot_v4/canonical_signal_dev_paper_v1.py` masih menyatakan **`SUPPORTED_EXIT_POLICIES={"FULL_TP1_V1","STANDARD_60_20_20_REFERENCE_V1"}`**. Artinya hanya dua profil itu yang **benar-benar bisa dihasilkan producer M22 saat ini**.

Kedua nama tambahan berikut adalah **identitas sementara bagi modul pelaporan (report-only forward compatibility)**, **BUKAN** kebijakan trading aktif dan **BUKAN** persetujuan untuk M22 membuka atau mengelola order dengan mode tersebut:

```text
TP1_TP2_50_50_V1    => TP1 0.50 + TP2 0.50, Runner 0
TP1_TP2_60_40_V1    => TP1 0.60 + TP2 0.40, Runner 0
```

Jika pengguna kemudian benar-benar mengubah strategi produksi, harus ada revisi **terpisah** dan disetujui terhadap kontrak M20/M21/M22, validator allocasi, posisi terminal/early invalidation, dan regression producer. Nama kebijakan persisted harus konsisten dengan kontrak tersebut; reader **tidak mengasumsikan** raw TP hits adalah transaksi. Historis tidak diubah.

## Formula NET dan prosedur validasi

Sumber angka hanya `paper_position_accounting` yang sudah dipersist M22, dengan:

```text
net_leg_pct = ((exit_price / fill_price) * (1 - sell_fee) - 1 - buy_fee) * 100
net_contribution_pct = original_quantity_fraction * net_leg_pct
realized_net_pct_on_initial_notional = SUM(net_contribution_pct atas legs persisten)
```

S1 tetap menggunakan model fee producer `buy=0.001; sell=0.001`; bukan fee Binance akun nyata. Binance menyediakan `myTrades` serta `account.commission` untuk komisi personal, tetapi API tersebut **tidak dipanggil** dan angka account real tidak dipalsukan (rujukan: <https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-api/account>). Tidak ada modal USDT yang direkayasa, dan tidak ada `realized PnL` akun nyata.

Modul `spot_v4_web/performance_accounting.py` menambah identitas report-only di atas dan validasi fraksi TP1/TP2 menurut policy yang **eksplisit** tersimpan di ledger **dan** `row.exit_profile`. Tidak boleh menginfer 50/50 atau60/40 dari keberhasilan target saja. Validasi juga memastikan harga fill/exit positif, fee sesuai M22, sum kontribusi dari legs cocok dengan ledger, `realized_fraction + remaining_fraction = 1`, tidak ada TP3/Runner palsu untuk dua-target, TP2 tidak muncul sebelum TP1, dan tidak ada `RESIDUAL_CLOSE` sesudah TP2 selesai. Posisi terbuka dengan hanya TP1 tetap **partial realized**, bukan closed-win. Permintaan yang tidak sesuai sumber mendapatkan hitungan `ledger_invalid_count` dan alasan penolakan; **tidak disulap menjadi angka 0 profit**.

## Contoh hitung (fixture unit, bukan kinerja produksi)

Harga fill 1.00, TP1 1.05, TP2 1.10, Runner/residual close 0.97, model fee M22 0.10% BUY dan 0.10% SELL.

| Profil | Kontribusi NET TP1 | Kontribusi NET TP2 | Kontribusi NET residual | Total NET dari posisi awal |
| --- | ---: | ---: | ---: | ---: |
| FULL TP1 100% | +4.7950% | — | — | **+4.7950%** |
| TP1/TP2 50/50 | +2.3975% | +4.8950% | — | **+7.2925%** |
| TP1/TP2 60/40 | +2.8770% | +3.9160% | — | **+6.7930%** |
| Standar 60/20/Runner20 | +2.8770% | +1.9580% | −0.6394% | **+4.1956%** |

Jika TP1 50% lalu sisa 50% invalid pada 0.97, total NET **+0.7990%**; jika TP1 60% lalu sisa 40% invalid pada 0.97, NET **+1.5982%**. Posisi yang tidak menghasilkan ledger tidak dihitung sebagai realized trade.

## Pengujian dan status

- Source code: `spot_v4_web/performance_accounting.py` saja; tambah unit regression `tests/test_spot_v4_performance_accounting_allocations_s1a_v1.py`. API tetap `GET /api/v2/performance/accounting`, privat di `web_access.py`.
- Unit regression S1 9 tests dipertahankan; 4 tes baru mencakup semua empat profil, partial, invalid before/after TP1, fee/fraction/policy/role mismatch fail-closed, serta guard M22 supported policies tetap dua.
- Data produksi yang benar-benar mengandung 50/50 atau 60/40 **BELUM ADA** karena M22 belum mengeluarkan kebijakan tersebut. Tidak boleh mengklaim mode baru sudah diaktifkan atau memiliki profit historis.
- Frontend dan UI laporan harian/mingguan/bulanan **tidak diubah dalam patch ini**. Pembacaan hasil berdasarkan cohort fill saat snapshot; bukan tanggal exit per leg atau PnL riil.
- Wajib cek release Web immutable, diff one-file only, `/health` FRESH dua kali sebelum cutover, post-cutover FRESH, private API HTTP401, M37 omission0 dan rollback. Jika tidak memenuhi gate, status code merged namun deploy tertahan.
