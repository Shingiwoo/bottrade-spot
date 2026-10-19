# P0 lanjutan — TradingView CSV historis dengan batas READY asli

**Tanggal:** 19 Oktober 2026 WIB
**Change ID:** BS_P0_HHLL_TV_CSV_HISTORICAL_CUTOFF_20261019
**Branch dasar:** `research/bs-p0-hhll-tv5x5-external-parity-20261019` (PR draft #1301).
**Otoritas:** research-only; tidak mengubah HHLL kanonis, READY, WAIT, S/R20, trendline20, entry, SL, order, atau deployment.

## Masalah yang ditemukan

TradingView mendukung ekspor CSV berisi candle dan plot indikator dari seluruh rentang chart yang dimuat. Ketika operator mengekspor chart pada 19 Oktober untuk memeriksa **original READY 12–15 Oktober**, file mentah wajar memuat candle **setelah original waktu keputusan T0**. Adapter P0 awal menolak seluruh ekspor jika sebuah plot HH/HL/LH/LL memiliki `available_at > T0`. Dengan demikian ia belum siap dipakai langsung untuk file CSV chart terkini. [Dokumentasi ekspor chart TradingView](https://www.tradingview.com/support/solutions/43000537255-how-to-export-chart-data/) menyatakan rentang CSV mengikuti data yang telah dimuat di chart, dan [plot documentation](https://www.tradingview.com/pine-script-docs/visuals/plots/) menyatakan Data Window plots ikut diekspor.

## Perbaikan tepat sasaran

`adapt_tradingview_chart_csv()` sekarang:
1. Membaca seluruh baris CSV dan memverifikasi kolom plot `BS_P0_EXPORT_HH/HL/LH/LL`, pivot Unix milliseconds, dan Pine `time_close` **dengan interval kanan 5 bar**. Harga plot positif/finite juga diperiksa untuk event setelah cutoff; nilai kosong/NaN tetap berarti plot tidak muncul.
2. Pada candle Spot kontinu 1m/5m/15m/1h/4h, mempertahankan perbedaan `tv_raw_time_close` (batas akhir eksklusif di TV) dan `available_at = tv_raw_time_close - 1 ms` (milidetik terakhir interval Binance).
3. Memasukkan hanya event label yang **tersedia setelah 5 bar konfirmasi dan tidak lebih lambat dari original T0**. Event setelah T0 **dikeluarkan dari audit**, tetapi dihitung pada `excluded_post_cutoff_event_count`. Baris CSV tidak diubah; `raw_tv_csv_sha256` merujuk ke UTF-8 CSV string utuh yang diberikan.
4. Mengembalikan `pre_cutoff_event_count`, `historical_cutoff_filter_applied`, dan `csv_rows_read`. Menerima chart CSV yang memuat masa depan **tidak berarti menggunakan masa depan** sebagai bukti asli.
5. Ketika BS dan TV sama-sama **tidak memiliki event berlabel sebelum cutoff**, mengembalikan `INSUFFICIENT_COMPARABLE_EVENTS_FOR_PARITY`, bukan `PROVISIONAL_MATCH...`. Perbandingan kosong tidak dapat mensertifikasi HHLL.
6. Menguji plot masa depan yang rusak, cutoff ganda, dan kasus satu event original plus plot tambahan sesudah T0. Existing `PASS` pada semua tes hanya membuktikan kontrak adapter dengan CSV sintetis.

## Alur operator untuk ekspor nyata (belum tersedia)

1. Jalankan salinan script **Pine HH & LL Scalper (v6)** asli `hh-script(1).md` di TradingView pada **BINANCE Spot** 15M dan tambahkan enam plot observasi sebagaimana di dokumentasi PR #1301. Jangan membuat event dari komparator BS. Simpan script berinstrumentasi (checksum), simbol & TF, full raw CSV chart, dan waktu pengambilan.
2. Pilih GMX, GTC, AMP, EDU sesuai exact `signal_id/generation_id/ready_at` yang sudah dibekukan di R5–R11. Jangan memilih ulang sinyal berdasarkan hasil trading. Pastikan warm-up chart dan plot tersedia sebelum T0.
3. Ekspor **Download chart data…** dari TradingView walaupun chart sudah memiliki candle baru. Simpan CSV asli tanpa pemotongan. Adapter yang akan melakukan cutoff ke original T0. Jangan menghapus event setelah cutoff dari CSV, agar hash asli dapat ditelusuri.
4. Bandingkan CSV melalui `audit_external_pine_labels` dengan keluaran S3 BS untuk source identitas yang sama, termasuk perubahan waktu -1ms. CSV maupun label tidak boleh diisi/diturunkan dari BS. Perbedaan label, pivot, harga dan waktu konfirmasi harus dilaporkan.
5. `hh-script(1).md` *belum tersedia langsung sebagai file terverifikasi pada worktree/Library terindeks di sesi ini*, sehingga instrumentasi exact source Pine **tidak diklaim telah dikompilasi** pada TradingView. Plot procedure PR #1301 adalah petunjuk untuk script asli, bukan bukti eksekusi Pine.

## Status & batasan

- **39 tes kontrak baru (16 komparator P0 + 23 adapter)** setelah perubahan ini: PASS pada fixture sintetis. Regresi S2–R11 dan governance harus dicek pada commit final PR.
- **TradingView independen:** **BELUM ADA CSV** dan script Pine yang benar-benar dijalankan belum diverifikasi. Status tetap `BLOCKED_EXTERNAL_TV_EXPORT_MISSING`; tidak boleh klaim 100% parity.
- **Cohort:** data 4 original sample historis ada, tetapi ekspor TradingView yang independent tidak boleh dikarang.
- **Tidak diubah:** source HHLL S3, tie plateau assumption, known S2 XFAIL, Early Structure S4, S/R20, TL20, R4 ranging, R5–R11 base, original READY/WAIT, SL/TP/PAPER/Telegram/BE/LIVE, VPS produksi.
- **Rollback:** close PR riset ini (stacked on #1301); tidak ada rollback produksi.
