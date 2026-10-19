# BS P0 — Validasi log TradingView nyata A/B/C dan replay HHLL 5/5 GMX 15m

**Tanggal:** 19 Oktober 2026 WIB. **Change ID:** \`BS_P0_REAL_TV_PINE_ABC_GMX15M_REPLAY_20261019\`.
**Base:** Draft PR #1311, commit \`d53384e691ca5008e0a738b128fa33abc9e898ea\`.
**Status:** bukti independen per-market **GMXUSDT Spot 15M**, as-of original READY \`2026-10-15T12:42:59.164721Z\`; **belum tersertifikasi universal, no production promotion**.

## Input aktual dan integritas

Operator mengirim **lima file**: CSV Pine Logs A/B/C dan transkrip compiler A/B, serta secara eksplisit menyatakan **script C tidak menghasilkan warning/error**. Baseline original user Pine \`HH & LL Scalper (v6) + Toggles\` dari upload sebelumnya tersedia dan dibandingkan langsung. Hasil compiler C dinyatakan **berdasarkan laporan operator**—tidak ada tangkapan compiler C yang diperiksa secara independen. Tidak mengarang screenshot atau hasil Pine.

Seluruh event di-parse dari file asli pengguna, per file SHA-256:
- Original baseline 15 events: \`3ef12e60c62fac94aa30a7e450de0f50c254a52950206668d5c14e44b8bbb7ec\`
- A (\`P0_SHADOW_ONLY\`) 15 events: \`474ceaae9c02479d7b4dcbd0b30b108d85c3a11388f0a7032f3ae1a0f1e4917b\`
- B (\`P0_VALUEWHEN_GLOBAL\`) 27 events: \`c0b76274bfe469219a4c72555e6d0d7d15c390d82b3253e49898818d1717b8f3\`
- C (\`P0_FULL_HISTORY_GLOBAL\`) 27 events: \`3ea14687678ada75148a5834cddc0324bc4a7718e61c9c17425e7b8fd7f51e91\`

Bukti Binance Spot publik: \`GET /api/v3/klines\`, symbol \`GMXUSDT\`, interval \`15m\`, \`endTime\` original READY T0, \`limit=1000\` (original raw kline JSON SHA-256 \`cf9d714b8e08b39d680d02a52510a6403fc4c81ed1b4369833f6b7fad51ef154\`). Hanya candle \`close_time <= original T0\` digunakan; candle 12:30 UTC sudah closed, 12:45 UTC belum. Replay memakai \`research/tv_hhll_5x5_pine_state_comparator_v2.py::compare_hhll()\` yang sudah ada **tanpa fitting terhadap log**.

Semua event Pine memiliki \`confirm_index−pivot_index=5\`, \`confirm_close_ms−pivot_open_ms=6×15m\`, \`confirm_close_ms−binance_close_ms=1ms\`, \`a=price\`, dan \`binance_close_ms<=T0\`. Summary count Pine cocok dengan jumlah event hasil parsing.

### Perbedaan empat versi

| Sumber | HH | HL | LH | LL | Total event |
|---|---:|---:|---:|---:|---:|
| Pine original | 2 | 3 | 4 | 6 | **15** |
| Pine A — perbaiki shadow \`fp1–4\` saja | 2 | 3 | 4 | 6 | **15** |
| Pine B — A + global \`ta.valuewhen()\` | 6 | 7 | 7 | 7 | **27** |
| Pine C — B + global \`findprevious()\` | 6 | 7 | 7 | 7 | **27** |
| BS reference research comparator pada Binance frozen cutoff | 6 | 7 | 7 | 7 | **27** |

**Original → A:** 15/15 event **identik** pada label, harga, pivot, waktu konfirmasi dan semua \`a–e\`. Shadow peringatan A bukan penyebab selisih 15 vs 27 dalam sampel ini.

**A → B:** 12 additional labeled events dan **5 perubahan label** pada pivot identik:
- 13 Okt 2026 08:00 UTC, 8.61: \`LH → HH\`
- 14 Okt 2026 01:00 UTC, 8.56: \`HL → LL\`
- 14 Okt 2026 06:15 UTC, 8.70: \`LH → HH\`
- 14 Okt 2026 08:00 UTC, 8.85: \`LH → HH\`
- 14 Okt 2026 21:30 UTC, 8.54: \`LH → HH\`

Selain lima label tersebut, nilai b/c/d/e banyak berubah pada pivot lainnya; output \`ta.valuewhen()\` dalam expression conditional terbukti **berkaitan langsung dengan selisih** pada sampel, meskipun belum divalidasi bahwa B/C lebih tepat secara ekonomi.

**B → C:** **27/27 identik pada label, harga, pivot_time, available_at dan kelima nilai a–e**. Mengubah lokasi pemanggilan \`findprevious()\` menghilangkan warning terakhir menurut laporan operator, tetapi tidak mengubah keluaran 27 event sampel ini.

**C → komparator BS:** **27/27 event cocok persis** pada label HH/HL/LH/LL, harga, pivot_time, \`available_at\` (Binance close_ms), dan nilai a/b/c/d/e. Tidak ada event Pine-only, BS-only atau perubahan klasifikasi. Penting: komparator BS memang mengimplementasikan interpretasi historis yang konsisten; ini berarti **paritas pada satu cohort/TF/source/window**, bukan validasi universal script Pine asli ataupun akurasi trading.

## Artefak, test, batasan, dan keputusan

- \`research/fixtures/bs_p0_real_pine_abc_gmx15m_evidence_20261019.json\`: receipt dari CSV asli dengan empat source SHA, summary per cohort, 15 baseline/A normalized events, 27 normalized events B/C, 27 hasil komparator BS yang **direplay terpisah menggunakan raw Binance**, dan perubahan A→B. File mentah operator tidak disalin ke Git; diverifikasi dari upload asli yang tersimpan terpisah pada host riset.
- \`tests/test_bs_p0_real_gmx_pine_abc_evidence_20261019.py\`: delapan uji positif/negatif pada source SHA, identitas dan cutoff, base==A, 12 tambahan+5 relabel, B==C, 27/27 exact BS comparator parity, waktu causal, no-new-veto/no-certification.
- \`CHANGELOG.md\` diperbarui. Test regresi dan governance/doc-sync dicek pada commit PR final.

**Tidak boleh disimpulkan:** C adalah solusi universal semua pair/TF; script Pine C sudah benar secara semantik untuk semua tie/equality; 27 event menambah profit; 12 additional event wajib dimasukkan ke READY; semua HHLL 5/5 Pine original di semua chart cocok BS; warning hilang berarti outcome membaik; atau S2 known XFAIL sudah hilang. Perlu independent symbol/TF holdout (GTC, AMP, EDU) dan uji equality/tie + warm-up coverage serta tidak ada post-cutoff data untuk klaim lebih luas.

**Keputusan:** **C sebagai kandidat referensi Pine yang konsisten (RESEARCH_ONLY)** untuk validasi berikutnya. **Tidak mengubah source produksi** \`screener_v33/smc.py\`, owner entry/READY/WAIT, S/R20, trendline20, R4 ranging, base/demand, Entry/SL/TP, PAPER, Telegram, BE/LIVE atau service VPS. S10 production **NO-GO**. Rollback dengan menutup draft PR riset ini tanpa menyentuh produksi.
