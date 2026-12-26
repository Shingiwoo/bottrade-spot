# Laporan Uji Parity — MTF-3-Tier-Cascade, ARBUSDT 1H, Modal $100

- Tanggal uji: 2026-12-26 (UTC)
- Tujuan: membuat uji lokal memakai aturan yang sama dengan takeprofit (Charting.com), lalu menjalankan takeprofit per 5.000 bar sampai menutup 1 tahun penuh.
- Hasil singkat: **belum sama**. Takeprofit untung (+52% dan +170% per jendela), simulasi lokal dengan aturan yang sama rugi (-28% dan -20%). Selisih bukan hanya soal biaya dan cara isi order; ada perbedaan di logika sinyal/exit atau urutan pembacaan konteks.

## 1. Skrip, Instrumen, dan Setting

| Item | Nilai |
|---|---|
| Skrip | `/root/strategy/MTF-3-Tier-Cascade.md` (salinan di `strategies/MTF-3-Tier-Cascade.md`) |
| Ticker takeprofit | `ARB/USDT`, Binance Spot (`CXBNCE`) |
| Timeframe | 1H |
| Periode lokal | 2025-12-24 s.d. 2026-12-24 (UTC) |
| Modal awal | $100 |
| Komisi | 0.0015 per sisi (0.15% per sisi, `Commission(0.0015, Percent)`) |
| Leverage | 1 |
| Intrabar order filter | On Bar Close |
| Market order price | Market Price |
| Parameter | `snr_period=10`, `vol_pump_mult=2.0`, `atr_sl_mult=1.6`, `trail_atr_mult=2.4`, `max_sl_pct=1.8`, `min_sl_pct=0.4`, `cooldown=2` |

Catatan: `SaveScript` takeprofit hanya menerima indikator (bukan strategy), jadi skrip dijalankan dari working copy MCP. Compile dan `runtime_quick` lolos (6 order pada 5.000 bar).

## 2. Batas 5.000 Bar di Takeprofit

- Rentang 1 tahun (`2025-12-24` s.d. `2026-12-24`, ±8.760 bar 1H) ditolak: `Backtest service request failed (PERMISSION_DENIED)`.
- `history_depth=small` dan `large` juga ditolak dengan error yang sama.
- `history_depth=tiny` (sekitar 5.000 bar terakhir, ±197 hari) berhasil.
- Menurut dokumentasi Strategy/Backtesting: data historis dibatasi **5.000 candle di paket Freeroll** (20.000 di All-In). Jadi `PERMISSION_DENIED` berasal dari batas paket, bukan dari skrip.
- Rentang tanggal di bawah 5.000 bar berhasil (contoh `2026-07-01` s.d. `2026-12-24`, ±4.224 bar).

Karena itu 1 tahun dipecah menjadi 2 jendela, masing-masing di bawah 5.000 bar, dengan modal $100 baru di tiap jendela (sama seperti backtest takeprofit per run):

| Jendela | Rentang UTC | Jumlah bar 1H (lokal) |
|---|---|---:|
| W1 | 2025-12-24 00:00 → 2026-07-18 00:00 | 4.927 |
| W2 | 2026-07-18 00:00 → 2026-12-24 00:00 | 3.816 |
| W2b (pembanding lebih panjang) | 2026-07-01 00:00 → 2026-12-24 00:00 | 4.224 |

Jumlah bar lokal sedikit di bawah hitungan kalender (4.944 vs 4.927 untuk W1) karena ada candle yang tidak ada di cache lokal.

## 3. Aturan Takeprofit yang Ditemukan dari Log Order

Dari `recent_orders` dan `recent_trades` takeprofit:

- Order market dibuat pada penutupan bar sinyal dan **terisi pada harga open bar berikutnya**.
  Contoh: order BUY `creation_time 2026-07-03T05:00:00Z`, `avg_fill_price 0.0776` = harga open candle Binance 1H pukul 05:00 UTC.
  Order SELL `creation_time 2026-07-04T06:00:00Z`, `avg_fill_price 0.0803` = harga open candle 06:00 UTC.
- Ukuran posisi memakai 98% kas: `qty = round(cash * 0.98 / close_signal, 4)`.
- Timestamp trade = waktu eksekusi (open bar berikutnya).
- Komisi 0.15% per sisi.

## 4. Model Uji Lokal yang Disamakan

Modul baru `parity.py`, dijalankan lewat `backtest.py parity`:

- Data mulai dingin di awal jendela (tidak ada pemanasan indikator dari sebelum jendela), sama seperti backtest takeprofit.
- Sinyal dihitung pada candle closed; order dieksekusi pada open candle berikutnya.
- `qty = round(cash * 0.98 / close_signal, 4)`; komisi 0.15% per sisi; hanya long; $100 awal.
- Konteks 15m dan 1H dibaca dari candle closed `[1]` (sama dengan port `engine.py`).

Perintah:

```bash
cd /mnt/spot/research/backtest
PY=/opt/bottrade-spot/releases/e82dba912c4107e4db8b9bac3881c5035c913a5d/venv/bin/python

$PY backtest.py parity --strategy MTF-3-Tier-Cascade --symbol ARBUSDT --timeframe 1h \
  --windows 2025-12-24T00:00:00Z,2026-07-18T00:00:00Z,2026-12-24T00:00:00Z
```

Hasil JSON: `results/parity_ARBUSDT_1h_windows.json`.

## 5. Hasil per Jendela

| Jendela | Sumber | Bars | Trades | Win Rate | Final | Return | PF | Max DD | Posisi terbuka |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| W1 2025-12-24 → 2026-07-18 | takeprofit | ±4.722 | 53 | 41.51% | $152.44 | +52.44% | 2.36 | 11.58% | 1 (masih terbuka) |
| W1 | lokal parity | 4.927 | 85 | 32.94% | $72.01 | -27.99% | 0.61 | — | 1 |
| W2 2026-07-18 → 2026-12-24 | takeprofit | ±3.184 | 43 | 48.84% | $269.61 | +169.61% | 4.16 | 10.48% | 0 |
| W2 | lokal parity | 3.816 | 71 | 30.99% | $79.99 | -20.01% | 0.71 | — | 0 |
| W2b 2026-07-01 → 2026-12-24 | takeprofit | ±4.087 | 48 | 50.00% | $305.71 | +205.71% | 4.28 | 10.48% | 0 |
| W2b | lokal parity | 4.224 | 78 | 34.62% | $87.24 | -12.76% | 0.83 | — | 0 |

Detail takeprofit:

- W1: realized PnL +$50.96, unrealized +$1.48, total +$52.44; avg trade 0.455 hari; best +$15.95; worst -$4.87; komisi $18.74; rata-rata win $4.01, rata-rata loss -$1.20.
- W2: realized +$169.61; best +$55.29; worst -$8.78; komisi $28.52; rata-rata win $10.64, rata-rata loss -$2.44.
- W2b: realized +$205.71; total komisi $33.91.

Baseline lokal lama (bukan parity): backtest 20 koin shared wallet, ARB 1H 1 tahun, $100 tetap per trade, biaya 0.30% round-trip: 52 trade, WR 26.92%, PnL -$23.96.

## 6. Temuan Selisih

1. **Arah hasil berlawanan.** Takeprofit untung besar di kedua jendela; lokal parity rugi di semua jendela.
2. **Jumlah trade lokal hampir 2x lipat** (85 vs 53; 71 vs 43). Lokal lebih sering masuk dan lebih sering keluar cepat.
3. **Contoh trade yang sama, exit berbeda.**
   - Entry 2026-07-03 05:00 (sama): lokal keluar 2026-07-03 15:00 (+2.00%); takeprofit keluar 2026-07-04 06:00 (+3.48%).
   - Entry 2026-07-09 03:00 (sama): lokal keluar 2026-07-09 04:00 (+3.41%, 1 bar); takeprofit keluar 2026-07-10 00:00 (+12.76%, 21 bar).
4. **Penyebab pasti belum terbukti**, tetapi kandidat utamanya:
   - Pembacaan series `calc_on` 15m/1H pada `[1]` di platform bisa menunjuk bar yang berbeda 1 langkah dari `ref15 = j15 - 1` di `engine.py`. Ini mengubah kapan `broken_ema50_15m` dan `ema50_15` aktif, sehingga stop trailing dan exit lebih cepat di lokal.
   - Status posisi (`self.trading.position.size`) di platform baru terlihat pada bar setelah fill; urutan update `Var` (`entry_px`, `stop_px`, `init_risk`, `highest_px`) vs waktu fill dapat mengubah kapan stop stage 1 (+0.8R) aktif. Di lokal, stop stage 1 langsung aktif pada bar yang sama dengan sinyal.
   - Perbedaan data candle (jumlah bar lokal 4.927 vs kalender 4.944) dan pembulatan harga/ATR.
5. **Biaya dan fill bukan penyebab utama.** Lokal sudah memakai 0.15%/sisi, 98% kas, dan fill open bar berikutnya; tetap rugi.

## 7. Cara Membuat Lokal Setara (Langkah Berikutnya)

1. Samakan pembacaan konteks: bandingkan waktu sinyal `broken_ema50_15m == 1` dan nilai `sma/ema/atr` antara takeprofit dan lokal pada 200 bar pertama W1. `engine.py` sudah punya opsi `ctx15_offset` (`0` atau `1`); uji kedua nilai lalu pilih yang cocok dengan log order takeprofit.
2. Uji urutan state entry: coba aktifkan stop/exit check mulai bar setelah fill (bukan bar sinyal).
3. Tambah tes otomatis: bandingkan daftar trade lokal vs `recent_trades`/`recent_orders` takeprofit (waktu entry/exit, harga, qty) pada W1. Ulang sampai selisih trade < 5%.
4. Setelah cocok, ulangi `backtest.py parity` per jendela 5.000 bar untuk 1 tahun, lalu gabungkan hasil.
5. Untuk 1 tahun sekali jalan di takeprofit, perlu paket All-In (20.000 candle) atau tetap 2 jendela seperti laporan ini.

## 8. Berkas Terkait

- `/mnt/spot/research/backtest/parity.py` — simulator parity (next-open, cold start, 98% kas).
- `/mnt/spot/research/backtest/backtest.py` — perintah `parity`.
- `/mnt/spot/research/backtest/engine.py` — opsi `ctx15_offset` di `MTFLogic`.
- `/mnt/spot/research/backtest/results/parity_ARBUSDT_1h_windows.json` — hasil lokal per jendela.
- `/mnt/spot/research/backtest/strategies/MTF-3-Tier-Cascade.md` — skrip yang dijalankan.
- `/root/strategy/MTF-3-Tier-Cascade.md` — sumber asli.
