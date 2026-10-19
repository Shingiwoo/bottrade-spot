# P0 — Perbandingan HHLL Pine 5/5 dari sumber TradingView independen

**Tanggal:** 19 Oktober 2026
**Proyek:** `Shingiwoo/bottrade-spot` — hanya riset; **bukan** WebAnalisa atau Bottrade-execute.
**Spesifikasi utama:** `BS_STRUCTURE_REGIME_HHLL_EARLY_SNR_TRENDLINE_SL_FIRST_SPEC_20261017.md`, prioritas P0, bagian 2, 11 (S2–S3), dan 12.
**SOP:** `SOP-ANALISIS-CRYPTO-v2.1.md` utama; V2.2 adalah addendum recheck/timing, tidak memiliki otoritas READY.
**Status:** P0 research branch (belum merge/deploy); TV parity **BELUM TERSERTIFIKASI**.

## Masalah fokus awal

Rangkaian S2/S3 memiliki komparator `research/tv_hhll_5x5_pine_state_comparator_v2.py` yang menerjemahkan empat rumus _hh/_hl/_lh/_ll dari `hh-script(1).md`; namun hasil plateau/tie dan simultaneous pivots baru asumsi komparator, sedangkan `screener_v33/smc.py` masih berbeda pada fixture b==d (S2 xfail). Paritas label, harga, pivot_time, available_at dan source candle terhadap **TradingView Pine asli** belum pernah dipastikan dari ekspor independen.

## Perbaikan sesi — adapter pembanding, bukan aturan trading

`research/bs_hhll_tv5x5_external_parity_v1.py` menerima (1) manifest original symbol/generation/timeframe/cutoff/source OHLC SHA256/script SHA256/tick, (2) output **asli** BS `compare_hhll` dan (3) export **yang betul-betul ditangkap operator** dari Pine/TradingView, bukan hasil self-translation BS. Output memuat mismatch:

- event TV hilang di BS atau BS tidak ada di TV,
- `LABEL_MISMATCH`, `PRICE_MISMATCH`, `AVAILABLE_AT_MISMATCH`,
- reject source/identity mismatch, duplicate event, bar konfirmasi bukan 5-right, dan pivot sesudah T0.

Jika ekspor TradingView tidak ada: `BLOCKED_EXTERNAL_TV_EXPORT_MISSING`. Jika semua event sama setelah operator mengaku menyediakan export: `PROVISIONAL_MATCH_ORIGIN_NOT_INDEPENDENTLY_VERIFIED` dengan `pass_claim_allowed=false`. **Marker `origin=OPERATOR_CAPTURED_TRADINGVIEW_PINE` adalah deklarasi operator, bukan tanda tangan kriptografi TradingView.** Jangan memakai alat untuk menyatakan Pine parity certified hanya dari input sintetis atau JSON yang disalin dari BS.

### Persyaratan source export

Exporter/alat Pine harus mempertahankan **empat label asli** dari script pengguna (`_hh`, `_hl`, `_lh`, `_ll`), bukan model HHLL baru. Untuk setiap event yang terlihat sebelum cutoff, rekam:

`pivot_time` adalah timestamp bar asal (`time[rb]` di Pine), `available_at` adalah waktu **penutupan bar konfirmasi kanan kelima** (`time_close` pada bar pengesahan), `kind` HIGH/LOW, `price` pivot asli, `label` HH/HL/LH/LL, dan source fixed symbol/timeframe/exact OHLC hash/source script hash. Tangkap **seluruh** label pada cakupan candle yang dibandingkan; jangan hanya snapshot sebagian chart, karena partial export mengakibatkan false mismatch.

Grafik TradingView yang menggambar label dengan `offset=-5` **tidak** menunjukkan waktu tersedianya informasi. Gambar saja tidak cukup untuk membuktikan `available_at`, terutama bar live/terbentuk. Jika belum bisa memperoleh export yang lengkap, status harus tetap BLOCKED.

## Bukti QA saat ini

Tes lokal `tests/test_bs_hhll_tv5x5_external_parity_v1.py`: **16 PASS** menggunakan event sintetis; ditambah **16 tes adapter CSV**; uji ini membuktikan kontrak error/research safety, bukan paritas TV. Regresi S2–S11 pada repository/VPS **tidak dijalankan** hingga pengujian pada SHA final dilakukan. Seluruh path baru bersifat research-only dan tidak mengubah `READY`, `WAIT`, SL, TP, PAPER, Telegram, BE, LIVE atau service.

## PENDING

1. Branch riset sudah dibuat dan file disiapkan; hasil publish/regresi/governance akhir harus dinyatakan berdasarkan QA Git SHA, bukan asumsi.
2. Ekspor event dari Pine asli untuk original GMX/GTC/AMP/EDU dengan candle/timeframe identik belum tersedia, maka paritas belum dapat dinyatakan lulus.
3. Regresi existing S2–S11, governance checker, doc sync, dan source VPS parity masih belum dijalankan pada SHA final.
4. Tanpa P0 verified, jangan melakukan S10 canonical structure/READY/stop patch.

## Rencana setelah konektor tersedia

Commit 3 file ini, tambahkan catatan pada `CHANGELOG.md`, jalankan `ops/governance/check_canonical_governance_v1` dan `scripts/check_documentation_sync_v1.py`, lalu bandingkan output terhadap export asli dari TradingView. Semua perubahan hanya pada branch riset, tidak deploy. Jika export belum ada, laporan tetap `BLOCKED_EXTERNAL_TV_EXPORT_MISSING` dan fokus berikutnya adalah memperoleh bukti, bukan menambah detektor Demand/Basing lagi.

## Prosedur pengambilan CSV Pine asli (belum dijalankan)

Referensi TradingView: https://www.tradingview.com/pine-script-docs/faq/indicators/ menjelaskan bahwa CSV "Export chart data" memuat hasil plot indikator, termasuk plot yang hanya tampil di Data Window; https://www.tradingview.com/support/solutions/43000537255-how-to-export-chart-data/ menjelaskan langkah unduh CSV. **Ini panduan operator, bukan klaim ekspor sudah tersedia.**

1. Di Pine Editor TradingView, **salin script asli persis** dari Library user \`hh-script(1).md\`; jangan mengganti rumus \`_hh/_hl/_ll/_lh\`, \`zz\`, \`hl\`, input 5/5, atau urutan eksekusi. Buat salinan berinstrumentasi P0, dengan menambahkan baris *hanya setelah semua boolean HHLL sudah dihitung*:

   \`\`\`pine
   // P0: source-observation plots only; append AFTER _hh/_hl/_lh/_ll definitions.
   bool bs_p0_event = barstate.isconfirmed and (_hh or _hl or _lh or _ll)
   plot(barstate.isconfirmed and _hh ? zz : na, title="BS_P0_EXPORT_HH", display=display.data_window)
   plot(barstate.isconfirmed and _hl ? zz : na, title="BS_P0_EXPORT_HL", display=display.data_window)
   plot(barstate.isconfirmed and _lh ? zz : na, title="BS_P0_EXPORT_LH", display=display.data_window)
   plot(barstate.isconfirmed and _ll ? zz : na, title="BS_P0_EXPORT_LL", display=display.data_window)
   plot(bs_p0_event ? float(time[rb]) : na, title="BS_P0_EXPORT_PIVOT_MS", display=display.data_window)
   plot(bs_p0_event ? float(time_close) : na, title="BS_P0_EXPORT_AVAILABLE_MS", display=display.data_window)
   \`\`\`

2. Pilih \`BINANCE:GMXUSDT\` 15M, lalu GTC/AMP/EDU; pastikan candle **Spot**, session dan waktu identik dengan sumber BS, \`lb=5\`, \`rb=5\`, \`max_lookback=300\`. Simpan checksum SHA-256 script yang **benar-benar dijalankan di TV** (versi berinstrumentasi) dan checksum sumber OHLC BS untuk exact generation/T0. Checksum dalam manifest harus berasal dari file tersebut, **bukan placeholder**.
3. Buka data historis yang cukup (termasuk warm-up), gunakan \`Download chart data…\` di menu chart, simpan CSV mentah tanpa pengeditan. Unduh CSV terpisah untuk TF berbeda. Plot kosong tidak berarti label falsified; tunggu candle konfirmasi selesai.
4. \`research/bs_hhll_tv5x5_tv_csv_adapter_v1.py::adapt_tradingview_chart_csv\` mengurai kolom \`BS_P0_EXPORT_HH/HL/LH/LL\` dan dua kolom timestamp, dengan prefiks nama indikator jika tersedia. Simpan \`tv_raw_time_close\` untuk provenance. Pada Binance Spot 24/7 TF fixed 1m/5m/15m/1h/4h, Pine \`time_close\` merepresentasikan **akhir interval eksklusif**, sedangkan \`close_time\` Binance Spot adalah **milidetik terakhir inklusif**. Karena itu \`available_at\` dinormalisasi **-1 ms** hanya setelah memverifikasi tepat **5 candle kanan penuh**: \`time_close = time[rb] + 6×TF\` pada 5/5. CSV daily/weekly dan sesi nonkontinu sengaja **fail closed / belum didukung** oleh importer ini.
5. Jalankan \`audit_external_pine_labels(manifest=..., bs_comparator=compare_hhll(...), tv_export=adapt_tradingview_chart_csv(...))\`. \`operator_confirms_full_history=True\` wajib diakui operator dan **tidak menjamin** asal TV secara kriptografis. Status yang cocok tetap \`PROVISIONAL_MATCH_ORIGIN_NOT_INDEPENDENTLY_VERIFIED\` sampai asal, script/source SHA, bar identities dan CSV mentah diperiksa secara independen. Jangan menyalin event BS untuk mengisi CSV referensi.
6. Jika ekspor belum ada, jalankan \`audit_external_pine_labels(..., tv_export=None)\` dan pertahankan \`BLOCKED_EXTERNAL_TV_EXPORT_MISSING\`. Penundaan P0 **bukan** hard-block existing READY dan bukan alasan mengubah SL.

**Batas dokumen saat commit:** file CSV independen asli belum diterima dan belum ada sertifikasi label/timing TradingView. \`16+16\` tes sintetis hanya mengecek kontrak, tidak membuktikan Pine parity. Test S2 pada \`screener_v33/smc.py\` masih berstatus known XFAIL; tidak diubah. Jangan memulai S10 produksi sampai ada bukti yang memadai.
