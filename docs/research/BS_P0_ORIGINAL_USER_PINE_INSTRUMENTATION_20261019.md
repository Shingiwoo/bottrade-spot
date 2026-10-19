# BS P0 — Instrumentasi Pine asli untuk audit HHLL TradingView 5/5

Tanggal: 2026-10-19. Change ID: BS_P0_ORIGINAL_HHLL_USER_PINE_CAPTURE_20261019.
Base: PR riset #1303, commit 03e2ec0acbc09e4ad9544573e15133f4189ef783. Status: RESEARCH ONLY.

## Koreksi penting: sumber Pine ditemukan

Library pengguna ternyata menyimpan dua salinan berisi teks identik: hh-script(1).md dan hh-script.md. Sumber ini adalah HH & LL Scalper (v6) + Toggles: ta.pivothigh(high, lb, rb), ta.pivotlow(low, lb, rb), default lb=5 dan rb=5, arah ZigZag hl/zz, findprevious untuk b,c,d,e, empat formula HH/HL/LH/LL asli, max_lookback=300, plotshape dengan offset=-rb, dan S/R opsional.

Source byte-locked asli: research/pine/bs_p0_original_hhll_user_source_20261019.pine
SHA-256: d7e57c52b42cd1a308170702312810a2a4c89f703dbc0ba52ac12ecf4f9359b3
Bytes: 6376.

Instrumentasi siap paste: research/pine/bs_p0_hhll_tv5x5_export_20261019.pine
SHA-256: f486233eb6c77df40a9f2290e1d5770d9977fb2ab74635d3864dddf76ff915d4
Bytes: 7537.

Invariant yang diuji: jika satu blok P0 forensic capture dihapus dari script instrumentasi, byte hasilnya identik dengan source asli. Semua rumus dan perilaku HHLL, source pivot, ZigZag, findprevious, S/R opsional dan plotshape tetap utuh; enam plot hanya output penelitian tambahan. Input 5/5 dan max_lookback=300 tetap milik original script.

## Enam plot observasi

1. BS_P0_EXPORT_HH = harga original zz saat _hh dan barstate.isconfirmed.
2. BS_P0_EXPORT_HL = harga original zz saat _hl dan barstate.isconfirmed.
3. BS_P0_EXPORT_LH = harga original zz saat _lh dan barstate.isconfirmed.
4. BS_P0_EXPORT_LL = harga original zz saat _ll dan barstate.isconfirmed.
5. BS_P0_EXPORT_PIVOT_MS = float(time[rb]), waktu OPEN candle pivot yang menjadi asal label.
6. BS_P0_EXPORT_AVAILABLE_MS = float(time_close), waktu CLOSE candle konfirmasi 5-bar kanan.

Semua menggunakan plot(display=display.data_window) tanpa offset apa pun, sehingga plot berada di candle KONFIRMASI sebenarnya, bukan dipindah mundur ke candle asal. Output HHLL adalah boolean mentah asli, bukan hasil komparator BS atau label tambahan hasil interpretasi. Toggle label chart dibiarkan ON saat pengambilan CSV.

TradingView docs: https://www.tradingview.com/pine-script-docs/faq/indicators/ menjelaskan bahwa numeric Data Window plots dapat diekspor sebagai kolom CSV. Binance Spot kline API: https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints. Adapter penelitian #1303 memeriksa konfirmasi lima candle kanan serta normalisasi TradingView time_close (batas akhir interval) ke Binance close_time (milidetik terakhir), membuang event setelah original READY T0.

## Langkah operator untuk mengambil bukti independen (BELUM dijalankan)

1. Buka script instrumentasi DI ATAS dari branch riset di GitHub, salin SELURUH teks ke Pine Editor TradingView sebagai indikator baru. Pilih Binance Spot GMXUSDT pada 15m, input Left Bars=5, Right Bars=5, Max lookback=300; pastikan semua label aktif. Tekan Add to chart dan laporkan jika Pine compiler memberikan error.
2. Load history termasuk setidaknya 300+ bar warmup sebelum original READY GMX 2026-10-15T12:42:59.164721Z. Chart berjalan sekarang boleh memuat bar yang lebih baru; jangan gunakan label di luar T0 ketika menilai original READY.
3. Menu TradingView Chart -> Export chart data. Simpan file CSV asli lengkap tanpa edit, pastikan enam kolom BS_P0_EXPORT ada, lalu unggah file GMX 15m ke percakapan. File asli Pine TIDAK perlu diunggah ulang. Ulangi GTC, AMP, EDU setelah GMX lolos.
4. P0 adapter mengubah CSV menjadi event pivot_time, available_at, price, label; komparator memeriksa original Binance OHLC as-of dan selisih event. Jangan mengisi referensi TV dari output BS; pada hasil kosong-kosong tidak boleh mengklaim parity.
5. Pin SHA-256 real script yang benar-benar dijalankan dan raw CSV. Jika plot timestamp besar dibulatkan oleh CSV, fail closed dan perbaiki metode capture, jangan menebak waktu pivot.

## Hasil dan batasan

Sumber Pine telah benar-benar ditemukan, dikunci dengan SHA, dan instrumentasi disiapkan. Ini BUKAN bukti script telah dikompilasi/dijalankan di TradingView. Tidak ada CSV TradingView independen yang dapat diverifikasi dalam repository/VPS/Library pada sesi ini. Tes statis source/instrumentasi dan adapter hanya memvalidasi kontrak, tidak mengesahkan parity HHLL pada chart asli.

Early Structure, S/R20, Trendline20, R4 ranging, R5–R11 demand, READY/WAIT, Entry/SL/TP, PAPER, Telegram, BE/LIVE, services/timers/produksi: TIDAK DIUBAH. Tidak ada hard blocker baru jika HHLL/ranging/basing tidak teridentifikasi. Riset tetap draft, belum merge. Rollback: close PR ini.
