# BS P0 — Pine Logs gratis untuk audit HHLL asli (TradingView Basic)

Tanggal: 2026-10-19. Change ID: BS_P0_ORIGINAL_HHLL_PINE_LOGS_BASIC_20261019.
Stacked base: P0 original Pine source PR #1306, commit e45db10289c6c0efdff5b2f48201bec0a880fd49.
Otoritas: research-only. Tidak mengubah READY, WAIT, entry, SL, TP, owner struktur, layanan, produksi atau tiga ranging.

## Mengapa Pine Logs?

Ekspor CSV chart membutuhkan paket TradingView yang lebih tinggi pada akun user. TradingView Pine Script v6 mendukung Pine Logs untuk personal scripts dengan log.info, log.warning, log.error. log.info cocok untuk event HHLL normal. Dokumentasi resmi:
- https://www.tradingview.com/pine-script-docs/writing/debugging/
- https://www.tradingview.com/support/solutions/43000710876-i-d-like-to-learn-more-about-pine-logs/
- https://www.tradingview.com/pine-script-reference/v6/#fun_log.info

Pine Logs dapat merekam evaluasi candle historis; prefix tanggal yang ditampilkan UI pada candle historis mengacu ke *opening* candle log, bukan waktu pivot dan bukan waktu market buyer. Karena itu log menyertakan timestamp numerik dalam milidetik secara eksplisit. Pine Logs punya batas jumlah pesan sehingga script memfilter window.

## Script benar-benar berbasis sumber asli

- Original Library user hh-script(1).md, identik dengan hh-script.md, dipin SHA-256 d7e57c52b42cd1a308170702312810a2a4c89f703dbc0ba52ac12ecf4f9359b3.
- Script siap Pine Editor: research/pine/bs_p0_hhll_tv5x5_pine_logs_basic_20261019.pine.
- Satu blok baru disisipkan **setelah empat boolean asli HH/HL/LH/LL**, sebelum plotshape. Blok hanya menggunakan log.info dan input penelitian. Menghapus blok tersebut mengembalikan seluruh sumber Pine asli byte-for-byte.
- hh/hl/ll/lh, ph/pl, ZigZag hl/zz, findprevious, b–e, plotshape offset=-rb, S/R dan warna candle tidak diubah.

## Payload yang diminta untuk setiap event

`BS_P0_HHLL|label=HH|symbol=BINANCE:GMXUSDT|tf=15|price=...|pivot_open_ms=...|confirm_open_ms=...|confirm_close_ms=...|binance_close_ms=...|pivot_index=...|confirm_index=...|lb=5|rb=5|a=...|b=...|c=...|d=...|e=...`

- label dari boolean asli, bukan hasil Python atau indikator lain;
- price adalah original filtered zz pada candle konfirmasi;
- pivot_open_ms adalah `time[rb]` = waktu OPEN candle pivot asli;
- confirm_open_ms adalah `time` = waktu OPEN candle setelah lima bar konfirmasi;
- confirm_close_ms = TradingView `time_close` batas penutupan candle konfirmasi;
- binance_close_ms = confirm_close_ms - 1 milidetik untuk Spot intraday kontinu;
- pivot_index / confirm_index harus beda rb=5;
- a–e disertakan khusus untuk diagnosis *tie/equality* dan alasan label Pine asli.

Log tambahan `BS_P0_SUMMARY` mencatat simbol, TF, lb/rb, rentang timestamp, dan jumlah event. Ini **bukan** sertifikasi bahwa seluruh riwayat relevan telah dimuat, hanya kontrol diagnostik awal.

## Cara memakai pada TradingView Basic

1. Buka file GitHub versi Pine Logs di atas, COPY SELURUH SCRIPT ke Pine Editor TradingView sebagai personal indicator; Save dan Add to chart. Pastikan script tersimpan pribadi karena Pine Logs tidak dihasilkan oleh published scripts.
2. Pilih BINANCE Spot GMXUSDT, timeframe 15m; Left Bars=5, Right Bars=5, Max lookback=300. Seluruh plotshape asli tetap aktif.
3. Buka tab Inputs indikator: `P0 log HHLL events = true`. Default `P0 log start UTC = 13 Oct 2026 00:00` dan `P0 T0 cutoff UTC = 15 Oct 2026 12:42`. Original READY = 2026-10-15 12:42:59.164721 UTC; cutoff menit 12:42 **sama dalam hal candle CLOSED 15m** (12:30 termasuk, 12:45 tidak). Untuk simbol READY lain ubah cutoff sesuai original as-of, jangan gunakan cutoff sekarang.
4. Di Pine Editor pilih More (...) -> Pine Logs, atau More dari status indikator yang terpasang. Filter `BS_P0_HHLL` atau `BS_P0_SUMMARY`. Salin semua pesan yang muncul dalam rentang tersebut, termasuk summary, ke chat atau file TXT. Jika ada error compiler, kirim baris error serta screenshot tanpa mengubah rumus script.
5. Jika summary menunjukkan 0 event atau historical bars dimuat tidak memadai, jangan menganggap HHLL cocok. Periksa chart/symbol/TF, tanggal log, sejarah memadai dan apakah script tampil dalam dropdown Pine Logs. Timestamp UI logs dapat mengikuti timezone chart; gunakan field *_ms dalam payload untuk audit.
6. Bandingkan dengan owner existing BS dan sumber closed Binance Spot as-of READY; event Pine asli masih membutuhkan pemeriksaan kecocokan candle, kelengkapan capture dan source. Jangan membentuk referensi TradingView dari komparator BS.

## Status QA dan keterbatasan

Kode Pine log-only berisi API log.info terverifikasi dari dokumentasi resmi, tetapi **belum dikompilasi atau dijalankan di browser TradingView**, dan Pine Logs nyata pengguna **belum diterima**. Tes Python statis mengikat source SHA, empat boolean original, posisi blok, cutoff historis, payload, dan tidak adanya fungsi trading baru. Tes S2/R1-R11, governance, docs sync dijalankan terhadap PR SHA final.

S2 known XFAIL masih terbuka; tidak ada sertifikasi TradingView-Pine parity, tidak ada gate ranging/demand/basing baru, tidak ada change ke production. Rollback cukup tutup PR riset.
