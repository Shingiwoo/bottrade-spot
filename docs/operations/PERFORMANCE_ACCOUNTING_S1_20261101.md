# Performance Accounting S1 — Ledger M22 NET PAPER by fill cohort

**Tanggal:** 1 November 2026 (WIB). **Status: SOURCE QA PASS / DEPLOY VERIFICATION REQUIRED.** Perbaikan pertama dari tahapan laporan NET lengkap, read-only, tanpa perubahan M20/M21/M22/Telegram/BE/LIVE/Binance. Jangan menafsirkan tanggal cohort sebagai tanggal profit direalisasikan.

## Tujuan dan otoritas

User meminta seluruh mekanisme **`STANDARD_60_20_20_REFERENCE_V1` (TP1 60% / TP2 20% / runner 20%)** dan **`FULL_TP1_V1` (TP1 100%)** masuk hitungan NET, termasuk invalidasi/pre-TP1 failure dan Runner V2. Penghitungan bukan `TP1 hit minus INVALID`.

Sumber utama adalah `docs/canonical/sectors/TARGET_EXIT.md`, `docs/canonical/DATA_CONTRACTS.md`, `screener_v33/spot_v4/canonical_signal_dev_paper_v1.py` (M22 schema 4.1.0) dan `tests/test_spot_v4_canonical_signal_dev_paper_v1.py`. `SOP-ANALISIS-CRYPTO-v2.1` di Library tetap berfungsi sebagai SOP analisis market, sedangkan kontrak M22 menjadi otoritas perhitungan ekonomi PAPER. API Binance terbaru memiliki riwayat transaksi dan komisi *akun nyata*, bukan sumber jumlah modal PAPER ini; **tidak ada koneksi API Binance** pada implementasi S1.

Sumber baca: existing `_snapshot_cached().signal_history` dari Web, yang memproyeksikan `paper_position_accounting` yang sudah disimpan M22. Implementasi `spot_v4_web/performance_accounting.py` melakukan validasi dan agregasi, tetapi **tidak menciptakan/menulis event atau mengubah ledger M22**.

## Formula dan batas angka

Producer M22 menetapkan fee model `BUY=0.001`, `SELL=0.001`, dan basis kuantitas original = 1.0:

```text
leg_net_return_pct = ((exit_price / fill_price) * (1 - sell_fee) - 1 - buy_fee) * 100
leg_contribution_pct = fraction_of_original * leg_net_return_pct
realized_net_return_pct_on_initial_notional = SUM(leg_contribution_pct)
```

Leg yang diakui: `TP1` 60%, `TP2` 20%, `RESIDUAL_CLOSE` untuk penutupan 40% setelah TP1 atau runner20% setelah TP2 (ditampilkan sebagai `RUNNER_EXIT` saat posisi `CLOSED_RUNNER`), dan `TP1_FULL_EXIT` 100% pada legacy. Tidak ada alokasi penjualan TP3+ otomatis. Penghitungan FIFO/per-trade USDT tidak digunakan karena **PAPER belum memiliki kuantitas/notional USDT aktual**. `net_return_pct` berisi simulasi dengan biaya model M22, bukan komisi Binance aktual.

S1 menampilkan `average_closed_net_return_pct` sebagai **rata-rata aritmetis equal-notional dari posisi dalam cohort tanggal fill yang sudah closed dan memiliki ledger valid**, serta `closed_win_rate_pct`, `closed_loss_rate_pct`, `profit_factor_equal_notional_closed`. Posisi terbuka yang baru menjual sebagian tidak dinilai sebagai *closed win*. Total kontribusi leg dipisahkan per role; **tidak diartikan persen return portofolio**.

`whole_cohort_net_return_pct=null` sampai ada dasar modal portofolio terverifikasi; `whole_cohort_net_status` menjelaskan ketidaklengkapan ledger / modal. `ledger_coverage_pct` dan `ledger_missing_count` wajib ada. `profit_factor` null ketika tidak ada trade closed negatif (bukan 0 atau tak terhingga palsu). Laporan berbasis **tanggal fill cohort**, bukan *recognized realized PnL by exit time*, karena array `paper_position_accounting.legs` **belum menyimpan timestamp exit per leg**. Status posisi adalah hasil **snapshot terkini**, bukan kondisi akhir tanggal historis.

## Kontrak API

```text
GET /api/v2/performance/accounting?date=2026-10-31&period=day&lane=all&page=1&page_size=25
period = day | week (Senin WIB—Senin berikutnya) | month (awal bulan—awal bulan berikutnya)
lane   = all | FAST | MEDIUM | SWING
```

Prefix `/api/v2/performance` sudah privat di `web_access.py`; endpoint baru tidak menyentuh otoritas trading. `date` wajib ISO `YYYY-MM-DD`, invalid date/period/lane => 422; canonical unavailable/schema error => 503 bukan statistik zero. `page_size` 10–100. Untuk no-filled, return tidak diciptakan; `NO_FILLED_POSITIONS`.

Output `model=SPOT_V4_WEB_PERFORMANCE_ACCOUNTING_COHORT_V1`, `period` (WIB interval end-exclusive, `cohort_timestamp=fill_at`, `valuation=LATEST_SOURCE_SNAPSHOT`), `summary` (coverage, fully closed, wins/losses, normalized return, by exit policy and leg role), `rows` (validasi provenans per posisi plus legs), `pagination`, `data_quality` (batas profit real/portfolio/timestamp), `ui` (no execution authority).

## Audit data aktual read-only dan kualitas

Pemeriksaan file PAPER per 1 November 2026: **314 sinyal**, terdiri dari **228 FULL_TP1** dan **86 STANDARD**, dengan **304 posisi terisi**, **92 ledger object** (7 non-filled), **85 ledger untuk filled**, **81 posisi filled fully closed dengan ledger**; **219 filled legacy FULL_TP1 tanpa ledger**. Pada 92 ledger yang tersimpan tidak ditemukan mismatch total fraksi dan total kontribusi. Read-model baru juga menguji fee/role/policy/fraction/close semantic dan mengecualikan invalid ledger bila muncul.

Rekonsiliasi sumber aktual (bukan claim profit portofolio): 
- **31 Okt cohort fill WIB:** 41 filled, 41 valid ledger, 39 closed ledger, `average_closed_net_return_pct=-0.246225`, `closed_win_rate_pct=35.8974`.
- **1 Nov cohort fill WIB** (snapshot saat audit): 10 filled, 10 valid ledger, 8 closed, `average_closed_net_return_pct=-0.257962`, `closed_win_rate_pct=37.5`.
- **ISO-week 26 Okt–2 Nov WIB:** 225 filled, 85 valid ledger, 81 closed, coverage **37.7778%**, `average_closed_net_return_pct=-0.021125` **hanya covered subset**.
- **Okt 2026 WIB:** 294 filled, 75 valid ledger, 73 closed, coverage **25.5102%**, `average_closed_net_return_pct=0.004829` **hanya covered subset**.

Nilai berubah mengikuti snapshot. `UPDATING` tidak dipromosikan menjadi `FRESH`. Angka mingguan/bulanan **belum layak diklaim NET keseluruhan periode** karena missing legacy ledger dan modal asli tidak ada.

## QA dan guardrail

Sumber di branch `feat/performance-accounting-s1-covered-cohorts-20261101` diuji dalam temp dir VPS, tanpa memodifikasi symlink runtime. **9/9 unit source fixtures PASS**, termasuk TP1 60%/TP2 20%/runner20%, FULL_TP1 100%, invalid sebelum/sesudah TP1, close fraction, mismatch biaya/leg, missing legacy, real zero vs unavailable, cross-midnight WIB, week/month boundaries, no private authority. Actual FastAPI endpoint handler terisolasi: **200-equivalent valid response / 422 invalid / 503 source unavailable PASS**, private prefix true. Belum diuji HTTP200 JSON melalui sesi Web yang terautentikasi.

**Runtime deployment tidak boleh diklaim PASS sebelum immutable Web-only release** dengan source/blob parity terhadap main, dua health `FRESH` preflight dan post-FRESH, HTTP401 no-auth untuk route baru, root Web unchanged, M37 omission=0 dan rollback berhasil tersedia.

## Kelanjutan setelah S1

1. **S2 ledger recovery audit only:** 219 historical FULL_TP1 filled records tanpa ledger. Rekonstruksi hanya jika dapat dibuktikan dari immutable producer price/timestamps dan first causal economic close. Jangan mengarang timestamp, harga/fill/fee atau memperbarui M22.
2. **S3 temporal exit-leg accounting:** sumber M22 perlu menyediakan timestamp spesifik setiap leg sebelum laporan daily/week/month berbasis **tanggal realisasi** dinyatakan valid; perubahan producer harus melewati separate release gate dan tidak retroaktif tanpa bukti.
3. **S4 frontend:** KPI % NET, win/loss, fee, 60/20/runner status, ledger coverage dan cohort/range selection dengan label partial/unavailable. UI yang lama R1–R3 tidak diubah pada sesi S1.
