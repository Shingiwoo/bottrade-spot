# Institutional ETF Flow Radar — Perbandingan IBIT vs Semua ETF

Status: Research / presentation-only. Change: ETF_DUAL_PERIOD_COMPARISON_20261023.

## Mengapa angka sebelumnya berbeda
- BlackRock IBIT hanya satu issuer, sedangkan All ETFs mencakup 12 issuer dalam tabel Farside Investors.
- 1D = hari perdagangan terbaru; 5D/15D = 5/15 hari perdagangan (bukan hari kalender).
- Nilai juta USD, bukan jumlah BTC. BTCFundFlows merupakan link pembanding, bukan validasi otomatis atas unit/tanggal/metodenya.

## Model
- Read model etf_flow_radar.py memverifikasi hash immutable sebelum menghitung snapshot.period_comparison untuk 1d, 5d, 15d. Masing-masing memuat ibit_net_usdm, all_etf_net_usdm, non_ibit_net_usdm, tanggal pertama/akhir dan jumlah hari perdagangan.
- Perhitungan hanya dari history_15d hash-verified, lengkap dan konsisten dengan agregat 1D/5D/15D. Inkonsistensi mengembalikan UNAVAILABLE, tanpa angka buatan.
- Field pembanding hanya transient di respons GET, tidak ditulis ke evidence/pointer dan tidak mengubah hash atau timer.
- UI /macro dan modal Live Monitor: tabel 3x2 dengan tanda +/− dan warna; status STALE, DEGRADED dan SOURCE_VALIDATED tetap ditampilkan.
- Tidak mengubah M1/M2/M3/M7 atau trading/READY/BE/PAPER/LIVE.

## Validasi angka Farside 22 Oktober 2026 (US$ juta)
| Periode | IBIT | Semua ETF | Selain IBIT |
|---|---:|---:|---:|
| 1D, 22 Okt | -254.1 | -635.6 | -381.5 |
| 5D, 16–22 Okt | +604.2 | +356.7 | -247.5 |
| 15D, 2–22 Okt | +669.9 | -278.3 | -948.2 |

IBIT 15D positif, tetapi total seluruh ETF 15D negatif. Tidak berarti akumulasi institusional luas.
