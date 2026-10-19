# P0 — HHLL Pine C holdout GTC, AMP, EDU dan audit tie/equality (as-of READY)

**Tanggal:** 2026-10-19 (WIB). **Change ID:** \`BS_P0_C_GTC_AMP_EDU_TIE_ASOF_20261019\`.
**Parent:** draft PR #1313 commit \`096346cf4adebd4d82ba41160b0db8099b3818db\`.
**Scope:** validasi tambahan P0 HHLL 5/5 C setelah GMX 27/27 match, **BUKAN** riset Demand/Basing baru dan **BUKAN** perubahan sinyal produksi. Sistem canonical tetap tidak dipromosikan.

## Prinsip, sumber, dan identitas immutabel

SOP analisis utama \`SOP-ANALISIS-CRYPTO-v2.1.md\`: technical/SMC dibaca pada sumber dan timeframe yang tepat; data Binance Spot merupakan sumber utama candle. Referensi REST resmi \`GET /api/v3/klines\` dari [Binance Spot Market Data](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market), dan model sequential/series serta pivot kanan Pine 5/5 dari [TradingView Pine Execution Model](https://www.tradingview.com/pine-script-docs/language/execution-model/) dan [Pivot plotting may be retrospective](https://www.tradingview.com/pine-script-docs/concepts/repainting/). **C yang lolos GMX tidak otomatis lulus simbol lain.**

Dari original frozen R7 READY, dipilih tepat tiga source ID (tanpa post-hoc re-selection):

| Original READY (UTC) | Symbol | Frozen signal ID | Cutoff WIB |
|---|---|---|---|
| 2026-10-15 19:33:34.737932 | GTCUSDT | BSP-d300b5f8c744c2858d2b5b99 | 16 Okt 02:33:34 WIB |
| 2026-10-15 22:21:42.616286 | AMPUSDT | BSP-a5d12c5d728e2790c3c5620d | 16 Okt 05:21:42 WIB |
| 2026-10-15 22:47:48.682852 | EDUUSDT | BSP-a8463610be2db89b46e48f7b | 16 Okt 05:47:48 WIB |

Setiap sumber: **1000 raw Binance Spot public klines 15m**, \`endTime\` original \`ready_at\`; **999 candle lengkap, satu masih membentuk sehingga dikeluarkan**. Binance candle diperiksa 15m kontinu dan \`close_time=open_time+15m-1ms\`. Comparator: \`research/tv_hhll_5x5_pine_state_comparator_v2.py::compare_hhll()\`, tanpa modifikasi rumus atau ambang untuk menyesuaikan data. Jendela output **13 Oktober 2026 00:00 UTC sampai original READY masing-masing**. SHA-256 adalah hasil serialisasi JSON canonical \`json.dumps(raw, separators=(',', ':'))\` atas response klines yang diambil, **bukan** hash dari byte transfer HTTP.

## Hasil faktual BS (BELUM Pine TV)

| Symbol | 15m BS labeled HHLL events | Kandidat extreme \`tie\` dalam 13–15 Okt | Tie tepat pada pivot berlabel BS | Binance source SHA-256 |
|---|---:|---:|---:|---|
| GTCUSDT | **31** | **0** | 0 | \`99a7a8b69dfd1dcdf8dd94d87000606bc8eebe790d5bf5ecc1ddfe75ba1cdd0e\` |
| AMPUSDT | **33** | **16** | 6 | \`1f61b9ca95bb6d0c30720bbb79131c81ffbb59d96ddc3ff944aa843143bd443a\` |
| EDUUSDT | **33** | **19** | 7 | \`97bb683cf3cb0425eae2fd12503776808cec6ff6845f5500eb44c86819bc9c80\` |

Catatan koreksi: angka penelitian awal 4/101/52 untuk GTC/AMP/EDU **bukan** comparable window karena mencakup lebih banyak histori dari 13 Oktober. Jumlah valid untuk jendela Pine Logs yang sama adalah **0/16/19**; selisih bukan perbaikan detector tetapi koreksi keselarasan window analisis. Tidak ada trading precision/winrate inferred.

**Definisi tie:** pada calon pivot bar index \`i\`, \`high[i]\` harus menjadi nilai maksimum pada jendela \`i-5 ... i+5\` dan minimal satu tetangga bernilai high sama (sebaliknya low sama dengan minimum jendela). Tanda \`TIE_CANDIDATE_NOT_TV_VALIDATED\` bukan \`ta.pivothigh()\` yang sudah terbukti lolos; bisa jadi TradingView mengizinkan atau menolak salah satu posisi plateau. Kemunculan pivot berlabel pada posisi calon tie dalam BS **tidak sertifikasi** tie parity. Semua tie diinventaris berdasarkan candle yang telah closed sebelum READY dan di dalam jendela log, termasuk kasus sintetis dua extreme sama dan cutoff yang tidak boleh melihat candle kanan masa depan.

## Script Pine C untuk operator Basic (langsung 3 simbol)

Tiga file di \`research/pine/\` disalin dari kandidat C asli \`bs_p0_hhll_full_history_global_logs_20261019.pine\`, berbeda **hanya** judul indikator, default cutoff timestamp, dan blok observasi \`BS_P0_TIE\` (tidak mengubah \`ph/pl\`, \`hl/zz\`, \`findprevious\`, \`a–e\`, maupun rumus HH/HL/LH/LL). Masing-masing menampilkan:
- \`BS_P0_HHLL\`: label HH/HL/LH/LL, price \`zz\`, \`pivot_open_ms\`, \`confirm_close_ms\`, a–e, lb/rb;
- \`BS_P0_TIE\`: **kandidat** centered extreme dengan equal high/low dari 11 bar, \`raw_pivot_selected=true/false\` sesuai original \`not na(ph/pl)\`, timestamp confirmation, harga, jumlah tetangga sama;
- \`BS_P0_SUMMARY\`: range waktu dan jumlah HHLL events yang tersedia.
- \`ta.highest/ta.lowest\` dievaluasi global **setiap bar**, tidak di dalam conditional, agar tidak menambah warning history; probe tidak mengintervensi keputusan HHLL. Pine TV belum di-compile oleh operator dalam sesi ini.

| File script | Simbol chart | TF | UTC default cutoff | SHA-256 |
|---|---|---|---|---|
| \`bs_p0_c_gtcusdt_15m_tie_capture_20261019.pine\` | \`BINANCE:GTCUSDT\` | 15m | 15 Okt 19:33 | \`b31ae7a8dac0b1e635f1a978a5dc33c917c09377dd2c33ecafea898d537149a9\` |
| \`bs_p0_c_ampusdt_15m_tie_capture_20261019.pine\` | \`BINANCE:AMPUSDT\` | 15m | 15 Okt 22:21 | \`5a311fb6e37c599a3a6fe4af70fac449e57977557a7416d4ffbb2253172048c3\` |
| \`bs_p0_c_eduusdt_15m_tie_capture_20261019.pine\` | \`BINANCE:EDUUSDT\` | 15m | 15 Okt 22:47 | \`a526dc4ef7a1d2d617f993524e6a8dafec05849e74aeec6ab683a5b184732767\` |

Langkah operator: satu per satu copy seluruh script pribadi ke Pine Editor TradingView Basic, **Add to chart** Spot symbol tepat, 15m, lb/rb 5/5, max_lookback 300, default start 13 Okt 00:00 UTC dan cutoff di atas. Open Pine Logs; salin **semua** \`BS_P0_HHLL\`, \`BS_P0_TIE\`, dan \`BS_P0_SUMMARY\` ke TXT/CSV terpisah untuk tiap pair. Kirim warning compiler apa adanya; tidak perlu bayar atau export chart data. Jika log terpotong, loading bar historis tidak cukup, simbol beda, atau summary tidak cocok, jangan sertifikasi parity.

## Apa yang BELUM selesai dan larangan promosi

- **Tidak ada real Pine C/GTC, C/AMP atau C/EDU Logs dari TradingView** pada sesi ini. Tidak ada klaim 31/31 atau 33/33 *TV parity*; jumlah tersebut hanya observasi replay **BS**.
- Perlu verifikasi exact event pair \`(pivot_time, available_at)\`, \`label\`, harga, a–e, plus \`BS_P0_TIE\` untuk kasus equality candidate \`raw_pivot_selected\`. GTC (0 tie) berfungsi sebagai kontrol non-tie; AMP dan EDU sebagai stress equality.
- Periksa consistency Pine source history/warm-up. Log start **bukan** bukti chart memiliki cukup histori 300-bar sebelum cutoff. Tidak ada label \`HH\` baru yang otomatis menjadi status trade atau validasi Entry–SL.
- **Known S2 HHLL canonical XFAIL masih ada**. Sistem produksi tidak berubah; S4 early, S5 S/R20/TL20, R4 tiga ranging, R5–R11 base, existing owner READY/WAIT, Entry/SL/TP/PAPER/Telegram/BE/LIVE/service/scheduler tetap utuh. **NO-GO** untuk canonical promotion; tutup draft PR untuk rollback.

Artefak: \`research/bs_p0_c_gtc_amp_edu_holdout_20261019.py\`, \`research/fixtures/bs_p0_c_gtc_amp_edu_binance_ready_15m_20261019.json\`, tiga file \`.pine\` yang disebut, \`tests/test_bs_p0_c_gtc_amp_edu_holdout_20261019.py\`, dokumen ini, dan \`CHANGELOG.md\`. Tes khusus source/as-of/negative dan dokumen wajib dipastikan lulus terhadap commit PR final.
