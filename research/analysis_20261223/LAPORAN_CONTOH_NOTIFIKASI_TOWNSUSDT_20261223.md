# Contoh Notifikasi: TOWNSUSDT — 23 Desember 2026, 07:00 CET s/d 07:49 CET

Tujuan: satu contoh nyata untuk merancang isi notifikasi.
Tiga sumber digabung: takeprofit (Charting.com), Market Movers bottrade-spot, SonarV2 bottrade-spot.

Skrip: `ops_scratch_20261125/townsusdt_notification_example_20261223.py`
Output JSON: `/tmp/towns_notif.json` (captured 2026-12-23T06:49:05Z)

## 1. Jendela waktu (Binance Spot 5m, TOWNSUSDT)

Jendela 06:00 UTC = 07:00 CET sampai sekarang (06:49 UTC / 07:49 CET).

| Item | Nilai |
|---|---|
| Open 07:00 CET | 0.000736 |
| High | 0.000845 |
| Low | 0.000732 |
| Close (06:49Z) | 0.000835 |
| Perubahan | **+13,45%** |
| Volume quote | 518.822 USDT |

Konteks lebih besar (Market Movers, 06:47:46Z): 1h +9,88%, 4h +21,05%, 24h +57,66%.

## 2. Sisi takeprofit (Charting.com)

- Ticker di platform: `TOWNS/USDT`, exchange BINANCE (`CXBNCE`). Harga platform 0.000837 — sama dengan Bottrade 0.000834.
- Indikator: `smart_money_concepts` (SMC v2), preset Standard.
- **Batas:** host ini tidak punya API key Charting, jadi nilai SMC dihitung ulang dari aturan resmi (swing pivot kiri 50 / kanan 10 bar). Angka di bawah bukan angka resmi platform.

Level kunci (harga acuan 0.000835):

| Level | Harga | Jarak |
|---|---|---|
| PDH (kemarin) | 0.000829 | −0,7% (sudah ditembus) |
| PWH (minggu lalu) = liq BSL | 0.000874 | **+4,67%** |
| PML = liq SSL 1h/4h | 0.000814 | −2,51% |
| PMH | 0.001391 | +66,6% |

Bacaan: harga sudah ambil PDH 0.000829 dan cetak high 0.000845. Likuiditas berikutnya di atas = PWH 0.000874 (+4,67%). Swing pivot terkonfirmasi hanya 22 (15m) / 23 (1h) / 16 (4h), jadi level SMC di TF besar masih sedikit.

## 3. Sisi bottrade-spot — Market Movers

Sumber: `/api/v2/market-movers/live` (evaluated 06:47:46Z, 188 koin eligible).

| Rank | Symbol | Harga | 1h | 4h | 24h |
|---|---|---|---|---|---|
| **1** | **TOWNSUSDT** | 0.000834 | +9,88% | +21,05% | +57,66% |
| 2 | ZECUSDT | 713,9 | +0,39% | −1,15% | +18,37% |
| 3 | INITUSDT | 0.26507 | −0,22% | +0,54% | +14,65% |
| 4 | STRKUSDT | 0.05461 | +0,96% | +0,33% | +14,56% |
| 5 | ALGOUSDT | 0.1068 | −2,47% | −1,84% | +11,72% |

Baris TOWNSUSDT:
- `gainer_rank` = 1, `gainer_state` = `GAINER_STABLE`, `gainer_rank_delta_24h` = 0
- `window_alignment` = `UP_1H_4H_24H` (satu-satunya di Top 5 selain FORMUSDT)
- `quote_volume_1h` = 605.467 USDT
- `gainer_state_1h` dan `gainer_state_4h` = `WINDOW_UNAVAILABLE` (rank 1h/4h null)

Kesimpulan sisi ini: Bottrade **sudah** menangkap TOWNSUSDT sebagai Gainer #1. Tidak ada notifikasi yang keluar untuk itu.

## 4. Sisi bottrade-spot — Riwayat SonarV2

Sumber: `/api/v2/sonar/TOWNSUSDT` (evaluated 06:45:29Z).

Pulse di dalam jendela 07:00–07:49 CET:

| Waktu (CET) | Opportunity | Seq | State | Score | Anchor | Return saat evaluasi |
|---|---|---|---|---|---|---|
| 07:18:07 | MICRO:TOWNSUSDT | 232 | BUILDING | 34 | 0.000812 | +2,83% |
| 07:23:47 | UO-893489fc3bac6a7f1acb | 1 | BUILDING | 34 | 0.000833 | +0,24% |
| 07:33:11 | UO-88d78a169e07dc9ebf29 | 1 | BUILDING | **44** | 0.000835 | 0,00% |
| 07:43:47 | MICRO:TOWNSUSDT | 233 | BUILDING | 36 | — | — |

- Peak: `BUILDING`, skor 44, terdeteksi 06:33:11Z (07:33 CET), anchor 0.000812.
- Evidence: `MICRO_EARLY_ARMED`, `MICRO_PERSISTENCE_UP_5M`, `MICRO_RANK_ACCEL_1M`, `MICRO_RELATIVE_VOLUME_GTE_2X`.
- `row` (kondisi sekarang) = null, `current_top8` = false. Artinya: TOWNSUSDT **pernah** masuk SonarV2 pagi ini, lalu keluar dari daftar Top 8 saat ini.
- Riwayat lama juga ada: pulse MICRO #231 05:43 CET (anchor 0.000735, return +13,6%), dan #224–#230 sejak 22 Desember. Koin ini berulang muncul, bukan kejadian sekali.

## 5. Sisi bottrade-spot — Resistance Break

Sumber: `/api/v2/resistance-break/TOWNSUSDT`.

| TF | State | Resistance | Sentuhan | Close | Break |
|---|---|---|---|---|---|
| 15m | BELOW_RESISTANCE | 0.000829 | 1 | 0.000829 | 0,00% |
| 1h | BELOW_RESISTANCE | 0.000829 | 1 | 0.000735 | −11,34% |
| **4h** | **BREAKOUT** | 0.000654 | 1 | 0.000711 | **+8,72%** |
| 6h | BELOW_RESISTANCE | 0.000771 | 1 | 0.000735 | −4,67% |
| 8h | INSUFFICIENT_HISTORY | — | — | — | — |
| 1d | BELOW_RESISTANCE | 0.000923 | 3 | 0.000639 | −30,79% |

Candle 4h yang break dibuka 06:00Z = **tepat 07:00 CET**. Jadi sinyal breakout 4h muncul di awal jendela, bersamaan dengan lonjakan harga.

## 6. Apa yang terjadi di Bottrade vs yang seharusnya jadi notifikasi

Yang sudah ada di Bottrade:
1. Market Movers: TOWNSUSDT Gainer #1, alignment UP_1H_4H_24H.
2. SonarV2: 4 pulse BUILDING dalam 26 menit, termasuk skor 44.
3. Resistance Break: BREAKOUT 4h pada candle 07:00 CET.

Yang belum ada: satu notifikasi yang menyatukan ketiganya. Sekarang ketiga fakta ini hanya bisa dilihat kalau user membuka halaman dan mencari koinnya sendiri.

## 7. Draft notifikasi yang diinginkan (contoh untuk TOWNSUSDT)

```
[TOWNSUSDT] Breakout 4H + Gainer #1
07:00 CET candle 4H tembus resistance 0.000654 (close 0.000711, +8.7%).
Market Movers: Gainer #1 dari 188 koin — 1h +9.9%, 4h +21.1%, 24h +57.7%,
volume 1h 605rb USDT, alignment UP_1H_4H_24H.
SonarV2: 4 pulse BUILDING sejak 07:18 (skor tertinggi 44, anchor 0.000812).
Level berikutnya (SMC): PWH 0.000874 (+4.7%), support PML 0.000814 (-2.5%).
```

Isi minimum yang disarankan untuk tiap notifikasi:
1. **Pemicu** — jenis sinyal dan TF (breakout 4h / gainer rank 1 / sonar BUILDING).
2. **Harga + level** — harga saat sinyal, level yang ditembus, level berikutnya.
3. **Konfirmasi silang** — apakah Market Movers dan SonarV2 setuju (alignment + jumlah pulse).
4. **Waktu** — timestamp sinyal dalam zona waktu user (CET).
5. **Sumber** — nama indikator dan TF, supaya user bisa cek ulang.

## 8. Batas uji

- Nilai SMC takeprofit dihitung ulang, bukan dari API platform (tidak ada API key Charting di host ini). Angka bisa beda sedikit dari chart asli, terutama OB/FVG yang tidak dihitung di sini.
- Candle dari Binance Spot REST. Jendela 07:00–07:49 CET hanya 10 bar 5m, jadi statistik jendela masih sangat pendek.
- Rank gainer 1h/4h di Market Movers null (`WINDOW_UNAVAILABLE`), jadi kalimat "naik dari rank X ke rank 1" belum bisa dibuat untuk 1h/4h. Hanya rank 24h yang terisi (rank 1, delta 0).
- Tidak ada notifikasi yang benar-benar dikirim. Ini contoh data dan draft teks, bukan bukti pengiriman.
