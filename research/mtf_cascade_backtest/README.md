# Backtest 20 Koin — Satu Aplikasi

Semua bahan backtest 20 koin (engine, cache data, strategi, laporan, hasil analisis) ada di satu tempat: `/mnt/spot/research/backtest/`.

Non-produksi. Tidak menyentuh order, state paper, atau rilis `/opt/bottrade-spot`.

## Struktur

| Path | Isi |
|---|---|
| `backtest.py` | CLI utama. Satu pintu untuk semua perintah. |
| `engine.py` | Mesin simulasi (shared wallet $1,000, $100 per entry, max 10 posisi, 1 posisi/koin, max 1 tahun data). |
| `mtf_report.py` | Laporan gabungan 2 strategi MTF (Trend-v2 & Cascade) x 4 TF. |
| `per_coin.py` | Analisis per koin untuk satu strategi (trades, WR, PF, expectancy, per TF). |
| `parity.py` | Simulasi lokal dengan aturan takeprofit (cold start, fill open bar berikutnya, 98% kas, fee 0.15%/sisi), dipecah per jendela 5000 bar. |
| `ranking.py` | Peringkat 24 skenario dari `reports/bt_*_1y.md`. |
| `cache_builder.py` | Unduh ulang top-20 koin Binance Spot x 365 hari (15m, 30m, 45m, 1h). |
| `strategies/` | 8 file strategi (salinan dari `/root/strategy/`). |
| `cache/` | Data candle closed 20 koin x 4 TF (`*.npz` + `metadata.json`), ~55 MB. |
| `reports/` | Semua laporan backtest dan peringkat. |
| `results/` | Hasil analisis per koin dalam JSON. |
| `logs/` | Log run lama. |

## Python

Pakai venv yang punya numpy:

```
PY=/opt/bottrade-spot/releases/e82dba912c4107e4db8b9bac3881c5035c913a5d/venv/bin/python
```

## Perintah

Jalankan dari `/mnt/spot/research/backtest/`.

```bash
# Backtest satu strategi (4 TF default) -> reports/bt_<nama>_1y.md
$PY backtest.py run --strategy MTF-3-Tier-Cascade

# Subset TF / koin (cepat, untuk uji)
$PY backtest.py run --strategy Confluence-Scalper --timeframes 1h --symbols SOLUSDT,ARBUSDT

# Backtest semua strategi di strategies/ (masing-masing 4 TF)
$PY backtest.py run-all

# Laporan gabungan 2 MTF -> reports/bt_mtf_2strategies_1y.md
$PY backtest.py mtf

# Analisis per koin -> results/<nama>_per_coin.json + tabel di layar
$PY backtest.py per-coin --strategy MTF-3-Tier-Cascade

# Uji parity gaya takeprofit per jendela 5000 bar (ARB 1H, $100) -> results/parity_*.json
$PY backtest.py parity --strategy MTF-3-Tier-Cascade --symbol ARBUSDT --timeframe 1h \
  --windows 2025-12-24T00:00:00Z,2026-07-18T00:00:00Z,2026-12-24T00:00:00Z

# Peringkat 24 skenario -> reports/bt_final_ranking_6strategies.md
$PY backtest.py ranking

# Unduh ulang cache 20 koin 365 hari (butuh internet, ~1-2 menit)
$PY backtest.py build-cache
```

Nama strategi bisa nama file di `strategies/` (dengan atau tanpa `.md`) atau path penuh.

## Asumsi Simulasi

- Data: Binance Spot USDT, top-20 volume, 365 hari, candle CLOSED saja (2025-12-24 s.d. 2026-12-24 UTC).
- Koin: SOL, XRP, ZEC, HYPE, BNB, ENA, DOGE, NEAR, STRK, TRX, WLD, PUMP, UNI, PEPE, ADA, LTC, SUI, HOME, LINK, ARB.
- Wallet bersama $1,000; $100 per entry; max 10 posisi; max 1 posisi per koin.
- Biaya: 0.30% round-trip (0.20% fee + 0.10% slippage) untuk laporan MTF. Laporan 6 strategi lama: 0.20% round-trip (0.10% per sisi). Tidak setara untuk perbandingan langsung.
- Anti-repaint MTF: konteks 1H/15m dibaca pada candle closed `[1]`; indikator TF eksekusi pada candle closed `[0]`.
- 45m diturunkan dari agregasi 3 candle 15m.

## Hasil Terbaru (ringkas)

Terbaik per strategi dari 20 koin:

| Strategi | TF terbaik | Return | PF | Trades | WR |
|---|---|---:|---:|---:|---:|
| Confluence-Scalper | 1H | +10.77% | 1.16 | 777 | 32.8% |
| Consistent-Scalper-45m-1h | 1H | +6.71% | 1.06 | 800 | 37.4% |
| Multi-Coin-Day-Trader-1H | 1H | +6.10% | 1.06 | 511 | 31.5% |
| Volatility-Breakout | 45M | -0.50% | 0.70 | 21 | 33.3% |
| s3-Balanced-Freq | 1H | -1.37% | 1.00 | 1941 | 33.0% |
| Smarter-SnR-BreakUpper | 1H | -64.09% | 0.42 | 730 | 31.0% |
| MTF-3-Tier-Trend-v2 | 1H | -90.02% | 0.24 | 1408 | 21.0% |
| MTF-3-Tier-Cascade | 15M | -90.02% | 0.32 | 1685 | 26.4% |

MTF-3-Tier-Cascade: rugi di semua 20 koin. Relatif terbaik: ARBUSDT (PF 0.52, WR 31%, 45M hampir impas -$7.68) dan TRXUSDT (rugi terkecil -$38.62). Detail per koin ada di `results/MTF-3-Tier-Cascade_per_coin.json` dan `reports/bt_mtf_2strategies_1y.md`.

Catatan: `HYPEUSDT` 0 trade karena data baru mulai Sep 2026 dan kas bersama sudah di bawah $100 saat itu (sinyal ada, tapi tidak bisa buka posisi).

## Sumber Asli

- Salinan laporan lama: `/mnt/spot/research/ops_audit_receipts/agent/hasiltest/lama/`.
- Laporan MTF asli: `/mnt/spot/research/ops_audit_receipts/agent/bt_mtf_2strategies_1y.md`.
- File strategi asli: `/root/strategy/`.
- `/tmp/bt_cache_20coins` sekarang symlink ke `cache/` agar skrip lama tetap jalan. Data asli ada di `cache/`, bukan di `/tmp`.
