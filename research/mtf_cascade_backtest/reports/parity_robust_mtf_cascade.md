# Laporan Paritas + Uji Robust — MTF-3-Tier-Cascade

Tanggal: 2026-12-26 (UTC). Semua pekerjaan di `/mnt/spot/research/backtest`. Repo produksi, service, timer, dan config tidak diubah. Parameter strategi tidak diubah.

## Versi strategi (diff)

- Target: `/root/strategy/MTF-3-Tier-Cascade.md`.
- Salinan lokal: `strategies/MTF-3-Tier-Cascade.md`.
- `diff -q /root/strategy/MTF-3-Tier-Cascade.md strategies/MTF-3-Tier-Cascade.md` → identik (exit 0).
- Judul `@strategy` di file Cascade: `MTF 3-Tier Trend-Rider v2 (Wide Trail + Impulse)`. Jadi versi "v2 Wide Trail + Impulse" adalah file Cascade itu sendiri.
- File `/root/strategy/MTF-3-Tier-Trend-v2.md` adalah varian lain (`MTF 3-Tier Trend & Impulse Pump Rider`). Beda utama:
  - tanpa `broken_ema50_15m` dan `ema21/ema50_15m` di tuple output `Mtf15M`;
  - `calc()` hanya mengembalikan 5 nilai (bukan 7);
  - tidak ada konteks `ema21_15m/ema50_15m` eksplisit;
  - nama dan isi sinyal berbeda (lihat diff lengkap di output perintah diff).

Perintah:
```
cd /mnt/spot/research/backtest
diff -q /root/strategy/MTF-3-Tier-Cascade.md strategies/MTF-3-Tier-Cascade.md
diff /root/strategy/MTF-3-Tier-Cascade.md /root/strategy/MTF-3-Tier-Trend-v2.md | head -40
```

---

## TAHAP 1 — Paritas ARBUSDT 1H vs TakeProfit (`history_depth=tiny`)

### Perintah

- TakeProfit run (MCP): `Charting_RunBacktest(ticker="ARBUSDT", exchange_code="BINANCE", script_id="f073a022-a19e-4f16-ba26-4e042aabd68a", timeframe_count=1, timeframe_unit="HOUR", history_depth="tiny")`.
  - `indicator_instance_id=eb28d05f-7527-4bbf-9c92-5da365661612`
  - 58 trade diunduh penuh (pagination) → `results/tp_arbusdt_1h_tiny.json`.
  - Window `tiny`: 5000 bar terakhir berakhir 2026-12-26T12:00Z → bar pertama 2026-06-01T05:00Z.
- Cache lokal ARB: `cache/ARBUSDT_1h.npz` dan `cache/ARBUSDT_15m.npz`, berakhir 2026-12-24T16:00Z (1H open_time terakhir 15:00Z).
- Verifikasi lokal:
```
cd /mnt/spot/research/backtest
PY=/opt/bottrade-spot/releases/e82dba912c4107e4db8b9bac3881c5035c913a5d/venv/bin/python
$PY tahap1_parity.py
```
- Hasil JSON: `results/tahap1_parity.json`.

### Temuan aturan eksekusi TakeProfit (empiris)

- Konteks 15m = candle open_time **T-15m**; konteks 1H = open_time **T-1h**.
- Sinyal dihitung pada bar 1H open_time **T**.
- Order terisi di **open bar T** (same bar), bukan open T+1h. Qty dihitung dari `close[T]`.
  - Contoh: entry 2026-07-03T05:00, fill 0.0776 = open bar 05:00, qty 1235.407 = `round(cash*0.98/close[05:00]=0.0781,4)`.
- Aturan literal tugas (fill di open T+1h) memberi **0/57 entry-time match dan 0/56 exit-time match**.
- Jadi model paritas yang dipakai: `ctx15=prev_open`, `ctx1h=prev`, entry & exit same-bar open, tanpa stop/trailing, tanpa cooldown, exit hanya saat `broken_ema50_15m == 1.0`.

### Hasil paritas (rentang yang bisa dibandingkan)

| Item | TakeProfit | Lokal | Cocok |
|---|---:|---:|---:|
| Entry dalam data lokal (≤ 2026-12-24T16:00Z) | 57 | 57 (56 closed + 1 open) | **57/57 (100%)** |
| Exit dalam data lokal (≤ 2026-12-24T16:00Z) | 56 | 56 | **56/56 (100%)** |

- Trade TP #57: entry 2026-12-24T07:00, exit 2026-12-24T18:00 (di luar cache lokal).
- Trade TP #58: entry 2026-12-25T09:00, exit 2026-12-25T14:00 (di luar cache lokal).
- **Bar pertama berbeda: tidak ada** pada rentang yang bisa dibandingkan.
- Final equity lokal (data s.d. 16:00) = $309.82 vs TP $302.7652. Selisih karena data lokal berakhir lebih awal (exit #57 dan trade #58 di luar cache) dan pembulatan.

### Cek nilai indikator (contoh bar sinyal/exit)

| Bar (UTC) | Fungsi | close | EMA21 15m | EMA50 15m | status 1H (`bull_1h`) | S1 15m | ATR | `broken_ema50_15m` |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 2026-06-11T18:00Z | entry #1 | 0.0830 | 0.080969 | 0.080574 | 1.0 | 0.0800 | 0.001450 | 0.0 |
| 2026-06-12T06:00Z | exit #1 | 0.0820 | 0.083371 | 0.083017 | 1.0 | 0.0825 | 0.001156 | 1.0 |
| 2026-07-03T05:00Z | entry | 0.0781 | 0.077654 | 0.077626 | 1.0 | 0.0764 | 0.000885 | 0.0 |

Nilai bar lain cocok secara tidak langsung karena semua 57 entry time, 56 exit time, dan harga fill cocok. Nilai per bar di dalam TakeProfit tidak bisa diekspor langsung.

### Warm-up dan stop

- Cold start lokal pada 2026-06-01T05:00 cocok dengan window TP `tiny`.
- Warm-up indikator: EMA21/EMA50 1H butuh 50 bar 1H (~50 jam); EMA21/EMA50 15m butuh 50 bar 15m (12,5 jam); `S1` (pivot, `snr=10`) butuh 20 bar 15m (5 jam); ATR/RSI/vol_sma ~14–20 bar.
- Sinyal pertama lokal dan TP sama: 2026-06-11T18:00Z.
- **Stop tidak pernah mulai aktif** di run TP `tiny`. State `Var` (`stop_px`, `entry_px`, `init_risk`, `highest_px`, `cool`) tidak persisten antar bar (reset tiap bar). Akibatnya stop/trailing tidak aktif dan cooldown tidak aktif. Semua exit (56/56 yang bisa dibandingkan) terjadi tepat pada bar `broken_ema50_15m == 1.0`.

### Status TAHAP 1: **LULUS** (≥95% syarat terpenuhi; 100% entry dan 100% exit pada rentang yang bisa dibandingkan)

---

## TAHAP 2 — Uji setahun, 20 koin dari volume awal periode

### Pemilihan koin (volume AWAL periode)

- Kandidat: 517 pair USDT spot Binance; filter: exclude stablecoin, tokenized stock, BTC/ETH, leveraged token.
- Volume awal = total `quote_volume` pada 7 candle harian pertama periode: 2025-12-24T16:00Z s.d. 2025-12-31T16:00Z.
- Syarat data: punya data penuh setahun (2025-12-24 s.d. 2026-12-24) dan masih trading.
- 366 kandidat lolos cakupan; diambil 20 teratas.

| # | Koin | Volume awal 7 hari |
|---:|---|---:|
| 1 | SOLUSDT | 2245.9M |
| 2 | ZECUSDT | 1239.0M |
| 3 | XRPUSDT | 666.8M |
| 4 | BNBUSDT | 617.0M |
| 5 | DOGEUSDT | 441.7M |
| 6 | PAXGUSDT | 312.1M |
| 7 | ADAUSDT | 278.4M |
| 8 | TRXUSDT | 275.7M |
| 9 | SUIUSDT | 256.4M |
| 10 | BCHUSDT | 234.4M |
| 11 | ATUSDT | 233.5M |
| 12 | UNIUSDT | 194.8M |
| 13 | AVAXUSDT | 182.7M |
| 14 | ZBTUSDT | 173.7M |
| 15 | ASTERUSDT | 154.6M |
| 16 | LINKUSDT | 146.8M |
| 17 | XPLUSDT | 144.0M |
| 18 | BROCCOLI714USDT | 137.0M |
| 19 | FLOWUSDT | 130.7M |
| 20 | LTCUSDT | 130.2M |

### Perintah

```
cd /mnt/spot/research/backtest
PY=/opt/bottrade-spot/releases/e82dba912c4107e4db8b9bac3881c5035c913a5d/venv/bin/python
$PY build_start_universe.py 20
$PY parity_year.py --cache cache_start --ctx15 prev_open --runs 300 \
    --label "Tahap 2 (15m T-15m)" --out-json results/tahap2_prev_open.json
```

Data: `cache_start/` (20 koin × 1h=8760 bar dan 15m=35040 bar, 2025-12-24T16:00Z s.d. 2026-12-24T16:00Z, cold start).

Model: paritas Tahap 1 (`ctx15 = T-15m`, `ctx1h = T-1h`, fill open bar T, tanpa stop/cooldown, exit `broken_ema50_15m==1`). Biaya: **fee 0,15%/sisi + slippage 0,05%/sisi**. Tiap koin modal $100 (total $2000), satu posisi, all-in 98% cash, compounding.

### Hasil portfolio (20 koin, 1 tahun)

| Metrik | Nilai |
|---|---:|
| Modal awal | $2.000,00 |
| Equity akhir | $5.634,18 |
| Total return | **+181,71%** |
| Profit factor | **2,301** |
| Win rate | 39,27% |
| Jumlah trade | 2.330 |
| Max drawdown | **-14,80%** |
| Median return per koin | **+89,35%** |
| Buy & hold (rata-rata, raw) | -39,89% |
| Buy & hold (setelah biaya) | -40,13% |

Tanpa 5 trade terbaik:
- Basis daftar trade (buang 5 trade ber-PnL tertinggi): PF **2,017**, net PnL $2.783,07 / modal $2.000 = **+139,15%**, win rate 39,14%, 2.325 trade.
- Basis rerun-skip (skip 5 entry bar terbaik lalu jalankan ulang): PF 2,188, return **+163,22%**, max DD -14,80%, 2.329 trade.

5 trade terbaik: ZECUSDT 2026-08-21 (+$189,34), ZECUSDT 2026-12-03 (+$188,30), BROCCOLI714USDT 2026-09-24 (+$151,05), ZECUSDT 2026-09-05 (+$140,48), BROCCOLI714USDT 2026-09-22 (+$108,83). Total 5 trade = $777,99.

### Hasil per bulan (portfolio, 2026)

| Bulan | Return |
|---|---:|
| 2026-01 | +8,79% |
| 2026-02 | +7,48% |
| 2026-03 | +10,16% |
| 2026-04 | +9,57% |
| 2026-05 | +7,13% |
| 2026-06 | +7,54% |
| 2026-07 | +12,63% |
| 2026-08 | +17,72% |
| 2026-09 | +24,11% |
| 2026-10 | -3,63% |
| 2026-11 | +0,41% |
| 2026-12 | +3,60% |

(Desember 2025 parsial tidak dihitung sebagai bulan penuh; return total tetap mencakupnya.)

### Hasil per koin

| Koin | Trade | WR | PF | Return | Max DD | Buy&Hold |
|---|---:|---:|---:|---:|---:|---:|
| ZECUSDT | 130 | 53,08% | 4,206 | +1190,43% | -14,52% | +74,77% |
| BROCCOLI714USDT | 134 | 40,30% | 2,095 | +612,28% | -72,27% | +4,76% |
| ZBTUSDT | 121 | 45,45% | 2,431 | +348,27% | -27,94% | -42,75% |
| UNIUSDT | 134 | 39,55% | 2,465 | +295,85% | -15,91% | -22,26% |
| FLOWUSDT | 107 | 38,32% | 2,390 | +201,80% | -17,05% | -92,55% |
| XPLUSDT | 118 | 39,83% | 1,949 | +174,75% | -28,98% | -80,02% |
| XRPUSDT | 104 | 42,31% | 2,677 | +143,64% | -10,66% | -55,99% |
| SUIUSDT | 111 | 38,74% | 2,149 | +126,77% | -12,72% | -58,17% |
| LINKUSDT | 129 | 41,86% | 2,296 | +116,94% | -10,25% | -34,00% |
| DOGEUSDT | 111 | 36,94% | 1,975 | +97,21% | -18,31% | -60,35% |
| ADAUSDT | 105 | 43,81% | 2,045 | +81,50% | -9,80% | -62,65% |
| BCHUSDT | 113 | 38,05% | 1,828 | +72,95% | -15,32% | -67,20% |
| SOLUSDT | 135 | 39,26% | 1,699 | +67,25% | -13,98% | -49,99% |
| AVAXUSDT | 119 | 39,50% | 1,749 | +64,70% | -14,16% | -49,42% |
| LTCUSDT | 114 | 42,11% | 2,071 | +63,41% | -11,60% | -44,32% |
| BNBUSDT | 123 | 37,40% | 1,386 | +20,05% | -9,02% | -44,54% |
| TRXUSDT | 56 | 41,07% | 1,045 | +0,62% | -9,89% | +1,70% |
| ASTERUSDT | 141 | 31,21% | 0,924 | -5,86% | -26,20% | -40,59% |
| PAXGUSDT | 96 | 25,00% | 0,743 | -9,55% | -13,85% | -19,28% |
| ATUSDT | 129 | 31,01% | 0,753 | -28,81% | -38,62% | -55,04% |

17 dari 20 koin positif. Beberapa koin masih punya posisi terbuka di akhir data (ditandai ke close terakhir).

### Kontrol entry acak (exit sama) — 300 ulangan

| Metrik | Nilai |
|---|---:|
| Ulangan | 300 |
| Return rata-rata | -0,53% |
| Return median | -0,58% |
| Persentil 5 | -2,19% |
| Persentil 95 | +1,30% |
| Return maksimum | +5,31% |
| PF median | 0,88 |
| PF persentil 95 | 1,29 |
| Posisi strategi vs ulangan | **lebih baik dari 100% ulangan** |

Kontrol: entry di bar acak seragam, jumlah trade per koin disamakan dengan strategi, exit pertama pada `broken_ema50_15m == 1` (same-bar open), biaya sama.

### Status TAHAP 2: **LULUS**

- PF 2,301 ≥ 1,2: **YA**
- Median return per koin +89,35% > 0: **YA**
- Lebih baik dari 95% ulangan entry acak (+1,30%): **YA**

---

## TAHAP 3 — Konteks 15m paling segar (open_time = T + 45 menit)

### Perintah

```
cd /mnt/spot/research/backtest
$PY parity_year.py --cache cache_start --ctx15 fresh --runs 300 \
    --label "Tahap 3 (15m T+45m)" --out-json results/tahap3_fresh.json
```

Konteks 15m = candle open_time `T+45m`; konteks 1H tetap `T-1h`; model lain sama dengan Tahap 2.

### Hasil

| Metrik | Tahap 2 (T-15m) | Tahap 3 (T+45m) | Selisih |
|---|---:|---:|---:|
| Total return | +181,71% | +8498,29% | +8316,58 poin |
| Equity akhir ($2000) | $5.634,18 | $171.965,81 | +$166.331,63 |
| Profit factor | 2,301 | 33,130 | +30,829 |
| Win rate | 39,27% | 68,76% | +29,49 poin |
| Jumlah trade | 2.330 | 3.713 | +1.383 |
| Max DD | -14,80% | -3,64% | +11,16 poin |
| Median return per koin | +89,35% | +797,21% | +707,86 poin |
| Tanpa 5 trade terbaik (daftar trade) | PF 2,017; +139,15% | PF 24,785; +6155,73% | — |
| Random p95 | +1,30% | +5,77% | +4,47 poin |
| Lebih baik dari 95% random | YA (100%) | YA (100%) | — |

Tahap 3 memenuhi ambang angka yang sama (PF ≥1,2; median koin >0; >95% random), tetapi **hasil ini tidak valid sebagai bukti strategi**.

### Peringatan lookahead

Pada model eksekusi paritas (fill di open bar T), konteks 15m dengan `open_time = T+45m` adalah candle 15m yang baru close pada T+1h, yaitu **1 jam setelah fill entry**. Jadi konteks ini memasukkan data masa depan relatif terhadap eksekusi. Return Tahap 3 sangat didominasi oleh ini (BROCCOLI714USDT saja +96.804%; lima trade terbesar semuanya dari koin tsb).

- Jika aturan tugas (fill di open T+1h) yang dipakai, konteks T+45m memang kausal, tetapi model itu gagal paritas Tahap 1 (0/57 entry-time, 0/56 exit-time cocok dengan TakeProfit).
- Sesuai instruksi: **tidak memilih varian terbaik lalu menyebutnya valid**. Tahap 2 adalah model paritas terverifikasi. Tahap 3 hanya dilaporkan sebagai uji sensitivitas dan ditandai **tidak valid** karena lookahead.

---

## Yang belum terverifikasi

1. Nilai indikator per bar di dalam TakeProfit tidak bisa diekspor langsung; paritas dibuktikan lewat 57 entry, 56 exit, harga fill, dan qty, bukan dump indikator dari TP.
2. Dua trade TP terakhir (exit 2026-12-24T18:00 dan trade 2026-12-25T09:00→14:00) di luar cache lokal (berakhir 2026-12-24T16:00), jadi tidak dibandingkan.
3. Perilaku reset state `Var` TakeProfit disimpulkan dari output (stop/cooldown tidak pernah aktif), bukan dari membaca source TakeProfit.
4. Model paritas memakai cold start di awal periode (tanpa data pemanasan dari sebelumnya); belum diuji pada eksekusi live/paper atau data dengan gap besar.
5. Ukuran fill mengasumsikan selalu penuh di open candle dengan slippage tetap 0,05%/sisi; dampak pasar, spread, dan batas likuiditas tidak dimodelkan.
6. Fill di open bar T memakai `close[T]` untuk sizing (perilaku TakeProfit). Ini non-kausal untuk trading nyata dan bisa menguntungkan hasil; belum diuji versi kausal (sizing pakai close T-1h, fill T+1h).
7. Kontrol entry acak memakai 300 ulangan, jumlah trade per koin sama, entry bar acak seragam; bukan uji random yang menyeluruh untuk semua konfigurasi.
8. Universe mengecualikan BTC/ETH, stablecoin, tokenized stock, dan leveraged token mengikuti konvensi proyek; dampak jika BTC/ETH dimasukkan belum diuji.
9. Hasil "tanpa 5 trade terbaik" dihitung dua cara (buang dari daftar trade dan rerun-skip); keduanya dilaporkan, bukan dipilih salah satu sebagai satu-satunya angka resmi.
10. Tahap 3 tidak valid karena lookahead 1 jam pada model eksekusi same-bar-open; angka +8498% tidak boleh dipakai sebagai klaim performa.

## File hasil

- `results/tp_arbusdt_1h_tiny.json` — 58 trade TakeProfit tiny ARBUSDT 1H + metrik.
- `results/tahap1_parity.json` — hasil cek paritas Tahap 1.
- `results/tahap2_prev_open.json` — hasil Tahap 2 (20 koin, konteks T-15m, 300 ulangan acak).
- `results/tahap3_fresh.json` — hasil Tahap 3 (20 koin, konteks T+45m, 300 ulangan acak).
- `cache_start/` — data 1h/15m 20 koin hasil seleksi volume awal periode + `metadata.json`.
- `build_start_universe.py`, `parity_year.py`, `tahap1_parity.py`, `parity_probe.py` — script yang dijalankan.
