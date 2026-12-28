# SNR bottrade-spot vs SMC takeprofit — BTCUSDT

Tanggal: 2026-12-23
Skrip: `ops_scratch_20261125/snr_vs_smc_btcusdt_20261223.py`
Sumber candle: Binance Spot REST klines (`BTCUSDT`), 400 bar untuk 15m/4h/1d, 1000 bar 1h.
TF 6h dan 8h dibentuk dari agregasi candle 1h (sama seperti `spot_v4_web/resistance_break.py`).

## 1. Cara pengambilan data

| Sisi | Sumber nilai |
| --- | --- |
| bottrade-spot | fungsi asli `spot_v4_web.chart_overlays.build_presentation_overlays` (pivot span 2, lookback 120 bar, toleransi `max(0.25% harga, 0.75 × median range)`, maks 3 level per sisi) |
| takeprofit SMC | aturan indikator bawaan `Smart Money Concepts` (default: swing pivot kiri 50 bar / kanan 10 bar, konfirmasi close; equal high-low toleransi 0.1 ATR). **Nilai dihitung ulang oleh skrip ini**, bukan ditarik dari platform, karena host ini tidak punya API key Charting. |

## 2. Key level SMC (periode selesai, sama untuk semua TF)

| Level | Harga |
| --- | --- |
| PDH / PDL | 49588.00 / 44640.09 |
| PWH / PWL | 48031.87 / 42507.00 |
| PMH / PML | 81196.01 / 55130.00 |

Harga acuan: 47140.96.

## 3. Hasil per TF

Format: harga (jumlah sentuhan, jarak dari harga %).

### 15m
- bottrade resistance: 47462.49 (2, +0.68%), 49588.00 (1, +5.19%)
- bottrade support: 46950.36 (3, −0.40%), 45230.85 (7, −4.05%), 44863.74 (3, −4.83%)
- SMC: swing high terakhir 49588.00, liq BSL 47442.16, liq SSL 46579.72, 10 pivot

### 1h
- bottrade resistance: 47397.22 (5, +0.54%), 49588.00 (1, +5.19%)
- bottrade support: 46713.36 (3, −0.91%), 46205.25 (2, −1.99%), 45819.00 (2, −2.80%)
- SMC: swing high terakhir 47478.00, liq BSL 47478.00, liq SSL 45649.23, 23 pivot

### 4h
- bottrade resistance: 47738.09 (5, +1.27%), 48756.04 (2, +3.43%), 49588.00 (1, +5.19%)
- bottrade support: 46121.08 (5, −2.16%), 43986.93 (3, −6.69%), 42253.50 (2, −10.37%)
- SMC: tidak ada swing high terkonfirmasi, liq BSL kosong, liq SSL 42507.00, 7 pivot

### 6h
- bottrade resistance: 47696.05 (3, +1.18%), 49033.36 (3, +4.01%), 61592.82 (4, +30.66%)
- bottrade support: 45920.14 (2, −2.59%), 43986.93 (3, −6.69%), 42253.50 (2, −10.37%)
- SMC: tidak ada swing high terkonfirmasi, liq BSL kosong, liq SSL 40832.87, 1 pivot

### 8h
- bottrade resistance: 48756.04 (2, +3.43%), 61473.46 (5, +30.40%), 64341.96 (2, +36.49%)
- bottrade support: 45920.14 (2, −2.59%), 43986.93 (3, −6.69%), 42507.00 (1, −9.83%)
- SMC: tidak ada swing high terkonfirmasi, liq BSL kosong, liq SSL 40832.87, 1 pivot

### 1d
- bottrade resistance: 48111.56 (2, +2.06%), 61874.46 (2, +31.26%), 81072.65 (6, +71.98%)
- bottrade support: 45058.62 (2, −4.42%), 42507.00 (1, −9.83%), 40832.87 (1, −13.38%)
- SMC: swing high terakhir 87395.67, liq BSL 82300.00, liq SSL 40832.87, 9 pivot

## 4. Kesimpulan

1. **Bukan data yang sama.** Objeknya beda: bottrade memberi tangga 3 support + 3 resistance dari klaster pivot kecil (span 2), SMC memberi struktur (BOS/CHoCH), order block, FVG, equal high-low, dan key level periode (PDH/PDL, PWH/PWL, PMH/PML). SMC tidak punya "jumlah sentuhan".
2. **Level terdekat di TF kecil cocok.** Resistance terdekat bottrade vs liq BSL SMC: 15m beda 0.04% (47462.49 vs 47442.16), 1h beda 0.17% (47397.22 vs 47478.00). Keduanya juga sama-sama menandai PDH 49588.00 sebagai level di atas harga.
3. **TF besar berbeda jauh.** Di 4h/6h/8h SMC default (kiri 50 bar) hampir tidak punya pivot, jadi keluarannya kosong. Bottrade tetap memberi level, tetapi ada level yang tidak berguna: 6h 61592.82 (+30.7%), 8h 61473.46 (+30.4%), 1d 81072.65 (+72.0%).
4. **Yang perlu diperbaiki di bottrade-spot:** batas jarak level. Level > ~10% dari harga sebaiknya dibuang atau diberi label "jauh". Level 15m/1h sudah dekat dengan SMC, jadi tidak perlu ganti metode.

## 5. Catatan batas uji

- Nilai SMC di laporan ini hasil hitung ulang aturan resmi indikator, bukan nilai yang ditarik dari charting.com. Untuk perbandingan angka asli, perlu API key Charting (`x-api-key`) agar bisa memanggil endpoint values indikator `smart_money_concepts`.
- TF 6h/8h dari 1000 bar 1h hanya memberi 168/126 bar, jadi jendela SMC (kiri 50 bar) pendek.
